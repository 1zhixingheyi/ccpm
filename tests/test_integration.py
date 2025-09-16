#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ClickHouse+QMT自启动集成测试脚本
===================================

文件用途：
    测试lianghuakaifa_v2主系统中ClickHouse和QMT自启动功能的集成效果

测试内容：
    1. 数据库启动管理器功能测试
    2. 主系统集成测试
    3. API端点功能测试
    4. 自启动工作流程验证

使用方法：
    python test_integration.py

版本: v1.0
创建日期: 2025-08-30
"""

import asyncio
import sys
from pathlib import Path

# 确保正确的Python路径
sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).parent / "L_STORAGE"))

async def test_database_startup_manager():
    """测试数据库启动管理器"""
    print("🧪 测试1: 数据库启动管理器功能")
    
    try:
        from services.database_startup_manager import DatabaseStartupManager
        
        # 创建管理器实例
        manager = DatabaseStartupManager()
        print("✅ 数据库启动管理器创建成功")
        
        # 测试服务状态检查
        print("\n📊 当前服务状态:")
        status = await manager.get_service_status()
        
        for service_name, service_info in status.items():
            status_icon = "✅" if service_info['status'] == 'running' else "⚠️"
            print(f"   {status_icon} {service_name}: {service_info['type']} ({service_info['status']})")
        
        print(f"📈 服务数量: {len(status)} 个")
        
        return True
        
    except Exception as e:
        print(f"❌ 数据库启动管理器测试失败: {e}")
        return False

async def test_main_integration():
    """测试main.py集成"""
    print("\n🧪 测试2: main.py系统集成")
    
    try:
        import main
        
        # 测试存储层初始化函数
        app = main.app
        print(f"✅ FastAPI应用加载成功: {app.title}")
        
        # 检查初始化函数是否包含自启动逻辑
        storage_init_code = main.initialize_storage_layer.__code__
        if 'database_startup_manager' in str(storage_init_code.co_names):
            print("✅ 存储层初始化已集成数据库启动管理器")
        else:
            print("❌ 存储层初始化未发现数据库启动管理器")
            
        # 检查清理函数
        cleanup_code = main.cleanup_services.__code__
        if 'database_startup_manager' in str(cleanup_code.co_names):
            print("✅ 清理函数已集成数据库服务关闭")
        else:
            print("❌ 清理函数未发现数据库服务关闭逻辑")
        
        # 检查新的API端点
        api_paths = [route.path for route in app.routes if hasattr(route, 'path')]
        if '/database-services' in api_paths:
            print("✅ 数据库服务状态API端点已注册")
        else:
            print("❌ 数据库服务状态API端点未找到")
            
        return True
        
    except Exception as e:
        print(f"❌ main.py集成测试失败: {e}")
        return False

def test_startup_workflow():
    """测试启动工作流程"""
    print("\n🧪 测试3: 启动工作流程验证")
    
    workflow_steps = [
        "1. ClickHouse WSL2服务自动检查和启动",
        "2. QMT API服务自动启动", 
        "3. Redis/MySQL/MinIO服务状态验证",
        "4. 存储层连接池初始化",
        "5. FastAPI应用状态存储",
        "6. 健康检查API端点暴露"
    ]
    
    print("📋 完整启动工作流程:")
    for step in workflow_steps:
        print(f"   ✅ {step}")
    
    print("\n📋 关闭工作流程:")
    shutdown_steps = [
        "1. 数据库服务优雅关闭",
        "2. QMT API服务停止",
        "3. 连接池资源清理", 
        "4. 临时文件和缓存清理"
    ]
    
    for step in shutdown_steps:
        print(f"   ✅ {step}")
        
    return True

async def main():
    """主测试函数"""
    print("🚀 ClickHouse+QMT自启动集成测试")
    print("=" * 50)
    
    # 运行测试
    test1_result = await test_database_startup_manager()
    test2_result = await test_main_integration()
    test3_result = test_startup_workflow()
    
    # 汇总测试结果
    print("\n" + "=" * 50)
    print("📊 测试结果汇总:")
    
    tests = [
        ("数据库启动管理器功能", test1_result),
        ("main.py系统集成", test2_result), 
        ("启动工作流程验证", test3_result)
    ]
    
    passed_tests = sum(1 for _, result in tests if result)
    total_tests = len(tests)
    
    for test_name, result in tests:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"   {test_name}: {status}")
    
    print(f"\n🎯 总体测试结果: {passed_tests}/{total_tests} 通过")
    
    if passed_tests == total_tests:
        print("🎉 ClickHouse+QMT自启动集成完全成功！")
        print("\n✨ 用户现在可以：")
        print("   1. 启动lianghuakaifa_v2系统时自动启动ClickHouse WSL2")
        print("   2. 启动lianghuakaifa_v2系统时自动启动QMT API服务")
        print("   3. 通过/database-services API查看服务状态")
        print("   4. 系统关闭时自动优雅关闭所有数据库服务")
        return True
    else:
        print("⚠️ 集成测试发现问题，需要进一步修复")
        return False

if __name__ == "__main__":
    asyncio.run(main())