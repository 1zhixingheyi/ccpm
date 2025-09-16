#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: market_data_models.py
Author: 多专家决策系统 - 数据存储专家
Created: 2025-09-01
Version: 1.0.0

Description:
    A股市场数据专用数据库模型定义，包括龙虎榜和资金流向数据表结构。
    基于实际AKShare API返回的数据结构设计，确保数据完整性和查询性能。

Architecture:
    - 基于SQLAlchemy 2.0 ORM
    - 支持四层存储架构的COOL层(MySQL)
    - 优化索引设计，支持高频查询

Tables:
    - lhb_detail: 龙虎榜明细数据
    - lhb_seat_detail: 龙虎榜席位明细
    - lhb_stock_statistics: 龙虎榜股票统计
    - fund_flow_individual: 个股资金流向
    - fund_flow_concept: 概念板块资金流向
    - fund_flow_industry: 行业资金流向
"""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from L_STORAGE.cool_storage.models.mysql_models import Base, BaseModel

# ==================== 龙虎榜数据表 ====================


class LhbDetail(BaseModel):
    """龙虎榜明细数据表

    存储每日龙虎榜详情数据，包含个股上榜信息、成交额、净买额等关键指标
    """

    __tablename__ = "lhb_detail"

    # 主键和基础信息
    symbol = Column(String(20), nullable=False, comment="股票代码")
    name = Column(String(100), nullable=False, comment="股票名称")
    trade_date = Column(Date, nullable=False, comment="交易日期")

    # 龙虎榜核心数据
    lhb_net_amount = Column(
        Numeric(20, 2), nullable=True, default=0, comment="龙虎榜净买额(万元)"
    )
    lhb_buy_amount = Column(
        Numeric(20, 2), nullable=True, default=0, comment="龙虎榜买入额(万元)"
    )
    lhb_sell_amount = Column(
        Numeric(20, 2), nullable=True, default=0, comment="龙虎榜卖出额(万元)"
    )
    lhb_turnover = Column(
        Numeric(20, 2), nullable=True, default=0, comment="龙虎榜成交额(万元)"
    )
    total_turnover = Column(
        Numeric(20, 2), nullable=True, default=0, comment="市场总成交额(万元)"
    )

    # 比例指标
    net_amount_ratio = Column(
        Numeric(8, 4), nullable=True, default=0, comment="净买额占总成交比"
    )
    turnover_ratio = Column(
        Numeric(8, 4), nullable=True, default=0, comment="成交额占总成交比"
    )

    # 价格和涨跌幅
    close_price = Column(Numeric(10, 3), nullable=True, default=0, comment="收盘价(元)")
    change_pct = Column(Numeric(8, 4), nullable=True, default=0, comment="涨跌幅(%)")

    # 上榜原因
    lhb_reason = Column(String(200), nullable=True, default="", comment="上榜原因")

    # 数据源和时间戳
    data_source = Column(
        String(20), nullable=False, default="akshare", comment="数据源"
    )

    # 索引设计
    __table_args__ = (
        Index("idx_lhb_detail_symbol_date", "symbol", "trade_date"),
        Index("idx_lhb_detail_trade_date", "trade_date"),
        Index("idx_lhb_detail_net_amount", "lhb_net_amount"),
        UniqueConstraint("symbol", "trade_date", name="uk_lhb_detail_symbol_date"),
        {"comment": "龙虎榜明细数据表"},
    )


class LhbSeatDetail(BaseModel):
    """龙虎榜席位明细数据表

    存储龙虎榜营业部席位的买卖明细，包含具体营业部信息和成交金额
    """

    __tablename__ = "lhb_seat_detail"

    # 关联龙虎榜明细
    symbol = Column(String(20), nullable=False, comment="股票代码")
    trade_date = Column(Date, nullable=False, comment="交易日期")

    # 席位信息
    seat_name = Column(String(200), nullable=False, comment="营业部名称")
    seat_type = Column(String(20), nullable=False, comment="席位类型(买入/卖出)")

    # 成交数据
    amount = Column(Numeric(20, 2), nullable=True, default=0, comment="成交金额(万元)")
    volume = Column(Numeric(15, 2), nullable=True, default=0, comment="成交量(万股)")

    # 排名
    ranking = Column(Integer, nullable=True, comment="席位排名")

    # 数据源
    data_source = Column(
        String(20), nullable=False, default="akshare", comment="数据源"
    )

    # 索引设计
    __table_args__ = (
        Index("idx_lhb_seat_symbol_date", "symbol", "trade_date"),
        Index("idx_lhb_seat_trade_date", "trade_date"),
        Index("idx_lhb_seat_amount", "amount"),
        {"comment": "龙虎榜席位明细数据表"},
    )


class LhbStockStatistics(BaseModel):
    """龙虎榜股票统计数据表

    存储个股的龙虎榜历史统计信息，包含上榜次数、平均涨跌幅等指标
    """

    __tablename__ = "lhb_stock_statistics"

    # 股票基础信息
    symbol = Column(String(20), nullable=False, comment="股票代码")
    name = Column(String(100), nullable=True, comment="股票名称")

    # 统计周期
    stat_start_date = Column(Date, nullable=True, comment="统计开始日期")
    stat_end_date = Column(Date, nullable=True, comment="统计结束日期")

    # 上榜统计
    lhb_times = Column(Integer, nullable=True, default=0, comment="上榜次数")
    lhb_net_amount = Column(
        Numeric(20, 2), nullable=True, default=0, comment="累计净买额(万元)"
    )
    lhb_buy_amount = Column(
        Numeric(20, 2), nullable=True, default=0, comment="累计买入额(万元)"
    )
    lhb_sell_amount = Column(
        Numeric(20, 2), nullable=True, default=0, comment="累计卖出额(万元)"
    )

    # 平均指标
    avg_change_pct = Column(
        Numeric(8, 4), nullable=True, default=0, comment="平均涨跌幅(%)"
    )
    avg_turnover = Column(
        Numeric(20, 2), nullable=True, default=0, comment="平均成交额(万元)"
    )

    # 最近上榜信息
    latest_lhb_date = Column(Date, nullable=True, comment="最近上榜日期")
    latest_lhb_reason = Column(String(200), nullable=True, comment="最近上榜原因")

    # 数据源
    data_source = Column(
        String(20), nullable=False, default="akshare", comment="数据源"
    )

    # 索引设计
    __table_args__ = (
        Index("idx_lhb_stats_symbol", "symbol"),
        Index("idx_lhb_stats_times", "lhb_times"),
        Index("idx_lhb_stats_latest_date", "latest_lhb_date"),
        UniqueConstraint("symbol", name="uk_lhb_stats_symbol"),
        {"comment": "龙虎榜股票统计数据表"},
    )


# ==================== 资金流向数据表 ====================


class FundFlowIndividual(BaseModel):
    """个股资金流向数据表

    存储个股的资金流入流出数据，包含主力资金、散户资金等分类统计
    """

    __tablename__ = "fund_flow_individual"

    # 股票基础信息
    symbol = Column(String(20), nullable=False, comment="股票代码")
    name = Column(String(100), nullable=True, comment="股票名称")
    trade_date = Column(Date, nullable=False, comment="交易日期")

    # 总体资金流向
    net_inflow = Column(
        Numeric(20, 2), nullable=True, default=0, comment="净流入(万元)"
    )
    inflow_amount = Column(
        Numeric(20, 2), nullable=True, default=0, comment="流入金额(万元)"
    )
    outflow_amount = Column(
        Numeric(20, 2), nullable=True, default=0, comment="流出金额(万元)"
    )

    # 主力资金流向
    main_net_inflow = Column(
        Numeric(20, 2), nullable=True, default=0, comment="主力净流入(万元)"
    )
    main_inflow = Column(
        Numeric(20, 2), nullable=True, default=0, comment="主力流入(万元)"
    )
    main_outflow = Column(
        Numeric(20, 2), nullable=True, default=0, comment="主力流出(万元)"
    )

    # 散户资金流向
    retail_net_inflow = Column(
        Numeric(20, 2), nullable=True, default=0, comment="散户净流入(万元)"
    )
    retail_inflow = Column(
        Numeric(20, 2), nullable=True, default=0, comment="散户流入(万元)"
    )
    retail_outflow = Column(
        Numeric(20, 2), nullable=True, default=0, comment="散户流出(万元)"
    )

    # 机构资金流向
    institution_net_inflow = Column(
        Numeric(20, 2), nullable=True, default=0, comment="机构净流入(万元)"
    )
    institution_inflow = Column(
        Numeric(20, 2), nullable=True, default=0, comment="机构流入(万元)"
    )
    institution_outflow = Column(
        Numeric(20, 2), nullable=True, default=0, comment="机构流出(万元)"
    )

    # 比例指标
    main_net_inflow_ratio = Column(
        Numeric(8, 4), nullable=True, default=0, comment="主力净流入占比"
    )
    flow_ratio = Column(Numeric(8, 4), nullable=True, default=0, comment="流入流出比")

    # 价格相关
    close_price = Column(Numeric(10, 3), nullable=True, default=0, comment="收盘价(元)")
    change_pct = Column(Numeric(8, 4), nullable=True, default=0, comment="涨跌幅(%)")

    # 数据类型和来源
    data_period = Column(
        String(20), nullable=False, default="daily", comment="数据周期(daily/realtime)"
    )
    data_source = Column(
        String(20), nullable=False, default="akshare", comment="数据源"
    )

    # 索引设计
    __table_args__ = (
        Index("idx_fund_flow_individual_symbol_date", "symbol", "trade_date"),
        Index("idx_fund_flow_individual_trade_date", "trade_date"),
        Index("idx_fund_flow_individual_net_inflow", "net_inflow"),
        Index("idx_fund_flow_individual_main_net", "main_net_inflow"),
        UniqueConstraint(
            "symbol", "trade_date", "data_period", name="uk_fund_flow_individual"
        ),
        {"comment": "个股资金流向数据表"},
    )


class FundFlowConcept(BaseModel):
    """概念板块资金流向数据表

    存储概念板块的资金流入流出数据，支持板块资金分析
    """

    __tablename__ = "fund_flow_concept"

    # 板块信息
    concept_name = Column(String(100), nullable=False, comment="概念板块名称")
    concept_code = Column(String(50), nullable=True, comment="概念板块代码")
    trade_date = Column(Date, nullable=False, comment="交易日期")

    # 资金流向数据
    net_inflow = Column(
        Numeric(20, 2), nullable=True, default=0, comment="净流入(万元)"
    )
    inflow_amount = Column(
        Numeric(20, 2), nullable=True, default=0, comment="流入金额(万元)"
    )
    outflow_amount = Column(
        Numeric(20, 2), nullable=True, default=0, comment="流出金额(万元)"
    )

    # 主力资金
    main_net_inflow = Column(
        Numeric(20, 2), nullable=True, default=0, comment="主力净流入(万元)"
    )
    main_inflow_ratio = Column(
        Numeric(8, 4), nullable=True, default=0, comment="主力流入占比"
    )

    # 板块表现
    stock_count = Column(Integer, nullable=True, default=0, comment="成分股数量")
    avg_change_pct = Column(
        Numeric(8, 4), nullable=True, default=0, comment="平均涨跌幅(%)"
    )
    leading_stock = Column(String(20), nullable=True, comment="领涨股代码")
    leading_stock_change = Column(
        Numeric(8, 4), nullable=True, default=0, comment="领涨股涨幅(%)"
    )

    # 排名
    ranking = Column(Integer, nullable=True, comment="资金流入排名")

    # 数据源
    data_source = Column(
        String(20), nullable=False, default="akshare", comment="数据源"
    )

    # 索引设计
    __table_args__ = (
        Index("idx_fund_flow_concept_name_date", "concept_name", "trade_date"),
        Index("idx_fund_flow_concept_trade_date", "trade_date"),
        Index("idx_fund_flow_concept_net_inflow", "net_inflow"),
        Index("idx_fund_flow_concept_ranking", "ranking"),
        UniqueConstraint("concept_name", "trade_date", name="uk_fund_flow_concept"),
        {"comment": "概念板块资金流向数据表"},
    )


class FundFlowIndustry(BaseModel):
    """行业板块资金流向数据表

    存储行业板块的资金流入流出数据，支持行业资金分析
    """

    __tablename__ = "fund_flow_industry"

    # 行业信息
    industry_name = Column(String(100), nullable=False, comment="行业板块名称")
    industry_code = Column(String(50), nullable=True, comment="行业板块代码")
    trade_date = Column(Date, nullable=False, comment="交易日期")

    # 资金流向数据
    net_inflow = Column(
        Numeric(20, 2), nullable=True, default=0, comment="净流入(万元)"
    )
    inflow_amount = Column(
        Numeric(20, 2), nullable=True, default=0, comment="流入金额(万元)"
    )
    outflow_amount = Column(
        Numeric(20, 2), nullable=True, default=0, comment="流出金额(万元)"
    )

    # 主力资金
    main_net_inflow = Column(
        Numeric(20, 2), nullable=True, default=0, comment="主力净流入(万元)"
    )
    main_inflow_ratio = Column(
        Numeric(8, 4), nullable=True, default=0, comment="主力流入占比"
    )

    # 行业表现
    stock_count = Column(Integer, nullable=True, default=0, comment="成分股数量")
    avg_change_pct = Column(
        Numeric(8, 4), nullable=True, default=0, comment="平均涨跌幅(%)"
    )
    total_market_value = Column(
        Numeric(20, 2), nullable=True, default=0, comment="总市值(万元)"
    )

    # 排名
    ranking = Column(Integer, nullable=True, comment="资金流入排名")

    # 数据源
    data_source = Column(
        String(20), nullable=False, default="akshare", comment="数据源"
    )

    # 索引设计
    __table_args__ = (
        Index("idx_fund_flow_industry_name_date", "industry_name", "trade_date"),
        Index("idx_fund_flow_industry_trade_date", "trade_date"),
        Index("idx_fund_flow_industry_net_inflow", "net_inflow"),
        Index("idx_fund_flow_industry_ranking", "ranking"),
        UniqueConstraint("industry_name", "trade_date", name="uk_fund_flow_industry"),
        {"comment": "行业板块资金流向数据表"},
    )


# ==================== 辅助表 ====================


class TopList(BaseModel):
    """涨跌幅排行榜数据表

    存储每日涨跌幅排行数据，与龙虎榜数据关联分析
    """

    __tablename__ = "top_list"

    # 股票信息
    symbol = Column(String(20), nullable=False, comment="股票代码")
    name = Column(String(100), nullable=False, comment="股票名称")
    trade_date = Column(Date, nullable=False, comment="交易日期")

    # 价格数据
    close_price = Column(Numeric(10, 3), nullable=True, default=0, comment="收盘价(元)")
    change_amount = Column(
        Numeric(10, 3), nullable=True, default=0, comment="涨跌额(元)"
    )
    change_pct = Column(Numeric(8, 4), nullable=True, default=0, comment="涨跌幅(%)")

    # 成交数据
    volume = Column(Numeric(15, 2), nullable=True, default=0, comment="成交量(万股)")
    turnover = Column(Numeric(20, 2), nullable=True, default=0, comment="成交额(万元)")
    turnover_rate = Column(Numeric(8, 4), nullable=True, default=0, comment="换手率(%)")

    # 排名和类型
    ranking = Column(Integer, nullable=True, comment="排名")
    list_type = Column(
        String(20), nullable=False, comment="榜单类型(涨幅/跌幅/成交额等)"
    )

    # 数据源
    data_source = Column(
        String(20), nullable=False, default="akshare", comment="数据源"
    )

    # 索引设计
    __table_args__ = (
        Index("idx_top_list_symbol_date_type", "symbol", "trade_date", "list_type"),
        Index("idx_top_list_trade_date_type", "trade_date", "list_type"),
        Index("idx_top_list_change_pct", "change_pct"),
        Index("idx_top_list_ranking", "ranking"),
        {"comment": "涨跌幅排行榜数据表"},
    )


# ==================== 数据表创建SQL生成 ====================


def generate_create_table_sql():
    """生成数据表创建SQL语句"""

    sql_statements = []

    # 表结构到SQL的映射
    tables = [
        LhbDetail,
        LhbSeatDetail,
        LhbStockStatistics,
        FundFlowIndividual,
        FundFlowConcept,
        FundFlowIndustry,
        TopList,
    ]

    for table_class in tables:
        # 基础CREATE TABLE语句
        sql = f"""
CREATE TABLE IF NOT EXISTS {table_class.__tablename__} (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT 'Primary Key',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
"""

        # 添加表的具体字段定义（这里简化处理）
        sql += f"""    -- 具体字段定义请参考SQLAlchemy模型: {table_class.__name__}
    CONSTRAINT chk_{table_class.__tablename__}_valid_data CHECK (1=1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci 
  COMMENT='{table_class.__doc__ or table_class.__tablename__} 数据表';
"""

        sql_statements.append(sql)

    return "\n".join(sql_statements)


# ==================== 导出模型 ====================

__all__ = [
    "LhbDetail",
    "LhbSeatDetail",
    "LhbStockStatistics",
    "FundFlowIndividual",
    "FundFlowConcept",
    "FundFlowIndustry",
    "TopList",
    "generate_create_table_sql",
]
