"""
ClickHouse连接测试脚本
测试HTTP(8123)和TCP(9000)端口的连接状态

Author: 量化交易系统开发团队
Created: 2025-09-02
"""

import asyncio
import logging
from typing import Dict, Any

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_http_connection():
    """测试ClickHouse HTTP连接 (端口8123)"""
    try:
        import requests
        
        # 测试HTTP连接
        url = "http://127.0.0.1:8123/"
        params = {
            'user': 'default',
            'password': '860721',
            'query': 'SELECT 1'
        }
        
        response = requests.get(url, params=params, timeout=5)
        
        if response.status_code == 200:
            logger.info("✓ ClickHouse HTTP连接 (端口8123) 成功")
            return True
        else:
            logger.warning(f"✗ ClickHouse HTTP连接失败，状态码: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        logger.error("✗ ClickHouse HTTP连接失败：无法连接到localhost:8123")
        return False
    except Exception as e:
        logger.error(f"✗ ClickHouse HTTP连接异常: {e}")
        return False

def test_tcp_connection():
    """测试ClickHouse TCP连接 (端口9000)"""
    try:
        import socket
        
        # 测试TCP端口是否开放
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        
        result = sock.connect_ex(('127.0.0.1', 9000))
        sock.close()
        
        if result == 0:
            logger.info("✓ ClickHouse TCP端口 (9000) 可访问")
            return True
        else:
            logger.warning("✗ ClickHouse TCP端口 (9000) 无法访问")
            return False
            
    except Exception as e:
        logger.error(f"✗ ClickHouse TCP连接测试异常: {e}")
        return False

def test_clickhouse_connect_http():
    """测试使用clickhouse-connect的HTTP连接"""
    try:
        import clickhouse_connect
        import os
        
        # 使用环境变量配置
        client = clickhouse_connect.get_client(
            host=os.getenv('CLICKHOUSE_HOST', '127.0.0.1'),
            port=int(os.getenv('CLICKHOUSE_PORT', '8123')),  # 默认HTTP端口
            username=os.getenv('CLICKHOUSE_USER', 'default'), 
            password=os.getenv('CLICKHOUSE_PASSWORD', '860721'),
            database=os.getenv('CLICKHOUSE_DATABASE', 'default')
        )
        
        # 测试查询
        result = client.command('SELECT 1')
        
        logger.info("✓ clickhouse-connect HTTP连接 (端口8123) 成功")
        client.close()
        return True
        
    except Exception as e:
        logger.error(f"✗ clickhouse-connect HTTP连接失败: {e}")
        return False

def test_clickhouse_connect_tcp():
    """测试使用clickhouse-connect的TCP连接"""
    try:
        import clickhouse_connect
        import os
        
        # 使用环境变量配置 - TCP端口
        client = clickhouse_connect.get_client(
            host=os.getenv('CLICKHOUSE_HOST', '127.0.0.1'),
            port=int(os.getenv('CLICKHOUSE_TCP_PORT', '9000')),  # TCP端口
            username=os.getenv('CLICKHOUSE_USER', 'default'),
            password=os.getenv('CLICKHOUSE_PASSWORD', '860721'), 
            database=os.getenv('CLICKHOUSE_DATABASE', 'default'),
            interface='native'  # 强制使用原生TCP协议
        )
        
        # 测试查询
        result = client.command('SELECT 1')
        
        logger.info("✓ clickhouse-connect TCP连接 (端口9000) 成功") 
        client.close()
        return True
        
    except Exception as e:
        logger.error(f"✗ clickhouse-connect TCP连接失败: {e}")
        return False

def test_minio_connections():
    """测试MinIO不同端口连接"""
    try:
        from minio import Minio
        import os
        
        # 从环境变量获取配置
        minio_host = os.getenv('MINIO_HOST', 'localhost')
        minio_port = os.getenv('MINIO_PORT', '9000')  # MinIO实际API端口
        access_key = os.getenv('MINIO_ACCESS_KEY', 'lianghua_minio')
        secret_key = os.getenv('MINIO_SECRET_KEY', 'liuyan860721')
        
        # 测试配置的端口
        try:
            client = Minio(
                f"{minio_host}:{minio_port}",
                access_key=access_key,
                secret_key=secret_key,
                secure=False
            )
            
            # 测试基础操作
            buckets = client.list_buckets()
            logger.info(f"✓ MinIO API连接 (端口{minio_port}) 成功")
            return int(minio_port)
            
        except Exception as e:
            logger.warning(f"✗ MinIO端口{minio_port}连接失败: {e}")
        
        # 回退测试端口9000 (可能是旧配置)
        try:
            client_9000 = Minio(
                f"{minio_host}:9000",
                access_key=access_key,
                secret_key=secret_key,
                secure=False
            )
            
            buckets = client_9000.list_buckets()
            logger.info("✓ MinIO API连接 (端口9000) 成功")
            return 9000
            
        except Exception as e:
            logger.warning(f"✗ MinIO端口9000连接失败: {e}")
        
        logger.error("✗ MinIO两个端口都无法连接")
        return None
        
    except ImportError:
        logger.error("minio库未安装")
        return None
    except Exception as e:
        logger.error(f"MinIO连接测试异常: {e}")
        return None

def main():
    """主测试函数"""
    logger.info("开始ClickHouse和MinIO连接测试...")
    logger.info("="*60)
    
    # ClickHouse连接测试
    logger.info("1. ClickHouse连接测试")
    
    http_basic = test_http_connection()
    tcp_basic = test_tcp_connection()
    
    http_connect = test_clickhouse_connect_http()
    tcp_connect = test_clickhouse_connect_tcp()
    
    logger.info("="*60)
    
    # MinIO连接测试
    logger.info("2. MinIO连接测试")
    minio_port = test_minio_connections()
    
    logger.info("="*60)
    
    # 总结建议
    logger.info("3. 连接配置建议")
    
    if http_connect:
        logger.info("🔧 ClickHouse推荐配置: HTTP端口8123")
        logger.info("   DataGrip URL: jdbc:clickhouse://127.0.0.1:8123/lianghua_clickhouse")
    elif tcp_connect:
        logger.info("🔧 ClickHouse推荐配置: TCP端口9000")
        logger.info("   DataGrip需要原生TCP驱动")
    else:
        logger.error("❌ ClickHouse无可用连接，请检查服务状态")
    
    if minio_port:
        logger.info(f"🔧 MinIO推荐配置: API端口{minio_port}")
    else:
        logger.error("❌ MinIO无可用连接，请检查服务状态")
    
    logger.info("="*60)

if __name__ == "__main__":
    main()
