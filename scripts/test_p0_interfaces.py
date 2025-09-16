#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P0级核心接口测试验证
验证P0级9个核心交易接口的可用性和数据库配置

Author: 量化交易系统开发团队
Date: 2025-09-02
Version: 1.0
Purpose: 验证混合架构P0级接口的完整性和可用性
"""

import sys
import pymysql
import logging
import asyncio
import json
import os
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime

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

class P0InterfaceTester:
    """P0级接口测试器"""
    
    def __init__(self):
        self.connection = None
        self.p0_interfaces = []
        self.test_results = {}
    
    def connect_mysql(self):
        """连接MySQL数据库"""
        try:
            self.connection = pymysql.connect(**MYSQL_CONFIG)
            logger.info("✅ MySQL数据库连接成功")
            return True
        except Exception as e:
            logger.error(f"❌ MySQL连接失败: {e}")
            return False
    
    def load_p0_config(self):
        """从数据库加载P0级接口配置"""
        if not self.connection:
            return False
            
        try:
            cursor = self.connection.cursor()
            
            # 查询P0级接口配置
            cursor.execute("""
                SELECT interface_name, description, data_source, backup_source, config_json
                FROM hybrid_interface_config
                WHERE priority = 'P0' AND is_active = TRUE
                ORDER BY interface_name
            """)
            
            results = cursor.fetchall()
            self.p0_interfaces = []
            
            for row in results:
                interface_name, description, data_source, backup_source, config_json = row
                config = json.loads(config_json) if config_json else {}
                
                self.p0_interfaces.append({
                    'interface_name': interface_name,
                    'description': description,
                    'data_source': data_source,
                    'backup_source': backup_source,
                    'config': config
                })
            
            logger.info(f"✅ 成功加载 {len(self.p0_interfaces)} 个P0级接口配置")
            cursor.close()
            return True
            
        except Exception as e:
            logger.error(f"❌ 加载P0配置失败: {e}")
            return False
    
    def test_tushare_interfaces(self):
        """测试Tushare数据源接口"""
        tushare_results = {}
        
        try:
            import tushare as ts
            
            # 检查token
            tushare_token = os.getenv('TUSHARE_TOKEN')
            if not tushare_token:
                logger.error("❌ 未找到TUSHARE_TOKEN环境变量")
                return {'error': '缺少TUSHARE_TOKEN'}
            
            # 初始化API
            pro = ts.pro_api(tushare_token)
            
            # 测试Tushare接口
            for interface in self.p0_interfaces:
                if interface['data_source'] == 'Tushare':
                    try:
                        interface_name = interface['interface_name']
                        logger.info(f"🧪 测试Tushare接口: {interface_name}")
                        
                        if interface_name == 'daily':
                            # 测试日线数据
                            result = pro.daily(ts_code='000001.SZ', limit=5)
                            tushare_results[interface_name] = {
                                'status': 'success',
                                'records': len(result) if hasattr(result, '__len__') else 0,
                                'sample_data': result.head(2).to_dict() if hasattr(result, 'head') else str(result)[:200]
                            }
                            logger.info(f"✅ {interface_name}: 获取{len(result)}条记录")
                        
                    except Exception as e:
                        logger.error(f"❌ Tushare接口测试失败 {interface_name}: {e}")
                        tushare_results[interface_name] = {'status': 'error', 'error': str(e)}
            
            return tushare_results
            
        except ImportError:
            logger.error("❌ Tushare库未安装")
            return {'error': 'Tushare库未安装'}
        except Exception as e:
            logger.error(f"❌ Tushare测试异常: {e}")
            return {'error': str(e)}
    
    def test_akshare_interfaces(self):
        """测试AKShare数据源接口"""
        akshare_results = {}
        
        try:
            import akshare as ak
            
            # 测试AKShare接口
            for interface in self.p0_interfaces:
                if interface['data_source'] == 'AKShare':
                    try:
                        interface_name = interface['interface_name']
                        logger.info(f"🧪 测试AKShare接口: {interface_name}")
                        
                        if interface_name == 'stock_zh_a_hist_min_em':
                            # 测试1分钟K线
                            result = ak.stock_zh_a_hist_min_em(symbol='000001', period='1', start_date='20250901', end_date='20250902')
                            akshare_results[interface_name] = {
                                'status': 'success',
                                'records': len(result) if hasattr(result, '__len__') else 0,
                                'sample_data': result.head(2).to_dict() if hasattr(result, 'head') else str(result)[:200]
                            }
                            logger.info(f"✅ {interface_name}: 获取{len(result)}条记录")
                            
                        elif interface_name == 'stock_zh_a_hist_min_em_5':
                            # 测试5分钟K线
                            result = ak.stock_zh_a_hist_min_em(symbol='000001', period='5', start_date='20250901', end_date='20250902')
                            akshare_results[interface_name] = {
                                'status': 'success',
                                'records': len(result) if hasattr(result, '__len__') else 0,
                                'sample_data': result.head(2).to_dict() if hasattr(result, 'head') else str(result)[:200]
                            }
                            logger.info(f"✅ {interface_name}: 获取{len(result)}条记录")
                        
                    except Exception as e:
                        logger.error(f"❌ AKShare接口测试失败 {interface_name}: {e}")
                        akshare_results[interface_name] = {'status': 'error', 'error': str(e)}
            
            return akshare_results
            
        except ImportError:
            logger.error("❌ AKShare库未安装")
            return {'error': 'AKShare库未安装'}
        except Exception as e:
            logger.error(f"❌ AKShare测试异常: {e}")
            return {'error': str(e)}
    
    def test_qmt_interfaces(self):
        """测试QMT数据源接口"""
        qmt_results = {}
        
        logger.info("🧪 QMT接口测试 (模拟模式)")
        
        # QMT接口需要QMT环境，这里进行模拟测试
        for interface in self.p0_interfaces:
            if interface['data_source'] == 'QMT':
                interface_name = interface['interface_name']
                logger.info(f"🧪 模拟QMT接口: {interface_name}")
                
                # 模拟QMT接口响应
                if interface_name in ['stock_zh_a_spot_em', 'subscribe_quote']:
                    # 行情接口
                    qmt_results[interface_name] = {
                        'status': 'simulated',
                        'message': '需要QMT环境支持，当前为模拟测试',
                        'required_setup': 'QMT客户端安装和行情权限配置'
                    }
                elif interface_name in ['order_stock', 'query_stock_asset', 'query_stock_positions', 'query_stock_orders']:
                    # 交易接口
                    qmt_results[interface_name] = {
                        'status': 'simulated',
                        'message': '需要QMT实盘交易环境，当前为模拟测试',
                        'required_setup': 'QMT交易账户和实盘交易权限配置'
                    }
        
        return qmt_results
    
    def test_interface_coverage(self):
        """测试接口覆盖率"""
        try:
            # 根据41接口清单检查P0级接口覆盖
            expected_p0_interfaces = {
                'daily': '日K线数据',
                'stock_zh_a_hist_min_em': '1分钟K线',
                'stock_zh_a_hist_min_em_5': '5分钟K线', 
                'stock_zh_a_spot_em': 'Level1实时快照',
                'subscribe_quote': '实时推送订阅',
                'order_stock': '实盘交易下单',
                'query_stock_asset': '账户资产查询',
                'query_stock_positions': '股票持仓查询',
                'query_stock_orders': '委托订单状态查询'
            }
            
            current_interfaces = {iface['interface_name'] for iface in self.p0_interfaces}
            expected_interfaces = set(expected_p0_interfaces.keys())
            
            covered = current_interfaces.intersection(expected_interfaces)
            missing = expected_interfaces - current_interfaces
            
            coverage_result = {
                'expected_count': len(expected_interfaces),
                'current_count': len(current_interfaces),
                'covered_count': len(covered),
                'coverage_rate': len(covered) / len(expected_interfaces) * 100,
                'covered_interfaces': list(covered),
                'missing_interfaces': list(missing)
            }
            
            logger.info("📊 P0级接口覆盖率分析:")
            logger.info(f"   期望接口数: {coverage_result['expected_count']}")
            logger.info(f"   当前接口数: {coverage_result['current_count']}")
            logger.info(f"   覆盖接口数: {coverage_result['covered_count']}")
            logger.info(f"   覆盖率: {coverage_result['coverage_rate']:.1f}%")
            
            if missing:
                logger.warning(f"   缺失接口: {missing}")
            
            return coverage_result
            
        except Exception as e:
            logger.error(f"❌ 接口覆盖率测试失败: {e}")
            return {'error': str(e)}
    
    def generate_test_report(self):
        """生成测试报告"""
        try:
            report = {
                'test_time': datetime.now().isoformat(),
                'test_summary': {
                    'total_p0_interfaces': len(self.p0_interfaces),
                    'data_sources': {}
                },
                'test_results': self.test_results,
                'recommendations': []
            }
            
            # 统计数据源分布
            for interface in self.p0_interfaces:
                source = interface['data_source']
                if source not in report['test_summary']['data_sources']:
                    report['test_summary']['data_sources'][source] = 0
                report['test_summary']['data_sources'][source] += 1
            
            # 生成建议
            if 'tushare' in self.test_results:
                tushare_success = len([r for r in self.test_results['tushare'].values() 
                                     if isinstance(r, dict) and r.get('status') == 'success'])
                if tushare_success > 0:
                    report['recommendations'].append('✅ Tushare接口工作正常，可用于历史数据获取')
                else:
                    report['recommendations'].append('⚠️ Tushare接口需要检查token配置')
            
            if 'akshare' in self.test_results:
                akshare_success = len([r for r in self.test_results['akshare'].values() 
                                      if isinstance(r, dict) and r.get('status') == 'success'])
                if akshare_success > 0:
                    report['recommendations'].append('✅ AKShare接口工作正常，可用于免费数据获取')
                else:
                    report['recommendations'].append('⚠️ AKShare接口需要检查网络连接')
            
            if 'qmt' in self.test_results:
                report['recommendations'].append('🔧 QMT接口需要配置QMT环境和实盘交易权限')
            
            # 保存报告
            report_path = project_root / 'logs' / f'p0_interface_test_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
            report_path.parent.mkdir(exist_ok=True)
            
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            
            logger.info(f"📄 测试报告已保存: {report_path}")
            return report
            
        except Exception as e:
            logger.error(f"❌ 生成测试报告失败: {e}")
            return None
    
    def close_connection(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            logger.info("✅ 数据库连接已关闭")

def main():
    """主函数"""
    print("🧪 P0级核心接口测试验证")
    print("=" * 60)
    
    tester = P0InterfaceTester()
    
    try:
        # 1. 连接数据库
        print("📶 步骤1: 连接MySQL数据库")
        if not tester.connect_mysql():
            print("❌ 数据库连接失败，退出测试")
            return False
        
        # 2. 加载P0配置
        print("\n📋 步骤2: 加载P0级接口配置")
        if not tester.load_p0_config():
            print("❌ 加载P0配置失败，退出测试")
            return False
        
        # 3. 测试各数据源接口
        print("\n🧪 步骤3: 测试数据源接口")
        
        print("\n   3.1 测试Tushare接口:")
        tushare_results = tester.test_tushare_interfaces()
        tester.test_results['tushare'] = tushare_results
        
        print("\n   3.2 测试AKShare接口:")
        akshare_results = tester.test_akshare_interfaces()
        tester.test_results['akshare'] = akshare_results
        
        print("\n   3.3 测试QMT接口:")
        qmt_results = tester.test_qmt_interfaces()
        tester.test_results['qmt'] = qmt_results
        
        # 4. 接口覆盖率测试
        print("\n📊 步骤4: 接口覆盖率分析")
        coverage_result = tester.test_interface_coverage()
        tester.test_results['coverage'] = coverage_result
        
        # 5. 生成测试报告
        print("\n📄 步骤5: 生成测试报告")
        report = tester.generate_test_report()
        
        # 显示测试结果摘要
        print("\n✅ P0级核心接口测试完成!")
        print("📊 测试结果摘要:")
        print(f"   - 总接口数: {len(tester.p0_interfaces)}")
        
        if 'tushare' in tester.test_results:
            tushare_success = len([r for r in tester.test_results['tushare'].values() 
                                  if isinstance(r, dict) and r.get('status') == 'success'])
            print(f"   - Tushare成功: {tushare_success}个接口")
        
        if 'akshare' in tester.test_results:
            akshare_success = len([r for r in tester.test_results['akshare'].values() 
                                  if isinstance(r, dict) and r.get('status') == 'success'])
            print(f"   - AKShare成功: {akshare_success}个接口")
        
        if 'qmt' in tester.test_results:
            qmt_count = len([r for r in tester.test_results['qmt'].values() if isinstance(r, dict)])
            print(f"   - QMT模拟: {qmt_count}个接口 (需要环境配置)")
        
        if 'coverage' in tester.test_results:
            coverage_rate = tester.test_results['coverage'].get('coverage_rate', 0)
            print(f"   - 覆盖率: {coverage_rate:.1f}%")
        
        print("\n🎯 下一步建议:")
        if report and 'recommendations' in report:
            for rec in report['recommendations']:
                print(f"   {rec}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ P0接口测试异常: {e}")
        return False
        
    finally:
        tester.close_connection()

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)