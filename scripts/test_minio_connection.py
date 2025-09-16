#!/usr/bin/env python3
"""
MinIO连接测试脚本
调试MinIO连接和配置问题
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from minio import Minio
from config.configuration_manager import get_minio_config

def test_minio_connection():
    """测试MinIO连接"""
    print("🔧 MinIO连接测试")
    print("=" * 50)
    
    try:
        # 获取配置
        config = get_minio_config()
        print(f"📋 MinIO配置:")
        print(f"  - 主机: {config['host']}")
        print(f"  - 端口: {config['port']}")
        print(f"  - 访问密钥: {config['access_key']}")
        print(f"  - 存储桶: {config['bucket']}")
        print(f"  - 安全连接: {config['secure']}")
        print()
        
        # 尝试连接
        endpoint = f"{config['host']}:{config['port']}"
        print(f"🔗 尝试连接: {endpoint}")
        
        client = Minio(
            endpoint,
            access_key=config['access_key'],
            secret_key=config['secret_key'],
            secure=config['secure']
        )
        
        # 测试列出存储桶
        print("📂 测试列出存储桶...")
        buckets = list(client.list_buckets())
        print(f"✅ 成功连接！发现 {len(buckets)} 个存储桶:")
        for bucket in buckets:
            print(f"  - {bucket.name} (创建于 {bucket.creation_date})")
        
        # 测试指定存储桶
        bucket_name = config['bucket']
        print(f"\n🗂️  测试存储桶: {bucket_name}")
        if client.bucket_exists(bucket_name):
            print(f"✅ 存储桶 {bucket_name} 存在")
        else:
            print(f"⚠️  存储桶 {bucket_name} 不存在，尝试创建...")
            try:
                client.make_bucket(bucket_name)
                print(f"✅ 成功创建存储桶 {bucket_name}")
            except Exception as e:
                print(f"❌ 创建存储桶失败: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ MinIO连接失败: {e}")
        print(f"错误类型: {type(e).__name__}")
        return False

def test_different_ports():
    """测试不同端口的MinIO连接"""
    print("\n🔍 测试不同端口...")
    print("=" * 30)
    
    ports = [9000, 9001, 9002]
    access_key = "lianghua_minio"
    secret_key = "liuyan860721"
    
    for port in ports:
        try:
            print(f"🔌 测试端口 {port}...")
            client = Minio(
                f"localhost:{port}",
                access_key=access_key,
                secret_key=secret_key,
                secure=False
            )
            buckets = list(client.list_buckets())
            print(f"✅ 端口 {port} 可用，发现 {len(buckets)} 个存储桶")
        except Exception as e:
            print(f"❌ 端口 {port} 不可用: {e}")

if __name__ == "__main__":
    print("🚀 开始MinIO连接诊断...")
    
    # 1. 标准配置测试
    success = test_minio_connection()
    
    # 2. 如果失败，测试不同端口
    if not success:
        test_different_ports()
    
    print("\n🎉 MinIO连接诊断完成！")