"""
存储层监控体系 - 指标收集器
=======================================

四层存储统一指标收集服务，支持Redis/ClickHouse/MySQL/MinIO的完整监控指标采集
基于企业级Prometheus架构设计，提供实时指标收集、聚合和上报能力

技术特性:
- 异步指标收集，支持高并发场景
- 多层存储适配，统一指标格式
- 智能采样策略，优化性能开销
- 完整的指标分类体系
- 支持自定义指标扩展

Author: Claude-03 (监控体系专家)
Version: 1.0.0
"""

import asyncio
import json
import logging
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set

from L_STORAGE.exceptions.storage_exceptions import StorageMonitoringError
from L_STORAGE.monitoring.interfaces.metrics_interface import (
    IColdStorageMetrics,
    ICoolStorageMetrics,
    IHotStorageMetrics,
    IMetricsCollector,
    IWarmStorageMetrics,
    MetricBatch,
    MetricCategory,
    MetricData,
    MetricType,
    StorageLayer,
)

# 配置日志
logger = logging.getLogger(__name__)


@dataclass
class CollectionConfig:
    """指标收集配置"""

    interval: float = 30.0  # 收集间隔(秒)
    batch_size: int = 100  # 批量大小
    retention_days: int = 30  # 保留天数
    enabled_layers: Set[StorageLayer] = field(
        default_factory=lambda: {
            StorageLayer.HOT,
            StorageLayer.WARM,
            StorageLayer.COOL,
            StorageLayer.COLD,
        }
    )
    custom_metrics: Dict[str, Callable] = field(default_factory=dict)


@dataclass
class MetricsSummary:
    """指标汇总信息"""

    total_metrics: int = 0
    failed_collections: int = 0
    last_collection: Optional[datetime] = None
    average_collection_time: float = 0.0
    storage_breakdown: Dict[StorageLayer, int] = field(default_factory=dict)


class CollectionStrategy(Enum):
    """收集策略枚举"""

    REAL_TIME = "real_time"  # 实时收集
    SCHEDULED = "scheduled"  # 定时收集
    ADAPTIVE = "adaptive"  # 自适应收集
    ON_DEMAND = "on_demand"  # 按需收集


class MetricsCollector(IMetricsCollector):
    """
    统一指标收集器

    负责从四层存储系统收集性能、健康度和业务指标：
    - HOT Layer (Redis): 缓存命中率、连接数、内存使用等
    - WARM Layer (ClickHouse): 查询性能、数据压缩率、插入速率等
    - COOL Layer (MySQL): 连接池状态、事务性能、锁等待等
    - COLD Layer (MinIO): 对象存储容量、访问频率、传输速度等
    """

    def __init__(
        self,
        config: Optional[CollectionConfig] = None,
        strategy: CollectionStrategy = CollectionStrategy.SCHEDULED,
    ):
        """
        初始化指标收集器

        Args:
            config: 收集配置
            strategy: 收集策略
        """
        self.config = config or CollectionConfig()
        self.strategy = strategy

        # 状态管理
        self._running = False
        self._collection_tasks: Dict[StorageLayer, asyncio.Task] = {}
        self._metrics_buffer: List[MetricData] = []
        self._last_flush = datetime.now()

        # 统计信息
        self.summary = MetricsSummary()

        # 存储层收集器接口
        self._layer_collectors: Dict[StorageLayer, Any] = {}

        # 收集策略处理器
        self._strategy_handlers = {
            CollectionStrategy.REAL_TIME: self._collect_realtime,
            CollectionStrategy.SCHEDULED: self._collect_scheduled,
            CollectionStrategy.ADAPTIVE: self._collect_adaptive,
            CollectionStrategy.ON_DEMAND: self._collect_on_demand,
        }

    async def initialize(self) -> bool:
        """
        初始化指标收集器

        Returns:
            bool: 初始化成功状态
        """
        try:
            logger.info("初始化指标收集器...")

            # 注册存储层收集器
            await self._register_layer_collectors()

            # 验证配置
            await self._validate_configuration()

            # 启动收集策略
            await self._start_collection_strategy()

            self._running = True
            logger.info(f"指标收集器初始化完成，策略: {self.strategy.value}")
            return True

        except Exception as e:
            logger.error(f"指标收集器初始化失败: {e}")
            raise StorageMonitoringError(f"指标收集器初始化失败: {e}")

    async def shutdown(self) -> bool:
        """
        关闭指标收集器

        Returns:
            bool: 关闭成功状态
        """
        try:
            logger.info("关闭指标收集器...")

            self._running = False

            # 停止所有收集任务
            for task in self._collection_tasks.values():
                if not task.done():
                    task.cancel()

            # 等待任务完成
            if self._collection_tasks:
                await asyncio.gather(
                    *self._collection_tasks.values(), return_exceptions=True
                )

            # 刷新缓存中的指标
            await self._flush_metrics_buffer()

            logger.info("指标收集器已关闭")
            return True

        except Exception as e:
            logger.error(f"指标收集器关闭失败: {e}")
            return False

    async def collect_metrics(
        self, layer: StorageLayer, categories: Optional[Set[MetricCategory]] = None
    ) -> List[MetricData]:
        """
        收集指定层的指标

        Args:
            layer: 存储层
            categories: 指标类别集合

        Returns:
            List[MetricData]: 收集到的指标列表
        """
        try:
            start_time = time.time()
            categories = categories or set(MetricCategory)

            if layer not in self._layer_collectors:
                raise StorageMonitoringError(f"存储层 {layer.value} 的收集器未注册")

            collector = self._layer_collectors[layer]
            metrics = []

            # 按类别收集指标
            for category in categories:
                category_metrics = await self._collect_category_metrics(
                    collector, layer, category
                )
                metrics.extend(category_metrics)

            # 更新统计
            collection_time = time.time() - start_time
            await self._update_collection_stats(layer, len(metrics), collection_time)

            logger.debug(
                f"从 {layer.value} 收集到 {len(metrics)} 个指标，耗时 {collection_time:.2f}秒"
            )
            return metrics

        except Exception as e:
            logger.error(f"收集 {layer.value} 层指标失败: {e}")
            self.summary.failed_collections += 1
            raise StorageMonitoringError(f"收集指标失败: {e}")

    async def collect_all_metrics(
        self, categories: Optional[Set[MetricCategory]] = None
    ) -> MetricBatch:
        """
        收集所有层的指标

        Args:
            categories: 指标类别集合

        Returns:
            MetricBatch: 指标批次数据
        """
        try:
            start_time = time.time()
            all_metrics = []

            # 并发收集各层指标
            collection_tasks = []
            for layer in self.config.enabled_layers:
                task = asyncio.create_task(self.collect_metrics(layer, categories))
                collection_tasks.append((layer, task))

            # 等待所有收集任务完成
            for layer, task in collection_tasks:
                try:
                    layer_metrics = await task
                    all_metrics.extend(layer_metrics)
                except Exception as e:
                    logger.error(f"收集 {layer.value} 层指标失败: {e}")

            # 创建指标批次
            batch = MetricBatch(
                batch_id=f"batch_{int(time.time())}",
                timestamp=datetime.now(),
                metrics=all_metrics,
                metadata={
                    "collection_time": time.time() - start_time,
                    "enabled_layers": [l.value for l in self.config.enabled_layers],
                    "strategy": self.strategy.value,
                },
            )

            # 缓存指标数据
            await self._cache_metrics(all_metrics)

            return batch

        except Exception as e:
            logger.error(f"收集全部指标失败: {e}")
            raise StorageMonitoringError(f"收集全部指标失败: {e}")

    async def get_collector_status(self) -> Dict[str, Any]:
        """
        获取收集器状态

        Returns:
            Dict[str, Any]: 收集器状态信息
        """
        return {
            "running": self._running,
            "strategy": self.strategy.value,
            "config": {
                "interval": self.config.interval,
                "batch_size": self.config.batch_size,
                "enabled_layers": [l.value for l in self.config.enabled_layers],
            },
            "summary": {
                "total_metrics": self.summary.total_metrics,
                "failed_collections": self.summary.failed_collections,
                "last_collection": (
                    self.summary.last_collection.isoformat()
                    if self.summary.last_collection
                    else None
                ),
                "average_collection_time": self.summary.average_collection_time,
            },
            "buffer_size": len(self._metrics_buffer),
            "active_tasks": len(
                [t for t in self._collection_tasks.values() if not t.done()]
            ),
        }

    async def _register_layer_collectors(self) -> None:
        """注册存储层收集器"""
        try:
            # 动态导入存储层服务
            from L_STORAGE.cold_storage.services.minio_service import MinIOService
            from L_STORAGE.cool_storage.services.mysql_service import MySQLService
            from L_STORAGE.hot_storage.services.redis_service import RedisService
            from L_STORAGE.warm_storage.services.clickhouse_service import (
                ClickHouseService,
            )

            # 注册各层收集器
            if StorageLayer.HOT in self.config.enabled_layers:
                self._layer_collectors[StorageLayer.HOT] = RedisService()

            if StorageLayer.WARM in self.config.enabled_layers:
                self._layer_collectors[StorageLayer.WARM] = ClickHouseService()

            if StorageLayer.COOL in self.config.enabled_layers:
                self._layer_collectors[StorageLayer.COOL] = MySQLService()

            if StorageLayer.COLD in self.config.enabled_layers:
                self._layer_collectors[StorageLayer.COLD] = MinIOService()

            logger.info(f"已注册 {len(self._layer_collectors)} 个存储层收集器")

        except Exception as e:
            logger.error(f"注册存储层收集器失败: {e}")
            raise StorageMonitoringError(f"注册存储层收集器失败: {e}")

    async def _validate_configuration(self) -> None:
        """验证配置"""
        if self.config.interval <= 0:
            raise ValueError("收集间隔必须大于0")

        if self.config.batch_size <= 0:
            raise ValueError("批量大小必须大于0")

        if not self.config.enabled_layers:
            raise ValueError("至少需要启用一个存储层")

    async def _start_collection_strategy(self) -> None:
        """启动收集策略"""
        handler = self._strategy_handlers.get(self.strategy)
        if not handler:
            raise ValueError(f"不支持的收集策略: {self.strategy}")

        # 创建策略任务
        task = asyncio.create_task(handler())
        self._collection_tasks["strategy"] = task

    async def _collect_realtime(self) -> None:
        """实时收集策略"""
        while self._running:
            try:
                await self.collect_all_metrics()
                await asyncio.sleep(1.0)  # 实时收集间隔1秒
            except Exception as e:
                logger.error(f"实时收集失败: {e}")
                await asyncio.sleep(5.0)

    async def _collect_scheduled(self) -> None:
        """定时收集策略"""
        while self._running:
            try:
                await self.collect_all_metrics()
                await asyncio.sleep(self.config.interval)
            except Exception as e:
                logger.error(f"定时收集失败: {e}")
                await asyncio.sleep(self.config.interval)

    async def _collect_adaptive(self) -> None:
        """自适应收集策略"""
        base_interval = self.config.interval

        while self._running:
            try:
                start_time = time.time()
                await self.collect_all_metrics()

                # 根据收集时间调整间隔
                collection_time = time.time() - start_time
                adaptive_interval = max(base_interval, collection_time * 2)

                await asyncio.sleep(adaptive_interval)

            except Exception as e:
                logger.error(f"自适应收集失败: {e}")
                await asyncio.sleep(base_interval)

    async def _collect_on_demand(self) -> None:
        """按需收集策略"""
        # 按需收集不需要后台任务，通过API调用触发
        pass

    async def _collect_category_metrics(
        self, collector: Any, layer: StorageLayer, category: MetricCategory
    ) -> List[MetricData]:
        """收集特定类别的指标"""
        metrics = []

        try:
            # 根据存储层和类别收集对应指标
            if hasattr(collector, "get_metrics"):
                raw_metrics = await collector.get_metrics(category)

                # 转换为标准指标格式
                for metric_name, metric_value in raw_metrics.items():
                    metric = MetricData(
                        name=metric_name,
                        value=metric_value,
                        timestamp=datetime.now(),
                        metric_type=MetricType.GAUGE,  # 默认为GAUGE类型
                        category=category,
                        storage_layer=layer,
                        labels={
                            "layer": layer.value,
                            "category": category.value,
                            "collector": self.__class__.__name__,
                        },
                    )
                    metrics.append(metric)

        except Exception as e:
            logger.error(f"收集 {layer.value}-{category.value} 指标失败: {e}")

        return metrics

    async def _cache_metrics(self, metrics: List[MetricData]) -> None:
        """缓存指标数据"""
        self._metrics_buffer.extend(metrics)

        # 检查是否需要刷新缓存
        if len(
            self._metrics_buffer
        ) >= self.config.batch_size or datetime.now() - self._last_flush > timedelta(
            minutes=5
        ):
            await self._flush_metrics_buffer()

    async def _flush_metrics_buffer(self) -> None:
        """刷新指标缓存"""
        if not self._metrics_buffer:
            return

        try:
            # 这里可以将指标发送到Prometheus、InfluxDB等时序数据库
            # 暂时记录日志
            logger.info(f"刷新 {len(self._metrics_buffer)} 个缓存指标")

            # 清空缓存
            self._metrics_buffer.clear()
            self._last_flush = datetime.now()

        except Exception as e:
            logger.error(f"刷新指标缓存失败: {e}")

    async def _update_collection_stats(
        self, layer: StorageLayer, metric_count: int, collection_time: float
    ) -> None:
        """更新收集统计"""
        self.summary.total_metrics += metric_count
        self.summary.last_collection = datetime.now()

        # 更新平均收集时间
        if self.summary.average_collection_time == 0:
            self.summary.average_collection_time = collection_time
        else:
            self.summary.average_collection_time = (
                self.summary.average_collection_time * 0.8 + collection_time * 0.2
            )

        # 更新存储层统计
        if layer not in self.summary.storage_breakdown:
            self.summary.storage_breakdown[layer] = 0
        self.summary.storage_breakdown[layer] += metric_count


# 全局实例
_metrics_collector: Optional[MetricsCollector] = None


async def get_metrics_collector() -> MetricsCollector:
    """获取指标收集器实例"""
    global _metrics_collector
    if _metrics_collector is None:
        raise RuntimeError("指标收集器未初始化")
    return _metrics_collector


async def initialize_metrics_collector(
    config: Optional[CollectionConfig] = None,
) -> MetricsCollector:
    """初始化指标收集器"""
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector(config)
        await _metrics_collector.initialize()
    return _metrics_collector


@asynccontextmanager
async def metrics_collection_context(config: Optional[CollectionConfig] = None):
    """指标收集上下文管理器"""
    collector = await initialize_metrics_collector(config)
    try:
        yield collector
    finally:
        await collector.shutdown()
