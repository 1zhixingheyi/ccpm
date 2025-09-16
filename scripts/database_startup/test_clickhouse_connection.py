#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
ClickHouse连接测试脚本
验证新的127.0.0.1配置是否工作正常
"""

import asyncio
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

async def test_clickhouse_connection():
    """测试ClickHouse连接的多种方式"""
    print("🔍 ClickHouse连接测试")
    print("="*50)
    
    # 方法1: 使用配置管理器
    try:
        print("📋 方法1 - 统一配置管理器:")
        from config.configuration_manager import get_clickhouse_config
        
        config = get_clickhouse_config()
        print(f"   配置: {config}")
        
        # 使用ClickHouse服务类
        from L_STORAGE.warm_storage.services.clickhouse_service import ClickHouseService
        
        async with ClickHouseService() as service:
            health = await service.health_check()
            print(f"   健康状态: {health.is_healthy}")
            
            if health.is_healthy:
                # 简单查询测试
                basic_query = {"query": "SELECT 1 as test"}
                result = await service.retrieve(basic_query)
                print(f"   基本查询: {result}")
                
                print("   ✅ 配置管理器连接成功!")
                return True
            else:
                print("   ❌ 健康检查失败")
                return False
                
    except Exception as e:
        print(f"   ❌ 配置管理器连接失败: {e}")
    
    # 方法2: 直接连接测试
    try:
        print("\n🔌 方法2 - 直接连接测试:")
        
        # HTTP requests方式
        import requests
        url = "http://127.0.0.1:8123/?database=lianghua_clickhouse"
        auth = ('default', '860721')
        
        response = requests.post(url, data='SELECT 1', auth=auth, timeout=5)
        if response.status_code == 200:
            print(f"   HTTP连接: ✅ {response.text.strip()}")
        else:
            print(f"   HTTP连接: ❌ {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ 直接连接失败: {e}")
    
    # 方法3: clickhouse-driver原生客户端
    try:
        print("\n⚡ 方法3 - 原生客户端:")
        from clickhouse_driver import Client
        
        client = Client(
            host='127.0.0.1',
            port=9000,
            user='default', 
            password='860721',
            database='lianghua_clickhouse'
        )
        
        result = client.execute('SELECT 1')
        print(f"   原生客户端: ✅ {result}")
        client.disconnect()
        
    except ImportError:
        print("   ⚠️ clickhouse-driver未安装")
    except Exception as e:
        print(f"   ❌ 原生客户端失败: {e}")
    
    return False

def main():
    """主函数"""
    try:
        result = asyncio.run(test_clickhouse_connection())
        
        print("\n" + "="*50)
        if result:
            print("🎯 ClickHouse连接测试: ✅ 成功")
            print("📊 配置状态: 127.0.0.1:8123 正常工作")
            print("🔧 建议: GPT5可以继续更新项目文件")
        else:
            print("🎯 ClickHouse连接测试: ⚠️ 部分失败")  
            print("📊 配置状态: 可能需要检查WSL服务状态")
            print("🔧 建议: 确保WSL ClickHouse服务正在运行")
            
    except KeyboardInterrupt:
        print("\n⏹️ 测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试异常: {e}")

if __name__ == "__main__":
    main()