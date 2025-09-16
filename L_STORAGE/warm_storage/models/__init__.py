#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (WARM存储层专用开发者)
Purpose: WARM存储层数据模型统一导出
Dependencies: pydantic>=2.0, clickhouse-sqlalchemy
Status: Development

Description:
    ClickHouse数据模型定义集合，包含市场数据模型、交易数据模型、
    分析模型和聚合模型，支持高性能分析查询。

Change History:
- v1.0 (2025-08-28): 初始版本，模型导出管理
"""

# 聚合数据模型
from L_STORAGE.warm_storage.models.aggregation_models import (
    AggregationStrategy,
    CustomAggregation,
    DailyAggregation,
    MonthlyAggregation,
    WeeklyAggregation,
)

# 分析专用模型
from L_STORAGE.warm_storage.models.analytics_models import (
    IndicatorAnalytics,
    KLineAnalytics,
    PerformanceMetrics,
    TechnicalIndicators,
    VolumeAnalytics,
)

# 基础ClickHouse模型
from L_STORAGE.warm_storage.models.clickhouse_models import (
    AnalyticsModel,
    ClickHouseBaseModel,
    MarketDataModel,
    TradeDataModel,
)

__all__ = [
    # 基础模型
    "ClickHouseBaseModel",
    "MarketDataModel",
    "TradeDataModel",
    "AnalyticsModel",
    # 分析模型
    "KLineAnalytics",
    "VolumeAnalytics",
    "IndicatorAnalytics",
    "TechnicalIndicators",
    "PerformanceMetrics",
    # 聚合模型
    "DailyAggregation",
    "WeeklyAggregation",
    "MonthlyAggregation",
    "CustomAggregation",
    "AggregationStrategy",
]
