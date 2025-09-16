#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
简化版数据适配器功能验证测试
直接测试我们创建的三个适配器，避免复杂的导入依赖
"""

import asyncio
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent
sys.path.append(str(PROJECT_ROOT))

# 直接导入我们创建的适配器
from L_STORAGE.download_engines.sources.akshare_adapter import create_akshare_adapter
from L_STORAGE.download_engines.sources.tushare_adapter import create_tushare_adapter
from L_STORAGE.download_engines.sources.qmt_adapter import create_qmt_adapter


async def test_single_adapter(name: str, adapter):
    """测试单个适配器"""
    results = {}
    print(f"\n🔍 测试 {name} 适配器...")
    
    try:
        # 初始化适配器
        await adapter.initialize()
        
        # 测试股票基础信息下载
        try:
            result = await adapter.download_stock_basic(limit=3)
            results['stock_basic'] = {
                'success': result.get('success', False),
                'data_count': len(result.get('data', [])),
                'message': result.get('message', result.get('error', 'N/A'))
            }
            print(f"  ✅ stock_basic: {result.get('message', 'success')} (数据量: {len(result.get('data', []))})")
        except Exception as e:
            results['stock_basic'] = {'success': False, 'error': str(e)}
            print(f"  ❌ stock_basic: {str(e)}")
        
        # 测试日线数据下载
        try:
            result = await adapter.download_stock_daily('000001', limit=3)
            results['stock_daily'] = {
                'success': result.get('success', False),
                'data_count': len(result.get('data', [])),
                'message': result.get('message', result.get('error', 'N/A'))
            }
            print(f"  ✅ stock_daily: {result.get('message', 'success')} (数据量: {len(result.get('data', []))})")
        except Exception as e:
            results['stock_daily'] = {'success': False, 'error': str(e)}
            print(f"  ❌ stock_daily: {str(e)}")
        
        # 测试交易日历下载
        try:
            result = await adapter.download_trade_calendar(limit=3)
            results['trade_calendar'] = {
                'success': result.get('success', False),
                'data_count': len(result.get('data', [])),
                'message': result.get('message', result.get('error', 'N/A'))
            }
            print(f"  ✅ trade_calendar: {result.get('message', 'success')} (数据量: {len(result.get('data', []))})")
        except Exception as e:
            results['trade_calendar'] = {'success': False, 'error': str(e)}
            print(f"  ❌ trade_calendar: {str(e)}")
        
        # 测试适配器特有功能
        if hasattr(adapter, 'download_financial_data'):
            try:
                result = await adapter.download_financial_data('000001', limit=2)
                results['financial_data'] = {
                    'success': result.get('success', False),
                    'data_count': len(result.get('data', [])),
                    'message': result.get('message', result.get('error', 'N/A'))
                }
                print(f"  ✅ financial_data: {result.get('message', 'success')} (数据量: {len(result.get('data', []))})")
            except Exception as e:
                results['financial_data'] = {'success': False, 'error': str(e)}
                print(f"  ❌ financial_data: {str(e)}")
        
        if hasattr(adapter, 'download_realtime_data'):
            try:
                result = await adapter.download_realtime_data(['000001', '000002'], limit=2)
                results['realtime_data'] = {
                    'success': result.get('success', False),
                    'data_count': len(result.get('data', [])),
                    'message': result.get('message', result.get('error', 'N/A'))
                }
                print(f"  ✅ realtime_data: {result.get('message', 'success')} (数据量: {len(result.get('data', []))})")
            except Exception as e:
                results['realtime_data'] = {'success': False, 'error': str(e)}
                print(f"  ❌ realtime_data: {str(e)}")
        
    except Exception as e:
        print(f"  ❌ 适配器测试失败: {str(e)}")
        results['adapter_error'] = str(e)
    
    return results


async def test_adapter_factory():
    """测试适配器工厂函数"""
    print(f"\n🏭 测试适配器工厂函数...")
    
    try:
        from L_STORAGE.download_engines.sources.base_adapter import create_data_adapter, test_all_adapters
        
        # 测试工厂函数
        akshare_adapter = create_data_adapter('akshare')
        tushare_adapter = create_data_adapter('tushare')
        qmt_adapter = create_data_adapter('qmt')
        mock_adapter = create_data_adapter('mock')
        
        print(f"  ✅ AKShare适配器创建成功: {akshare_adapter is not None}")
        print(f"  ✅ Tushare适配器创建成功: {tushare_adapter is not None}")
        print(f"  ✅ QMT适配器创建成功: {qmt_adapter is not None}")
        print(f"  ✅ Mock适配器创建成功: {mock_adapter is not None}")
        
        # 测试所有适配器
        print(f"\n🔄 测试所有适配器可用性...")
        adapter_status = await test_all_adapters()
        for adapter_name, status in adapter_status.items():
            status_icon = "✅" if status else "❌"
            print(f"  {status_icon} {adapter_name}: {'可用' if status else '不可用'}")
        
        return adapter_status
        
    except Exception as e:
        print(f"  ❌ 适配器工厂测试失败: {str(e)}")
        return None


async def test_data_pipeline():
    """测试完整数据管道"""
    print(f"\n🔗 测试完整数据管道...")
    
    try:
        # 使用Mock适配器测试完整流程
        from L_STORAGE.download_engines.sources.base_adapter import create_data_adapter, DownloadRequest
        
        adapter = create_data_adapter('mock')
        if adapter:
            await adapter.initialize()
            
            # 测试通过DownloadRequest接口
            request = DownloadRequest(
                interface_name='stock_basic',
                parameters={'limit': 5}
            )
            
            result = await adapter.download_data(request)
            
            if result.success:
                print(f"  ✅ 数据管道测试成功: 获取到 {result.record_count} 条记录")
                print(f"  📊 数据源: {result.data_source}")
                print(f"  ⏱️ 响应时间: {result.response_time:.3f}s")
                return True
            else:
                print(f"  ❌ 数据管道测试失败: {result.error_message}")
                return False
        else:
            print(f"  ❌ 无法创建Mock适配器")
            return False
            
    except Exception as e:
        print(f"  ❌ 数据管道测试失败: {str(e)}")
        return False


async def main():
    """主函数"""
    print("🚀 开始简化版数据适配器功能验证...")
    print("="*70)
    
    total_tests = 0
    successful_tests = 0
    
    # 测试各个适配器
    adapters = [
        ('AKShare', create_akshare_adapter()),
        ('Tushare', create_tushare_adapter()),
        ('QMT', create_qmt_adapter())
    ]
    
    all_results = {}
    for name, adapter in adapters:
        results = await test_single_adapter(name, adapter)
        all_results[name] = results
        
        # 统计成功的测试
        for test_name, result in results.items():
            total_tests += 1
            if isinstance(result, dict) and result.get('success', False):
                successful_tests += 1
    
    # 测试适配器工厂
    factory_results = await test_adapter_factory()
    if factory_results:
        for adapter_name, status in factory_results.items():
            total_tests += 1
            if status:
                successful_tests += 1
    
    # 测试数据管道
    pipeline_success = await test_data_pipeline()
    total_tests += 1
    if pipeline_success:
        successful_tests += 1
    
    # 生成总结报告
    print("\n" + "="*70)
    print("🎯 数据适配器功能验证总结报告")
    print("="*70)
    
    for adapter_name, results in all_results.items():
        print(f"\n📊 {adapter_name} 适配器测试结果:")
        for test_name, result in results.items():
            if isinstance(result, dict) and 'success' in result:
                status = "✅" if result['success'] else "❌"
                message = result.get('message', result.get('error', 'N/A'))
                data_count = result.get('data_count', 0)
                print(f"  {status} {test_name}: {message} (数据量: {data_count})")
            else:
                print(f"  ❌ {test_name}: {result}")
    
    # 计算总体成功率
    if total_tests > 0:
        success_rate = (successful_tests / total_tests) * 100
        print(f"\n🎯 总体测试成功率: {success_rate:.1f}% ({successful_tests}/{total_tests})")
        
        if success_rate >= 70:
            print("✅ 数据适配器基本功能正常，可以支持P0核心接口!")
        else:
            print("⚠️ 数据适配器存在较多问题，需要进一步修复")
    
    print("\n✅ 简化版数据适配器功能验证完成!")
    return all_results


if __name__ == "__main__":
    asyncio.run(main())