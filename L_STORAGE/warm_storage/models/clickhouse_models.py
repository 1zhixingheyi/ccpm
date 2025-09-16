#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (WARM存储层专用开发者)
Purpose: ClickHouse数据模型定义，支持高性能分析查询
Dependencies: pydantic>=2.0, clickhouse-sqlalchemy, pandas
Status: Development

Description:
    定义ClickHouse分析数据层的核心数据模型，包括市场数据、交易数据、
    分析数据模型，支持批量插入和高性能查询，响应时间<100ms。

Change History:
- v1.0 (2025-08-28): 初始版本，实现基础ClickHouse数据模型
"""

import time
import uuid
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, validator
from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String
from sqlalchemy.ext.declarative import declarative_base

# ClickHouse基础模型
ClickHouseBase = declarative_base()


class ClickHouseBaseModel(BaseModel):
    """ClickHouse数据模型基类，提供统一的验证和序列化"""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        populate_by_name=True,
        json_encoders={datetime: lambda v: v.isoformat(), Decimal: lambda v: float(v)},
    )

    # 通用字段
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="唯一标识符")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: Optional[datetime] = Field(None, description="更新时间")

    @validator("timestamp", "created_at", "updated_at", pre=True)
    def validate_datetime(cls, v):
        if isinstance(v, str):
            return datetime.fromisoformat(v.replace("Z", "+00:00"))
        return v

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式，适用于ClickHouse插入"""
        return self.model_dump(by_alias=True, exclude_none=True)

    @classmethod
    def from_clickhouse_row(cls, row: Dict[str, Any]):
        """从ClickHouse查询结果创建模型实例"""
        return cls(**row)


class DataTypeEnum(str, Enum):
    """数据类型枚举"""

    TICK = "tick"  # 逐笔数据
    MINUTE = "1min"  # 分钟数据
    HOUR = "1hour"  # 小时数据
    DAILY = "1day"  # 日线数据
    WEEKLY = "1week"  # 周线数据
    MONTHLY = "1month"  # 月线数据


class MarketDataModel(ClickHouseBaseModel):
    """市场行情数据模型 - ClickHouse表结构"""

    # 股票基础信息
    symbol: str = Field(
        description="股票代码", max_length=20, pattern=r"^\d{6}\.(SZ|SH)$"
    )
    name: str = Field(description="股票名称", max_length=100)
    exchange: str = Field(description="交易所", pattern=r"^(SZ|SH)$")

    # 价格数据 (高精度)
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
    pre_close: Decimal = Field(
        description="前收盘价", ge=0, max_digits=12, decimal_places=3
    )

    # 成交数据
    volume: int = Field(description="成交量", ge=0)
    amount: Decimal = Field(description="成交额", ge=0, max_digits=20, decimal_places=2)
    turnover_rate: Optional[float] = Field(None, description="换手率", ge=0, le=100)

    # 涨跌数据
    change_amount: Decimal = Field(
        description="涨跌金额", max_digits=12, decimal_places=3
    )
    change_rate: float = Field(description="涨跌幅", ge=-20, le=20)

    # 时间和数据类型
    trade_date: datetime = Field(description="交易日期")
    data_type: DataTypeEnum = Field(description="数据类型")

    # ClickHouse优化字段
    partition_key: str = Field(description="分区键，格式为YYYY-MM")
    order_key: str = Field(description="排序键，格式为symbol_timestamp")

    # 数据质量字段
    data_source: str = Field(description="数据源", max_length=50)
    data_quality: float = Field(default=1.0, description="数据质量分数", ge=0, le=1)
    is_validated: bool = Field(default=False, description="是否已验证")

    @validator("partition_key", pre=True, always=True)
    def generate_partition_key(cls, v, values):
        if "trade_date" in values:
            return values["trade_date"].strftime("%Y-%m")
        return v

    @validator("order_key", pre=True, always=True)
    def generate_order_key(cls, v, values):
        if "symbol" in values and "trade_date" in values:
            return (
                f"{values['symbol']}_{values['trade_date'].strftime('%Y%m%d_%H%M%S')}"
            )
        return v

    class Config:
        # ClickHouse表映射
        table_name = "market_data"
        partition_by = "partition_key"
        order_by = "order_key"
        engine = "MergeTree"


class TradeDataModel(ClickHouseBaseModel):
    """交易数据模型 - 记录所有交易执行数据"""

    # 交易标识
    trade_id: str = Field(description="交易ID", max_length=50)
    order_id: str = Field(description="订单ID", max_length=50)
    strategy_id: str = Field(description="策略ID", max_length=50)
    account_id: str = Field(description="账户ID", max_length=50)

    # 交易基础信息
    symbol: str = Field(
        description="股票代码", max_length=20, pattern=r"^\d{6}\.(SZ|SH)$"
    )
    side: str = Field(description="买卖方向", pattern=r"^(buy|sell)$")
    order_type: str = Field(description="订单类型", pattern=r"^(market|limit|stop)$")

    # 价格和数量
    price: Decimal = Field(
        description="成交价格", ge=0, max_digits=12, decimal_places=3
    )
    quantity: int = Field(description="成交数量", ge=0)
    filled_quantity: int = Field(description="已成交数量", ge=0)
    amount: Decimal = Field(
        description="成交金额", ge=0, max_digits=20, decimal_places=2
    )

    # 手续费和税费
    commission: Decimal = Field(
        default=Decimal("0"),
        description="手续费",
        ge=0,
        max_digits=12,
        decimal_places=3,
    )
    stamp_duty: Decimal = Field(
        default=Decimal("0"),
        description="印花税",
        ge=0,
        max_digits=12,
        decimal_places=3,
    )
    transfer_fee: Decimal = Field(
        default=Decimal("0"),
        description="过户费",
        ge=0,
        max_digits=12,
        decimal_places=3,
    )

    # 交易时间
    trade_time: datetime = Field(description="成交时间")
    order_time: datetime = Field(description="下单时间")

    # 交易状态
    status: str = Field(
        description="交易状态", pattern=r"^(filled|partial|cancelled|rejected)$"
    )
    remark: Optional[str] = Field(None, description="备注", max_length=200)

    # 绩效分析字段
    pnl: Optional[Decimal] = Field(
        None, description="盈亏", max_digits=20, decimal_places=2
    )
    return_rate: Optional[float] = Field(None, description="收益率")

    class Config:
        table_name = "trade_data"
        partition_by = "toYYYYMM(trade_time)"
        order_by = "(symbol, trade_time)"
        engine = "MergeTree"


class AnalyticsModel(ClickHouseBaseModel):
    """分析结果数据模型 - 存储各种分析计算结果"""

    # 分析标识
    analysis_id: str = Field(description="分析ID", max_length=50)
    symbol: str = Field(description="股票代码", max_length=20)
    analysis_type: str = Field(description="分析类型", max_length=50)

    # 分析参数
    period: str = Field(description="分析周期", max_length=20)
    start_time: datetime = Field(description="开始时间")
    end_time: datetime = Field(description="结束时间")

    # 分析结果 (JSON格式存储)
    result_data: Dict[str, Any] = Field(description="分析结果数据")
    metrics: Dict[str, float] = Field(description="关键指标")

    # 计算元数据
    computation_time: float = Field(description="计算耗时(秒)", ge=0)
    data_points: int = Field(description="数据点数量", ge=0)
    confidence_score: Optional[float] = Field(
        None, description="置信度分数", ge=0, le=1
    )

    # 分析师信息
    analyst: str = Field(description="分析师/算法", max_length=100)
    version: str = Field(description="算法版本", max_length=20)

    class Config:
        table_name = "analytics_data"
        partition_by = "toYYYYMM(start_time)"
        order_by = "(symbol, analysis_type, start_time)"
        engine = "MergeTree"


# 数据模型工厂
class ClickHouseModelFactory:
    """ClickHouse数据模型工厂类"""

    @staticmethod
    def create_market_data(
        symbol: str, prices: Dict[str, float], volume: int, trade_date: datetime
    ) -> MarketDataModel:
        """创建市场数据模型实例"""
        return MarketDataModel(
            symbol=symbol,
            open_price=Decimal(str(prices["open"])),
            high_price=Decimal(str(prices["high"])),
            low_price=Decimal(str(prices["low"])),
            close_price=Decimal(str(prices["close"])),
            volume=volume,
            trade_date=trade_date,
            data_type=DataTypeEnum.DAILY,
        )

    @staticmethod
    def create_trade_data(trade_info: Dict[str, Any]) -> TradeDataModel:
        """创建交易数据模型实例"""
        return TradeDataModel(**trade_info)

    @staticmethod
    def create_analytics_data(analysis_info: Dict[str, Any]) -> AnalyticsModel:
        """创建分析数据模型实例"""
        return AnalyticsModel(**analysis_info)


__all__ = [
    # 基础模型
    "ClickHouseBaseModel",
    "MarketDataModel",
    "TradeDataModel",
    "AnalyticsModel",
    # 枚举类
    "DataTypeEnum",
    # 工厂类
    "ClickHouseModelFactory",
]
