#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
MinIO连接调试脚本
================

调试MinIO连接问题的专门脚本

Author: 量化交易系统开发团队
Created: 2025-09-02
"""

import os
import logging
from minio import Minio
from minio.error import S3Error

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def test_minio_connection():
    """测试MinIO连接"""
    
    # 从环境变量获取配置
    host = os.getenv('MINIO_HOST', 'localhost')
    port = os.getenv('MINIO_PORT', '9001')
    access_key = os.getenv('MINIO_ACCESS_KEY', 'lianghua_minio')
    secret_key = os.getenv('MINIO_SECRET_KEY', 'liuyan860721')
    
    endpoint = f"{host}:{port}"
    logger.info(f"尝试连接MinIO: {endpoint}")
    logger.info(f"Access Key: {access_key}")
    logger.info(f"Secret Key: {secret_key[:8]}...")
    
    try:
        # 创建MinIO客户端
        client = Minio(
            endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=False  # 不使用HTTPS
        )
        
        logger.info("✅ MinIO客户端创建成功")
        
        # 测试列出存储桶
        logger.info("测试列出存储桶...")
        buckets = client.list_buckets()
        
        logger.info(f"✅ 成功列出 {len(buckets)} 个存储桶:")
        for bucket in buckets:
            logger.info(f"  - {bucket.name} (创建时间: {bucket.creation_date})")
        
        return True
        
    except S3Error as e:
        logger.error(f"❌ MinIO S3错误: {e}")
        logger.error(f"错误代码: {e.code}")
        logger.error(f"错误消息: {e.message}")
        if hasattr(e, 'resource'):
            logger.error(f"资源: {e.resource}")
        return False
        
    except Exception as e:
        logger.error(f"❌ MinIO连接异常: {e}")
        logger.error(f"异常类型: {type(e)}")
        return False

def test_different_endpoints():
    """测试不同的端点配置"""
    
    test_configs = [
        {'endpoint': 'localhost:9001', 'desc': '配置的端口9001'},
        {'endpoint': 'localhost:9000', 'desc': '备用端口9000'},
        {'endpoint': '127.0.0.1:9001', 'desc': 'IP地址端口9001'},
        {'endpoint': '127.0.0.1:9000', 'desc': 'IP地址端口9000'},
    ]
    
    access_key = 'lianghua_minio'
    secret_key = 'liuyan860721'
    
    for config in test_configs:
        logger.info(f"\n测试配置: {config['desc']} ({config['endpoint']})")
        try:
            client = Minio(
                config['endpoint'],
                access_key=access_key,
                secret_key=secret_key,
                secure=False
            )
            
            # 尝试列出存储桶
            buckets = client.list_buckets()
            logger.info(f"✅ {config['desc']} - 成功连接，{len(buckets)}个存储桶")
            
        except Exception as e:
            logger.error(f"❌ {config['desc']} - 连接失败: {e}")

def main():
    logger.info("开始MinIO连接调试...")
    logger.info("=" * 50)
    
    # 测试标准连接
    logger.info("1. 测试标准环境变量配置")
    success = test_minio_connection()
    
    # 测试不同端点
    logger.info("\n2. 测试不同端点配置")
    test_different_endpoints()
    
    logger.info("=" * 50)

if __name__ == "__main__":
    main()