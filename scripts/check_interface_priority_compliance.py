#!/usr/bin/env python3
"""
检查现有接口是否符合优先级要求
基于API选择指南CSV的优先级配置
"""

import pandas as pd
from pathlib import Path
from typing import Dict, List, Any
import json

class InterfacePriorityChecker:
    """接口优先级合规性检查器"""
    
    def __init__(self):
        self.csv_path = Path("E:/AI/code_2/lianghua/lianghuakaifa_v2/docs/06_工具配置文档/数据源配置/基于用户配置的API选择指南.csv")
        self.project_root = Path("E:/AI/code_2/lianghua/lianghuakaifa_v2")
        
    def load_csv_data(self) -> pd.DataFrame:
        """加载CSV数据"""
        try:
            df = pd.read_csv(self.csv_path, encoding='utf-8')
            df = df.dropna(how='all')
            df.columns = df.columns.str.strip()
            return df
        except Exception as e:
            print(f"❌ 加载CSV失败：{e}")
            return pd.DataFrame()
    
    def check_implemented_interfaces(self, df: pd.DataFrame) -> Dict[str, Any]:
        """检查已实现接口的优先级合规性"""
        compliance_results = {
            'compliant': [],       # 符合优先级
            'non_compliant': [],   # 不符合优先级  
            'need_verification': [] # 需要进一步验证
        }
        
        print("🔍 检查已实现接口优先级合规性...")
        print("-" * 50)
        
        for _, row in df.iterrows():
            impl_status = str(row.get('实现状态', '')).lower()
            
            # 只检查已实现或部分实现的接口
            if not ('已实现' in impl_status or 'api:' in impl_status or '?' in impl_status):
                continue
                
            interface_info = {
                '数据需求': row.get('数据需求', ''),
                '大分类': row.get('大分类', ''),
                '第1选择': row.get('第1选择', ''),
                '第2选择': row.get('第2选择', ''),
                '实现状态': row.get('实现状态', ''),
                '五层架构文件路径': row.get('五层架构文件路径', ''),
                'AKShare接口': row.get('AKShare接口', ''),
                'Tushare接口': row.get('Tushare接口', ''),
                'QMT接口': row.get('QMT接口', '')
            }
            
            # 检查优先级合规性
            compliance_status = self._check_single_interface_compliance(interface_info)
            
            if compliance_status == 'compliant':
                compliance_results['compliant'].append(interface_info)
                print(f"✅ {interface_info['数据需求']} - 符合优先级")
            elif compliance_status == 'non_compliant':
                compliance_results['non_compliant'].append(interface_info)
                print(f"❌ {interface_info['数据需求']} - 优先级不符")
            else:
                compliance_results['need_verification'].append(interface_info)
                print(f"⚠️  {interface_info['数据需求']} - 需要验证")
        
        return compliance_results
    
    def _check_single_interface_compliance(self, interface_info: Dict) -> str:
        """检查单个接口的优先级合规性"""
        first_choice = str(interface_info.get('第1选择', '')).lower()
        impl_status = str(interface_info.get('实现状态', '')).lower()
        file_path = str(interface_info.get('五层架构文件路径', '')).lower()
        
        # 分析实现用的数据源
        implemented_source = self._identify_implemented_source(impl_status, file_path)
        expected_source = self._identify_expected_source(first_choice)
        
        if implemented_source == expected_source:
            return 'compliant'
        elif implemented_source and expected_source:
            return 'non_compliant'
        else:
            return 'need_verification'
    
    def _identify_implemented_source(self, impl_status: str, file_path: str) -> str:
        """识别实际实现使用的数据源"""
        combined_text = f"{impl_status} {file_path}".lower()
        
        if 'tushare' in combined_text:
            return 'tushare'
        elif 'akshare' in combined_text:
            return 'akshare' 
        elif 'qmt' in combined_text:
            return 'qmt'
        else:
            return ''
    
    def _identify_expected_source(self, first_choice: str) -> str:
        """识别期望的数据源"""
        choice = first_choice.lower()
        
        if 'qmt' in choice:
            return 'qmt'
        elif 'tushare' in choice:
            return 'tushare'
        elif 'akshare' in choice:
            return 'akshare'
        else:
            return ''
    
    def generate_compliance_report(self, compliance_results: Dict) -> Dict[str, Any]:
        """生成合规性报告"""
        total = sum(len(v) for v in compliance_results.values())
        compliant_count = len(compliance_results['compliant'])
        non_compliant_count = len(compliance_results['non_compliant'])
        
        report = {
            'check_time': pd.Timestamp.now().isoformat(),
            'summary': {
                'total_checked': total,
                'compliant': compliant_count,
                'non_compliant': non_compliant_count,
                'need_verification': len(compliance_results['need_verification']),
                'compliance_rate': (compliant_count / total * 100) if total > 0 else 0
            },
            'details': compliance_results,
            'recommendations': self._generate_recommendations(compliance_results)
        }
        
        return report
    
    def _generate_recommendations(self, compliance_results: Dict) -> List[str]:
        """生成改进建议"""
        recommendations = []
        
        if compliance_results['non_compliant']:
            recommendations.append("启动多专家决策系统重新评估不符合优先级的接口")
            recommendations.append("根据用户配置优势调整接口实现")
        
        if compliance_results['need_verification']:
            recommendations.append("深入验证需要确认的接口实现方式")
            recommendations.append("完善接口实现状态文档")
        
        if len(compliance_results['compliant']) > 0:
            recommendations.append("继续保持符合优先级的接口实现模式")
        
        return recommendations
    
    def print_detailed_results(self, report: Dict):
        """打印详细检查结果"""
        print("\n" + "="*60)
        print("📊 接口优先级合规性检查报告")
        print("="*60)
        
        summary = report['summary']
        print(f"📈 检查统计:")
        print(f"   检查总数: {summary['total_checked']}")
        print(f"   符合优先级: {summary['compliant']}")
        print(f"   不符合优先级: {summary['non_compliant']}")
        print(f"   需要验证: {summary['need_verification']}")
        print(f"   合规率: {summary['compliance_rate']:.1f}%")
        
        if report['details']['non_compliant']:
            print(f"\n❌ 不符合优先级的接口:")
            for interface in report['details']['non_compliant']:
                print(f"   • {interface['数据需求']} - 期望{interface['第1选择']}, 实际实现{interface['实现状态']}")
        
        if report['details']['need_verification']:
            print(f"\n⚠️  需要验证的接口:")
            for interface in report['details']['need_verification']:
                print(f"   • {interface['数据需求']} - {interface['实现状态']}")
        
        if report['recommendations']:
            print(f"\n💡 改进建议:")
            for i, rec in enumerate(report['recommendations'], 1):
                print(f"   {i}. {rec}")
    
    def run_compliance_check(self) -> Dict[str, Any]:
        """运行完整的合规性检查"""
        print("🔍 开始接口优先级合规性检查...")
        
        # 1. 加载CSV数据
        df = self.load_csv_data()
        if df.empty:
            return {'error': '无法加载CSV数据'}
        
        # 2. 检查已实现接口
        compliance_results = self.check_implemented_interfaces(df)
        
        # 3. 生成报告
        report = self.generate_compliance_report(compliance_results)
        
        # 4. 保存结果
        output_file = self.project_root / "interface_priority_compliance_report.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"\n✅ 检查完成，结果已保存到：{output_file}")
        
        return report

def main():
    """主检查流程"""
    checker = InterfacePriorityChecker()
    report = checker.run_compliance_check()
    
    if 'error' not in report:
        checker.print_detailed_results(report)
    
    return report

if __name__ == "__main__":
    main()