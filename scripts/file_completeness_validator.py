#!/usr/bin/env python3
"""
文件完整性验证器
Purpose: 自动检查实际文件与MODULE_REFACTOR_GUIDE.md的一致性
Author: 量化交易系统开发团队  
Created: 2025-08-29
"""

import os
import re
from pathlib import Path
from typing import Dict, List, Set, Tuple
from dataclasses import dataclass
from enum import Enum
import json

class FileStatus(Enum):
    """文件状态"""
    EXISTS = "exists"
    MISSING = "missing"
    EXTRA = "extra"  # 实际存在但指南中未定义

@dataclass
class FileCheck:
    """文件检查结果"""
    file_path: str
    relative_path: str
    status: FileStatus
    description: str = ""
    priority: str = "P2"
    size_bytes: int = 0
    
@dataclass
class LayerValidationResult:
    """层级验证结果"""
    layer_name: str
    total_expected: int
    total_found: int
    missing_files: List[FileCheck]
    extra_files: List[FileCheck]
    existing_files: List[FileCheck]
    completion_percentage: float

@dataclass
class ProjectValidationReport:
    """项目验证报告"""
    project_root: Path
    timestamp: str
    layer_results: Dict[str, LayerValidationResult] 
    overall_completion: float
    critical_missing: List[FileCheck]
    recommendations: List[str]

class FileCompletenessValidator:
    """文件完整性验证器"""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root
        
    def parse_module_guide(self, guide_path: Path) -> List[FileCheck]:
        """解析MODULE_REFACTOR_GUIDE.md中的文件结构"""
        expected_files = []
        
        if not guide_path.exists():
            return expected_files
            
        with open(guide_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 查找文件结构部分
        structure_pattern = r'```bash\n(.*?)\n```'
        matches = re.findall(structure_pattern, content, re.DOTALL)
        
        if not matches:
            return expected_files
            
        # 通常第二个bash代码块包含详细文件结构
        structure_content = matches[1] if len(matches) > 1 else matches[0]
        
        lines = structure_content.split('\n')
        directory_stack = []  # 用栈跟踪目录层级
        
        for line in lines:
            original_line = line
            line = line.strip()
            if not line or line.startswith('#') or '└─────' in line or '┌─────' in line:
                continue
            
            # 计算缩进层级
            indent_level = (len(original_line) - len(line.lstrip())) // 4
            
            # 提取目录结构 - 改进模式匹配
            if ('/' in line and (line.endswith('/') or '/' in line.split()[-1])) or ('├──' in line and '/' in line):
                # 目录行处理
                dir_match = re.search(r'([a-zA-Z_][a-zA-Z0-9_]*/)(?:\s|$)', line)
                if dir_match:
                    dir_name = dir_match.group(1).rstrip('/')
                    
                    # 根据缩进层级调整目录栈
                    if indent_level >= len(directory_stack):
                        directory_stack.append(dir_name)
                    else:
                        directory_stack = directory_stack[:indent_level] + [dir_name]
                continue
            
            # 提取文件 - 改进文件匹配
            file_match = re.search(r'([a-zA-Z_][a-zA-Z0-9_]*\.[a-zA-Z]+)', line)
            if file_match:
                filename = file_match.group(1)
                
                # 构建相对路径 - 使用目录栈
                if directory_stack:
                    relative_path = '/'.join(directory_stack) + '/' + filename
                else:
                    relative_path = filename
                
                # 提取描述
                desc_match = re.search(r'#\s*(.+)$', line)
                description = desc_match.group(1).strip() if desc_match else ""
                
                # 判断优先级
                priority = self._determine_file_priority(filename, description, line)
                
                expected_files.append(FileCheck(
                    file_path=str(guide_path.parent / relative_path),
                    relative_path=relative_path,
                    status=FileStatus.MISSING,  # 默认为缺失，后续检查时更新
                    description=description,
                    priority=priority
                ))
        
        return expected_files
    
    def _determine_file_priority(self, filename: str, description: str, line: str) -> str:
        """判断文件优先级"""
        
        # P0级关键文件
        p0_indicators = [
            'router_service.py', 'storage_interface.py', '__init__.py',
            'core', '核心', 'router', '路由', 'service', '服务'
        ]
        
        # P1级重要文件  
        p1_indicators = [
            'config', 'exception', 'monitor', 'script', 
            '配置', '异常', '监控', '脚本'
        ]
        
        text_to_check = f"{filename} {description} {line}".lower()
        
        for indicator in p0_indicators:
            if indicator.lower() in text_to_check:
                return "P0"
                
        for indicator in p1_indicators:
            if indicator.lower() in text_to_check:
                return "P1"
                
        return "P2"
    
    def scan_actual_files(self, layer_path: Path) -> List[FileCheck]:
        """扫描实际存在的文件"""
        actual_files = []
        
        if not layer_path.exists():
            return actual_files
            
        # 递归扫描所有Python和相关文件
        file_patterns = ['*.py', '*.md', '*.sql', '*.yml', '*.yaml', '*.txt', '*.sh']
        
        for pattern in file_patterns:
            for file_path in layer_path.rglob(pattern):
                if file_path.is_file():
                    # 计算相对路径
                    relative_path = str(file_path.relative_to(layer_path))
                    
                    actual_files.append(FileCheck(
                        file_path=str(file_path),
                        relative_path=relative_path,
                        status=FileStatus.EXISTS,
                        size_bytes=file_path.stat().st_size
                    ))
                    
        return actual_files
    
    def validate_layer(self, layer_path: Path) -> LayerValidationResult:
        """验证单个层级的文件完整性"""
        
        layer_name = layer_path.name
        guide_path = layer_path / "MODULE_REFACTOR_GUIDE.yaml"
        
        # 解析预期文件
        expected_files = self.parse_module_guide(guide_path)
        
        # 扫描实际文件
        actual_files = self.scan_actual_files(layer_path)
        
        # 创建文件路径集合用于比较
        expected_paths = {f.relative_path for f in expected_files}
        actual_paths = {f.relative_path for f in actual_files}
        
        # 分类文件状态
        missing_files = []
        existing_files = []
        extra_files = []
        
        # 检查预期文件
        for expected_file in expected_files:
            if expected_file.relative_path in actual_paths:
                expected_file.status = FileStatus.EXISTS
                # 添加文件大小信息
                actual_file = next(f for f in actual_files if f.relative_path == expected_file.relative_path)
                expected_file.size_bytes = actual_file.size_bytes
                existing_files.append(expected_file)
            else:
                expected_file.status = FileStatus.MISSING
                missing_files.append(expected_file)
        
        # 检查额外文件
        for actual_file in actual_files:
            if actual_file.relative_path not in expected_paths:
                actual_file.status = FileStatus.EXTRA
                extra_files.append(actual_file)
        
        # 计算完成百分比
        completion_percentage = (
            len(existing_files) / len(expected_files) * 100
            if expected_files else 100
        )
        
        return LayerValidationResult(
            layer_name=layer_name,
            total_expected=len(expected_files),
            total_found=len(existing_files),
            missing_files=missing_files,
            extra_files=extra_files,
            existing_files=existing_files,
            completion_percentage=completion_percentage
        )
    
    def validate_project(self) -> ProjectValidationReport:
        """验证整个项目的文件完整性"""
        
        from datetime import datetime
        
        layer_results = {}
        all_missing_critical = []
        
        # 扫描所有层级
        for layer_dir in self.project_root.glob("*_LAYER"):
            if layer_dir.is_dir():
                result = self.validate_layer(layer_dir)
                layer_results[layer_dir.name] = result
                
                # 收集P0级缺失文件
                critical_missing = [
                    f for f in result.missing_files 
                    if f.priority == "P0"
                ]
                all_missing_critical.extend(critical_missing)
        
        # 计算整体完成度
        total_expected = sum(r.total_expected for r in layer_results.values())
        total_found = sum(r.total_found for r in layer_results.values())
        
        overall_completion = (
            total_found / total_expected * 100
            if total_expected > 0 else 100
        )
        
        # 生成建议
        recommendations = self._generate_recommendations(layer_results, all_missing_critical)
        
        return ProjectValidationReport(
            project_root=self.project_root,
            timestamp=datetime.now().isoformat(),
            layer_results=layer_results,
            overall_completion=overall_completion,
            critical_missing=all_missing_critical,
            recommendations=recommendations
        )
    
    def _generate_recommendations(self, 
                                layer_results: Dict[str, LayerValidationResult],
                                critical_missing: List[FileCheck]) -> List[str]:
        """生成改进建议"""
        recommendations = []
        
        if critical_missing:
            recommendations.append(
                f"🚨 发现{len(critical_missing)}个P0级关键文件缺失，需立即补全"
            )
        
        # 按层级分析问题
        for layer_name, result in layer_results.items():
            if result.completion_percentage < 80:
                recommendations.append(
                    f"⚠️ {layer_name}完成度仅{result.completion_percentage:.1f}%，需重点关注"
                )
                
            if len(result.missing_files) > 10:
                recommendations.append(
                    f"📋 {layer_name}缺失{len(result.missing_files)}个文件，建议创建专门角色负责"
                )
        
        # 自动化建议
        recommendations.extend([
            "🔧 建议将此检查脚本集成到CI/CD流程中",
            "📊 建议每日运行完整性检查并生成报告", 
            "⚡ 建议在每个角色任务完成后立即运行验证"
        ])
        
        return recommendations
    
    def print_report(self, report: ProjectValidationReport):
        """打印验证报告"""
        print("=" * 100)
        print("🔍 项目文件完整性验证报告")
        print("=" * 100)
        print(f"项目路径: {report.project_root}")
        print(f"检查时间: {report.timestamp}")
        print(f"整体完成度: {report.overall_completion:.1f}%")
        
        if report.critical_missing:
            print(f"\n🚨 关键文件缺失 ({len(report.critical_missing)}个):")
            for file_check in report.critical_missing:
                print(f"  ❌ {file_check.relative_path}: {file_check.description}")
        
        print(f"\n📊 分层详细报告:")
        for layer_name, result in report.layer_results.items():
            status_icon = "✅" if result.completion_percentage >= 90 else "⚠️" if result.completion_percentage >= 70 else "❌"
            print(f"\n  {status_icon} {layer_name}:")
            print(f"    完成度: {result.completion_percentage:.1f}% ({result.total_found}/{result.total_expected})")
            
            if result.missing_files:
                p0_missing = [f for f in result.missing_files if f.priority == "P0"]
                p1_missing = [f for f in result.missing_files if f.priority == "P1"]
                p2_missing = [f for f in result.missing_files if f.priority == "P2"]
                
                if p0_missing:
                    print(f"    🔥 P0缺失 ({len(p0_missing)}): {', '.join(f.relative_path for f in p0_missing[:3])}{'...' if len(p0_missing) > 3 else ''}")
                if p1_missing:
                    print(f"    🟡 P1缺失 ({len(p1_missing)}): {', '.join(f.relative_path for f in p1_missing[:3])}{'...' if len(p1_missing) > 3 else ''}")
                if p2_missing and len(p2_missing) <= 5:  # 只显示少量P2缺失
                    print(f"    🟢 P2缺失 ({len(p2_missing)}): {', '.join(f.relative_path for f in p2_missing)}")
            
            if result.extra_files:
                print(f"    📁 额外文件 ({len(result.extra_files)}): {', '.join(f.relative_path for f in result.extra_files[:3])}{'...' if len(result.extra_files) > 3 else ''}")
        
        print(f"\n💡 改进建议:")
        for i, rec in enumerate(report.recommendations, 1):
            print(f"  {i}. {rec}")
        
        print("\n" + "=" * 100)
        
        # 返回验证结果
        return report.overall_completion >= 90
    
    def save_report_json(self, report: ProjectValidationReport, output_path: Path):
        """保存JSON格式的报告"""
        
        # 转换为可序列化的字典
        report_dict = {
            "project_root": str(report.project_root),
            "timestamp": report.timestamp,
            "overall_completion": report.overall_completion,
            "critical_missing_count": len(report.critical_missing),
            "layer_results": {},
            "recommendations": report.recommendations
        }
        
        for layer_name, result in report.layer_results.items():
            report_dict["layer_results"][layer_name] = {
                "completion_percentage": result.completion_percentage,
                "total_expected": result.total_expected,
                "total_found": result.total_found,
                "missing_files_count": len(result.missing_files),
                "extra_files_count": len(result.extra_files)
            }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report_dict, f, indent=2, ensure_ascii=False)

def main():
    """主函数"""
    project_root = Path(__file__).parent.parent
    
    validator = FileCompletenessValidator(project_root)
    report = validator.validate_project()
    
    # 打印报告
    is_valid = validator.print_report(report)
    
    # 保存JSON报告
    json_report_path = project_root / "logs" / "file_completeness_report.json"
    json_report_path.parent.mkdir(exist_ok=True)
    validator.save_report_json(report, json_report_path)
    
    print(f"\n📄 详细报告已保存至: {json_report_path}")
    
    # 根据验证结果返回退出代码
    if is_valid:
        print("✅ 文件完整性验证通过")
        return 0
    else:
        print("❌ 文件完整性验证失败")
        return 1

if __name__ == "__main__":
    exit(main())