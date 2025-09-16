#!/usr/bin/env python3
"""
适配器层环境验证脚本
文件: tests/adapter_layer_validation.py
"""

import asyncio
import sys
import os
import importlib
import traceback
from datetime import datetime
from typing import Dict, List, Optional, Any
import logging

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AdapterEnvironmentValidator:
    """适配器环境验证器"""
    
    def __init__(self):
        self.test_results = {}
        self.required_packages = {
            'akshare': '1.9.0+',
            'tushare': '1.2.0+', 
            'backtrader': '1.9.0+',
            'pandas': '1.5.0+',
            'numpy': '1.20.0+',
            'requests': '2.25.0+',
            'asyncio': 'builtin'
        }
    
    async def validate_package_installation(self) -> Dict[str, bool]:
        """验证量化库安装状态"""
        results = {}
        logger.info("🔍 开始验证量化库安装状态...")
        
        for package, min_version in self.required_packages.items():
            try:
                if package == 'asyncio':
                    # asyncio是内置模块
                    import asyncio as test_asyncio
                    results[package] = {
                        'installed': True,
                        'version': 'builtin',
                        'status': 'OK'
                    }
                    logger.info(f"✅ {package}: builtin")
                else:
                    module = importlib.import_module(package)
                    version = getattr(module, '__version__', 'Unknown')
                    results[package] = {
                        'installed': True,
                        'version': version,
                        'status': 'OK'
                    }
                    logger.info(f"✅ {package}: v{version}")
            except ImportError as e:
                results[package] = {
                    'installed': False,
                    'error': str(e),
                    'status': 'MISSING'
                }
                logger.warning(f"⚠️ {package}: 未安装 - {e}")
        
        return results
    
    async def validate_adapter_interfaces(self) -> Dict[str, Any]:
        """验证适配器接口"""
        logger.info("🔍 开始验证适配器接口...")
        results = {}
        
        # 验证基础适配器接口
        try:
            import sys
            import os
            
            # 添加L_ADAPTER到Python路径
            adapter_layer_path = os.path.join(os.getcwd(), 'L_ADAPTER')
            if adapter_layer_path not in sys.path:
                sys.path.insert(0, adapter_layer_path)
            
            # 验证基础接口文件是否存在
            base_interfaces = [
                'L_ADAPTER/base/interfaces/data_source_interface.py',
                'L_ADAPTER/base/interfaces/strategy_interface.py',
                'L_ADAPTER/base/interfaces/trading_interface.py',
                'L_ADAPTER/base/interfaces/broker_interface.py'
            ]
            
            interface_status = {}
            for interface_path in base_interfaces:
                interface_name = os.path.basename(interface_path).replace('.py', '')
                if os.path.exists(interface_path):
                    interface_status[interface_name] = True
                    logger.info(f"✅ 接口文件存在: {interface_name}")
                else:
                    interface_status[interface_name] = False
                    logger.warning(f"⚠️ 接口文件缺失: {interface_name}")
            
            results['base_interfaces'] = interface_status
            results['status'] = 'OK' if all(interface_status.values()) else 'PARTIAL'
            
        except Exception as e:
            results['base_interfaces'] = {
                'error': str(e),
                'status': 'FAILED'
            }
            logger.error(f"❌ 基础适配器接口验证失败: {e}")
        
        return results
    
    async def validate_configuration(self) -> Dict[str, Any]:
        """验证适配器配置"""
        logger.info("🔍 开始验证适配器配置...")
        results = {}
        
        try:
            # 检查配置文件是否存在
            config_files = [
                'config/settings.py',
                'L_ADAPTER/base/interfaces/__init__.py',
                'L_ADAPTER/__init__.py'
            ]
            
            config_status = {}
            for config_file in config_files:
                if os.path.exists(config_file):
                    config_status[config_file] = True
                    logger.info(f"✅ 配置文件存在: {config_file}")
                else:
                    config_status[config_file] = False
                    logger.warning(f"⚠️ 配置文件缺失: {config_file}")
            
            results['config_files'] = config_status
            results['status'] = 'OK' if any(config_status.values()) else 'FAILED'
                    
        except Exception as e:
            results['configuration_error'] = str(e)
            logger.error(f"❌ 配置验证失败: {e}")
        
        return results
    
    async def validate_adapter_structure(self) -> Dict[str, Any]:
        """验证适配器目录结构"""
        logger.info("🔍 开始验证适配器目录结构...")
        results = {}
        
        try:
            # 检查关键目录结构
            required_dirs = [
                'L_ADAPTER/data_adapters',
                'L_ADAPTER/strategy_adapters',
                'L_ADAPTER/trading_adapters',
                'L_ADAPTER/backtest_adapters',
                'L_ADAPTER/base',
                'L_ADAPTER/tests'
            ]
            
            dir_status = {}
            for dir_path in required_dirs:
                dir_name = os.path.basename(dir_path)
                if os.path.exists(dir_path) and os.path.isdir(dir_path):
                    dir_status[dir_name] = True
                    logger.info(f"✅ 目录存在: {dir_name}")
                else:
                    dir_status[dir_name] = False
                    logger.warning(f"⚠️ 目录缺失: {dir_name}")
            
            results['directory_structure'] = dir_status
            results['status'] = 'OK' if all(dir_status.values()) else 'PARTIAL'
            
        except Exception as e:
            results['structure_error'] = str(e)
            logger.error(f"❌ 目录结构验证失败: {e}")
        
        return results

# 执行环境验证
async def run_environment_validation():
    """运行环境验证"""
    validator = AdapterEnvironmentValidator()
    
    print("=" * 80)
    print("🚀 轨道B - 适配器层环境验证开始")
    print("=" * 80)
    
    # 包安装验证
    package_results = await validator.validate_package_installation()
    
    # 接口验证
    interface_results = await validator.validate_adapter_interfaces()
    
    # 配置验证
    config_results = await validator.validate_configuration()
    
    # 结构验证
    structure_results = await validator.validate_adapter_structure()
    
    # 生成报告
    total_packages = len(package_results)
    installed_packages = len([p for p in package_results.values() if p.get('installed', False)])
    
    print(f"\n📊 环境验证结果:")
    print(f"量化库安装: {installed_packages}/{total_packages}")
    print(f"接口状态: {interface_results.get('status', 'UNKNOWN')}")
    print(f"配置状态: {config_results.get('status', 'UNKNOWN')}")
    print(f"结构状态: {structure_results.get('status', 'UNKNOWN')}")
    
    # 详细报告
    print(f"\n📋 详细验证报告:")
    print("包安装详情:")
    for pkg, info in package_results.items():
        status_icon = "✅" if info.get('installed', False) else "❌"
        print(f"  {status_icon} {pkg}: {info.get('status', 'UNKNOWN')}")
    
    # 计算总体成功率
    success_indicators = [
        installed_packages >= total_packages * 0.7,  # 至少70%的包已安装
        interface_results.get('status') in ['OK', 'PARTIAL'],
        config_results.get('status') == 'OK',
        structure_results.get('status') in ['OK', 'PARTIAL']
    ]
    
    success_rate = sum(success_indicators) / len(success_indicators)
    
    if success_rate >= 0.75:  # 75%成功率
        print("✅ 环境验证通过 - 可以进入下一阶段")
        return True
    else:
        print("❌ 环境验证失败 - 需要修复问题")
        print(f"成功率: {success_rate:.2%}")
        return False

if __name__ == "__main__":
    success = asyncio.run(run_environment_validation())
    sys.exit(0 if success else 1)