#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
提取缺失接口并按第一选择数据源分类
从CSV文件中提取41个接口，识别缺失的接口并按优先级和数据源分类

文件版本: v1.0
创建日期: 2025-09-02
作者: Claude AI Assistant
目的: 为接口补充提供精确的实现指导
"""

import pandas as pd
from typing import Dict, List

def extract_missing_interfaces():
    """提取缺失接口信息"""
    # 加载CSV文件
    csv_file = r"C:\Users\liuyan\.claude\claude_md_支持\02_数据架构设计\02.1_数据获取与接口设计\完整多调用方式数据源API清单_v5.2.csv"
    df = pd.read_csv(csv_file, encoding='utf-8')
    
    # 已实现的接口（从统一下载器中提取）
    implemented_interfaces = {
        "沪深A股基本信息", "日K线数据", "1分钟K线", "5分钟K线", "Level1快照",
        "实时推送订阅", "账户资产查询", "持仓查询", "委托查询", "利润表",
        "资产负债表", "现金流量表", "财务指标", "每日基本面指标", "交易日历",
        "货币供应量", "人民币汇率", "期货主力连续"
    }
    
    # 分析所有接口
    missing_by_priority = {'P0': [], 'P1': [], 'P2': [], 'P3': []}
    
    for _, row in df.iterrows():
        interface_name = row['数据细项']
        priority = row['量化交易优先级']
        first_choice = row['第1选择']
        
        # 确定优先级分类
        priority_level = 'P0' if 'P0' in str(priority) else \
                        'P1' if 'P1' in str(priority) else \
                        'P2' if 'P2' in str(priority) else 'P3'
        
        # 检查是否缺失
        if interface_name not in implemented_interfaces:
            interface_info = {
                'name': interface_name,
                'priority': priority,
                'first_choice': first_choice,
                'category': row['一级分类'],
                'subcategory': row['二级分类'],
                'akshare_details': row['AKShare接口详情'][:100] + "..." if pd.notna(row['AKShare接口详情']) else "无",
                'tushare_details': row['Tushare接口详情'][:100] + "..." if pd.notna(row['Tushare接口详情']) else "无",
                'qmt_details': row['QMT接口详情'][:100] + "..." if pd.notna(row['QMT接口详情']) else "无"
            }
            missing_by_priority[priority_level].append(interface_info)
    
    return missing_by_priority

def generate_implementation_plan():
    """生成实现计划"""
    missing = extract_missing_interfaces()
    
    print("📊 缺失接口分析结果:")
    print("="*80)
    
    for priority, interfaces in missing.items():
        if interfaces:
            print(f"\n🎯 {priority}级接口 - {len(interfaces)}个缺失")
            print("-"*60)
            
            # 按第一选择数据源分组
            by_source = {}
            for interface in interfaces:
                source = interface['first_choice']
                if source not in by_source:
                    by_source[source] = []
                by_source[source].append(interface)
            
            for source, source_interfaces in by_source.items():
                print(f"\n📡 {source}数据源 ({len(source_interfaces)}个接口):")
                for i, interface in enumerate(source_interfaces, 1):
                    print(f"  {i}. {interface['name']} - {interface['category']}/{interface['subcategory']}")
    
    # 生成具体实现指导
    print("\n\n🚀 实现顺序建议:")
    print("="*80)
    
    # P0级QMT接口
    p0_qmt = [i for i in missing['P0'] if i['first_choice'] == 'QMT']
    if p0_qmt:
        print(f"\n1️⃣ P0级QMT实盘接口 ({len(p0_qmt)}个) - 最高优先级")
        for interface in p0_qmt:
            print(f"   ✅ {interface['name']}")
            print(f"      QMT接口: {interface['qmt_details']}")
    
    # P1级Tushare接口  
    p1_tushare = [i for i in missing['P1'] if i['first_choice'] == 'Tushare']
    if p1_tushare:
        print(f"\n2️⃣ P1级Tushare财务接口 ({len(p1_tushare)}个) - 基本面核心")
        for interface in p1_tushare:
            print(f"   ✅ {interface['name']}")
            print(f"      Tushare接口: {interface['tushare_details']}")
    
    # P2级AKShare接口
    p2_akshare = [i for i in missing['P2'] if i['first_choice'] == 'AKShare']
    if p2_akshare:
        print(f"\n3️⃣ P2级AKShare市场接口 ({len(p2_akshare)}个) - 市场分析")
        for interface in p2_akshare:
            print(f"   ✅ {interface['name']}")
            print(f"      AKShare接口: {interface['akshare_details']}")
    
    return missing

if __name__ == "__main__":
    missing_interfaces = generate_implementation_plan()
    
    print(f"\n📋 总结:")
    print(f"P0级缺失: {len(missing_interfaces['P0'])} 个")
    print(f"P1级缺失: {len(missing_interfaces['P1'])} 个") 
    print(f"P2级缺失: {len(missing_interfaces['P2'])} 个")
    print(f"P3级缺失: {len(missing_interfaces['P3'])} 个")