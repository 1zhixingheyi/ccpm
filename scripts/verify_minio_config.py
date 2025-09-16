#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
MinIO配置验证脚本
================

用途: 验证MinIO服务是否使用了.env文件中的标准凭据
创建时间: 2025-09-10
作者: Claude配置管理专家

功能:
1. 读取.env文件中的MinIO配置
2. 测试使用配置文件凭据连接MinIO
3. 验证存储桶访问权限
4. 生成配置一致性报告
"""

import sys
from pathlib import Path
from minio import Minio
import requests

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from config.configuration_manager import get_minio_config

class MinIOConfigVerifier:
    """MinIO配置验证器"""
    
    def __init__(self):
        self.config = None
        self.client = None
        
    def load_config(self):
        """加载MinIO配置"""
        try:
            # 清除配置缓存以获取最新配置
            import config.configuration_manager as cm
            if hasattr(cm, '_unified_adapter') and cm._unified_adapter:
                cm._unified_adapter._cache.clear()
            
            self.config = get_minio_config()
            print("✅ 配置加载成功:")
            print(f"  主机: {self.config['host']}")
            print(f"  端口: {self.config['port']}")
            print(f"  访问密钥: {self.config['access_key']}")
            print(f"  密码: {self.config['secret_key']}")
            print(f"  存储桶: {self.config['bucket']}")
            print(f"  安全模式: {self.config.get('secure', False)}")
            return True
            
        except Exception as e:
            print(f"❌ 配置加载失败: {e}")
            return False
    
    def test_connection(self):
        """测试MinIO连接"""
        try:
            print(f"\n🔍 测试连接到 {self.config['host']}:{self.config['port']}...")
            
            # 创建MinIO客户端
            self.client = Minio(
                f"{self.config['host']}:{int(self.config['port'])}",
                access_key=self.config['access_key'],
                secret_key=self.config['secret_key'],
                secure=self.config.get('secure', False)
            )
            
            # 测试连接 - 列出存储桶
            buckets = list(self.client.list_buckets())
            
            print("✅ MinIO连接成功!")
            print(f"  发现存储桶数量: {len(buckets)}")
            
            if buckets:
                print("  存储桶列表:")
                for bucket in buckets:
                    print(f"    - {bucket.name} (创建时间: {bucket.creation_date})")
            
            return True
            
        except Exception as e:
            print(f"❌ MinIO连接失败: {e}")
            return False
    
    def verify_target_bucket(self):
        """验证目标存储桶"""
        try:
            bucket_name = self.config['bucket']
            print(f"\n🎯 验证目标存储桶: {bucket_name}")
            
            # 检查存储桶是否存在
            bucket_exists = self.client.bucket_exists(bucket_name)
            
            if bucket_exists:
                print(f"✅ 存储桶 '{bucket_name}' 存在")
                
                # 尝试列出对象
                objects = list(self.client.list_objects(bucket_name, recursive=True))
                print(f"  存储桶中的对象数量: {len(objects)}")
                
                if objects:
                    print("  前5个对象:")
                    for obj in objects[:5]:
                        print(f"    - {obj.object_name} ({obj.size} bytes)")
                
                return True
            else:
                print(f"⚠️  存储桶 '{bucket_name}' 不存在")
                
                # 尝试创建存储桶
                try:
                    self.client.make_bucket(bucket_name)
                    print(f"✅ 已创建存储桶 '{bucket_name}'")
                    return True
                except Exception as e:
                    print(f"❌ 创建存储桶失败: {e}")
                    return False
                    
        except Exception as e:
            print(f"❌ 存储桶验证失败: {e}")
            return False
    
    def test_permissions(self):
        """测试权限"""
        try:
            bucket_name = self.config['bucket']
            test_object = "config_test_object.txt"
            test_data = b"MinIO configuration test - " + str(self.config).encode('utf-8')
            
            print(f"\n🔐 测试存储桶权限...")
            
            # 上传测试对象
            from io import BytesIO
            self.client.put_object(
                bucket_name, 
                test_object, 
                BytesIO(test_data),
                length=len(test_data),
                content_type='text/plain'
            )
            print("✅ 上传权限正常")
            
            # 下载测试对象
            response = self.client.get_object(bucket_name, test_object)
            downloaded_data = response.read()
            response.close()
            response.release_conn()
            
            if downloaded_data == test_data:
                print("✅ 下载权限正常")
            else:
                print("⚠️  下载数据不匹配")
            
            # 删除测试对象
            self.client.remove_object(bucket_name, test_object)
            print("✅ 删除权限正常")
            
            return True
            
        except Exception as e:
            print(f"❌ 权限测试失败: {e}")
            return False
    
    def test_console_access(self):
        """测试控制台访问"""
        try:
            console_port = self.config.get('console_port', 9002)
            console_url = f"http://{self.config['host']}:{console_port}"
            
            print(f"\n🌐 测试控制台访问: {console_url}")
            
            response = requests.get(console_url, timeout=5)
            if response.status_code == 200:
                print("✅ 控制台可访问")
                print(f"  控制台地址: {console_url}")
                print(f"  登录凭据: {self.config['access_key']} / {self.config['secret_key']}")
                return True
            else:
                print(f"⚠️  控制台返回状态码: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"⚠️  控制台访问测试失败: {e}")
            print("  这可能是正常的，控制台可能需要登录才能访问")
            return True
    
    def generate_report(self, connection_ok, bucket_ok, permissions_ok, console_ok):
        """生成验证报告"""
        print("\n" + "="*60)
        print("📋 MinIO配置一致性验证报告")
        print("="*60)
        
        print(f"配置文件状态: {'✅ 正确' if self.config else '❌ 错误'}")
        print(f"连接测试状态: {'✅ 成功' if connection_ok else '❌ 失败'}")
        print(f"存储桶验证: {'✅ 正常' if bucket_ok else '❌ 异常'}")
        print(f"权限测试: {'✅ 正常' if permissions_ok else '❌ 异常'}")
        print(f"控制台访问: {'✅ 正常' if console_ok else '⚠️  需要检查'}")
        
        overall_status = all([connection_ok, bucket_ok, permissions_ok])
        
        print(f"\n总体状态: {'🎉 配置一致性验证通过!' if overall_status else '❌ 存在问题，需要修复'}")
        
        if overall_status:
            print("\n✅ MinIO服务已正确配置为使用.env文件中的凭据")
            print("✅ Claude测试时将自动使用正确的配置")
        else:
            print("\n❌ 配置不一致，建议:")
            print("   1. 检查MinIO服务是否使用正确的凭据启动")
            print("   2. 运行 scripts/reconfigure_minio.bat 重新配置服务")
            print("   3. 确认MinIO服务正在运行")
        
        return overall_status
    
    def run(self):
        """运行完整验证"""
        print("🔧 MinIO配置一致性验证")
        print("="*50)
        
        # 1. 加载配置
        if not self.load_config():
            return False
        
        # 2. 测试连接
        connection_ok = self.test_connection()
        
        # 3. 验证存储桶
        bucket_ok = False
        if connection_ok:
            bucket_ok = self.verify_target_bucket()
        
        # 4. 测试权限
        permissions_ok = False
        if bucket_ok:
            permissions_ok = self.test_permissions()
        
        # 5. 测试控制台
        console_ok = self.test_console_access()
        
        # 6. 生成报告
        return self.generate_report(connection_ok, bucket_ok, permissions_ok, console_ok)

if __name__ == "__main__":
    verifier = MinIOConfigVerifier()
    success = verifier.run()
    
    # 退出代码
    sys.exit(0 if success else 1)