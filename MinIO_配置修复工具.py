#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MinIO配置修复工具
===============
修复MinIO的认证和配置问题
"""

import os
import sys
import subprocess
import time
import requests
from pathlib import Path

class MinIOConfigFixer:
    """MinIO配置修复器"""
    
    def __init__(self):
        self.expected_access_key = "lianghua_minio"
        self.expected_secret_key = "liuyan860721"
        self.api_port = 9001
        self.console_port = 9002
        self.data_path = Path("E:/Database/databases/minio")
        self.minio_exe = Path("E:/Programs/DatabaseTools/MinIO/minio.exe")
    
    def check_current_status(self):
        """检查当前MinIO状态"""
        print("🔍 检查MinIO当前状态...")
        
        # 检查进程
        try:
            result = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq minio.exe'], 
                                  capture_output=True, text=True)
            process_running = 'minio.exe' in result.stdout
            print(f"   进程状态: {'运行中' if process_running else '未运行'}")
        except:
            process_running = False
            print("   进程状态: 检查失败")
        
        # 检查端口
        try:
            result = subprocess.run(['netstat', '-an'], capture_output=True, text=True)
            api_port_open = f':90{self.api_port % 100}' in result.stdout
            console_port_open = f':90{self.console_port % 100}' in result.stdout
            print(f"   API端口(9001): {'开放' if api_port_open else '关闭'}")
            print(f"   控制台端口(9002): {'开放' if console_port_open else '关闭'}")
        except:
            api_port_open = console_port_open = False
        
        return process_running, api_port_open, console_port_open
    
    def stop_minio_service(self):
        """停止MinIO服务"""
        print("⏹️ 停止MinIO服务...")
        
        try:
            # 终止MinIO进程
            result = subprocess.run(['taskkill', '/F', '/IM', 'minio.exe'], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                print("   ✅ MinIO服务已停止")
                time.sleep(2)
                return True
            else:
                print("   ⚠️ 没有找到运行中的MinIO进程")
                return True
        except Exception as e:
            print(f"   ❌ 停止服务失败: {e}")
            return False
    
    def create_minio_data_directory(self):
        """创建MinIO数据目录"""
        print("📁 创建MinIO数据目录...")
        
        try:
            self.data_path.mkdir(parents=True, exist_ok=True)
            print(f"   ✅ 数据目录已创建: {self.data_path}")
            return True
        except Exception as e:
            print(f"   ❌ 创建目录失败: {e}")
            return False
    
    def start_minio_with_correct_credentials(self):
        """使用正确的凭证启动MinIO"""
        print("🚀 启动MinIO服务...")
        
        if not self.minio_exe.exists():
            print(f"   ❌ MinIO可执行文件不存在: {self.minio_exe}")
            return False
        
        if not self.create_minio_data_directory():
            return False
        
        try:
            # 设置环境变量
            env = os.environ.copy()
            env['MINIO_ROOT_USER'] = self.expected_access_key
            env['MINIO_ROOT_PASSWORD'] = self.expected_secret_key
            
            # 启动命令
            cmd = [
                str(self.minio_exe),
                'server',
                str(self.data_path),
                '--address', f':{self.api_port}',
                '--console-address', f':{self.console_port}'
            ]
            
            print(f"   启动命令: {' '.join(cmd)}")
            print(f"   数据目录: {self.data_path}")
            print(f"   访问密钥: {self.expected_access_key}")
            print(f"   秘密密钥: {self.expected_secret_key}")
            
            # 在新窗口中启动MinIO
            subprocess.Popen(
                cmd,
                cwd=self.data_path,
                env=env,
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )
            
            print("   ⏱️ 等待MinIO启动...")
            time.sleep(8)  # 等待启动
            
            # 验证启动
            process_running, api_port, console_port = self.check_current_status()
            
            if process_running and api_port:
                print("   ✅ MinIO启动成功")
                return True
            else:
                print("   ❌ MinIO启动验证失败")
                return False
                
        except Exception as e:
            print(f"   ❌ 启动失败: {e}")
            return False
    
    def test_minio_connection(self):
        """测试MinIO连接"""
        print("🧪 测试MinIO连接...")
        
        try:
            from minio import Minio
            
            client = Minio(
                f"localhost:{self.api_port}",
                access_key=self.expected_access_key,
                secret_key=self.expected_secret_key,
                secure=False
            )
            
            # 测试连接
            buckets = client.list_buckets()
            bucket_count = len(buckets)
            
            print(f"   ✅ 连接成功，发现 {bucket_count} 个bucket")
            
            # 创建测试bucket
            test_bucket = "test-bucket"
            if not client.bucket_exists(test_bucket):
                client.make_bucket(test_bucket)
                print(f"   ✅ 创建测试bucket: {test_bucket}")
            
            return True
            
        except Exception as e:
            print(f"   ❌ 连接测试失败: {e}")
            return False
    
    def show_access_info(self):
        """显示访问信息"""
        print("\n" + "="*60)
        print("📋 MinIO访问信息")
        print("="*60)
        print(f"API地址: http://localhost:{self.api_port}")
        print(f"控制台地址: http://localhost:{self.console_port}")
        print(f"访问密钥: {self.expected_access_key}")
        print(f"秘密密钥: {self.expected_secret_key}")
        print(f"数据目录: {self.data_path}")
        print("\n在代码中使用:")
        print(f"""
from minio import Minio

client = Minio(
    'localhost:{self.api_port}',
    access_key='{self.expected_access_key}',
    secret_key='{self.expected_secret_key}',
    secure=False
)
        """)
    
    def fix_minio_configuration(self):
        """修复MinIO配置"""
        print("🔧 开始修复MinIO配置")
        print("="*60)
        
        # 1. 检查当前状态
        process_running, api_port, console_port = self.check_current_status()
        
        # 2. 如果服务运行中，先停止
        if process_running:
            if not self.stop_minio_service():
                print("❌ 无法停止现有服务，修复失败")
                return False
        
        # 3. 使用正确凭证重新启动
        if not self.start_minio_with_correct_credentials():
            print("❌ MinIO启动失败")
            return False
        
        # 4. 测试连接
        if not self.test_minio_connection():
            print("❌ 连接测试失败")
            return False
        
        # 5. 显示访问信息
        self.show_access_info()
        
        print("\n✅ MinIO配置修复完成！")
        return True

def main():
    """主函数"""
    fixer = MinIOConfigFixer()
    success = fixer.fix_minio_configuration()
    return success

if __name__ == "__main__":
    success = main()
    if success:
        print("🎉 修复成功！现在可以正常使用MinIO了。")
    else:
        print("❌ 修复失败，请手动检查MinIO配置。")