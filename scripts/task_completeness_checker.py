#!/usr/bin/env python3
"""
任务分配完整性检查器
Purpose: 确保角色分配覆盖MODULE_REFACTOR_GUIDE.md中的所有文件
Author: 量化交易系统开发团队
Created: 2025-08-29
"""

import os
import re
import yaml
from pathlib import Path
from typing import Dict, List, Set, Tuple
from dataclasses import dataclass
from enum import Enum

class TaskCoverageLevel(Enum):
    """任务覆盖程度"""
    COMPLETE = "complete"
    PARTIAL = "partial" 
    MISSING = "missing"

@dataclass
class FileRequirement:
    """文件需求定义"""
    file_path: str
    description: str
    priority: str  # P0/P1/P2
    estimated_lines: int = 0
    
@dataclass
class RoleAssignment:
    """角色分配定义"""
    role_id: str
    task_description: str
    assigned_files: Set[str]
    coverage_level: TaskCoverageLevel
    
@dataclass
class CompletenessReport:
    """完整性检查报告"""
    total_files_required: int
    total_files_assigned: int
    coverage_percentage: float
    missing_files: List[FileRequirement]
    unassigned_files: List[FileRequirement]
    role_assignments: List[RoleAssignment]
    recommendations: List[str]

class TaskCompletenessChecker:
    """任务分配完整性检查器"""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.module_guides = {}
        self.role_assignments = {}
        
    def load_module_refactor_guides(self) -> Dict[str, List[FileRequirement]]:
        """加载所有MODULE_REFACTOR_GUIDE.md中的文件需求"""
        guides = {}
        
        # 扫描所有层级的MODULE_REFACTOR_GUIDE.md
        for layer_dir in self.project_root.glob("*_LAYER"):
            guide_file = layer_dir / "MODULE_REFACTOR_GUIDE.yaml"
            if guide_file.exists():
                layer_name = layer_dir.name
                guides[layer_name] = self._parse_guide_file(guide_file)
                
        return guides
    
    def _parse_guide_file(self, guide_file: Path) -> List[FileRequirement]:
        """解析MODULE_REFACTOR_GUIDE.md文件结构"""
        requirements = []
        
        with open(guide_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # 提取文件结构部分
        file_structure_match = re.search(
            r'```bash\n(.*?)\n```', 
            content, 
            re.DOTALL
        )
        
        if file_structure_match:
            structure_content = file_structure_match.group(1)
            
            # 解析文件路径和描述
            lines = structure_content.split('\n')
            current_priority = "P1"
            
            for line in lines:
                # 检测文件路径（以.py, .md, .sql等结尾）
                if re.search(r'\.(py|md|sql|yml|yaml|txt|sh)(\s|$)', line):
                    # 提取文件路径
                    file_match = re.search(r'([a-zA-Z_][a-zA-Z0-9_/]*\.[a-zA-Z]+)', line)
                    if file_match:
                        file_path = file_match.group(1)
                        
                        # 提取描述（# 后面的内容）
                        desc_match = re.search(r'#\s*(.+)$', line)
                        description = desc_match.group(1).strip() if desc_match else "未提供描述"
                        
                        # 根据关键词判断优先级
                        if any(keyword in line.lower() for keyword in ['router', 'core', '核心', '路由']):
                            current_priority = "P0"
                        elif any(keyword in line.lower() for keyword in ['monitor', 'script', '监控', '脚本']):
                            current_priority = "P1"
                        else:
                            current_priority = "P2"
                            
                        requirements.append(FileRequirement(
                            file_path=file_path,
                            description=description,
                            priority=current_priority
                        ))
                        
        return requirements
    
    def load_role_assignments_from_docs(self) -> Dict[str, RoleAssignment]:
        """从并行开发文档中加载角色分配"""
        assignments = {}
        
        # 读取并行开发指令.md
        parallel_doc = self.project_root / "并行开发指令.md"
        if parallel_doc.exists():
            with open(parallel_doc, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # 解析角色分配表格
            table_matches = re.findall(
                r'\|\s*\*\*(Claude-\d+)\*\*\s*\|\s*([^|]+)\s*\|',
                content
            )
            
            for role_id, task_desc in table_matches:
                assignments[role_id] = RoleAssignment(
                    role_id=role_id,
                    task_description=task_desc.strip(),
                    assigned_files=set(),
                    coverage_level=TaskCoverageLevel.MISSING
                )
                
        return assignments
    
    def analyze_file_coverage(self, 
                            required_files: List[FileRequirement], 
                            role_assignments: Dict[str, RoleAssignment]) -> CompletenessReport:
        """分析文件覆盖度"""
        
        # 根据角色任务描述推断分配的文件
        for role_id, assignment in role_assignments.items():
            task_desc = assignment.task_description.lower()
            
            for file_req in required_files:
                file_path = file_req.file_path.lower()
                
                # 根据任务描述匹配文件
                if self._should_assign_file_to_role(task_desc, file_path, file_req.description):
                    assignment.assigned_files.add(file_req.file_path)
        
        # 计算覆盖度
        all_required_files = {req.file_path for req in required_files}
        all_assigned_files = set()
        for assignment in role_assignments.values():
            all_assigned_files.update(assignment.assigned_files)
            
        # 更新角色覆盖程度
        for assignment in role_assignments.values():
            if len(assignment.assigned_files) == 0:
                assignment.coverage_level = TaskCoverageLevel.MISSING
            elif assignment.assigned_files.issubset(all_required_files):
                assignment.coverage_level = TaskCoverageLevel.COMPLETE
            else:
                assignment.coverage_level = TaskCoverageLevel.PARTIAL
        
        # 找出缺失的文件
        missing_files = [
            req for req in required_files 
            if req.file_path not in all_assigned_files
        ]
        
        # 找出未分配的文件 
        unassigned_files = [
            req for req in required_files
            if req.file_path not in all_assigned_files
        ]
        
        coverage_percentage = (
            len(all_assigned_files & all_required_files) / len(all_required_files) * 100
            if all_required_files else 100
        )
        
        # 生成建议
        recommendations = self._generate_recommendations(
            missing_files, unassigned_files, role_assignments
        )
        
        return CompletenessReport(
            total_files_required=len(all_required_files),
            total_files_assigned=len(all_assigned_files),
            coverage_percentage=coverage_percentage,
            missing_files=missing_files,
            unassigned_files=unassigned_files,
            role_assignments=list(role_assignments.values()),
            recommendations=recommendations
        )
    
    def _should_assign_file_to_role(self, task_desc: str, file_path: str, file_desc: str) -> bool:
        """判断文件是否应该分配给角色"""
        
        # Redis/HOT Storage 相关
        if 'redis' in task_desc or 'hot storage' in task_desc:
            return any(keyword in file_path for keyword in ['redis', 'hot_storage', 'cache'])
            
        # ClickHouse/WARM Storage 相关  
        if 'clickhouse' in task_desc or 'warm storage' in task_desc:
            return any(keyword in file_path for keyword in ['clickhouse', 'warm_storage', 'analytics'])
            
        # MySQL/COOL Storage 相关
        if 'mysql' in task_desc or 'cool storage' in task_desc:
            return any(keyword in file_path for keyword in ['mysql', 'cool_storage'])
            
        # MinIO/COLD Storage 相关
        if 'minio' in task_desc or 'cold storage' in task_desc:
            return any(keyword in file_path for keyword in ['minio', 'cold_storage', 'archive'])
            
        # Storage Router 相关
        if 'storage router' in task_desc or 'router' in task_desc:
            return 'storage_router' in file_path
            
        # 监控相关
        if 'monitoring' in task_desc or '监控' in task_desc:
            return 'monitoring' in file_path
            
        # 脚本和配置相关
        if 'scripts' in task_desc or 'config' in task_desc or '运维' in task_desc:
            return any(keyword in file_path for keyword in ['scripts', 'config'])
            
        # 异常相关
        if 'exceptions' in task_desc or '异常' in task_desc:
            return 'exceptions' in file_path
            
        return False
    
    def _generate_recommendations(self, 
                                missing_files: List[FileRequirement],
                                unassigned_files: List[FileRequirement],
                                role_assignments: Dict[str, RoleAssignment]) -> List[str]:
        """生成改进建议"""
        recommendations = []
        
        if missing_files:
            recommendations.append(
                f"🚨 发现{len(missing_files)}个文件未分配角色，需要创建新角色或扩展现有角色职责"
            )
            
            # 按优先级分组
            p0_missing = [f for f in missing_files if f.priority == "P0"]
            if p0_missing:
                recommendations.append(
                    f"⚡ 紧急：{len(p0_missing)}个P0级文件缺失，影响系统核心功能"
                )
                
        # 检查角色任务描述是否过于模糊
        vague_roles = [
            assignment for assignment in role_assignments.values()
            if len(assignment.assigned_files) < 3 and 'storage' in assignment.task_description.lower()
        ]
        
        if vague_roles:
            recommendations.append(
                f"📋 {len(vague_roles)}个角色任务描述过于模糊，建议细化具体文件列表"
            )
            
        # 建议建立自动化检查
        recommendations.append(
            "🔧 建议建立自动化文件完整性检查，每次角色分配后立即验证覆盖度"
        )
        
        return recommendations
    
    def generate_report(self) -> CompletenessReport:
        """生成完整性检查报告"""
        
        # 加载模块指南
        self.module_guides = self.load_module_refactor_guides()
        
        # 合并所有文件需求
        all_requirements = []
        for layer_name, requirements in self.module_guides.items():
            all_requirements.extend(requirements)
        
        # 加载角色分配
        self.role_assignments = self.load_role_assignments_from_docs()
        
        # 分析覆盖度
        report = self.analyze_file_coverage(all_requirements, self.role_assignments)
        
        return report
    
    def print_report(self, report: CompletenessReport):
        """打印检查报告"""
        print("=" * 80)
        print("🔍 任务分配完整性检查报告")
        print("=" * 80)
        
        print(f"\n📊 总体统计:")
        print(f"  需要文件总数: {report.total_files_required}")
        print(f"  已分配文件数: {report.total_files_assigned}")
        print(f"  覆盖百分比: {report.coverage_percentage:.1f}%")
        
        if report.coverage_percentage < 100:
            print(f"\n🚨 发现问题:")
            print(f"  缺失文件数: {len(report.missing_files)}")
            
            # 按优先级显示缺失文件
            p0_missing = [f for f in report.missing_files if f.priority == "P0"]
            p1_missing = [f for f in report.missing_files if f.priority == "P1"]
            
            if p0_missing:
                print(f"\n  🔥 P0级缺失文件 ({len(p0_missing)}个):")
                for file_req in p0_missing:
                    print(f"    - {file_req.file_path}: {file_req.description}")
                    
            if p1_missing:
                print(f"\n  🟡 P1级缺失文件 ({len(p1_missing)}个):")
                for file_req in p1_missing:
                    print(f"    - {file_req.file_path}: {file_req.description}")
        
        print(f"\n💡 改进建议:")
        for i, rec in enumerate(report.recommendations, 1):
            print(f"  {i}. {rec}")
        
        print("\n" + "=" * 80)

def main():
    """主函数"""
    project_root = Path(__file__).parent.parent
    
    checker = TaskCompletenessChecker(project_root)
    report = checker.generate_report()
    checker.print_report(report)
    
    # 如果覆盖度不足90%，返回错误代码
    if report.coverage_percentage < 90:
        print(f"❌ 任务分配覆盖度不足90%，当前为{report.coverage_percentage:.1f}%")
        return 1
    else:
        print(f"✅ 任务分配覆盖度达标: {report.coverage_percentage:.1f}%")
        return 0

if __name__ == "__main__":
    exit(main())