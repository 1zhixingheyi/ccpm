#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试修复后的接口配置
验证之前失败的接口现在是否能正常工作

Author: 多专家决策系统
Date: 2025-09-02
Purpose: 测试修复后的统一下载器接口配置
"""

import asyncio
import sys
from pathlib import Path
import os

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

# 设置环境变量
os.environ['TUSHARE_TOKEN'] = '39f34e7582b6f9f56b5b6f4a8bc0f56b5dbe94f1b5e6b5b5faa5d5c5d5f5d5f5'

from L_SERVICE.hybrid_data_service.unified_hybrid_downloader import get_unified_downloader

async def test_previously_failed_interfaces():
    """测试之前失败的接口"""
    
    # 之前失败的接口列表
    failed_interfaces = [
        # Tushare接口
        'fut_basic', 'cb_basic', 'hk_basic', 'us_basic', 
        'cn_gdp', 'cn_cpi', 'cn_pmi', 'fx_odr', 'fund_nav',
        # AKShare接口  
        'futures_spot_price', 'option_50etf_spot_sina', 'stock_individual_fund_flow'
    ]
    
    print("🧪 测试修复后的接口配置")
    print("=" * 60)
    
    try:
        # 获取下载器实例
        downloader = await get_unified_downloader()
        
        print(f"📋 测试接口列表: {len(failed_interfaces)} 个")
        for interface in failed_interfaces:
            print(f"   - {interface}")
        print()
        
        # 创建测试请求
        test_requests = []
        for interface in failed_interfaces:
            test_requests.append({
                'interface': interface,
                'params': {}  # 使用空参数进行基础测试
            })
        
        # 执行批量下载测试
        print("🔄 开始批量测试...")
        results = await downloader.batch_download(test_requests)
        
        # 分析结果
        stats = results['statistics']
        print(f"\n📊 测试结果:")
        print(f"   总请求: {stats['total_requests']}")
        print(f"   成功: {stats['successful']}")
        print(f"   失败: {stats['failed']}")
        print(f"   成功率: {(stats['successful'] / stats['total_requests'] * 100):.1f}%")
        
        # 按数据源统计
        if 'by_source' in stats:
            print(f"\n📈 按数据源统计:")
            for source, count in stats['by_source'].items():
                print(f"   {source}: {count} 个成功")
        
        # 详细结果分析
        print(f"\n🔍 详细结果分析:")
        success_count = 0
        failure_count = 0
        
        for result in results['results']:
            interface = result.get('interface', 'unknown')
            success = result.get('success', False)
            error = result.get('error', 'Unknown error')
            source = result.get('source', 'unknown')
            
            if success:
                success_count += 1
                record_count = result.get('record_count', 0)
                response_time = result.get('response_time_ms', 0)
                print(f"   ✅ {interface} ({source}): {record_count} 条记录, {response_time:.0f}ms")
            else:
                failure_count += 1
                print(f"   ❌ {interface} ({source}): {error}")
        
        print(f"\n🎯 修复效果评估:")
        if failure_count == 0:
            print("🎉 全部接口修复成功！之前失败的接口现在都能正常工作")
        elif success_count > failure_count:
            print(f"✅ 大部分接口修复成功 ({success_count}/{len(failed_interfaces)})")
            print("⚠️ 剩余失败接口可能需要特殊参数或其他配置")
        else:
            print("⚠️ 仍有较多接口失败，需要进一步诊断")
            
        return success_count, failure_count
        
    except Exception as e:
        print(f"❌ 测试过程出错: {e}")
        return 0, len(failed_interfaces)
    
    finally:
        if 'downloader' in locals():
            downloader.close()

async def test_sample_interface_with_params():
    """测试一个带参数的接口以确保参数传递正常"""
    
    print("\n🔬 测试参数传递功能")
    print("=" * 40)
    
    try:
        downloader = await get_unified_downloader()
        
        # 测试股票基本信息接口（不需要参数）
        print("测试 stock_basic 接口...")
        result = await downloader.download_interface_data('stock_basic', {})
        
        if result['success']:
            records = result.get('record_count', 0)
            response_time = result.get('response_time_ms', 0)
            print(f"✅ stock_basic: {records} 条记录, {response_time:.0f}ms")
        else:
            print(f"❌ stock_basic: {result.get('error', 'Unknown error')}")
        
        # 测试日线数据接口（需要股票代码参数）
        print("测试 daily 接口 (带参数)...")
        result = await downloader.download_interface_data('daily', {
            'ts_code': '000001.SZ',
            'start_date': '20240901',
            'end_date': '20240905'
        })
        
        if result['success']:
            records = result.get('record_count', 0)
            response_time = result.get('response_time_ms', 0)
            print(f"✅ daily: {records} 条记录, {response_time:.0f}ms")
        else:
            print(f"❌ daily: {result.get('error', 'Unknown error')}")
            
    except Exception as e:
        print(f"❌ 参数测试出错: {e}")
    
    finally:
        if 'downloader' in locals():
            downloader.close()

async def main():
    """主测试函数"""
    
    # 测试修复后的接口
    success_count, failure_count = await test_previously_failed_interfaces()
    
    # 测试参数传递
    await test_sample_interface_with_params()
    
    # 最终评估
    total_tests = success_count + failure_count
    if total_tests > 0:
        success_rate = (success_count / total_tests) * 100
        print(f"\n🏆 最终测试结果:")
        print(f"   修复成功率: {success_rate:.1f}%")
        print(f"   成功修复: {success_count} 个接口")
        print(f"   仍需关注: {failure_count} 个接口")
        
        if success_rate >= 80:
            print("🎉 接口配置修复效果优秀！")
        elif success_rate >= 60:
            print("✅ 接口配置修复效果良好！")
        else:
            print("⚠️ 接口配置仍需进一步优化")

if __name__ == "__main__":
    asyncio.run(main())