#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
MinIO配置修复工具
=================

用途: 解决配置文件与实际MinIO服务凭据不匹配的问题
创建时间: 2025-09-10
作者: Claude配置管理专家

功能:
1. 检测当前MinIO服务的实际凭据
2. 提供两种修复方案选择
3. 自动更新配置文件或提供服务重配置指导
"""

import os
import sys
from pathlib import Path
from minio import Minio
import subprocess

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.append(str(project_root))

from config.configuration_manager import get_minio_config

class MinIOConfigFixer:
    """MinIO配置修复工具"""
    
    def __init__(self):
        self.host = "localhost"
        self.port = 9001
        self.test_credentials = [
            {'access_key': 'lianghua_minio', 'secret_key': 'liuyan860721', 'source': '.env配置'},
            {'access_key': 'minioadmin', 'secret_key': 'minioadmin', 'source': '默认凭据'},
            {'access_key': 'admin', 'secret_key': 'admin', 'source': '通用管理员'},
            {'access_key': 'minio', 'secret_key': 'minio123', 'source': '常用凭据'}
        ]
        
    def detect_working_credentials(self):
        """检测可用的MinIO凭据"""
        print("🔍 正在检测MinIO服务实际凭据...")
        print(f"连接目标: {self.host}:{self.port}")
        
        working_creds = None
        
        for creds in self.test_credentials:
            try:
                print(f"\n测试凭据: {creds['access_key']} ({creds['source']})")
                
                client = Minio(
                    f'{self.host}:{self.port}',
                    access_key=creds['access_key'],
                    secret_key=creds['secret_key'],
                    secure=False
                )
                
                # 测试连接
                buckets = list(client.list_buckets())
                print(f"✅ 连接成功! 发现 {len(buckets)} 个存储桶")
                
                working_creds = creds
                break
                
            except Exception as e:
                print(f"❌ 连接失败: {str(e)[:80]}...")
        
        return working_creds
    
    def get_current_config(self):
        """获取当前配置文件中的设置"""
        try:
            config = get_minio_config()
            return config
        except Exception as e:
            print(f"❌ 获取当前配置失败: {e}")
            return None
    
    def update_env_file(self, new_access_key, new_secret_key):
        """更新.env文件中的MinIO配置"""
        env_file = project_root / ".env"
        
        if not env_file.exists():
            print("❌ .env文件不存在")
            return False
        
        try:
            # 读取现有内容
            with open(env_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # 更新MinIO凭据
            updated_lines = []
            for line in lines:
                if line.startswith('MINIO_ACCESS_KEY='):
                    updated_lines.append(f'MINIO_ACCESS_KEY={new_access_key}\n')
                elif line.startswith('MINIO_SECRET_KEY='):
                    updated_lines.append(f'MINIO_SECRET_KEY={new_secret_key}\n')
                else:
                    updated_lines.append(line)
            
            # 写回文件
            with open(env_file, 'w', encoding='utf-8') as f:
                f.writelines(updated_lines)
            
            print(f"✅ 已更新 .env 文件中的MinIO凭据")
            print(f"  MINIO_ACCESS_KEY={new_access_key}")
            print(f"  MINIO_SECRET_KEY={new_secret_key}")
            return True
            
        except Exception as e:
            print(f"❌ 更新.env文件失败: {e}")
            return False
    
    def provide_service_reconfig_guide(self, target_access_key, target_secret_key):
        """提供MinIO服务重配置指导"""
        print("\n📋 MinIO服务重配置指导:")
        print("=" * 50)
        
        print("方案1: 使用环境变量重启MinIO")
        print("在命令行中设置环境变量后重启MinIO:")
        print(f"set MINIO_ROOT_USER={target_access_key}")
        print(f"set MINIO_ROOT_PASSWORD={target_secret_key}")
        print("minio.exe server E:\\Database\\databases\\minio --console-address \":9002\"")
        
        print("\n方案2: 通过配置文件")
        minio_config_dir = Path("E:/Database/databases/minio/.minio")
        print(f"1. 停止MinIO服务")
        print(f"2. 删除配置目录: {minio_config_dir}")
        print(f"3. 使用新凭据重新启动MinIO")
        
        print("\n方案3: 使用MinIO Client (mc) 重配置")
        print("1. 下载并配置mc命令行工具")
        print("2. mc alias set myminio http://localhost:9001 minioadmin minioadmin")
        print(f"3. mc admin user add myminio {target_access_key} {target_secret_key}")
        print(f"4. mc admin policy set myminio readwrite user={target_access_key}")
        
    def run(self):
        """运行配置修复工具"""
        print("🔧 MinIO配置修复工具")
        print("=" * 50)
        
        # 1. 获取当前配置
        print("1. 检查当前配置...")
        current_config = self.get_current_config()
        if current_config:
            print(f"当前配置文件设置:")
            print(f"  访问密钥: {current_config.get('access_key')}")
            print(f"  密码: {current_config.get('secret_key')}")
        
        # 2. 检测实际工作的凭据
        print("\n2. 检测MinIO服务实际凭据...")
        working_creds = self.detect_working_credentials()
        
        if not working_creds:
            print("❌ 无法检测到可用的MinIO凭据")
            print("请确保MinIO服务正在运行并检查凭据设置")
            return
        
        print(f"\n✅ 检测到工作凭据: {working_creds['access_key']} / {working_creds['secret_key']}")
        
        # 3. 检查是否需要修复
        if (current_config and 
            current_config.get('access_key') == working_creds['access_key'] and 
            current_config.get('secret_key') == working_creds['secret_key']):
            print("\n🎉 配置一致! 无需修复")
            return
        
        # 4. 提供修复选择
        print("\n⚠️  发现配置不一致!")
        print("请选择修复方案:")
        print("1. 更新配置文件以匹配实际服务 (推荐)")
        print("2. 重配置MinIO服务以匹配配置文件")
        print("3. 取消修复")
        
        try:
            choice = input("\n请输入选择 (1/2/3): ").strip()
            
            if choice == '1':
                # 更新配置文件
                success = self.update_env_file(
                    working_creds['access_key'], 
                    working_creds['secret_key']
                )
                if success:
                    print("\n🎉 配置修复完成! 建议重启应用以加载新配置")
            
            elif choice == '2':
                # 提供服务重配置指导
                if current_config:
                    self.provide_service_reconfig_guide(
                        current_config.get('access_key'),
                        current_config.get('secret_key')
                    )
                else:
                    print("❌ 无法获取目标配置")
            
            elif choice == '3':
                print("取消修复")
            
            else:
                print("❌ 无效选择")
                
        except KeyboardInterrupt:
            print("\n用户取消操作")

if __name__ == "__main__":
    fixer = MinIOConfigFixer()
    fixer.run()