#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: trade_models.py
Author: Claude-03 (COOL Storage Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    交易相关数据模型定义，用于量化交易业务数据持久化。

    核心功能:
    - 交易订单模型
    - 持仓组合模型
    - 账户管理模型
    - 交易会话模型

Architecture:
    基于SQLAlchemy 2.0和BaseModel，支持完整的交易业务数据
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.mysql import DECIMAL
from sqlalchemy.orm import Mapped, mapped_column, relationship

from L_STORAGE.cool_storage.models.mysql_models import (
    BaseBusinessModel,
    StatusMixin,
    TimestampMixin,
)


class OrderType(str, Enum):
    """订单类型枚举"""

    MARKET = "market"  # 市价单
    LIMIT = "limit"  # 限价单
    STOP = "stop"  # 止损单
    STOP_LIMIT = "stop_limit"  # 止损限价单


class OrderSide(str, Enum):
    """订单方向枚举"""

    BUY = "buy"  # 买入
    SELL = "sell"  # 卖出


class OrderStatus(str, Enum):
    """订单状态枚举"""

    PENDING = "pending"  # 待提交
    SUBMITTED = "submitted"  # 已提交
    PARTIAL_FILLED = "partial_filled"  # 部分成交
    FILLED = "filled"  # 完全成交
    CANCELLED = "cancelled"  # 已撤销
    REJECTED = "rejected"  # 被拒绝
    EXPIRED = "expired"  # 已过期


class PositionType(str, Enum):
    """持仓类型枚举"""

    LONG = "long"  # 多头持仓
    SHORT = "short"  # 空头持仓


class Account(BaseBusinessModel):
    """账户模型"""

    __tablename__ = "accounts"

    # 账户基本信息
    account_name: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="账户名称"
    )
    account_type: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="账户类型"
    )
    broker_account_id: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="券商账户ID"
    )
    broker_name: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="券商名称"
    )

    # 资金信息
    total_balance: Mapped[Decimal] = mapped_column(
        DECIMAL(20, 8), nullable=False, default=0, comment="总资产"
    )
    available_balance: Mapped[Decimal] = mapped_column(
        DECIMAL(20, 8), nullable=False, default=0, comment="可用资金"
    )
    frozen_balance: Mapped[Decimal] = mapped_column(
        DECIMAL(20, 8), nullable=False, default=0, comment="冻结资金"
    )
    market_value: Mapped[Decimal] = mapped_column(
        DECIMAL(20, 8), nullable=False, default=0, comment="持仓市值"
    )

    # 风险参数
    risk_level: Mapped[str] = mapped_column(
        String(20), nullable=False, default="medium", comment="风险等级"
    )
    max_position_ratio: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.1, comment="最大单只股票仓位比例"
    )
    max_daily_loss_ratio: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.05, comment="最大日损失比例"
    )

    # 关联关系
    portfolios = relationship("Portfolio", back_populates="account", lazy="select")
    orders = relationship("Order", back_populates="account", lazy="select")
    positions = relationship("Position", back_populates="account", lazy="select")

    # 索引
    __table_args__ = (
        Index("idx_account_broker", "broker_name", "broker_account_id"),
        Index("idx_account_type", "account_type"),
        UniqueConstraint("broker_name", "broker_account_id", name="uk_broker_account"),
    )


class Portfolio(BaseBusinessModel, StatusMixin):
    """投资组合模型"""

    __tablename__ = "portfolios"

    # 组合基本信息
    portfolio_name: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="组合名称"
    )
    portfolio_code: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, comment="组合代码"
    )
    strategy_name: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="策略名称"
    )

    # 关联账户
    account_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("accounts.id"), nullable=False, comment="关联账户ID"
    )

    # 组合配置
    initial_capital: Mapped[Decimal] = mapped_column(
        DECIMAL(20, 8), nullable=False, comment="初始资金"
    )
    current_capital: Mapped[Decimal] = mapped_column(
        DECIMAL(20, 8), nullable=False, comment="当前资金"
    )
    max_positions: Mapped[int] = mapped_column(
        Integer, nullable=False, default=50, comment="最大持仓数"
    )

    # 绩效指标
    total_return: Mapped[Decimal] = mapped_column(
        DECIMAL(10, 6), nullable=False, default=0, comment="总收益率"
    )
    annualized_return: Mapped[Decimal] = mapped_column(
        DECIMAL(10, 6), nullable=False, default=0, comment="年化收益率"
    )
    max_drawdown: Mapped[Decimal] = mapped_column(
        DECIMAL(10, 6), nullable=False, default=0, comment="最大回撤"
    )
    sharpe_ratio: Mapped[Decimal] = mapped_column(
        DECIMAL(8, 4), nullable=False, default=0, comment="夏普比率"
    )

    # 关联关系
    account = relationship("Account", back_populates="portfolios", lazy="select")
    positions = relationship(
        "PortfolioPosition", back_populates="portfolio", lazy="select"
    )

    # 索引
    __table_args__ = (
        Index("idx_portfolio_account", "account_id"),
        Index("idx_portfolio_strategy", "strategy_name"),
        Index("idx_portfolio_code", "portfolio_code"),
    )


class Order(BaseBusinessModel, StatusMixin):
    """订单模型"""

    __tablename__ = "orders"

    # 订单基本信息
    order_id: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, comment="订单ID"
    )
    broker_order_id: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="券商订单ID"
    )

    # 关联信息
    account_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("accounts.id"), nullable=False, comment="账户ID"
    )
    portfolio_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("portfolios.id"), nullable=True, comment="组合ID"
    )

    # 交易标的
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, comment="股票代码")
    symbol_name: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="股票名称"
    )

    # 订单参数
    order_type: Mapped[str] = mapped_column(
        String(20), nullable=False, comment="订单类型"
    )
    order_side: Mapped[str] = mapped_column(
        String(10), nullable=False, comment="买卖方向"
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, comment="订单数量")
    price: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(10, 4), nullable=True, comment="订单价格"
    )

    # 执行信息
    filled_quantity: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="已成交数量"
    )
    average_price: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(10, 4), nullable=True, comment="成交均价"
    )
    commission: Mapped[Decimal] = mapped_column(
        DECIMAL(10, 4), nullable=False, default=0, comment="手续费"
    )

    # 时间信息
    submitted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="提交时间"
    )
    filled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="成交时间"
    )
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="撤销时间"
    )

    # 关联关系
    account = relationship("Account", back_populates="orders", lazy="select")
    portfolio = relationship("Portfolio", lazy="select")
    trades = relationship("Trade", back_populates="order", lazy="select")

    # 索引
    __table_args__ = (
        Index("idx_order_symbol", "symbol"),
        Index("idx_order_account", "account_id"),
        Index("idx_order_portfolio", "portfolio_id"),
        Index("idx_order_status", "status"),
        Index("idx_order_submitted", "submitted_at"),
        UniqueConstraint("order_id", name="uk_order_id"),
    )


class Trade(BaseBusinessModel):
    """成交记录模型"""

    __tablename__ = "trades"

    # 成交基本信息
    trade_id: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, comment="成交ID"
    )
    broker_trade_id: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="券商成交ID"
    )

    # 关联订单
    order_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("orders.id"), nullable=False, comment="关联订单ID"
    )
    account_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("accounts.id"), nullable=False, comment="账户ID"
    )

    # 成交标的
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, comment="股票代码")
    symbol_name: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="股票名称"
    )

    # 成交信息
    trade_side: Mapped[str] = mapped_column(
        String(10), nullable=False, comment="成交方向"
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, comment="成交数量")
    price: Mapped[Decimal] = mapped_column(
        DECIMAL(10, 4), nullable=False, comment="成交价格"
    )
    amount: Mapped[Decimal] = mapped_column(
        DECIMAL(20, 8), nullable=False, comment="成交金额"
    )

    # 费用信息
    commission: Mapped[Decimal] = mapped_column(
        DECIMAL(10, 4), nullable=False, default=0, comment="手续费"
    )
    stamp_tax: Mapped[Decimal] = mapped_column(
        DECIMAL(10, 4), nullable=False, default=0, comment="印花税"
    )
    transfer_fee: Mapped[Decimal] = mapped_column(
        DECIMAL(10, 4), nullable=False, default=0, comment="过户费"
    )
    total_fee: Mapped[Decimal] = mapped_column(
        DECIMAL(10, 4), nullable=False, default=0, comment="总费用"
    )

    # 成交时间
    trade_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, comment="成交时间"
    )

    # 关联关系
    order = relationship("Order", back_populates="trades", lazy="select")
    account = relationship("Account", lazy="select")

    # 索引
    __table_args__ = (
        Index("idx_trade_symbol", "symbol"),
        Index("idx_trade_account", "account_id"),
        Index("idx_trade_order", "order_id"),
        Index("idx_trade_time", "trade_time"),
        Index("idx_trade_amount", "amount"),
        UniqueConstraint("trade_id", name="uk_trade_id"),
    )


class Position(BaseBusinessModel, StatusMixin):
    """持仓模型"""

    __tablename__ = "positions"

    # 持仓基本信息
    account_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("accounts.id"), nullable=False, comment="账户ID"
    )
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, comment="股票代码")
    symbol_name: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="股票名称"
    )

    # 持仓数量和成本
    total_quantity: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="总持仓数量"
    )
    available_quantity: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="可用数量"
    )
    frozen_quantity: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="冻结数量"
    )

    # 成本信息
    average_cost: Mapped[Decimal] = mapped_column(
        DECIMAL(10, 4), nullable=False, default=0, comment="平均成本"
    )
    total_cost: Mapped[Decimal] = mapped_column(
        DECIMAL(20, 8), nullable=False, default=0, comment="总成本"
    )

    # 市值和盈亏
    current_price: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(10, 4), nullable=True, comment="当前价格"
    )
    market_value: Mapped[Decimal] = mapped_column(
        DECIMAL(20, 8), nullable=False, default=0, comment="市值"
    )
    unrealized_pnl: Mapped[Decimal] = mapped_column(
        DECIMAL(20, 8), nullable=False, default=0, comment="浮动盈亏"
    )
    realized_pnl: Mapped[Decimal] = mapped_column(
        DECIMAL(20, 8), nullable=False, default=0, comment="已实现盈亏"
    )

    # 持仓类型
    position_type: Mapped[str] = mapped_column(
        String(10), nullable=False, default="long", comment="持仓类型"
    )

    # 最后更新时间
    last_update_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, comment="最后更新时间"
    )

    # 关联关系
    account = relationship("Account", back_populates="positions", lazy="select")
    portfolio_positions = relationship(
        "PortfolioPosition", back_populates="position", lazy="select"
    )

    # 索引
    __table_args__ = (
        Index("idx_position_account_symbol", "account_id", "symbol"),
        Index("idx_position_symbol", "symbol"),
        Index("idx_position_account", "account_id"),
        Index("idx_position_update_time", "last_update_time"),
        UniqueConstraint("account_id", "symbol", name="uk_account_symbol_position"),
    )


class PortfolioPosition(BaseBusinessModel):
    """组合持仓关联模型"""

    __tablename__ = "portfolio_positions"

    # 关联信息
    portfolio_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("portfolios.id"), nullable=False, comment="组合ID"
    )
    position_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("positions.id"), nullable=False, comment="持仓ID"
    )

    # 组合内权重
    weight: Mapped[Decimal] = mapped_column(
        DECIMAL(8, 6), nullable=False, comment="组合内权重"
    )
    target_weight: Mapped[Decimal] = mapped_column(
        DECIMAL(8, 6), nullable=False, comment="目标权重"
    )

    # 分配数量
    allocated_quantity: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="分配数量"
    )
    target_quantity: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="目标数量"
    )

    # 关联关系
    portfolio = relationship("Portfolio", back_populates="positions", lazy="select")
    position = relationship(
        "Position", back_populates="portfolio_positions", lazy="select"
    )

    # 索引
    __table_args__ = (
        Index("idx_portfolio_position", "portfolio_id", "position_id"),
        UniqueConstraint("portfolio_id", "position_id", name="uk_portfolio_position"),
    )


class TradingSession(BaseBusinessModel, StatusMixin):
    """交易会话模型"""

    __tablename__ = "trading_sessions"

    # 会话基本信息
    session_name: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="会话名称"
    )
    session_type: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="会话类型"
    )  # live, simulation, backtest

    # 关联组合
    portfolio_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("portfolios.id"), nullable=False, comment="组合ID"
    )

    # 时间范围
    start_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, comment="开始时间"
    )
    end_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="结束时间"
    )

    # 会话配置
    risk_level: Mapped[str] = mapped_column(
        String(20), nullable=False, comment="风险等级"
    )
    max_positions: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="最大持仓数"
    )
    initial_capital: Mapped[Decimal] = mapped_column(
        DECIMAL(20, 8), nullable=False, comment="初始资金"
    )

    # 会话统计
    total_orders: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="总订单数"
    )
    filled_orders: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="成交订单数"
    )
    total_trades: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="总成交数"
    )

    # 盈亏统计
    realized_pnl: Mapped[Decimal] = mapped_column(
        DECIMAL(20, 8), nullable=False, default=0, comment="已实现盈亏"
    )
    unrealized_pnl: Mapped[Decimal] = mapped_column(
        DECIMAL(20, 8), nullable=False, default=0, comment="未实现盈亏"
    )
    total_commission: Mapped[Decimal] = mapped_column(
        DECIMAL(20, 8), nullable=False, default=0, comment="总手续费"
    )

    # 关联关系
    portfolio = relationship("Portfolio", lazy="select")

    # 索引
    __table_args__ = (
        Index("idx_session_portfolio", "portfolio_id"),
        Index("idx_session_type", "session_type"),
        Index("idx_session_time", "start_time", "end_time"),
        Index("idx_session_status", "status"),
    )
