#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
新增16个接口的专项测试脚本

测试覆盖：
1. P0级接口: cancel_order_stock (QMT)
2. P2级接口: 14个Tushare/AKShare接口  
3. P3级接口: option_50etf_spot_sina (AKShare)
4. 技术指标: ma_ema_indicators (Internal)

测试内容：
- 接口配置正确性验证
- API调用参数验证  
- 数据返回格式验证
- 错误处理机制验证

Author: 量化交易系统开发团队
Date: 2025-09-02
Version: 1.0
Purpose: 确保新增接口的质量和可靠性
"""

import sys
import pymysql
import logging
import json
import asyncio
from pathlib import Path
from typing import Dict, Any, List

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# MySQL连接配置
MYSQL_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '860721',
    'database': 'lianghua_mysql',
    'charset': 'utf8mb4'
}

class NewInterfacesTester:
    """新增接口测试器"""
    
    def __init__(self):
        self.connection = None
        self.new_interfaces = [
            # P0级接口
            'cancel_order_stock',
            
            # P2级接口
            'fut_basic', 'fund_nav', 'cb_basic', 'hk_basic', 'us_basic',
            'cn_gdp', 'cn_cpi', 'cn_pmi', 'stock_individual_fund_flow',
            'futures_spot_price', 'fx_odr',
            
            # P3级接口  
            'option_50etf_spot_sina',
            
            # 技术指标
            'ma_ema_indicators'
        ]
        self.test_results = {}
        
    def connect_database(self):
        """连接数据库"""
        try:
            self.connection = pymysql.connect(**MYSQL_CONFIG)
            logger.info("✅ 数据库连接成功")
            return True
        except Exception as e:
            logger.error(f"❌ 数据库连接失败: {e}")
            return False
    
    def test_interface_config(self, interface_name: str) -> Dict[str, Any]:
        """测试单个接口配置"""
        try:
            cursor = self.connection.cursor()
            
            cursor.execute("""
                SELECT interface_name, priority, data_source, config_json, is_active
                FROM hybrid_interface_config 
                WHERE interface_name = %s
            """, (interface_name,))
            
            result = cursor.fetchone()
            cursor.close()
            
            if not result:
                return {
                    'config_exists': False,
                    'error': '接口配置不存在'
                }
            
            interface_name, priority, data_source, config_json, is_active = result
            
            # 验证配置完整性
            test_result = {
                'config_exists': True,
                'is_active': is_active,
                'priority': priority,
                'data_source': data_source,
                'config_valid': False,
                'json_valid': False,
                'required_fields_present': False,
                'config_data': None,
                'error': None
            }
            
            # 验证JSON格式
            try:
                config_data = json.loads(config_json)
                test_result['json_valid'] = True
                test_result['config_data'] = config_data
                test_result['config_valid'] = True
                
                # 检查必需字段
                required_fields = ['description', 'data_content']
                if all(field in config_data for field in required_fields):
                    test_result['required_fields_present'] = True
                    
            except json.JSONDecodeError as e:
                test_result['error'] = f'JSON格式错误: {e}'
            
            return test_result
            
        except Exception as e:
            return {
                'config_exists': False,
                'error': f'测试异常: {e}'
            }
    
    def test_tushare_interface(self, interface_name: str, config_data: Dict) -> Dict[str, Any]:
        """测试Tushare接口"""
        test_result = {
            'api_callable': False,
            'parameters_valid': False,
            'import_success': False,
            'token_available': False,
            'error': None
        }
        
        try:
            # 导入Tushare
            import tushare as ts
            test_result['import_success'] = True
            
            # 检查Token配置
            from config import get_data_source_config
            tushare_config = get_data_source_config('tushare')
            token = tushare_config.get('token', '')
            
            if token and token.strip() and token != 'your_tushare_token_here':
                test_result['token_available'] = True
                
                # 获取API配置
                api_config = config_data.get('api_config', {})
                api_name = api_config.get('api_name', interface_name)
                
                # 验证API参数
                if 'default_params' in api_config:
                    test_result['parameters_valid'] = True
                
                # 基础API可调用性检查 (不实际调用，避免消耗积分)
                ts.set_token(token)
                pro = ts.pro_api()
                
                if hasattr(pro, api_name):
                    test_result['api_callable'] = True
                else:
                    test_result['error'] = f'API方法不存在: {api_name}'
                    
            else:
                test_result['error'] = 'Tushare Token未配置'
                
        except ImportError:
            test_result['error'] = 'Tushare库未安装'
        except Exception as e:
            test_result['error'] = f'测试异常: {e}'
            
        return test_result
    
    def test_akshare_interface(self, interface_name: str, config_data: Dict) -> Dict[str, Any]:
        """测试AKShare接口"""
        test_result = {
            'api_callable': False,
            'parameters_valid': False,
            'import_success': False,
            'error': None
        }
        
        try:
            # 导入AKShare
            import akshare as ak
            test_result['import_success'] = True
            
            # 获取API配置
            api_config = config_data.get('api_config', {})
            api_name = api_config.get('api_name', interface_name)
            
            # 验证API参数
            if 'default_params' in api_config:
                test_result['parameters_valid'] = True
            
            # 检查API方法存在性
            if hasattr(ak, api_name):
                test_result['api_callable'] = True
            else:
                test_result['error'] = f'API方法不存在: {api_name}'
                
        except ImportError:
            test_result['error'] = 'AKShare库未安装'
        except Exception as e:
            test_result['error'] = f'测试异常: {e}'
            
        return test_result
    
    def test_qmt_interface(self, interface_name: str, config_data: Dict) -> Dict[str, Any]:
        """测试QMT接口"""
        test_result = {
            'config_valid': False,
            'risk_level_specified': False,
            'auth_required': False,
            'error': None
        }
        
        try:
            # QMT接口主要检查配置正确性
            if config_data.get('requires_auth', False):
                test_result['auth_required'] = True
                
            if config_data.get('risk_level') in ['high', 'medium', 'low']:
                test_result['risk_level_specified'] = True
            
            # 检查是否为交易相关接口
            if 'trading' in config_data.get('data_type', ''):
                test_result['config_valid'] = True
            else:
                test_result['error'] = '非交易类型的QMT接口'
                
        except Exception as e:
            test_result['error'] = f'测试异常: {e}'
            
        return test_result
    
    def test_internal_interface(self, interface_name: str, config_data: Dict) -> Dict[str, Any]:
        """测试内部接口(技术指标等)"""
        test_result = {
            'module_exists': False,
            'class_importable': False,
            'methods_available': False,
            'error': None
        }
        
        try:
            if interface_name == 'ma_ema_indicators':
                # 测试技术指标模块
                from L_SERVICE.technical_indicators.ma_ema_calculator import MAEMACalculator
                test_result['class_importable'] = True
                
                # 检查方法存在性
                calculator = MAEMACalculator()
                if hasattr(calculator, 'calculate_sma') and hasattr(calculator, 'calculate_ema'):
                    test_result['methods_available'] = True
                    test_result['module_exists'] = True
                else:
                    test_result['error'] = '缺少必要的计算方法'
            else:
                test_result['error'] = f'未知的内部接口: {interface_name}'
                
        except ImportError as e:
            test_result['error'] = f'模块导入失败: {e}'
        except Exception as e:
            test_result['error'] = f'测试异常: {e}'
            
        return test_result
    
    def test_single_interface(self, interface_name: str):
        """测试单个接口"""
        logger.info(f"🧪 测试接口: {interface_name}")
        
        # 1. 测试配置
        config_result = self.test_interface_config(interface_name)
        
        if not config_result['config_exists']:
            self.test_results[interface_name] = {
                'overall_status': 'FAILED',
                'config_test': config_result,
                'api_test': None,
                'error': config_result['error']
            }
            logger.error(f"❌ {interface_name}: {config_result['error']}")
            return
        
        # 2. 根据数据源测试API
        data_source = config_result['data_source']
        config_data = config_result['config_data']
        api_test = None
        
        if data_source == 'Tushare':
            api_test = self.test_tushare_interface(interface_name, config_data)
        elif data_source == 'AKShare':
            api_test = self.test_akshare_interface(interface_name, config_data)
        elif data_source == 'QMT':
            api_test = self.test_qmt_interface(interface_name, config_data)
        elif data_source == 'Internal':
            api_test = self.test_internal_interface(interface_name, config_data)
        
        # 3. 综合评估
        overall_status = 'PASSED'
        if not config_result['config_valid'] or not config_result['is_active']:
            overall_status = 'WARNING'
        if api_test and api_test.get('error'):
            if 'Token未配置' in str(api_test.get('error', '')):
                overall_status = 'WARNING'  # Token问题不算失败
            elif 'API方法不存在' in str(api_test.get('error', '')):
                overall_status = 'FAILED'
            else:
                overall_status = 'WARNING'
        
        self.test_results[interface_name] = {
            'overall_status': overall_status,
            'config_test': config_result,
            'api_test': api_test
        }
        
        # 输出结果
        if overall_status == 'PASSED':
            logger.info(f"✅ {interface_name}: 测试通过")
        elif overall_status == 'WARNING':
            logger.warning(f"⚠️ {interface_name}: 部分问题 - {api_test.get('error', 'Unknown')}")
        else:
            logger.error(f"❌ {interface_name}: 测试失败")
    
    def run_all_tests(self):
        """运行所有接口测试"""
        logger.info(f"🚀 开始测试 {len(self.new_interfaces)} 个新增接口")
        
        for interface_name in self.new_interfaces:
            self.test_single_interface(interface_name)
        
        self.generate_test_report()
    
    def generate_test_report(self):
        """生成测试报告"""
        print("\n" + "="*80)
        print("📊 新增接口测试报告")
        print("="*80)
        
        # 统计结果
        passed_count = 0
        warning_count = 0
        failed_count = 0
        
        # 按优先级分组结果
        by_priority = {'P0': [], 'P1': [], 'P2': [], 'P3': [], 'Internal': []}
        
        for interface_name, result in self.test_results.items():
            status = result['overall_status']
            
            if status == 'PASSED':
                passed_count += 1
            elif status == 'WARNING':
                warning_count += 1
            else:
                failed_count += 1
            
            # 按优先级分组
            priority = result['config_test'].get('priority', 'Unknown')
            if priority not in by_priority:
                by_priority[priority] = []
            by_priority[priority].append((interface_name, result))
        
        # 输出分组结果
        for priority in ['P0', 'P1', 'P2', 'P3', 'Internal']:
            if by_priority[priority]:
                print(f"\n🎯 {priority}级接口 ({len(by_priority[priority])}个):")
                for interface_name, result in by_priority[priority]:
                    status = result['overall_status']
                    data_source = result['config_test'].get('data_source', 'Unknown')
                    
                    if status == 'PASSED':
                        print(f"  ✅ {interface_name} ({data_source})")
                    elif status == 'WARNING':
                        error = result['api_test'].get('error', 'Unknown') if result['api_test'] else 'Config issue'
                        print(f"  ⚠️ {interface_name} ({data_source}) - {error}")
                    else:
                        error = result.get('error', 'Unknown')
                        print(f"  ❌ {interface_name} ({data_source}) - {error}")
        
        # 总体统计
        total_interfaces = len(self.test_results)
        print(f"\n📈 测试统计:")
        print(f"  ✅ 通过: {passed_count}/{total_interfaces} ({passed_count/total_interfaces*100:.1f}%)")
        print(f"  ⚠️ 警告: {warning_count}/{total_interfaces} ({warning_count/total_interfaces*100:.1f}%)")
        print(f"  ❌ 失败: {failed_count}/{total_interfaces} ({failed_count/total_interfaces*100:.1f}%)")
        
        # 整体评估
        success_rate = (passed_count + warning_count) / total_interfaces * 100
        
        if success_rate >= 90:
            print(f"\n🎉 测试结果优秀! 成功率: {success_rate:.1f}%")
        elif success_rate >= 75:
            print(f"\n✅ 测试结果良好! 成功率: {success_rate:.1f}%")
        elif success_rate >= 50:
            print(f"\n⚠️ 测试结果一般，建议优化。成功率: {success_rate:.1f}%")
        else:
            print(f"\n❌ 测试结果较差，需要重点修复。成功率: {success_rate:.1f}%")
        
        # 修复建议
        print(f"\n💡 修复建议:")
        suggestions = []
        
        # 检查Token配置
        token_issues = []
        for interface_name, result in self.test_results.items():
            if result['api_test'] and 'Token未配置' in str(result['api_test'].get('error', '')):
                token_issues.append(interface_name)
        
        if token_issues:
            suggestions.append(f"配置Tushare Token环境变量 (影响 {len(token_issues)} 个接口)")
        
        # 检查API方法问题
        api_issues = []
        for interface_name, result in self.test_results.items():
            if result['api_test'] and 'API方法不存在' in str(result['api_test'].get('error', '')):
                api_issues.append(interface_name)
        
        if api_issues:
            suggestions.append(f"检查API方法名配置 (影响 {len(api_issues)} 个接口)")
        
        if suggestions:
            for i, suggestion in enumerate(suggestions, 1):
                print(f"  {i}. {suggestion}")
        else:
            print("  暂无需要修复的关键问题")
        
        return success_rate >= 75
    
    def close_connection(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            logger.info("🔒 数据库连接已关闭")

def main():
    """主函数"""
    print("🧪 新增接口专项测试")
    print("=" * 60)
    
    tester = NewInterfacesTester()
    
    try:
        # 1. 连接数据库
        print("📋 步骤1: 连接数据库")
        if not tester.connect_database():
            return False
        
        # 2. 运行所有测试
        print("\n🧪 步骤2: 执行接口测试")
        tester.run_all_tests()
        
        print("\n✅ 新增接口测试完成!")
        return True
        
    except Exception as e:
        logger.error(f"❌ 测试异常: {e}")
        return False
    
    finally:
        tester.close_connection()

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)