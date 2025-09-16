#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: create_market_tables_simple.py
Author: Claude AI Assistant
Created: 2025-09-01
Version: 1.0.0

Description:
    简化版龙虎榜和资金流向数据库建表脚本
    直接包含模型定义，避免导入问题
"""

import asyncio
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Column, Integer, String, DateTime, Boolean, Text, 
    Float, Numeric, Date, ForeignKey, Index, UniqueConstraint,
    CheckConstraint, text, create_engine
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from sqlalchemy.exc import SQLAlchemyError

# 数据库配置
DATABASE_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '860721',
    'database': 'lianghua_mysql'
}

# SQLAlchemy基类
Base = declarative_base()


class BaseModel(Base):
    """所有MySQL模型的基类"""
    __abstract__ = True
    
    # 主键
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="主键ID")
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(),
        nullable=False,
        comment="创建时间"
    )
    
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False, 
        comment="更新时间"
    )


# === 龙虎榜相关表 ===

class LhbDetail(BaseModel):
    """龙虎榜明细数据表"""
    __tablename__ = 'lhb_detail'
    
    # 基础信息
    symbol = Column(String(20), nullable=False, comment='股票代码')
    name = Column(String(100), nullable=False, comment='股票名称')
    trade_date = Column(Date, nullable=False, comment='交易日期')
    
    # 龙虎榜数据
    lhb_net_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='龙虎榜净买额(万元)')
    lhb_buy_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='龙虎榜买入额(万元)')
    lhb_sell_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='龙虎榜卖出额(万元)')
    
    # 市场数据
    close_price = Column(Numeric(10, 3), nullable=True, comment='收盘价')
    change_rate = Column(Numeric(8, 4), nullable=True, comment='涨跌幅(%)')
    turnover_rate = Column(Numeric(8, 4), nullable=True, comment='换手率(%)')
    total_market_cap = Column(Numeric(20, 2), nullable=True, comment='总市值(万元)')
    
    # 上榜原因
    list_reason = Column(String(200), nullable=True, comment='上榜原因')
    
    # 索引
    __table_args__ = (
        Index('idx_symbol_date', 'symbol', 'trade_date'),
        Index('idx_trade_date', 'trade_date'),
        Index('idx_lhb_net_amount', 'lhb_net_amount'),
        {'comment': '龙虎榜明细数据表'}
    )


class LhbSeatDetail(BaseModel):
    """龙虎榜席位明细表"""
    __tablename__ = 'lhb_seat_detail'
    
    # 关联信息
    symbol = Column(String(20), nullable=False, comment='股票代码')
    trade_date = Column(Date, nullable=False, comment='交易日期')
    
    # 席位信息
    seat_name = Column(String(200), nullable=False, comment='席位名称')
    seat_type = Column(String(50), nullable=True, comment='席位类型')
    
    # 交易数据
    buy_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='买入额(万元)')
    sell_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='卖出额(万元)')
    net_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='净买额(万元)')
    
    # 排名
    buy_rank = Column(Integer, nullable=True, comment='买入排名')
    sell_rank = Column(Integer, nullable=True, comment='卖出排名')
    
    # 索引
    __table_args__ = (
        Index('idx_symbol_date_seat', 'symbol', 'trade_date'),
        Index('idx_seat_name', 'seat_name'),
        Index('idx_net_amount', 'net_amount'),
        {'comment': '龙虎榜席位明细表'}
    )


class LhbStockStatistics(BaseModel):
    """龙虎榜股票统计表"""
    __tablename__ = 'lhb_stock_statistics'
    
    # 基础信息
    symbol = Column(String(20), nullable=False, comment='股票代码')
    name = Column(String(100), nullable=False, comment='股票名称')
    
    # 统计周期
    period_start = Column(Date, nullable=False, comment='统计开始日期')
    period_end = Column(Date, nullable=False, comment='统计结束日期')
    
    # 统计数据
    lhb_times = Column(Integer, nullable=True, default=0, comment='上榜次数')
    total_buy_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='总买入额(万元)')
    total_sell_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='总卖出额(万元)')
    net_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='净买额(万元)')
    
    # 累计涨跌幅
    cumulative_return = Column(Numeric(10, 4), nullable=True, comment='累计涨跌幅(%)')
    
    # 索引
    __table_args__ = (
        Index('idx_symbol_period', 'symbol', 'period_start', 'period_end'),
        Index('idx_lhb_times', 'lhb_times'),
        Index('idx_net_amount', 'net_amount'),
        {'comment': '龙虎榜股票统计表'}
    )


# === 资金流向相关表 ===

class FundFlowIndividual(BaseModel):
    """个股资金流向表"""
    __tablename__ = 'fund_flow_individual'
    
    # 基础信息
    symbol = Column(String(20), nullable=False, comment='股票代码')
    name = Column(String(100), nullable=False, comment='股票名称')
    trade_date = Column(Date, nullable=False, comment='交易日期')
    
    # 资金流向数据
    main_net_inflow = Column(Numeric(20, 2), nullable=True, default=0, comment='主力净流入(万元)')
    main_inflow = Column(Numeric(20, 2), nullable=True, default=0, comment='主力流入(万元)')
    main_outflow = Column(Numeric(20, 2), nullable=True, default=0, comment='主力流出(万元)')
    
    # 主力资金占比
    main_inflow_rate = Column(Numeric(8, 4), nullable=True, comment='主力净流入占比(%)')
    
    # 不同资金规模流向
    super_large_net_inflow = Column(Numeric(20, 2), nullable=True, default=0, comment='超大单净流入(万元)')
    large_net_inflow = Column(Numeric(20, 2), nullable=True, default=0, comment='大单净流入(万元)')
    medium_net_inflow = Column(Numeric(20, 2), nullable=True, default=0, comment='中单净流入(万元)')
    small_net_inflow = Column(Numeric(20, 2), nullable=True, default=0, comment='小单净流入(万元)')
    
    # 市场数据
    close_price = Column(Numeric(10, 3), nullable=True, comment='收盘价')
    change_rate = Column(Numeric(8, 4), nullable=True, comment='涨跌幅(%)')
    
    # 索引
    __table_args__ = (
        Index('idx_symbol_date', 'symbol', 'trade_date'),
        Index('idx_trade_date', 'trade_date'),
        Index('idx_main_net_inflow', 'main_net_inflow'),
        {'comment': '个股资金流向表'}
    )


class FundFlowIndustry(BaseModel):
    """行业资金流向表"""
    __tablename__ = 'fund_flow_industry'
    
    # 基础信息
    industry_name = Column(String(100), nullable=False, comment='行业名称')
    industry_code = Column(String(50), nullable=True, comment='行业代码')
    trade_date = Column(Date, nullable=False, comment='交易日期')
    
    # 资金流向数据
    net_inflow = Column(Numeric(20, 2), nullable=True, default=0, comment='净流入(万元)')
    inflow_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='流入金额(万元)')
    outflow_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='流出金额(万元)')
    
    # 涨跌数据
    rise_count = Column(Integer, nullable=True, default=0, comment='上涨家数')
    fall_count = Column(Integer, nullable=True, default=0, comment='下跌家数')
    average_change_rate = Column(Numeric(8, 4), nullable=True, comment='平均涨跌幅(%)')
    
    # 索引
    __table_args__ = (
        Index('idx_industry_date', 'industry_name', 'trade_date'),
        Index('idx_trade_date', 'trade_date'),
        Index('idx_net_inflow', 'net_inflow'),
        {'comment': '行业资金流向表'}
    )


class FundFlowConcept(BaseModel):
    """概念板块资金流向表"""
    __tablename__ = 'fund_flow_concept'
    
    # 基础信息
    concept_name = Column(String(100), nullable=False, comment='概念名称')
    concept_code = Column(String(50), nullable=True, comment='概念代码')
    trade_date = Column(Date, nullable=False, comment='交易日期')
    
    # 资金流向数据
    net_inflow = Column(Numeric(20, 2), nullable=True, default=0, comment='净流入(万元)')
    inflow_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='流入金额(万元)')
    outflow_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='流出金额(万元)')
    
    # 领涨股信息
    leading_stock = Column(String(20), nullable=True, comment='领涨股代码')
    leading_stock_name = Column(String(100), nullable=True, comment='领涨股名称')
    leading_change_rate = Column(Numeric(8, 4), nullable=True, comment='领涨股涨跌幅(%)')
    
    # 涨跌数据
    rise_count = Column(Integer, nullable=True, default=0, comment='上涨家数')
    fall_count = Column(Integer, nullable=True, default=0, comment='下跌家数')
    average_change_rate = Column(Numeric(8, 4), nullable=True, comment='平均涨跌幅(%)')
    
    # 索引
    __table_args__ = (
        Index('idx_concept_date', 'concept_name', 'trade_date'),
        Index('idx_trade_date', 'trade_date'),
        Index('idx_net_inflow', 'net_inflow'),
        {'comment': '概念板块资金流向表'}
    )


# === 其他相关表 ===

class MarginDetail(BaseModel):
    """融资融券明细表"""
    __tablename__ = 'margin_detail'
    
    # 基础信息
    symbol = Column(String(20), nullable=False, comment='股票代码')
    name = Column(String(100), nullable=False, comment='股票名称')
    trade_date = Column(Date, nullable=False, comment='交易日期')
    
    # 融资数据
    margin_balance = Column(Numeric(20, 2), nullable=True, default=0, comment='融资余额(万元)')
    margin_buy_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='融资买入额(万元)')
    margin_repay_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='融资偿还额(万元)')
    
    # 融券数据
    short_balance = Column(Numeric(20, 2), nullable=True, default=0, comment='融券余额(万元)')
    short_sell_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='融券卖出额(万元)')
    short_repay_amount = Column(Numeric(20, 2), nullable=True, default=0, comment='融券偿还额(万元)')
    
    # 融资融券余额
    total_balance = Column(Numeric(20, 2), nullable=True, default=0, comment='融资融券余额(万元)')
    
    # 索引
    __table_args__ = (
        Index('idx_symbol_date', 'symbol', 'trade_date'),
        Index('idx_trade_date', 'trade_date'),
        Index('idx_margin_balance', 'margin_balance'),
        {'comment': '融资融券明细表'}
    )


class TopList(BaseModel):
    """涨跌幅排行榜表"""
    __tablename__ = 'top_list'
    
    # 基础信息
    symbol = Column(String(20), nullable=False, comment='股票代码')
    name = Column(String(100), nullable=False, comment='股票名称')
    trade_date = Column(Date, nullable=False, comment='交易日期')
    
    # 价格数据
    current_price = Column(Numeric(10, 3), nullable=True, comment='现价')
    change_amount = Column(Numeric(10, 3), nullable=True, comment='涨跌额')
    change_rate = Column(Numeric(8, 4), nullable=True, comment='涨跌幅(%)')
    
    # 成交数据
    volume = Column(Numeric(20, 2), nullable=True, default=0, comment='成交量(手)')
    turnover = Column(Numeric(20, 2), nullable=True, default=0, comment='成交额(万元)')
    turnover_rate = Column(Numeric(8, 4), nullable=True, comment='换手率(%)')
    
    # 排名信息
    rank_type = Column(String(50), nullable=True, comment='排行类型(涨幅/跌幅/成交量等)')
    rank_position = Column(Integer, nullable=True, comment='排名位置')
    
    # 索引
    __table_args__ = (
        Index('idx_symbol_date', 'symbol', 'trade_date'),
        Index('idx_trade_date_rank', 'trade_date', 'rank_type'),
        Index('idx_change_rate', 'change_rate'),
        {'comment': '涨跌幅排行榜表'}
    )


class TableCreator:
    """数据库表创建器"""
    
    def __init__(self):
        """初始化数据库连接"""
        # 同步引擎 - 用于表创建
        self.sync_engine = create_engine(
            f"mysql+pymysql://{DATABASE_CONFIG['user']}:{DATABASE_CONFIG['password']}@"
            f"{DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}/{DATABASE_CONFIG['database']}",
            echo=True,  # 显示SQL语句
            pool_pre_ping=True
        )
        
        # 异步引擎 - 用于验证
        self.async_engine = create_async_engine(
            f"mysql+aiomysql://{DATABASE_CONFIG['user']}:{DATABASE_CONFIG['password']}@"
            f"{DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}/{DATABASE_CONFIG['database']}"
        )
    
    def create_tables(self) -> bool:
        """创建所有数据表"""
        try:
            print("开始创建龙虎榜和资金流向相关表...")
            
            # 创建所有表
            Base.metadata.create_all(self.sync_engine)
            
            print("✅ 所有表创建完成！")
            return True
            
        except SQLAlchemyError as e:
            print(f"❌ 创建表失败: {e}")
            return False
        except Exception as e:
            print(f"❌ 未知错误: {e}")
            return False
    
    async def verify_tables(self) -> bool:
        """验证表是否成功创建"""
        try:
            print("\n开始验证表结构...")
            
            expected_tables = [
                'lhb_detail',           # 龙虎榜明细
                'lhb_seat_detail',      # 龙虎榜席位明细
                'lhb_stock_statistics', # 龙虎榜股票统计
                'fund_flow_concept',    # 概念板块资金流向
                'fund_flow_individual', # 个股资金流向
                'fund_flow_industry',   # 行业资金流向
                'margin_detail',        # 融资融券明细
                'top_list'              # 涨跌幅排行榜
            ]
            
            async with self.async_engine.begin() as conn:
                # 检查表是否存在
                for table_name in expected_tables:
                    result = await conn.execute(text(
                        f"SELECT COUNT(*) as count FROM information_schema.tables "
                        f"WHERE table_schema = '{DATABASE_CONFIG['database']}' "
                        f"AND table_name = '{table_name}'"
                    ))
                    count = result.scalar()
                    
                    if count > 0:
                        print(f"✅ 表 {table_name} 创建成功")
                    else:
                        print(f"❌ 表 {table_name} 未找到")
                        return False
                
                print("\n✅ 所有表结构验证通过！")
                return True
                
        except Exception as e:
            print(f"❌ 验证表结构失败: {e}")
            return False
        finally:
            await self.async_engine.dispose()
    
    def close(self):
        """关闭数据库连接"""
        if hasattr(self, 'sync_engine'):
            self.sync_engine.dispose()


async def main():
    """主函数"""
    creator = TableCreator()
    
    try:
        # 创建表
        success = creator.create_tables()
        if not success:
            print("❌ 表创建失败，退出程序")
            return False
        
        # 验证表
        verification_success = await creator.verify_tables()
        if not verification_success:
            print("❌ 表验证失败")
            return False
        
        print("\n🎉 龙虎榜和资金流向数据表创建完成！")
        print("\n📋 已创建的表:")
        tables_info = [
            "lhb_detail - 龙虎榜明细数据表",
            "lhb_seat_detail - 龙虎榜席位明细表",
            "lhb_stock_statistics - 龙虎榜股票统计表",
            "fund_flow_concept - 概念板块资金流向表",
            "fund_flow_individual - 个股资金流向表", 
            "fund_flow_industry - 行业资金流向表",
            "margin_detail - 融资融券明细表",
            "top_list - 涨跌幅排行榜表"
        ]
        
        for info in tables_info:
            print(f"  ✅ {info}")
        
        return True
        
    finally:
        creator.close()


if __name__ == "__main__":
    success = asyncio.run(main())
    if success:
        print("\n🚀 数据库表创建任务完成！接口补充工作现在已经完整，包含API、存储和数据库表结构。")
    else:
        print("\n❌ 数据库表创建失败！")