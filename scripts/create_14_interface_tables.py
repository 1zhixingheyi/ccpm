#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
为14个新增接口创建对应的数据库表
包括ClickHouse和MySQL表结构
"""

import requests
import pymysql
from datetime import datetime
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DatabaseTableCreator:
    """数据库表创建器"""
    
    def __init__(self):
        # ClickHouse配置
        self.clickhouse_auth = ('default', '860721')
        self.clickhouse_url = 'http://localhost:8123'
        self.clickhouse_db = 'lianghua_clickhouse'
        
        # MySQL配置  
        self.mysql_config = {
            'host': 'localhost',
            'port': 3306,
            'user': 'root',
            'password': '860721',
            'database': 'lianghua_mysql',
            'charset': 'utf8mb4'
        }
        
        # 14个接口表定义
        self.interface_tables = {
            # P0级QMT实盘交易接口 (5个)
            'qmt_trading_orders': {
                'description': 'QMT买卖下单记录',
                'clickhouse_sql': '''
                    CREATE TABLE IF NOT EXISTS lianghua_clickhouse.clickhouse_qmt_trading_orders
                    (
                        order_id String,
                        account_id String,
                        stock_code String,
                        order_type Int32,
                        order_volume Int32,
                        order_price Float64,
                        price_type Int32,
                        order_status String,
                        insert_time DateTime,
                        dealt_volume Int32,
                        dealt_amount Float64,
                        create_time DateTime DEFAULT now(),
                        data_source String DEFAULT 'QMT'
                    ) ENGINE = MergeTree()
                    ORDER BY (stock_code, insert_time)
                    SETTINGS index_granularity = 8192
                ''',
                'mysql_sql': '''
                    CREATE TABLE IF NOT EXISTS qmt_trading_orders (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        order_id VARCHAR(50) NOT NULL UNIQUE,
                        account_id VARCHAR(20) NOT NULL,
                        stock_code VARCHAR(10) NOT NULL,
                        order_type TINYINT NOT NULL COMMENT '23=买入, 24=卖出',
                        order_volume INT NOT NULL,
                        order_price DECIMAL(10,4) NOT NULL,
                        price_type TINYINT NOT NULL COMMENT '11=限价, 12=市价',
                        order_status VARCHAR(20) NOT NULL,
                        insert_time DATETIME NOT NULL,
                        dealt_volume INT DEFAULT 0,
                        dealt_amount DECIMAL(15,4) DEFAULT 0,
                        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                        data_source VARCHAR(10) DEFAULT 'QMT',
                        INDEX idx_stock_time (stock_code, insert_time),
                        INDEX idx_account (account_id)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='QMT买卖下单记录'
                '''
            },
            
            'qmt_account_assets': {
                'description': 'QMT账户资产',
                'clickhouse_sql': '''
                    CREATE TABLE IF NOT EXISTS lianghua_clickhouse.clickhouse_qmt_account_assets
                    (
                        account_id String,
                        total_asset Float64,
                        available_cash Float64,
                        market_value Float64,
                        frozen_cash Float64,
                        profit_loss Float64,
                        profit_loss_ratio Float64,
                        withdraw_quota Float64,
                        query_time DateTime,
                        create_time DateTime DEFAULT now(),
                        data_source String DEFAULT 'QMT'
                    ) ENGINE = MergeTree()
                    ORDER BY (account_id, query_time)
                    SETTINGS index_granularity = 8192
                ''',
                'mysql_sql': '''
                    CREATE TABLE IF NOT EXISTS qmt_account_assets (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        account_id VARCHAR(20) NOT NULL,
                        total_asset DECIMAL(20,4) NOT NULL COMMENT '总资产',
                        available_cash DECIMAL(20,4) NOT NULL COMMENT '可用资金',
                        market_value DECIMAL(20,4) NOT NULL COMMENT '持仓市值',
                        frozen_cash DECIMAL(20,4) DEFAULT 0 COMMENT '冻结资金',
                        profit_loss DECIMAL(20,4) DEFAULT 0 COMMENT '参考盈亏',
                        profit_loss_ratio DECIMAL(8,4) DEFAULT 0 COMMENT '盈亏比例%',
                        withdraw_quota DECIMAL(20,4) DEFAULT 0 COMMENT '可取资金',
                        query_time DATETIME NOT NULL,
                        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        data_source VARCHAR(10) DEFAULT 'QMT',
                        UNIQUE KEY uk_account_time (account_id, query_time),
                        INDEX idx_query_time (query_time)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='QMT账户资产'
                '''
            },
            
            'qmt_stock_positions': {
                'description': 'QMT股票持仓',
                'clickhouse_sql': '''
                    CREATE TABLE IF NOT EXISTS lianghua_clickhouse.clickhouse_qmt_stock_positions
                    (
                        account_id String,
                        stock_code String,
                        volume Int32,
                        can_use_volume Int32,
                        cost_price Float64,
                        current_price Float64,
                        market_value Float64,
                        profit_loss Float64,
                        profit_loss_ratio Float64,
                        today_buy_volume Int32,
                        today_sell_volume Int32,
                        query_time DateTime,
                        create_time DateTime DEFAULT now(),
                        data_source String DEFAULT 'QMT'
                    ) ENGINE = MergeTree()
                    ORDER BY (account_id, stock_code, query_time)
                    SETTINGS index_granularity = 8192
                ''',
                'mysql_sql': '''
                    CREATE TABLE IF NOT EXISTS qmt_stock_positions (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        account_id VARCHAR(20) NOT NULL,
                        stock_code VARCHAR(10) NOT NULL,
                        volume INT NOT NULL COMMENT '持仓数量',
                        can_use_volume INT NOT NULL COMMENT '可用数量',
                        cost_price DECIMAL(10,4) NOT NULL COMMENT '持仓成本',
                        current_price DECIMAL(10,4) NOT NULL COMMENT '当前价格',
                        market_value DECIMAL(15,4) NOT NULL COMMENT '市值',
                        profit_loss DECIMAL(15,4) DEFAULT 0 COMMENT '浮动盈亏',
                        profit_loss_ratio DECIMAL(8,4) DEFAULT 0 COMMENT '盈亏比例%',
                        today_buy_volume INT DEFAULT 0 COMMENT '今日买入',
                        today_sell_volume INT DEFAULT 0 COMMENT '今日卖出',
                        query_time DATETIME NOT NULL,
                        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        data_source VARCHAR(10) DEFAULT 'QMT',
                        UNIQUE KEY uk_account_stock_time (account_id, stock_code, query_time),
                        INDEX idx_stock (stock_code)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='QMT股票持仓'
                '''
            },
            
            # P1级Tushare财务接口 (4个)
            'tushare_financial_indicators': {
                'description': 'Tushare关键财务比率',
                'clickhouse_sql': '''
                    CREATE TABLE IF NOT EXISTS lianghua_clickhouse.clickhouse_tushare_financial_indicators
                    (
                        ts_code String,
                        ann_date String,
                        end_date String,
                        eps Float64,
                        roe Float64,
                        roa Float64,
                        gross_margin Float64,
                        current_ratio Float64,
                        debt_to_assets Float64,
                        pe Float64,
                        pb Float64,
                        ps Float64,
                        revenue_ps Float64,
                        bps Float64,
                        ocfps Float64,
                        fetch_time DateTime,
                        create_time DateTime DEFAULT now(),
                        data_source String DEFAULT 'Tushare'
                    ) ENGINE = MergeTree()
                    ORDER BY (ts_code, end_date)
                    SETTINGS index_granularity = 8192
                ''',
                'mysql_sql': '''
                    CREATE TABLE IF NOT EXISTS tushare_financial_indicators (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        ts_code VARCHAR(10) NOT NULL,
                        ann_date VARCHAR(8) NOT NULL COMMENT '公告日期',
                        end_date VARCHAR(8) NOT NULL COMMENT '报告期',
                        eps DECIMAL(10,4) COMMENT '每股收益',
                        roe DECIMAL(8,4) COMMENT '净资产收益率%',
                        roa DECIMAL(8,4) COMMENT '总资产报酬率%',
                        gross_margin DECIMAL(8,4) COMMENT '毛利率%',
                        current_ratio DECIMAL(8,4) COMMENT '流动比率',
                        debt_to_assets DECIMAL(8,4) COMMENT '资产负债率%',
                        pe DECIMAL(10,4) COMMENT '市盈率',
                        pb DECIMAL(8,4) COMMENT '市净率',
                        ps DECIMAL(8,4) COMMENT '市销率',
                        revenue_ps DECIMAL(8,4) COMMENT '每股营收',
                        bps DECIMAL(8,4) COMMENT '每股净资产',
                        ocfps DECIMAL(8,4) COMMENT '每股经营现金流',
                        fetch_time DATETIME NOT NULL,
                        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        data_source VARCHAR(10) DEFAULT 'Tushare',
                        UNIQUE KEY uk_stock_end (ts_code, end_date),
                        INDEX idx_end_date (end_date)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Tushare关键财务比率'
                '''
            },
            
            'tushare_company_announcements': {
                'description': 'Tushare上市公司公告',
                'clickhouse_sql': '''
                    CREATE TABLE IF NOT EXISTS lianghua_clickhouse.clickhouse_tushare_company_announcements
                    (
                        ts_code String,
                        ann_date String,
                        ann_type String,
                        title String,
                        content String,
                        fetch_time DateTime,
                        create_time DateTime DEFAULT now(),
                        data_source String DEFAULT 'Tushare'
                    ) ENGINE = MergeTree()
                    ORDER BY (ts_code, ann_date)
                    SETTINGS index_granularity = 8192
                ''',
                'mysql_sql': '''
                    CREATE TABLE IF NOT EXISTS tushare_company_announcements (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        ts_code VARCHAR(10) NOT NULL,
                        ann_date VARCHAR(8) NOT NULL COMMENT '公告日期',
                        ann_type VARCHAR(100) COMMENT '公告类型',
                        title TEXT COMMENT '公告标题',
                        content LONGTEXT COMMENT '公告内容',
                        fetch_time DATETIME NOT NULL,
                        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        data_source VARCHAR(10) DEFAULT 'Tushare',
                        INDEX idx_stock_date (ts_code, ann_date),
                        INDEX idx_ann_type (ann_type)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Tushare上市公司公告'
                '''
            },
            
            'tushare_trade_calendar': {
                'description': 'TushareA股交易日历',
                'clickhouse_sql': '''
                    CREATE TABLE IF NOT EXISTS lianghua_clickhouse.clickhouse_tushare_trade_calendar
                    (
                        exchange String,
                        cal_date String,
                        is_open String,
                        pretrade_date String,
                        fetch_time DateTime,
                        create_time DateTime DEFAULT now(),
                        data_source String DEFAULT 'Tushare'
                    ) ENGINE = MergeTree()
                    ORDER BY (exchange, cal_date)
                    SETTINGS index_granularity = 8192
                ''',
                'mysql_sql': '''
                    CREATE TABLE IF NOT EXISTS tushare_trade_calendar (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        exchange VARCHAR(10) NOT NULL COMMENT '交易所',
                        cal_date VARCHAR(8) NOT NULL COMMENT '日历日期',
                        is_open VARCHAR(1) NOT NULL COMMENT '是否交易日',
                        pretrade_date VARCHAR(8) COMMENT '上一交易日',
                        fetch_time DATETIME NOT NULL,
                        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        data_source VARCHAR(10) DEFAULT 'Tushare',
                        UNIQUE KEY uk_exchange_date (exchange, cal_date),
                        INDEX idx_cal_date (cal_date)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='TushareA股交易日历'
                '''
            },
            
            # P2级AKShare市场接口 (5个)
            'akshare_individual_fund_flow': {
                'description': 'AKShare个股资金净流入',
                'clickhouse_sql': '''
                    CREATE TABLE IF NOT EXISTS lianghua_clickhouse.clickhouse_akshare_individual_fund_flow
                    (
                        stock_code String,
                        stock_name String,
                        trade_date String,
                        net_inflow Float64,
                        net_inflow_rate Float64,
                        main_net_inflow Float64,
                        main_net_inflow_rate Float64,
                        super_net_inflow Float64,
                        super_net_inflow_rate Float64,
                        fetch_time DateTime,
                        create_time DateTime DEFAULT now(),
                        data_source String DEFAULT 'AKShare'
                    ) ENGINE = MergeTree()
                    ORDER BY (stock_code, trade_date)
                    SETTINGS index_granularity = 8192
                ''',
                'mysql_sql': '''
                    CREATE TABLE IF NOT EXISTS akshare_individual_fund_flow (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        stock_code VARCHAR(10) NOT NULL,
                        stock_name VARCHAR(50),
                        trade_date VARCHAR(8) NOT NULL,
                        net_inflow DECIMAL(20,4) COMMENT '净流入资金',
                        net_inflow_rate DECIMAL(8,4) COMMENT '净流入率%',
                        main_net_inflow DECIMAL(20,4) COMMENT '主力净流入',
                        main_net_inflow_rate DECIMAL(8,4) COMMENT '主力净流入率%',
                        super_net_inflow DECIMAL(20,4) COMMENT '超大单净流入',
                        super_net_inflow_rate DECIMAL(8,4) COMMENT '超大单净流入率%',
                        fetch_time DATETIME NOT NULL,
                        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        data_source VARCHAR(10) DEFAULT 'AKShare',
                        UNIQUE KEY uk_stock_date (stock_code, trade_date),
                        INDEX idx_trade_date (trade_date)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='AKShare个股资金净流入'
                '''
            },
            
            'akshare_market_fund_flow': {
                'description': 'AKShare全市场资金流向',
                'clickhouse_sql': '''
                    CREATE TABLE IF NOT EXISTS lianghua_clickhouse.clickhouse_akshare_market_fund_flow
                    (
                        stock_code String,
                        stock_name String,
                        latest_price Float64,
                        price_change_rate Float64,
                        net_inflow Float64,
                        net_inflow_rate Float64,
                        turnover_rate Float64,
                        trade_amount Float64,
                        market_cap Float64,
                        indicator_period String,
                        fetch_time DateTime,
                        create_time DateTime DEFAULT now(),
                        data_source String DEFAULT 'AKShare'
                    ) ENGINE = MergeTree()
                    ORDER BY (indicator_period, net_inflow)
                    SETTINGS index_granularity = 8192
                ''',
                'mysql_sql': '''
                    CREATE TABLE IF NOT EXISTS akshare_market_fund_flow (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        stock_code VARCHAR(10) NOT NULL,
                        stock_name VARCHAR(50),
                        latest_price DECIMAL(10,4) COMMENT '最新价格',
                        price_change_rate DECIMAL(8,4) COMMENT '涨跌幅%',
                        net_inflow DECIMAL(20,4) COMMENT '净流入资金',
                        net_inflow_rate DECIMAL(8,4) COMMENT '净流入率%',
                        turnover_rate DECIMAL(8,4) COMMENT '换手率%',
                        trade_amount DECIMAL(20,4) COMMENT '成交额',
                        market_cap DECIMAL(20,4) COMMENT '流通市值',
                        indicator_period VARCHAR(10) NOT NULL COMMENT '统计周期',
                        fetch_time DATETIME NOT NULL,
                        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        data_source VARCHAR(10) DEFAULT 'AKShare',
                        INDEX idx_period_inflow (indicator_period, net_inflow),
                        INDEX idx_stock (stock_code)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='AKShare全市场资金流向'
                '''
            },
            
            'akshare_commodity_spot_price': {
                'description': 'AKShare商品现货价格',
                'clickhouse_sql': '''
                    CREATE TABLE IF NOT EXISTS lianghua_clickhouse.clickhouse_akshare_commodity_spot_price
                    (
                        commodity_name String,
                        spot_price Float64,
                        main_contract String,
                        futures_price Float64,
                        basis_spread Float64,
                        basis_ratio Float64,
                        fetch_time DateTime,
                        create_time DateTime DEFAULT now(),
                        data_source String DEFAULT 'AKShare'
                    ) ENGINE = MergeTree()
                    ORDER BY (commodity_name, fetch_time)
                    SETTINGS index_granularity = 8192
                ''',
                'mysql_sql': '''
                    CREATE TABLE IF NOT EXISTS akshare_commodity_spot_price (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        commodity_name VARCHAR(50) NOT NULL COMMENT '品种名称',
                        spot_price DECIMAL(15,4) COMMENT '现货价格',
                        main_contract VARCHAR(20) COMMENT '主力合约',
                        futures_price DECIMAL(15,4) COMMENT '期货价格',
                        basis_spread DECIMAL(15,4) COMMENT '期现价差',
                        basis_ratio DECIMAL(8,4) COMMENT '期现基差率%',
                        fetch_time DATETIME NOT NULL,
                        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        data_source VARCHAR(10) DEFAULT 'AKShare',
                        INDEX idx_commodity_time (commodity_name, fetch_time)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='AKShare商品现货价格'
                '''
            },
            
            'akshare_industry_board': {
                'description': 'AKShare行业板块数据',
                'clickhouse_sql': '''
                    CREATE TABLE IF NOT EXISTS lianghua_clickhouse.clickhouse_akshare_industry_board
                    (
                        board_code String,
                        board_name String,
                        latest_price Float64,
                        price_change_rate Float64,
                        turnover_rate Float64,
                        pe_ratio Float64,
                        market_cap Float64,
                        stock_count Int32,
                        leading_stocks String,
                        fetch_time DateTime,
                        create_time DateTime DEFAULT now(),
                        data_source String DEFAULT 'AKShare'
                    ) ENGINE = MergeTree()
                    ORDER BY (board_code, fetch_time)
                    SETTINGS index_granularity = 8192
                ''',
                'mysql_sql': '''
                    CREATE TABLE IF NOT EXISTS akshare_industry_board (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        board_code VARCHAR(20) NOT NULL COMMENT '板块代码',
                        board_name VARCHAR(50) NOT NULL COMMENT '板块名称',
                        latest_price DECIMAL(10,4) COMMENT '最新指数',
                        price_change_rate DECIMAL(8,4) COMMENT '涨跌幅%',
                        turnover_rate DECIMAL(8,4) COMMENT '换手率%',
                        pe_ratio DECIMAL(10,4) COMMENT '市盈率',
                        market_cap DECIMAL(20,4) COMMENT '总市值',
                        stock_count INT COMMENT '成分股数量',
                        leading_stocks TEXT COMMENT '龙头股',
                        fetch_time DATETIME NOT NULL,
                        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        data_source VARCHAR(10) DEFAULT 'AKShare',
                        INDEX idx_board_time (board_code, fetch_time),
                        INDEX idx_change_rate (price_change_rate)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='AKShare行业板块数据'
                '''
            },
            
            'akshare_concept_board': {
                'description': 'AKShare概念板块数据',
                'clickhouse_sql': '''
                    CREATE TABLE IF NOT EXISTS lianghua_clickhouse.clickhouse_akshare_concept_board
                    (
                        board_code String,
                        board_name String,
                        latest_price Float64,
                        price_change_rate Float64,
                        turnover_rate Float64,
                        pe_ratio Float64,
                        market_cap Float64,
                        stock_count Int32,
                        leading_stocks String,
                        concept_description String,
                        fetch_time DateTime,
                        create_time DateTime DEFAULT now(),
                        data_source String DEFAULT 'AKShare'
                    ) ENGINE = MergeTree()
                    ORDER BY (board_code, fetch_time)
                    SETTINGS index_granularity = 8192
                ''',
                'mysql_sql': '''
                    CREATE TABLE IF NOT EXISTS akshare_concept_board (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        board_code VARCHAR(20) NOT NULL COMMENT '板块代码',
                        board_name VARCHAR(50) NOT NULL COMMENT '板块名称',
                        latest_price DECIMAL(10,4) COMMENT '最新指数',
                        price_change_rate DECIMAL(8,4) COMMENT '涨跌幅%',
                        turnover_rate DECIMAL(8,4) COMMENT '换手率%',
                        pe_ratio DECIMAL(10,4) COMMENT '市盈率',
                        market_cap DECIMAL(20,4) COMMENT '总市值',
                        stock_count INT COMMENT '成分股数量',
                        leading_stocks TEXT COMMENT '龙头股',
                        concept_description TEXT COMMENT '概念描述',
                        fetch_time DATETIME NOT NULL,
                        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        data_source VARCHAR(10) DEFAULT 'AKShare',
                        INDEX idx_board_time (board_code, fetch_time),
                        INDEX idx_change_rate (price_change_rate)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='AKShare概念板块数据'
                '''
            }
        }
    
    def create_clickhouse_tables(self):
        """创建ClickHouse表"""
        logger.info("开始创建ClickHouse表...")
        success_count = 0
        fail_count = 0
        
        for table_name, table_info in self.interface_tables.items():
            try:
                response = requests.post(
                    self.clickhouse_url,
                    data=table_info['clickhouse_sql'],
                    auth=self.clickhouse_auth,
                    headers={'Content-Type': 'text/plain'}
                )
                
                if response.status_code == 200:
                    logger.info(f"✅ ClickHouse表创建成功: clickhouse_{table_name}")
                    success_count += 1
                else:
                    logger.error(f"❌ ClickHouse表创建失败: {table_name}")
                    logger.error(f"   错误信息: {response.text}")
                    fail_count += 1
                    
            except Exception as e:
                logger.error(f"❌ ClickHouse表创建异常: {table_name}, 错误: {e}")
                fail_count += 1
        
        logger.info(f"ClickHouse表创建完成: 成功{success_count}个，失败{fail_count}个")
        return success_count, fail_count
    
    def create_mysql_tables(self):
        """创建MySQL表"""
        logger.info("开始创建MySQL表...")
        success_count = 0
        fail_count = 0
        
        try:
            # 连接MySQL
            connection = pymysql.connect(**self.mysql_config)
            cursor = connection.cursor()
            
            for table_name, table_info in self.interface_tables.items():
                try:
                    cursor.execute(table_info['mysql_sql'])
                    logger.info(f"✅ MySQL表创建成功: {table_name}")
                    success_count += 1
                except Exception as e:
                    logger.error(f"❌ MySQL表创建失败: {table_name}, 错误: {e}")
                    fail_count += 1
            
            connection.commit()
            cursor.close()
            connection.close()
            
        except Exception as e:
            logger.error(f"MySQL连接失败: {e}")
            return 0, len(self.interface_tables)
        
        logger.info(f"MySQL表创建完成: 成功{success_count}个，失败{fail_count}个")
        return success_count, fail_count
    
    def verify_table_creation(self):
        """验证表创建结果"""
        logger.info("验证数据库表创建结果...")
        
        # 验证ClickHouse表
        try:
            response = requests.get(
                self.clickhouse_url,
                params={'query': f'SHOW TABLES FROM {self.clickhouse_db}'},
                auth=self.clickhouse_auth
            )
            
            if response.status_code == 200:
                ch_tables = response.text.strip().split('\n') if response.text.strip() else []
                ch_new_tables = [t for t in ch_tables if any(interface in t for interface in ['qmt_', 'tushare_', 'akshare_'])]
                logger.info(f"ClickHouse新增表数量: {len(ch_new_tables)}")
                for table in ch_new_tables:
                    logger.info(f"  - {table}")
                    
        except Exception as e:
            logger.error(f"ClickHouse表验证失败: {e}")
        
        # 验证MySQL表
        try:
            connection = pymysql.connect(**self.mysql_config)
            cursor = connection.cursor()
            
            cursor.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'lianghua_mysql' 
                AND (table_name LIKE 'qmt_%' 
                     OR table_name LIKE 'tushare_%' 
                     OR table_name LIKE 'akshare_%')
            """)
            
            mysql_tables = cursor.fetchall()
            logger.info(f"MySQL新增表数量: {len(mysql_tables)}")
            for table in mysql_tables:
                logger.info(f"  - {table[0]}")
                
            cursor.close()
            connection.close()
            
        except Exception as e:
            logger.error(f"MySQL表验证失败: {e}")
    
    def create_all_tables(self):
        """创建所有表"""
        logger.info("🚀 开始为14个新增接口创建数据库表")
        logger.info("="*60)
        
        # 创建ClickHouse表
        ch_success, ch_fail = self.create_clickhouse_tables()
        
        # 创建MySQL表  
        mysql_success, mysql_fail = self.create_mysql_tables()
        
        # 验证创建结果
        self.verify_table_creation()
        
        # 生成报告
        total_tables = len(self.interface_tables)
        logger.info("="*60)
        logger.info("📊 数据库表创建总结")
        logger.info(f"待创建表数量: {total_tables}")
        logger.info(f"ClickHouse: 成功{ch_success}个, 失败{ch_fail}个")
        logger.info(f"MySQL: 成功{mysql_success}个, 失败{mysql_fail}个")
        
        if ch_fail == 0 and mysql_fail == 0:
            logger.info("🎉 所有数据库表创建成功!")
        else:
            logger.warning("⚠️  部分表创建失败，请检查错误信息")
        
        return {
            'total_tables': total_tables,
            'clickhouse': {'success': ch_success, 'fail': ch_fail},
            'mysql': {'success': mysql_success, 'fail': mysql_fail}
        }

def main():
    """主函数"""
    creator = DatabaseTableCreator()
    result = creator.create_all_tables()
    return result

if __name__ == "__main__":
    main()