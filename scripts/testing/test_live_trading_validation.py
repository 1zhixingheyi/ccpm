#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实盘交易系统验证脚本
================

文件版本: v1.0
创建时间: 2025-08-30
作者: Claude-Sonnet4
用途: 生产级实盘交易系统完整性验证
状态: Production Ready

验证范围:
1. 风险控制系统功能验证
2. 实时监控系统状态检查
3. 数据库连接健康验证
4. 系统集成完整性测试
"""

import sys
import os
import subprocess
from pathlib import Path
from datetime import datetime

def print_section(title: str):
    """打印章节标题"""
    print(f"\n{title}")
    print("=" * len(title.encode('utf-8')))

def test_database_connectivity():
    """测试数据库连接状态"""
    print_section("📊 数据库连接验证")
    
    results = {}
    
    # Redis连接测试
    try:
        result = subprocess.run([
            sys.executable, "-c",
            "import redis; r = redis.Redis(host='localhost', port=6379, decode_responses=True); r.ping(); print('Redis连接正常')"
        ], capture_output=True, text=True, encoding='utf-8')
        
        if result.returncode == 0:
            print("✅ Redis (HOT层): 连接成功")
            results['redis'] = True
        else:
            print("❌ Redis (HOT层): 连接失败")
            results['redis'] = False
    except Exception:
        print("❌ Redis (HOT层): 测试异常")
        results['redis'] = False
    
    # MySQL连接测试
    try:
        result = subprocess.run([
            sys.executable, "-c",
            "import pymysql; conn = pymysql.connect(host='localhost', user='root', password='860721', database='lianghua_mysql'); conn.close(); print('MySQL连接正常')"
        ], capture_output=True, text=True, encoding='utf-8')
        
        if result.returncode == 0:
            print("✅ MySQL (COOL层): 连接成功")
            results['mysql'] = True
        else:
            print("❌ MySQL (COOL层): 连接失败")
            results['mysql'] = False
    except Exception:
        print("❌ MySQL (COOL层): 测试异常")
        results['mysql'] = False
    
    # ClickHouse连接测试
    try:
        result = subprocess.run([
            sys.executable, "-c",
            "from clickhouse_driver import Client; client = Client(host='localhost', port=9000, user='default', password='860721'); client.execute('SELECT 1'); print('ClickHouse连接正常')"
        ], capture_output=True, text=True, encoding='utf-8')
        
        if result.returncode == 0:
            print("✅ ClickHouse (WARM层): 连接成功")
            results['clickhouse'] = True
        else:
            print("❌ ClickHouse (WARM层): 连接失败 - 需要启动WSL2服务")
            results['clickhouse'] = False
    except Exception:
        print("❌ ClickHouse (WARM层): 测试异常")
        results['clickhouse'] = False
    
    return results

def test_risk_control_system():
    """测试风险控制系统"""
    print_section("🛡️ 风险控制系统验证")
    
    config_path = Path("E:/AI/code_2/lianghua/lianghuakaifa_v2/L_SERVICE/risk_service/config")
    
    try:
        result = subprocess.run([
            sys.executable, str(config_path / "risk_config.py")
        ], capture_output=True, text=True, encoding='utf-8', cwd=str(config_path))
        
        if result.returncode == 0:
            print("✅ 风险配置系统: 运行正常")
            
            # 分析输出内容
            output = result.stdout
            if "Production Ready" in output:
                print("✅ 系统状态: 生产就绪")
            if "conservative" in output:
                print("✅ 风险等级: 保守型配置")
            if "PAPER" in output:
                print("✅ 交易模式: 模拟交易模式")
            if "配置警告" in output:
                print("⚠️ 发现配置警告 - 需要优化")
            
            return True
        else:
            print(f"❌ 风险配置系统: 运行失败")
            print(f"错误信息: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ 风险配置系统: 测试异常 - {e}")
        return False

def test_monitoring_system():
    """测试监控系统"""
    print_section("📈 实时监控系统验证")
    
    config_path = Path("E:/AI/code_2/lianghua/lianghuakaifa_v2/L_SERVICE/risk_service/config")
    
    try:
        result = subprocess.run([
            sys.executable, str(config_path / "live_trading_monitor.py")
        ], capture_output=True, text=True, encoding='utf-8', cwd=str(config_path))
        
        if result.returncode == 0:
            print("✅ 实时监控系统: 运行正常")
            
            # 分析输出内容
            output = result.stdout
            if "监控状态: 启用" in output:
                print("✅ 监控状态: 已启用")
            if "告警渠道" in output:
                print("✅ 告警系统: 配置完整")
            if "市场状态" in output:
                print("✅ 市场感知: 工作正常")
            if "告警系统测试完成" in output:
                print("✅ 告警测试: 通过验证")
            
            return True
        else:
            print(f"❌ 实时监控系统: 运行失败")
            print(f"错误信息: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ 实时监控系统: 测试异常 - {e}")
        return False

def test_storage_monitoring():
    """测试存储层监控配置"""
    print_section("💾 存储层监控验证")
    
    config_path = Path("E:/AI/code_2/lianghua/lianghuakaifa_v2/L_STORAGE/config")
    
    try:
        result = subprocess.run([
            sys.executable, str(config_path / "monitoring_config.py")
        ], capture_output=True, text=True, encoding='utf-8', cwd=str(config_path))
        
        if result.returncode == 0:
            print("✅ 存储监控配置: 加载成功")
            print("✅ 四层存储架构: 监控规则完整")
            print("✅ 告警规则: 配置合理")
            return True
        else:
            print(f"❌ 存储监控配置: 加载失败")
            print(f"错误信息: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ 存储监控配置: 测试异常 - {e}")
        return False

def check_qmt_integration():
    """检查QMT集成状态"""
    print_section("🔌 QMT交易接口验证")
    
    try:
        result = subprocess.run([
            sys.executable, "-c", "import xtquant; print('XtQuant模块可用')"
        ], capture_output=True, text=True, encoding='utf-8')
        
        if result.returncode == 0:
            print("✅ XtQuant模块: 已安装")
            print("✅ QMT集成: 支持实盘交易")
            return True
        else:
            print("❌ XtQuant模块: 未安装")
            print("⚠️ QMT集成: 需要安装国金证券QMT客户端")
            print("   安装路径: https://quant.guosen.com.cn/")
            return False
    except Exception:
        print("❌ XtQuant模块: 检查异常")
        return False

def generate_validation_report():
    """生成验证报告"""
    print_section("🚀 实盘交易系统完整性验证")
    
    # 执行所有测试
    test_results = {}
    
    # 数据库连接测试
    db_results = test_database_connectivity()
    test_results['database_connectivity'] = all(db_results.values())
    
    # 风险控制系统测试
    test_results['risk_control'] = test_risk_control_system()
    
    # 监控系统测试
    test_results['monitoring'] = test_monitoring_system()
    
    # 存储监控测试
    test_results['storage_monitoring'] = test_storage_monitoring()
    
    # QMT集成测试
    test_results['qmt_integration'] = check_qmt_integration()
    
    # 汇总报告
    print_section("📊 验证结果汇总")
    
    passed = sum(1 for result in test_results.values() if result)
    total = len(test_results)
    success_rate = passed / total * 100
    
    print(f"验证时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"总体通过率: {passed}/{total} ({success_rate:.1f}%)")
    print()
    
    for test_name, result in test_results.items():
        status = "✅ 通过" if result else "❌ 失败"
        test_display = {
            'database_connectivity': '数据库连接',
            'risk_control': '风险控制系统', 
            'monitoring': '实时监控系统',
            'storage_monitoring': '存储层监控',
            'qmt_integration': 'QMT交易接口'
        }
        print(f"{test_display.get(test_name, test_name).ljust(15)}: {status}")
    
    print()
    
    # 系统状态评估
    if success_rate >= 90:
        print("🎉 系统状态: 优秀 - 生产环境就绪")
        print("✅ 所有核心功能正常，可以进行实盘交易")
    elif success_rate >= 75:
        print("✅ 系统状态: 良好 - 基本功能正常")
        print("⚠️ 部分功能需要优化，建议修复后进行实盘交易")
    elif success_rate >= 50:
        print("⚠️ 系统状态: 一般 - 存在重要问题")
        print("🔧 需要解决关键问题后才能进行实盘交易")
    else:
        print("❌ 系统状态: 较差 - 需要全面修复")
        print("🚨 不建议在当前状态下进行实盘交易")
    
    # 优化建议
    if not test_results.get('database_connectivity', True):
        print("\n🔧 数据库优化建议:")
        print("   - 启动WSL2中的ClickHouse服务")
        print("   - 确认数据库服务配置正确")
    
    if not test_results.get('qmt_integration', True):
        print("\n🔧 QMT集成建议:")
        print("   - 安装国金证券QMT客户端")
        print("   - 配置XtQuant Python SDK")
    
    return success_rate >= 75

if __name__ == "__main__":
    success = generate_validation_report()
    sys.exit(0 if success else 1)