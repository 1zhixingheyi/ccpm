#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-21 (兼职Claude-01 Redis专家)
Purpose: 基于访问模式的路由策略 - 智能访问模式分层存储
Dependencies: asyncio, logging, statistics
Status: Production

Description:
    实现基于访问模式的智能路由策略，根据数据访问频率、访问方式、
    访问时间模式等特征，智能选择最优存储层。基于Redis专家经验
    优化高频访问数据路由。

Change History:
- v1.0 (2025-08-29): 初始版本，访问模式驱动的四层存储智能路由
"""

import asyncio
import logging
import statistics
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from L_STORAGE.interfaces.storage_interface import StorageLayer
from L_STORAGE.storage_router.interfaces.routing_interface import (
    IRoutingStrategy,
    RoutingContext,
    RoutingDecision,
)
from L_STORAGE.storage_router.models.strategy_models import AccessBasedConfiguration


class AccessPattern(Enum):
    """访问模式类型"""

    HIGH_FREQUENCY = "high_frequency"  # 高频访问 (>100次/小时)
    MEDIUM_FREQUENCY = "medium_frequency"  # 中频访问 (10-100次/小时)
    LOW_FREQUENCY = "low_frequency"  # 低频访问 (1-10次/小时)
    RARE_ACCESS = "rare_access"  # 罕见访问 (<1次/小时)
    BURST_ACCESS = "burst_access"  # 突发访问
    SEQUENTIAL_ACCESS = "sequential_access"  # 顺序访问
    RANDOM_ACCESS = "random_access"  # 随机访问
    BATCH_ACCESS = "batch_access"  # 批量访问


class AccessType(Enum):
    """访问类型"""

    READ_ONLY = "read_only"  # 只读访问
    WRITE_ONLY = "write_only"  # 只写访问
    READ_WRITE = "read_write"  # 读写混合
    READ_HEAVY = "read_heavy"  # 读为主
    WRITE_HEAVY = "write_heavy"  # 写为主


@dataclass
class AccessMetrics:
    """访问模式度量指标"""

    # 访问频率统计
    access_count_1h: int = 0
    access_count_24h: int = 0
    access_count_7d: int = 0
    access_count_30d: int = 0

    # 访问模式分析
    read_count: int = 0
    write_count: int = 0
    update_count: int = 0
    delete_count: int = 0

    # 访问时间模式
    access_times: List[datetime] = field(default_factory=list)
    peak_hours: List[int] = field(default_factory=list)
    access_intervals: List[float] = field(default_factory=list)

    # 访问大小模式
    avg_access_size: float = 0.0
    total_bytes_accessed: int = 0
    partial_access_ratio: float = 0.0  # 部分访问比例

    # 并发访问特征
    max_concurrent_access: int = 1
    avg_concurrent_access: float = 1.0

    # 缓存特征
    cache_hit_rate: float = 0.0
    cache_miss_count: int = 0

    def get_access_pattern(self) -> AccessPattern:
        """分析并返回访问模式"""
        if self.access_count_1h > 100:
            return AccessPattern.HIGH_FREQUENCY
        elif self.access_count_1h > 10:
            return AccessPattern.MEDIUM_FREQUENCY
        elif self.access_count_1h > 1:
            return AccessPattern.LOW_FREQUENCY
        else:
            # 进一步分析访问间隔
            if self.access_intervals:
                avg_interval = statistics.mean(self.access_intervals)
                if avg_interval < 60:  # 1分钟内
                    return AccessPattern.BURST_ACCESS
            return AccessPattern.RARE_ACCESS

    def get_access_type(self) -> AccessType:
        """分析并返回访问类型"""
        total_ops = (
            self.read_count + self.write_count + self.update_count + self.delete_count
        )
        if total_ops == 0:
            return AccessType.READ_ONLY  # 默认只读

        read_ratio = self.read_count / total_ops
        write_ratio = (
            self.write_count + self.update_count + self.delete_count
        ) / total_ops

        if write_ratio == 0:
            return AccessType.READ_ONLY
        elif read_ratio == 0:
            return AccessType.WRITE_ONLY
        elif read_ratio > 0.8:
            return AccessType.READ_HEAVY
        elif write_ratio > 0.8:
            return AccessType.WRITE_HEAVY
        else:
            return AccessType.READ_WRITE

    def get_frequency_per_hour(self) -> float:
        """获取每小时访问频率"""
        return self.access_count_1h

    def is_burst_pattern(self) -> bool:
        """判断是否为突发访问模式"""
        if not self.access_intervals or len(self.access_intervals) < 3:
            return False

        # 计算访问间隔的标准差
        std_dev = statistics.stdev(self.access_intervals)
        avg_interval = statistics.mean(self.access_intervals)

        # 如果标准差是平均值的2倍以上，认为是突发模式
        return std_dev > avg_interval * 2


class AccessBasedRoutingStrategy(IRoutingStrategy):
    """
    基于访问模式的路由策略

    基于Claude-01 Redis专家经验，针对不同访问模式实现智能路由：
    - 高频访问数据优先使用Redis
    - 只读数据优化分析存储
    - 突发访问智能缓存预热
    """

    def __init__(self, config: AccessBasedConfiguration):
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 访问模式到存储层的优化映射 - 基于Redis专家经验
        self._pattern_layer_mapping = {
            AccessPattern.HIGH_FREQUENCY: {
                StorageLayer.HOT: 100,  # Redis最适合高频访问
                StorageLayer.WARM: 60,  # ClickHouse次选
                StorageLayer.COOL: 30,  # MySQL勉强可用
                StorageLayer.COLD: 10,  # MinIO不适合
            },
            AccessPattern.MEDIUM_FREQUENCY: {
                StorageLayer.HOT: 85,  # Redis仍然很好
                StorageLayer.WARM: 90,  # ClickHouse最优
                StorageLayer.COOL: 70,  # MySQL适合
                StorageLayer.COLD: 40,  # MinIO可用
            },
            AccessPattern.LOW_FREQUENCY: {
                StorageLayer.HOT: 60,  # Redis资源有些浪费
                StorageLayer.WARM: 80,  # ClickHouse合适
                StorageLayer.COOL: 90,  # MySQL最优
                StorageLayer.COLD: 70,  # MinIO合适
            },
            AccessPattern.RARE_ACCESS: {
                StorageLayer.HOT: 30,  # Redis浪费资源
                StorageLayer.WARM: 50,  # ClickHouse可用
                StorageLayer.COOL: 70,  # MySQL合适
                StorageLayer.COLD: 95,  # MinIO最优
            },
            AccessPattern.BURST_ACCESS: {
                StorageLayer.HOT: 95,  # Redis处理突发最佳
                StorageLayer.WARM: 70,  # ClickHouse次选
                StorageLayer.COOL: 40,  # MySQL不太适合
                StorageLayer.COLD: 20,  # MinIO不适合
            },
            AccessPattern.SEQUENTIAL_ACCESS: {
                StorageLayer.HOT: 70,  # Redis支持但不是最优
                StorageLayer.WARM: 90,  # ClickHouse列存储优秀
                StorageLayer.COOL: 60,  # MySQL一般
                StorageLayer.COLD: 85,  # MinIO对象存储适合
            },
            AccessPattern.RANDOM_ACCESS: {
                StorageLayer.HOT: 100,  # Redis随机访问最快
                StorageLayer.WARM: 65,  # ClickHouse可用
                StorageLayer.COOL: 75,  # MySQL索引支持
                StorageLayer.COLD: 30,  # MinIO不太适合
            },
        }

        # 访问类型优化权重
        self._access_type_weights = {
            AccessType.READ_ONLY: {
                StorageLayer.HOT: 1.1,  # Redis读性能优秀
                StorageLayer.WARM: 1.2,  # ClickHouse读分析最优
                StorageLayer.COOL: 1.0,  # MySQL标准
                StorageLayer.COLD: 0.9,  # MinIO读性能一般
            },
            AccessType.WRITE_HEAVY: {
                StorageLayer.HOT: 1.2,  # Redis写性能优秀
                StorageLayer.WARM: 0.8,  # ClickHouse写性能一般
                StorageLayer.COOL: 1.1,  # MySQL事务写支持
                StorageLayer.COLD: 0.9,  # MinIO写性能中等
            },
            AccessType.READ_HEAVY: {
                StorageLayer.HOT: 1.15,  # Redis读性能很好
                StorageLayer.WARM: 1.25,  # ClickHouse读分析最优
                StorageLayer.COOL: 1.05,  # MySQL读性能中等
                StorageLayer.COLD: 0.85,  # MinIO读性能一般
            },
        }

        # 并发访问优化配置
        self._concurrency_thresholds = {
            StorageLayer.HOT: 1000,  # Redis支持高并发
            StorageLayer.WARM: 500,  # ClickHouse中等并发
            StorageLayer.COOL: 200,  # MySQL并发有限
            StorageLayer.COLD: 100,  # MinIO并发较低
        }

        self.logger.info(f"访问模式路由策略初始化完成 - 配置: {config}")

    async def calculate_routing_score(
        self, context: RoutingContext, layer: StorageLayer
    ) -> float:
        """
        计算基于访问模式的路由评分

        Args:
            context: 路由上下文
            layer: 目标存储层

        Returns:
            float: 路由评分 (0-100)
        """
        try:
            # 提取访问模式度量
            access_metrics = self._extract_access_metrics(context)

            # 获取访问模式和类型
            access_pattern = access_metrics.get_access_pattern()
            access_type = access_metrics.get_access_type()

            # 基础模式匹配评分
            base_score = self._calculate_pattern_match_score(access_pattern, layer)

            # 访问频率调整 - Redis专家经验
            frequency_score = self._calculate_frequency_score(access_metrics, layer)

            # 访问类型权重调整
            type_weight = self._access_type_weights.get(access_type, {}).get(layer, 1.0)

            # 缓存效率评分
            cache_score = self._calculate_cache_efficiency_score(access_metrics, layer)

            # 并发访问评分
            concurrency_score = self._calculate_concurrency_score(access_metrics, layer)

            # 访问时间模式评分
            temporal_score = self._calculate_temporal_pattern_score(
                access_metrics, layer
            )

            # 数据局部性评分
            locality_score = self._calculate_data_locality_score(access_metrics, layer)

            # 综合评分计算
            total_score = (
                base_score * 0.25  # 25% 模式匹配
                + frequency_score * 0.20  # 20% 访问频率
                + cache_score * 0.15  # 15% 缓存效率
                + concurrency_score * 0.15  # 15% 并发处理
                + temporal_score * 0.10  # 10% 时间模式
                + locality_score * 0.15  # 15% 数据局部性
            )

            # 应用访问类型权重
            total_score *= type_weight

            # 应用配置优化
            total_score = self._apply_access_optimizations(
                total_score, access_metrics, layer
            )

            return max(0, min(100, total_score))

        except Exception as e:
            self.logger.error(f"计算访问模式路由评分失败: {e}")
            return 50.0  # 默认中等评分

    async def should_trigger_rebalancing(self, context: RoutingContext) -> bool:
        """
        判断是否应该基于访问模式变化触发重新平衡
        """
        try:
            access_metrics = self._extract_access_metrics(context)
            current_layer = context.metadata.get("current_storage_layer")

            if not current_layer:
                return False

            current_layer = StorageLayer(current_layer)

            # 检查访问模式是否发生显著变化
            if self._has_access_pattern_changed(access_metrics, context):
                self.logger.info("检测到访问模式显著变化，触发重新平衡")
                return True

            # 检查缓存命中率是否过低
            if (
                access_metrics.cache_hit_rate < 0.7
                and current_layer != StorageLayer.HOT
                and access_metrics.get_frequency_per_hour() > 50
            ):
                self.logger.info(
                    f"缓存命中率过低({access_metrics.cache_hit_rate:.2f})且访问频率较高，"
                    "建议迁移到热存储"
                )
                return True

            # 检查并发访问是否超出当前层能力
            if access_metrics.max_concurrent_access > self._concurrency_thresholds.get(
                current_layer, 100
            ):
                self.logger.info(
                    f"并发访问({access_metrics.max_concurrent_access})超出"
                    f"{current_layer.value}层承载能力，触发重新平衡"
                )
                return True

            return False

        except Exception as e:
            self.logger.error(f"判断访问模式重新平衡失败: {e}")
            return False

    def get_strategy_name(self) -> str:
        """获取策略名称"""
        return "AccessBasedStrategy"

    def _extract_access_metrics(self, context: RoutingContext) -> AccessMetrics:
        """提取访问模式度量指标"""
        metadata = context.metadata

        # 解析访问时间列表
        access_times = []
        if "access_timestamps" in metadata:
            timestamps = metadata["access_timestamps"]
            if isinstance(timestamps, list):
                for ts in timestamps:
                    if isinstance(ts, str):
                        access_times.append(datetime.fromisoformat(ts))
                    elif isinstance(ts, datetime):
                        access_times.append(ts)

        # 计算访问间隔
        access_intervals = []
        if len(access_times) > 1:
            for i in range(1, len(access_times)):
                interval = (access_times[i] - access_times[i - 1]).total_seconds()
                access_intervals.append(interval)

        # 提取峰值访问小时
        peak_hours = metadata.get("peak_access_hours", [])
        if isinstance(peak_hours, str):
            peak_hours = [int(h) for h in peak_hours.split(",") if h.strip().isdigit()]

        return AccessMetrics(
            access_count_1h=metadata.get("access_count_1h", 0),
            access_count_24h=metadata.get("access_count_24h", 0),
            access_count_7d=metadata.get("access_count_7d", 0),
            access_count_30d=metadata.get("access_count_30d", 0),
            read_count=metadata.get("read_count", 0),
            write_count=metadata.get("write_count", 0),
            update_count=metadata.get("update_count", 0),
            delete_count=metadata.get("delete_count", 0),
            access_times=access_times,
            peak_hours=peak_hours,
            access_intervals=access_intervals,
            avg_access_size=metadata.get("avg_access_size", 0.0),
            total_bytes_accessed=metadata.get("total_bytes_accessed", 0),
            partial_access_ratio=metadata.get("partial_access_ratio", 0.0),
            max_concurrent_access=metadata.get("max_concurrent_access", 1),
            avg_concurrent_access=metadata.get("avg_concurrent_access", 1.0),
            cache_hit_rate=metadata.get("cache_hit_rate", 0.0),
            cache_miss_count=metadata.get("cache_miss_count", 0),
        )

    def _calculate_pattern_match_score(
        self, pattern: AccessPattern, layer: StorageLayer
    ) -> float:
        """计算访问模式匹配评分"""
        pattern_scores = self._pattern_layer_mapping.get(pattern, {})
        return pattern_scores.get(layer, 50.0)  # 默认中等评分

    def _calculate_frequency_score(
        self, metrics: AccessMetrics, layer: StorageLayer
    ) -> float:
        """计算访问频率评分 - Redis专家优化"""
        frequency_1h = metrics.get_frequency_per_hour()

        if layer == StorageLayer.HOT:
            # Redis - 频率越高评分越高
            if frequency_1h > 500:
                return 100.0
            elif frequency_1h > 100:
                return 95.0
            elif frequency_1h > 50:
                return 85.0
            elif frequency_1h > 10:
                return 70.0
            else:
                return 50.0

        elif layer == StorageLayer.WARM:
            # ClickHouse - 中高频最优
            if 20 <= frequency_1h <= 200:
                return 95.0
            elif 10 <= frequency_1h < 20:
                return 85.0
            elif frequency_1h > 200:
                return 80.0  # 可以处理但不如Redis
            else:
                return 60.0

        elif layer == StorageLayer.COOL:
            # MySQL - 中低频最优
            if 1 <= frequency_1h <= 50:
                return 90.0
            elif frequency_1h < 1:
                return 80.0
            elif frequency_1h <= 100:
                return 70.0
            else:
                return 50.0  # 高频不太适合

        else:  # COLD层
            # MinIO - 低频最优
            if frequency_1h < 5:
                return 95.0
            elif frequency_1h < 20:
                return 75.0
            else:
                return 40.0  # 高频不适合

    def _calculate_cache_efficiency_score(
        self, metrics: AccessMetrics, layer: StorageLayer
    ) -> float:
        """计算缓存效率评分"""
        cache_hit_rate = metrics.cache_hit_rate

        if layer == StorageLayer.HOT:
            # Redis就是缓存层，命中率很重要
            if cache_hit_rate > 0.9:
                return 100.0
            elif cache_hit_rate > 0.8:
                return 90.0
            elif cache_hit_rate > 0.6:
                return 75.0
            else:
                return 50.0

        elif layer == StorageLayer.WARM:
            # ClickHouse有内建缓存
            if cache_hit_rate > 0.7:
                return 85.0
            elif cache_hit_rate > 0.5:
                return 75.0
            else:
                return 65.0

        else:
            # 其他层对缓存依赖较小
            return 70.0

    def _calculate_concurrency_score(
        self, metrics: AccessMetrics, layer: StorageLayer
    ) -> float:
        """计算并发访问评分"""
        max_concurrency = metrics.max_concurrent_access
        threshold = self._concurrency_thresholds[layer]

        if max_concurrency <= threshold * 0.5:
            return 100.0  # 并发压力很小
        elif max_concurrency <= threshold * 0.8:
            return 90.0  # 并发压力中等
        elif max_concurrency <= threshold:
            return 75.0  # 并发压力较大但可承受
        elif max_concurrency <= threshold * 1.2:
            return 50.0  # 超出理想范围
        else:
            return 20.0  # 并发压力过大

    def _calculate_temporal_pattern_score(
        self, metrics: AccessMetrics, layer: StorageLayer
    ) -> float:
        """计算时间模式评分"""
        if not metrics.peak_hours:
            return 70.0  # 无峰值信息时的基础分

        current_hour = datetime.now().hour
        is_peak_time = current_hour in metrics.peak_hours

        if is_peak_time:
            # 峰值时段需要高性能存储
            if layer == StorageLayer.HOT:
                return 100.0
            elif layer == StorageLayer.WARM:
                return 80.0
            else:
                return 60.0
        else:
            # 非峰值时段可以使用较低成本存储
            if layer == StorageLayer.COLD:
                return 85.0
            elif layer == StorageLayer.COOL:
                return 80.0
            else:
                return 75.0

    def _calculate_data_locality_score(
        self, metrics: AccessMetrics, layer: StorageLayer
    ) -> float:
        """计算数据局部性评分"""
        partial_access_ratio = metrics.partial_access_ratio

        if layer == StorageLayer.HOT:
            # Redis适合全量小数据访问
            if partial_access_ratio < 0.2:
                return 95.0
            elif partial_access_ratio < 0.5:
                return 80.0
            else:
                return 60.0

        elif layer == StorageLayer.WARM:
            # ClickHouse列存储适合部分访问
            if partial_access_ratio > 0.6:
                return 95.0
            elif partial_access_ratio > 0.3:
                return 85.0
            else:
                return 75.0

        elif layer == StorageLayer.COLD:
            # MinIO适合大块顺序访问
            if partial_access_ratio < 0.3:
                return 90.0
            else:
                return 70.0

        else:  # COOL层
            return 75.0  # MySQL中等局部性

    def _apply_access_optimizations(
        self, base_score: float, metrics: AccessMetrics, layer: StorageLayer
    ) -> float:
        """应用访问优化配置"""
        adjusted_score = base_score

        # 突发访问优化
        if self.config.burst_optimization and metrics.is_burst_pattern():
            if layer == StorageLayer.HOT:
                adjusted_score *= 1.2  # Redis处理突发最佳
            else:
                adjusted_score *= 0.9

        # 高频访问优化
        if (
            self.config.high_frequency_optimization
            and metrics.get_frequency_per_hour() > 100
        ):
            if layer == StorageLayer.HOT:
                adjusted_score *= 1.15
            elif layer == StorageLayer.WARM:
                adjusted_score *= 1.05

        # 读优化配置
        if (
            self.config.read_optimization
            and metrics.get_access_type() == AccessType.READ_HEAVY
        ):
            if layer == StorageLayer.WARM:
                adjusted_score *= 1.1  # ClickHouse读分析优化

        return adjusted_score

    def _has_access_pattern_changed(
        self, metrics: AccessMetrics, context: RoutingContext
    ) -> bool:
        """检查访问模式是否发生显著变化"""
        # 从历史元数据中获取之前的访问模式
        historical_pattern = context.metadata.get("previous_access_pattern")
        current_pattern = metrics.get_access_pattern()

        if historical_pattern and historical_pattern != current_pattern.value:
            return True

        # 检查访问频率是否发生突变
        prev_frequency = context.metadata.get("previous_frequency_1h", 0)
        current_frequency = metrics.get_frequency_per_hour()

        if prev_frequency > 0:
            frequency_change_ratio = (
                abs(current_frequency - prev_frequency) / prev_frequency
            )
            if frequency_change_ratio > 0.5:  # 50%以上变化
                return True

        # 检查缓存命中率是否显著下降
        prev_hit_rate = context.metadata.get("previous_cache_hit_rate", 0)
        if prev_hit_rate > 0.8 and metrics.cache_hit_rate < 0.5:
            return True

        return False

    def __repr__(self) -> str:
        return f"AccessBasedRoutingStrategy(config={self.config})"
