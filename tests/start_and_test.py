#!/usr/bin/env python3
"""
启动服务器并测试
"""
import asyncio
import json
import subprocess
import time
import sys
from pathlib import Path

async def start_server_and_test():
    """启动服务器并进行测试"""
    print("🚀 启动 lianghuakaifa_v2 服务器...")
    
    # 启动服务器进程
    server_process = None
    try:
        # 启动服务器（后台运行）
        server_process = subprocess.Popen([
            sys.executable, "main.py"
        ], cwd=Path(__file__).parent)
        
        print("⏳ 等待服务器启动...")
        await asyncio.sleep(3)  # 等待服务器启动
        
        # 检查服务器是否还在运行
        if server_process.poll() is None:
            print("✅ 服务器已启动")
            
            # 测试API端点
            print("\n🧪 测试API端点...")
            try:
                import urllib.request
                import urllib.error
                
                # 测试根路径
                try:
                    with urllib.request.urlopen("http://localhost:8000/") as response:
                        data = json.loads(response.read().decode('utf-8'))
                        print(f"✅ 根路径测试通过")
                        print(f"   系统: {data.get('system', 'unknown')}")
                        print(f"   版本: {data.get('version', 'unknown')}")
                except Exception as e:
                    print(f"❌ 根路径测试失败: {e}")
                
                # 测试健康检查
                try:
                    with urllib.request.urlopen("http://localhost:8000/health") as response:
                        data = json.loads(response.read().decode('utf-8'))
                        print(f"✅ 健康检查测试通过")
                        print(f"   系统状态: {data.get('system', 'unknown')}")
                        
                        # 显示各层级状态
                        layers = data.get('layers', {})
                        for layer, status in layers.items():
                            print(f"   {layer}: {status}")
                except Exception as e:
                    print(f"❌ 健康检查测试失败: {e}")
                
                # 测试系统信息
                try:
                    with urllib.request.urlopen("http://localhost:8000/info") as response:
                        data = json.loads(response.read().decode('utf-8'))
                        print(f"✅ 系统信息测试通过")
                        print(f"   架构: {data.get('architecture', 'unknown')}")
                except Exception as e:
                    print(f"❌ 系统信息测试失败: {e}")
                    
                print("\n🎉 API测试完成！")
                
            except ImportError:
                print("❌ 无法导入urllib.request")
                
        else:
            print("❌ 服务器启动失败")
            
    finally:
        # 关闭服务器
        if server_process and server_process.poll() is None:
            print("\n🛑 正在关闭服务器...")
            server_process.terminate()
            try:
                server_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server_process.kill()
            print("✅ 服务器已关闭")

if __name__ == "__main__":
    asyncio.run(start_server_and_test())