#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (WARM存储层专用开发者)
Purpose: ClickHouse分析服务接口定义
Dependencies: abc, typing, datetime
Status: Development

Description:
    定义ClickHouse分析服务的标准接口，包括技术指标计算、统计分析、
    量化分析等功能接口，为上层服务提供统一的分析能力。

Change History:
- v1.0 (2025-08-28): 初始版本，定义分析服务接口
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from L_STORAGE.warm_storage.models.analytics_models import (
    IndicatorAnalytics,
    KLineAnalytics,
    PerformanceMetrics,
    RiskAnalytics,
    TechnicalIndicators,
    VolumeAnalytics,
)


class IAnalyticsService(ABC):
    """
    ClickHouse分析服务接口

    定义WARM存储层分析服务的标准接口，包括：
    - 技术指标计算接口
    - 统计分析接口
    - 量化分析接口
    - 风险分析接口
    """

    @abstractmethod
    async def initialize(self):
        """初始化分析服务"""
        pass

    # ===== 技术指标计算接口 =====

    @abstractmethod
    async def calculate_moving_averages(
        self,
        symbol: str,
        periods: List[int] = None,
        start_time: datetime = None,
        end_time: datetime = None,
    ) -> Dict[str, List[float]]:
        """
        计算移动平均线

        Args:
            symbol: 股票代码
            periods: 计算周期列表，默认[5,10,20,60]
            start_time: 开始时间
            end_time: 结束时间

        Returns:
            {'MA5': [...], 'MA10': [...], 'MA20': [...], 'MA60': [...]}
        """
        pass

    @abstractmethod
    async def calculate_macd(
        self,
        symbol: str,
        fast: int = 12,
        slow: int = 26,
        signal: int = 9,
        start_time: datetime = None,
        end_time: datetime = None,
    ) -> Dict[str, List[float]]:
        """
        计算MACD指标

        Args:
            symbol: 股票代码
            fast: 快线周期
            slow: 慢线周期
            signal: 信号线周期
            start_time: 开始时间
            end_time: 结束时间

        Returns:
            {'DIF': [...], 'DEA': [...], 'HISTOGRAM': [...]}
        """
        pass

    @abstractmethod
    async def calculate_rsi(
        self,
        symbol: str,
        period: int = 14,
        start_time: datetime = None,
        end_time: datetime = None,
    ) -> List[float]:
        """
        计算RSI相对强弱指数

        Args:
            symbol: 股票代码
            period: 计算周期
            start_time: 开始时间
            end_time: 结束时间

        Returns:
            RSI值列表
        """
        pass

    @abstractmethod
    async def calculate_bollinger_bands(
        self,
        symbol: str,
        period: int = 20,
        std_dev: float = 2.0,
        start_time: datetime = None,
        end_time: datetime = None,
    ) -> Dict[str, List[float]]:
        """
        计算布林带指标

        Args:
            symbol: 股票代码
            period: 计算周期
            std_dev: 标准差倍数
            start_time: 开始时间
            end_time: 结束时间

        Returns:
            {'upper': [...], 'middle': [...], 'lower': [...]}
        """
        pass

    @abstractmethod
    async def calculate_kline_analytics(
        self, symbol: str, period: str, start_time: datetime, end_time: datetime
    ) -> List[KLineAnalytics]:
        """
        计算K线分析数据

        Args:
            symbol: 股票代码
            period: K线周期
            start_time: 开始时间
            end_time: 结束时间

        Returns:
            K线分析数据列表
        """
        pass

    @abstractmethod
    async def calculate_volume_analytics(
        self, symbol: str, start_time: datetime, end_time: datetime
    ) -> List[VolumeAnalytics]:
        """
        计算成交量分析数据

        Args:
            symbol: 股票代码
            start_time: 开始时间
            end_time: 结束时间

        Returns:
            成交量分析数据列表
        """
        pass

    # ===== 统计分析接口 =====

    @abstractmethod
    async def calculate_correlation(
        self, symbols: List[str], period_days: int = 30
    ) -> pd.DataFrame:
        """
        计算股票相关性矩阵

        Args:
            symbols: 股票代码列表
            period_days: 分析周期天数

        Returns:
            相关性矩阵DataFrame
        """
        pass

    @abstractmethod
    async def calculate_volatility(
        self, symbol: str, period_days: int = 30
    ) -> Dict[str, float]:
        """
        计算波动率指标

        Args:
            symbol: 股票代码
            period_days: 分析周期天数

        Returns:
            {'volatility': 年化波动率, 'daily_volatility': 日波动率, ...}
        """
        pass

    @abstractmethod
    async def calculate_sector_analysis(
        self, sector_code: str, analysis_date: datetime = None
    ) -> Dict[str, Any]:
        """
        计算行业分析数据

        Args:
            sector_code: 行业代码
            analysis_date: 分析日期

        Returns:
            行业分析结果字典
        """
        pass

    # ===== 量化分析接口 =====

    @abstractmethod
    async def backtest_strategy(
        self, strategy_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        策略回测分析

        Args:
            strategy_config: 策略配置
                - symbol: 股票代码
                - start_date: 回测开始日期
                - end_date: 回测结束日期
                - params: 策略参数

        Returns:
            回测结果字典
        """
        pass

    @abstractmethod
    async def calculate_risk_metrics(
        self, symbol: str, portfolio_value: float = 1000000, period_days: int = 252
    ) -> RiskAnalytics:
        """
        计算风险指标

        Args:
            symbol: 股票代码
            portfolio_value: 组合价值
            period_days: 分析周期天数

        Returns:
            风险分析模型
        """
        pass

    # ===== 市场分析接口 =====

    @abstractmethod
    async def market_summary(self, analysis_date: datetime = None) -> Dict[str, Any]:
        """
        市场概况分析

        Args:
            analysis_date: 分析日期

        Returns:
            市场概况分析结果
        """
        pass

    # ===== 服务管理接口 =====

    @abstractmethod
    def get_service_metrics(self) -> Dict[str, Any]:
        """
        获取分析服务性能指标

        Returns:
            服务指标字典
        """
        pass


class IClickHouseAnalytics(ABC):
    """ClickHouse专用分析接口扩展"""

    @abstractmethod
    async def create_materialized_view(
        self, name: str, query: str, engine: str = "SummingMergeTree()"
    ) -> bool:
        """创建物化视图"""
        pass

    @abstractmethod
    async def optimize_table(self, table_name: str, partition: str = None) -> bool:
        """优化表性能"""
        pass

    @abstractmethod
    async def get_table_stats(self, table_name: str) -> Dict[str, Any]:
        """获取表统计信息"""
        pass

    @abstractmethod
    async def execute_complex_analytics(
        self, analysis_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """执行复杂分析计算"""
        pass


class IPerformanceAnalytics(ABC):
    """绩效分析专用接口"""

    @abstractmethod
    async def calculate_portfolio_performance(
        self, portfolio_id: str, start_date: datetime, end_date: datetime
    ) -> PerformanceMetrics:
        """计算组合绩效"""
        pass

    @abstractmethod
    async def calculate_strategy_performance(
        self, strategy_id: str, start_date: datetime, end_date: datetime
    ) -> PerformanceMetrics:
        """计算策略绩效"""
        pass

    @abstractmethod
    async def benchmark_comparison(
        self,
        target_id: str,
        benchmark_id: str,
        start_date: datetime,
        end_date: datetime,
    ) -> Dict[str, Any]:
        """基准比较分析"""
        pass

    @abstractmethod
    async def attribution_analysis(
        self, portfolio_id: str, start_date: datetime, end_date: datetime
    ) -> Dict[str, Any]:
        """绩效归因分析"""
        pass


class IRiskAnalytics(ABC):
    """风险分析专用接口"""

    @abstractmethod
    async def calculate_var(
        self, portfolio_id: str, confidence_level: float = 0.95, time_horizon: int = 1
    ) -> float:
        """计算风险价值VaR"""
        pass

    @abstractmethod
    async def calculate_cvar(
        self, portfolio_id: str, confidence_level: float = 0.95, time_horizon: int = 1
    ) -> float:
        """计算条件风险价值CVaR"""
        pass

    @abstractmethod
    async def stress_testing(
        self, portfolio_id: str, stress_scenarios: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """压力测试"""
        pass

    @abstractmethod
    async def monte_carlo_simulation(
        self, portfolio_id: str, simulation_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """蒙特卡罗模拟"""
        pass


__all__ = [
    "IAnalyticsService",
    "IClickHouseAnalytics",
    "IPerformanceAnalytics",
    "IRiskAnalytics",
]
