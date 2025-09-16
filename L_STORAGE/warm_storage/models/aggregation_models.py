#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (WARM存储层专用开发者)
Purpose: ClickHouse聚合数据模型定义
Dependencies: pydantic>=2.0, decimal
Status: Development

Description:
    定义ClickHouse中的各种聚合数据模型，支持日、周、月等不同周期的
    数据聚合，为量化分析和策略回测提供高效的聚合查询能力。

Change History:
- v1.0 (2025-08-28): 初始版本，实现聚合数据模型
"""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, validator

from L_STORAGE.warm_storage.models.clickhouse_models import ClickHouseBaseModel


class AggregationPeriodEnum(str, Enum):
    """聚合周期枚举"""

    MINUTE = "1min"  # 分钟级聚合
    HOUR = "1hour"  # 小时级聚合
    DAILY = "1day"  # 日级聚合
    WEEKLY = "1week"  # 周级聚合
    MONTHLY = "1month"  # 月级聚合
    QUARTERLY = "1quarter"  # 季度级聚合
    YEARLY = "1year"  # 年级聚合


class AggregationTypeEnum(str, Enum):
    """聚合类型枚举"""

    OHLCV = "ohlcv"  # 开高低收成交量
    VOLUME = "volume"  # 成交量聚合
    AMOUNT = "amount"  # 成交额聚合
    INDICATORS = "indicators"  # 技术指标聚合
    PERFORMANCE = "performance"  # 绩效聚合
    RISK = "risk"  # 风险聚合


class DailyAggregation(ClickHouseBaseModel):
    """日级聚合数据模型"""

    # 基础信息
    symbol: str = Field(description="股票代码", max_length=20)
    trade_date: date = Field(description="交易日期")

    # OHLCV数据
    open_price: Decimal = Field(
        description="开盘价", ge=0, max_digits=12, decimal_places=3
    )
    high_price: Decimal = Field(
        description="最高价", ge=0, max_digits=12, decimal_places=3
    )
    low_price: Decimal = Field(
        description="最低价", ge=0, max_digits=12, decimal_places=3
    )
    close_price: Decimal = Field(
        description="收盘价", ge=0, max_digits=12, decimal_places=3
    )

    # 成交数据
    volume: int = Field(description="总成交量", ge=0)
    amount: Decimal = Field(
        description="总成交额", ge=0, max_digits=20, decimal_places=2
    )
    trade_count: int = Field(description="成交笔数", ge=0)

    # 价格统计
    vwap: Decimal = Field(
        description="成交量加权平均价", ge=0, max_digits=12, decimal_places=3
    )
    price_change: Decimal = Field(
        description="涨跌金额", max_digits=12, decimal_places=3
    )
    price_change_pct: float = Field(description="涨跌幅", ge=-20, le=20)

    # 成交量统计
    volume_ratio: float = Field(description="量比", ge=0)
    turnover_rate: float = Field(description="换手率", ge=0, le=100)

    # 价格区间统计
    price_amplitude: float = Field(description="振幅", ge=0, le=100)
    upper_shadow_ratio: float = Field(description="上影线比例", ge=0, le=1)
    lower_shadow_ratio: float = Field(description="下影线比例", ge=0, le=1)
    real_body_ratio: float = Field(description="实体比例", ge=0, le=1)

    # 市场微观结构
    avg_spread: Decimal = Field(
        description="平均价差", ge=0, max_digits=10, decimal_places=4
    )
    market_impact: float = Field(description="市场冲击", ge=0)

    # 资金流向
    net_inflow: Decimal = Field(description="净流入", max_digits=20, decimal_places=2)
    large_order_ratio: float = Field(description="大单比例", ge=0, le=1)

    @validator("trade_date")
    def validate_trade_date(cls, v):
        """验证交易日期为工作日"""
        if v.weekday() >= 5:  # 0-6, Monday is 0
            raise ValueError("交易日期不能是周末")
        return v

    class Config:
        table_name = "daily_aggregation"
        partition_by = "toYYYYMM(trade_date)"
        order_by = "(symbol, trade_date)"
        engine = "ReplacingMergeTree(updated_at)"


class WeeklyAggregation(ClickHouseBaseModel):
    """周级聚合数据模型"""

    # 基础信息
    symbol: str = Field(description="股票代码", max_length=20)
    week_start: date = Field(description="周开始日期")
    week_end: date = Field(description="周结束日期")
    year: int = Field(description="年份", ge=2000, le=2050)
    week_number: int = Field(description="周数", ge=1, le=53)

    # 周级OHLCV
    week_open: Decimal = Field(
        description="周开盘价", ge=0, max_digits=12, decimal_places=3
    )
    week_high: Decimal = Field(
        description="周最高价", ge=0, max_digits=12, decimal_places=3
    )
    week_low: Decimal = Field(
        description="周最低价", ge=0, max_digits=12, decimal_places=3
    )
    week_close: Decimal = Field(
        description="周收盘价", ge=0, max_digits=12, decimal_places=3
    )

    # 周级统计
    total_volume: int = Field(description="周总成交量", ge=0)
    total_amount: Decimal = Field(
        description="周总成交额", ge=0, max_digits=25, decimal_places=2
    )
    avg_daily_volume: int = Field(description="日均成交量", ge=0)
    trading_days: int = Field(description="实际交易天数", ge=1, le=7)

    # 价格表现
    week_return: float = Field(description="周收益率", ge=-50, le=50)
    week_volatility: float = Field(description="周波动率", ge=0)
    max_intraday_drop: float = Field(description="周内最大跌幅", le=0)
    max_intraday_rise: float = Field(description="周内最大涨幅", ge=0)

    # 相对表现
    market_return: Optional[float] = Field(None, description="市场周收益率")
    sector_return: Optional[float] = Field(None, description="行业周收益率")
    relative_strength: Optional[float] = Field(None, description="相对强度")

    @validator("week_end")
    def validate_week_period(cls, v, values):
        """验证周期合理性"""
        if "week_start" in values:
            days_diff = (v - values["week_start"]).days
            if days_diff < 0 or days_diff > 7:
                raise ValueError("周期范围不合理")
        return v

    class Config:
        table_name = "weekly_aggregation"
        partition_by = "toYYYY(week_start)"
        order_by = "(symbol, year, week_number)"
        engine = "ReplacingMergeTree(updated_at)"


class MonthlyAggregation(ClickHouseBaseModel):
    """月级聚合数据模型"""

    # 基础信息
    symbol: str = Field(description="股票代码", max_length=20)
    year: int = Field(description="年份", ge=2000, le=2050)
    month: int = Field(description="月份", ge=1, le=12)
    month_start: date = Field(description="月开始日期")
    month_end: date = Field(description="月结束日期")

    # 月级OHLCV
    month_open: Decimal = Field(
        description="月开盘价", ge=0, max_digits=12, decimal_places=3
    )
    month_high: Decimal = Field(
        description="月最高价", ge=0, max_digits=12, decimal_places=3
    )
    month_low: Decimal = Field(
        description="月最低价", ge=0, max_digits=12, decimal_places=3
    )
    month_close: Decimal = Field(
        description="月收盘价", ge=0, max_digits=12, decimal_places=3
    )

    # 月级统计
    total_volume: int = Field(description="月总成交量", ge=0)
    total_amount: Decimal = Field(
        description="月总成交额", ge=0, max_digits=25, decimal_places=2
    )
    avg_daily_volume: int = Field(description="日均成交量", ge=0)
    trading_days: int = Field(description="实际交易天数", ge=1, le=31)

    # 月度表现
    month_return: float = Field(description="月收益率", ge=-80, le=200)
    month_volatility: float = Field(description="月波动率", ge=0)
    max_drawdown: float = Field(description="月内最大回撤", le=0)

    # 技术指标月末值
    ma20_month_end: Optional[Decimal] = Field(None, description="月末20日均线")
    rsi_month_end: Optional[float] = Field(None, description="月末RSI", ge=0, le=100)
    macd_month_end: Optional[float] = Field(None, description="月末MACD")

    # 基本面数据 (如果可用)
    pe_ratio: Optional[float] = Field(None, description="市盈率", ge=0)
    pb_ratio: Optional[float] = Field(None, description="市净率", ge=0)
    dividend_yield: Optional[float] = Field(None, description="股息率", ge=0)

    # 市场地位
    market_cap_rank: Optional[int] = Field(None, description="市值排名", ge=1)
    volume_rank: Optional[int] = Field(None, description="成交量排名", ge=1)
    performance_rank: Optional[int] = Field(None, description="表现排名", ge=1)

    @validator("month")
    def validate_month(cls, v):
        """验证月份有效性"""
        if v < 1 or v > 12:
            raise ValueError("月份必须在1-12之间")
        return v

    class Config:
        table_name = "monthly_aggregation"
        partition_by = "toYYYY(month_start)"
        order_by = "(symbol, year, month)"
        engine = "ReplacingMergeTree(updated_at)"


class CustomAggregation(ClickHouseBaseModel):
    """自定义聚合数据模型"""

    # 聚合配置
    aggregation_id: str = Field(description="聚合ID", max_length=50)
    aggregation_name: str = Field(description="聚合名称", max_length=100)
    period_type: AggregationPeriodEnum = Field(description="聚合周期类型")

    # 数据范围
    symbol_list: List[str] = Field(description="股票代码列表")
    start_time: datetime = Field(description="开始时间")
    end_time: datetime = Field(description="结束时间")

    # 聚合维度
    group_by_fields: List[str] = Field(description="分组字段")
    aggregate_fields: List[str] = Field(description="聚合字段")

    # 聚合结果
    aggregation_result: Dict[str, Any] = Field(description="聚合结果")
    record_count: int = Field(description="记录数", ge=0)

    # 计算信息
    computation_time: float = Field(description="计算时间(秒)", ge=0)
    memory_usage: Optional[float] = Field(None, description="内存使用(MB)", ge=0)

    # 质量控制
    data_completeness: float = Field(description="数据完整性", ge=0, le=1)
    anomaly_count: int = Field(default=0, description="异常数据数量", ge=0)

    class Config:
        table_name = "custom_aggregation"
        partition_by = "toYYYYMM(start_time)"
        order_by = "(aggregation_id, start_time)"
        engine = "MergeTree"


class AggregationStrategy(ClickHouseBaseModel):
    """聚合策略配置模型"""

    # 策略基础信息
    strategy_id: str = Field(description="策略ID", max_length=50)
    strategy_name: str = Field(description="策略名称", max_length=100)
    strategy_type: AggregationTypeEnum = Field(description="策略类型")

    # 执行配置
    trigger_condition: str = Field(description="触发条件", max_length=200)
    execution_frequency: str = Field(description="执行频率", max_length=50)
    batch_size: int = Field(description="批处理大小", ge=1, le=100000)

    # 数据范围配置
    lookback_period: int = Field(description="回看周期(天)", ge=1, le=3650)
    min_data_points: int = Field(description="最小数据点数", ge=1)

    # 输出配置
    output_table: str = Field(description="输出表名", max_length=100)
    retention_days: int = Field(description="保留天数", ge=1, le=3650)

    # 性能配置
    parallel_degree: int = Field(description="并行度", ge=1, le=32)
    memory_limit_mb: int = Field(description="内存限制(MB)", ge=100, le=32000)
    timeout_seconds: int = Field(description="超时时间(秒)", ge=30, le=3600)

    # 状态信息
    is_active: bool = Field(default=True, description="是否激活")
    last_execution: Optional[datetime] = Field(None, description="最后执行时间")
    next_execution: Optional[datetime] = Field(None, description="下次执行时间")

    # 执行统计
    total_executions: int = Field(default=0, description="总执行次数", ge=0)
    success_count: int = Field(default=0, description="成功次数", ge=0)
    failure_count: int = Field(default=0, description="失败次数", ge=0)
    avg_execution_time: Optional[float] = Field(None, description="平均执行时间", ge=0)

    @validator("success_count", "failure_count")
    def validate_execution_counts(cls, v, values):
        """验证执行统计数据一致性"""
        if "total_executions" in values:
            if v > values["total_executions"]:
                raise ValueError("成功/失败次数不能超过总执行次数")
        return v

    @property
    def success_rate(self) -> float:
        """计算成功率"""
        if self.total_executions == 0:
            return 0.0
        return self.success_count / self.total_executions

    class Config:
        table_name = "aggregation_strategies"
        partition_by = "toYYYY(created_at)"
        order_by = "(strategy_id, created_at)"
        engine = "ReplacingMergeTree(updated_at)"


class SectorAggregation(ClickHouseBaseModel):
    """行业聚合数据模型"""

    # 行业信息
    sector_code: str = Field(description="行业代码", max_length=20)
    sector_name: str = Field(description="行业名称", max_length=100)

    # 聚合统计
    stock_count: int = Field(description="行业股票数量", ge=1)
    total_market_cap: Decimal = Field(
        description="行业总市值", ge=0, max_digits=25, decimal_places=2
    )
    avg_market_cap: Decimal = Field(
        description="平均市值", ge=0, max_digits=20, decimal_places=2
    )

    # 价格表现
    sector_return: float = Field(description="行业收益率", ge=-100, le=1000)
    sector_volatility: float = Field(description="行业波动率", ge=0)
    median_return: float = Field(description="中位数收益率")

    # 成交活跃度
    total_volume: int = Field(description="行业总成交量", ge=0)
    total_amount: Decimal = Field(
        description="行业总成交额", ge=0, max_digits=25, decimal_places=2
    )
    avg_turnover_rate: float = Field(description="平均换手率", ge=0)

    # 估值指标
    avg_pe_ratio: Optional[float] = Field(None, description="平均市盈率", ge=0)
    avg_pb_ratio: Optional[float] = Field(None, description="平均市净率", ge=0)
    avg_roe: Optional[float] = Field(None, description="平均ROE", ge=-100, le=100)

    # 资金流向
    net_inflow: Decimal = Field(
        description="行业净流入", max_digits=25, decimal_places=2
    )
    institution_ratio: float = Field(description="机构资金占比", ge=0, le=1)

    # 排名信息
    performance_rank: int = Field(description="表现排名", ge=1)
    volume_rank: int = Field(description="成交量排名", ge=1)

    class Config:
        table_name = "sector_aggregation"
        partition_by = "toYYYYMM(timestamp)"
        order_by = "(sector_code, timestamp)"
        engine = "ReplacingMergeTree(updated_at)"


class PortfolioAggregation(ClickHouseBaseModel):
    """组合聚合数据模型"""

    # 组合基础信息
    portfolio_id: str = Field(description="组合ID", max_length=50)
    portfolio_name: str = Field(description="组合名称", max_length=100)
    manager_id: str = Field(description="管理员ID", max_length=50)

    # 组合配置
    total_value: Decimal = Field(
        description="组合总价值", ge=0, max_digits=20, decimal_places=2
    )
    cash_balance: Decimal = Field(
        description="现金余额", ge=0, max_digits=20, decimal_places=2
    )
    position_count: int = Field(description="持仓股票数量", ge=0)

    # 绩效指标
    portfolio_return: float = Field(description="组合收益率")
    benchmark_return: Optional[float] = Field(None, description="基准收益率")
    active_return: Optional[float] = Field(None, description="主动收益率")
    tracking_error: Optional[float] = Field(None, description="跟踪误差", ge=0)

    # 风险指标
    portfolio_beta: float = Field(description="组合贝塔")
    portfolio_volatility: float = Field(description="组合波动率", ge=0)
    value_at_risk: Decimal = Field(
        description="风险价值VaR", max_digits=20, decimal_places=2
    )
    max_drawdown: float = Field(description="最大回撤", le=0)

    # 归因分析
    stock_selection_return: Optional[float] = Field(None, description="选股收益")
    timing_return: Optional[float] = Field(None, description="择时收益")
    interaction_return: Optional[float] = Field(None, description="交互收益")

    # 交易统计
    total_trades: int = Field(description="总交易次数", ge=0)
    turnover_rate: float = Field(description="组合换手率", ge=0)

    class Config:
        table_name = "portfolio_aggregation"
        partition_by = "toYYYYMM(timestamp)"
        order_by = "(portfolio_id, timestamp)"
        engine = "ReplacingMergeTree(updated_at)"


# 聚合模型工厂
class AggregationModelFactory:
    """聚合模型工厂类"""

    @staticmethod
    def create_daily_aggregation(
        symbol: str, daily_data: Dict[str, Any]
    ) -> DailyAggregation:
        """创建日级聚合模型"""
        return DailyAggregation(symbol=symbol, **daily_data)

    @staticmethod
    def create_weekly_aggregation(
        symbol: str, week_data: Dict[str, Any]
    ) -> WeeklyAggregation:
        """创建周级聚合模型"""
        return WeeklyAggregation(symbol=symbol, **week_data)

    @staticmethod
    def create_monthly_aggregation(
        symbol: str, month_data: Dict[str, Any]
    ) -> MonthlyAggregation:
        """创建月级聚合模型"""
        return MonthlyAggregation(symbol=symbol, **month_data)

    @staticmethod
    def create_custom_aggregation(config: Dict[str, Any]) -> CustomAggregation:
        """创建自定义聚合模型"""
        return CustomAggregation(**config)


__all__ = [
    # 枚举类
    "AggregationPeriodEnum",
    "AggregationTypeEnum",
    # 聚合模型
    "DailyAggregation",
    "WeeklyAggregation",
    "MonthlyAggregation",
    "CustomAggregation",
    "SectorAggregation",
    "PortfolioAggregation",
    # 配置模型
    "AggregationStrategy",
    # 工厂类
    "AggregationModelFactory",
]
