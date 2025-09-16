#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (WARM存储层专用开发者)
Purpose: ClickHouse分析数据模型定义
Dependencies: pydantic>=2.0, numpy, pandas
Status: Development

Description:
    定义ClickHouse中存储的各种分析数据模型，包括K线分析、成交量分析、
    技术指标等，支持高性能量化分析和策略回测。

Change History:
- v1.0 (2025-08-28): 初始版本，实现分析数据模型
"""

import time
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, validator

from L_STORAGE.warm_storage.models.clickhouse_models import ClickHouseBaseModel


class IndicatorTypeEnum(str, Enum):
    """技术指标类型枚举"""

    MA = "moving_average"  # 移动平均线
    EMA = "exponential_ma"  # 指数移动平均
    MACD = "macd"  # MACD指标
    RSI = "rsi"  # 相对强弱指数
    BOLL = "bollinger_bands"  # 布林带
    KDJ = "kdj"  # KDJ随机指标
    VOL = "volume"  # 成交量指标
    OBV = "obv"  # 能量潮
    ATR = "atr"  # 平均真实波幅
    CCI = "cci"  # 顺势指标


class TrendDirectionEnum(str, Enum):
    """趋势方向枚举"""

    UP = "up"  # 上涨趋势
    DOWN = "down"  # 下跌趋势
    SIDEWAYS = "sideways"  # 横盘整理
    UNKNOWN = "unknown"  # 未知趋势


class KLineAnalytics(ClickHouseBaseModel):
    """K线分析数据模型"""

    # 基础信息
    symbol: str = Field(description="股票代码", max_length=20)
    period: str = Field(description="K线周期", max_length=10)

    # K线数据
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
    volume: int = Field(description="成交量", ge=0)
    amount: Decimal = Field(description="成交额", ge=0, max_digits=20, decimal_places=2)

    # 技术分析字段
    amplitude: float = Field(description="振幅", ge=0, le=100)
    change_rate: float = Field(description="涨跌幅", ge=-20, le=20)
    turnover_rate: Optional[float] = Field(None, description="换手率", ge=0, le=100)

    # 趋势分析
    trend_direction: TrendDirectionEnum = Field(description="趋势方向")
    trend_strength: float = Field(description="趋势强度", ge=0, le=100)
    support_level: Optional[Decimal] = Field(None, description="支撑位")
    resistance_level: Optional[Decimal] = Field(None, description="阻力位")

    # 形态识别
    pattern_type: Optional[str] = Field(None, description="K线形态类型", max_length=50)
    pattern_confidence: Optional[float] = Field(
        None, description="形态识别置信度", ge=0, le=1
    )

    # 缠中说禅分析 (CZSC)
    czsc_level: Optional[int] = Field(None, description="缠论级别", ge=1, le=5)
    czsc_trend: Optional[str] = Field(None, description="缠论趋势", max_length=20)

    class Config:
        table_name = "kline_analytics"
        partition_by = "toYYYYMM(timestamp)"
        order_by = "(symbol, period, timestamp)"
        engine = "ReplacingMergeTree"


class VolumeAnalytics(ClickHouseBaseModel):
    """成交量分析数据模型"""

    # 基础信息
    symbol: str = Field(description="股票代码", max_length=20)

    # 成交量数据
    volume: int = Field(description="成交量", ge=0)
    volume_ma5: float = Field(description="5日均量")
    volume_ma20: float = Field(description="20日均量")
    volume_ratio: float = Field(description="量比", ge=0)

    # 成交额数据
    amount: Decimal = Field(description="成交额", ge=0, max_digits=20, decimal_places=2)
    amount_ma5: Decimal = Field(
        description="5日均额", ge=0, max_digits=20, decimal_places=2
    )

    # 换手率分析
    turnover_rate: float = Field(description="换手率", ge=0, le=100)
    turnover_ma: float = Field(description="平均换手率", ge=0)

    # 主力资金分析
    large_order_ratio: float = Field(description="大单占比", ge=0, le=1)
    institution_volume: Optional[int] = Field(None, description="机构成交量", ge=0)
    retail_volume: Optional[int] = Field(None, description="散户成交量", ge=0)

    # 流入流出分析
    net_inflow: Decimal = Field(description="净流入", max_digits=20, decimal_places=2)
    buy_volume: int = Field(description="买入量", ge=0)
    sell_volume: int = Field(description="卖出量", ge=0)

    # 价格成交量关系
    price_volume_correlation: float = Field(description="价量相关性", ge=-1, le=1)
    volume_price_trend: TrendDirectionEnum = Field(description="量价趋势")

    class Config:
        table_name = "volume_analytics"
        partition_by = "toYYYYMM(timestamp)"
        order_by = "(symbol, timestamp)"
        engine = "MergeTree"


class IndicatorAnalytics(ClickHouseBaseModel):
    """技术指标分析数据模型"""

    # 基础信息
    symbol: str = Field(description="股票代码", max_length=20)
    indicator_type: IndicatorTypeEnum = Field(description="指标类型")
    period: int = Field(description="计算周期", ge=1, le=250)

    # 指标值 (支持多个数值)
    value1: Optional[float] = Field(None, description="主指标值")
    value2: Optional[float] = Field(None, description="副指标值")
    value3: Optional[float] = Field(None, description="第三指标值")

    # 指标信号
    signal: Optional[str] = Field(
        None, description="交易信号", pattern=r"^(buy|sell|hold)$"
    )
    signal_strength: Optional[float] = Field(None, description="信号强度", ge=0, le=100)

    # MACD专用字段
    macd_dif: Optional[float] = Field(None, description="MACD DIF值")
    macd_dea: Optional[float] = Field(None, description="MACD DEA值")
    macd_histogram: Optional[float] = Field(None, description="MACD柱状图")

    # 布林带专用字段
    boll_upper: Optional[Decimal] = Field(None, description="布林上轨")
    boll_middle: Optional[Decimal] = Field(None, description="布林中轨")
    boll_lower: Optional[Decimal] = Field(None, description="布林下轨")
    boll_width: Optional[float] = Field(None, description="布林带宽度")

    # KDJ专用字段
    k_value: Optional[float] = Field(None, description="K值", ge=0, le=100)
    d_value: Optional[float] = Field(None, description="D值", ge=0, le=100)
    j_value: Optional[float] = Field(None, description="J值")

    # 计算元数据
    calculation_time: datetime = Field(description="计算时间")
    data_quality: float = Field(default=1.0, description="数据质量", ge=0, le=1)

    @validator("signal")
    def validate_signal_with_strength(cls, v, values):
        if v and "signal_strength" in values:
            if values["signal_strength"] and values["signal_strength"] < 60:
                return "hold"  # 信号强度低于60时强制为hold
        return v

    class Config:
        table_name = "indicator_analytics"
        partition_by = "toYYYYMM(timestamp)"
        order_by = "(symbol, indicator_type, period, timestamp)"
        engine = "ReplacingMergeTree"


class TechnicalIndicators(ClickHouseBaseModel):
    """综合技术指标模型 - 汇总多个技术指标"""

    # 基础信息
    symbol: str = Field(description="股票代码", max_length=20)

    # 移动平均线
    ma5: Optional[Decimal] = Field(None, description="5日均线")
    ma10: Optional[Decimal] = Field(None, description="10日均线")
    ma20: Optional[Decimal] = Field(None, description="20日均线")
    ma60: Optional[Decimal] = Field(None, description="60日均线")

    # 指数移动平均
    ema12: Optional[Decimal] = Field(None, description="12日EMA")
    ema26: Optional[Decimal] = Field(None, description="26日EMA")

    # 相对强弱指数
    rsi6: Optional[float] = Field(None, description="6日RSI", ge=0, le=100)
    rsi12: Optional[float] = Field(None, description="12日RSI", ge=0, le=100)
    rsi24: Optional[float] = Field(None, description="24日RSI", ge=0, le=100)

    # 平均真实波幅
    atr14: Optional[float] = Field(None, description="14日ATR", ge=0)
    atr_ratio: Optional[float] = Field(None, description="ATR比率", ge=0)

    # 综合评分
    technical_score: float = Field(description="技术面评分", ge=0, le=100)
    trend_score: float = Field(description="趋势评分", ge=0, le=100)
    momentum_score: float = Field(description="动量评分", ge=0, le=100)

    # 更新频率控制
    update_frequency: str = Field(default="daily", description="更新频率")
    last_updated: datetime = Field(
        default_factory=datetime.now, description="最后更新时间"
    )

    class Config:
        table_name = "technical_indicators"
        partition_by = "toYYYYMM(timestamp)"
        order_by = "(symbol, timestamp)"
        engine = "ReplacingMergeTree(last_updated)"


class PerformanceMetrics(ClickHouseBaseModel):
    """绩效分析指标模型"""

    # 基础信息
    strategy_id: str = Field(description="策略ID", max_length=50)
    symbol: Optional[str] = Field(None, description="股票代码", max_length=20)
    period_start: datetime = Field(description="统计开始时间")
    period_end: datetime = Field(description="统计结束时间")

    # 收益指标
    total_return: Decimal = Field(
        description="总收益率", max_digits=10, decimal_places=4
    )
    annualized_return: Decimal = Field(
        description="年化收益率", max_digits=10, decimal_places=4
    )
    benchmark_return: Optional[Decimal] = Field(None, description="基准收益率")
    alpha: Optional[Decimal] = Field(None, description="阿尔法系数")
    beta: Optional[Decimal] = Field(None, description="贝塔系数")

    # 风险指标
    volatility: Decimal = Field(
        description="波动率", ge=0, max_digits=10, decimal_places=4
    )
    max_drawdown: Decimal = Field(
        description="最大回撤", le=0, max_digits=10, decimal_places=4
    )
    sharpe_ratio: Optional[Decimal] = Field(None, description="夏普比率")
    sortino_ratio: Optional[Decimal] = Field(None, description="索提诺比率")

    # 交易指标
    total_trades: int = Field(description="总交易次数", ge=0)
    win_rate: float = Field(description="胜率", ge=0, le=1)
    profit_loss_ratio: float = Field(description="盈亏比", ge=0)
    avg_profit: Decimal = Field(description="平均盈利", max_digits=15, decimal_places=2)
    avg_loss: Decimal = Field(description="平均亏损", max_digits=15, decimal_places=2)

    # 资金管理指标
    total_capital: Decimal = Field(
        description="总资金", ge=0, max_digits=20, decimal_places=2
    )
    used_capital: Decimal = Field(
        description="已用资金", ge=0, max_digits=20, decimal_places=2
    )
    capital_utilization: float = Field(description="资金利用率", ge=0, le=1)

    # 时间相关指标
    holding_period_avg: float = Field(description="平均持仓天数", ge=0)
    trade_frequency: float = Field(description="交易频率(次/天)", ge=0)

    @validator("win_rate")
    def validate_win_rate(cls, v):
        """验证胜率在合理范围内"""
        if v < 0 or v > 1:
            raise ValueError("胜率必须在0-1之间")
        return v

    @validator("total_trades")
    def validate_sufficient_trades(cls, v):
        """验证交易次数足够进行统计分析"""
        if v < 10:
            raise ValueError("交易次数过少，无法进行有效统计分析")
        return v

    class Config:
        table_name = "performance_metrics"
        partition_by = "toYYYYMM(period_start)"
        order_by = "(strategy_id, symbol, period_start)"
        engine = "ReplacingMergeTree(updated_at)"


class MarketSentimentAnalytics(ClickHouseBaseModel):
    """市场情绪分析模型"""

    # 基础信息
    symbol: str = Field(description="股票代码", max_length=20)

    # 情绪指标
    sentiment_score: float = Field(description="情绪评分", ge=-100, le=100)
    sentiment_trend: TrendDirectionEnum = Field(description="情绪趋势")

    # 资金流向
    main_inflow: Decimal = Field(
        description="主力资金流入", max_digits=20, decimal_places=2
    )
    retail_inflow: Decimal = Field(
        description="散户资金流入", max_digits=20, decimal_places=2
    )
    foreign_inflow: Optional[Decimal] = Field(
        None, description="外资流入", max_digits=20, decimal_places=2
    )

    # 市场关注度
    search_volume: Optional[int] = Field(None, description="搜索热度", ge=0)
    news_sentiment: Optional[float] = Field(None, description="新闻情绪", ge=-1, le=1)
    social_sentiment: Optional[float] = Field(
        None, description="社交媒体情绪", ge=-1, le=1
    )

    # 机构行为
    institution_buy_ratio: float = Field(description="机构买入比例", ge=0, le=1)
    block_trade_volume: int = Field(description="大宗交易量", ge=0)

    # 市场微观结构
    bid_ask_spread: Decimal = Field(
        description="买卖价差", ge=0, max_digits=12, decimal_places=4
    )
    market_impact: float = Field(description="市场冲击成本", ge=0)
    liquidity_score: float = Field(description="流动性评分", ge=0, le=100)

    class Config:
        table_name = "market_sentiment"
        partition_by = "toYYYYMM(timestamp)"
        order_by = "(symbol, timestamp)"
        engine = "ReplacingMergeTree(updated_at)"


class RiskAnalytics(ClickHouseBaseModel):
    """风险分析数据模型"""

    # 基础信息
    symbol: str = Field(description="股票代码", max_length=20)
    risk_type: str = Field(description="风险类型", max_length=50)

    # 市场风险
    beta: float = Field(description="贝塔系数")
    correlation_market: float = Field(description="与市场相关性", ge=-1, le=1)
    sector_correlation: float = Field(description="与行业相关性", ge=-1, le=1)

    # 波动性风险
    realized_volatility: float = Field(description="已实现波动率", ge=0)
    implied_volatility: Optional[float] = Field(None, description="隐含波动率", ge=0)
    volatility_rank: float = Field(description="波动率排名", ge=0, le=100)

    # 流动性风险
    avg_daily_volume: int = Field(description="日均成交量", ge=0)
    volume_volatility: float = Field(description="成交量波动率", ge=0)
    market_cap: Decimal = Field(
        description="市值", ge=0, max_digits=20, decimal_places=2
    )

    # 信用风险 (如适用)
    credit_rating: Optional[str] = Field(None, description="信用评级", max_length=10)
    debt_to_equity: Optional[float] = Field(None, description="资产负债比", ge=0)

    # 综合风险评分
    risk_score: float = Field(description="综合风险评分", ge=0, le=100)
    risk_level: str = Field(
        description="风险等级", pattern=r"^(low|medium|high|extreme)$"
    )

    # 风险预警
    risk_alerts: List[str] = Field(default=[], description="风险预警列表")
    last_risk_check: datetime = Field(description="最后风险检查时间")

    class Config:
        table_name = "risk_analytics"
        partition_by = "toYYYYMM(timestamp)"
        order_by = "(symbol, risk_type, timestamp)"
        engine = "ReplacingMergeTree(last_risk_check)"


# 分析数据工厂类
class AnalyticsModelFactory:
    """分析数据模型工厂"""

    @staticmethod
    def create_kline_analytics(
        symbol: str, kline_data: Dict[str, Any]
    ) -> KLineAnalytics:
        """创建K线分析模型"""
        return KLineAnalytics(symbol=symbol, **kline_data)

    @staticmethod
    def create_volume_analytics(
        symbol: str, volume_data: Dict[str, Any]
    ) -> VolumeAnalytics:
        """创建成交量分析模型"""
        return VolumeAnalytics(symbol=symbol, **volume_data)

    @staticmethod
    def create_indicator_analytics(
        symbol: str, indicator_data: Dict[str, Any]
    ) -> IndicatorAnalytics:
        """创建技术指标分析模型"""
        return IndicatorAnalytics(symbol=symbol, **indicator_data)


__all__ = [
    # 枚举类
    "IndicatorTypeEnum",
    "TrendDirectionEnum",
    # 分析模型
    "KLineAnalytics",
    "VolumeAnalytics",
    "IndicatorAnalytics",
    "TechnicalIndicators",
    "PerformanceMetrics",
    "MarketSentimentAnalytics",
    "RiskAnalytics",
    # 工厂类
    "AnalyticsModelFactory",
]
