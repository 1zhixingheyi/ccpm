#!/usr/bin/env python3
"""
分批提交分析器
分析Git历史中的分批提交模式，为未来的分批策略提供数据支持
"""

import os
import subprocess
import json
import re
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from collections import defaultdict, Counter

@dataclass
class CommitInfo:
    """提交信息"""
    hash: str
    author: str
    date: datetime
    message: str
    files: List[str]
    insertions: int
    deletions: int
    commit_type: str
    affected_layers: Set[str]
    batch_indicator: Optional[str]

@dataclass
class BatchPattern:
    """分批模式"""
    pattern_name: str
    frequency: int
    avg_files_per_batch: float
    avg_time_between_batches: float
    common_file_types: List[str]
    success_rate: float
    recommended_batch_size: int

class BatchCommitAnalyzer:
    """分批提交分析器"""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root)
        self.layers = ['L_UI', 'L_GATEWAY', 'L_SERVICE', 'L_ADAPTER', 'L_STORAGE']
    
    def analyze_commit_history(self, days: int = 90) -> List[CommitInfo]:
        """分析提交历史"""
        print(f"🔍 分析最近 {days} 天的提交历史...")
        
        since_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
        
        # 获取提交历史
        result = subprocess.run([
            'git', 'log', '--since', since_date,
            '--pretty=format:%H|%an|%ad|%s',
            '--date=iso', '--name-only'
        ], capture_output=True, text=True, cwd=self.project_root)
        
        commits = []
        current_commit = None
        
        for line in result.stdout.strip().split('\n'):
            if '|' in line and len(line.split('|')) == 4:
                # 新提交行
                if current_commit:
                    commits.append(current_commit)
                
                hash_val, author, date_str, message = line.split('|', 3)
                current_commit = CommitInfo(
                    hash=hash_val[:8],
                    author=author,
                    date=datetime.fromisoformat(date_str.replace(' ', 'T')),
                    message=message,
                    files=[],
                    insertions=0,
                    deletions=0,
                    commit_type=self._extract_commit_type(message),
                    affected_layers=set(),
                    batch_indicator=self._extract_batch_indicator(message)
                )
            elif current_commit and line.strip():
                # 文件名行
                current_commit.files.append(line.strip())
                
                # 分析影响的层级
                for layer in self.layers:
                    if layer in line:
                        current_commit.affected_layers.add(layer)
        
        if current_commit:
            commits.append(current_commit)
        
        # 获取每个提交的统计信息
        for commit in commits:
            stats = self._get_commit_stats(commit.hash)
            commit.insertions = stats.get('insertions', 0)
            commit.deletions = stats.get('deletions', 0)
        
        return commits
    
    def identify_batch_patterns(self, commits: List[CommitInfo]) -> List[BatchPattern]:
        """识别分批模式"""
        print("📊 识别分批提交模式...")
        
        patterns = []
        
        # 按提交类型分组
        type_groups = defaultdict(list)
        for commit in commits:
            type_groups[commit.commit_type].append(commit)
        
        # 分析每种提交类型的模式
        for commit_type, type_commits in type_groups.items():
            if len(type_commits) < 3:  # 至少3个提交才能分析模式
                continue
            
            # 计算批次间隔
            batch_intervals = []
            for i in range(1, len(type_commits)):
                interval = (type_commits[i-1].date - type_commits[i].date).total_seconds() / 3600
                batch_intervals.append(interval)
            
            # 分析文件模式
            all_files = [f for commit in type_commits for f in commit.files]
            file_types = [Path(f).suffix for f in all_files if Path(f).suffix]
            
            # 计算成功率（简化：基于提交消息中的关键词）
            success_indicators = ['fix', 'complete', 'done', '完成', '修复', '成功']
            successful_commits = sum(1 for commit in type_commits 
                                   if any(indicator in commit.message.lower() 
                                         for indicator in success_indicators))
            success_rate = successful_commits / len(type_commits) if type_commits else 0
            
            pattern = BatchPattern(
                pattern_name=f"{commit_type}_pattern",
                frequency=len(type_commits),
                avg_files_per_batch=sum(len(c.files) for c in type_commits) / len(type_commits),
                avg_time_between_batches=sum(batch_intervals) / len(batch_intervals) if batch_intervals else 0,
                common_file_types=self._get_top_items(Counter(file_types), 5),
                success_rate=success_rate,
                recommended_batch_size=self._calculate_optimal_batch_size(type_commits)
            )
            patterns.append(pattern)
        
        return sorted(patterns, key=lambda p: p.frequency, reverse=True)
    
    def analyze_layer_correlation(self, commits: List[CommitInfo]) -> Dict[str, Dict]:
        """分析层级相关性"""
        print("🔗 分析层级变更相关性...")
        
        correlation_matrix = defaultdict(lambda: defaultdict(int))
        layer_stats = defaultdict(lambda: {'commits': 0, 'files': 0, 'co_changes': defaultdict(int)})
        
        for commit in commits:
            affected_layers = list(commit.affected_layers)
            
            # 更新单层统计
            for layer in affected_layers:
                layer_stats[layer]['commits'] += 1
                layer_stats[layer]['files'] += len([f for f in commit.files if layer in f])
            
            # 更新层级相关性
            for i, layer1 in enumerate(affected_layers):
                for layer2 in affected_layers[i+1:]:
                    correlation_matrix[layer1][layer2] += 1
                    correlation_matrix[layer2][layer1] += 1
                    layer_stats[layer1]['co_changes'][layer2] += 1
                    layer_stats[layer2]['co_changes'][layer1] += 1
        
        return {
            'correlation_matrix': dict(correlation_matrix),
            'layer_statistics': dict(layer_stats)
        }
    
    def suggest_optimal_batching(self, commits: List[CommitInfo]) -> Dict[str, Any]:
        """建议最优分批策略"""
        print("💡 生成最优分批建议...")
        
        patterns = self.identify_batch_patterns(commits)
        correlation = self.analyze_layer_correlation(commits)
        
        # 基于历史数据生成建议
        suggestions = {
            'batch_size_recommendations': {},
            'timing_recommendations': {},
            'correlation_based_grouping': {},
            'risk_mitigation': []
        }
        
        # 批次大小建议
        for pattern in patterns:
            suggestions['batch_size_recommendations'][pattern.pattern_name] = {
                'optimal_size': pattern.recommended_batch_size,
                'max_safe_size': int(pattern.recommended_batch_size * 1.5),
                'confidence': min(pattern.success_rate * 100, 95)
            }
        
        # 时间间隔建议
        for pattern in patterns:
            if pattern.avg_time_between_batches > 0:
                suggestions['timing_recommendations'][pattern.pattern_name] = {
                    'suggested_interval_hours': max(pattern.avg_time_between_batches, 1),
                    'min_interval_hours': pattern.avg_time_between_batches * 0.5,
                    'max_interval_hours': pattern.avg_time_between_batches * 2
                }
        
        # 基于相关性的分组建议
        layer_stats = correlation['layer_statistics']
        high_correlation_pairs = []
        
        for layer1, stats in layer_stats.items():
            for layer2, co_changes in stats['co_changes'].items():
                if co_changes >= 3:  # 至少3次共同变更
                    correlation_strength = co_changes / max(stats['commits'], 1)
                    if correlation_strength > 0.3:  # 30%以上的共同变更率
                        high_correlation_pairs.append({
                            'layers': [layer1, layer2],
                            'strength': correlation_strength,
                            'co_changes': co_changes
                        })
        
        suggestions['correlation_based_grouping'] = sorted(
            high_correlation_pairs, 
            key=lambda x: x['strength'], 
            reverse=True
        )
        
        # 风险缓解建议
        high_risk_patterns = [p for p in patterns if p.success_rate < 0.7]
        for pattern in high_risk_patterns:
            suggestions['risk_mitigation'].append({
                'pattern': pattern.pattern_name,
                'risk_level': 'high' if pattern.success_rate < 0.5 else 'medium',
                'recommendations': [
                    f"减小批次大小至 {max(1, int(pattern.recommended_batch_size * 0.7))} 个文件",
                    f"增加测试验证步骤",
                    f"考虑分阶段提交策略"
                ]
            })
        
        return suggestions
    
    def generate_correlation_report(self, commits: List[CommitInfo], output_file: str):
        """生成相关性分析报告"""
        print("📋 生成相关性分析报告...")
        
        patterns = self.identify_batch_patterns(commits)
        correlation = self.analyze_layer_correlation(commits)
        suggestions = self.suggest_optimal_batching(commits)
        
        report_lines = []
        report_lines.append("# Git分批提交分析报告")
        report_lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append(f"**分析范围**: 最近 {len(commits)} 个提交")
        report_lines.append("")
        
        # 概要统计
        report_lines.append("## 📊 概要统计")
        commit_types = Counter(c.commit_type for c in commits)
        report_lines.append(f"- **总提交数**: {len(commits)}")
        report_lines.append(f"- **平均每次提交文件数**: {sum(len(c.files) for c in commits) / len(commits):.1f}")
        report_lines.append(f"- **最常见提交类型**: {commit_types.most_common(3)}")
        report_lines.append("")
        
        # 分批模式分析
        report_lines.append("## 📦 分批模式分析")
        for pattern in patterns:
            report_lines.append(f"### {pattern.pattern_name}")
            report_lines.append(f"- **频次**: {pattern.frequency}")
            report_lines.append(f"- **平均批次大小**: {pattern.avg_files_per_batch:.1f} 个文件")
            report_lines.append(f"- **平均间隔**: {pattern.avg_time_between_batches:.1f} 小时")
            report_lines.append(f"- **成功率**: {pattern.success_rate:.1%}")
            report_lines.append(f"- **建议批次大小**: {pattern.recommended_batch_size} 个文件")
            report_lines.append(f"- **常见文件类型**: {', '.join(pattern.common_file_types)}")
            report_lines.append("")
        
        # 层级相关性分析
        report_lines.append("## 🔗 层级相关性分析")
        layer_stats = correlation['layer_statistics']
        for layer, stats in layer_stats.items():
            if stats['commits'] > 0:
                report_lines.append(f"### {layer}")
                report_lines.append(f"- **提交次数**: {stats['commits']}")
                report_lines.append(f"- **涉及文件数**: {stats['files']}")
                
                if stats['co_changes']:
                    top_correlations = sorted(stats['co_changes'].items(), 
                                            key=lambda x: x[1], reverse=True)[:3]
                    report_lines.append("- **强相关层级**:")
                    for related_layer, co_count in top_correlations:
                        correlation_rate = co_count / stats['commits']
                        report_lines.append(f"  - {related_layer}: {co_count}次共同变更 ({correlation_rate:.1%})")
                report_lines.append("")
        
        # 优化建议
        report_lines.append("## 💡 优化建议")
        
        report_lines.append("### 批次大小建议")
        for pattern, recommendation in suggestions['batch_size_recommendations'].items():
            report_lines.append(f"- **{pattern}**: {recommendation['optimal_size']} 个文件 "
                              f"(置信度: {recommendation['confidence']:.0f}%)")
        report_lines.append("")
        
        report_lines.append("### 相关性分组建议")
        for group in suggestions['correlation_based_grouping'][:5]:
            layers = ' + '.join(group['layers'])
            report_lines.append(f"- **{layers}**: 相关性 {group['strength']:.1%} "
                              f"({group['co_changes']}次共同变更)")
        report_lines.append("")
        
        if suggestions['risk_mitigation']:
            report_lines.append("### 风险缓解建议")
            for risk in suggestions['risk_mitigation']:
                report_lines.append(f"- **{risk['pattern']}** ({risk['risk_level']} 风险):")
                for rec in risk['recommendations']:
                    report_lines.append(f"  - {rec}")
            report_lines.append("")
        
        # 保存报告
        report_content = "\n".join(report_lines)
        Path(output_file).parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        print(f"📋 报告已保存: {output_file}")
    
    def _extract_commit_type(self, message: str) -> str:
        """提取提交类型"""
        message_lower = message.lower()
        
        type_patterns = {
            'feat': ['feat', 'feature', 'add', '新增', '添加', '实现'],
            'fix': ['fix', 'bug', 'hotfix', '修复', '修正'],
            'refactor': ['refactor', 'restructure', '重构', '重组'],
            'docs': ['docs', 'doc', 'documentation', '文档'],
            'test': ['test', 'testing', '测试'],
            'config': ['config', 'configure', '配置'],
            'style': ['style', 'format', '格式'],
            'chore': ['chore', 'cleanup', '清理']
        }
        
        for commit_type, keywords in type_patterns.items():
            if any(keyword in message_lower for keyword in keywords):
                return commit_type
        
        return 'other'
    
    def _extract_batch_indicator(self, message: str) -> Optional[str]:
        """提取分批指示符"""
        batch_patterns = [
            r'batch[:\s]*(\w+)',
            r'批次[:\s]*(\w+)',
            r'part[:\s]*(\d+)',
            r'阶段[:\s]*(\w+)'
        ]
        
        for pattern in batch_patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None
    
    def _get_commit_stats(self, commit_hash: str) -> Dict[str, int]:
        """获取提交统计信息"""
        try:
            result = subprocess.run([
                'git', 'show', '--stat', '--format=', commit_hash
            ], capture_output=True, text=True, cwd=self.project_root)
            
            stats = {'insertions': 0, 'deletions': 0}
            
            for line in result.stdout.split('\n'):
                if 'insertion' in line or 'deletion' in line:
                    # 解析类似 "5 files changed, 123 insertions(+), 45 deletions(-)" 的行
                    parts = line.split(', ')
                    for part in parts:
                        if 'insertion' in part:
                            stats['insertions'] = int(re.findall(r'\d+', part)[0])
                        elif 'deletion' in part:
                            stats['deletions'] = int(re.findall(r'\d+', part)[0])
            
            return stats
        except:
            return {'insertions': 0, 'deletions': 0}
    
    def _get_top_items(self, counter: Counter, n: int) -> List[str]:
        """获取前N个最常见的项目"""
        return [item for item, count in counter.most_common(n)]
    
    def _calculate_optimal_batch_size(self, commits: List[CommitInfo]) -> int:
        """计算最优批次大小"""
        file_counts = [len(commit.files) for commit in commits]
        
        if not file_counts:
            return 5
        
        # 使用中位数作为基础，调整到合理范围
        median_size = sorted(file_counts)[len(file_counts) // 2]
        
        # 限制在1-20之间
        return max(1, min(20, median_size))


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="分批提交分析器")
    parser.add_argument('--days', type=int, default=90, help='分析天数')
    parser.add_argument('--output', default='scripts/git_modular_tools/reports', help='输出目录')
    
    args = parser.parse_args()
    
    analyzer = BatchCommitAnalyzer()
    
    # 分析提交历史
    commits = analyzer.analyze_commit_history(args.days)
    
    if not commits:
        print("❌ 未找到提交记录")
        return
    
    # 生成报告
    output_file = Path(args.output) / f"batch_analysis_{datetime.now().strftime('%Y%m%d_%H%M')}.md"
    analyzer.generate_correlation_report(commits, output_file)
    
    print(f"✅ 分析完成！分析了 {len(commits)} 个提交")


if __name__ == "__main__":
    main()