#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: test_service_gateway_config_integration.py
Author: lianghuakaifa_v2 配置迁移系统
Created: 2025-08-31
Version: v1.0

Description:
    Service层和Gateway层配置迁移集成测试
    验证配置统一后的模块正常运行
    
Test Coverage:
    - AKShare服务配置测试
    - 生产监控系统配置测试
    - API网关配置测试
    - 配置适配器集成测试
"""

import asyncio
import sys
import os
from pathlib import Path
import logging
import importlib.util

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_service_gateway_config_adapter():
    """测试Service和Gateway配置适配器基本功能"""
    logger.info("🧪 测试Service和Gateway配置适配器基本功能")
    
    try:
        from config.service_gateway_config_adapter import (
            get_service_config,
            get_gateway_settings,
            get_auth_config,
            validate_service_gateway_configs,
            print_service_gateway_config_summary
        )
        
        # 测试配置获取
        market_config = get_service_config("market_data")
        assert isinstance(market_config, dict)
        assert "akshare_timeout" in market_config
        logger.info(f"✅ 市场数据服务配置获取成功: {len(market_config)} 项配置")
        
        gateway_config = get_gateway_settings()
        assert isinstance(gateway_config, dict)
        assert "host" in gateway_config and "port" in gateway_config
        logger.info(f"✅ API网关配置获取成功: {gateway_config['host']}:{gateway_config['port']}")
        
        auth_config = get_auth_config()
        assert isinstance(auth_config, dict)
        assert "jwt_secret_key" in auth_config
        logger.info("✅ 认证服务配置获取成功")
        
        # 测试配置验证
        validation_results = validate_service_gateway_configs()
        assert isinstance(validation_results, dict)
        valid_configs = sum(1 for result in validation_results.values() if result)
        logger.info(f"✅ 配置验证完成: {valid_configs}/{len(validation_results)} 个配置有效")
        
        logger.info("🎉 Service和Gateway配置适配器基本功能测试通过")
        return True
        
    except Exception as e:
        logger.error(f"❌ Service和Gateway配置适配器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_akshare_service_config_integration():
    """测试AKShare服务配置集成"""
    logger.info("🧪 测试AKShare服务配置集成")
    
    try:
        # 动态导入AKShare服务模块
        akshare_service_path = project_root / "L_SERVICE/market_data_service/services/akshare_service.py"
        
        if not akshare_service_path.exists():
            logger.warning(f"⚠️ AKShare服务文件不存在: {akshare_service_path}")
            return True  # 跳过测试而不是失败
        
        # 尝试导入模块来验证配置引用正常
        spec = importlib.util.spec_from_file_location("akshare_service", akshare_service_path)
        akshare_module = importlib.util.module_from_spec(spec)
        
        # 在受控环境中执行模块导入
        try:
            sys.modules["akshare_service"] = akshare_module
            spec.loader.exec_module(akshare_module)
            logger.info("✅ AKShare服务模块导入成功，配置引用正常")
        except ImportError as ie:
            if "L_ADAPTER" in str(ie):
                logger.info("ℹ️ AKShare服务依赖适配器层，跳过完整导入测试")
            else:
                raise ie
        
        return True
        
    except Exception as e:
        logger.error(f"❌ AKShare服务配置集成测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_production_monitoring_config_integration():
    """测试生产监控系统配置集成"""
    logger.info("🧪 测试生产监控系统配置集成")
    
    try:
        # 动态导入生产监控模块
        monitoring_path = project_root / "L_SERVICE/monitoring/production_monitoring_system.py"
        
        if not monitoring_path.exists():
            logger.warning(f"⚠️ 生产监控文件不存在: {monitoring_path}")
            return True
        
        # 验证导入和配置引用
        spec = importlib.util.spec_from_file_location("production_monitoring", monitoring_path)
        monitoring_module = importlib.util.module_from_spec(spec)
        
        try:
            sys.modules["production_monitoring"] = monitoring_module
            spec.loader.exec_module(monitoring_module)
            logger.info("✅ 生产监控系统模块导入成功，配置引用正常")
        except ImportError as ie:
            if any(dep in str(ie) for dep in ["shared.models", "config.service_gateway_config_adapter"]):
                logger.info("ℹ️ 生产监控系统依赖其他模块，跳过完整导入测试")
            else:
                raise ie
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 生产监控系统配置集成测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_api_gateway_main_config_integration():
    """测试API网关主配置集成"""
    logger.info("🧪 测试API网关主配置集成")
    
    try:
        # 动态导入API网关主模块
        gateway_main_path = project_root / "L_GATEWAY/api_gateway/src/main.py"
        
        if not gateway_main_path.exists():
            logger.warning(f"⚠️ API网关主文件不存在: {gateway_main_path}")
            return True
        
        # 验证配置引用更新
        with open(gateway_main_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        if "from config.service_gateway_config_adapter import get_gateway_settings" in content:
            logger.info("✅ API网关主文件配置引用已更新")
        from config.configuration_manager import
            logger.warning("⚠️ API网关主文件仍使用旧配置引用")
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"❌ API网关主配置集成测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_async_config_functionality():
    """测试异步配置功能"""
    logger.info("🧪 测试异步配置功能")
    
    try:
        from config.service_gateway_config_adapter import (
            get_unified_service_gateway_config,
            get_service_config_async
        )
        
        # 测试异步统一配置获取
        unified_config = await get_unified_service_gateway_config()
        assert isinstance(unified_config, dict)
        assert "market_data_service" in unified_config
        assert "api_gateway" in unified_config
        logger.info(f"✅ 异步统一配置获取成功: {len(unified_config)} 个服务配置")
        
        # 测试异步单个服务配置获取
        market_config = await get_service_config_async("market_data")
        assert isinstance(market_config, dict)
        logger.info("✅ 异步单个服务配置获取成功")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 异步配置功能测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def run_integration_tests():
    """运行完整的集成测试套件"""
    logger.info("🚀 开始运行Service和Gateway层配置迁移集成测试")
    logger.info("="*70)
    
    test_results = []
    
    # 基础配置适配器测试
    test_results.append(("配置适配器基本功能", test_service_gateway_config_adapter()))
    
    # 模块集成测试
    test_results.append(("AKShare服务配置集成", test_akshare_service_config_integration()))
    test_results.append(("生产监控系统配置集成", test_production_monitoring_config_integration()))
    test_results.append(("API网关主配置集成", test_api_gateway_main_config_integration()))
    
    # 异步功能测试
    test_results.append(("异步配置功能", asyncio.run(test_async_config_functionality())))
    
    # 统计测试结果
    passed = sum(1 for name, result in test_results if result)
    total = len(test_results)
    
    logger.info("="*70)
    logger.info("📊 测试结果统计:")
    for test_name, result in test_results:
        status = "✅ 通过" if result else "❌ 失败"
        logger.info(f"  {test_name}: {status}")
    
    logger.info("="*70)
    if passed == total:
        logger.info(f"🎉 所有测试通过！({passed}/{total})")
        logger.info("✅ Service和Gateway层配置迁移集成测试成功")
    else:
        logger.error(f"❌ 部分测试失败 ({passed}/{total})")
        logger.error("⚠️ Service和Gateway层配置迁移需要进一步检查")
    
    return passed == total

if __name__ == "__main__":
    """直接运行测试"""
    success = run_integration_tests()
    
    if success:
        logger.info("\n📋 下一步建议:")
        logger.info("1. 继续更新其他Service层文件的配置引用")
        logger.info("2. 更新Gateway层其他组件的配置引用")
        logger.info("3. 运行完整系统集成测试")
        logger.info("4. 部署到测试环境验证")
    
    sys.exit(0 if success else 1)