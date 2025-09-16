#!/usr/bin/env python3
"""
docs_vnext目录编号一致性修正工具

基于现代化文档结构最佳实践，批量修正目录编号不一致问题。
"""

import os
import sys
import yaml
from pathlib import Path
from typing import Dict, List, Tuple

class DirectoryNumberingFixer:
    """目录编号修正工具"""
    
    def __init__(self, docs_path: str = "docs_vnext"):
        self.docs_path = Path(docs_path)
        self.dry_run = True
        self.fixes = []
        
    def analyze_numbering_issues(self) -> List[Dict]:
        """分析所有编号不一致问题"""
        issues = []
        
        for parent_dir in self.docs_path.iterdir():
            if not parent_dir.is_dir() or not parent_dir.name[0].isdigit():
                continue
                
            parent_number = self._extract_parent_number(parent_dir.name)
            if not parent_number:
                continue
                
            # 检查子目录编号
            for child_dir in parent_dir.iterdir():
                if not child_dir.is_dir():
                    continue
                    
                child_issues = self._check_child_numbering(parent_dir, child_dir, parent_number)
                issues.extend(child_issues)
                
        return issues
    
    def _extract_parent_number(self, dirname: str) -> str:
        """提取父目录编号"""
        try:
            return dirname.split('_')[0]
        except:
            return ""
    
    def _check_child_numbering(self, parent_dir: Path, child_dir: Path, parent_number: str) -> List[Dict]:
        """检查子目录编号一致性"""
        issues = []
        
        # 检查带数字编号的子目录
        if '.' in child_dir.name and child_dir.name[0].isdigit():
            child_number = child_dir.name.split('.')[0]
            if child_number != parent_number:
                issues.append({
                    'type': 'numbering_mismatch',
                    'parent_dir': str(parent_dir),
                    'child_dir': str(child_dir), 
                    'parent_number': parent_number,
                    'child_number': child_number,
                    'suggested_fix': self._suggest_fix(parent_dir, child_dir, parent_number)
                })
        
        # 递归检查更深层目录
        for grandchild in child_dir.iterdir():
            if grandchild.is_dir():
                issues.extend(self._check_child_numbering(child_dir, grandchild, parent_number))
                
        return issues
    
    def _suggest_fix(self, parent_dir: Path, child_dir: Path, parent_number: str) -> Dict:
        """建议修正方案"""
        old_name = child_dir.name
        child_parts = old_name.split('.')
        
        if len(child_parts) >= 2:
            # 需要重新分配子编号以避免冲突
            sibling_dirs = [d for d in parent_dir.iterdir() if d.is_dir() and d != child_dir]
            existing_numbers = set()
            
            # 收集已存在的子编号
            for sibling in sibling_dirs:
                if '.' in sibling.name and sibling.name[0].isdigit():
                    try:
                        parts = sibling.name.split('.')
                        if len(parts) >= 2 and parts[0] == parent_number:
                            existing_numbers.add(int(parts[1]))
                    except:
                        continue
            
            # 找到下一个可用的子编号
            sub_number = 1
            while sub_number in existing_numbers:
                sub_number += 1
                
            # 保持原有描述
            description_part = '.'.join(child_parts[2:]) if len(child_parts) > 2 else ""
            if description_part:
                new_name = f"{parent_number}.{sub_number}.{description_part}"
            else:
                # 提取原始描述（去除旧编号部分）
                original_desc = child_parts[1] if len(child_parts) >= 2 else old_name
                new_name = f"{parent_number}.{sub_number}_{original_desc}"
        else:
            new_name = f"{parent_number}.1_{old_name}"
            
        return {
            'old_path': str(child_dir),
            'new_path': str(parent_dir / new_name),
            'old_name': old_name,
            'new_name': new_name
        }
    
    def apply_fixes(self, issues: List[Dict], dry_run: bool = True):
        """应用修正方案"""
        self.dry_run = dry_run
        
        print(f"{'[DRY RUN] ' if dry_run else ''}开始修正目录编号...")
        
        # 按层级排序，先修正浅层目录
        sorted_issues = sorted(issues, key=lambda x: x['child_dir'].count('/'))
        
        for issue in sorted_issues:
            if issue['type'] == 'numbering_mismatch':
                self._apply_single_fix(issue['suggested_fix'])
                
        # 更新导航文件
        if not dry_run:
            self._update_navigation_file(issues)
            
        print(f"修正完成！共处理 {len(issues)} 个问题")
    
    def _apply_single_fix(self, fix: Dict):
        """应用单个修正"""
        old_path = Path(fix['old_path'])
        new_path = Path(fix['new_path'])
        
        print(f"{'[DRY RUN] ' if self.dry_run else ''}重命名: {fix['old_name']} → {fix['new_name']}")
        
        if not self.dry_run:
            try:
                old_path.rename(new_path)
                self.fixes.append(fix)
            except Exception as e:
                print(f"⚠️  重命名失败: {e}")
    
    def _update_navigation_file(self, issues: List[Dict]):
        """更新导航.yaml文件中的路径"""
        nav_file = self.docs_path / "导航.yaml"
        
        if not nav_file.exists():
            print("⚠️  导航.yaml文件不存在，跳过更新")
            return
            
        try:
            with open(nav_file, 'r', encoding='utf-8') as f:
                nav_data = yaml.safe_load(f)
                
            # 更新路径引用
            for section in nav_data.get('sections', []):
                for item in section.get('items', []):
                    old_path = item.get('path', '')
                    new_path = self._update_path_reference(old_path, issues)
                    if new_path != old_path:
                        item['path'] = new_path
                        print(f"更新导航路径: {old_path} → {new_path}")
            
            # 写回文件
            with open(nav_file, 'w', encoding='utf-8') as f:
                yaml.dump(nav_data, f, allow_unicode=True, indent=2)
                
        except Exception as e:
            print(f"⚠️  更新导航文件失败: {e}")
    
    def _update_path_reference(self, path: str, issues: List[Dict]) -> str:
        """更新单个路径引用"""
        for issue in issues:
            if issue['type'] == 'numbering_mismatch':
                fix = issue['suggested_fix']
                old_dir = os.path.dirname(fix['old_path'])
                new_dir = os.path.dirname(fix['new_path'])
                if path.startswith(old_dir):
                    return path.replace(old_dir, new_dir)
        return path
    
    def generate_report(self, issues: List[Dict]) -> str:
        """生成修正报告"""
        report = []
        report.append("# docs_vnext目录编号一致性修正报告")
        report.append("")
        report.append(f"检测到 {len(issues)} 个编号不一致问题:")
        report.append("")
        
        for i, issue in enumerate(issues, 1):
            report.append(f"## 问题 {i}: 编号不一致")
            report.append(f"- **父目录**: {issue['parent_dir']}")
            report.append(f"- **子目录**: {issue['child_dir']}")
            report.append(f"- **父编号**: {issue['parent_number']}")
            report.append(f"- **子编号**: {issue['child_number']}")
            report.append("")
            report.append("**修正方案**:")
            fix = issue['suggested_fix']
            report.append(f"- 原名称: `{fix['old_name']}`")
            report.append(f"- 新名称: `{fix['new_name']}`")
            report.append("")
            
        return "\n".join(report)

def main():
    """主程序"""
    import argparse
    
    parser = argparse.ArgumentParser(description="docs_vnext目录编号一致性修正工具")
    parser.add_argument('--analyze', action='store_true', help='仅分析问题，不修正')
    parser.add_argument('--apply', action='store_true', help='实际修正问题')
    parser.add_argument('--report', help='生成报告文件路径')
    parser.add_argument('--docs-path', default='docs_vnext', help='文档目录路径')
    
    args = parser.parse_args()
    
    fixer = DirectoryNumberingFixer(args.docs_path)
    issues = fixer.analyze_numbering_issues()
    
    if not issues:
        print("✅ 未发现编号不一致问题")
        return
    
    if args.analyze:
        print(f"🔍 分析完成，发现 {len(issues)} 个问题:")
        for issue in issues:
            print(f"  - {issue['child_dir']}: 编号不匹配 ({issue['child_number']} ≠ {issue['parent_number']})")
    
    if args.report:
        report = fixer.generate_report(issues)
        with open(args.report, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"📄 报告已生成: {args.report}")
    
    if args.apply:
        fixer.apply_fixes(issues, dry_run=False)
    elif not args.analyze:
        # 默认干跑模式
        fixer.apply_fixes(issues, dry_run=True)

if __name__ == "__main__":
    main()