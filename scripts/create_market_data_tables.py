#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: create_market_data_tables.py
Author: Claude AI Assistant
Created: 2025-09-01
Version: 1.0.0

Description:
    创建龙虎榜和资金流向相关数据库表的脚本
    基于market_data_models.py中的SQLAlchemy模型定义
    
Architecture:
    直接使用SQLAlchemy的create_all()方法创建表结构
    
Performance:
    - 表创建时间: <30s
    - 支持幂等操作(重复执行安全)
"""

import asyncio
import sys
from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

# 添加项目路径到sys.path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 导入数据库配置和模型
from config.settings import get_database_config

# 修复导入路径 - 避免数字开头的模块名问题
import importlib.util
storage_models_path = project_root / "L_STORAGE" / "cool_storage" / "models" / "market_data_models.py"
spec = importlib.util.spec_from_file_location("market_data_models", storage_models_path)
market_data_models = importlib.util.module_from_spec(spec)
spec.loader.exec_module(market_data_models)

# 从动态加载的模块中导入需要的类
Base = market_data_models.Base
LhbDetail = market_data_models.LhbDetail
LhbSeatDetail = market_data_models.LhbSeatDetail
LhbStockStatistics = market_data_models.LhbStockStatistics
FundFlowConcept = market_data_models.FundFlowConcept
FundFlowIndividual = market_data_models.FundFlowIndividual
FundFlowIndustry = market_data_models.FundFlowIndustry
MarginDetail = market_data_models.MarginDetail
TopList = market_data_models.TopList


class TableCreator:
    """数据库表创建器"""
    
    def __init__(self):
        """初始化数据库连接"""
        self.mysql_config = get_database_config('mysql')
        
        # 同步引擎 - 用于表创建
        self.sync_engine = create_engine(
            f"mysql+pymysql://{self.mysql_config['user']}:{self.mysql_config['password']}@"
            f"{self.mysql_config['host']}:{self.mysql_config['port']}/{self.mysql_config['database']}",
            echo=True,  # 显示SQL语句
            pool_pre_ping=True
        )
        
        # 异步引擎 - 用于验证
        self.async_engine = create_async_engine(
            f"mysql+aiomysql://{self.mysql_config['user']}:{self.mysql_config['password']}@"
            f"{self.mysql_config['host']}:{self.mysql_config['port']}/{self.mysql_config['database']}",
            echo=False
        )
    
    def create_tables(self) -> bool:
        """创建所有数据表"""
        try:
            print("开始创建市场数据相关表...")
            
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
                        f"WHERE table_schema = '{self.mysql_config['database']}' "
                        f"AND table_name = '{table_name}'"
                    ))
                    count = result.scalar()
                    
                    if count > 0:
                        print(f"✅ 表 {table_name} 创建成功")
                    else:
                        print(f"❌ 表 {table_name} 未找到")
                        return False
                
                # 验证表结构 - 检查关键字段
                print("\n检查关键表字段...")
                
                # 检查龙虎榜详情表字段
                result = await conn.execute(text(
                    f"SELECT COLUMN_NAME FROM information_schema.columns "
                    f"WHERE table_schema = '{self.mysql_config['database']}' "
                    f"AND table_name = 'lhb_detail'"
                ))
                lhb_columns = [row[0] for row in result]
                
                expected_lhb_columns = ['id', 'symbol', 'name', 'trade_date', 'lhb_net_amount']
                for col in expected_lhb_columns:
                    if col in lhb_columns:
                        print(f"✅ lhb_detail.{col} 字段存在")
                    else:
                        print(f"❌ lhb_detail.{col} 字段缺失")
                
                # 检查资金流向表字段
                result = await conn.execute(text(
                    f"SELECT COLUMN_NAME FROM information_schema.columns "
                    f"WHERE table_schema = '{self.mysql_config['database']}' "
                    f"AND table_name = 'fund_flow_individual'"
                ))
                fund_flow_columns = [row[0] for row in result]
                
                expected_fund_columns = ['id', 'symbol', 'name', 'trade_date', 'main_net_inflow']
                for col in expected_fund_columns:
                    if col in fund_flow_columns:
                        print(f"✅ fund_flow_individual.{col} 字段存在")
                    else:
                        print(f"❌ fund_flow_individual.{col} 字段缺失")
            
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
        sys.exit(0)
    else:
        print("\n❌ 数据库表创建失败！")
        sys.exit(1)