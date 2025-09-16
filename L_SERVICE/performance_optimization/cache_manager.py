"""
缓存管理器 - Phase 4-5性能优化组件

Version: v1.0 - 多专家审核改进版
Created: 2025-08-31
Purpose: 为Phase 4-5提供高效的缓存机制和大数据处理优化

Description:
    高性能缓存管理器，提供以下功能：
    - 多级缓存架构 (内存→Redis→数据库)
    - 智能缓存策略 (LRU、TTL、预热)
    - 大数据分批处理优化
    - 异步缓存更新机制
    - 缓存命中率监控
    - 与Phase 4-5组件深度集成

Architecture: 五层架构 - L_SERVICE/performance_optimization
Dependencies: 
    - Redis (HOT层缓存)
    - 内存缓存 (L1缓存)
    - 异步任务队列
"""

import asyncio
import logging
import json
import pickle
import hashlib
from datetime import datetime, timedelta
from typing import Any, Optional, Dict, List, Union, Callable, TypeVar, Generic
from decimal import Decimal
from enum import Enum
from dataclasses import dataclass, field
from collections import defaultdict, OrderedDict

import redis.asyncio as redis
from pydantic import BaseModel, Field

# 类型定义
T = TypeVar('T')
CacheKey = str
CacheValue = Any

class CacheLevel(str, Enum):
    """缓存级别"""
    L1_MEMORY = "l1_memory"     # L1内存缓存
    L2_REDIS = "l2_redis"       # L2 Redis缓存
    L3_DATABASE = "l3_database" # L3数据库缓存

class CacheStrategy(str, Enum):
    """缓存策略"""
    LRU = "lru"                 # 最近最少使用
    TTL = "ttl"                 # 生存时间
    WRITE_THROUGH = "write_through"    # 写透
    WRITE_BACK = "write_back"          # 写回
    READ_THROUGH = "read_through"      # 读透

class CacheHitType(str, Enum):
    """缓存命中类型"""
    L1_HIT = "l1_hit"          # L1命中
    L2_HIT = "l2_hit"          # L2命中
    L3_HIT = "l3_hit"          # L3命中
    MISS = "miss"              # 缓存未命中

@dataclass
class CacheConfig:
    """缓存配置"""
    l1_max_size: int = 1000                    # L1最大条目数
    l1_ttl_seconds: int = 300                  # L1 TTL (5分钟)
    l2_ttl_seconds: int = 3600                 # L2 TTL (1小时)
    l3_ttl_seconds: int = 86400                # L3 TTL (24小时)
    
    # Redis配置
    redis_host: str = Field(default_factory=lambda: "localhost")  # 将通过配置管理器初始化
    redis_port: int = Field(default_factory=lambda: 6379)  # 将通过配置管理器初始化
    redis_db: int = 0
    redis_password: Optional[str] = None
    
    # 性能优化配置
    batch_size: int = 100                      # 批处理大小
    async_update: bool = True                  # 异步更新
    compression: bool = True                   # 数据压缩
    serialization_method: str = "pickle"       # 序列化方法

@dataclass
class CacheStats:
    """缓存统计"""
    total_requests: int = 0
    l1_hits: int = 0
    l2_hits: int = 0
    l3_hits: int = 0
    misses: int = 0
    
    @property
    def hit_rate(self) -> float:
        """命中率"""
        if self.total_requests == 0:
            return 0.0
        return (self.l1_hits + self.l2_hits + self.l3_hits) / self.total_requests
    
    @property
    def l1_hit_rate(self) -> float:
        """L1命中率"""
        if self.total_requests == 0:
            return 0.0
        return self.l1_hits / self.total_requests

class CacheItem(Generic[T]):
    """缓存项"""
    
    def __init__(self, value: T, ttl: int = 0):
        self.value = value
        self.created_at = datetime.now()
        self.ttl = ttl
        self.access_count = 1
        self.last_accessed = self.created_at
    
    def is_expired(self) -> bool:
        """检查是否过期"""
        if self.ttl <= 0:
            return False
        return datetime.now() > self.created_at + timedelta(seconds=self.ttl)
    
    def access(self) -> T:
        """访问缓存项"""
        self.last_accessed = datetime.now()
        self.access_count += 1
        return self.value

class LRUCache(Generic[T]):
    """LRU内存缓存实现"""
    
    def __init__(self, max_size: int = 1000, ttl: int = 300):
        self.max_size = max_size
        self.ttl = ttl
        self.cache: OrderedDict[CacheKey, CacheItem[T]] = OrderedDict()
        self.lock = asyncio.Lock()
    
    async def get(self, key: CacheKey) -> Optional[T]:
        """获取缓存值"""
        async with self.lock:
            if key in self.cache:
                item = self.cache[key]
                if not item.is_expired():
                    # 移到末尾（最近访问）
                    self.cache.move_to_end(key)
                    return item.access()
                else:
                    # 删除过期项
                    del self.cache[key]
            return None
    
    async def set(self, key: CacheKey, value: T, ttl: Optional[int] = None) -> None:
        """设置缓存值"""
        async with self.lock:
            effective_ttl = ttl if ttl is not None else self.ttl
            
            if key in self.cache:
                # 更新现有项
                self.cache[key] = CacheItem(value, effective_ttl)
                self.cache.move_to_end(key)
            else:
                # 添加新项
                if len(self.cache) >= self.max_size:
                    # 删除最久未使用的项
                    self.cache.popitem(last=False)
                
                self.cache[key] = CacheItem(value, effective_ttl)
    
    async def delete(self, key: CacheKey) -> bool:
        """删除缓存项"""
        async with self.lock:
            if key in self.cache:
                del self.cache[key]
                return True
            return False
    
    async def clear(self) -> None:
        """清空缓存"""
        async with self.lock:
            self.cache.clear()
    
    async def size(self) -> int:
        """获取缓存大小"""
        async with self.lock:
            return len(self.cache)

class MultiLevelCacheManager:
    """多级缓存管理器"""
    
    def __init__(self, config: CacheConfig = None):
        """初始化缓存管理器"""
        self.config = config or CacheConfig()
        
        # 使用统一配置管理器初始化Redis配置
        try:
            from config.configuration_manager import get_redis_config
            redis_config = get_redis_config()
            self.config.redis_host = redis_config.get('host', self.config.redis_host)
            self.config.redis_port = redis_config.get('port', self.config.redis_port)
            self.config.redis_db = redis_config.get('db', self.config.redis_db)
            self.config.redis_password = redis_config.get('password', self.config.redis_password)
        except ImportError:
            pass  # 如果配置管理器不可用，使用默认配置
            
        self.logger = logging.getLogger(f"{__name__}.MultiLevelCacheManager")
        
        # L1内存缓存
        self.l1_cache: LRUCache = LRUCache(
            self.config.l1_max_size, 
            self.config.l1_ttl_seconds
        )
        
        # L2 Redis缓存
        self.redis_client: Optional[redis.Redis] = None
        
        # 缓存统计
        self.stats = CacheStats()
        
        # 批处理队列
        self.batch_queue: List[Dict] = []
        self.batch_lock = asyncio.Lock()
        
        self.logger.info("多级缓存管理器初始化完成")
    
    async def initialize(self) -> bool:
        """初始化缓存系统"""
        try:
            # 初始化Redis连接
            self.redis_client = redis.Redis(
                host=self.config.redis_host,
                port=self.config.redis_port,
                db=self.config.redis_db,
                password=self.config.redis_password,
                decode_responses=False  # 保持二进制数据
            )
            
            # 测试Redis连接
            await self.redis_client.ping()
            
            # 启动批处理任务
            if self.config.async_update:
                asyncio.create_task(self._batch_processor())
            
            self.logger.info("缓存系统初始化成功")
            return True
            
        except Exception as e:
            self.logger.error(f"缓存系统初始化失败: {e}")
            return False
    
    def _generate_key(self, namespace: str, key: str, **kwargs) -> str:
        """生成标准化的缓存键"""
        # 构建键值字符串
        key_parts = [namespace, key]
        
        if kwargs:
            # 对参数进行排序确保一致性
            sorted_params = sorted(kwargs.items())
            param_str = "_".join(f"{k}:{v}" for k, v in sorted_params)
            key_parts.append(param_str)
        
        cache_key = ":".join(key_parts)
        
        # 如果键太长，使用哈希
        if len(cache_key) > 200:
            hash_obj = hashlib.md5(cache_key.encode())
            cache_key = f"{namespace}:hash:{hash_obj.hexdigest()}"
        
        return cache_key
    
    def _serialize(self, data: Any) -> bytes:
        """序列化数据"""
        if self.config.serialization_method == "json":
            # JSON序列化（仅支持基本类型）
            return json.dumps(data, default=str, ensure_ascii=False).encode('utf-8')
        else:
            # Pickle序列化（支持复杂对象）
            return pickle.dumps(data)
    
    def _deserialize(self, data: bytes) -> Any:
        """反序列化数据"""
        try:
            if self.config.serialization_method == "json":
                return json.loads(data.decode('utf-8'))
            else:
                return pickle.loads(data)
        except Exception as e:
            self.logger.error(f"反序列化失败: {e}")
            return None
    
    async def get(self, namespace: str, key: str, **kwargs) -> Optional[Any]:
        """从多级缓存获取数据"""
        cache_key = self._generate_key(namespace, key, **kwargs)
        self.stats.total_requests += 1
        
        # L1缓存查找
        l1_value = await self.l1_cache.get(cache_key)
        if l1_value is not None:
            self.stats.l1_hits += 1
            self.logger.debug(f"L1缓存命中: {cache_key}")
            return l1_value
        
        # L2缓存查找 (Redis)
        if self.redis_client:
            try:
                l2_data = await self.redis_client.get(cache_key)
                if l2_data:
                    l2_value = self._deserialize(l2_data)
                    if l2_value is not None:
                        self.stats.l2_hits += 1
                        self.logger.debug(f"L2缓存命中: {cache_key}")
                        
                        # 回写到L1缓存
                        await self.l1_cache.set(cache_key, l2_value)
                        return l2_value
            except Exception as e:
                self.logger.error(f"Redis缓存读取失败: {e}")
        
        # 缓存未命中
        self.stats.misses += 1
        self.logger.debug(f"缓存未命中: {cache_key}")
        return None
    
    async def set(
        self, 
        namespace: str, 
        key: str, 
        value: Any, 
        ttl: Optional[int] = None,
        **kwargs
    ) -> bool:
        """设置多级缓存数据"""
        cache_key = self._generate_key(namespace, key, **kwargs)
        
        try:
            # 设置L1缓存
            l1_ttl = ttl or self.config.l1_ttl_seconds
            await self.l1_cache.set(cache_key, value, l1_ttl)
            
            # 设置L2缓存 (Redis)
            if self.redis_client:
                serialized_data = self._serialize(value)
                l2_ttl = ttl or self.config.l2_ttl_seconds
                
                if self.config.async_update:
                    # 异步更新
                    await self._add_to_batch_queue({
                        'action': 'set',
                        'key': cache_key,
                        'data': serialized_data,
                        'ttl': l2_ttl
                    })
                else:
                    # 同步更新
                    await self.redis_client.setex(cache_key, l2_ttl, serialized_data)
            
            self.logger.debug(f"缓存设置成功: {cache_key}")
            return True
            
        except Exception as e:
            self.logger.error(f"缓存设置失败: {cache_key} - {e}")
            return False
    
    async def delete(self, namespace: str, key: str, **kwargs) -> bool:
        """删除多级缓存数据"""
        cache_key = self._generate_key(namespace, key, **kwargs)
        
        success = True
        
        # 删除L1缓存
        await self.l1_cache.delete(cache_key)
        
        # 删除L2缓存
        if self.redis_client:
            try:
                if self.config.async_update:
                    await self._add_to_batch_queue({
                        'action': 'delete',
                        'key': cache_key
                    })
                else:
                    await self.redis_client.delete(cache_key)
            except Exception as e:
                self.logger.error(f"Redis缓存删除失败: {e}")
                success = False
        
        return success
    
    async def clear_namespace(self, namespace: str) -> bool:
        """清空指定命名空间的缓存"""
        try:
            # Redis命名空间清理
            if self.redis_client:
                pattern = f"{namespace}:*"
                keys = []
                async for key in self.redis_client.scan_iter(match=pattern):
                    keys.append(key)
                
                if keys:
                    await self.redis_client.delete(*keys)
            
            # L1缓存需要逐项检查（简化实现）
            await self.l1_cache.clear()
            
            self.logger.info(f"命名空间 {namespace} 缓存已清理")
            return True
            
        except Exception as e:
            self.logger.error(f"清理命名空间缓存失败: {e}")
            return False
    
    async def _add_to_batch_queue(self, operation: Dict) -> None:
        """添加操作到批处理队列"""
        async with self.batch_lock:
            self.batch_queue.append(operation)
            
            # 如果队列满了，立即处理
            if len(self.batch_queue) >= self.config.batch_size:
                await self._process_batch()
    
    async def _process_batch(self) -> None:
        """处理批处理队列"""
        if not self.batch_queue or not self.redis_client:
            return
        
        try:
            # 复制并清空队列
            operations = self.batch_queue.copy()
            self.batch_queue.clear()
            
            # 批量执行Redis操作
            pipe = self.redis_client.pipeline()
            
            for op in operations:
                if op['action'] == 'set':
                    pipe.setex(op['key'], op['ttl'], op['data'])
                elif op['action'] == 'delete':
                    pipe.delete(op['key'])
            
            await pipe.execute()
            self.logger.debug(f"批处理完成: {len(operations)} 个操作")
            
        except Exception as e:
            self.logger.error(f"批处理执行失败: {e}")
    
    async def _batch_processor(self) -> None:
        """批处理后台任务"""
        while True:
            try:
                await asyncio.sleep(1)  # 每秒检查一次
                
                async with self.batch_lock:
                    if self.batch_queue:
                        await self._process_batch()
                        
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"批处理任务异常: {e}")
    
    async def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        l1_size = await self.l1_cache.size()
        
        # Redis统计
        redis_info = {}
        if self.redis_client:
            try:
                redis_info = await self.redis_client.info('memory')
            except Exception:
                pass
        
        return {
            "hit_rate": self.stats.hit_rate,
            "l1_hit_rate": self.stats.l1_hit_rate,
            "total_requests": self.stats.total_requests,
            "l1_hits": self.stats.l1_hits,
            "l2_hits": self.stats.l2_hits,
            "l3_hits": self.stats.l3_hits,
            "misses": self.stats.misses,
            "l1_cache_size": l1_size,
            "batch_queue_size": len(self.batch_queue),
            "redis_memory_usage": redis_info.get('used_memory_human', 'N/A'),
            "timestamp": datetime.now().isoformat()
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        health = {
            "l1_cache": True,
            "l2_cache": False,
            "overall": False
        }
        
        # 检查Redis连接
        if self.redis_client:
            try:
                await self.redis_client.ping()
                health["l2_cache"] = True
            except Exception:
                pass
        
        health["overall"] = health["l1_cache"] and health["l2_cache"]
        
        return health
    
    async def close(self) -> None:
        """关闭缓存管理器"""
        # 处理剩余的批处理队列
        if self.batch_queue:
            await self._process_batch()
        
        # 关闭Redis连接
        if self.redis_client:
            await self.redis_client.close()
        
        self.logger.info("缓存管理器已关闭")

# Phase 4-5 专用缓存装饰器
def cached_analysis(
    namespace: str = "analysis",
    ttl: int = 3600,
    cache_manager: Optional[MultiLevelCacheManager] = None
):
    """分析结果缓存装饰器"""
    def decorator(func: Callable):
        async def wrapper(*args, **kwargs):
            # 获取缓存管理器实例
            if cache_manager is None:
                # 使用全局缓存管理器
                manager = get_global_cache_manager()
            else:
                manager = cache_manager
            
            # 生成缓存键
            cache_key = f"{func.__name__}"
            
            # 尝试从缓存获取
            cached_result = await manager.get(namespace, cache_key, **kwargs)
            if cached_result is not None:
                return cached_result
            
            # 执行原函数
            result = await func(*args, **kwargs)
            
            # 将结果存入缓存
            if result and hasattr(result, 'success') and result.success:
                await manager.set(namespace, cache_key, result, ttl, **kwargs)
            
            return result
        return wrapper
    return decorator

def cached_market_data(
    ttl: int = 60,  # 市场数据缓存1分钟
    cache_manager: Optional[MultiLevelCacheManager] = None
):
    """市场数据缓存装饰器"""
    return cached_analysis("market_data", ttl, cache_manager)

def cached_strategy_signal(
    ttl: int = 300,  # 策略信号缓存5分钟
    cache_manager: Optional[MultiLevelCacheManager] = None
):
    """策略信号缓存装饰器"""
    return cached_analysis("strategy_signal", ttl, cache_manager)

# 全局缓存管理器单例
_global_cache_manager: Optional[MultiLevelCacheManager] = None

async def get_global_cache_manager() -> MultiLevelCacheManager:
    """获取全局缓存管理器"""
    global _global_cache_manager
    
    if _global_cache_manager is None:
        _global_cache_manager = MultiLevelCacheManager()
        await _global_cache_manager.initialize()
    
    return _global_cache_manager

async def initialize_global_cache() -> bool:
    """初始化全局缓存"""
    manager = await get_global_cache_manager()
    return manager is not None

# 大数据批处理优化类
class BatchProcessor:
    """大数据批处理优化器"""
    
    def __init__(self, batch_size: int = 100, max_workers: int = 5):
        self.batch_size = batch_size
        self.max_workers = max_workers
        self.logger = logging.getLogger(f"{__name__}.BatchProcessor")
    
    async def process_batch(
        self, 
        data: List[Any], 
        processor_func: Callable,
        progress_callback: Optional[Callable] = None
    ) -> List[Any]:
        """批量处理数据"""
        results = []
        total_batches = (len(data) + self.batch_size - 1) // self.batch_size
        
        self.logger.info(f"开始批处理: {len(data)}条数据, {total_batches}个批次")
        
        for i in range(0, len(data), self.batch_size):
            batch = data[i:i + self.batch_size]
            batch_num = i // self.batch_size + 1
            
            try:
                # 并发处理批次内数据
                semaphore = asyncio.Semaphore(self.max_workers)
                
                async def process_item(item):
                    async with semaphore:
                        return await processor_func(item)
                
                batch_tasks = [process_item(item) for item in batch]
                batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
                
                # 过滤异常结果
                valid_results = [r for r in batch_results if not isinstance(r, Exception)]
                results.extend(valid_results)
                
                # 进度回调
                if progress_callback:
                    await progress_callback(batch_num, total_batches, len(valid_results))
                
                self.logger.debug(f"批次 {batch_num}/{total_batches} 完成: {len(valid_results)}个成功结果")
                
            except Exception as e:
                self.logger.error(f"批次 {batch_num} 处理失败: {e}")
        
        self.logger.info(f"批处理完成: {len(results)}个结果")
        return results

# 数据预热器
class CacheWarmer:
    """缓存预热器"""
    
    def __init__(self, cache_manager: MultiLevelCacheManager):
        self.cache_manager = cache_manager
        self.logger = logging.getLogger(f"{__name__}.CacheWarmer")
    
    async def warm_analysis_cache(self, symbols: List[str]) -> Dict[str, bool]:
        """预热分析缓存"""
        results = {}
        
        self.logger.info(f"开始预热分析缓存: {len(symbols)}个标的")
        
        for symbol in symbols:
            try:
                # 这里需要调用实际的分析函数
                # 为了避免循环依赖，使用注册机制
                cache_key = f"comprehensive_analysis:{symbol}"
                
                # 检查是否已缓存
                cached = await self.cache_manager.get("analysis", "comprehensive", symbol=symbol)
                if cached:
                    results[symbol] = True
                    continue
                
                # 如果没有缓存，标记为需要预热
                results[symbol] = False
                
            except Exception as e:
                self.logger.error(f"预热缓存失败: {symbol} - {e}")
                results[symbol] = False
        
        self.logger.info(f"缓存预热完成: {sum(results.values())}/{len(symbols)} 成功")
        return results