#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
统一的环境变量加载工具
确保所有程序都能正确读取.env文件中的配置
"""

import os
from pathlib import Path

def load_env_file(env_path=None):
    """
    加载.env文件中的环境变量
    
    Args:
        env_path: .env文件路径，默认为项目根目录
    
    Returns:
        bool: 加载成功返回True
    """
    if env_path is None:
        # 默认使用项目根目录的.env文件
        project_root = Path(__file__).parent.parent
        env_path = project_root / ".env"
    
    if not env_path.exists():
        print(f"❌ .env文件不存在: {env_path}")
        return False
    
    try:
        with open(env_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                
                # 跳过空行和注释
                if not line or line.startswith('#'):
                    continue
                
                # 解析环境变量
                if '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()
                    
                    # 如果环境变量尚未设置，则设置它
                    if key not in os.environ:
                        os.environ[key] = value
                        print(f"✅ 加载环境变量: {key}={value[:10]}..." if len(value) > 10 else f"✅ 加载环境变量: {key}={value}")
                    else:
                        print(f"⚠️ 环境变量已存在，跳过: {key}")
                else:
                    print(f"⚠️ .env文件第{line_num}行格式错误: {line}")
        
        return True
        
    except Exception as e:
        print(f"❌ 加载.env文件失败: {e}")
        return False

def get_tushare_token():
    """
    获取Tushare Token，自动加载.env文件
    
    Returns:
        str: Tushare Token，如果未找到返回None
    """
    # 确保加载了.env文件
    load_env_file()
    
    token = os.getenv('TUSHARE_TOKEN')
    if not token:
        print("❌ 未找到TUSHARE_TOKEN环境变量")
        print("💡 请检查.env文件中是否配置了TUSHARE_TOKEN=your_token")
    
    return token

def get_database_config():
    """
    获取数据库配置，自动加载.env文件
    
    Returns:
        dict: 数据库配置字典
    """
    # 确保加载了.env文件
    load_env_file()
    
    config = {
        'mysql': {
            'host': os.getenv('MYSQL_HOST', 'localhost'),
            'port': int(os.getenv('MYSQL_PORT', '3306')),
            'user': os.getenv('MYSQL_USER', 'root'),
            'password': os.getenv('MYSQL_PASSWORD', ''),
            'database': os.getenv('MYSQL_DATABASE', 'lianghua_mysql')
        },
        'redis': {
            'host': os.getenv('REDIS_HOST', 'localhost'),
            'port': int(os.getenv('REDIS_PORT', '6379')),
            'db': int(os.getenv('REDIS_DB', '0')),
            'password': os.getenv('REDIS_PASSWORD', None) if os.getenv('REDIS_PASSWORD') else None
        },
        'clickhouse': {
            'host': os.getenv('CLICKHOUSE_HOST', 'localhost'),
            'port': int(os.getenv('CLICKHOUSE_TCP_PORT', '9000')),
            'user': os.getenv('CLICKHOUSE_USER', 'default'),
            'password': os.getenv('CLICKHOUSE_PASSWORD', ''),
            'database': os.getenv('CLICKHOUSE_DATABASE', 'default')
        },
        'minio': {
            'host': os.getenv('MINIO_HOST', 'localhost'),
            'port': int(os.getenv('MINIO_PORT', '9001')),
            'access_key': os.getenv('MINIO_ACCESS_KEY', ''),
            'secret_key': os.getenv('MINIO_SECRET_KEY', ''),
            'bucket': os.getenv('MINIO_BUCKET', 'lianghua-minio')
        }
    }
    
    return config

def verify_env_config():
    """
    验证环境变量配置完整性
    
    Returns:
        dict: 验证结果
    """
    load_env_file()
    
    required_vars = {
        'TUSHARE_TOKEN': 'Tushare数据源Token',
        'MYSQL_HOST': 'MySQL主机地址',
        'MYSQL_PASSWORD': 'MySQL密码',
        'REDIS_HOST': 'Redis主机地址',
        'CLICKHOUSE_HOST': 'ClickHouse主机地址',
        'MINIO_ACCESS_KEY': 'MinIO访问密钥'
    }
    
    result = {
        'missing': [],
        'present': [],
        'warnings': []
    }
    
    for var_name, description in required_vars.items():
        value = os.getenv(var_name)
        if value:
            result['present'].append(f"{var_name}: {description}")
        else:
            result['missing'].append(f"{var_name}: {description}")
    
    # 检查一些可选但重要的配置
    optional_vars = {
        'AKSHARE_TIMEOUT': 'AKShare超时配置',
        'TUSHARE_TIMEOUT': 'Tushare超时配置'
    }
    
    for var_name, description in optional_vars.items():
        value = os.getenv(var_name)
        if not value:
            result['warnings'].append(f"{var_name}: {description}")
    
    return result

if __name__ == "__main__":
    print("🔧 环境变量配置验证")
    print("=" * 50)
    
    # 验证配置
    result = verify_env_config()
    
    if result['present']:
        print("\n✅ 已配置的环境变量:")
        for item in result['present']:
            print(f"  - {item}")
    
    if result['missing']:
        print("\n❌ 缺失的环境变量:")
        for item in result['missing']:
            print(f"  - {item}")
    
    if result['warnings']:
        print("\n⚠️ 建议配置的环境变量:")
        for item in result['warnings']:
            print(f"  - {item}")
    
    # 测试Tushare连接
    print("\n🧪 测试Tushare连接:")
    token = get_tushare_token()
    if token:
        try:
            import tushare as ts
            ts.set_token(token)
            pro = ts.pro_api()
            df = pro.trade_cal(start_date='20250301', end_date='20250305')
            print(f"✅ Tushare连接成功，获取到{len(df)}条交易日历数据")
        except Exception as e:
            print(f"❌ Tushare连接失败: {e}")
    
    print("\n💡 使用方式:")
    print("  在Python脚本开头添加:")
    print("  from scripts.load_env_variables import load_env_file, get_tushare_token")
    print("  load_env_file()  # 加载.env文件")
    print("  token = get_tushare_token()  # 获取token")