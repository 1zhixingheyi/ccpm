#!/usr/bin/env python3
"""
创建扩展数据库表结构
基于多专家决策系统设计的11个新表
支持26个新接口的数据存储需求
"""

import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from config.configuration_manager import get_mysql_config, get_clickhouse_config

class ExtendedDatabaseTableCreator:
    """扩展数据库表创建器"""
    
    def __init__(self):
        self.project_root = project_root
        self.table_definitions = self._define_table_schemas()
        
    def _define_table_schemas(self) -> Dict[str, Dict[str, Any]]:
        """定义11个新表的结构"""
        return {
            # 股票扩展类表 (5张)
            'stock_holder_trade': {
                'description': '股东增减持数据表',
                'primary_key': 'id',
                'mysql_ddl': """
                CREATE TABLE IF NOT EXISTS stock_holder_trade (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                    ts_code VARCHAR(10) NOT NULL COMMENT 'TS股票代码',
                    ann_date VARCHAR(8) COMMENT '公告日期',
                    holder_name VARCHAR(100) COMMENT '股东名称',
                    holder_type VARCHAR(10) COMMENT '股东类型',
                    in_de VARCHAR(10) COMMENT '类型：增持/减持',
                    change_vol DECIMAL(20,2) COMMENT '变动数量(万股)',
                    change_ratio DECIMAL(8,4) COMMENT '占总股本比例(%)',
                    after_share DECIMAL(20,2) COMMENT '变动后持股数(万股)',
                    after_ratio DECIMAL(8,4) COMMENT '变动后持股比例(%)',
                    avg_price DECIMAL(10,3) COMMENT '平均价格',
                    total_share DECIMAL(20,2) COMMENT '总股本(万股)',
                    begin_date VARCHAR(8) COMMENT '变动开始日期',
                    close_date VARCHAR(8) COMMENT '变动结束日期',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
                    INDEX idx_ts_code (ts_code),
                    INDEX idx_ann_date (ann_date),
                    INDEX idx_holder_name (holder_name)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='股东增减持数据表';
                """,
                'clickhouse_ddl': """
                CREATE TABLE IF NOT EXISTS stock_holder_trade (
                    id UInt64,
                    ts_code String,
                    ann_date String,
                    holder_name String,
                    holder_type String,
                    in_de String,
                    change_vol Decimal(20,2),
                    change_ratio Decimal(8,4),
                    after_share Decimal(20,2),
                    after_ratio Decimal(8,4),
                    avg_price Decimal(10,3),
                    total_share Decimal(20,2),
                    begin_date String,
                    close_date String,
                    created_at DateTime DEFAULT now(),
                    updated_at DateTime DEFAULT now()
                ) ENGINE = ReplacingMergeTree(updated_at)
                ORDER BY (ts_code, ann_date, holder_name);
                """
            },
            
            'stock_announcements': {
                'description': '股票公告数据表',
                'primary_key': 'id',
                'mysql_ddl': """
                CREATE TABLE IF NOT EXISTS stock_announcements (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                    ts_code VARCHAR(10) NOT NULL COMMENT 'TS股票代码',
                    ann_date VARCHAR(8) NOT NULL COMMENT '公告日期',
                    ann_type VARCHAR(20) COMMENT '公告类型',
                    title TEXT COMMENT '公告标题',
                    summary TEXT COMMENT '公告摘要',
                    content LONGTEXT COMMENT '公告内容',
                    pub_time DATETIME COMMENT '发布时间',
                    source VARCHAR(50) COMMENT '数据来源',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
                    INDEX idx_ts_code (ts_code),
                    INDEX idx_ann_date (ann_date),
                    INDEX idx_ann_type (ann_type),
                    INDEX idx_pub_time (pub_time)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='股票公告数据表';
                """,
                'clickhouse_ddl': """
                CREATE TABLE IF NOT EXISTS stock_announcements (
                    id UInt64,
                    ts_code String,
                    ann_date String,
                    ann_type String,
                    title String,
                    summary String,
                    content String,
                    pub_time DateTime,
                    source String,
                    created_at DateTime DEFAULT now(),
                    updated_at DateTime DEFAULT now()
                ) ENGINE = ReplacingMergeTree(updated_at)
                ORDER BY (ts_code, ann_date, ann_type);
                """
            },
            
            'stock_dividend': {
                'description': '股票分红送股数据表',
                'primary_key': 'id',
                'mysql_ddl': """
                CREATE TABLE IF NOT EXISTS stock_dividend (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                    ts_code VARCHAR(10) NOT NULL COMMENT 'TS股票代码',
                    end_date VARCHAR(8) COMMENT '分红年度',
                    ann_date VARCHAR(8) COMMENT '预案公告日',
                    div_proc VARCHAR(20) COMMENT '实施进度',
                    stk_div DECIMAL(10,4) COMMENT '每股送转',
                    stk_bo_rate DECIMAL(10,4) COMMENT '每股送股比例',
                    stk_co_rate DECIMAL(10,4) COMMENT '每股转股比例',
                    cash_div DECIMAL(10,4) COMMENT '每股分红(税前)',
                    cash_div_tax DECIMAL(10,4) COMMENT '每股分红(税后)',
                    record_date VARCHAR(8) COMMENT '股权登记日',
                    ex_date VARCHAR(8) COMMENT '除权除息日',
                    pay_date VARCHAR(8) COMMENT '派息日',
                    div_listdate VARCHAR(8) COMMENT '红股上市日',
                    imp_ann_date VARCHAR(8) COMMENT '实施公告日',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
                    INDEX idx_ts_code (ts_code),
                    INDEX idx_end_date (end_date),
                    INDEX idx_ex_date (ex_date)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='股票分红送股数据表';
                """,
                'clickhouse_ddl': """
                CREATE TABLE IF NOT EXISTS stock_dividend (
                    id UInt64,
                    ts_code String,
                    end_date String,
                    ann_date String,
                    div_proc String,
                    stk_div Decimal(10,4),
                    stk_bo_rate Decimal(10,4),
                    stk_co_rate Decimal(10,4),
                    cash_div Decimal(10,4),
                    cash_div_tax Decimal(10,4),
                    record_date String,
                    ex_date String,
                    pay_date String,
                    div_listdate String,
                    imp_ann_date String,
                    created_at DateTime DEFAULT now(),
                    updated_at DateTime DEFAULT now()
                ) ENGINE = ReplacingMergeTree(updated_at)
                ORDER BY (ts_code, end_date);
                """
            },
            
            'stock_suspend': {
                'description': '股票停复牌信息表',
                'primary_key': 'id',
                'mysql_ddl': """
                CREATE TABLE IF NOT EXISTS stock_suspend (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                    ts_code VARCHAR(10) NOT NULL COMMENT 'TS股票代码',
                    suspend_date VARCHAR(8) COMMENT '停牌日期',
                    resume_date VARCHAR(8) COMMENT '复牌日期',
                    ann_date VARCHAR(8) COMMENT '公告日期',
                    suspend_reason VARCHAR(200) COMMENT '停牌原因',
                    reason_type VARCHAR(20) COMMENT '停牌原因类别',
                    suspend_timing VARCHAR(20) COMMENT '停牌时点',
                    is_ongoing TINYINT(1) DEFAULT 0 COMMENT '是否仍在停牌(0否1是)',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
                    INDEX idx_ts_code (ts_code),
                    INDEX idx_suspend_date (suspend_date),
                    INDEX idx_resume_date (resume_date),
                    INDEX idx_is_ongoing (is_ongoing)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='股票停复牌信息表';
                """,
                'clickhouse_ddl': """
                CREATE TABLE IF NOT EXISTS stock_suspend (
                    id UInt64,
                    ts_code String,
                    suspend_date String,
                    resume_date String,
                    ann_date String,
                    suspend_reason String,
                    reason_type String,
                    suspend_timing String,
                    is_ongoing UInt8,
                    created_at DateTime DEFAULT now(),
                    updated_at DateTime DEFAULT now()
                ) ENGINE = ReplacingMergeTree(updated_at)
                ORDER BY (ts_code, suspend_date);
                """
            },
            
            'stock_margin': {
                'description': '融资融券数据表',
                'primary_key': 'id',
                'mysql_ddl': """
                CREATE TABLE IF NOT EXISTS stock_margin (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                    trade_date VARCHAR(8) NOT NULL COMMENT '交易日期',
                    exchange_id VARCHAR(10) COMMENT '交易所代码',
                    rzye DECIMAL(20,2) COMMENT '融资余额(元)',
                    rzmre DECIMAL(20,2) COMMENT '融资买入额(元)',
                    rzche DECIMAL(20,2) COMMENT '融资偿还额(元)',
                    rqye DECIMAL(20,2) COMMENT '融券余额(元)',
                    rqmcl DECIMAL(20,2) COMMENT '融券卖出量(股)',
                    rzrqye DECIMAL(20,2) COMMENT '融资融券余额(元)',
                    rqyl DECIMAL(20,2) COMMENT '融券余量(股)',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
                    INDEX idx_trade_date (trade_date),
                    INDEX idx_exchange_id (exchange_id)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='融资融券数据表';
                """,
                'clickhouse_ddl': """
                CREATE TABLE IF NOT EXISTS stock_margin (
                    id UInt64,
                    trade_date String,
                    exchange_id String,
                    rzye Decimal(20,2),
                    rzmre Decimal(20,2),
                    rzche Decimal(20,2),
                    rqye Decimal(20,2),
                    rqmcl Decimal(20,2),
                    rzrqye Decimal(20,2),
                    rqyl Decimal(20,2),
                    created_at DateTime DEFAULT now(),
                    updated_at DateTime DEFAULT now()
                ) ENGINE = ReplacingMergeTree(updated_at)
                ORDER BY (trade_date, exchange_id);
                """
            },
            
            # 多资产类表 (4张)
            'futures_basic': {
                'description': '期货基础信息表',
                'primary_key': 'id',
                'mysql_ddl': """
                CREATE TABLE IF NOT EXISTS futures_basic (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                    ts_code VARCHAR(20) NOT NULL COMMENT 'TS期货代码',
                    symbol VARCHAR(20) COMMENT '交易标识',
                    exchange VARCHAR(10) COMMENT '交易所代码',
                    name VARCHAR(50) COMMENT '中文名称',
                    fut_code VARCHAR(20) COMMENT '期货代码',
                    multiplier DECIMAL(10,2) COMMENT '合约乘数',
                    trade_unit VARCHAR(20) COMMENT '交易单位',
                    per_unit DECIMAL(10,4) COMMENT '交易单位(每手)',
                    quote_unit VARCHAR(20) COMMENT '报价单位',
                    quote_unit_desc VARCHAR(50) COMMENT '最小报价单位说明',
                    d_mode_desc VARCHAR(100) COMMENT '交割方式说明',
                    list_date VARCHAR(8) COMMENT '上市日期',
                    delist_date VARCHAR(8) COMMENT '最后交易日期',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
                    INDEX idx_ts_code (ts_code),
                    INDEX idx_symbol (symbol),
                    INDEX idx_exchange (exchange)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='期货基础信息表';
                """,
                'clickhouse_ddl': """
                CREATE TABLE IF NOT EXISTS futures_basic (
                    id UInt64,
                    ts_code String,
                    symbol String,
                    exchange String,
                    name String,
                    fut_code String,
                    multiplier Decimal(10,2),
                    trade_unit String,
                    per_unit Decimal(10,4),
                    quote_unit String,
                    quote_unit_desc String,
                    d_mode_desc String,
                    list_date String,
                    delist_date String,
                    created_at DateTime DEFAULT now(),
                    updated_at DateTime DEFAULT now()
                ) ENGINE = ReplacingMergeTree(updated_at)
                ORDER BY (ts_code, exchange);
                """
            },
            
            'bonds_yield': {
                'description': '债券收益率数据表',
                'primary_key': 'id',
                'mysql_ddl': """
                CREATE TABLE IF NOT EXISTS bonds_yield (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                    ts_code VARCHAR(20) NOT NULL COMMENT 'TS债券代码',
                    trade_date VARCHAR(8) NOT NULL COMMENT '交易日期',
                    bond_type VARCHAR(20) COMMENT '债券类型',
                    yield_1m DECIMAL(8,4) COMMENT '1月期收益率(%)',
                    yield_3m DECIMAL(8,4) COMMENT '3月期收益率(%)',
                    yield_6m DECIMAL(8,4) COMMENT '6月期收益率(%)',
                    yield_1y DECIMAL(8,4) COMMENT '1年期收益率(%)',
                    yield_3y DECIMAL(8,4) COMMENT '3年期收益率(%)',
                    yield_5y DECIMAL(8,4) COMMENT '5年期收益率(%)',
                    yield_10y DECIMAL(8,4) COMMENT '10年期收益率(%)',
                    yield_30y DECIMAL(8,4) COMMENT '30年期收益率(%)',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
                    INDEX idx_ts_code (ts_code),
                    INDEX idx_trade_date (trade_date),
                    INDEX idx_bond_type (bond_type)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='债券收益率数据表';
                """,
                'clickhouse_ddl': """
                CREATE TABLE IF NOT EXISTS bonds_yield (
                    id UInt64,
                    ts_code String,
                    trade_date String,
                    bond_type String,
                    yield_1m Decimal(8,4),
                    yield_3m Decimal(8,4),
                    yield_6m Decimal(8,4),
                    yield_1y Decimal(8,4),
                    yield_3y Decimal(8,4),
                    yield_5y Decimal(8,4),
                    yield_10y Decimal(8,4),
                    yield_30y Decimal(8,4),
                    created_at DateTime DEFAULT now(),
                    updated_at DateTime DEFAULT now()
                ) ENGINE = ReplacingMergeTree(updated_at)
                ORDER BY (ts_code, trade_date);
                """
            },
            
            'forex_rates': {
                'description': '外汇汇率数据表',
                'primary_key': 'id',
                'mysql_ddl': """
                CREATE TABLE IF NOT EXISTS forex_rates (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                    trade_date VARCHAR(8) NOT NULL COMMENT '交易日期',
                    currency_pair VARCHAR(10) NOT NULL COMMENT '货币对(如USDCNY)',
                    open_rate DECIMAL(10,6) COMMENT '开盘汇率',
                    high_rate DECIMAL(10,6) COMMENT '最高汇率',
                    low_rate DECIMAL(10,6) COMMENT '最低汇率',
                    close_rate DECIMAL(10,6) COMMENT '收盘汇率',
                    volume DECIMAL(20,2) COMMENT '成交量',
                    spread DECIMAL(8,6) COMMENT '买卖价差',
                    source VARCHAR(20) COMMENT '数据源',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
                    INDEX idx_trade_date (trade_date),
                    INDEX idx_currency_pair (currency_pair),
                    INDEX idx_source (source)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='外汇汇率数据表';
                """,
                'clickhouse_ddl': """
                CREATE TABLE IF NOT EXISTS forex_rates (
                    id UInt64,
                    trade_date String,
                    currency_pair String,
                    open_rate Decimal(10,6),
                    high_rate Decimal(10,6),
                    low_rate Decimal(10,6),
                    close_rate Decimal(10,6),
                    volume Decimal(20,2),
                    spread Decimal(8,6),
                    source String,
                    created_at DateTime DEFAULT now(),
                    updated_at DateTime DEFAULT now()
                ) ENGINE = ReplacingMergeTree(updated_at)
                ORDER BY (trade_date, currency_pair);
                """
            },
            
            'fund_nav': {
                'description': '基金净值数据表',
                'primary_key': 'id',
                'mysql_ddl': """
                CREATE TABLE IF NOT EXISTS fund_nav (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                    ts_code VARCHAR(10) NOT NULL COMMENT 'TS基金代码',
                    ann_date VARCHAR(8) COMMENT '公告日期',
                    nav_date VARCHAR(8) NOT NULL COMMENT '净值日期',
                    unit_nav DECIMAL(10,6) COMMENT '单位净值',
                    accum_nav DECIMAL(10,6) COMMENT '累计净值',
                    accum_div DECIMAL(10,6) COMMENT '累计分红',
                    net_asset DECIMAL(20,2) COMMENT '资产净值',
                    total_netasset DECIMAL(20,2) COMMENT '合计资产净值',
                    adj_nav DECIMAL(10,6) COMMENT '复权单位净值',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
                    INDEX idx_ts_code (ts_code),
                    INDEX idx_nav_date (nav_date),
                    INDEX idx_ann_date (ann_date)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='基金净值数据表';
                """,
                'clickhouse_ddl': """
                CREATE TABLE IF NOT EXISTS fund_nav (
                    id UInt64,
                    ts_code String,
                    ann_date String,
                    nav_date String,
                    unit_nav Decimal(10,6),
                    accum_nav Decimal(10,6),
                    accum_div Decimal(10,6),
                    net_asset Decimal(20,2),
                    total_netasset Decimal(20,2),
                    adj_nav Decimal(10,6),
                    created_at DateTime DEFAULT now(),
                    updated_at DateTime DEFAULT now()
                ) ENGINE = ReplacingMergeTree(updated_at)
                ORDER BY (ts_code, nav_date);
                """
            },
            
            # 机构数据类表 (2张)
            'institutional_ratings': {
                'description': '机构评级数据表',
                'primary_key': 'id',
                'mysql_ddl': """
                CREATE TABLE IF NOT EXISTS institutional_ratings (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                    ts_code VARCHAR(10) NOT NULL COMMENT 'TS股票代码',
                    ann_date VARCHAR(8) COMMENT '公告日期',
                    rating_date VARCHAR(8) COMMENT '评级日期',
                    inst_name VARCHAR(100) COMMENT '机构名称',
                    rating VARCHAR(20) COMMENT '评级',
                    rating_change VARCHAR(20) COMMENT '评级变动',
                    target_price DECIMAL(10,3) COMMENT '目标价格',
                    last_price DECIMAL(10,3) COMMENT '前收盘价',
                    analyst_name VARCHAR(100) COMMENT '分析师',
                    report_title VARCHAR(500) COMMENT '研报标题',
                    report_url VARCHAR(500) COMMENT '研报链接',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
                    INDEX idx_ts_code (ts_code),
                    INDEX idx_ann_date (ann_date),
                    INDEX idx_rating_date (rating_date),
                    INDEX idx_inst_name (inst_name),
                    INDEX idx_rating (rating)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='机构评级数据表';
                """,
                'clickhouse_ddl': """
                CREATE TABLE IF NOT EXISTS institutional_ratings (
                    id UInt64,
                    ts_code String,
                    ann_date String,
                    rating_date String,
                    inst_name String,
                    rating String,
                    rating_change String,
                    target_price Decimal(10,3),
                    last_price Decimal(10,3),
                    analyst_name String,
                    report_title String,
                    report_url String,
                    created_at DateTime DEFAULT now(),
                    updated_at DateTime DEFAULT now()
                ) ENGINE = ReplacingMergeTree(updated_at)
                ORDER BY (ts_code, rating_date, inst_name);
                """
            },
            
            'top_list': {
                'description': '龙虎榜数据表',
                'primary_key': 'id',
                'mysql_ddl': """
                CREATE TABLE IF NOT EXISTS top_list (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                    ts_code VARCHAR(10) NOT NULL COMMENT 'TS股票代码',
                    trade_date VARCHAR(8) NOT NULL COMMENT '交易日期',
                    name VARCHAR(50) COMMENT '股票名称',
                    close DECIMAL(10,3) COMMENT '收盘价',
                    pct_change DECIMAL(8,4) COMMENT '涨跌幅(%)',
                    turnover_rate DECIMAL(8,4) COMMENT '换手率(%)',
                    amount DECIMAL(20,2) COMMENT '总成交额',
                    l_sell DECIMAL(20,2) COMMENT '龙虎榜卖出额',
                    l_buy DECIMAL(20,2) COMMENT '龙虎榜买入额',
                    l_amount DECIMAL(20,2) COMMENT '龙虎榜成交额',
                    net_amount DECIMAL(20,2) COMMENT '龙虎榜净买入额',
                    net_rate DECIMAL(8,4) COMMENT '龙虎榜净买额占比(%)',
                    amount_rate DECIMAL(8,4) COMMENT '龙虎榜成交额占比(%)',
                    float_values DECIMAL(20,2) COMMENT '当日流通市值',
                    reason VARCHAR(200) COMMENT '上榜原因',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
                    INDEX idx_ts_code (ts_code),
                    INDEX idx_trade_date (trade_date),
                    INDEX idx_pct_change (pct_change),
                    INDEX idx_net_amount (net_amount)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='龙虎榜数据表';
                """,
                'clickhouse_ddl': """
                CREATE TABLE IF NOT EXISTS top_list (
                    id UInt64,
                    ts_code String,
                    trade_date String,
                    name String,
                    close Decimal(10,3),
                    pct_change Decimal(8,4),
                    turnover_rate Decimal(8,4),
                    amount Decimal(20,2),
                    l_sell Decimal(20,2),
                    l_buy Decimal(20,2),
                    l_amount Decimal(20,2),
                    net_amount Decimal(20,2),
                    net_rate Decimal(8,4),
                    amount_rate Decimal(8,4),
                    float_values Decimal(20,2),
                    reason String,
                    created_at DateTime DEFAULT now(),
                    updated_at DateTime DEFAULT now()
                ) ENGINE = ReplacingMergeTree(updated_at)
                ORDER BY (ts_code, trade_date);
                """
            }
        }
    
    def create_mysql_tables(self) -> Dict[str, bool]:
        """创建MySQL表"""
        results = {}
        
        print("📊 创建MySQL表结构...")
        print("-" * 50)
        
        try:
            import mysql.connector
            mysql_config = get_mysql_config()
            
            # 建立连接
            connection = mysql.connector.connect(
                host=mysql_config['host'],
                port=int(mysql_config['port']),
                user=mysql_config['user'],
                password=mysql_config.get('password', ''),
                database=mysql_config['database'],
                charset='utf8mb4'
            )
            cursor = connection.cursor()
            
            for table_name, table_def in self.table_definitions.items():
                try:
                    print(f"🔨 创建MySQL表: {table_name}", end=" ")
                    cursor.execute(table_def['mysql_ddl'])
                    results[f"mysql_{table_name}"] = True
                    print("✅")
                except Exception as e:
                    results[f"mysql_{table_name}"] = False
                    print(f"❌ {str(e)[:100]}...")
            
            connection.commit()
            cursor.close()
            connection.close()
            
        except Exception as e:
            print(f"❌ MySQL连接失败: {e}")
            for table_name in self.table_definitions.keys():
                results[f"mysql_{table_name}"] = False
        
        return results
    
    def create_clickhouse_tables(self) -> Dict[str, bool]:
        """创建ClickHouse表"""
        results = {}
        
        print("\n📊 创建ClickHouse表结构...")
        print("-" * 50)
        
        try:
            import requests
            clickhouse_config = get_clickhouse_config()
            
            base_url = f"http://{clickhouse_config['host']}:{clickhouse_config['http_port']}"
            
            for table_name, table_def in self.table_definitions.items():
                try:
                    print(f"🔨 创建ClickHouse表: {table_name}", end=" ")
                    
                    response = requests.post(
                        base_url,
                        data=table_def['clickhouse_ddl'],
                        params={'user': clickhouse_config['user'], 'password': clickhouse_config['password']}
                    )
                    
                    if response.status_code == 200:
                        results[f"clickhouse_{table_name}"] = True
                        print("✅")
                    else:
                        results[f"clickhouse_{table_name}"] = False
                        print(f"❌ HTTP {response.status_code}")
                        
                except Exception as e:
                    results[f"clickhouse_{table_name}"] = False
                    print(f"❌ {str(e)[:100]}...")
        
        except Exception as e:
            print(f"❌ ClickHouse连接失败: {e}")
            for table_name in self.table_definitions.keys():
                results[f"clickhouse_{table_name}"] = False
        
        return results
    
    def generate_table_creation_report(self, mysql_results: Dict, clickhouse_results: Dict) -> Dict[str, Any]:
        """生成表创建报告"""
        all_results = {**mysql_results, **clickhouse_results}
        
        success_count = sum(all_results.values())
        total_count = len(all_results)
        
        report = {
            'creation_time': datetime.now().isoformat(),
            'summary': {
                'total_tables': len(self.table_definitions),
                'total_operations': total_count,
                'successful_operations': success_count,
                'failed_operations': total_count - success_count,
                'success_rate': (success_count / total_count * 100) if total_count > 0 else 0
            },
            'mysql_results': mysql_results,
            'clickhouse_results': clickhouse_results,
            'table_definitions': {name: def_['description'] for name, def_ in self.table_definitions.items()}
        }
        
        return report
    
    def print_creation_summary(self, report: Dict):
        """打印创建总结"""
        print("\n" + "="*60)
        print("📊 数据库表创建总结报告")
        print("="*60)
        
        summary = report['summary']
        print(f"📈 创建统计:")
        print(f"   设计表数: {summary['total_tables']}")
        print(f"   创建操作: {summary['total_operations']}")
        print(f"   成功操作: {summary['successful_operations']}")
        print(f"   失败操作: {summary['failed_operations']}")
        print(f"   成功率: {summary['success_rate']:.1f}%")
        
        print(f"\n📊 MySQL表创建结果:")
        for table_op, success in report['mysql_results'].items():
            table_name = table_op.replace('mysql_', '')
            status = "✅" if success else "❌"
            print(f"   {status} {table_name}")
        
        print(f"\n📊 ClickHouse表创建结果:")
        for table_op, success in report['clickhouse_results'].items():
            table_name = table_op.replace('clickhouse_', '')
            status = "✅" if success else "❌"
            print(f"   {status} {table_name}")
    
    def run_table_creation(self) -> Dict[str, Any]:
        """运行完整的表创建流程"""
        print("🚀 开始创建扩展数据库表结构...")
        print("基于多专家决策系统设计的11个新表")
        print("="*60)
        
        # 1. 创建MySQL表
        mysql_results = self.create_mysql_tables()
        
        # 2. 创建ClickHouse表
        clickhouse_results = self.create_clickhouse_tables()
        
        # 3. 生成报告
        report = self.generate_table_creation_report(mysql_results, clickhouse_results)
        
        # 4. 保存报告
        report_file = self.project_root / f"database_table_creation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            import json
            json.dump(report, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"\n📋 详细报告已保存: {report_file}")
        
        return report

def main():
    """主创建流程"""
    creator = ExtendedDatabaseTableCreator()
    report = creator.run_table_creation()
    creator.print_creation_summary(report)
    
    return report

if __name__ == "__main__":
    main()