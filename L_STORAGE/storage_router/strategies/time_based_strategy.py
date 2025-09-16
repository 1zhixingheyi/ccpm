#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-21 (兼职Claude-01 Redis专家)
Purpose: 基于时间的路由策略 - 智能时序数据分层存储
Dependencies: asyncio, logging, datetime
Status: Production

Description:
    实现基于时间的智能路由策略，根据数据的时间特征和访问模式，
    智能选择最优存储层。基于Redis专家经验优化实时数据路由。

Change History:
- v1.0 (2025-08-29): 初始版本，时间驱动的四层存储智能路由
"""

import asyncio
import logging
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional

from L_STORAGE.interfaces.storage_interface import StorageLayer
from L_STORAGE.storage_router.interfaces.routing_interface import (
    IRoutingStrategy,
    RoutingContext,
    RoutingDecision,
)
from L_STORAGE.storage_router.models.strategy_models import TimeBasedConfiguration


class TimeWindow(Enum):
    """时间窗口类型"""

    REAL_TIME = "real_time"  # 实时 (< 1分钟)
    RECENT = "recent"  # 最近 (1分钟 - 1小时)
    HOURLY = "hourly"  # 小时级 (1小时 - 1天)
    DAILY = "daily"  # 日级 (1天 - 1周)
    WEEKLY = "weekly"  # 周级 (1周 - 1个月)
    MONTHLY = "monthly"  # 月级 (1个月 - 1年)
    HISTORICAL = "historical"  # 历史 (> 1年)


@dataclass
class TimeBasedMetrics:
    """基于时间的度量指标"""

    data_age_seconds: float
    access_frequency_1h: int  # 1小时内访问次数
    access_frequency_24h: int  # 24小时内访问次数
    access_frequency_7d: int  # 7天内访问次数
    last_access_time: datetime
    creation_time: datetime

    # 时间模式分析
    is_real_time: bool = False
    is_time_series: bool = False
    has_regular_pattern: bool = False
    peak_access_hours: List[int] = None

    def get_time_window(self) -> TimeWindow:
        """获取时间窗口类型"""
        age_seconds = self.data_age_seconds

        if age_seconds < 60:
            return TimeWindow.REAL_TIME
        elif age_seconds < 3600:  # 1小时
            return TimeWindow.RECENT
        elif age_seconds < 86400:  # 1天
            return TimeWindow.HOURLY
        elif age_seconds < 604800:  # 1周
            return TimeWindow.DAILY
        elif age_seconds < 2592000:  # 1个月
            return TimeWindow.WEEKLY
        elif age_seconds < 31536000:  # 1年
            return TimeWindow.MONTHLY
        else:
            return TimeWindow.HISTORICAL


class TimeBasedRoutingStrategy(IRoutingStrategy):
    """
    基于时间的路由策略

    基于Claude-01 Redis专家经验，针对时间敏感数据实现智能路由：
    - 实时数据优先路由到HOT层(Redis)
    - 历史数据智能分层存储
    - 访问模式驱动的动态调整
    """

    def __init__(self, config: TimeBasedConfiguration):
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 时间窗口到存储层的默认映射 - 基于Redis专家经验
        self._default_time_layer_mapping = {
            TimeWindow.REAL_TIME: StorageLayer.HOT,  # Redis处理实时数据
            TimeWindow.RECENT: StorageLayer.HOT,  # Redis缓存近期数据
            TimeWindow.HOURLY: StorageLayer.WARM,  # ClickHouse处理小时级分析
            TimeWindow.DAILY: StorageLayer.WARM,  # ClickHouse处理日级聚合
            TimeWindow.WEEKLY: StorageLayer.COOL,  # MySQL处理周级数据
            TimeWindow.MONTHLY: StorageLayer.COOL,  # MySQL处理月级数据
            TimeWindow.HISTORICAL: StorageLayer.COLD,  # MinIO存储历史数据
        }

        # 访问频率权重配置
        self._frequency_weights = {
            "recent_1h": 0.5,  # 1小时内访问权重
            "recent_24h": 0.3,  # 24小时内访问权重
            "recent_7d": 0.2,  # 7天内访问权重
        }

        self.logger.info(f"时间路由策略初始化完成 - 配置: {config}")

    async def calculate_routing_score(
        self, context: RoutingContext, layer: StorageLayer
    ) -> float:
        """
        计算基于时间的路由评分

        Args:
            context: 路由上下文
            layer: 目标存储层

        Returns:
            float: 路由评分 (0-100)
        """
        try:
            # 提取时间相关度量
            time_metrics = self._extract_time_metrics(context)

            # 获取时间窗口
            time_window = time_metrics.get_time_window()

            # 基础评分 - 基于时间窗口匹配度
            base_score = self._calculate_time_window_score(time_window, layer)

            # 访问频率调整 - Redis专家经验优化
            frequency_score = self._calculate_frequency_score(time_metrics, layer)

            # 实时性要求调整
            real_time_score = self._calculate_real_time_score(time_metrics, layer)

            # 数据生命周期调整
            lifecycle_score = self._calculate_lifecycle_score(time_metrics, layer)

            # 峰值时段调整
            peak_time_score = self._calculate_peak_time_score(time_metrics, layer)

            # 综合评分计算
            total_score = (
                base_score * 0.4  # 40% 时间窗口匹配
                + frequency_score * 0.25  # 25% 访问频率
                + real_time_score * 0.20  # 20% 实时性要求
                + lifecycle_score * 0.10  # 10% 数据生命周期
                + peak_time_score * 0.05  # 5% 峰值时段调整
            )

            # 应用配置权重
            if self.config.enable_real_time_optimization and time_metrics.is_real_time:
                if layer == StorageLayer.HOT:
                    total_score *= 1.2  # Redis优化实时数据
                else:
                    total_score *= 0.8  # 其他层降权

            return max(0, min(100, total_score))

        except Exception as e:
            self.logger.error(f"计算时间路由评分失败: {e}")
            return 50.0  # 默认中等评分

    async def should_trigger_rebalancing(self, context: RoutingContext) -> bool:
        """
        判断是否应该触发重新平衡

        基于时间变化和访问模式变化判断是否需要数据迁移
        """
        try:
            time_metrics = self._extract_time_metrics(context)

            # 检查数据是否已经过时
            current_window = time_metrics.get_time_window()
            data_location = context.metadata.get("current_storage_layer")

            if data_location:
                current_layer = StorageLayer(data_location)
                optimal_layer = self._default_time_layer_mapping[current_window]

                # 如果当前层不是最优层，且差异较大，触发重新平衡
                if current_layer != optimal_layer:
                    priority_diff = abs(
                        list(StorageLayer).index(current_layer)
                        - list(StorageLayer).index(optimal_layer)
                    )

                    # 如果层级差异大于1，或者涉及实时数据，触发重新平衡
                    if priority_diff > 1 or time_metrics.is_real_time:
                        self.logger.info(
                            f"时间路由策略建议重新平衡: {current_layer.value} -> {optimal_layer.value}"
                        )
                        return True

            # 检查访问模式是否发生显著变化
            if self._has_access_pattern_changed(time_metrics):
                return True

            return False

        except Exception as e:
            self.logger.error(f"判断重新平衡失败: {e}")
            return False

    def get_strategy_name(self) -> str:
        """获取策略名称"""
        return "TimeBasedStrategy"

    def _extract_time_metrics(self, context: RoutingContext) -> TimeBasedMetrics:
        """提取时间相关度量指标"""
        metadata = context.metadata
        now = datetime.now()

        # 从上下文中提取时间信息
        creation_time = metadata.get("creation_time", now)
        if isinstance(creation_time, str):
            creation_time = datetime.fromisoformat(creation_time)

        last_access_time = metadata.get("last_access_time", now)
        if isinstance(last_access_time, str):
            last_access_time = datetime.fromisoformat(last_access_time)

        data_age = (now - creation_time).total_seconds()

        # 构建时间度量
        return TimeBasedMetrics(
            data_age_seconds=data_age,
            access_frequency_1h=metadata.get("access_count_1h", 0),
            access_frequency_24h=metadata.get("access_count_24h", 0),
            access_frequency_7d=metadata.get("access_count_7d", 0),
            last_access_time=last_access_time,
            creation_time=creation_time,
            is_real_time=metadata.get("is_real_time", False),
            is_time_series=metadata.get("is_time_series", False),
            has_regular_pattern=metadata.get("has_regular_pattern", False),
            peak_access_hours=metadata.get("peak_access_hours", []),
        )

    def _calculate_time_window_score(
        self, time_window: TimeWindow, layer: StorageLayer
    ) -> float:
        """计算时间窗口匹配评分"""
        optimal_layer = self._default_time_layer_mapping.get(
            time_window, StorageLayer.COOL
        )

        if layer == optimal_layer:
            return 100.0  # 完全匹配
        elif layer == StorageLayer.HOT and time_window in [
            TimeWindow.REAL_TIME,
            TimeWindow.RECENT,
        ]:
            return 90.0  # Redis适合处理新数据
        elif layer == StorageLayer.WARM and time_window in [
            TimeWindow.HOURLY,
            TimeWindow.DAILY,
        ]:
            return 85.0  # ClickHouse适合分析查询
        elif layer == StorageLayer.COOL and time_window in [
            TimeWindow.WEEKLY,
            TimeWindow.MONTHLY,
        ]:
            return 80.0  # MySQL适合结构化存储
        elif layer == StorageLayer.COLD and time_window == TimeWindow.HISTORICAL:
            return 75.0  # MinIO适合历史归档
        else:
            return 30.0  # 不匹配的情况

    def _calculate_frequency_score(
        self, metrics: TimeBasedMetrics, layer: StorageLayer
    ) -> float:
        """计算访问频率评分"""
        # 计算综合访问频率分数
        frequency_score = (
            metrics.access_frequency_1h * self._frequency_weights["recent_1h"]
            + metrics.access_frequency_24h * self._frequency_weights["recent_24h"]
            + metrics.access_frequency_7d * self._frequency_weights["recent_7d"]
        )

        # 根据访问频率和存储层特性评分
        if layer == StorageLayer.HOT:
            # Redis适合高频访问数据
            if frequency_score > 100:
                return 100.0
            elif frequency_score > 50:
                return 90.0
            elif frequency_score > 10:
                return 75.0
            else:
                return 40.0

        elif layer == StorageLayer.WARM:
            # ClickHouse适合中频分析查询
            if 20 <= frequency_score <= 100:
                return 90.0
            elif 10 <= frequency_score < 20:
                return 85.0
            elif frequency_score > 100:
                return 70.0  # 过高频率不如Redis
            else:
                return 60.0

        elif layer == StorageLayer.COOL:
            # MySQL适合低中频事务数据
            if 5 <= frequency_score <= 50:
                return 85.0
            elif frequency_score < 5:
                return 80.0
            else:
                return 60.0  # 高频数据不适合

        else:  # COLD层
            # MinIO适合低频归档数据
            if frequency_score < 5:
                return 90.0
            elif frequency_score < 20:
                return 70.0
            else:
                return 30.0  # 高频数据不适合归档

    def _calculate_real_time_score(
        self, metrics: TimeBasedMetrics, layer: StorageLayer
    ) -> float:
        """计算实时性要求评分"""
        if not metrics.is_real_time:
            return 70.0  # 非实时数据基础分

        # 实时数据的存储层偏好
        if layer == StorageLayer.HOT:
            return 100.0  # Redis最适合实时数据
        elif layer == StorageLayer.WARM:
            return 60.0  # ClickHouse可以处理实时数据但不如Redis
        elif layer == StorageLayer.COOL:
            return 40.0  # MySQL处理实时数据性能一般
        else:
            return 20.0  # MinIO不适合实时数据

    def _calculate_lifecycle_score(
        self, metrics: TimeBasedMetrics, layer: StorageLayer
    ) -> float:
        """计算数据生命周期评分"""
        age_hours = metrics.data_age_seconds / 3600

        if layer == StorageLayer.HOT:
            # Redis适合新鲜数据，随时间降权
            if age_hours < 1:
                return 100.0
            elif age_hours < 24:
                return 80.0
            elif age_hours < 168:  # 1周
                return 60.0
            else:
                return 30.0

        elif layer == StorageLayer.WARM:
            # ClickHouse适合中期数据分析
            if 1 <= age_hours <= 720:  # 1小时到30天
                return 90.0
            elif age_hours < 1:
                return 75.0
            elif age_hours <= 2160:  # 3个月
                return 80.0
            else:
                return 50.0

        elif layer == StorageLayer.COOL:
            # MySQL适合长期结构化数据
            if age_hours >= 24:
                return 85.0
            elif age_hours >= 1:
                return 75.0
            else:
                return 60.0

        else:  # COLD层
            # MinIO适合历史归档数据
            if age_hours >= 2160:  # 3个月以上
                return 95.0
            elif age_hours >= 720:  # 1个月以上
                return 80.0
            else:
                return 40.0

    def _calculate_peak_time_score(
        self, metrics: TimeBasedMetrics, layer: StorageLayer
    ) -> float:
        """计算峰值时段评分"""
        if not metrics.peak_access_hours:
            return 70.0  # 无峰值信息时的基础分

        current_hour = datetime.now().hour
        is_peak_time = current_hour in metrics.peak_access_hours

        if is_peak_time:
            # 峰值时段偏好高性能存储
            if layer == StorageLayer.HOT:
                return 100.0
            elif layer == StorageLayer.WARM:
                return 85.0
            else:
                return 60.0
        else:
            # 非峰值时段相对均衡
            return 75.0

    def _has_access_pattern_changed(self, metrics: TimeBasedMetrics) -> bool:
        """检查访问模式是否发生显著变化"""
        # 简化实现：检查最近访问频率是否异常
        recent_frequency = metrics.access_frequency_1h
        daily_average = (
            metrics.access_frequency_24h / 24 if metrics.access_frequency_24h > 0 else 0
        )

        # 如果最近1小时的访问频率是日均值的3倍以上，认为模式发生变化
        if daily_average > 0 and recent_frequency > daily_average * 3:
            return True

        # 如果最近访问时间距离现在超过预期时间窗口，也认为模式变化
        time_since_last_access = (
            datetime.now() - metrics.last_access_time
        ).total_seconds()
        expected_interval = 3600 / max(daily_average, 1)  # 预期访问间隔

        if time_since_last_access > expected_interval * 2:
            return True

        return False

    def __repr__(self) -> str:
        return f"TimeBasedRoutingStrategy(config={self.config})"
