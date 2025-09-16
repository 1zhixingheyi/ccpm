#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
分析Tushare和QMT数据源现状，以及unified_data_downloader覆盖情况
"""

import sys
import os
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

def check_tushare_status():
    """检查Tushare现状"""
    print("🔍 检查Tushare数据源现状:")
    
    try:
        # 检查Tushare包
        import tushare as ts
        print("  ✅ Tushare包已安装")
        
        # 检查Token配置
        token = os.getenv('TUSHARE_TOKEN')
        if token:
            print(f"  ✅ Token已配置: {token[:10]}***")
            
            # 尝试连接测试
            try:
                ts.set_token(token)
                pro = ts.pro_api()
                print("  ✅ Token验证成功，可以连接Tushare Pro")
                
                # 测试简单接口
                try:
                    df = pro.trade_cal(start_date='20250301', end_date='20250305')
                    print(f"  ✅ 测试接口成功: 获取到{len(df)}条交易日历数据")
                    return {'available': True, 'token_valid': True, 'test_success': True}
                except Exception as e:
                    print(f"  ⚠️ 接口调用失败: {e}")
                    return {'available': True, 'token_valid': True, 'test_success': False}
                    
            except Exception as e:
                print(f"  ❌ Token验证失败: {e}")
                return {'available': True, 'token_valid': False, 'test_success': False}
        else:
            print("  ⚠️ 未找到TUSHARE_TOKEN环境变量")
            return {'available': True, 'token_valid': False, 'test_success': False}
            
    except ImportError:
        print("  ❌ Tushare包未安装")
        return {'available': False, 'token_valid': False, 'test_success': False}

def check_qmt_status():
    """检查QMT现状"""
    print("\n🔍 检查QMT数据源现状:")
    
    # 检查QMT适配器
    qmt_adapter_path = project_root / "L_ADAPTER" / "qmt_trading_adapter"
    if qmt_adapter_path.exists():
        print(f"  ✅ QMT适配器目录存在: {qmt_adapter_path}")
        
        # 检查核心文件
        core_files = ['__init__.py', 'qmt_client.py', 'qmt_config.py']
        existing_files = []
        for file in core_files:
            file_path = qmt_adapter_path / file
            if file_path.exists():
                existing_files.append(file)
                print(f"    ✅ {file}")
            else:
                print(f"    ❌ {file} 缺失")
        
        # 检查QMT客户端连接
        try:
            from L_ADAPTER.qmt_trading_adapter import QMTClient
            print("  ✅ QMTClient可导入")
            
            # 这里无法真实连接QMT，只能检查接口定义
            return {'available': True, 'adapter_ready': len(existing_files) >= 2, 'connection_test': False}
        except Exception as e:
            print(f"  ❌ QMTClient导入失败: {e}")
            return {'available': True, 'adapter_ready': False, 'connection_test': False}
    else:
        print("  ❌ QMT适配器目录不存在")
        return {'available': False, 'adapter_ready': False, 'connection_test': False}

def analyze_unified_downloader_coverage():
    """分析unified_data_downloader的接口覆盖情况"""
    print("\n📊 分析unified_data_downloader接口覆盖:")
    
    try:
        import mysql.connector
        conn = mysql.connector.connect(
            host='localhost',
            port=3306,
            user='root',
            password='860721',
            database='lianghua_mysql',
            charset='utf8mb4'
        )
        
        cursor = conn.cursor()
        
        # 统计配置的接口
        cursor.execute("SELECT COUNT(*) FROM mysql_data_source_config")
        total_interfaces = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM mysql_data_source_config WHERE enabled = 1")
        enabled_interfaces = cursor.fetchone()[0]
        
        # 按数据源分类统计
        cursor.execute("""
            SELECT primary_source, COUNT(*) 
            FROM mysql_data_source_config 
            GROUP BY primary_source 
            ORDER BY COUNT(*) DESC
        """)
        source_stats = cursor.fetchall()
        
        print(f"  📋 总接口数: {total_interfaces}")
        print(f"  ✅ 已启用: {enabled_interfaces}")
        print("  📊 数据源分布:")
        
        for source, count in source_stats:
            cursor.execute(f"SELECT COUNT(*) FROM mysql_data_source_config WHERE primary_source = '{source}' AND enabled = 1")
            enabled_count = cursor.fetchone()[0]
            print(f"    - {source}: {count}个接口 ({enabled_count}个已启用)")
        
        # 获取详细接口列表
        cursor.execute("""
            SELECT interface_name, data_type, primary_source, enabled 
            FROM mysql_data_source_config 
            ORDER BY primary_source, interface_name
        """)
        interfaces = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return {
            'total_interfaces': total_interfaces,
            'enabled_interfaces': enabled_interfaces,
            'source_stats': dict(source_stats),
            'interfaces': interfaces
        }
        
    except Exception as e:
        print(f"  ❌ 分析失败: {e}")
        return None

def check_market_data_service():
    """检查market_data_download_service.py"""
    print("\n🔍 检查market_data_download_service.py:")
    
    service_path = project_root / "L_SERVICE" / "market_data_service" / "services" / "market_data_download_service.py"
    
    if service_path.exists():
        print(f"  ✅ 文件存在: {service_path}")
        
        try:
            # 分析文件内容
            with open(service_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 统计关键信息
            lines = content.split('\n')
            print(f"  📏 文件大小: {len(lines)}行, {len(content)}字符")
            
            # 查找接口定义
            class_count = content.count('class ')
            function_count = content.count('def ')
            async_count = content.count('async def')
            
            print(f"  📊 代码结构: {class_count}个类, {function_count}个函数 ({async_count}个异步)")
            
            # 查找数据源引用
            akshare_count = content.count('akshare') + content.count('ak.')
            tushare_count = content.count('tushare') + content.count('ts.')
            qmt_count = content.count('qmt') + content.count('QMT')
            
            print(f"  🔗 数据源引用: AKShare({akshare_count}次), Tushare({tushare_count}次), QMT({qmt_count}次)")
            
            return {
                'exists': True,
                'lines': len(lines),
                'classes': class_count,
                'functions': function_count,
                'data_sources': {'akshare': akshare_count, 'tushare': tushare_count, 'qmt': qmt_count}
            }
            
        except Exception as e:
            print(f"  ❌ 文件分析失败: {e}")
            return {'exists': True, 'analysis_failed': True}
    else:
        print("  ❌ 文件不存在")
        return {'exists': False}

def main():
    """主分析函数"""
    print("🚀 数据源现状和覆盖范围分析")
    print("=" * 60)
    
    # 1. 检查Tushare现状
    tushare_status = check_tushare_status()
    
    # 2. 检查QMT现状  
    qmt_status = check_qmt_status()
    
    # 3. 分析unified_data_downloader覆盖
    coverage = analyze_unified_downloader_coverage()
    
    # 4. 检查market_data_service
    market_service = check_market_data_service()
    
    # 生成分析报告
    print("\n" + "=" * 60)
    print("📊 综合分析报告:")
    print("=" * 60)
    
    # Tushare状态总结
    print("\n🔸 Tushare状态:")
    if tushare_status['available'] and tushare_status['token_valid'] and tushare_status['test_success']:
        print("  🟢 完全可用 - Token有效，接口正常")
    elif tushare_status['available'] and tushare_status['token_valid']:
        print("  🟡 基本可用 - Token有效，但接口调用有问题")
    elif tushare_status['available']:
        print("  🟠 需要配置 - 包已安装但Token无效")
    else:
        print("  🔴 不可用 - 包未安装")
    
    # QMT状态总结
    print("\n🔸 QMT状态:")
    if qmt_status['available'] and qmt_status['adapter_ready']:
        print("  🟡 适配器就绪 - 但需要实际QMT客户端连接")
    elif qmt_status['available']:
        print("  🟠 适配器不完整 - 需要完善适配器实现")
    else:
        print("  🔴 适配器缺失 - 需要创建QMT适配器")
    
    # unified_data_downloader覆盖总结
    if coverage:
        print(f"\n🔸 unified_data_downloader覆盖:")
        print(f"  📊 管理{coverage['total_interfaces']}个接口({coverage['enabled_interfaces']}个启用)")
        for source, count in coverage['source_stats'].items():
            print(f"  - {source}: {count}个接口")
    
    # 融合可行性评估
    print(f"\n🔸 融合建议:")
    if market_service and market_service['exists']:
        print("  🎯 可以融合market_data_download_service.py到unified_data_downloader")
        print("  💡 建议步骤:")
        print("    1. 提取market_data_download_service中的接口定义")
        print("    2. 添加到mysql_data_source_config配置表")
        print("    3. 统一使用unified_data_downloader管理")
        print("    4. 逐步淘汰分散的下载服务")
    else:
        print("  ✅ unified_data_downloader已经是统一入口")

if __name__ == "__main__":
    main()