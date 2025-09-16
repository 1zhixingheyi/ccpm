#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
配置重复检测工具 - 智能二层配置架构质量保证

基于多专家决策系统设计的自动化配置重复检测工具
用于确保配置Single Source of Truth原则的严格执行

File Version: v1.0
Created Date: 2025-09-04  
Author: Claude-22 (基于多专家决策系统设计)
Purpose: 自动化配置重复检测和违规报告
Dependencies: pathlib, re, json, typing
Status: PRODUCTION_READY

配置架构支持: 智能二层配置架构
- Layer1检测: 统一数据源层重复检测
- Layer2检测: 专业配置模型层违规检测
"""

import re
import json
import ast
from pathlib import Path
from typing import Dict, List, Set, Tuple, Any
from collections import defaultdict
import sys
import os

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

class ConfigDuplicationDetector:
    """配置重复检测器 - 基于智能二层配置架构设计"""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.violations = []
        self.config_values = defaultdict(list)  # 值 -> 出现位置列表
        
        # 定义需要检测的配置值模式 (Layer1统一数据源层检测)
        self.critical_config_patterns = {
            # 数据库连接配置
            'database_hosts': [r'"localhost"', r"'localhost'", r'localhost'],
            'database_ports': [r'\b6379\b', r'\b3306\b', r'\b8123\b', r'\b9000\b', r'\b9001\b'],
            'database_passwords': [r'"860721"', r"'860721'", r'860721'],
            'database_names': [r'"lianghua_mysql"', r"'lianghua_mysql'", 
                              r'"lianghua_clickhouse"', r"'lianghua_clickhouse'",
                              r'"default"', r"'default'"],
            'minio_credentials': [r'"lianghua_minio"', r"'lianghua_minio'",
                                r'"liuyan860721"', r"'liuyan860721'"],
                                
            # 性能配置参数
            'performance_thresholds': [r'\b10000\b', r'\b1000\b', r'\b500\b', r'\b100\b'],
            'latency_values': [r'\b1\.0\b', r'\b100\.0\b', r'\b500\.0\b', r'\b2000\.0\b'],
            
            # 成本配置参数
            'cost_values': [r'\b10\.0\b', r'\b3\.0\b', r'\b1\.0\b', r'\b0\.1\b']
        }
        
        # Layer2专业配置模型层违规模式
        self.layer2_violations = {
            'hardcoded_defaults_in_field': r'Field\([^)]*default\s*=\s*["\']?(localhost|6379|3306|8123|9000|9001|860721)["\']?',
            'direct_instantiation': r'(\w+Config)\(\s*[^)]*host\s*=|port\s*=|password\s*=',
            'missing_from_unified_config': r'class\s+\w*Config.*BaseSettings.*\n(?!.*from_unified_config)'
        }
        
    def scan_directory(self, directory: Path, extensions: List[str] = ['.py']) -> List[Path]:
        """扫描目录下的指定文件类型"""
        files = []
        for ext in extensions:
            files.extend(directory.rglob(f'*{ext}'))
        return files
        
    def detect_config_values_in_file(self, file_path: Path) -> Dict[str, List[Tuple[int, str]]]:
        """检测文件中的配置值"""
        violations = defaultdict(list)
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.split('\n')
                
                # Layer1: 检测硬编码配置值
                for category, patterns in self.critical_config_patterns.items():
                    for pattern in patterns:
                        matches = re.finditer(pattern, content, re.MULTILINE)
                        for match in matches:
                            # 找到匹配行号
                            line_num = content[:match.start()].count('\n') + 1
                            line_content = lines[line_num - 1].strip()
                            
                            # 排除注释行和文档字符串
                            if not line_content.startswith('#') and not line_content.startswith('"""') and not line_content.startswith("'''"):
                                violations[category].append((line_num, line_content))
                                
                                # 记录配置值出现位置
                                config_value = match.group(0)
                                self.config_values[config_value].append({
                                    'file': str(file_path.relative_to(self.project_root)),
                                    'line': line_num,
                                    'context': line_content,
                                    'category': category
                                })
                
                # Layer2: 检测专业配置模型层违规
                for violation_type, pattern in self.layer2_violations.items():
                    matches = re.finditer(pattern, content, re.MULTILINE | re.DOTALL)
                    for match in matches:
                        line_num = content[:match.start()].count('\n') + 1
                        line_content = lines[line_num - 1].strip()
                        violations[f'layer2_{violation_type}'].append((line_num, line_content))
                        
        except Exception as e:
            print(f"读取文件失败 {file_path}: {e}")
            
        return violations
        
    def find_duplications(self) -> List[Dict[str, Any]]:
        """查找重复配置"""
        duplications = []
        
        for config_value, locations in self.config_values.items():
            if len(locations) > 1:
                # 排除在统一配置管理器中的合理定义
                non_config_manager_locations = [
                    loc for loc in locations 
                    if 'config/configuration_manager.py' not in loc['file']
                ]
                
                if len(non_config_manager_locations) > 0:
                    duplications.append({
                        'config_value': config_value,
                        'total_occurrences': len(locations),
                        'duplicate_locations': non_config_manager_locations,
                        'severity': self._calculate_severity(config_value, non_config_manager_locations)
                    })
                    
        return duplications
        
    def _calculate_severity(self, config_value: str, locations: List[Dict]) -> str:
        """计算违规严重程度"""
        if any('password' in config_value.lower() or 'secret' in config_value.lower() for config_value in [config_value]):
            return 'CRITICAL'  # 密码类配置重复为严重违规
        elif len(locations) >= 3:
            return 'HIGH'      # 3个以上位置重复为高危险
        elif len(locations) == 2:
            return 'MEDIUM'    # 2个位置重复为中等危险
        else:
            return 'LOW'       # 其他情况为低危险
            
    def generate_report(self, duplications: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成检测报告"""
        report = {
            'scan_time': self._get_current_time(),
            'project_root': str(self.project_root),
            'summary': {
                'total_files_scanned': len(list(self.project_root.rglob('*.py'))),
                'total_duplications': len(duplications),
                'critical_violations': len([d for d in duplications if d['severity'] == 'CRITICAL']),
                'high_violations': len([d for d in duplications if d['severity'] == 'HIGH']),
                'medium_violations': len([d for d in duplications if d['severity'] == 'MEDIUM']),
                'low_violations': len([d for d in duplications if d['severity'] == 'LOW'])
            },
            'duplications': duplications,
            'recommendations': self._generate_recommendations(duplications)
        }
        
        return report
        
    def _get_current_time(self) -> str:
        """获取当前时间"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
    def _generate_recommendations(self, duplications: List[Dict[str, Any]]) -> List[str]:
        """生成修复建议"""
        recommendations = []
        
        if duplications:
            recommendations.append("🚨 发现配置重复，违反Single Source of Truth原则！")
            recommendations.append("🔧 修复步骤：")
            recommendations.append("1. 确认配置值在config/configuration_manager.py中已定义")
            recommendations.append("2. 将重复位置改为使用from_unified_config()方法")
            recommendations.append("3. 移除硬编码的配置值")
            recommendations.append("4. 运行测试确保配置变更正确传播")
            
            critical_count = len([d for d in duplications if d['severity'] == 'CRITICAL'])
            if critical_count > 0:
                recommendations.append(f"⚠️ 发现{critical_count}个CRITICAL级别违规，包含密码等敏感信息，请立即修复！")
                
        else:
            recommendations.append("✅ 未发现配置重复，符合智能二层配置架构规范")
            recommendations.append("💡 继续保持Single Source of Truth原则")
            
        return recommendations
        
    def run_detection(self) -> Dict[str, Any]:
        """执行完整的配置重复检测"""
        print("🔍 开始配置重复检测...")
        print(f"📂 扫描目录: {self.project_root}")
        
        # 扫描所有Python文件
        py_files = self.scan_directory(self.project_root, ['.py'])
        print(f"📄 找到 {len(py_files)} 个Python文件")
        
        # 检测每个文件
        for file_path in py_files:
            # 跳过虚拟环境和缓存目录
            if any(skip in str(file_path) for skip in ['.venv', '__pycache__', '.git', 'venv']):
                continue
                
            violations = self.detect_config_values_in_file(file_path)
            if violations:
                self.violations.append({
                    'file': str(file_path.relative_to(self.project_root)),
                    'violations': violations
                })
                
        # 查找重复配置
        duplications = self.find_duplications()
        
        # 生成报告
        report = self.generate_report(duplications)
        
        print(f"✅ 检测完成！发现 {len(duplications)} 个配置重复")
        
        return report
        
    def save_report(self, report: Dict[str, Any], output_path: Path):
        """保存检测报告"""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        print(f"📋 报告已保存到: {output_path}")


def main():
    """主函数"""
    project_root = Path(__file__).parent.parent
    detector = ConfigDuplicationDetector(project_root)
    
    # 执行检测
    report = detector.run_detection()
    
    # 输出摘要
    print("\n" + "="*60)
    print("📊 配置重复检测摘要")
    print("="*60)
    print(f"扫描文件数: {report['summary']['total_files_scanned']}")
    print(f"发现重复数: {report['summary']['total_duplications']}")
    print(f"严重违规数: {report['summary']['critical_violations']}")
    print(f"高危违规数: {report['summary']['high_violations']}")
    print(f"中等违规数: {report['summary']['medium_violations']}")
    print(f"低危违规数: {report['summary']['low_violations']}")
    
    # 显示具体重复
    if report['duplications']:
        print("\n🚨 发现的配置重复:")
        for dup in report['duplications'][:5]:  # 只显示前5个
            print(f"\n配置值: {dup['config_value']} ({dup['severity']})")
            for loc in dup['duplicate_locations'][:3]:  # 只显示前3个位置
                print(f"  📁 {loc['file']}:{loc['line']} - {loc['context'][:50]}...")
                
        if len(report['duplications']) > 5:
            print(f"\n... 还有 {len(report['duplications']) - 5} 个重复配置")
            
    # 显示建议
    print("\n💡 修复建议:")
    for rec in report['recommendations']:
        print(f"  {rec}")
        
    # 保存详细报告
    report_path = project_root / "scripts" / "config_duplication_report.json"
    detector.save_report(report, report_path)
    
    # 返回错误码
    return 1 if report['summary']['total_duplications'] > 0 else 0


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)