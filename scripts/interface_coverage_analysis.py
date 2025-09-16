#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
详细分析接口覆盖情况和融合建议
"""

import sys
from pathlib import Path
import mysql.connector

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

def analyze_current_interfaces():
    """分析当前unified_data_downloader中的接口"""
    try:
        conn = mysql.connector.connect(
            host='localhost',
            port=3306,
            user='root',
            password='860721',
            database='lianghua_mysql',
            charset='utf8mb4'
        )
        
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT interface_name, data_type, primary_source, primary_function, 
                   primary_params, enabled, priority_level
            FROM mysql_data_source_config 
            ORDER BY primary_source, priority_level
        """)
        
        interfaces = cursor.fetchall()
        
        print("📋 unified_data_downloader 当前管理的接口:")
        print("=" * 60)
        
        by_source = {}
        for interface in interfaces:
            source = interface['primary_source']
            if source not in by_source:
                by_source[source] = []
            by_source[source].append(interface)
        
        for source, source_interfaces in by_source.items():
            print(f"\n🔹 {source.upper()} 数据源 ({len(source_interfaces)}个接口):")
            for interface in source_interfaces:
                status = "✅" if interface['enabled'] else "❌"
                priority = f"P{interface['priority_level']}"
                print(f"  {status} [{priority}] {interface['interface_name']} - {interface['data_type']}")
                print(f"      🔧 {interface['primary_function']}")
        
        cursor.close()
        conn.close()
        
        return interfaces
        
    except Exception as e:
        print(f"❌ 分析失败: {e}")
        return []

def find_missing_interfaces():
    """查找项目中其他地方定义的接口"""
    print("\n🔍 查找项目中其他数据下载接口:")
    print("=" * 60)
    
    # 检查L_ADAPTER中的适配器
    adapter_dir = project_root / "L_ADAPTER"
    
    missing_interfaces = []
    
    if adapter_dir.exists():
        print(f"\n📁 检查适配器目录: {adapter_dir}")
        
        # 检查各个适配器
        for adapter_path in adapter_dir.iterdir():
            if adapter_path.is_dir() and not adapter_path.name.startswith('.'):
                print(f"\n  📂 {adapter_path.name}:")
                
                # 查找Python文件中的接口定义
                for py_file in adapter_path.rglob("*.py"):
                    if py_file.name.startswith('__'):
                        continue
                    
                    try:
                        with open(py_file, 'r', encoding='utf-8') as f:
                            content = f.read()
                        
                        # 查找可能的接口定义
                        if 'def get_' in content or 'def download_' in content or 'def fetch_' in content:
                            lines = content.split('\n')
                            for i, line in enumerate(lines):
                                if ('def get_' in line or 'def download_' in line or 'def fetch_' in line) and 'self' in line:
                                    func_name = line.strip().split('(')[0].replace('def ', '').replace('async ', '').strip()
                                    if func_name not in ['get_config', 'get_logger']:  # 排除通用函数
                                        print(f"    🔧 {func_name} ({py_file.name})")
                                        missing_interfaces.append({
                                            'function': func_name,
                                            'file': str(py_file.relative_to(project_root)),
                                            'adapter': adapter_path.name
                                        })
                    except:
                        pass
    
    return missing_interfaces

def suggest_tushare_interfaces():
    """建议可以添加的Tushare接口"""
    print("\n💡 建议添加的Tushare高价值接口:")
    print("=" * 60)
    
    # 基于Tushare文档的高价值接口
    suggested_interfaces = [
        {
            'interface_name': 'daily_basic',
            'data_type': '每日基本面数据',
            'function': 'daily_basic',
            'priority': 1,
            'description': '每日股票基本面数据(市值、PE、PB等)'
        },
        {
            'interface_name': 'stock_basic',
            'data_type': '股票基本信息',
            'function': 'stock_basic',
            'priority': 1,
            'description': '股票列表和基本信息'
        },
        {
            'interface_name': 'daily',
            'data_type': '日线行情',
            'function': 'daily',
            'priority': 0,
            'description': '股票日线行情数据'
        },
        {
            'interface_name': 'moneyflow',
            'data_type': '资金流向',
            'function': 'moneyflow',
            'priority': 2,
            'description': '个股资金流向数据'
        },
        {
            'interface_name': 'top10_holders',
            'data_type': '前十大股东',
            'function': 'top10_holders',
            'priority': 2,
            'description': '前十大股东信息'
        },
        {
            'interface_name': 'income',
            'data_type': '利润表',
            'function': 'income',
            'priority': 1,
            'description': '上市公司利润表数据'
        },
        {
            'interface_name': 'balancesheet',
            'data_type': '资产负债表',
            'function': 'balancesheet',
            'priority': 1,
            'description': '上市公司资产负债表'
        },
        {
            'interface_name': 'cashflow',
            'data_type': '现金流量表',
            'function': 'cashflow',
            'priority': 1,
            'description': '上市公司现金流量表'
        }
    ]
    
    for interface in suggested_interfaces:
        priority_color = "🔴" if interface['priority'] == 0 else "🟡" if interface['priority'] == 1 else "🟢"
        print(f"  {priority_color} P{interface['priority']} {interface['interface_name']} - {interface['data_type']}")
        print(f"      📝 {interface['description']}")
        print(f"      🔧 ts.pro_api().{interface['function']}()")
    
    return suggested_interfaces

def analyze_market_data_service_interfaces():
    """分析market_data_download_service.py的接口"""
    print("\n🔍 分析market_data_download_service.py接口:")
    print("=" * 60)
    
    service_path = project_root / "L_SERVICE" / "market_data_service" / "services" / "market_data_download_service.py"
    
    if not service_path.exists():
        print("❌ market_data_download_service.py 不存在")
        return []
    
    try:
        with open(service_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 提取主要方法
        service_methods = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            if 'async def download_' in line or 'def download_' in line:
                method_name = line.strip().split('(')[0].replace('async def ', '').replace('def ', '').strip()
                
                # 查找方法的文档说明
                docstring = ""
                for j in range(i+1, min(i+10, len(lines))):
                    if '"""' in lines[j]:
                        k = j + 1
                        while k < len(lines) and '"""' not in lines[k]:
                            docstring += lines[k].strip() + " "
                            k += 1
                        break
                
                service_methods.append({
                    'method': method_name,
                    'description': docstring.strip()[:100] + "..." if len(docstring) > 100 else docstring.strip()
                })
        
        print("  🔧 主要下载方法:")
        for method in service_methods:
            print(f"    📋 {method['method']}")
            if method['description']:
                print(f"        💭 {method['description']}")
        
        # 分析依赖的适配器
        adapter_dependencies = []
        if 'market_sentiment_client' in content:
            adapter_dependencies.append('AKShare市场情绪适配器')
        if 'market_data_storage_service' in content:
            adapter_dependencies.append('市场数据存储服务')
        if 'four_layer_adapter' in content:
            adapter_dependencies.append('四层存储适配器')
        
        print("\n  🔗 依赖的适配器/服务:")
        for dep in adapter_dependencies:
            print(f"    📦 {dep}")
        
        return service_methods
        
    except Exception as e:
        print(f"❌ 分析失败: {e}")
        return []

def generate_integration_plan():
    """生成融合计划"""
    print("\n🎯 融合计划建议:")
    print("=" * 60)
    
    print("📋 第一阶段 - 补充Tushare接口 (立即执行):")
    print("  1. ✅ Tushare已配置Token且可用")
    print("  2. 🔧 添加8个高价值Tushare接口到配置表")
    print("  3. 🧪 测试Tushare接口的数据下载")
    print("  4. 📊 验证数据质量和存储效果")
    
    print("\n📋 第二阶段 - 完善QMT适配器 (中期目标):")
    print("  1. 🔧 完善QMT适配器实现(缺少核心文件)")
    print("  2. 🔌 建立与QMT客户端的连接机制")
    print("  3. 📈 实现QMT实时行情接口")
    print("  4. 💼 集成QMT交易功能接口")
    
    print("\n📋 第三阶段 - 融合市场数据服务 (重构优化):")
    print("  1. 📊 分析market_data_download_service的4个主要接口")
    print("  2. 🔄 将其接口配置迁移到unified_data_downloader")
    print("  3. 🗑️ 逐步淘汰独立的market_data_download_service")
    print("  4. ✨ 统一所有数据下载通过unified_data_downloader")
    
    print("\n💡 预期收益:")
    print("  🎯 统一数据下载入口，简化系统架构")
    print("  📈 从当前5个接口扩展到20+个接口")
    print("  🔄 统一的故障转移和日志管理")
    print("  🚀 为41个目标接口奠定基础")

def main():
    """主函数"""
    print("🚀 unified_data_downloader 接口覆盖和融合分析")
    print("=" * 80)
    
    # 分析当前接口
    current_interfaces = analyze_current_interfaces()
    
    # 查找缺失的接口
    missing_interfaces = find_missing_interfaces()
    
    # 建议Tushare接口
    tushare_suggestions = suggest_tushare_interfaces()
    
    # 分析market_data_service
    service_methods = analyze_market_data_service_interfaces()
    
    # 生成融合计划
    generate_integration_plan()
    
    # 总结
    print(f"\n📊 分析总结:")
    print(f"  📋 当前管理接口: {len(current_interfaces)}")
    print(f"  🔍 发现其他接口: {len(missing_interfaces)}")
    print(f"  💡 建议Tushare接口: {len(tushare_suggestions)}")
    print(f"  🔧 市场数据服务方法: {len(service_methods)}")
    print(f"  🎯 融合后预期接口数: {len(current_interfaces) + len(tushare_suggestions) + len(service_methods)}")

if __name__ == "__main__":
    main()