#!/usr/bin/env python3
"""
Git分支管理工具
基于五层架构的智能分支管理和提交策略
"""

import os
import subprocess
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import re

@dataclass
class BranchInfo:
    """分支信息"""
    name: str
    layer: str
    module: str
    feature: str
    base_branch: str
    created_at: datetime
    last_commit: str

class GitBranchManager:
    """Git分支管理器"""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root)
        self.layers = ['ui', 'gateway', 'service', 'adapter', 'storage']
        self.branch_config = self._load_branch_config()
        
    def _load_branch_config(self) -> Dict:
        """加载分支配置"""
        config_path = self.project_root / "scripts/git_modular_tools/branch_config.json"
        
        default_config = {
            "main_branches": ["main", "develop"],
            "layer_prefixes": {
                "ui": "feature/ui",
                "gateway": "feature/gateway", 
                "service": "feature/service",
                "adapter": "feature/adapter",
                "storage": "feature/storage"
            },
            "commit_types": ["feat", "fix", "perf", "refactor", "docs", "test", "chore", "style"],
            "merge_strategies": {
                "single_layer": "squash",
                "cross_layer": "merge",
                "hotfix": "cherry-pick"
            }
        }
        
        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                default_config.update(loaded_config)
            except:
                pass
                
        return default_config
    
    def create_feature_branch(self, layer: str, module: str, feature: str, base_branch: str = "develop") -> str:
        """创建功能分支"""
        if layer not in self.layers:
            raise ValueError(f"不支持的层级: {layer}. 支持的层级: {', '.join(self.layers)}")
        
        # 生成分支名
        branch_name = f"feature/{layer}/{module}-{feature}"
        
        # 检查分支是否已存在
        if self._branch_exists(branch_name):
            print(f"⚠️  分支 {branch_name} 已存在")
            return branch_name
        
        # 切换到基础分支并拉取最新代码
        self._run_git_command(f"checkout {base_branch}")
        self._run_git_command("pull origin " + base_branch)
        
        # 创建新分支
        self._run_git_command(f"checkout -b {branch_name}")
        
        # 记录分支信息
        self._save_branch_info(BranchInfo(
            name=branch_name,
            layer=layer,
            module=module, 
            feature=feature,
            base_branch=base_branch,
            created_at=datetime.now(),
            last_commit=""
        ))
        
        print(f"✅ 创建功能分支: {branch_name}")
        print(f"   基于分支: {base_branch}")
        print(f"   层级: {layer}")
        print(f"   模块: {module}")
        print(f"   功能: {feature}")
        
        return branch_name
    
    def commit_with_standard_format(self, layer: str, module: str, commit_type: str, description: str, files: List[str] = None):
        """使用标准格式提交"""
        if commit_type not in self.branch_config["commit_types"]:
            raise ValueError(f"不支持的提交类型: {commit_type}")
        
        # 生成提交消息
        commit_msg = f"{layer}({module}): {commit_type}: {description}"
        
        # 添加文件
        if files:
            for file in files:
                self._run_git_command(f"add {file}")
        else:
            # 添加当前层级的所有更改
            layer_path = f"L_{layer.upper()}"
            if Path(layer_path).exists():
                self._run_git_command(f"add {layer_path}/")
        
        # 提交
        self._run_git_command(f'commit -m "{commit_msg}"')
        
        print(f"✅ 提交完成: {commit_msg}")
        
        # 更新分支信息
        current_branch = self._get_current_branch()
        self._update_branch_last_commit(current_branch)
    
    def analyze_merge_impact(self, source_branch: str, target_branch: str) -> Dict:
        """分析合并影响"""
        print(f"🔍 分析合并影响: {source_branch} -> {target_branch}")
        
        # 获取差异文件
        diff_files = self._get_diff_files(source_branch, target_branch)
        
        # 分析影响的层级
        affected_layers = set()
        affected_modules = set()
        
        for file in diff_files:
            if file.startswith('L_'):
                parts = file.split('/')
                if len(parts) >= 2:
                    layer = parts[0][2:].lower()  # 去掉L_前缀
                    module = parts[1] if len(parts) > 1 else 'main'
                    affected_layers.add(layer)
                    affected_modules.add(f"{layer}_{module}")
        
        # 检查跨层依赖
        cross_layer_impact = len(affected_layers) > 1
        
        # 风险评估
        risk_level = self._assess_merge_risk(affected_layers, cross_layer_impact, len(diff_files))
        
        return {
            "source_branch": source_branch,
            "target_branch": target_branch,
            "changed_files": diff_files,
            "affected_layers": list(affected_layers),
            "affected_modules": list(affected_modules),
            "cross_layer_impact": cross_layer_impact,
            "risk_level": risk_level,
            "recommendations": self._get_merge_recommendations(risk_level, cross_layer_impact)
        }
    
    def create_layer_develop_branch(self, layer: str) -> str:
        """为层级创建开发分支"""
        branch_name = f"develop/{layer}"
        
        if not self._branch_exists(branch_name):
            self._run_git_command("checkout develop")
            self._run_git_command("pull origin develop")
            self._run_git_command(f"checkout -b {branch_name}")
            
            print(f"✅ 创建层级开发分支: {branch_name}")
        else:
            print(f"ℹ️  层级开发分支已存在: {branch_name}")
            
        return branch_name
    
    def merge_feature_to_layer(self, feature_branch: str, layer: str) -> bool:
        """合并功能分支到层级分支"""
        layer_branch = f"develop/{layer}"
        
        # 确保层级分支存在
        if not self._branch_exists(layer_branch):
            self.create_layer_develop_branch(layer)
        
        # 分析合并影响
        impact = self.analyze_merge_impact(feature_branch, layer_branch)
        
        if impact["risk_level"] == "high":
            print("⚠️  高风险合并，建议人工审核")
            return False
        
        # 执行合并
        self._run_git_command(f"checkout {layer_branch}")
        self._run_git_command(f"pull origin {layer_branch}")
        
        merge_strategy = self.branch_config["merge_strategies"]["single_layer"]
        if merge_strategy == "squash":
            self._run_git_command(f"merge --squash {feature_branch}")
            self._run_git_command(f'commit -m "Merge feature: {feature_branch}"')
        else:
            self._run_git_command(f"merge {feature_branch}")
        
        print(f"✅ 合并完成: {feature_branch} -> {layer_branch}")
        return True
    
    def sync_layers_to_develop(self, layers: List[str] = None) -> bool:
        """同步层级分支到主开发分支"""
        if layers is None:
            layers = self.layers
        
        print("🔄 同步层级分支到develop分支...")
        
        # 切换到develop分支
        self._run_git_command("checkout develop")
        self._run_git_command("pull origin develop")
        
        success = True
        for layer in layers:
            layer_branch = f"develop/{layer}"
            if self._branch_exists(layer_branch):
                try:
                    # 分析合并影响
                    impact = self.analyze_merge_impact(layer_branch, "develop")
                    
                    if impact["cross_layer_impact"]:
                        print(f"⚠️  {layer} 分支涉及跨层更改，需要谨慎合并")
                    
                    # 执行合并
                    merge_strategy = self.branch_config["merge_strategies"]["cross_layer"]
                    self._run_git_command(f"merge {layer_branch}")
                    
                    print(f"✅ 同步完成: develop/{layer} -> develop")
                    
                except subprocess.CalledProcessError as e:
                    print(f"❌ 同步失败: develop/{layer} -> develop")
                    print(f"   错误: {e}")
                    success = False
        
        return success
    
    def cleanup_merged_branches(self, dry_run: bool = True) -> List[str]:
        """清理已合并的分支"""
        print("🧹 检查可清理的已合并分支...")
        
        # 获取所有已合并到develop的分支
        result = self._run_git_command("branch --merged develop", capture_output=True)
        merged_branches = [
            branch.strip().replace('* ', '') 
            for branch in result.stdout.decode().split('\n') 
            if branch.strip() and not branch.strip().replace('* ', '') in ['main', 'develop']
        ]
        
        # 过滤出功能分支
        feature_branches = [
            branch for branch in merged_branches 
            if branch.startswith('feature/')
        ]
        
        if dry_run:
            print("🔍 可清理的分支:")
            for branch in feature_branches:
                print(f"   - {branch}")
            print(f"\n总计: {len(feature_branches)} 个分支")
            print("使用 cleanup_merged_branches(dry_run=False) 执行实际清理")
        else:
            # 实际删除分支
            for branch in feature_branches:
                try:
                    self._run_git_command(f"branch -d {branch}")
                    print(f"✅ 删除分支: {branch}")
                except subprocess.CalledProcessError:
                    print(f"⚠️  无法删除分支: {branch}")
        
        return feature_branches
    
    def generate_branch_status_report(self) -> str:
        """生成分支状态报告"""
        print("📊 生成分支状态报告...")
        
        report_lines = []
        report_lines.append("# Git分支状态报告")
        report_lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")
        
        # 获取所有分支
        all_branches = self._get_all_branches()
        
        # 按层级组织分支
        layer_branches = {}
        for layer in self.layers:
            layer_branches[layer] = [
                branch for branch in all_branches 
                if branch.startswith(f'feature/{layer}/')
            ]
        
        # 生成报告
        for layer in self.layers:
            branches = layer_branches[layer]
            report_lines.append(f"## {layer.upper()} 层分支 ({len(branches)})")
            report_lines.append("")
            
            if not branches:
                report_lines.append("*暂无活跃分支*")
                report_lines.append("")
                continue
            
            for branch in branches:
                # 获取分支信息
                last_commit = self._get_branch_last_commit(branch)
                ahead_behind = self._get_branch_ahead_behind(branch)
                
                report_lines.append(f"### `{branch}`")
                report_lines.append(f"- **最后提交**: {last_commit}")
                report_lines.append(f"- **状态**: {ahead_behind}")
                report_lines.append("")
        
        # 添加统计信息
        report_lines.append("## 总体统计")
        report_lines.append(f"- **总分支数**: {len(all_branches)}")
        report_lines.append(f"- **功能分支数**: {sum(len(branches) for branches in layer_branches.values())}")
        
        # 检查需要同步的分支
        stale_branches = self._find_stale_branches()
        if stale_branches:
            report_lines.append(f"- **需要同步的分支**: {len(stale_branches)}")
            report_lines.append("")
            report_lines.append("### 需要同步的分支")
            for branch in stale_branches:
                report_lines.append(f"- `{branch}`")
        
        return "\n".join(report_lines)
    
    def _branch_exists(self, branch_name: str) -> bool:
        """检查分支是否存在"""
        try:
            self._run_git_command(f"show-ref --verify refs/heads/{branch_name}")
            return True
        except subprocess.CalledProcessError:
            return False
    
    def _run_git_command(self, command: str, capture_output: bool = False):
        """执行git命令"""
        full_command = f"git {command}"
        
        if capture_output:
            return subprocess.run(
                full_command, 
                shell=True, 
                cwd=self.project_root,
                capture_output=True,
                check=True
            )
        else:
            subprocess.run(
                full_command, 
                shell=True, 
                cwd=self.project_root,
                check=True
            )
    
    def _get_current_branch(self) -> str:
        """获取当前分支名"""
        result = self._run_git_command("branch --show-current", capture_output=True)
        return result.stdout.decode().strip()
    
    def _get_diff_files(self, source: str, target: str) -> List[str]:
        """获取两个分支间的差异文件"""
        result = self._run_git_command(f"diff --name-only {target}..{source}", capture_output=True)
        return [f.strip() for f in result.stdout.decode().split('\n') if f.strip()]
    
    def _assess_merge_risk(self, affected_layers: set, cross_layer: bool, file_count: int) -> str:
        """评估合并风险"""
        if cross_layer and len(affected_layers) > 2:
            return "high"
        elif cross_layer or file_count > 20:
            return "medium"
        else:
            return "low"
    
    def _get_merge_recommendations(self, risk_level: str, cross_layer: bool) -> List[str]:
        """获取合并建议"""
        recommendations = []
        
        if risk_level == "high":
            recommendations.append("建议进行人工代码审核")
            recommendations.append("运行完整的测试套件")
            recommendations.append("考虑分批次合并")
            
        if cross_layer:
            recommendations.append("验证跨层接口兼容性")
            recommendations.append("检查依赖关系影响")
            
        recommendations.append("合并前备份当前状态")
        
        return recommendations
    
    def _save_branch_info(self, branch_info: BranchInfo):
        """保存分支信息"""
        info_dir = self.project_root / "scripts/git_modular_tools/branch_info"
        info_dir.mkdir(parents=True, exist_ok=True)
        
        info_file = info_dir / f"{branch_info.name.replace('/', '_')}.json"
        
        with open(info_file, 'w', encoding='utf-8') as f:
            json.dump({
                "name": branch_info.name,
                "layer": branch_info.layer,
                "module": branch_info.module,
                "feature": branch_info.feature,
                "base_branch": branch_info.base_branch,
                "created_at": branch_info.created_at.isoformat(),
                "last_commit": branch_info.last_commit
            }, f, indent=2, ensure_ascii=False)
    
    def _update_branch_last_commit(self, branch_name: str):
        """更新分支最后提交信息"""
        info_dir = self.project_root / "scripts/git_modular_tools/branch_info"
        info_file = info_dir / f"{branch_name.replace('/', '_')}.json"
        
        if info_file.exists():
            try:
                with open(info_file, 'r', encoding='utf-8') as f:
                    info = json.load(f)
                
                # 获取最新提交哈希
                result = self._run_git_command("rev-parse HEAD", capture_output=True)
                info["last_commit"] = result.stdout.decode().strip()
                
                with open(info_file, 'w', encoding='utf-8') as f:
                    json.dump(info, f, indent=2, ensure_ascii=False)
            except:
                pass
    
    def _get_all_branches(self) -> List[str]:
        """获取所有分支"""
        result = self._run_git_command("branch", capture_output=True)
        return [
            branch.strip().replace('* ', '') 
            for branch in result.stdout.decode().split('\n') 
            if branch.strip()
        ]
    
    def _get_branch_last_commit(self, branch_name: str) -> str:
        """获取分支最后提交信息"""
        try:
            result = self._run_git_command(
                f'log -1 --pretty=format:"%h %s (%an, %ar)" {branch_name}',
                capture_output=True
            )
            return result.stdout.decode().strip()
        except:
            return "无法获取提交信息"
    
    def _get_branch_ahead_behind(self, branch_name: str) -> str:
        """获取分支领先落后信息"""
        try:
            result = self._run_git_command(
                f"rev-list --left-right --count develop...{branch_name}",
                capture_output=True
            )
            behind, ahead = result.stdout.decode().strip().split()
            
            status = []
            if int(ahead) > 0:
                status.append(f"领先 {ahead} 个提交")
            if int(behind) > 0:
                status.append(f"落后 {behind} 个提交")
                
            return ", ".join(status) if status else "与develop同步"
        except:
            return "无法获取状态"
    
    def _find_stale_branches(self) -> List[str]:
        """查找需要同步的分支"""
        stale_branches = []
        all_branches = [b for b in self._get_all_branches() if b.startswith('feature/')]
        
        for branch in all_branches:
            try:
                result = self._run_git_command(
                    f"rev-list --count develop..{branch}",
                    capture_output=True
                )
                ahead_count = int(result.stdout.decode().strip())
                
                result = self._run_git_command(
                    f"rev-list --count {branch}..develop", 
                    capture_output=True
                )
                behind_count = int(result.stdout.decode().strip())
                
                if behind_count > 5:  # 落后超过5个提交
                    stale_branches.append(branch)
            except:
                continue
                
        return stale_branches


def main():
    """主函数 - 命令行接口"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Git分支管理工具")
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # 创建功能分支
    create_parser = subparsers.add_parser('create', help='创建功能分支')
    create_parser.add_argument('layer', choices=['ui', 'gateway', 'service', 'adapter', 'storage'], help='层级')
    create_parser.add_argument('module', help='模块名')
    create_parser.add_argument('feature', help='功能名')
    create_parser.add_argument('--base', default='develop', help='基础分支')
    
    # 标准提交
    commit_parser = subparsers.add_parser('commit', help='标准格式提交')
    commit_parser.add_argument('layer', help='层级')
    commit_parser.add_argument('module', help='模块')
    commit_parser.add_argument('type', choices=['feat', 'fix', 'perf', 'refactor', 'docs', 'test', 'chore', 'style'], help='提交类型')
    commit_parser.add_argument('description', help='提交描述')
    
    # 合并分析
    merge_parser = subparsers.add_parser('analyze', help='分析合并影响')
    merge_parser.add_argument('source', help='源分支')
    merge_parser.add_argument('target', help='目标分支')
    
    # 状态报告
    subparsers.add_parser('status', help='生成状态报告')
    
    # 清理分支
    cleanup_parser = subparsers.add_parser('cleanup', help='清理已合并分支')
    cleanup_parser.add_argument('--execute', action='store_true', help='执行实际删除')
    
    args = parser.parse_args()
    manager = GitBranchManager()
    
    if args.command == 'create':
        manager.create_feature_branch(args.layer, args.module, args.feature, args.base)
        
    elif args.command == 'commit':
        manager.commit_with_standard_format(args.layer, args.module, args.type, args.description)
        
    elif args.command == 'analyze':
        impact = manager.analyze_merge_impact(args.source, args.target)
        print(json.dumps(impact, indent=2, ensure_ascii=False))
        
    elif args.command == 'status':
        report = manager.generate_branch_status_report()
        print(report)
        
        # 保存报告
        report_file = Path("scripts/git_modular_tools/reports/branch_status.md")
        report_file.parent.mkdir(parents=True, exist_ok=True)
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"\n报告已保存: {report_file}")
        
    elif args.command == 'cleanup':
        branches = manager.cleanup_merged_branches(dry_run=not args.execute)
        
    else:
        parser.print_help()


if __name__ == "__main__":
    main()