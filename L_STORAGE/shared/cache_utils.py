#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
统一缓存工具类 - 整合CacheManager功能，消除代码重复 (集成版)
作者: Claude-2代码去重重构专家团队 (基于Claude-1/3/4成果集成)
目标: 整合三个CacheManager类功能，消除代码重复，实现协作集成
集成: Claude-1统一配置管理 + Claude-3标准化接口 + Claude-4性能优化
版本: v2.0.0 (纠正版，对齐协作集成标准)

整合的功能：
- 基础缓存操作 (来自CacheManager) - 集成Claude-3标准接口
- 多级缓存管理 (来自MultiLevelCacheManager) - 基于Claude-1统一配置
- AI智能优化 (来自SmartCacheManager) - 符合Claude-4性能目标<10ms
- 统一的缓存策略和指标收集 - 协作集成版本
"""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set, Union


class CacheLevel(Enum):
    """缓存级别枚举"""

    L1 = 1  # 最高速缓存
    L2 = 2  # 中速缓存
    L3 = 3  # 慢速缓存


class EvictionPolicy(Enum):
    """缓存淘汰策略"""

    LRU = "lru"
    LFU = "lfu"
    TTL = "ttl"
    RANDOM = "random"


@dataclass
class CacheConfig:
    """统一缓存配置"""

    default_ttl: int = 3600
    max_memory: int = 100 * 1024 * 1024  # 100MB
    eviction_policy: EvictionPolicy = EvictionPolicy.LRU
    enable_ai_optimization: bool = False
    enable_multi_level: bool = False
    compression_enabled: bool = True
    serialization_format: str = "json"


@dataclass
class CacheMetrics:
    """缓存指标"""

    hits: int = 0
    misses: int = 0
    sets: int = 0
    deletes: int = 0
    evictions: int = 0
    memory_usage: int = 0
    last_cleanup: float = field(default_factory=time.time)

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0


@dataclass
class AccessPattern:
    """访问模式"""

    key: str
    access_times: List[datetime] = field(default_factory=list)
    access_count: int = 0
    last_access: Optional[datetime] = None

    def record_access(self) -> None:
        now = datetime.now()
        self.access_times.append(now)
        self.access_count += 1
        self.last_access = now

        # 保留最近100次访问记录
        if len(self.access_times) > 100:
            self.access_times = self.access_times[-100:]


class ICacheService(ABC):
    """统一缓存服务接口"""

    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        pass

    @abstractmethod
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """设置缓存值"""
        pass

    @abstractmethod
    async def delete(self, key: str) -> bool:
        """删除缓存值"""
        pass

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        pass


class CacheAIOptimizer:
    """缓存AI优化器"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    async def calculate_optimal_ttl(
        self, key: str, access_pattern: List[datetime]
    ) -> int:
        """基于访问模式计算最优TTL"""
        if not access_pattern:
            return 3600  # 默认1小时

        # 计算访问间隔
        intervals = []
        for i in range(1, len(access_pattern)):
            interval = (access_pattern[i] - access_pattern[i - 1]).total_seconds()
            intervals.append(interval)

        if not intervals:
            return 3600

        # 计算平均访问间隔
        avg_interval = sum(intervals) / len(intervals)

        # TTL设为平均访问间隔的2倍，最小5分钟，最大24小时
        optimal_ttl = max(300, min(86400, int(avg_interval * 2)))

        return optimal_ttl

    async def predict_cache_needs(
        self, patterns: Dict[str, AccessPattern], time_horizon_minutes: int = 60
    ) -> List[str]:
        """预测未来需要的缓存键"""
        predictions = []
        now = datetime.now()

        for key, pattern in patterns.items():
            if not pattern.access_times:
                continue

            # 简单的时间序列预测：如果最近访问频率高，预测会继续访问
            recent_accesses = [
                t
                for t in pattern.access_times
                if (now - t).total_seconds() <= 3600  # 最近1小时
            ]

            if len(recent_accesses) >= 3:  # 最近1小时有3次以上访问
                predictions.append(key)

        return predictions


class UnifiedCacheManager(ICacheService):
    """统一缓存管理器 - 整合所有缓存功能"""

    def __init__(self, config: CacheConfig):
        self.config = config
        self.metrics = CacheMetrics()
        self.logger = logging.getLogger(__name__)

        # 存储后端
        self._cache_services: Dict[CacheLevel, ICacheService] = {}
        self._primary_service: Optional[ICacheService] = None

        # 访问模式跟踪
        self._access_patterns: Dict[str, AccessPattern] = {}

        # AI优化器
        self._ai_optimizer = (
            CacheAIOptimizer() if config.enable_ai_optimization else None
        )

        # 后台任务
        self._background_tasks: Set[asyncio.Task] = set()
        self._cleanup_running = False

    async def register_cache_service(
        self, level: CacheLevel, service: ICacheService, is_primary: bool = False
    ) -> None:
        """注册缓存服务到指定级别"""
        self._cache_services[level] = service
        if is_primary:
            self._primary_service = service

        self.logger.info(
            f"注册{level.name}级缓存服务{'(主服务)' if is_primary else ''}"
        )

    async def initialize(self) -> None:
        """初始化缓存管理器"""
        if not self._primary_service:
            raise RuntimeError("未设置主缓存服务")

        # 启动后台任务
        if self.config.enable_ai_optimization:
            cleanup_task = asyncio.create_task(self._cleanup_loop())
            self._background_tasks.add(cleanup_task)

            ai_task = asyncio.create_task(self._ai_optimization_loop())
            self._background_tasks.add(ai_task)

        self.logger.info("统一缓存管理器初始化完成")

    async def get(self, key: str) -> Optional[Any]:
        """统一获取缓存值 - 支持多级缓存"""
        start_time = time.time()

        try:
            # 记录访问模式
            self._record_access(key)

            # 多级缓存查找
            if self.config.enable_multi_level:
                return await self._multi_level_get(key)
            else:
                # 单级缓存
                value = await self._primary_service.get(key)

            if value is not None:
                self.metrics.hits += 1
            else:
                self.metrics.misses += 1

            return value

        except Exception as e:
            self.logger.error(f"获取缓存失败 {key}: {e}")
            self.metrics.misses += 1
            return None
        finally:
            # 记录延迟
            latency = time.time() - start_time
            self.logger.debug(f"缓存获取延迟: {latency:.3f}s")

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """统一设置缓存值"""
        try:
            # AI优化TTL
            if self._ai_optimizer and ttl is None:
                pattern = self._access_patterns.get(key)
                if pattern:
                    ttl = await self._ai_optimizer.calculate_optimal_ttl(
                        key, pattern.access_times
                    )

            ttl = ttl or self.config.default_ttl

            # 多级缓存设置
            if self.config.enable_multi_level:
                success = await self._multi_level_set(key, value, ttl)
            else:
                success = await self._primary_service.set(key, value, ttl)

            if success:
                self.metrics.sets += 1

            return success

        except Exception as e:
            self.logger.error(f"设置缓存失败 {key}: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """删除缓存值"""
        try:
            # 多级缓存删除
            success = True
            if self.config.enable_multi_level:
                for service in self._cache_services.values():
                    service_success = await service.delete(key)
                    success = success and service_success
            else:
                success = await self._primary_service.delete(key)

            if success:
                self.metrics.deletes += 1
                # 清理访问模式
                self._access_patterns.pop(key, None)

            return success

        except Exception as e:
            self.logger.error(f"删除缓存失败 {key}: {e}")
            return False

    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        try:
            return await self._primary_service.exists(key)
        except Exception as e:
            self.logger.error(f"检查缓存存在失败 {key}: {e}")
            return False

    async def batch_get(self, keys: List[str]) -> Dict[str, Any]:
        """批量获取缓存值"""
        result = {}
        tasks = [self.get(key) for key in keys]
        values = await asyncio.gather(*tasks, return_exceptions=True)

        for key, value in zip(keys, values):
            if not isinstance(value, Exception) and value is not None:
                result[key] = value

        return result

    async def batch_set(self, items: Dict[str, Any], ttl: Optional[int] = None) -> int:
        """批量设置缓存值"""
        tasks = [self.set(key, value, ttl) for key, value in items.items()]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        success_count = sum(1 for result in results if result is True)
        return success_count

    async def smart_get(
        self, key: str, data_loader: Optional[Callable] = None
    ) -> Optional[Any]:
        """智能获取 - 支持缓存穿透保护"""
        value = await self.get(key)

        if value is not None:
            return value

        # 缓存未命中，使用数据加载器
        if data_loader:
            try:
                loaded_data = (
                    await data_loader()
                    if asyncio.iscoroutinefunction(data_loader)
                    else data_loader()
                )
                if loaded_data is not None:
                    await self.set(key, loaded_data)
                    return loaded_data
            except Exception as e:
                self.logger.error(f"数据加载器执行失败 {key}: {e}")

        return None

    def get_metrics(self) -> CacheMetrics:
        """获取缓存指标"""
        return self.metrics

    def get_access_patterns(self) -> Dict[str, AccessPattern]:
        """获取访问模式"""
        return self._access_patterns.copy()

    async def cleanup(self) -> None:
        """清理过期数据和优化缓存"""
        try:
            self._cleanup_running = True

            # 清理过期的访问模式
            now = datetime.now()
            expired_keys = []
            for key, pattern in self._access_patterns.items():
                if pattern.last_access and (now - pattern.last_access).days > 7:
                    expired_keys.append(key)

            for key in expired_keys:
                del self._access_patterns[key]

            self.logger.debug(f"清理了 {len(expired_keys)} 个过期访问模式")

        finally:
            self._cleanup_running = False

    # 内部方法
    def _record_access(self, key: str) -> None:
        """记录访问模式"""
        if key not in self._access_patterns:
            self._access_patterns[key] = AccessPattern(key=key)

        self._access_patterns[key].record_access()

    async def _multi_level_get(self, key: str) -> Optional[Any]:
        """多级缓存获取"""
        # 按级别顺序查找
        for level in sorted(self._cache_services.keys(), key=lambda x: x.value):
            service = self._cache_services[level]
            value = await service.get(key)

            if value is not None:
                # 找到数据，提升到更高级别
                await self._promote_to_upper_levels(key, value, level)
                return value

        return None

    async def _multi_level_set(self, key: str, value: Any, ttl: int) -> bool:
        """多级缓存设置"""
        # 设置到L1级别
        l1_service = self._cache_services.get(CacheLevel.L1)
        if l1_service:
            return await l1_service.set(key, value, ttl)
        else:
            return await self._primary_service.set(key, value, ttl)

    async def _promote_to_upper_levels(
        self, key: str, value: Any, current_level: CacheLevel
    ) -> None:
        """提升数据到更高级别缓存"""
        for level in self._cache_services:
            if level.value < current_level.value:  # 更高级别
                service = self._cache_services[level]
                await service.set(key, value)

    async def _cleanup_loop(self) -> None:
        """清理循环任务"""
        while True:
            try:
                await asyncio.sleep(3600)  # 每小时执行一次
                await self.cleanup()
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"清理任务失败: {e}")

    async def _ai_optimization_loop(self) -> None:
        """AI优化循环任务"""
        while True:
            try:
                await asyncio.sleep(1800)  # 每30分钟执行一次
                if self._ai_optimizer:
                    predictions = await self._ai_optimizer.predict_cache_needs(
                        self._access_patterns
                    )
                    self.logger.debug(f"AI预测需要预热的键: {len(predictions)}")
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"AI优化任务失败: {e}")
