#!/usr/bin/env python3
"""
Git历史演进分析器
专门用于支持5D重构分析法中的D1深度分析
"""

import os
import subprocess
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
import re

@dataclass
class FileEvolution:
    """文件演进记录"""
    file_path: str
    creation_date: datetime
    creation_author: str
    creation_commit: str
    creation_message: str
    total_commits: int
    last_modified: datetime
    last_author: str
    major_changes: List[Dict]
    file_size_evolution: List[Tuple[datetime, int]]
    authors_involved: List[str]
    design_intent: str  # 从初始提交消息推断
    current_purpose: str  # 基于最近提交推断

@dataclass
class ModuleTimeline:
    """模块时间线"""
    module_name: str
    creation_period: str
    key_milestones: List[Dict]
    evolution_phases: List[Dict]
    debt_accumulation_points: List[Dict]
    refactor_history: List[Dict]

class GitHistoryAnalyzer:
    """Git历史演进分析器"""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root)
        self.layers = ['L_UI', 'L_GATEWAY', 'L_SERVICE', 'L_ADAPTER', 'L_STORAGE']
        
    def analyze_file_evolution(self, file_path: str) -> FileEvolution:
        """分析单个文件的演进历史"""
        print(f"🔍 分析文件演进: {file_path}")
        
        # 获取文件创建信息
        creation_info = self._get_file_creation_info(file_path)
        
        # 获取提交历史
        commit_history = self._get_file_commit_history(file_path)
        
        # 分析主要变更
        major_changes = self._analyze_major_changes(file_path, commit_history)
        
        # 获取文件大小演进
        size_evolution = self._get_file_size_evolution(file_path)
        
        # 获取涉及作者
        authors = self._get_file_authors(file_path)
        
        # 推断设计意图和当前用途
        design_intent = self._infer_design_intent(creation_info, commit_history)
        current_purpose = self._infer_current_purpose(commit_history[-5:] if commit_history else [])
        
        return FileEvolution(
            file_path=file_path,
            creation_date=creation_info['date'],
            creation_author=creation_info['author'],
            creation_commit=creation_info['commit'],
            creation_message=creation_info['message'],
            total_commits=len(commit_history),
            last_modified=commit_history[-1]['date'] if commit_history else creation_info['date'],
            last_author=commit_history[-1]['author'] if commit_history else creation_info['author'],
            major_changes=major_changes,
            file_size_evolution=size_evolution,
            authors_involved=authors,
            design_intent=design_intent,
            current_purpose=current_purpose
        )
    
    def analyze_module_timeline(self, module_path: str) -> ModuleTimeline:
        """分析模块的演化时间线"""
        print(f"📅 分析模块时间线: {module_path}")
        
        module_name = Path(module_path).name
        
        # 获取模块创建时期
        creation_period = self._get_module_creation_period(module_path)
        
        # 识别关键里程碑
        milestones = self._identify_key_milestones(module_path)
        
        # 分析演化阶段
        phases = self._analyze_evolution_phases(module_path, milestones)
        
        # 识别债务积累点
        debt_points = self._identify_debt_accumulation(module_path)
        
        # 获取重构历史
        refactor_history = self._get_refactor_history(module_path)
        
        return ModuleTimeline(
            module_name=module_name,
            creation_period=creation_period,
            key_milestones=milestones,
            evolution_phases=phases,
            debt_accumulation_points=debt_points,
            refactor_history=refactor_history
        )
    
    def identify_historical_debt(self, module_path: str) -> Dict[str, List[Dict]]:
        """识别历史债务文件和形成原因"""
        print(f"🔍 识别历史债务: {module_path}")
        
        debt_analysis = {
            "duplicate_implementations": [],
            "deprecated_patterns": [],
            "abandoned_features": [],
            "inconsistent_interfaces": [],
            "temporary_solutions": []
        }
        
        # 查找重复实现
        duplicate_files = self._find_duplicate_implementations(module_path)
        for file_info in duplicate_files:
            evolution = self.analyze_file_evolution(file_info['path'])
            debt_analysis["duplicate_implementations"].append({
                "file": file_info['path'],
                "creation_reason": evolution.design_intent,
                "duplication_source": file_info['similar_to'],
                "formation_timeline": self._analyze_debt_formation(evolution)
            })
        
        # 查找废弃模式
        deprecated_files = self._find_deprecated_patterns(module_path)
        for file_path in deprecated_files:
            evolution = self.analyze_file_evolution(file_path)
            debt_analysis["deprecated_patterns"].append({
                "file": file_path,
                "pattern_type": self._identify_pattern_type(file_path),
                "deprecation_signals": self._find_deprecation_signals(evolution),
                "replacement_exists": self._check_replacement_exists(file_path)
            })
        
        # 查找临时解决方案变成永久的情况
        temp_solutions = self._find_temporary_solutions(module_path)
        for file_path in temp_solutions:
            evolution = self.analyze_file_evolution(file_path)
            debt_analysis["temporary_solutions"].append({
                "file": file_path,
                "original_intent": "临时解决方案",
                "permanence_timeline": self._analyze_permanence_drift(evolution),
                "refactor_urgency": self._assess_refactor_urgency(evolution)
            })
        
        return debt_analysis
    
    def generate_refactor_recommendations(self, module_path: str) -> Dict[str, Any]:
        """基于历史分析生成重构建议"""
        print(f"💡 生成重构建议: {module_path}")
        
        # 分析历史债务
        debt_analysis = self.identify_historical_debt(module_path)
        
        # 分析模块时间线
        timeline = self.analyze_module_timeline(module_path)
        
        recommendations = {
            "immediate_actions": [],  # 立即行动项
            "planned_refactors": [],  # 计划重构项
            "long_term_strategy": [],  # 长期策略
            "risk_assessments": {}   # 风险评估
        }
        
        # 基于债务分析生成建议
        for debt_type, debt_items in debt_analysis.items():
            if debt_items:
                recommendations["immediate_actions"].append({
                    "action": f"清理{debt_type}",
                    "priority": self._assess_debt_priority(debt_type, debt_items),
                    "affected_files": [item["file"] for item in debt_items],
                    "estimated_effort": self._estimate_cleanup_effort(debt_items)
                })
        
        # 基于时间线分析生成策略建议
        for phase in timeline.evolution_phases:
            if phase.get("status") == "problematic":
                recommendations["planned_refactors"].append({
                    "target": phase["phase_name"],
                    "reason": phase["issues"],
                    "approach": self._suggest_refactor_approach(phase),
                    "dependencies": phase.get("dependencies", [])
                })
        
        return recommendations
    
    def export_d1_analysis_report(self, module_path: str) -> str:
        """导出D1深度分析报告"""
        print(f"📊 导出D1分析报告: {module_path}")
        
        # 收集所有分析数据
        timeline = self.analyze_module_timeline(module_path)
        debt_analysis = self.identify_historical_debt(module_path)
        recommendations = self.generate_refactor_recommendations(module_path)
        
        # 生成报告
        report_lines = []
        report_lines.append(f"# {timeline.module_name} - D1深度分析报告")
        report_lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")
        
        # 模块演化时间线
        report_lines.append("## 📅 模块演化时间线")
        report_lines.append(f"**创建时期**: {timeline.creation_period}")
        report_lines.append("")
        
        report_lines.append("### 关键里程碑")
        for milestone in timeline.key_milestones:
            report_lines.append(f"- **{milestone['date']}**: {milestone['description']}")
        report_lines.append("")
        
        report_lines.append("### 演化阶段")
        for phase in timeline.evolution_phases:
            report_lines.append(f"#### {phase['phase_name']} ({phase['period']})")
            report_lines.append(f"- **特征**: {phase['characteristics']}")
            report_lines.append(f"- **状态**: {phase['status']}")
            if phase.get('issues'):
                report_lines.append(f"- **问题**: {phase['issues']}")
            report_lines.append("")
        
        # 历史债务分析
        report_lines.append("## 🔍 历史债务分析")
        for debt_type, debt_items in debt_analysis.items():
            if debt_items:
                report_lines.append(f"### {debt_type.replace('_', ' ').title()}")
                for item in debt_items:
                    report_lines.append(f"- **文件**: `{item['file']}`")
                    if 'creation_reason' in item:
                        report_lines.append(f"  - **创建原因**: {item['creation_reason']}")
                    if 'formation_timeline' in item:
                        report_lines.append(f"  - **债务形成**: {item['formation_timeline']}")
                report_lines.append("")
        
        # 重构建议
        report_lines.append("## 💡 重构建议")
        
        if recommendations["immediate_actions"]:
            report_lines.append("### 立即行动项")
            for action in recommendations["immediate_actions"]:
                report_lines.append(f"- **{action['action']}** (优先级: {action['priority']})")
                report_lines.append(f"  - 预估工作量: {action['estimated_effort']}")
                report_lines.append(f"  - 影响文件: {len(action['affected_files'])} 个")
            report_lines.append("")
        
        if recommendations["planned_refactors"]:
            report_lines.append("### 计划重构项")
            for refactor in recommendations["planned_refactors"]:
                report_lines.append(f"- **{refactor['target']}**")
                report_lines.append(f"  - 原因: {refactor['reason']}")
                report_lines.append(f"  - 方法: {refactor['approach']}")
            report_lines.append("")
        
        return "\n".join(report_lines)
    
    def _get_file_creation_info(self, file_path: str) -> Dict:
        """获取文件创建信息"""
        try:
            # 获取文件的第一次提交
            result = subprocess.run([
                'git', 'log', '--reverse', '--format=%H|%an|%ad|%s', '--date=iso', '--', file_path
            ], capture_output=True, text=True, cwd=self.project_root)
            
            if result.stdout.strip():
                first_commit = result.stdout.strip().split('\n')[0]
                commit_hash, author, date_str, message = first_commit.split('|', 3)
                
                return {
                    'commit': commit_hash[:8],
                    'author': author,
                    'date': datetime.fromisoformat(date_str.replace(' ', 'T')),
                    'message': message
                }
        except Exception as e:
            print(f"⚠️ 获取创建信息失败: {e}")
        
        return {
            'commit': 'unknown',
            'author': 'unknown',
            'date': datetime.now(),
            'message': 'unknown'
        }
    
    def _get_file_commit_history(self, file_path: str) -> List[Dict]:
        """获取文件提交历史"""
        try:
            result = subprocess.run([
                'git', 'log', '--format=%H|%an|%ad|%s', '--date=iso', '--', file_path
            ], capture_output=True, text=True, cwd=self.project_root)
            
            history = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    commit_hash, author, date_str, message = line.split('|', 3)
                    history.append({
                        'commit': commit_hash[:8],
                        'author': author,
                        'date': datetime.fromisoformat(date_str.replace(' ', 'T')),
                        'message': message
                    })
            
            return history
        except:
            return []
    
    def _analyze_major_changes(self, file_path: str, commit_history: List[Dict]) -> List[Dict]:
        """分析主要变更"""
        major_changes = []
        
        # 识别重构相关的提交
        refactor_keywords = ['refactor', 'restructure', 'reorganize', 'cleanup', '重构', '优化', '整理']
        
        for commit in commit_history:
            message_lower = commit['message'].lower()
            if any(keyword in message_lower for keyword in refactor_keywords):
                major_changes.append({
                    'type': 'refactor',
                    'date': commit['date'].strftime('%Y-%m-%d'),
                    'author': commit['author'],
                    'description': commit['message'],
                    'commit': commit['commit']
                })
        
        # 识别功能性变更（基于提交消息模式）
        feature_keywords = ['feat', 'add', 'implement', 'feature', '新增', '添加', '实现']
        
        for commit in commit_history:
            message_lower = commit['message'].lower()
            if any(keyword in message_lower for keyword in feature_keywords):
                major_changes.append({
                    'type': 'feature',
                    'date': commit['date'].strftime('%Y-%m-%d'),
                    'author': commit['author'],
                    'description': commit['message'],
                    'commit': commit['commit']
                })
        
        return sorted(major_changes, key=lambda x: x['date'], reverse=True)
    
    def _get_file_size_evolution(self, file_path: str) -> List[Tuple[datetime, int]]:
        """获取文件大小演进"""
        # 这里简化实现，实际项目中可以通过git log --stat获取更详细信息
        try:
            if Path(self.project_root / file_path).exists():
                current_size = Path(self.project_root / file_path).stat().st_size
                return [(datetime.now(), current_size)]
        except:
            pass
        return []
    
    def _get_file_authors(self, file_path: str) -> List[str]:
        """获取文件的所有贡献者"""
        try:
            result = subprocess.run([
                'git', 'log', '--format=%an', '--', file_path
            ], capture_output=True, text=True, cwd=self.project_root)
            
            authors = list(set(result.stdout.strip().split('\n')))
            return [author for author in authors if author]
        except:
            return []
    
    def _infer_design_intent(self, creation_info: Dict, commit_history: List[Dict]) -> str:
        """推断设计意图"""
        message = creation_info['message'].lower()
        
        if 'temp' in message or 'temporary' in message or '临时' in message:
            return "临时解决方案"
        elif 'fix' in message or 'bug' in message or '修复' in message:
            return "问题修复"
        elif 'refactor' in message or '重构' in message:
            return "代码重构"
        elif 'feat' in message or 'add' in message or '新增' in message:
            return "功能实现"
        else:
            return "标准业务功能"
    
    def _infer_current_purpose(self, recent_commits: List[Dict]) -> str:
        """推断当前用途"""
        if not recent_commits:
            return "维护状态"
        
        recent_messages = [commit['message'].lower() for commit in recent_commits]
        
        if any('deprecat' in msg or '废弃' in msg for msg in recent_messages):
            return "计划废弃"
        elif any('refactor' in msg or '重构' in msg for msg in recent_messages):
            return "重构中"
        elif any('fix' in msg or '修复' in msg for msg in recent_messages):
            return "问题修复"
        else:
            return "正常维护"
    
    def _get_module_creation_period(self, module_path: str) -> str:
        """获取模块创建时期"""
        try:
            result = subprocess.run([
                'git', 'log', '--reverse', '--format=%ad', '--date=short', module_path
            ], capture_output=True, text=True, cwd=self.project_root)
            
            if result.stdout.strip():
                first_date = result.stdout.strip().split('\n')[0]
                return first_date
        except:
            pass
        return "未知"
    
    def _identify_key_milestones(self, module_path: str) -> List[Dict]:
        """识别关键里程碑"""
        milestones = []
        
        # 查找重要的提交模式
        milestone_patterns = [
            (r'initial|init|创建|初始', '模块创建'),
            (r'major.*refactor|大规模重构', '大规模重构'),
            (r'release|发布|上线', '版本发布'),
            (r'deprecat|废弃', '标记废弃'),
            (r'migrate|迁移', '功能迁移')
        ]
        
        try:
            result = subprocess.run([
                'git', 'log', '--format=%ad|%s', '--date=short', module_path
            ], capture_output=True, text=True, cwd=self.project_root)
            
            for line in result.stdout.strip().split('\n'):
                if '|' in line:
                    date, message = line.split('|', 1)
                    for pattern, milestone_type in milestone_patterns:
                        if re.search(pattern, message.lower()):
                            milestones.append({
                                'date': date,
                                'type': milestone_type,
                                'description': message
                            })
                            break
        except:
            pass
        
        return sorted(milestones, key=lambda x: x['date'])
    
    def _analyze_evolution_phases(self, module_path: str, milestones: List[Dict]) -> List[Dict]:
        """分析演化阶段"""
        phases = [
            {
                'phase_name': '创建期',
                'period': '初期',
                'characteristics': '快速功能实现，架构简单',
                'status': 'completed'
            },
            {
                'phase_name': '成长期', 
                'period': '发展期',
                'characteristics': '功能扩展，复杂度增加',
                'status': 'completed'
            },
            {
                'phase_name': '成熟期',
                'period': '稳定期', 
                'characteristics': '功能稳定，优化重构',
                'status': 'current'
            }
        ]
        
        # 基于里程碑调整阶段状态
        deprecation_found = any('废弃' in m['description'] for m in milestones)
        if deprecation_found:
            phases.append({
                'phase_name': '衰退期',
                'period': '废弃期',
                'characteristics': '计划废弃，寻找替代方案',
                'status': 'problematic',
                'issues': '存在废弃标记，需要迁移计划'
            })
        
        return phases
    
    def _identify_debt_accumulation(self, module_path: str) -> List[Dict]:
        """识别债务积累点"""
        debt_points = []
        
        # 查找可能产生债务的提交模式
        debt_patterns = [
            (r'temp|temporary|hack|quick.*fix', '临时方案'),
            (r'todo|fixme|hack', '待办事项'),
            (r'duplicate|copy', '代码重复'),
            (r'workaround|bypass', '临时绕过')
        ]
        
        try:
            result = subprocess.run([
                'git', 'log', '--format=%ad|%an|%s', '--date=short', module_path
            ], capture_output=True, text=True, cwd=self.project_root)
            
            for line in result.stdout.strip().split('\n'):
                if '|' in line:
                    parts = line.split('|', 2)
                    if len(parts) >= 3:
                        date, author, message = parts
                        for pattern, debt_type in debt_patterns:
                            if re.search(pattern, message.lower()):
                                debt_points.append({
                                    'date': date,
                                    'author': author,
                                    'type': debt_type,
                                    'description': message
                                })
                                break
        except:
            pass
        
        return sorted(debt_points, key=lambda x: x['date'], reverse=True)
    
    def _get_refactor_history(self, module_path: str) -> List[Dict]:
        """获取重构历史"""
        refactor_history = []
        
        try:
            result = subprocess.run([
                'git', 'log', '--format=%ad|%an|%s', '--date=short', '--grep=refactor', module_path
            ], capture_output=True, text=True, cwd=self.project_root)
            
            for line in result.stdout.strip().split('\n'):
                if '|' in line:
                    parts = line.split('|', 2)
                    if len(parts) >= 3:
                        date, author, message = parts
                        refactor_history.append({
                            'date': date,
                            'author': author,
                            'description': message
                        })
        except:
            pass
        
        return refactor_history
    
    def _find_duplicate_implementations(self, module_path: str) -> List[Dict]:
        """查找重复实现（简化版）"""
        # 这里可以集成更复杂的代码相似度检测工具
        return []
    
    def _find_deprecated_patterns(self, module_path: str) -> List[str]:
        """查找废弃模式"""
        deprecated_files = []
        
        # 查找包含deprecation标记的文件
        try:
            for py_file in Path(module_path).rglob("*.py"):
                with open(py_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if 'deprecated' in content.lower() or '@deprecated' in content:
                        deprecated_files.append(str(py_file))
        except:
            pass
        
        return deprecated_files
    
    def _find_temporary_solutions(self, module_path: str) -> List[str]:
        """查找临时解决方案"""
        temp_files = []
        
        try:
            for py_file in Path(module_path).rglob("*.py"):
                if 'temp' in py_file.name or 'tmp' in py_file.name:
                    temp_files.append(str(py_file))
        except:
            pass
        
        return temp_files
    
    def _assess_debt_priority(self, debt_type: str, debt_items: List[Dict]) -> str:
        """评估债务优先级"""
        priority_map = {
            "duplicate_implementations": "High",
            "deprecated_patterns": "Medium", 
            "abandoned_features": "Low",
            "inconsistent_interfaces": "High",
            "temporary_solutions": "Medium"
        }
        return priority_map.get(debt_type, "Low")
    
    def _estimate_cleanup_effort(self, debt_items: List[Dict]) -> str:
        """估算清理工作量"""
        item_count = len(debt_items)
        if item_count <= 2:
            return "1-2小时"
        elif item_count <= 5:
            return "4-6小时"
        else:
            return "1-2天"


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Git历史演进分析器")
    parser.add_argument('--module', required=True, help='模块路径')
    parser.add_argument('--output', default='reports', help='输出目录')
    
    args = parser.parse_args()
    
    analyzer = GitHistoryAnalyzer()
    
    # 生成D1分析报告
    report = analyzer.export_d1_analysis_report(args.module)
    
    # 保存报告
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    module_name = Path(args.module).name
    report_file = output_dir / f"{module_name}_D1_analysis.md"
    
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"📊 D1分析报告已生成: {report_file}")

if __name__ == "__main__":
    main()