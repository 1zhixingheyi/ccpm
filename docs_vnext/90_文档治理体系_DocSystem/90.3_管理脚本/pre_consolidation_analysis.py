#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
整理前风险分析器 - Phase 0: 遗漏风险预评估

功能:
1. 分析文档依赖关系，避免删除后引用断裂
2. 识别历史决策文档，防止重要信息遗失
3. 评估文档价值等级，制定保存策略
4. 生成风险评估报告和处理建议

使用:
  python scripts/pre_consolidation_analysis.py
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Dict, List, Any, Set, Optional
from collections import defaultdict
import hashlib
from datetime import datetime

ROOT = Path(__file__).resolve().parents[4]  # 回到项目根目录
OUTPUT_DIR = ROOT / "docs" / "dedup" / "risk_analysis"


class ConsolidationRiskAnalyzer:
    """整理前风险分析器"""
    
    def __init__(self):
        self.root = ROOT
        self.output_dir = OUTPUT_DIR
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 高风险关键词
        self.high_risk_keywords = [
            # 英文关键词
            'ADR', 'ARCHITECTURE', 'DECISION', 'CRITICAL', 
            'CHANGELOG', 'MIGRATION', 'BREAKING', 'IMPORTANT',
            'DEPRECATED', 'LEGACY', 'HISTORICAL', 'RATIONALE',
            # 中文关键词
            '重要', '核心', '关键', '决策', '架构', '设计原因',
            '历史', '迁移', '变更', '废弃', '遗留', '说明',
            '会议', '讨论', '决定', '方案', '评审'
        ]
        
        # 代码引用模式
        self.code_ref_patterns = [
            r'["\']([^"\']*\.md)["\']',  # 字符串中的.md文件
            r'Path\(["\']([^"\']*)["\']',  # Path()中的路径
            r'read_text\(["\']([^"\']*)["\']',  # read_text()中的路径
            r'open\(["\']([^"\']*\.md)["\']',  # open()中的.md文件
        ]
        
    def analyze_dependencies(self) -> Dict[str, Any]:
        """分析文档依赖关系"""
        print("🔍 分析文档依赖关系...")
        
        dependencies = {
            'code_references': self._find_code_references(),
            'config_references': self._find_config_references(),
            'document_references': self._find_document_references(),
            'external_references': self._find_external_references(),
            'high_risk_files': []
        }
        
        # 识别高风险文件
        all_refs = set()
        for ref_type, refs in dependencies.items():
            if ref_type != 'high_risk_files':
                all_refs.update(refs.keys() if isinstance(refs, dict) else refs)
        
        dependencies['high_risk_files'] = list(all_refs)
        
        print(f"  - 代码引用: {len(dependencies['code_references'])}个文件")
        print(f"  - 配置引用: {len(dependencies['config_references'])}个文件") 
        print(f"  - 文档引用: {len(dependencies['document_references'])}个文件")
        print(f"  - 外部引用: {len(dependencies['external_references'])}个文件")
        print(f"  - 高风险文件: {len(dependencies['high_risk_files'])}个")
        
        return dependencies
    
    def _find_code_references(self) -> Dict[str, List[str]]:
        """查找代码中的文档引用"""
        references = defaultdict(list)
        
        # 扫描所有Python文件
        python_files = list(self.root.rglob("*.py"))
        
        for py_file in python_files:
            try:
                content = py_file.read_text(encoding='utf-8')
                
                for pattern in self.code_ref_patterns:
                    matches = re.findall(pattern, content)
                    for match in matches:
                        if match.endswith('.md') or '/docs/' in match:
                            # 尝试解析为绝对路径
                            if match.startswith('/') or ':' in match:
                                doc_path = match
                            else:
                                # 相对路径解析
                                resolved = (py_file.parent / match).resolve()
                                try:
                                    doc_path = str(resolved.relative_to(self.root))
                                except ValueError:
                                    doc_path = match
                            
                            references[doc_path].append(str(py_file.relative_to(self.root)))
            
            except Exception as e:
                print(f"  ⚠️  读取失败 {py_file}: {e}")
        
        return dict(references)
    
    def _find_config_references(self) -> Dict[str, List[str]]:
        """查找配置文件中的文档引用"""
        references = defaultdict(list)
        
        # 扫描配置文件
        config_patterns = ["*.yaml", "*.yml", "*.json", "*.toml", "*.ini"]
        config_files = []
        for pattern in config_patterns:
            config_files.extend(self.root.rglob(pattern))
        
        for config_file in config_files:
            try:
                content = config_file.read_text(encoding='utf-8')
                
                # 查找文档路径引用
                doc_refs = re.findall(r'["\']?([^"\']*\.md)["\']?', content)
                for doc_ref in doc_refs:
                    if doc_ref and ('docs/' in doc_ref or doc_ref.startswith('.')):
                        references[doc_ref].append(str(config_file.relative_to(self.root)))
                        
            except Exception as e:
                print(f"  ⚠️  读取配置失败 {config_file}: {e}")
        
        return dict(references)
    
    def _find_document_references(self) -> Dict[str, List[str]]:
        """查找文档间的相互引用"""
        references = defaultdict(list)
        
        # 扫描所有Markdown文件
        md_files = list(self.root.rglob("*.md"))
        
        for md_file in md_files:
            try:
                content = md_file.read_text(encoding='utf-8')
                
                # Markdown链接模式
                md_links = re.findall(r'\[([^\]]*)\]\(([^)]+)\)', content)
                
                for link_text, link_url in md_links:
                    if link_url.endswith('.md') or '/docs/' in link_url:
                        # 解析相对路径
                        if not link_url.startswith('http'):
                            try:
                                if link_url.startswith('/'):
                                    target_path = link_url[1:]  # 去掉开头的/
                                else:
                                    target_path = str((md_file.parent / link_url).resolve().relative_to(self.root))
                                
                                references[target_path].append(str(md_file.relative_to(self.root)))
                            except Exception:
                                references[link_url].append(str(md_file.relative_to(self.root)))
                        
            except Exception as e:
                print(f"  ⚠️  读取文档失败 {md_file}: {e}")
        
        return dict(references)
    
    def _find_external_references(self) -> Dict[str, List[str]]:
        """查找外部系统引用(CI/CD、脚本等)"""
        references = defaultdict(list)
        
        # 扫描可能包含外部引用的文件
        external_files = []
        external_patterns = [
            "*.yml", "*.yaml",  # GitHub Actions, 配置文件
            "*.sh", "*.bat", "*.ps1",  # 脚本文件
            "Dockerfile", "docker-compose*",  # Docker文件
            "Makefile", "*.mk",  # Makefile
            "*.json"  # package.json等配置
        ]
        
        for pattern in external_patterns:
            external_files.extend(self.root.rglob(pattern))
        
        for ext_file in external_files:
            try:
                content = ext_file.read_text(encoding='utf-8')
                
                # 查找可能的文档路径
                doc_patterns = [
                    r'docs/[^\s\'"]+\.md',  # docs/路径
                    r'["\']([^"\']*docs[^"\']*\.md)["\']',  # 引号包围的docs路径
                    r'README\.md',  # README文件
                    r'CHANGELOG\.md',  # CHANGELOG文件
                ]
                
                for pattern in doc_patterns:
                    matches = re.findall(pattern, content)
                    for match in matches:
                        doc_path = match if isinstance(match, str) else match[0] if match else ""
                        if doc_path:
                            references[doc_path].append(str(ext_file.relative_to(self.root)))
                            
            except Exception as e:
                print(f"  ⚠️  读取外部文件失败 {ext_file}: {e}")
        
        return dict(references)
    
    def analyze_historical_value(self) -> Dict[str, Any]:
        """分析历史价值"""
        print("📚 分析文档历史价值...")
        
        historical_analysis = {
            'git_history': self._analyze_git_history(),
            'decision_records': self._find_decision_records(),
            'architecture_docs': self._find_architecture_docs(),
            'changelog_docs': self._find_changelog_docs(),
            'critical_docs': self._find_critical_docs()
        }
        
        print(f"  - Git活跃文档: {len(historical_analysis['git_history']['frequent_files'])}个")
        print(f"  - 决策记录: {len(historical_analysis['decision_records'])}个")
        print(f"  - 架构文档: {len(historical_analysis['architecture_docs'])}个")
        print(f"  - 变更记录: {len(historical_analysis['changelog_docs'])}个")
        print(f"  - 关键文档: {len(historical_analysis['critical_docs'])}个")
        
        return historical_analysis
    
    def _analyze_git_history(self) -> Dict[str, Any]:
        """分析Git历史"""
        git_analysis = {
            'frequent_files': [],
            'recent_changes': [],
            'critical_commits': []
        }
        
        try:
            # 获取最近90天内修改频繁的文档
            result = subprocess.run([
                'git', 'log', '--since="90 days ago"', '--name-only', 
                '--pretty=format:', '--', '*.md'
            ], capture_output=True, text=True, cwd=self.root)
            
            if result.returncode == 0:
                files = [f for f in result.stdout.split('\n') if f.strip()]
                file_counts = defaultdict(int)
                for f in files:
                    file_counts[f] += 1
                
                # 按修改频次排序
                git_analysis['frequent_files'] = [
                    {'file': f, 'changes': count} 
                    for f, count in sorted(file_counts.items(), key=lambda x: x[1], reverse=True)
                    if count >= 2  # 至少修改2次
                ]
            
            # 获取最近的重要提交
            result = subprocess.run([
                'git', 'log', '--oneline', '--grep=BREAKING\\|CRITICAL\\|IMPORTANT', 
                '-n', '20', '--', '*.md'
            ], capture_output=True, text=True, cwd=self.root)
            
            if result.returncode == 0:
                commits = [line.strip() for line in result.stdout.split('\n') if line.strip()]
                git_analysis['critical_commits'] = commits
                
        except Exception as e:
            print(f"  ⚠️  Git分析失败: {e}")
        
        return git_analysis
    
    def _find_decision_records(self) -> List[Dict[str, str]]:
        """查找决策记录文档"""
        decision_docs = []
        
        md_files = list(self.root.rglob("*.md"))
        decision_indicators = ['ADR', 'decision', 'Decision', 'DECISION', '决策', 'RFC', 'PROPOSAL']
        
        for md_file in md_files:
            try:
                filename = md_file.name
                content = md_file.read_text(encoding='utf-8')
                
                # 检查文件名和内容
                is_decision = any(indicator in filename for indicator in decision_indicators)
                has_decision_content = any(indicator in content for indicator in decision_indicators + ['为什么', '原因', '方案选择'])
                
                if is_decision or has_decision_content:
                    decision_docs.append({
                        'path': str(md_file.relative_to(self.root)),
                        'type': 'filename_match' if is_decision else 'content_match',
                        'indicators': [ind for ind in decision_indicators if ind in (filename + content)]
                    })
                    
            except Exception as e:
                print(f"  ⚠️  分析决策文档失败 {md_file}: {e}")
        
        return decision_docs
    
    def _find_architecture_docs(self) -> List[Dict[str, str]]:
        """查找架构设计文档"""
        arch_docs = []
        
        md_files = list(self.root.rglob("*.md"))
        arch_indicators = ['architecture', 'Architecture', 'ARCHITECTURE', '架构', 'design', 'Design', '设计']
        
        for md_file in md_files:
            try:
                filename = md_file.name
                content = md_file.read_text(encoding='utf-8')[:1000]  # 只检查前1000字符
                
                is_architecture = any(indicator in filename for indicator in arch_indicators)
                has_arch_content = any(indicator in content for indicator in arch_indicators + ['模块', '组件', '层次', '结构'])
                
                if is_architecture or has_arch_content:
                    arch_docs.append({
                        'path': str(md_file.relative_to(self.root)),
                        'type': 'filename_match' if is_architecture else 'content_match',
                        'size': md_file.stat().st_size
                    })
                    
            except Exception as e:
                print(f"  ⚠️  分析架构文档失败 {md_file}: {e}")
        
        return arch_docs
    
    def _find_changelog_docs(self) -> List[Dict[str, str]]:
        """查找变更记录文档"""
        changelog_docs = []
        
        changelog_patterns = ['CHANGELOG*', 'HISTORY*', 'CHANGES*', 'NEWS*', 'RELEASE*']
        
        for pattern in changelog_patterns:
            for changelog_file in self.root.rglob(pattern):
                if changelog_file.suffix.lower() in ['.md', '.txt', '.rst']:
                    changelog_docs.append({
                        'path': str(changelog_file.relative_to(self.root)),
                        'type': 'changelog',
                        'size': changelog_file.stat().st_size,
                        'modified': datetime.fromtimestamp(changelog_file.stat().st_mtime).isoformat()
                    })
        
        return changelog_docs
    
    def _find_critical_docs(self) -> List[Dict[str, str]]:
        """查找关键文档"""
        critical_docs = []
        
        md_files = list(self.root.rglob("*.md"))
        
        for md_file in md_files:
            try:
                filename = md_file.name.upper()
                content = md_file.read_text(encoding='utf-8')
                
                # 计算关键词匹配分数
                score = 0
                matched_keywords = []
                
                for keyword in self.high_risk_keywords:
                    if keyword.upper() in filename:
                        score += 3  # 文件名匹配权重更高
                        matched_keywords.append(keyword)
                    elif keyword in content:
                        score += 1
                        matched_keywords.append(keyword)
                
                # 特殊关键文件
                special_files = ['README', 'INDEX', 'MAIN', 'INTRO', 'OVERVIEW', 'SUMMARY']
                if any(special in filename for special in special_files):
                    score += 2
                    matched_keywords.extend(['SPECIAL_FILE'])
                
                if score >= 3:  # 阈值：至少3分才算关键文档
                    critical_docs.append({
                        'path': str(md_file.relative_to(self.root)),
                        'risk_score': score,
                        'matched_keywords': list(set(matched_keywords)),
                        'size': md_file.stat().st_size,
                        'modified': datetime.fromtimestamp(md_file.stat().st_mtime).isoformat()
                    })
                    
            except Exception as e:
                print(f"  ⚠️  分析关键文档失败 {md_file}: {e}")
        
        # 按风险分数排序
        critical_docs.sort(key=lambda x: x['risk_score'], reverse=True)
        
        return critical_docs
    
    def generate_risk_report(self, dependencies: Dict[str, Any], historical: Dict[str, Any]) -> Dict[str, Any]:
        """生成风险评估报告"""
        print("📊 生成风险评估报告...")
        
        # 合并所有高风险文件
        all_high_risk = set()
        
        # 来自依赖分析的高风险文件
        all_high_risk.update(dependencies.get('high_risk_files', []))
        
        # 来自历史分析的高风险文件
        for doc in historical.get('decision_records', []):
            all_high_risk.add(doc['path'])
        for doc in historical.get('architecture_docs', []):
            all_high_risk.add(doc['path'])
        for doc in historical.get('critical_docs', []):
            all_high_risk.add(doc['path'])
        
        # 生成处理建议
        recommendations = self._generate_recommendations(dependencies, historical)
        
        risk_report = {
            'analysis_timestamp': datetime.now().isoformat(),
            'summary': {
                'total_files_analyzed': len(list(self.root.rglob("*.md"))),
                'high_risk_files_count': len(all_high_risk),
                'files_with_dependencies': len(set().union(*[
                    dependencies.get('code_references', {}).keys(),
                    dependencies.get('config_references', {}).keys(), 
                    dependencies.get('document_references', {}).keys(),
                    dependencies.get('external_references', {}).keys()
                ])),
                'critical_documents': len(historical.get('critical_docs', [])),
                'decision_records': len(historical.get('decision_records', []))
            },
            'high_risk_files': sorted(list(all_high_risk)),
            'dependencies': dependencies,
            'historical_analysis': historical,
            'recommendations': recommendations,
            'next_steps': [
                "审查高风险文件清单，确认保存策略",
                "手工检查依赖关系，更新引用路径", 
                "为关键文档创建备份",
                "执行增强版文档扫描",
                "开始安全整理流程"
            ]
        }
        
        print(f"  📋 分析完成:")
        print(f"     - 总文档数: {risk_report['summary']['total_files_analyzed']}")
        print(f"     - 高风险文档: {risk_report['summary']['high_risk_files_count']}")
        print(f"     - 有依赖文档: {risk_report['summary']['files_with_dependencies']}")
        print(f"     - 关键文档: {risk_report['summary']['critical_documents']}")
        print(f"     - 决策记录: {risk_report['summary']['decision_records']}")
        
        return risk_report
    
    def _generate_recommendations(self, dependencies: Dict[str, Any], historical: Dict[str, Any]) -> Dict[str, List[str]]:
        """生成处理建议"""
        recommendations = {
            'immediate_actions': [],
            'before_consolidation': [],
            'during_consolidation': [],
            'after_consolidation': []
        }
        
        # 立即行动建议
        if dependencies.get('code_references'):
            recommendations['immediate_actions'].append("更新代码中的文档路径引用，指向docs_vnext")
        if dependencies.get('external_references'):
            recommendations['immediate_actions'].append("检查CI/CD脚本和外部系统的文档引用")
        
        # 整理前建议
        if historical.get('critical_docs'):
            recommendations['before_consolidation'].append("为所有关键文档创建完整备份")
        if historical.get('decision_records'):
            recommendations['before_consolidation'].append("确保决策记录信息完整迁移到docs_vnext")
        
        # 整理中建议
        recommendations['during_consolidation'].extend([
            "使用隔离期而非立即删除",
            "维护完整的操作审计日志",
            "定期验证引用关系完整性"
        ])
        
        # 整理后建议
        recommendations['after_consolidation'].extend([
            "持续监控系统功能完整性",
            "收集用户反馈，及时发现遗漏",
            "维护应急回滚机制"
        ])
        
        return recommendations
    
    def save_analysis_results(self, dependencies: Dict[str, Any], historical: Dict[str, Any], risk_report: Dict[str, Any]):
        """保存分析结果"""
        print("💾 保存分析结果...")
        
        # 保存详细分析结果
        with open(self.output_dir / "dependencies_analysis.json", 'w', encoding='utf-8') as f:
            json.dump(dependencies, f, ensure_ascii=False, indent=2)
        
        with open(self.output_dir / "historical_analysis.json", 'w', encoding='utf-8') as f:
            json.dump(historical, f, ensure_ascii=False, indent=2)
        
        with open(self.output_dir / "risk_assessment_report.json", 'w', encoding='utf-8') as f:
            json.dump(risk_report, f, ensure_ascii=False, indent=2)
        
        # 生成人类可读的摘要报告
        self._generate_summary_report(risk_report)
        
        print(f"  📁 分析结果已保存到: {self.output_dir}")
    
    def _generate_summary_report(self, risk_report: Dict[str, Any]):
        """生成摘要报告"""
        summary_md = f"""# 文档整理风险评估报告

> **分析时间**: {risk_report['analysis_timestamp']}

## 📊 整体统计

- **总文档数**: {risk_report['summary']['total_files_analyzed']}
- **高风险文档**: {risk_report['summary']['high_risk_files_count']}
- **有依赖文档**: {risk_report['summary']['files_with_dependencies']}
- **关键文档**: {risk_report['summary']['critical_documents']}
- **决策记录**: {risk_report['summary']['decision_records']}

## ⚠️ 高风险文档清单

以下文档在整理过程中需要特别注意：

"""
        
        for i, file_path in enumerate(risk_report['high_risk_files'][:20], 1):  # 只显示前20个
            summary_md += f"{i}. `{file_path}`\n"
        
        if len(risk_report['high_risk_files']) > 20:
            summary_md += f"\n... 还有 {len(risk_report['high_risk_files']) - 20} 个文件\n"
        
        summary_md += """

## 🚨 处理建议

### 立即行动
"""
        for action in risk_report['recommendations']['immediate_actions']:
            summary_md += f"- {action}\n"
        
        summary_md += "\n### 整理前准备\n"
        for action in risk_report['recommendations']['before_consolidation']:
            summary_md += f"- {action}\n"
        
        summary_md += "\n### 整理过程中\n"
        for action in risk_report['recommendations']['during_consolidation']:
            summary_md += f"- {action}\n"
        
        summary_md += "\n### 整理后验证\n"
        for action in risk_report['recommendations']['after_consolidation']:
            summary_md += f"- {action}\n"
        
        summary_md += f"""

## 📋 后续步骤

{chr(10).join(f"{i}. {step}" for i, step in enumerate(risk_report['next_steps'], 1))}

---

**详细数据文件**:
- `dependencies_analysis.json` - 依赖关系分析
- `historical_analysis.json` - 历史价值分析  
- `risk_assessment_report.json` - 完整风险评估报告
"""
        
        with open(self.output_dir / "RISK_ASSESSMENT_SUMMARY.md", 'w', encoding='utf-8') as f:
            f.write(summary_md)


def main():
    """主函数"""
    print("🚀 开始文档整理前风险预评估...")
    print("=" * 60)
    
    analyzer = ConsolidationRiskAnalyzer()
    
    try:
        # Phase 0.1: 依赖关系分析
        dependencies = analyzer.analyze_dependencies()
        
        # Phase 0.2: 历史价值分析
        historical = analyzer.analyze_historical_value()
        
        # Phase 0.3: 生成风险报告
        risk_report = analyzer.generate_risk_report(dependencies, historical)
        
        # Phase 0.4: 保存结果
        analyzer.save_analysis_results(dependencies, historical, risk_report)
        
        print("=" * 60)
        print("✅ 风险预评估完成!")
        print(f"📊 建议查看摘要报告: {analyzer.output_dir / 'RISK_ASSESSMENT_SUMMARY.md'}")
        print(f"🔍 详细数据目录: {analyzer.output_dir}")
        
        # 输出关键警告
        if risk_report['summary']['high_risk_files_count'] > 0:
            print(f"\n⚠️  发现 {risk_report['summary']['high_risk_files_count']} 个高风险文档，请仔细审查!")
        
        if risk_report['summary']['files_with_dependencies'] > 0:
            print(f"🔗 发现 {risk_report['summary']['files_with_dependencies']} 个文档有依赖关系，整理前需更新引用!")
        
    except Exception as e:
        print(f"❌ 分析失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()