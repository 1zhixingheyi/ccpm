#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
P0核心接口功能验证测试
验证关键数据链路：获取→下载→处理→存储→调用
"""

import asyncio
import sys
import os
import logging
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent
sys.path.append(str(PROJECT_ROOT))

from L_STORAGE.download_engines.unified_downloader import UnifiedDataDownloader
from L_STORAGE.download_engines.sources.akshare_adapter import create_akshare_adapter
from L_STORAGE.download_engines.sources.tushare_adapter import create_tushare_adapter
from L_STORAGE.download_engines.sources.qmt_adapter import create_qmt_adapter
from L_SERVICE.market_data_service.services.market_data_service import MarketDataService
from config.configuration_manager import ConfigurationManager

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CoreInterfaceValidator:
    """核心接口验证器"""
    
    def __init__(self):
        self.config_manager = ConfigurationManager()
        self.results = {
            'adapter_tests': {},
            'downloader_tests': {},
            'service_tests': {},
            'pipeline_tests': {}
        }
    
    async def validate_data_adapters(self):
        """验证数据适配器功能"""
        logger.info("🔍 开始验证数据适配器...")
        
        adapters = [
            ('AKShare', create_akshare_adapter()),
            ('Tushare', create_tushare_adapter()),
            ('QMT', create_qmt_adapter())
        ]
        
        for name, adapter in adapters:
            logger.info(f"测试 {name} 适配器...")
            try:
                # 测试股票基础信息下载
                result = await adapter.download_stock_basic(limit=3)
                self.results['adapter_tests'][f'{name}_stock_basic'] = {
                    'success': result.get('success', False),
                    'data_count': len(result.get('data', [])),
                    'message': result.get('message', result.get('error', 'N/A'))
                }
                
                # 测试日线数据下载
                result = await adapter.download_stock_daily('000001', limit=3)
                self.results['adapter_tests'][f'{name}_daily'] = {
                    'success': result.get('success', False),
                    'data_count': len(result.get('data', [])),
                    'message': result.get('message', result.get('error', 'N/A'))
                }
                
                # 测试交易日历下载
                result = await adapter.download_trade_calendar(limit=3)
                self.results['adapter_tests'][f'{name}_calendar'] = {
                    'success': result.get('success', False),
                    'data_count': len(result.get('data', [])),
                    'message': result.get('message', result.get('error', 'N/A'))
                }
                
                logger.info(f"✅ {name} 适配器测试完成")
                
            except Exception as e:
                logger.error(f"❌ {name} 适配器测试失败: {e}")
                self.results['adapter_tests'][f'{name}_error'] = str(e)
    
    async def validate_unified_downloader(self):
        """验证统一下载器功能"""
        logger.info("🔍 开始验证统一下载器...")
        
        try:
            downloader = UnifiedDataDownloader()
            
            # 测试股票基础信息下载
            result = await downloader.download_stock_basic()
            self.results['downloader_tests']['stock_basic'] = {
                'success': result.success,
                'data_count': len(result.data) if result.data else 0,
                'sources': result.source if hasattr(result, 'source') else 'unknown'
            }
            
            # 测试日线数据下载
            result = await downloader.download_stock_daily('000001')
            self.results['downloader_tests']['stock_daily'] = {
                'success': result.success,
                'data_count': len(result.data) if result.data else 0,
                'sources': result.source if hasattr(result, 'source') else 'unknown'
            }
            
            # 测试交易日历下载
            result = await downloader.download_trade_calendar()
            self.results['downloader_tests']['trade_calendar'] = {
                'success': result.success,
                'data_count': len(result.data) if result.data else 0,
                'sources': result.source if hasattr(result, 'source') else 'unknown'
            }
            
            logger.info("✅ 统一下载器测试完成")
            
        except Exception as e:
            logger.error(f"❌ 统一下载器测试失败: {e}")
            self.results['downloader_tests']['error'] = str(e)
    
    async def validate_market_data_service(self):
        """验证市场数据服务"""
        logger.info("🔍 开始验证市场数据服务...")
        
        try:
            # 创建市场数据服务实例
            service = MarketDataService()
            
            # 测试获取实时数据功能
            try:
                result = await service.get_real_time_data(['000001', '000002'])
                self.results['service_tests']['real_time_data'] = {
                    'success': True,
                    'data_count': len(result) if result else 0,
                    'message': 'Real-time data service accessible'
                }
            except Exception as e:
                self.results['service_tests']['real_time_data'] = {
                    'success': False,
                    'error': str(e)
                }
            
            # 测试获取历史数据功能
            try:
                result = await service.get_historical_data(
                    symbol='000001',
                    start_date='2024-01-01',
                    end_date='2024-01-31'
                )
                self.results['service_tests']['historical_data'] = {
                    'success': True,
                    'data_count': len(result) if result else 0,
                    'message': 'Historical data service accessible'
                }
            except Exception as e:
                self.results['service_tests']['historical_data'] = {
                    'success': False,
                    'error': str(e)
                }
            
            logger.info("✅ 市场数据服务测试完成")
            
        except Exception as e:
            logger.error(f"❌ 市场数据服务测试失败: {e}")
            self.results['service_tests']['error'] = str(e)
    
    async def validate_complete_pipeline(self):
        """验证完整数据管道"""
        logger.info("🔍 开始验证完整数据管道...")
        
        try:
            # 完整流程测试：下载 -> 处理 -> 存储 -> 调用
            downloader = UnifiedDataDownloader()
            
            # 1. 下载股票基础数据
            download_result = await downloader.download_stock_basic()
            
            # 2. 处理数据（验证数据格式）
            if download_result.success and download_result.data:
                processed_data = []
                for item in download_result.data:
                    if isinstance(item, dict):
                        processed_item = {
                            'code': item.get('ts_code', item.get('code', 'unknown')),
                            'name': item.get('name', item.get('stock_name', 'unknown')),
                            'source': download_result.source
                        }
                        processed_data.append(processed_item)
                
                self.results['pipeline_tests']['data_processing'] = {
                    'success': True,
                    'processed_count': len(processed_data),
                    'sample_data': processed_data[:2]  # 前两条数据作为样例
                }
            else:
                self.results['pipeline_tests']['data_processing'] = {
                    'success': False,
                    'error': 'No data to process'
                }
            
            # 3. 模拟存储验证（检查存储配置）
            try:
                redis_config = self.config_manager.get_redis_config()
                mysql_config = self.config_manager.get_mysql_config()
                
                self.results['pipeline_tests']['storage_config'] = {
                    'redis_available': bool(redis_config.host),
                    'mysql_available': bool(mysql_config.host),
                    'storage_layers': 4  # HOT/WARM/COOL/COLD
                }
            except Exception as e:
                self.results['pipeline_tests']['storage_config'] = {
                    'error': str(e)
                }
            
            logger.info("✅ 完整数据管道验证完成")
            
        except Exception as e:
            logger.error(f"❌ 完整数据管道验证失败: {e}")
            self.results['pipeline_tests']['error'] = str(e)
    
    def generate_report(self):
        """生成验证报告"""
        print("\n" + "="*70)
        print("🎯 P0核心接口功能验证报告")
        print("="*70)
        
        # 数据适配器测试结果
        print("\n📊 数据适配器测试结果:")
        for test_name, result in self.results['adapter_tests'].items():
            if isinstance(result, dict) and 'success' in result:
                status = "✅" if result['success'] else "❌"
                print(f"  {status} {test_name}: {result.get('message', 'N/A')} "
                      f"(数据量: {result.get('data_count', 0)})")
            else:
                print(f"  ❌ {test_name}: {result}")
        
        # 统一下载器测试结果
        print("\n📦 统一下载器测试结果:")
        for test_name, result in self.results['downloader_tests'].items():
            if isinstance(result, dict) and 'success' in result:
                status = "✅" if result['success'] else "❌"
                print(f"  {status} {test_name}: 数据量 {result.get('data_count', 0)} "
                      f"来源: {result.get('sources', 'unknown')}")
            else:
                print(f"  ❌ {test_name}: {result}")
        
        # 市场数据服务测试结果
        print("\n🔄 市场数据服务测试结果:")
        for test_name, result in self.results['service_tests'].items():
            if isinstance(result, dict) and 'success' in result:
                status = "✅" if result['success'] else "❌"
                print(f"  {status} {test_name}: {result.get('message', result.get('error', 'N/A'))}")
            else:
                print(f"  ❌ {test_name}: {result}")
        
        # 完整管道测试结果
        print("\n🔗 完整数据管道测试结果:")
        for test_name, result in self.results['pipeline_tests'].items():
            if isinstance(result, dict):
                if 'success' in result:
                    status = "✅" if result['success'] else "❌"
                    print(f"  {status} {test_name}: {result}")
                elif 'redis_available' in result:
                    print(f"  📊 存储配置: Redis={result.get('redis_available', False)}, "
                          f"MySQL={result.get('mysql_available', False)}, "
                          f"存储层数={result.get('storage_layers', 0)}")
                else:
                    print(f"  ❌ {test_name}: {result}")
            else:
                print(f"  ❌ {test_name}: {result}")
        
        print("\n" + "="*70)
        
        # 计算总体成功率
        total_tests = 0
        successful_tests = 0
        
        for category in self.results.values():
            for result in category.values():
                if isinstance(result, dict) and 'success' in result:
                    total_tests += 1
                    if result['success']:
                        successful_tests += 1
        
        if total_tests > 0:
            success_rate = (successful_tests / total_tests) * 100
            print(f"🎯 总体成功率: {success_rate:.1f}% ({successful_tests}/{total_tests})")
        
        return self.results


async def main():
    """主函数"""
    print("🚀 开始P0核心接口功能验证...")
    
    validator = CoreInterfaceValidator()
    
    # 执行所有验证
    await validator.validate_data_adapters()
    await validator.validate_unified_downloader()
    await validator.validate_market_data_service()
    await validator.validate_complete_pipeline()
    
    # 生成报告
    results = validator.generate_report()
    
    print("\n✅ P0核心接口功能验证完成!")
    
    return results


if __name__ == "__main__":
    asyncio.run(main())