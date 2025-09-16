#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据接口实现情况分析脚本
对比CSV文件中的41个接口与项目实际实现的接口

文件版本: v1.0
创建日期: 2025-09-02
作者: Claude AI Assistant
目的: 分析接口实现完整性和五层架构配置情况
"""

import pandas as pd
import os
from typing import Dict, List, Set
from pathlib import Path

class InterfaceAnalyzer:
    """接口实现情况分析器"""
    
    def __init__(self):
        self.project_root = Path("E:/AI/code_2/lianghua/lianghuakaifa_v2")
        self.csv_file = Path("C:/Users/liuyan/.claude/claude_md_支持/02_数据架构设计/02.1_数据获取与接口设计/完整多调用方式数据源API清单_v5.2.csv")
        
    def load_csv_interfaces(self) -> pd.DataFrame:
        """加载CSV文件中的接口定义"""
        try:
            df = pd.read_csv(self.csv_file, encoding='utf-8')
            print(f"📊 CSV文件中共有 {len(df)} 个接口定义")
            return df
        except Exception as e:
            print(f"❌ 加载CSV文件失败: {e}")
            return pd.DataFrame()
    
    def analyze_implemented_interfaces(self) -> Dict[str, List[str]]:
        """分析项目中已实现的接口"""
        implemented = {
            'unified_downloader': [],
            'service_layer': [],
            'adapter_layer': [],
            'storage_layer': [],
            'gateway_layer': []
        }
        
        # 1. 分析统一下载器中的接口
        downloader_file = self.project_root / "L_SERVICE/data_interfaces/unified_data_downloader.py"
        if downloader_file.exists():
            with open(downloader_file, 'r', encoding='utf-8') as f:
                content = f.read()
                # 查找interface_name定义
                import re
                pattern = r'interface_name="([^"]+)"'
                matches = re.findall(pattern, content)
                implemented['unified_downloader'] = matches
                print(f"📋 统一下载器中实现了 {len(matches)} 个接口")
        
        # 2. 分析L_SERVICE层的接口配置
        service_dir = self.project_root / "L_SERVICE"
        if service_dir.exists():
            for py_file in service_dir.rglob("*.py"):
                if py_file.name.endswith('_service.py'):
                    # 检查服务层接口
                    try:
                        with open(py_file, 'r', encoding='utf-8') as f:
                            content = f.read()
                            if 'interface' in content.lower() or 'api' in content.lower():
                                implemented['service_layer'].append(str(py_file.name))
                    except:
                        pass
        
        # 3. 分析L_ADAPTER层的适配器
        adapter_dir = self.project_root / "L_ADAPTER"
        if adapter_dir.exists():
            for py_file in adapter_dir.rglob("*.py"):
                if py_file.name.endswith('_adapter.py'):
                    implemented['adapter_layer'].append(str(py_file.name))
        
        # 4. 分析L_STORAGE层的表结构
        storage_dir = self.project_root / "L_STORAGE"
        if storage_dir.exists():
            for py_file in storage_dir.rglob("*.py"):
                if py_file.name.endswith('_manager.py'):
                    implemented['storage_layer'].append(str(py_file.name))
        
        # 5. 分析L_GATEWAY层的路由
        gateway_dir = self.project_root / "L_GATEWAY"
        if gateway_dir.exists():
            for py_file in gateway_dir.rglob("*.py"):
                if py_file.name.endswith('_router.py'):
                    implemented['gateway_layer'].append(str(py_file.name))
        
        return implemented
    
    def compare_interfaces(self, csv_df: pd.DataFrame, implemented: Dict[str, List[str]]) -> Dict:
        """对比CSV接口和实现接口"""
        csv_interfaces = set()
        
        # 从CSV提取接口名称（使用数据细项作为接口标识）
        if not csv_df.empty:
            for _, row in csv_df.iterrows():
                data_item = str(row.get('数据细项', ''))
                if data_item and data_item != 'nan':
                    csv_interfaces.add(data_item)
        
        implemented_interfaces = set(implemented['unified_downloader'])
        
        # 计算差异
        missing_interfaces = csv_interfaces - implemented_interfaces
        extra_interfaces = implemented_interfaces - csv_interfaces
        common_interfaces = csv_interfaces & implemented_interfaces
        
        return {
            'csv_total': len(csv_interfaces),
            'implemented_total': len(implemented_interfaces),
            'common': list(common_interfaces),
            'missing': list(missing_interfaces),
            'extra': list(extra_interfaces),
            'coverage_rate': len(common_interfaces) / len(csv_interfaces) * 100 if csv_interfaces else 0
        }
    
    def analyze_priority_coverage(self, csv_df: pd.DataFrame, implemented: Dict[str, List[str]]) -> Dict:
        """分析优先级覆盖情况"""
        priority_stats = {}
        
        if not csv_df.empty:
            # 按优先级分组
            for priority in ['P0', 'P1', 'P2', 'P3']:
                priority_interfaces = csv_df[csv_df['量化交易优先级'].str.contains(priority, na=False)]
                total_count = len(priority_interfaces)
                
                # 检查实现情况
                implemented_count = 0
                missing_list = []
                
                for _, row in priority_interfaces.iterrows():
                    data_item = str(row.get('数据细项', ''))
                    if data_item in implemented['unified_downloader']:
                        implemented_count += 1
                    else:
                        missing_list.append(data_item)
                
                priority_stats[priority] = {
                    'total': total_count,
                    'implemented': implemented_count,
                    'missing': missing_list,
                    'coverage': implemented_count / total_count * 100 if total_count > 0 else 0
                }
        
        return priority_stats
    
    def check_five_layer_architecture(self) -> Dict[str, Dict]:
        """检查五层架构中的接口配置"""
        layers = {
            'L_UI': {'path': 'L_UI', 'files': [], 'interfaces': []},
            'L_GATEWAY': {'path': 'L_GATEWAY', 'files': [], 'interfaces': []},
            'L_SERVICE': {'path': 'L_SERVICE', 'files': [], 'interfaces': []},
            'L_ADAPTER': {'path': 'L_ADAPTER', 'files': [], 'interfaces': []},
            'L_STORAGE': {'path': 'L_STORAGE', 'files': [], 'interfaces': []}
        }
        
        for layer_name, layer_info in layers.items():
            layer_path = self.project_root / layer_info['path']
            if layer_path.exists():
                # 统计Python文件
                py_files = list(layer_path.rglob("*.py"))
                layer_info['files'] = [f.name for f in py_files]
                
                # 检查接口相关配置
                interface_files = []
                for py_file in py_files:
                    try:
                        with open(py_file, 'r', encoding='utf-8') as f:
                            content = f.read().lower()
                            if any(keyword in content for keyword in ['interface', 'api', 'router', 'service', 'adapter', 'manager']):
                                interface_files.append(py_file.name)
                    except:
                        pass
                
                layer_info['interfaces'] = interface_files
        
        return layers
    
    def generate_report(self) -> str:
        """生成完整的分析报告"""
        print("🚀 开始数据接口实现情况分析...")
        print("=" * 80)
        
        # 1. 加载数据
        csv_df = self.load_csv_interfaces()
        implemented = self.analyze_implemented_interfaces()
        
        # 2. 对比分析
        comparison = self.compare_interfaces(csv_df, implemented)
        priority_coverage = self.analyze_priority_coverage(csv_df, implemented)
        architecture_analysis = self.check_five_layer_architecture()
        
        # 3. 生成报告
        report_lines = [
            "# 数据接口实现情况分析报告",
            "",
            f"**分析时间**: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"**项目版本**: lianghuakaifa_v2 五层架构版",
            f"**分析范围**: CSV清单41个接口 vs 项目实际实现",
            "",
            "## 📊 总体实现情况",
            "",
            f"- **CSV接口总数**: {comparison['csv_total']} 个",
            f"- **已实现接口数**: {comparison['implemented_total']} 个",  
            f"- **覆盖率**: {comparison['coverage_rate']:.1f}%",
            f"- **完全匹配**: {len(comparison['common'])} 个",
            f"- **缺失接口**: {len(comparison['missing'])} 个",
            f"- **额外实现**: {len(comparison['extra'])} 个",
            "",
            "## 🎯 优先级覆盖分析",
            ""
        ]
        
        for priority, stats in priority_coverage.items():
            report_lines.extend([
                f"### {priority}级接口 ({stats['total']}个)",
                f"- ✅ 已实现: {stats['implemented']} 个 ({stats['coverage']:.1f}%)",
                f"- ❌ 缺失: {len(stats['missing'])} 个"
            ])
            if stats['missing']:
                report_lines.append(f"- 缺失列表: {', '.join(stats['missing'][:5])}" + 
                                  ("..." if len(stats['missing']) > 5 else ""))
            report_lines.append("")
        
        report_lines.extend([
            "## 🏗️ 五层架构配置情况",
            ""
        ])
        
        for layer_name, layer_info in architecture_analysis.items():
            report_lines.extend([
                f"### {layer_name}层",
                f"- Python文件数: {len(layer_info['files'])} 个",
                f"- 接口相关文件: {len(layer_info['interfaces'])} 个",
                f"- 主要文件: {', '.join(layer_info['interfaces'][:3])}" + 
                ("..." if len(layer_info['interfaces']) > 3 else ""),
                ""
            ])
        
        if comparison['missing']:
            report_lines.extend([
                "## ❌ 缺失接口详细清单",
                ""
            ])
            for i, interface in enumerate(comparison['missing'][:10], 1):
                report_lines.append(f"{i}. {interface}")
            if len(comparison['missing']) > 10:
                report_lines.append(f"... 还有{len(comparison['missing']) - 10}个接口未列出")
            report_lines.append("")
        
        report_lines.extend([
            "## 💡 改进建议",
            "",
            "### 近期任务 (P0级优先)",
            "1. **补充缺失的P0级接口** - 影响实时交易功能",
            "2. **完善五层架构配置** - 确保各层接口配置完整",  
            "3. **标准化接口命名** - 统一CSV与实现的命名规则",
            "",
            "### 中期任务 (P1级重要)",
            "1. **扩展P1级基础接口** - 完善基本面数据支持",
            "2. **优化数据源适配** - 提高数据获取稳定性",
            "3. **增强错误处理** - 完善接口异常处理机制",
            "",
            "### 长期目标 (系统完善)",
            "1. **实现全部41个接口** - 达到100%覆盖率",
            "2. **动态接口配置** - 支持运行时接口启用/禁用",
            "3. **性能监控体系** - 建立接口性能监控",
            "",
            "---",
            "",
            f"**报告生成时间**: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"**建议复查时间**: {pd.Timestamp.now() + pd.Timedelta(days=7)}"
        ])
        
        return "\n".join(report_lines)


def main():
    """主函数"""
    analyzer = InterfaceAnalyzer()
    report = analyzer.generate_report()
    
    # 保存报告
    report_file = Path("E:/AI/code_2/lianghua/lianghuakaifa_v2/docs/04_系统报告文档/数据接口实现对比分析报告_2025-09-02.md")
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"✅ 分析报告已保存到: {report_file}")
    print("\n" + "="*80)
    print("📋 分析结果摘要:")
    
    # 显示关键信息
    analyzer_instance = InterfaceAnalyzer()
    csv_df = analyzer_instance.load_csv_interfaces()
    implemented = analyzer_instance.analyze_implemented_interfaces()
    comparison = analyzer_instance.compare_interfaces(csv_df, implemented)
    
    print(f"📊 CSV接口总数: {comparison['csv_total']}")
    print(f"💻 已实现接口: {comparison['implemented_total']}")
    print(f"📈 覆盖率: {comparison['coverage_rate']:.1f}%")
    print(f"❌ 缺失接口: {len(comparison['missing'])} 个")
    
    return True


if __name__ == "__main__":
    result = main()