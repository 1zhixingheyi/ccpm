#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置测试脚本 - 验证环境变量和配置加载
"""

import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

def test_environment_variables():
    """测试环境变量加载"""
    import os
    
    print("🔍 环境变量测试:")
    env_vars = [
        'CLICKHOUSE_HOST', 'CLICKHOUSE_PORT', 'CLICKHOUSE_PASSWORD',
        'MYSQL_HOST', 'MYSQL_PORT', 'MYSQL_PASSWORD', 
        'REDIS_HOST', 'REDIS_PORT',
        'MINIO_HOST', 'MINIO_PORT'
    ]
    
    for var in env_vars:
        value = os.getenv(var, 'NOT_SET')
        print(f"   {var}: {value}")
    print()

def test_configuration_manager():
    """测试配置管理器"""
    try:
        from config.configuration_manager import (
            get_clickhouse_config, get_mysql_config, 
            get_redis_config, get_minio_config
        )
        
        print("📋 配置管理器测试:")
        
        # ClickHouse配置
        ch_config = get_clickhouse_config()
        print(f"   ClickHouse: {ch_config['host']}:{ch_config['port']} (密码: {'有' if ch_config.get('password') else '无'})")
        
        # MySQL配置
        mysql_config = get_mysql_config()
        print(f"   MySQL: {mysql_config['host']}:{mysql_config['port']} (密码: {'有' if mysql_config.get('password') else '无'})")
        
        # Redis配置
        redis_config = get_redis_config()
        print(f"   Redis: {redis_config['host']}:{redis_config['port']}")
        
        # MinIO配置
        minio_config = get_minio_config()
        print(f"   MinIO: {minio_config['host']}:{minio_config['port']}")
        
        print("✅ 配置管理器工作正常")
        
    except Exception as e:
        print(f"❌ 配置管理器错误: {e}")
        import traceback
        traceback.print_exc()

def test_direct_connection():
    """测试直接连接"""
    print("\n🔗 直接连接测试:")
    
    # 测试Redis
    try:
        import redis
        r = redis.Redis(host='localhost', port=6379, db=0, socket_timeout=2)
        r.ping()
        print("   ✅ Redis连接成功")
    except Exception as e:
        print(f"   ❌ Redis连接失败: {e}")
    
    # 测试ClickHouse HTTP
    try:
        import requests
        response = requests.post('http://localhost:8123/', 
                               auth=('default', '860721'), 
                               data='SELECT 1',
                               timeout=3)
        if response.status_code == 200:
            print("   ✅ ClickHouse HTTP连接成功")
        else:
            print(f"   ❌ ClickHouse HTTP响应错误: {response.status_code}")
    except Exception as e:
        print(f"   ❌ ClickHouse HTTP连接失败: {e}")
    
    # 测试MySQL
    try:
        import pymysql
        connection = pymysql.connect(
            host='localhost', port=3306, user='root', 
            password='860721', database='lianghua_mysql',
            connect_timeout=3
        )
        connection.close()
        print("   ✅ MySQL连接成功")
    except Exception as e:
        print(f"   ❌ MySQL连接失败: {e}")

if __name__ == "__main__":
    print("=" * 50)
    print("🧪 数据库配置和连接测试")
    print("=" * 50)
    
    test_environment_variables()
    test_configuration_manager()
    test_direct_connection()
    
    print("\n" + "=" * 50)
    print("测试完成")
    print("=" * 50)