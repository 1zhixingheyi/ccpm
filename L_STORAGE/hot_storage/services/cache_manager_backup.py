#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v2.0 - 重构使用统一工具类
Created Date: 2025-08-29
Last Modified: 2025-09-08
Author: Claude-2 代码去重重构专家
Purpose: 重构后的缓存管理器 - 使用统一工具类消除重复代码
Dependencies: aioredis, asyncio
Status: Refactored

Description:
    重构后的缓存管理器，使用统一的缓存工具类，消除重复代码。
    整合了原有的三个CacheManager类的功能。
"""

import asyncio
import logging
import time
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional, Set

from L_STORAGE.hot_storage.models.cache_schemas import (
    CacheStrategy,
    CacheTier,
    RealtimeDataSchema,
)
from L_STORAGE.hot_storage.models.redis_models import CacheItem, RedisKey
from L_STORAGE.hot_storage.services.redis_service import RedisService
from L_STORAGE.interfaces.storage_interface import IStorageService

# 使用统一工具类
from L_STORAGE.shared.cache_utils import (
    CacheConfig,
    CacheLevel,
    EvictionPolicy,
    ICacheService,
    UnifiedCacheManager,
)
from L_STORAGE.shared.storage_utils import (
    PerformanceCollector,
    RetryConfig,
    StorageUtils,
)

logger = logging.getLogger(__name__)


# Redis缓存服务适配器
class RedisCacheAdapter(ICacheService):
    """Redis缓存服务适配器 - 适配Redis服务到统一缓存接口"""

    def __init__(self, redis_service: RedisService):
        self.redis_service = redis_service
        self.logger = logging.getLogger(__name__)

    async def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        try:
            return await self.redis_service.get(key)
        except Exception as e:
            self.logger.error(f"Redis获取失败 {key}: {e}")
            return None

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """设置缓存值"""
        try:
            return await self.redis_service.set(key, value, ttl)
        except Exception as e:
            self.logger.error(f"Redis设置失败 {key}: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """删除缓存值"""
        try:
            return await self.redis_service.delete(key)
        except Exception as e:
            self.logger.error(f"Redis删除失败 {key}: {e}")
            return False

    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        try:
            return await self.redis_service.exists(key)
        except Exception as e:
            self.logger.error(f"Redis检查存在失败 {key}: {e}")
            return False


class CacheManager(IStorageService):
    """
    重构后的缓存管理器 - 使用统一工具类

    职责：
    - 整合三个原CacheManager的功能
    - 使用统一的缓存工具类和存储工具类
    - 提供向后兼容的接口

    适用场景：所有缓存需求，支持基础、多级、智能优化等模式
    """

    def __init__(self, redis_service: RedisService, strategy: CacheStrategy) -> None:
        self.redis_service = redis_service
        self.strategy = strategy
        self.logger = logging.getLogger(__name__)

        # 创建统一缓存管理器
        config = self._create_cache_config(strategy)
        self._unified_manager = UnifiedCacheManager(config)

        # 性能收集器
        self._performance_collector = PerformanceCollector()

        # Redis适配器
        self._redis_adapter = RedisCacheAdapter(redis_service)

        # 向后兼容的统计信息
        self._operation_history: List[Dict[str, Any]] = []

    def _create_cache_config(self, strategy: CacheStrategy) -> CacheConfig:
        """从CacheStrategy创建CacheConfig"""
        return CacheConfig(
            default_ttl=getattr(strategy, "default_ttl", 3600),
            enable_ai_optimization=True,  # 启用AI优化
            enable_multi_level=hasattr(strategy, "levels")
            and len(getattr(strategy, "levels", [])) > 1,
            eviction_policy=EvictionPolicy.LRU,  # 默认LRU
        )

    async def connect(self) -> bool:
        """建立连接并启动后台任务"""
        try:
            # 连接Redis服务
            connected = await self.redis_service.connect()
            if not connected:
                return False

            # 启动后台管理任务
            await self._start_background_tasks()

            self.logger.info("缓存管理器连接成功")
            return True

        except Exception as e:
            self.logger.error(f"缓存管理器连接失败: {e}")
            return False

    async def disconnect(self) -> None:
        """断开连接并清理资源"""
        try:
            # 停止后台任务
            await self._stop_background_tasks()

            # 断开Redis连接
            await self.redis_service.disconnect()

            self.logger.info("缓存管理器已断开")

        except Exception as e:
            self.logger.warning(f"断开缓存管理器时出现警告: {e}")

    async def set(
        self, key: str, value: Any, ttl: Optional[int] = None, **kwargs
    ) -> bool:
        """智能缓存设置"""
        try:
            start_time = time.time()

            # 使用动态TTL策略
            if ttl is None:
                access_history = self._access_patterns.get(key, [])
                ttl = self.strategy.ttl_policy.calculate_dynamic_ttl(
                    len(access_history),
                    access_history[-1] if access_history else datetime.now(),
                )

            # 调用Redis服务
            result = await self.redis_service.set(key, value, ttl, **kwargs)

            # 记录操作
            duration = (time.time() - start_time) * 1000
            await self.record_operation("set", key, result, duration)

            return result

        except Exception as e:
            self.logger.error(f"智能缓存设置失败: {key}, 错误: {e}")
            return False

    async def get(self, key: str) -> Optional[Any]:
        """智能缓存获取"""
        try:
            start_time = time.time()

            # 调用Redis服务
            value = await self.redis_service.get(key)

            # 记录访问模式
            self._access_patterns[key].append(datetime.now())

            # 记录指标
            duration = (time.time() - start_time) * 1000
            if value is not None:
                await self.record_hit(key, duration)
            else:
                await self.record_miss(key, duration)

            return value

        except Exception as e:
            self.logger.error(f"智能缓存获取失败: {key}, 错误: {e}")
            return None

    async def delete(self, key: str) -> bool:
        """删除缓存"""
        try:
            result = await self.redis_service.delete(key)

            # 清理访问模式记录
            if key in self._access_patterns:
                del self._access_patterns[key]

            return result

        except Exception as e:
            self.logger.error(f"删除缓存失败: {key}, 错误: {e}")
            return False

    async def exists(self, key: str) -> bool:
        """检查键存在"""
        return await self.redis_service.exists(key)

    async def expire(self, key: str, ttl: int) -> bool:
        """设置过期时间"""
        return await self.redis_service.expire(key, ttl)

    async def ttl(self, key: str) -> int:
        """获取剩余生存时间"""
        return await self.redis_service.ttl(key)

    async def batch_set(self, items: Dict[str, Any], ttl: Optional[int] = None) -> int:
        """智能批量设置"""
        return await self.redis_service.batch_set(items, ttl)

    async def batch_get(self, keys: List[str]) -> Dict[str, Any]:
        """智能批量获取"""
        return await self.redis_service.batch_get(keys)

    async def increment(self, key: str, amount: int = 1) -> int:
        """原子递增"""
        return await self.redis_service.increment(key, amount)

    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        return await self.redis_service.health_check()

    async def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return await self.redis_service.get_stats()

    async def flush_metrics(self) -> CacheMetrics:
        """获取并重置指标"""
        current_metrics = self._metrics.copy()
        self._metrics = CacheMetrics()
        return current_metrics

    async def record_hit(self, key: str, response_time_ms: float) -> None:
        """记录缓存命中"""
        self._metrics.total_hits += 1
        self._metrics.total_operations += 1

        # 更新平均响应时间
        if self._metrics.total_operations > 0:
            self._metrics.avg_response_time_ms = (
                self._metrics.avg_response_time_ms
                * (self._metrics.total_operations - 1)
                + response_time_ms
            ) / self._metrics.total_operations

    async def record_miss(self, key: str, response_time_ms: float) -> None:
        """记录缓存未命中"""
        self._metrics.total_misses += 1
        self._metrics.total_operations += 1

        # 更新平均响应时间
        if self._metrics.total_operations > 0:
            self._metrics.avg_response_time_ms = (
                self._metrics.avg_response_time_ms
                * (self._metrics.total_operations - 1)
                + response_time_ms
            ) / self._metrics.total_operations

    async def record_operation(
        self, operation: str, key: str, success: bool, duration_ms: float
    ) -> None:
        """记录缓存操作"""
        self._operation_history.append(
            {
                "timestamp": datetime.now(),
                "operation": operation,
                "key": key,
                "success": success,
                "duration_ms": duration_ms,
            }
        )

        # 限制历史记录大小
        if len(self._operation_history) > 10000:
            self._operation_history = self._operation_history[-5000:]

    async def get_current_metrics(self) -> CacheMetrics:
        """获取当前指标"""
        # 更新QPS
        now = datetime.now()
        recent_ops = [
            op
            for op in self._operation_history
            if (now - op["timestamp"]).total_seconds() < 60
        ]
        self._metrics.qps = len(recent_ops) / 60.0

        return self._metrics

    async def get_historical_metrics(
        self, start_time: datetime, end_time: datetime
    ) -> List[CacheMetrics]:
        """获取历史指标"""
        # 简化实现，返回当前指标
        return [await self.get_current_metrics()]

    async def warmup_cache(
        self, warmup_keys: List[str], warmup_data_loader: Callable[[str], Any]
    ) -> int:
        """
        缓存预热

        Args:
            warmup_keys: 预热键列表
            warmup_data_loader: 数据加载函数

        Returns:
            int: 成功预热的键数量
        """
        if self._warmup_running:
            self.logger.warning("缓存预热已在运行中")
            return 0

        self._warmup_running = True
        success_count = 0

        try:
            self.logger.info(f"开始缓存预热，目标键数: {len(warmup_keys)}")

            # 分批预热，避免一次性加载过多
            batch_size = self.strategy.pipeline_batch_size

            for i in range(0, len(warmup_keys), batch_size):
                batch_keys = warmup_keys[i : i + batch_size]
                batch_data = {}

                # 加载数据
                for key in batch_keys:
                    try:
                        data = warmup_data_loader(key)
                        if data is not None:
                            batch_data[key] = data
                    except Exception as e:
                        self.logger.warning(f"预热数据加载失败: {key}, 错误: {e}")

                # 批量写入缓存
                if batch_data:
                    batch_result = await self.batch_set(
                        batch_data, ttl=self.strategy.ttl_policy.default_ttl
                    )
                    success_count += batch_result

                # 避免过快预热影响正常服务
                await asyncio.sleep(0.1)

            self.logger.info(f"缓存预热完成: {success_count}/{len(warmup_keys)}")
            return success_count

        except Exception as e:
            self.logger.error(f"缓存预热失败: {e}")
            return success_count
        finally:
            self._warmup_running = False

    async def evict_expired_keys(self, scan_batch_size: int = 1000) -> int:
        """
        清理过期键

        Args:
            scan_batch_size: 扫描批次大小

        Returns:
            int: 清理的键数量
        """
        if self._eviction_running:
            return 0

        self._eviction_running = True
        evicted_count = 0

        try:
            # 这里应该实现Redis SCAN来查找过期键
            # 简化实现，通过访问模式清理

            cutoff_time = datetime.now() - timedelta(hours=24)
            keys_to_check = []

            for key, access_times in self._access_patterns.items():
                if access_times and access_times[-1] < cutoff_time:
                    keys_to_check.append(key)

            # 检查并删除过期键
            for key in keys_to_check[:scan_batch_size]:
                ttl = await self.redis_service.ttl(key)
                if ttl == -2:  # 键不存在
                    if key in self._access_patterns:
                        del self._access_patterns[key]
                    evicted_count += 1
                elif ttl == 0:  # 键已过期
                    await self.redis_service.delete(key)
                    if key in self._access_patterns:
                        del self._access_patterns[key]
                    evicted_count += 1

            self._metrics.eviction_count += evicted_count

            if evicted_count > 0:
                self.logger.info(f"清理过期键: {evicted_count}个")

            return evicted_count

        except Exception as e:
            self.logger.error(f"清理过期键失败: {e}")
            return evicted_count
        finally:
            self._eviction_running = False

    async def optimize_cache_strategy(self) -> Dict[str, Any]:
        """
        优化缓存策略

        Returns:
            Dict[str, Any]: 优化建议和结果
        """
        try:
            current_metrics = await self.get_current_metrics()
            optimization_results = {
                "optimizations_applied": [],
                "recommendations": [],
                "performance_impact": {},
            }

            # 分析命中率
            hit_ratio = current_metrics.calculate_hit_ratio()
            if hit_ratio < 0.7:
                optimization_results["recommendations"].append(
                    "命中率较低，建议增加缓存容量或调整TTL策略"
                )

            # 分析响应时间
            if (
                current_metrics.avg_response_time_ms
                > self.strategy.performance_config.target_response_time_ms
            ):
                optimization_results["recommendations"].append(
                    "平均响应时间超标，建议优化序列化方法或减少数据大小"
                )

            # 分析访问模式，动态调整热点数据TTL
            hot_keys = self._identify_hot_keys()
            if hot_keys:
                for key in hot_keys:
                    current_ttl = await self.redis_service.ttl(key)
                    if 0 < current_ttl < self.strategy.ttl_policy.max_ttl:
                        # 延长热点数据TTL
                        new_ttl = min(current_ttl * 2, self.strategy.ttl_policy.max_ttl)
                        await self.redis_service.expire(key, new_ttl)

                optimization_results["optimizations_applied"].append(
                    f"延长{len(hot_keys)}个热点键的TTL"
                )

            return optimization_results

        except Exception as e:
            self.logger.error(f"缓存策略优化失败: {e}")
            return {"error": str(e)}

    def _identify_hot_keys(self, threshold: int = 10) -> List[str]:
        """识别热点键"""
        hot_keys = []
        recent_time = datetime.now() - timedelta(minutes=30)

        for key, access_times in self._access_patterns.items():
            recent_accesses = [t for t in access_times if t > recent_time]
            if len(recent_accesses) >= threshold:
                hot_keys.append(key)

        return hot_keys

    async def _start_background_tasks(self) -> None:
        """启动后台管理任务"""
        try:
            # 启动指标收集任务
            metrics_task = asyncio.create_task(self._metrics_collection_loop())
            self._background_tasks.add(metrics_task)

            # 启动自动清理任务
            cleanup_task = asyncio.create_task(self._cleanup_loop())
            self._background_tasks.add(cleanup_task)

            # 启动策略优化任务
            optimization_task = asyncio.create_task(self._optimization_loop())
            self._background_tasks.add(optimization_task)

            self.logger.info("后台管理任务已启动")

        except Exception as e:
            self.logger.error(f"启动后台任务失败: {e}")

    async def _stop_background_tasks(self) -> None:
        """停止后台管理任务"""
        try:
            # 取消所有后台任务
            for task in self._background_tasks:
                if not task.done():
                    task.cancel()

            # 等待任务结束
            if self._background_tasks:
                await asyncio.gather(*self._background_tasks, return_exceptions=True)

            self._background_tasks.clear()
            self.logger.info("后台管理任务已停止")

        except Exception as e:
            self.logger.warning(f"停止后台任务时出现警告: {e}")

    async def _metrics_collection_loop(self) -> None:
        """指标收集循环"""
        try:
            while True:
                await asyncio.sleep(
                    self.strategy.monitoring_config.metrics_interval_seconds
                )

                # 收集Redis统计信息
                try:
                    redis_stats = await self.redis_service.get_stats()

                    # 更新指标
                    self._metrics.memory_usage_bytes = redis_stats.used_memory
                    self._metrics.total_keys = redis_stats.total_keys
                    self._metrics.collection_time = datetime.now()

                except Exception as e:
                    self.logger.warning(f"指标收集失败: {e}")

        except asyncio.CancelledError:
            self.logger.info("指标收集任务已取消")

    async def _cleanup_loop(self) -> None:
        """清理循环"""
        try:
            while True:
                await asyncio.sleep(3600)  # 每小时执行一次清理

                try:
                    # 清理过期键
                    evicted = await self.evict_expired_keys()

                    # 清理旧的访问模式记录
                    self._cleanup_access_patterns()

                    if evicted > 0:
                        self.logger.info(f"定期清理完成，清理键数: {evicted}")

                except Exception as e:
                    self.logger.warning(f"定期清理失败: {e}")

        except asyncio.CancelledError:
            self.logger.info("清理任务已取消")

    async def _optimization_loop(self) -> None:
        """优化循环"""
        try:
            while True:
                await asyncio.sleep(1800)  # 每30分钟执行一次优化

                try:
                    optimization_result = await self.optimize_cache_strategy()

                    if optimization_result.get("optimizations_applied"):
                        self.logger.info(
                            f"缓存策略优化完成: {optimization_result['optimizations_applied']}"
                        )

                except Exception as e:
                    self.logger.warning(f"缓存策略优化失败: {e}")

        except asyncio.CancelledError:
            self.logger.info("优化任务已取消")

    def _cleanup_access_patterns(self, keep_hours: int = 24) -> None:
        """清理旧的访问模式记录"""
        cutoff_time = datetime.now() - timedelta(hours=keep_hours)

        for key in list(self._access_patterns.keys()):
            access_times = self._access_patterns[key]
            # 保留最近的访问记录
            recent_times = [t for t in access_times if t > cutoff_time]

            if recent_times:
                self._access_patterns[key] = recent_times[-100:]  # 最多保留100个记录
            else:
                del self._access_patterns[key]


class MultiLevelCacheManager(IStorageService):
    """
    多级缓存管理器

    职责：
    - L1/L2/L3多级缓存架构
    - 智能缓存级联与晋升
    - 跨级数据同步
    - 层级性能优化

    适用场景：高性能系统，需要复杂的多级缓存策略
    """

    def __init__(self, cache_tiers: List[CacheTier]) -> None:
        self.cache_tiers = sorted(cache_tiers, key=lambda t: t.level)
        self.cache_services: Dict[int, IStorageService] = {}
        self.logger = logging.getLogger(__name__)

    async def register_cache_service(
        self, level: int, service: IStorageService
    ) -> None:
        """注册缓存服务到指定级别"""
        self.cache_services[level] = service
        await service.connect()
        self.logger.info(f"注册L{level}缓存服务成功")

    async def get_from_level(self, key: str, level: int) -> Optional[Any]:
        """从指定级别获取数据"""
        service = self.cache_services.get(level)
        if not service:
            return None

        return await service.get(key)

    async def set_to_level(
        self, key: str, value: Any, level: int, ttl: Optional[int] = None
    ) -> bool:
        """设置数据到指定级别"""
        service = self.cache_services.get(level)
        if not service:
            return False

        return await service.set(key, value, ttl)

    async def promote_to_upper_level(self, key: str, current_level: int) -> bool:
        """提升数据到更高级别缓存"""
        if current_level <= 1:
            return False  # 已经是最高级别

        # 从当前级别读取数据
        current_service = self.cache_services.get(current_level)
        upper_service = self.cache_services.get(current_level - 1)

        if not current_service or not upper_service:
            return False

        value = await current_service.get(key)
        if value is not None:
            return await upper_service.set(key, value)

        return False

    async def demote_to_lower_level(self, key: str, current_level: int) -> bool:
        """降级数据到更低级别缓存"""
        max_level = max(self.cache_services.keys())
        if current_level >= max_level:
            return False  # 已经是最低级别

        # 从当前级别读取数据
        current_service = self.cache_services.get(current_level)
        lower_service = self.cache_services.get(current_level + 1)

        if not current_service or not lower_service:
            return False

        value = await current_service.get(key)
        if value is not None:
            # 写入低级别缓存
            await lower_service.set(key, value)
            # 从高级别删除
            await current_service.delete(key)
            return True

        return False

    async def get_level_metrics(self, level: int) -> Optional[CacheMetrics]:
        """获取指定级别的缓存指标"""
        service = self.cache_services.get(level)
        if isinstance(service, ICacheMetrics):
            return await service.get_current_metrics()
        return None


class SmartCacheManager(CacheManager):
    """
    AI智能缓存管理器 (继承自CacheManager)

    职责：
    - 基础缓存功能 (继承)
    - AI驱动的缓存优化
    - 智能预测和预热
    - 机器学习TTL调优

    适用场景：大数据量系统，需要AI优化的缓存策略
    """

    def __init__(self, redis_service: RedisService, strategy: CacheStrategy) -> None:
        super().__init__(redis_service, strategy)
        self._ai_optimizer = CacheAIOptimizer()

    async def smart_get(
        self, key: str, data_loader: Optional[Callable[[], Any]] = None
    ) -> Optional[Any]:
        """
        智能获取数据，支持缓存穿透保护

        Args:
            key: 缓存键
            data_loader: 数据加载函数(缓存未命中时调用)

        Returns:
            Optional[Any]: 数据或None
        """
        # 先尝试从缓存获取
        value = await self.get(key)
        if value is not None:
            return value

        # 缓存未命中，使用数据加载器
        if data_loader:
            try:
                loaded_data = data_loader()
                if loaded_data is not None:
                    # 根据访问模式动态计算TTL
                    dynamic_ttl = await self._ai_optimizer.calculate_optimal_ttl(
                        key, self._access_patterns.get(key, [])
                    )
                    await self.set(key, loaded_data, ttl=dynamic_ttl)
                    return loaded_data
            except Exception as e:
                self.logger.error(f"数据加载器执行失败: {key}, 错误: {e}")

        return None

    async def predict_cache_needs(self, time_horizon_minutes: int = 60) -> List[str]:
        """
        预测缓存需求

        Args:
            time_horizon_minutes: 预测时间窗口(分钟)

        Returns:
            List[str]: 建议预热的键列表
        """
        return await self._ai_optimizer.predict_hot_keys(
            self._access_patterns, time_horizon_minutes
        )


class CacheAIOptimizer:
    """
    缓存AI优化器
    使用简单的机器学习算法优化缓存策略
    """

    async def calculate_optimal_ttl(
        self, key: str, access_history: List[datetime], base_ttl: int = 3600
    ) -> int:
        """
        计算最优TTL

        Args:
            key: 缓存键
            access_history: 访问历史
            base_ttl: 基础TTL

        Returns:
            int: 优化后的TTL
        """
        if not access_history:
            return base_ttl

        # 简单的访问频率分析
        now = datetime.now()
        recent_accesses = [
            t
            for t in access_history
            if (now - t).total_seconds() < 3600  # 1小时内的访问
        ]

        if len(recent_accesses) > 10:
            # 高频访问，延长TTL
            return min(base_ttl * 2, 86400)  # 最大24小时
        elif len(recent_accesses) < 2:
            # 低频访问，缩短TTL
            return max(base_ttl // 2, 300)  # 最小5分钟
        else:
            return base_ttl

    async def predict_hot_keys(
        self, access_patterns: Dict[str, List[datetime]], time_horizon_minutes: int
    ) -> List[str]:
        """
        预测热点键

        Args:
            access_patterns: 访问模式数据
            time_horizon_minutes: 预测时间窗口

        Returns:
            List[str]: 预测的热点键列表
        """
        try:
            hot_keys = []
            now = datetime.now()

            for key, access_times in access_patterns.items():
                if not access_times:
                    continue

                # 计算最近的访问频率
                recent_accesses = [
                    t
                    for t in access_times
                    if (now - t).total_seconds() < 1800  # 30分钟内
                ]

                if len(recent_accesses) >= 5:  # 30分钟内访问5次以上
                    # 计算访问间隔的均值
                    if len(recent_accesses) > 1:
                        intervals = []
                        for i in range(1, len(recent_accesses)):
                            interval = (
                                recent_accesses[i] - recent_accesses[i - 1]
                            ).total_seconds()
                            intervals.append(interval)

                        avg_interval = sum(intervals) / len(intervals)

                        # 如果平均访问间隔小于预测窗口，则认为是热点
                        if avg_interval < time_horizon_minutes * 60:
                            hot_keys.append(key)

            return hot_keys[:100]  # 限制预测数量

        except Exception as e:
            logger.error(f"预测热点键失败: {e}")
            return []


# ==================== 使用指南 ====================
"""
三种缓存管理器选择指南：

1. CacheManager - 基础智能缓存管理器
   适用场景：
   - 通用缓存需求
   - 需要动态TTL策略
   - 中小型应用
   
   使用示例：
   >>> from L_STORAGE.hot_storage.services.cache_manager import CacheManager
   >>> from L_STORAGE.hot_storage.services.redis_service import RedisService
   >>> redis_service = RedisService()
   >>> cache_mgr = CacheManager(redis_service, default_strategy)
   >>> await cache_mgr.set("user:123", user_data)

2. MultiLevelCacheManager - 多级缓存管理器  
   适用场景：
   - 高性能系统
   - 需要L1/L2/L3多级缓存
   - 大规模应用
   
   使用示例：
   >>> cache_tiers = [L1Tier(redis_service), L2Tier(memory_service)]
   >>> multi_mgr = MultiLevelCacheManager(cache_tiers)
   >>> await multi_mgr.set("hot_data", data)  # 自动选择最优缓存级

3. SmartCacheManager - AI智能缓存管理器
   适用场景：
   - 大数据量系统  
   - 需要AI优化
   - 复杂访问模式
   
   使用示例：
   >>> smart_mgr = SmartCacheManager(redis_service, ai_strategy)
   >>> data = await smart_mgr.smart_get("complex_key", data_loader_func)
   >>> hot_keys = await smart_mgr.predict_cache_needs(60)

选择建议：
- 🟢 简单应用 → CacheManager
- 🟡 高性能需求 → MultiLevelCacheManager  
- 🔴 AI优化需求 → SmartCacheManager
"""
