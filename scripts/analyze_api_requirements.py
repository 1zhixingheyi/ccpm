#!/usr/bin/env python3
"""
API选择指南分析器
分析CSV中需要补充的接口和优先级调整需求
"""

import pandas as pd
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

class APIRequirementsAnalyzer:
    """API需求分析器"""
    
    def __init__(self):
        self.csv_path = Path("E:/AI/code_2/lianghua/lianghuakaifa_v2/docs/06_工具配置文档/数据源配置/基于用户配置的API选择指南.csv")
        self.analysis_results = {}
        
    def load_and_clean_csv(self) -> pd.DataFrame:
        """加载并清理CSV数据"""
        try:
            # 读取CSV，跳过可能的问题行
            df = pd.read_csv(self.csv_path, encoding='utf-8')
            
            # 清理数据：移除完全空的行
            df = df.dropna(how='all')
            
            # 清理列名
            df.columns = df.columns.str.strip()
            
            print(f"✅ 成功加载CSV数据：{len(df)}行 x {len(df.columns)}列")
            return df
            
        except Exception as e:
            print(f"❌ 加载CSV失败：{e}")
            return pd.DataFrame()
    
    def analyze_implementation_status(self, df: pd.DataFrame) -> Dict[str, Any]:
        """分析实现状态"""
        status_analysis = {
            'implemented': [],      # 已实现
            'not_implemented': [],  # 未实现
            'partial': [],          # 部分实现
            'priority_mismatch': [] # 优先级不匹配
        }
        
        for _, row in df.iterrows():
            if pd.isna(row.get('数据需求', '')):
                continue
                
            interface_info = {
                '大分类': row.get('大分类', ''),
                '数据需求': row.get('数据需求', ''),
                '第1选择': row.get('第1选择', ''),
                '第2选择': row.get('第2选择', ''),
                '第3选择': row.get('第3选择', ''),
                '实现状态': row.get('实现状态', ''),
                'AKShare接口': row.get('AKShare接口', ''),
                'Tushare接口': row.get('Tushare接口', ''),
                'QMT接口': row.get('QMT接口', ''),
                '选择理由': row.get('选择理由', '')
            }
            
            # 分析实现状态
            impl_status = str(row.get('实现状态', '')).lower()
            
            if '已实现' in impl_status or 'API:' in impl_status:
                # 检查是否符合第1选择优先级
                first_choice = str(row.get('第1选择', ''))
                if self._check_priority_mismatch(interface_info, first_choice):
                    status_analysis['priority_mismatch'].append(interface_info)
                else:
                    status_analysis['implemented'].append(interface_info)
                    
            elif '部分实现' in impl_status or '?' in impl_status:
                status_analysis['partial'].append(interface_info)
                
            elif '未实现' in impl_status or impl_status in ['', 'nan']:
                # 检查是否是高优先级未实现接口
                if self._is_high_priority(interface_info):
                    status_analysis['not_implemented'].append(interface_info)
        
        return status_analysis
    
    def _check_priority_mismatch(self, interface_info: Dict, first_choice: str) -> bool:
        """检查是否存在优先级不匹配"""
        # 简化检查：如果第1选择是QMT但实现状态显示用了其他接口
        impl_status = interface_info.get('实现状态', '')
        
        if 'qmt' in first_choice.lower() and 'tushare' in impl_status.lower():
            return True
        if 'tushare' in first_choice.lower() and 'akshare' in impl_status.lower():
            return True
        if 'akshare' in first_choice.lower() and 'tushare' in impl_status.lower():
            return True
            
        return False
    
    def _is_high_priority(self, interface_info: Dict) -> bool:
        """判断是否是高优先级接口"""
        # 包含"唯一选择"、"核心优势"、"专业"等关键词的为高优先级
        reason = str(interface_info.get('选择理由', '')).lower()
        first_choice = str(interface_info.get('第1选择', '')).lower()
        
        high_priority_keywords = [
            '唯一选择', '核心优势', '专业', '权威', '实时性最佳', 
            '券商级数据', '详细', '完整'
        ]
        
        return any(keyword in reason for keyword in high_priority_keywords)
    
    def generate_implementation_plan(self, status_analysis: Dict) -> Dict[str, Any]:
        """生成实施计划"""
        plan = {
            'summary': {
                'total_interfaces': sum(len(v) for v in status_analysis.values()),
                'implemented': len(status_analysis['implemented']),
                'not_implemented': len(status_analysis['not_implemented']),
                'partial': len(status_analysis['partial']),
                'priority_mismatch': len(status_analysis['priority_mismatch'])
            },
            'high_priority_tasks': [],
            'medium_priority_tasks': [],
            'database_extensions_needed': [],
            'multi_expert_decision_items': []
        }
        
        # 高优先级任务：未实现的核心接口
        for interface in status_analysis['not_implemented']:
            if self._is_high_priority(interface):
                plan['high_priority_tasks'].append({
                    '接口': interface['数据需求'],
                    '分类': interface['大分类'],
                    '第1选择': interface['第1选择'],
                    '实现方式': self._get_implementation_method(interface),
                    '数据库表': self._get_database_table_name(interface),
                    '是否新建表': self._needs_new_table(interface)
                })
        
        # 优先级不匹配：需要多专家决策
        for interface in status_analysis['priority_mismatch']:
            plan['multi_expert_decision_items'].append({
                '接口': interface['数据需求'],
                '当前实现': interface['实现状态'],
                '建议第1选择': interface['第1选择'],
                '决策原因': interface['选择理由']
            })
        
        # 数据库扩展需求
        database_tables = set()
        for interface in status_analysis['not_implemented']:
            table_name = self._get_database_table_name(interface)
            if self._needs_new_table(interface):
                database_tables.add(table_name)
        
        plan['database_extensions_needed'] = list(database_tables)
        
        return plan
    
    def _get_implementation_method(self, interface_info: Dict) -> str:
        """获取实现方式"""
        first_choice = interface_info.get('第1选择', '')
        
        if 'akshare' in first_choice.lower():
            return f"AKShare - {interface_info.get('AKShare接口', '')}"
        elif 'tushare' in first_choice.lower():
            return f"Tushare - {interface_info.get('Tushare接口', '')}"
        elif 'qmt' in first_choice.lower():
            return f"QMT - {interface_info.get('QMT接口', '')}"
        else:
            return "需要进一步分析"
    
    def _get_database_table_name(self, interface_info: Dict) -> str:
        """获取数据库表名"""
        data_type = str(interface_info.get('数据需求', '')).replace(' ', '_').lower()
        category = str(interface_info.get('大分类', '')).replace(' ', '_').lower()
        
        if category:
            return f"{category}_{data_type}"
        else:
            return f"financial_{data_type}"
    
    def _needs_new_table(self, interface_info: Dict) -> bool:
        """判断是否需要新建表"""
        # 简化判断：特殊数据类型需要新建表
        special_types = [
            '龙虎榜', '股东增减持', '股票公告', '融资融券', 
            '期货', '债券', '外汇', '期权', '基金'
        ]
        
        data_need = interface_info.get('数据需求', '')
        return any(special in data_need for special in special_types)
    
    def run_analysis(self) -> Dict[str, Any]:
        """运行完整分析"""
        print("🔍 开始分析API选择指南...")
        
        # 1. 加载数据
        df = self.load_and_clean_csv()
        if df.empty:
            return {'error': '无法加载CSV数据'}
        
        # 2. 分析实现状态
        print("📊 分析实现状态...")
        status_analysis = self.analyze_implementation_status(df)
        
        # 3. 生成实施计划
        print("📋 生成实施计划...")
        implementation_plan = self.generate_implementation_plan(status_analysis)
        
        # 4. 汇总结果
        results = {
            'analysis_time': datetime.now().isoformat(),
            'csv_file': str(self.csv_path),
            'status_analysis': status_analysis,
            'implementation_plan': implementation_plan
        }
        
        # 5. 保存分析结果
        output_file = Path("api_requirements_analysis_report.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"✅ 分析完成，结果已保存到：{output_file}")
        
        return results
    
    def print_summary(self, results: Dict[str, Any]):
        """打印分析摘要"""
        if 'error' in results:
            print(f"❌ 分析出错：{results['error']}")
            return
        
        plan = results['implementation_plan']
        summary = plan['summary']
        
        print("\n" + "="*60)
        print("📊 API需求分析摘要报告")
        print("="*60)
        
        print(f"📈 接口统计:")
        print(f"   总接口数: {summary['total_interfaces']}")
        print(f"   已实现: {summary['implemented']}")
        print(f"   未实现: {summary['not_implemented']}")
        print(f"   部分实现: {summary['partial']}")
        print(f"   优先级不匹配: {summary['priority_mismatch']}")
        
        print(f"\n🎯 高优先级未实现接口: {len(plan['high_priority_tasks'])}个")
        for task in plan['high_priority_tasks'][:5]:  # 显示前5个
            print(f"   • {task['接口']} ({task['分类']}) - {task['第1选择']}")
        
        print(f"\n⚠️  优先级不匹配接口: {len(plan['multi_expert_decision_items'])}个")
        for item in plan['multi_expert_decision_items'][:3]:  # 显示前3个
            print(f"   • {item['接口']} - 建议{item['建议第1选择']}")
        
        print(f"\n🗄️  需要新建数据库表: {len(plan['database_extensions_needed'])}个")
        for table in plan['database_extensions_needed'][:5]:
            print(f"   • {table}")
        
        if summary['priority_mismatch'] > 0 or summary['not_implemented'] > 0:
            print(f"\n💡 建议:")
            print(f"   1. 启动多专家决策系统评估{summary['priority_mismatch']}个优先级不匹配接口")
            print(f"   2. 实现{summary['not_implemented']}个未实现接口")
            print(f"   3. 扩展数据库结构以支持新接口")


def main():
    """主分析流程"""
    analyzer = APIRequirementsAnalyzer()
    results = analyzer.run_analysis()
    analyzer.print_summary(results)
    
    return results

if __name__ == "__main__":
    main()