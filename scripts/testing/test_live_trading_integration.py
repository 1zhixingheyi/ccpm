#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实盘交易系统完整性测试脚本
========================

测试范围：
1. 风险控制系统
2. 实时监控系统
3. 配置加载验证
4. 系统集成测试
"""

import sys
import os
import asyncio
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.append(str(project_root / "L_SERVICE"))

def test_risk_config():
    """测试风险配置系统"""
    print("🛡️ 测试风险配置系统")
    print("-" * 40)
    
    try:
        from risk_service.config.risk_config import (
            get_current_risk_config, 
            get_risk_config_by_level,
            RiskLevel,
            LiveTradingRiskConfig
        )
        
        # 测试当前配置加载
        config = get_current_risk_config()
        print(f"✅ 当前配置加载成功")
        print(f"   交易模式: {config.trading_mode.value}")
        print(f"   风险等级: {config.risk_level.value}")
        print(f"   最大日亏损: {config.max_daily_loss*100}%")
        print(f"   最大单股仓位: {config.max_position_size*100}%")
        
        # 测试不同风险等级配置
        for level in RiskLevel:
            test_config = get_risk_config_by_level(level)
            print(f"✅ {level.value}配置加载成功 - 日亏损限制: {test_config.max_daily_loss*100}%")
        
        # 配置验证
        warnings = LiveTradingRiskConfig.validate_config(config)
        if warnings:
            print(f"⚠️ 配置警告: {len(warnings)}项")
            for warning in warnings:
                print(f"   - {warning}")
        else:
            print("✅ 配置验证通过")
            
        return True
    except Exception as e:
        print(f"❌ 风险配置测试失败: {e}")
        return False

async def test_live_monitor():
    """测试实时监控系统"""
    print("\n📊 测试实时监控系统")  
    print("-" * 40)
    
    try:
        from risk_service.config.live_trading_monitor import (
            create_live_trading_monitor,
            LiveTradingAlert,
            AlertSeverity,
            MonitoringMetric
        )
        from decimal import Decimal
        
        # 创建监控器
        monitor = create_live_trading_monitor()
        print("✅ 监控器创建成功")
        
        # 测试市场状态检测
        current_time = asyncio.get_event_loop().time()
        from datetime import datetime, time
        market_status = monitor._get_market_status(datetime.now().time())
        print(f"✅ 市场状态检测: {market_status.value}")
        
        # 测试告警系统
        test_alert = LiveTradingAlert(
            id="integration_test_001",
            severity=AlertSeverity.INFO,
            title="系统集成测试",
            message="实盘交易系统集成测试告警",
            metric=MonitoringMetric(
                name="system_integration",
                value=Decimal("1.0"),
                threshold=Decimal("0.8"),
                unit="score"
            )
        )
        
        await monitor._send_alert(test_alert)
        print("✅ 告警系统测试成功")
        
        return True
    except Exception as e:
        print(f"❌ 监控系统测试失败: {e}")
        return False

def test_storage_config():
    """测试存储配置"""
    print("\n💾 测试存储配置系统")
    print("-" * 40)
    
    try:
        from config.monitoring_config import get_monitoring_config
        
        config = get_monitoring_config()
        print("✅ 监控配置加载成功")
        print(f"   Prometheus: {config.prometheus_endpoint}")
        print(f"   Grafana: {config.grafana_endpoint}")
        print(f"   数据保留: {config.retention_days}天")
        
        # 测试各存储层监控配置
        storage_layers = ['redis', 'clickhouse', 'mysql', 'minio']
        for layer in storage_layers:
            layer_config = getattr(config, f"{layer}_monitoring", None)
            if layer_config:
                print(f"✅ {layer.upper()}监控配置: {len(layer_config.metrics)}个指标, {len(layer_config.alert_rules)}个告警规则")
            else:
                print(f"⚠️ {layer.upper()}监控配置缺失")
        
        return True
    except Exception as e:
        print(f"❌ 存储配置测试失败: {e}")
        return False

def test_qmt_integration():
    """测试QMT集成状态"""
    print("\n🔌 测试QMT集成状态")
    print("-" * 40)
    
    try:
        import xtquant
        print("✅ xtquant模块可用")
        return True
    except ImportError:
        print("❌ xtquant模块未安装 - QMT集成不可用")
        print("   建议: 安装国金证券QMT客户端和XtQuant SDK")
        return False

async def run_integration_test():
    """运行完整集成测试"""
    print("🚀 实盘交易系统完整性测试")
    print("=" * 50)
    
    test_results = {}
    
    # 1. 风险配置测试
    test_results['risk_config'] = test_risk_config()
    
    # 2. 实时监控测试
    test_results['live_monitor'] = await test_live_monitor()
    
    # 3. 存储配置测试
    test_results['storage_config'] = test_storage_config()
    
    # 4. QMT集成测试
    test_results['qmt_integration'] = test_qmt_integration()
    
    # 汇总结果
    print("\n📊 测试结果汇总")
    print("=" * 50)
    
    passed = sum(1 for result in test_results.values() if result)
    total = len(test_results)
    
    for test_name, result in test_results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name.ljust(20)}: {status}")
    
    print(f"\n总体通过率: {passed}/{total} ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("🎉 实盘交易系统测试全部通过！")
        return True
    else:
        print("⚠️ 部分测试失败，需要进一步修复")
        return False

if __name__ == "__main__":
    result = asyncio.run(run_integration_test())
    sys.exit(0 if result else 1)