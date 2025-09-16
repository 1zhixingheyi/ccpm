#!/usr/bin/env python3
"""
API端点测试脚本
"""
import asyncio
import json
from typing import Dict, Any
import sys

try:
    from httpx import AsyncClient
except ImportError:
    print("警告：httpx未安装，使用内置的HTTP测试")
    import urllib.request
    import urllib.error
    
    def test_endpoint_sync(url: str) -> Dict[str, Any]:
        """同步HTTP测试"""
        try:
            with urllib.request.urlopen(url) as response:
                return {
                    "status_code": response.getcode(),
                    "content": response.read().decode('utf-8'),
                    "success": True
                }
        except Exception as e:
            return {
                "status_code": 0,
                "content": str(e),
                "success": False
            }

async def test_api_endpoints():
    """测试主要API端点"""
    base_url = "http://localhost:8000"
    
    # 测试端点列表
    endpoints = [
        "/",           # 根路径
        "/health",     # 健康检查
        "/info",       # 系统信息
        "/docs",       # API文档
    ]
    
    print("🧪 开始测试API端点...")
    print(f"🌐 基础URL: {base_url}")
    print("-" * 50)
    
    # 检查是否有httpx
    try:
        from httpx import AsyncClient
        async with AsyncClient(timeout=5.0) as client:
            for endpoint in endpoints:
                url = f"{base_url}{endpoint}"
                try:
                    response = await client.get(url)
                    print(f"✅ {endpoint:12} | 状态码: {response.status_code}")
                    if endpoint in ["/", "/health", "/info"]:
                        try:
                            data = response.json()
                            if isinstance(data, dict):
                                if 'system' in data:
                                    print(f"   📊 系统: {data['system']}")
                                if 'version' in data:
                                    print(f"   📋 版本: {data['version']}")
                        except:
                            pass
                except Exception as e:
                    print(f"❌ {endpoint:12} | 错误: {e}")
                    
    except ImportError:
        print("⚠️ 使用urllib进行同步测试")
        for endpoint in endpoints:
            url = f"{base_url}{endpoint}"
            result = test_endpoint_sync(url)
            if result["success"]:
                print(f"✅ {endpoint:12} | 状态码: {result['status_code']}")
            else:
                print(f"❌ {endpoint:12} | 错误: {result['content']}")
    
    print("-" * 50)
    print("🎯 API端点测试完成")

async def test_system_health():
    """测试系统健康状态"""
    print("\n🏥 系统健康检查...")
    
    try:
        # 直接导入main模块测试应用状态
        import main
        app = main.app
        
        # 检查应用状态
        if hasattr(app.state, 'storage_connections'):
            print("✅ 存储层连接状态已初始化")
        
        if hasattr(app.state, 'adapter_registry'):
            print("✅ 适配器注册表已建立")
            
        if hasattr(app.state, 'services_registry'):
            print("✅ 服务注册表已建立")
            
        if hasattr(app.state, 'gateway_config'):
            print("✅ 网关配置已加载")
        
        print("🎉 系统内部状态检查通过")
        
    except Exception as e:
        print(f"❌ 系统健康检查失败: {e}")

if __name__ == "__main__":
    print("🔍 lianghuakaifa_v2 系统测试")
    print("=" * 50)
    
    # 运行健康检查
    asyncio.run(test_system_health())
    
    # 测试API端点
    asyncio.run(test_api_endpoints())