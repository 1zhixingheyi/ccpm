#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
为unified_data_downloader.py创建必要的数据库表结构
"""

import sys
from pathlib import Path
import mysql.connector
import json

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

def create_database_connection():
    """创建数据库连接"""
    return mysql.connector.connect(
        host='localhost',
        port=3306,
        user='root',
        password='860721',
        database='lianghua_mysql',
        charset='utf8mb4'
    )

def create_data_source_config_table(conn):
    """创建数据源配置表"""
    cursor = conn.cursor()
    
    # 创建mysql_data_source_config表
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS mysql_data_source_config (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        interface_name VARCHAR(100) NOT NULL UNIQUE COMMENT '接口名称',
        data_type VARCHAR(50) NOT NULL COMMENT '数据类型',
        priority_level TINYINT NOT NULL DEFAULT 1 COMMENT '优先级(0-3)',
        primary_source VARCHAR(20) NOT NULL COMMENT '主数据源',
        primary_function VARCHAR(100) NOT NULL COMMENT '主数据源函数',
        primary_params TEXT COMMENT '主数据源参数(JSON)',
        backup_source VARCHAR(20) COMMENT '备用数据源',
        backup_function VARCHAR(100) COMMENT '备用数据源函数', 
        backup_params TEXT COMMENT '备用数据源参数(JSON)',
        emergency_source VARCHAR(20) COMMENT '应急数据源',
        emergency_function VARCHAR(100) COMMENT '应急数据源函数',
        emergency_params TEXT COMMENT '应急数据源参数(JSON)',
        failover_timeout INT DEFAULT 30 COMMENT '故障转移超时(秒)',
        health_check_interval INT DEFAULT 300 COMMENT '健康检查间隔(秒)',
        enabled TINYINT DEFAULT 1 COMMENT '是否启用',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        INDEX idx_interface_name (interface_name),
        INDEX idx_priority (priority_level),
        INDEX idx_enabled (enabled)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='数据源配置表'
    """
    
    cursor.execute(create_table_sql)
    print("✅ mysql_data_source_config表创建成功")

def create_api_usage_log_table(conn):
    """创建API使用日志表"""
    cursor = conn.cursor()
    
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS mysql_api_usage_log (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        interface_name VARCHAR(100) NOT NULL COMMENT '接口名称',
        data_source VARCHAR(20) NOT NULL COMMENT '数据源',
        call_time TIMESTAMP NOT NULL COMMENT '调用时间',
        response_time INT COMMENT '响应时间(ms)',
        status_code INT COMMENT '状态码',
        success TINYINT DEFAULT 0 COMMENT '是否成功',
        record_count INT DEFAULT 0 COMMENT '返回记录数',
        error_message TEXT COMMENT '错误信息',
        request_params TEXT COMMENT '请求参数(JSON)',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        INDEX idx_interface_name (interface_name),
        INDEX idx_data_source (data_source),
        INDEX idx_call_time (call_time),
        INDEX idx_success (success)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='API使用日志表'
    """
    
    cursor.execute(create_table_sql)
    print("✅ mysql_api_usage_log表创建成功")

def create_backup_routing_log_table(conn):
    """创建备份路由日志表"""
    cursor = conn.cursor()
    
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS mysql_backup_routing_log (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        interface_name VARCHAR(100) NOT NULL COMMENT '接口名称',
        switch_time TIMESTAMP NOT NULL COMMENT '切换时间',
        from_source VARCHAR(20) NOT NULL COMMENT '源数据源',
        to_source VARCHAR(20) NOT NULL COMMENT '目标数据源',
        switch_reason TEXT COMMENT '切换原因',
        auto_switch TINYINT DEFAULT 1 COMMENT '是否自动切换',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        INDEX idx_interface_name (interface_name),
        INDEX idx_switch_time (switch_time),
        INDEX idx_from_source (from_source),
        INDEX idx_to_source (to_source)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='备份路由日志表'
    """
    
    cursor.execute(create_table_sql)
    print("✅ mysql_backup_routing_log表创建成功")

def insert_sample_interface_configs(conn):
    """插入示例接口配置"""
    cursor = conn.cursor()
    
    # 基于项目中41个接口的示例配置
    sample_configs = [
        {
            'interface_name': 'stock_board_concept_name_em',
            'data_type': '概念板块数据',
            'priority_level': 2,
            'primary_source': 'akshare',
            'primary_function': 'stock_board_concept_name_em',
            'primary_params': '{}',
            'backup_source': None,
            'backup_function': None,
            'backup_params': None,
            'failover_timeout': 30,
            'health_check_interval': 300
        },
        {
            'interface_name': 'stock_board_industry_name_em',
            'data_type': '行业板块数据',
            'priority_level': 2,
            'primary_source': 'akshare',
            'primary_function': 'stock_board_industry_name_em',
            'primary_params': '{}',
            'backup_source': None,
            'backup_function': None,
            'backup_params': None,
            'failover_timeout': 30,
            'health_check_interval': 300
        },
        {
            'interface_name': 'stock_individual_fund_flow_rank',
            'data_type': '个股资金流向',
            'priority_level': 2,
            'primary_source': 'akshare',
            'primary_function': 'stock_individual_fund_flow_rank',
            'primary_params': json.dumps({'indicator': '今日'}),
            'backup_source': None,
            'backup_function': None,
            'backup_params': None,
            'failover_timeout': 30,
            'health_check_interval': 300
        },
        {
            'interface_name': 'trade_cal',
            'data_type': 'A股交易日历',
            'priority_level': 1,
            'primary_source': 'tushare',
            'primary_function': 'trade_cal',
            'primary_params': json.dumps({'exchange': 'SSE'}),
            'backup_source': 'akshare',
            'backup_function': 'tool_trade_date_hist_sina',
            'backup_params': '{}',
            'failover_timeout': 30,
            'health_check_interval': 300
        },
        {
            'interface_name': 'get_market_data',
            'data_type': 'QMT实时行情',
            'priority_level': 0,
            'primary_source': 'qmt',
            'primary_function': 'get_market_data',
            'primary_params': json.dumps({'field': ['close', 'volume']}),
            'backup_source': 'akshare',
            'backup_function': 'stock_zh_a_spot_em',
            'backup_params': '{}',
            'failover_timeout': 10,
            'health_check_interval': 60
        }
    ]
    
    for config in sample_configs:
        try:
            insert_sql = """
            INSERT INTO mysql_data_source_config (
                interface_name, data_type, priority_level, primary_source, 
                primary_function, primary_params, backup_source, backup_function, 
                backup_params, failover_timeout, health_check_interval
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                data_type = VALUES(data_type),
                priority_level = VALUES(priority_level),
                primary_source = VALUES(primary_source),
                primary_function = VALUES(primary_function),
                updated_at = CURRENT_TIMESTAMP
            """
            
            cursor.execute(insert_sql, (
                config['interface_name'],
                config['data_type'],
                config['priority_level'],
                config['primary_source'],
                config['primary_function'],
                config['primary_params'],
                config['backup_source'],
                config['backup_function'],
                config['backup_params'],
                config['failover_timeout'],
                config['health_check_interval']
            ))
            
            print(f"✅ 已配置接口: {config['interface_name']}")
            
        except Exception as e:
            print(f"❌ 配置接口失败 {config['interface_name']}: {e}")

def main():
    """主函数"""
    print("🔧 为unified_data_downloader.py设置数据库表结构")
    print("=" * 60)
    
    try:
        # 创建数据库连接
        conn = create_database_connection()
        print("✅ 数据库连接成功")
        
        # 创建必要的表
        create_data_source_config_table(conn)
        create_api_usage_log_table(conn)
        create_backup_routing_log_table(conn)
        
        # 插入示例配置
        print("\n📊 插入示例接口配置...")
        insert_sample_interface_configs(conn)
        
        # 提交事务
        conn.commit()
        
        print("\n🎉 数据库表结构设置完成！")
        print("📋 已创建以下表:")
        print("   - mysql_data_source_config (数据源配置)")
        print("   - mysql_api_usage_log (API使用日志)")
        print("   - mysql_backup_routing_log (备份路由日志)")
        print(f"   - 已配置5个示例接口")
        
    except Exception as e:
        print(f"❌ 设置失败: {e}")
    
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    main()