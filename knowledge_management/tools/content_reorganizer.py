#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
知识库内容重新整理工具
当规则变化或不符合要求时，自动重新整理原有内容
"""

import asyncio
import json
import logging
import re
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import shutil

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ContentRule:
    """内容规则定义"""
    name: str
    description: str
    pattern: str = ""
    required_fields: List[str] = field(default_factory=list)
    forbidden_patterns: List[str] = field(default_factory=list)
    auto_fix: bool = True
    severity: str = "warning"  # error, warning, info
    
@dataclass
class ReorganizationTask:
    """重新整理任务"""
    file_path: Path
    issues: List[str]
    suggested_fixes: List[str]
    rule_violations: List[str]
    confidence: float
    auto_fixable: bool

class ContentRuleEngine:
    """内容规则引擎"""
    
    def __init__(self, rules_config_path: str = None):
        self.rules = self._load_rules(rules_config_path)
        self.templates = self._load_templates()
        
    def _load_rules(self, config_path: str = None) -> List[ContentRule]:
        """加载内容规则"""
        if config_path and Path(config_path).exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                return [ContentRule(**rule) for rule in config.get('rules', [])]
        
        # 默认规则
        return [
            ContentRule(
                name="必需标题",
                description="每个文档必须有明确的标题",
                pattern=r"^#\s+.+",
                severity="error"
            ),
            ContentRule(
                name="标签规范",
                description="必须至少包含一个分类标签",
                pattern=r"#(技术|学习|项目|量化|工具|个人)",
                severity="warning"
            ),
            ContentRule(
                name="元数据完整性",
                description="必须包含创建时间和更新时间",
                required_fields=["created", "updated"],
                severity="warning"
            ),
            ContentRule(
                name="链接有效性",
                description="禁止使用空链接或无效链接",
                forbidden_patterns=[r"\[\[\]\]", r"\[.*\]\(\s*\)"],
                severity="error"
            ),
            ContentRule(
                name="内容结构",
                description="必须有核心内容部分",
                pattern=r"##\s+(核心内容|主要内容|内容|Content)",
                severity="warning"
            )
        ]
    
    def _load_templates(self) -> Dict[str, str]:
        """加载标准模板"""
        template_dir = Path("E:/AI/knowledge_management/templates")
        templates = {}
        
        for template_file in template_dir.glob("*.md"):
            try:
                with open(template_file, 'r', encoding='utf-8') as f:
                    templates[template_file.stem] = f.read()
            except Exception as e:
                logger.error(f"模板加载失败 {template_file}: {e}")
        
        return templates
    
    def validate_content(self, content: str, file_path: Path) -> Tuple[List[str], List[str]]:
        """验证内容是否符合规则"""
        violations = []
        suggestions = []
        
        for rule in self.rules:
            if rule.pattern:
                if not re.search(rule.pattern, content, re.MULTILINE):
                    violations.append(f"{rule.name}: {rule.description}")
                    if rule.auto_fix:
                        suggestions.append(self._generate_fix_suggestion(rule, content))
            
            if rule.forbidden_patterns:
                for pattern in rule.forbidden_patterns:
                    if re.search(pattern, content):
                        violations.append(f"{rule.name}: 发现禁止模式 {pattern}")
            
            if rule.required_fields:
                violations.extend(self._check_required_fields(rule, content, file_path))
        
        return violations, suggestions
    
    def _check_required_fields(self, rule: ContentRule, content: str, file_path: Path) -> List[str]:
        """检查必需字段"""
        violations = []
        
        # 检查YAML frontmatter
        yaml_match = re.search(r'^---\s*\n(.*?)\n---', content, re.MULTILINE | re.DOTALL)
        if yaml_match:
            try:
                frontmatter = yaml.safe_load(yaml_match.group(1))
                if isinstance(frontmatter, dict):
                    for field in rule.required_fields:
                        if field not in frontmatter:
                            violations.append(f"缺少必需字段: {field}")
            except:
                violations.append("YAML frontmatter格式错误")
        else:
            violations.append("缺少YAML frontmatter")
        
        return violations
    
    def _generate_fix_suggestion(self, rule: ContentRule, content: str) -> str:
        """生成修复建议"""
        if rule.name == "必需标题" and not re.search(r"^#\s+", content, re.MULTILINE):
            return "在文档开头添加标题: # 文档标题"
        elif rule.name == "标签规范":
            return "添加分类标签: #技术 #学习 #项目 #量化 #工具 #个人"
        elif rule.name == "内容结构":
            return "添加内容结构: ## 核心内容"
        else:
            return f"修复 {rule.name} 相关问题"

class ContentReorganizer:
    """内容重新整理器"""
    
    def __init__(self, knowledge_base_path: str, backup_enabled: bool = True):
        self.knowledge_base_path = Path(knowledge_base_path)
        self.backup_enabled = backup_enabled
        self.rule_engine = ContentRuleEngine()
        self.reorganization_log = []
        
        # 创建必要目录
        self.backup_dir = self.knowledge_base_path / "backups"
        self.reports_dir = self.knowledge_base_path / "reports"
        self.backup_dir.mkdir(exist_ok=True)
        self.reports_dir.mkdir(exist_ok=True)
        
    async def analyze_all_content(self) -> List[ReorganizationTask]:
        """分析所有内容，生成重新整理任务"""
        tasks = []
        md_files = list(self.knowledge_base_path.rglob("*.md"))
        
        logger.info(f"开始分析 {len(md_files)} 个文件...")
        
        for file_path in md_files:
            if self._should_skip_file(file_path):
                continue
                
            try:
                task = await self._analyze_file(file_path)
                if task.issues:  # 只有有问题的文件才加入任务列表
                    tasks.append(task)
            except Exception as e:
                logger.error(f"分析文件失败 {file_path}: {e}")
        
        logger.info(f"分析完成，发现 {len(tasks)} 个需要整理的文件")
        return tasks
    
    async def _analyze_file(self, file_path: Path) -> ReorganizationTask:
        """分析单个文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            logger.error(f"读取文件失败 {file_path}: {e}")
            return ReorganizationTask(
                file_path=file_path,
                issues=[f"文件读取失败: {e}"],
                suggested_fixes=[],
                rule_violations=[],
                confidence=0.0,
                auto_fixable=False
            )
        
        # 使用规则引擎验证
        violations, suggestions = self.rule_engine.validate_content(content, file_path)
        
        # 检查其他问题
        additional_issues = self._check_content_quality(content, file_path)
        
        all_issues = violations + additional_issues
        auto_fixable = len(suggestions) > 0 and len(violations) <= 3
        confidence = self._calculate_confidence(content, all_issues)
        
        return ReorganizationTask(
            file_path=file_path,
            issues=all_issues,
            suggested_fixes=suggestions,
            rule_violations=violations,
            confidence=confidence,
            auto_fixable=auto_fixable
        )
    
    def _check_content_quality(self, content: str, file_path: Path) -> List[str]:
        """检查内容质量"""
        issues = []
        
        # 1. 检查内容长度
        if len(content.strip()) < 50:
            issues.append("内容过短，可能缺少实质内容")
        
        # 2. 检查重复标题
        titles = re.findall(r'^#+\s+(.+)$', content, re.MULTILINE)
        if len(titles) != len(set(titles)):
            issues.append("存在重复标题")
        
        # 3. 检查链接有效性
        broken_links = re.findall(r'\[\[([^\]]*)\]\]', content)
        for link in broken_links:
            if not link.strip():
                issues.append("存在空链接")
        
        # 4. 检查代码块完整性
        code_blocks = re.findall(r'```', content)
        if len(code_blocks) % 2 != 0:
            issues.append("代码块标记不匹配")
        
        # 5. 检查元数据格式
        if content.startswith('---'):
            yaml_end = content.find('---', 3)
            if yaml_end == -1:
                issues.append("YAML frontmatter格式错误")
        
        return issues
    
    def _calculate_confidence(self, content: str, issues: List[str]) -> float:
        """计算修复信心度"""
        base_confidence = 1.0
        
        # 根据问题数量降低信心度
        confidence_penalty = min(len(issues) * 0.1, 0.7)
        base_confidence -= confidence_penalty
        
        # 根据内容复杂度调整
        if len(content) > 5000:
            base_confidence -= 0.1  # 复杂内容降低信心度
        
        # 根据特殊内容类型调整
        if '```' in content:  # 包含代码
            base_confidence -= 0.05
        
        if re.search(r'\$.*\$', content):  # 包含数学公式
            base_confidence -= 0.05
        
        return max(0.1, base_confidence)
    
    def _should_skip_file(self, file_path: Path) -> bool:
        """判断是否应该跳过文件"""
        skip_patterns = [
            '.git',
            'node_modules',
            '.logseq',
            'backups',
            'reports'
        ]
        
        path_str = str(file_path)
        return any(pattern in path_str for pattern in skip_patterns)
    
    async def execute_reorganization(self, tasks: List[ReorganizationTask], 
                                   auto_fix: bool = False, 
                                   interactive: bool = True) -> Dict[str, Any]:
        """执行重新整理"""
        
        if self.backup_enabled:
            await self._create_backup()
        
        results = {
            'total_tasks': len(tasks),
            'auto_fixed': 0,
            'manually_fixed': 0,
            'failed': 0,
            'skipped': 0,
            'detailed_log': []
        }
        
        for i, task in enumerate(tasks, 1):
            logger.info(f"处理任务 {i}/{len(tasks)}: {task.file_path.name}")
            
            if task.auto_fixable and auto_fix:
                success = await self._auto_fix_content(task)
                if success:
                    results['auto_fixed'] += 1
                    results['detailed_log'].append({
                        'file': str(task.file_path),
                        'action': 'auto_fixed',
                        'issues_fixed': len(task.issues)
                    })
                else:
                    results['failed'] += 1
            elif interactive:
                action = await self._prompt_user_action(task)
                if action == 'fix':
                    success = await self._manual_fix_content(task)
                    results['manually_fixed' if success else 'failed'] += 1
                elif action == 'skip':
                    results['skipped'] += 1
            else:
                # 记录但不修复
                results['detailed_log'].append({
                    'file': str(task.file_path),
                    'action': 'reported',
                    'issues': task.issues,
                    'suggestions': task.suggested_fixes
                })
                results['skipped'] += 1
        
        # 生成整理报告
        await self._generate_reorganization_report(results, tasks)
        
        return results
    
    async def _create_backup(self):
        """创建备份"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = self.backup_dir / f"before_reorganization_{timestamp}"
        
        try:
            # 备份所有Markdown文件
            backup_path.mkdir(exist_ok=True)
            
            for md_file in self.knowledge_base_path.rglob("*.md"):
                if self._should_skip_file(md_file):
                    continue
                    
                relative_path = md_file.relative_to(self.knowledge_base_path)
                backup_file = backup_path / relative_path
                backup_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(md_file, backup_file)
            
            logger.info(f"备份创建完成: {backup_path}")
            
        except Exception as e:
            logger.error(f"备份创建失败: {e}")
    
    async def _auto_fix_content(self, task: ReorganizationTask) -> bool:
        """自动修复内容"""
        try:
            with open(task.file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 应用自动修复
            fixed_content = await self._apply_auto_fixes(content, task)
            
            # 写入修复后的内容
            with open(task.file_path, 'w', encoding='utf-8') as f:
                f.write(fixed_content)
            
            logger.info(f"自动修复完成: {task.file_path}")
            return True
            
        except Exception as e:
            logger.error(f"自动修复失败 {task.file_path}: {e}")
            return False
    
    async def _apply_auto_fixes(self, content: str, task: ReorganizationTask) -> str:
        """应用自动修复规则"""
        fixed_content = content
        
        # 1. 添加缺少的标题
        if "必需标题" in str(task.rule_violations) and not re.search(r"^#\s+", content, re.MULTILINE):
            title = task.file_path.stem.replace('_', ' ').replace('-', ' ').title()
            if not content.startswith('---'):
                fixed_content = f"# {title}\n\n{fixed_content}"
            else:
                # 在YAML frontmatter后添加标题
                yaml_end = content.find('---', 3)
                if yaml_end != -1:
                    insert_pos = content.find('\n', yaml_end + 3) + 1
                    fixed_content = content[:insert_pos] + f"\n# {title}\n\n" + content[insert_pos:]
        
        # 2. 添加/修复YAML frontmatter
        if not content.startswith('---'):
            now = datetime.now().strftime("%Y-%m-%d")
            title = task.file_path.stem.replace('_', ' ').replace('-', ' ').title()
            
            frontmatter = f"""---
title: {title}
created: {now}
updated: {now}
tags: []
type: knowledge
---

"""
            fixed_content = frontmatter + fixed_content
        
        # 3. 添加基本内容结构
        if "内容结构" in str(task.rule_violations):
            if "## 核心内容" not in fixed_content:
                # 在标题后添加内容结构
                lines = fixed_content.split('\n')
                insert_index = 0
                for i, line in enumerate(lines):
                    if line.startswith('# '):
                        insert_index = i + 1
                        break
                
                structure = [
                    "",
                    "## 核心内容",
                    "",
                    "## 相关链接",
                    "",
                    "## 标签",
                    ""
                ]
                
                for j, struct_line in enumerate(structure):
                    lines.insert(insert_index + j, struct_line)
                
                fixed_content = '\n'.join(lines)
        
        # 4. 清理空链接
        fixed_content = re.sub(r'\[\[\]\]', '', fixed_content)
        fixed_content = re.sub(r'\[.*?\]\(\s*\)', '', fixed_content)
        
        return fixed_content
    
    async def _prompt_user_action(self, task: ReorganizationTask) -> str:
        """提示用户选择操作"""
        print(f"\n文件: {task.file_path}")
        print(f"问题数量: {len(task.issues)}")
        print("主要问题:")
        for issue in task.issues[:3]:
            print(f"  - {issue}")
        
        if len(task.issues) > 3:
            print(f"  ... 还有 {len(task.issues) - 3} 个问题")
        
        print("\n建议修复:")
        for suggestion in task.suggested_fixes[:2]:
            print(f"  - {suggestion}")
        
        print(f"\n修复信心度: {task.confidence:.2%}")
        
        while True:
            action = input("选择操作 [f]ix/[s]kip/[v]iew: ").lower().strip()
            if action in ['f', 'fix']:
                return 'fix'
            elif action in ['s', 'skip']:
                return 'skip'
            elif action in ['v', 'view']:
                await self._view_file_content(task.file_path)
            else:
                print("无效选择，请输入 f, s 或 v")
    
    async def _view_file_content(self, file_path: Path):
        """查看文件内容"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            print(f"\n--- {file_path} 内容预览 ---")
            print(content[:500])
            if len(content) > 500:
                print("...")
            print("--- 内容预览结束 ---\n")
        except Exception as e:
            print(f"无法读取文件: {e}")
    
    async def _manual_fix_content(self, task: ReorganizationTask) -> bool:
        """手动修复内容（引导用户）"""
        print(f"\n手动修复指导 - {task.file_path}")
        print("请根据以下建议修复文件:")
        
        for i, suggestion in enumerate(task.suggested_fixes, 1):
            print(f"{i}. {suggestion}")
        
        input("修复完成后按回车继续...")
        
        # 重新验证修复结果
        try:
            with open(task.file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            violations, _ = self.rule_engine.validate_content(content, task.file_path)
            if len(violations) < len(task.rule_violations):
                print("✅ 检测到改进！")
                return True
            else:
                print("⚠️  问题仍然存在，但已记录")
                return False
                
        except Exception as e:
            logger.error(f"验证失败: {e}")
            return False
    
    async def _generate_reorganization_report(self, results: Dict[str, Any], 
                                            tasks: List[ReorganizationTask]):
        """生成重新整理报告"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        report_path = self.reports_dir / f"reorganization_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        
        report_content = f"""# 知识库内容重新整理报告

**生成时间**: {timestamp}
**处理文件总数**: {results['total_tasks']}

## 📊 处理结果统计

- ✅ **自动修复**: {results['auto_fixed']} 个文件
- 🔧 **手动修复**: {results['manually_fixed']} 个文件  
- ❌ **修复失败**: {results['failed']} 个文件
- ⏭️ **跳过处理**: {results['skipped']} 个文件

## 📋 详细处理日志

| 文件 | 操作 | 问题数量 | 状态 |
|------|------|----------|------|
"""
        
        for task in tasks:
            status = "✅" if task.confidence > 0.8 else "⚠️" if task.confidence > 0.5 else "❌"
            report_content += f"| `{task.file_path.name}` | {'自动修复' if task.auto_fixable else '手动处理'} | {len(task.issues)} | {status} |\n"
        
        report_content += f"""

## 🔧 常见问题类型

"""
        
        # 统计问题类型
        all_issues = []
        for task in tasks:
            all_issues.extend(task.issues)
        
        issue_counts = {}
        for issue in all_issues:
            issue_type = issue.split(':')[0] if ':' in issue else issue
            issue_counts[issue_type] = issue_counts.get(issue_type, 0) + 1
        
        for issue_type, count in sorted(issue_counts.items(), key=lambda x: x[1], reverse=True):
            report_content += f"- **{issue_type}**: {count} 次\n"
        
        report_content += f"""

## 💡 建议

1. **定期执行内容整理**: 建议每周执行一次内容质量检查
2. **使用标准模板**: 新建文档时使用预定义模板可避免大部分问题
3. **启用自动修复**: 对于简单问题，建议启用自动修复功能
4. **完善内容规则**: 根据实际需求调整和完善内容验证规则

## 📈 质量改进建议

- 提高内容标准化程度
- 加强标签分类管理  
- 完善链接关系维护
- 增加内容质量检查点

---
*本报告由知识库内容重新整理工具自动生成*
"""
        
        try:
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(report_content)
            logger.info(f"整理报告已生成: {report_path}")
        except Exception as e:
            logger.error(f"报告生成失败: {e}")

# CLI接口
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="知识库内容重新整理工具")
    parser.add_argument("--path", default="E:/AI/knowledge_management", help="知识库路径")
    parser.add_argument("--auto-fix", action="store_true", help="启用自动修复")
    parser.add_argument("--interactive", action="store_true", help="交互式模式")
    parser.add_argument("--report-only", action="store_true", help="仅生成报告，不修复")
    
    args = parser.parse_args()
    
    async def main():
        reorganizer = ContentReorganizer(args.path)
        
        # 分析所有内容
        tasks = await reorganizer.analyze_all_content()
        
        if not tasks:
            print("✅ 所有内容都符合规范！")
            return
        
        print(f"发现 {len(tasks)} 个文件需要整理")
        
        # 执行整理
        if not args.report_only:
            results = await reorganizer.execute_reorganization(
                tasks, 
                auto_fix=args.auto_fix,
                interactive=args.interactive
            )
            
            print("\n📊 整理完成!")
            print(f"自动修复: {results['auto_fixed']} 个")
            print(f"手动修复: {results['manually_fixed']} 个")  
            print(f"失败: {results['failed']} 个")
            print(f"跳过: {results['skipped']} 个")
        else:
            print("生成报告模式，不执行修复...")
            results = {'total_tasks': len(tasks), 'auto_fixed': 0, 'manually_fixed': 0, 'failed': 0, 'skipped': len(tasks)}
            await reorganizer._generate_reorganization_report(results, tasks)
    
    asyncio.run(main())