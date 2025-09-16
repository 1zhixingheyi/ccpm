"""
Git Flow管理器
基于五层架构的Git分支策略和工作流程管理

File Version: v1.0
Created Date: 2025-08-29
Author: Claude-Sonnet4 (版本管理专用开发者) 
Purpose: 实现适配五层架构的Git Flow工作流和分支管理
Dependencies: GitPython, click
Status: Development
"""

import os
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum
from dataclasses import dataclass

try:
    import git
    from git import Repo, Actor
    GIT_AVAILABLE = True
except ImportError:
    GIT_AVAILABLE = False
    git = None


class BranchType(Enum):
    """分支类型枚举"""
    MAIN = "main"                    # 主分支
    DEVELOP = "develop"              # 开发分支
    FEATURE = "feature"              # 功能分支
    LAYER = "layer"                  # 层级开发分支
    RELEASE = "release"              # 发布分支
    HOTFIX = "hotfix"               # 热修复分支
    SUPPORT = "support"             # 支持分支


class LayerBranch(Enum):
    """层级分支枚举"""
    UI_LAYER = "layer/ui"           # UI层开发分支
    GATEWAY_LAYER = "layer/gateway" # Gateway层开发分支
    SERVICE_LAYER = "layer/service" # Service层开发分支
    ADAPTER_LAYER = "layer/adapter" # Adapter层开发分支
    STORAGE_LAYER = "layer/storage" # Storage层开发分支
    INTEGRATION = "layer/integration" # 集成分支


@dataclass
class BranchInfo:
    """分支信息"""
    name: str
    branch_type: BranchType
    layer: Optional[str] = None
    feature_name: Optional[str] = None
    created_at: Optional[datetime] = None
    last_commit: Optional[str] = None
    author: Optional[str] = None
    is_active: bool = False
    upstream_branch: Optional[str] = None


class GitFlowManager:
    """Git Flow管理器 - 五层架构特化版本"""
    
    def __init__(self, project_root: Path):
        self.project_root = Path(project_root)
        
        if not GIT_AVAILABLE:
            raise RuntimeError("GitPython is required for GitFlowManager")
        
        try:
            self.repo = Repo(self.project_root)
        except git.exc.InvalidGitRepositoryError:
            raise RuntimeError(f"No Git repository found at {project_root}")
        
        # 分支配置
        self.main_branch = "master"        # 主分支
        self.develop_branch = "develop"    # 开发分支
        
        # 分支前缀
        self.branch_prefixes = {
            BranchType.FEATURE: "feature/",
            BranchType.LAYER: "layer/",
            BranchType.RELEASE: "release/",
            BranchType.HOTFIX: "hotfix/",
            BranchType.SUPPORT: "support/"
        }
        
        # 五层架构层级
        self.layers = [
            "ui", "gateway", "service", "adapter", "storage"
        ]
        
    def initialize_git_flow(self) -> bool:
        """初始化Git Flow工作流"""
        try:
            # 确保主分支存在
            if self.main_branch not in [b.name for b in self.repo.branches]:
                # 创建并切换到主分支
                main_branch = self.repo.create_head(self.main_branch)
                main_branch.checkout()
                
                # 初始提交
                if not list(self.repo.iter_commits()):
                    # 创建初始文件
                    readme_file = self.project_root / "README.md"
                    readme_file.write_text("# lianghuakaifa_v2\n\n五层架构量化交易系统")
                    
                    self.repo.index.add(["README.md"])
                    self.repo.index.commit("Initial commit")
            
            # 确保开发分支存在
            if self.develop_branch not in [b.name for b in self.repo.branches]:
                develop_branch = self.repo.create_head(self.develop_branch, self.main_branch)
                print(f"Created develop branch: {self.develop_branch}")
            
            # 创建层级开发分支
            for layer in self.layers:
                layer_branch_name = f"layer/{layer}"
                if layer_branch_name not in [b.name for b in self.repo.branches]:
                    layer_branch = self.repo.create_head(layer_branch_name, self.develop_branch)
                    print(f"Created layer branch: {layer_branch_name}")
            
            # 创建集成分支
            integration_branch = "layer/integration"
            if integration_branch not in [b.name for b in self.repo.branches]:
                self.repo.create_head(integration_branch, self.develop_branch)
                print(f"Created integration branch: {integration_branch}")
            
            print("Git Flow initialized successfully")
            return True
            
        except Exception as e:
            print(f"Error initializing Git Flow: {e}")
            return False
    
    def create_feature_branch(self, feature_name: str, base_branch: Optional[str] = None) -> bool:
        """创建功能分支"""
        try:
            # 验证功能名称
            if not re.match(r'^[a-zA-Z0-9_-]+$', feature_name):
                print("Error: Feature name can only contain letters, numbers, hyphens and underscores")
                return False
            
            branch_name = f"{self.branch_prefixes[BranchType.FEATURE]}{feature_name}"
            
            # 检查分支是否已存在
            if branch_name in [b.name for b in self.repo.branches]:
                print(f"Error: Feature branch '{branch_name}' already exists")
                return False
            
            # 确定基础分支
            if not base_branch:
                base_branch = self.develop_branch
            
            # 确保基础分支存在
            if base_branch not in [b.name for b in self.repo.branches]:
                print(f"Error: Base branch '{base_branch}' does not exist")
                return False
            
            # 切换到基础分支并拉取最新代码
            base_ref = self.repo.heads[base_branch]
            base_ref.checkout()
            
            # 尝试拉取远程更新
            try:
                if 'origin' in [r.name for r in self.repo.remotes]:
                    self.repo.remotes.origin.pull()
            except Exception as e:
                print(f"Warning: Could not pull from remote: {e}")
            
            # 创建功能分支
            feature_branch = self.repo.create_head(branch_name, base_branch)
            feature_branch.checkout()
            
            print(f"Created and switched to feature branch: {branch_name}")
            print(f"Base branch: {base_branch}")
            
            return True
            
        except Exception as e:
            print(f"Error creating feature branch: {e}")
            return False
    
    def create_layer_branch(self, layer_name: str, feature_name: str) -> bool:
        """创建层级特定的功能分支"""
        try:
            # 验证层级名称
            if layer_name not in self.layers:
                print(f"Error: Unknown layer '{layer_name}'. Valid layers: {', '.join(self.layers)}")
                return False
            
            branch_name = f"{self.branch_prefixes[BranchType.LAYER]}{layer_name}/{feature_name}"
            
            # 检查分支是否已存在
            if branch_name in [b.name for b in self.repo.branches]:
                print(f"Error: Layer branch '{branch_name}' already exists")
                return False
            
            # 基于对应的层级分支创建
            base_branch = f"layer/{layer_name}"
            if base_branch not in [b.name for b in self.repo.branches]:
                print(f"Error: Layer base branch '{base_branch}' does not exist")
                return False
            
            # 切换到基础分支
            base_ref = self.repo.heads[base_branch]
            base_ref.checkout()
            
            # 创建层级功能分支
            layer_feature_branch = self.repo.create_head(branch_name, base_branch)
            layer_feature_branch.checkout()
            
            print(f"Created and switched to layer feature branch: {branch_name}")
            print(f"Base branch: {base_branch}")
            
            return True
            
        except Exception as e:
            print(f"Error creating layer branch: {e}")
            return False
    
    def create_release_branch(self, version: str) -> bool:
        """创建发布分支"""
        try:
            # 验证版本格式
            if not re.match(r'^\d+\.\d+\.\d+', version):
                print("Error: Version should be in format X.Y.Z")
                return False
            
            branch_name = f"{self.branch_prefixes[BranchType.RELEASE]}{version}"
            
            # 检查分支是否已存在
            if branch_name in [b.name for b in self.repo.branches]:
                print(f"Error: Release branch '{branch_name}' already exists")
                return False
            
            # 基于开发分支创建
            develop_ref = self.repo.heads[self.develop_branch]
            develop_ref.checkout()
            
            # 尝试拉取最新代码
            try:
                if 'origin' in [r.name for r in self.repo.remotes]:
                    self.repo.remotes.origin.pull()
            except Exception:
                pass
            
            # 创建发布分支
            release_branch = self.repo.create_head(branch_name, self.develop_branch)
            release_branch.checkout()
            
            print(f"Created and switched to release branch: {branch_name}")
            print(f"Base branch: {self.develop_branch}")
            
            return True
            
        except Exception as e:
            print(f"Error creating release branch: {e}")
            return False
    
    def create_hotfix_branch(self, fix_name: str) -> bool:
        """创建热修复分支"""
        try:
            branch_name = f"{self.branch_prefixes[BranchType.HOTFIX]}{fix_name}"
            
            # 检查分支是否已存在
            if branch_name in [b.name for b in self.repo.branches]:
                print(f"Error: Hotfix branch '{branch_name}' already exists")
                return False
            
            # 基于主分支创建
            main_ref = self.repo.heads[self.main_branch]
            main_ref.checkout()
            
            # 创建热修复分支
            hotfix_branch = self.repo.create_head(branch_name, self.main_branch)
            hotfix_branch.checkout()
            
            print(f"Created and switched to hotfix branch: {branch_name}")
            print(f"Base branch: {self.main_branch}")
            
            return True
            
        except Exception as e:
            print(f"Error creating hotfix branch: {e}")
            return False
    
    def finish_feature_branch(self, feature_name: str, delete_branch: bool = True) -> bool:
        """完成功能分支开发"""
        try:
            branch_name = f"{self.branch_prefixes[BranchType.FEATURE]}{feature_name}"
            
            # 检查分支是否存在
            if branch_name not in [b.name for b in self.repo.branches]:
                print(f"Error: Feature branch '{branch_name}' does not exist")
                return False
            
            # 切换到开发分支
            develop_ref = self.repo.heads[self.develop_branch]
            develop_ref.checkout()
            
            # 合并功能分支
            feature_ref = self.repo.heads[branch_name]
            self.repo.git.merge(feature_ref, no_ff=True)
            
            print(f"Merged feature branch '{branch_name}' into '{self.develop_branch}'")
            
            # 删除功能分支（如果需要）
            if delete_branch:
                self.repo.delete_head(feature_ref, force=True)
                print(f"Deleted feature branch: {branch_name}")
            
            return True
            
        except Exception as e:
            print(f"Error finishing feature branch: {e}")
            return False
    
    def finish_release_branch(self, version: str) -> bool:
        """完成发布分支"""
        try:
            branch_name = f"{self.branch_prefixes[BranchType.RELEASE]}{version}"
            
            # 检查分支是否存在
            if branch_name not in [b.name for b in self.repo.branches]:
                print(f"Error: Release branch '{branch_name}' does not exist")
                return False
            
            release_ref = self.repo.heads[branch_name]
            
            # 合并到主分支
            main_ref = self.repo.heads[self.main_branch]
            main_ref.checkout()
            self.repo.git.merge(release_ref, no_ff=True)
            
            # 创建版本标签
            tag_name = f"v{version}"
            self.repo.create_tag(tag_name, message=f"Release {version}")
            
            # 合并回开发分支
            develop_ref = self.repo.heads[self.develop_branch]
            develop_ref.checkout()
            self.repo.git.merge(release_ref, no_ff=True)
            
            # 删除发布分支
            self.repo.delete_head(release_ref, force=True)
            
            print(f"Finished release {version}:")
            print(f"  - Merged to {self.main_branch}")
            print(f"  - Created tag: {tag_name}")
            print(f"  - Merged back to {self.develop_branch}")
            print(f"  - Deleted release branch")
            
            return True
            
        except Exception as e:
            print(f"Error finishing release branch: {e}")
            return False
    
    def finish_hotfix_branch(self, fix_name: str, version: str) -> bool:
        """完成热修复分支"""
        try:
            branch_name = f"{self.branch_prefixes[BranchType.HOTFIX]}{fix_name}"
            
            # 检查分支是否存在
            if branch_name not in [b.name for b in self.repo.branches]:
                print(f"Error: Hotfix branch '{branch_name}' does not exist")
                return False
            
            hotfix_ref = self.repo.heads[branch_name]
            
            # 合并到主分支
            main_ref = self.repo.heads[self.main_branch]
            main_ref.checkout()
            self.repo.git.merge(hotfix_ref, no_ff=True)
            
            # 创建版本标签
            tag_name = f"v{version}"
            self.repo.create_tag(tag_name, message=f"Hotfix {version}")
            
            # 合并到开发分支
            develop_ref = self.repo.heads[self.develop_branch]
            develop_ref.checkout()
            self.repo.git.merge(hotfix_ref, no_ff=True)
            
            # 删除热修复分支
            self.repo.delete_head(hotfix_ref, force=True)
            
            print(f"Finished hotfix {fix_name} (version {version}):")
            print(f"  - Merged to {self.main_branch}")
            print(f"  - Created tag: {tag_name}")
            print(f"  - Merged to {self.develop_branch}")
            print(f"  - Deleted hotfix branch")
            
            return True
            
        except Exception as e:
            print(f"Error finishing hotfix branch: {e}")
            return False
    
    def sync_layer_branches(self) -> bool:
        """同步层级分支"""
        try:
            # 切换到开发分支并拉取最新代码
            develop_ref = self.repo.heads[self.develop_branch]
            develop_ref.checkout()
            
            try:
                if 'origin' in [r.name for r in self.repo.remotes]:
                    self.repo.remotes.origin.pull()
            except Exception:
                pass
            
            # 同步所有层级分支
            for layer in self.layers:
                layer_branch_name = f"layer/{layer}"
                
                if layer_branch_name in [b.name for b in self.repo.branches]:
                    layer_ref = self.repo.heads[layer_branch_name]
                    layer_ref.checkout()
                    
                    # 合并开发分支的更新
                    try:
                        self.repo.git.merge(develop_ref)
                        print(f"Synced layer branch: {layer_branch_name}")
                    except Exception as e:
                        print(f"Warning: Could not sync {layer_branch_name}: {e}")
            
            # 回到开发分支
            develop_ref.checkout()
            
            print("Layer branch synchronization completed")
            return True
            
        except Exception as e:
            print(f"Error syncing layer branches: {e}")
            return False
    
    def get_branch_status(self) -> Dict[str, List[BranchInfo]]:
        """获取分支状态"""
        try:
            branches_by_type = {
                "main": [],
                "develop": [], 
                "feature": [],
                "layer": [],
                "release": [],
                "hotfix": [],
                "other": []
            }
            
            current_branch = self.repo.active_branch.name
            
            for branch in self.repo.branches:
                branch_info = self._analyze_branch(branch, current_branch)
                
                # 分类分支
                if branch_info.name == self.main_branch:
                    branches_by_type["main"].append(branch_info)
                elif branch_info.name == self.develop_branch:
                    branches_by_type["develop"].append(branch_info)
                elif branch_info.name.startswith(self.branch_prefixes[BranchType.FEATURE]):
                    branches_by_type["feature"].append(branch_info)
                elif branch_info.name.startswith(self.branch_prefixes[BranchType.LAYER]):
                    branches_by_type["layer"].append(branch_info)
                elif branch_info.name.startswith(self.branch_prefixes[BranchType.RELEASE]):
                    branches_by_type["release"].append(branch_info)
                elif branch_info.name.startswith(self.branch_prefixes[BranchType.HOTFIX]):
                    branches_by_type["hotfix"].append(branch_info)
                else:
                    branches_by_type["other"].append(branch_info)
            
            return branches_by_type
            
        except Exception as e:
            print(f"Error getting branch status: {e}")
            return {}
    
    def _analyze_branch(self, branch, current_branch: str) -> BranchInfo:
        """分析分支信息"""
        try:
            last_commit = branch.commit
            
            # 确定分支类型
            branch_type = BranchType.MAIN
            layer = None
            feature_name = None
            
            if branch.name.startswith(self.branch_prefixes[BranchType.FEATURE]):
                branch_type = BranchType.FEATURE
                feature_name = branch.name[len(self.branch_prefixes[BranchType.FEATURE]):]
            elif branch.name.startswith(self.branch_prefixes[BranchType.LAYER]):
                branch_type = BranchType.LAYER
                path_parts = branch.name[len(self.branch_prefixes[BranchType.LAYER]):].split('/')
                layer = path_parts[0] if path_parts else None
                feature_name = '/'.join(path_parts[1:]) if len(path_parts) > 1 else None
            elif branch.name.startswith(self.branch_prefixes[BranchType.RELEASE]):
                branch_type = BranchType.RELEASE
            elif branch.name.startswith(self.branch_prefixes[BranchType.HOTFIX]):
                branch_type = BranchType.HOTFIX
            elif branch.name == self.develop_branch:
                branch_type = BranchType.DEVELOP
            
            return BranchInfo(
                name=branch.name,
                branch_type=branch_type,
                layer=layer,
                feature_name=feature_name,
                created_at=datetime.fromtimestamp(last_commit.committed_date),
                last_commit=last_commit.hexsha[:8],
                author=last_commit.author.name,
                is_active=(branch.name == current_branch)
            )
            
        except Exception as e:
            return BranchInfo(
                name=branch.name,
                branch_type=BranchType.MAIN,
                created_at=datetime.now(),
                last_commit="unknown",
                author="unknown",
                is_active=(branch.name == current_branch)
            )
    
    def cleanup_merged_branches(self, dry_run: bool = True) -> List[str]:
        """清理已合并的分支"""
        try:
            merged_branches = []
            
            # 获取已合并到develop的分支
            merged_into_develop = self.repo.git.branch('--merged', self.develop_branch).split('\n')
            merged_into_develop = [b.strip().lstrip('* ') for b in merged_into_develop if b.strip()]
            
            # 过滤出功能分支
            for branch_name in merged_into_develop:
                if (branch_name.startswith(self.branch_prefixes[BranchType.FEATURE]) or
                    branch_name.startswith(self.branch_prefixes[BranchType.LAYER])):
                    
                    # 排除当前分支和保护分支
                    if (branch_name != self.repo.active_branch.name and
                        branch_name not in [self.main_branch, self.develop_branch]):
                        
                        merged_branches.append(branch_name)
                        
                        if not dry_run:
                            try:
                                branch_ref = self.repo.heads[branch_name]
                                self.repo.delete_head(branch_ref, force=True)
                                print(f"Deleted merged branch: {branch_name}")
                            except Exception as e:
                                print(f"Warning: Could not delete branch {branch_name}: {e}")
            
            if dry_run and merged_branches:
                print("The following merged branches would be deleted:")
                for branch in merged_branches:
                    print(f"  - {branch}")
                print("\nRun with dry_run=False to actually delete them.")
            
            return merged_branches
            
        except Exception as e:
            print(f"Error cleaning up merged branches: {e}")
            return []


# 命令行接口
def main():
    """命令行主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="lianghuakaifa_v2 Git Flow管理工具")
    parser.add_argument("--project-root", type=Path, default=".", help="项目根目录")
    
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    # 初始化命令
    init_parser = subparsers.add_parser("init", help="初始化Git Flow")
    
    # 功能分支命令
    feature_parser = subparsers.add_parser("feature", help="功能分支操作")
    feature_subparsers = feature_parser.add_subparsers(dest="feature_action")
    
    feature_start = feature_subparsers.add_parser("start", help="开始功能分支")
    feature_start.add_argument("name", help="功能名称")
    feature_start.add_argument("--base", help="基础分支")
    
    feature_finish = feature_subparsers.add_parser("finish", help="完成功能分支")
    feature_finish.add_argument("name", help="功能名称")
    feature_finish.add_argument("--keep", action="store_true", help="保留分支")
    
    # 层级分支命令
    layer_parser = subparsers.add_parser("layer", help="层级分支操作")
    layer_subparsers = layer_parser.add_subparsers(dest="layer_action")
    
    layer_start = layer_subparsers.add_parser("start", help="开始层级分支")
    layer_start.add_argument("layer", choices=["ui", "gateway", "service", "adapter", "storage"], help="层级名称")
    layer_start.add_argument("feature", help="功能名称")
    
    layer_sync = layer_subparsers.add_parser("sync", help="同步层级分支")
    
    # 发布分支命令
    release_parser = subparsers.add_parser("release", help="发布分支操作")
    release_subparsers = release_parser.add_subparsers(dest="release_action")
    
    release_start = release_subparsers.add_parser("start", help="开始发布分支")
    release_start.add_argument("version", help="发布版本")
    
    release_finish = release_subparsers.add_parser("finish", help="完成发布分支")
    release_finish.add_argument("version", help="发布版本")
    
    # 热修复分支命令
    hotfix_parser = subparsers.add_parser("hotfix", help="热修复分支操作")
    hotfix_subparsers = hotfix_parser.add_subparsers(dest="hotfix_action")
    
    hotfix_start = hotfix_subparsers.add_parser("start", help="开始热修复分支")
    hotfix_start.add_argument("name", help="修复名称")
    
    hotfix_finish = hotfix_subparsers.add_parser("finish", help="完成热修复分支")
    hotfix_finish.add_argument("name", help="修复名称")
    hotfix_finish.add_argument("version", help="修复版本")
    
    # 状态命令
    status_parser = subparsers.add_parser("status", help="显示分支状态")
    
    # 清理命令
    cleanup_parser = subparsers.add_parser("cleanup", help="清理已合并分支")
    cleanup_parser.add_argument("--dry-run", action="store_true", help="预览模式")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        manager = GitFlowManager(args.project_root)
    except Exception as e:
        print(f"Error: {e}")
        return
    
    if args.command == "init":
        manager.initialize_git_flow()
    
    elif args.command == "feature":
        if args.feature_action == "start":
            manager.create_feature_branch(args.name, args.base)
        elif args.feature_action == "finish":
            manager.finish_feature_branch(args.name, not args.keep)
    
    elif args.command == "layer":
        if args.layer_action == "start":
            manager.create_layer_branch(args.layer, args.feature)
        elif args.layer_action == "sync":
            manager.sync_layer_branches()
    
    elif args.command == "release":
        if args.release_action == "start":
            manager.create_release_branch(args.version)
        elif args.release_action == "finish":
            manager.finish_release_branch(args.version)
    
    elif args.command == "hotfix":
        if args.hotfix_action == "start":
            manager.create_hotfix_branch(args.name)
        elif args.hotfix_action == "finish":
            manager.finish_hotfix_branch(args.name, args.version)
    
    elif args.command == "status":
        branches = manager.get_branch_status()
        
        for branch_type, branch_list in branches.items():
            if branch_list:
                print(f"\n{branch_type.title()} Branches:")
                for branch in branch_list:
                    active_marker = "* " if branch.is_active else "  "
                    print(f"{active_marker}{branch.name} ({branch.last_commit}) - {branch.author}")
    
    elif args.command == "cleanup":
        merged = manager.cleanup_merged_branches(dry_run=args.dry_run)
        if not args.dry_run and merged:
            print(f"Cleaned up {len(merged)} merged branches")


if __name__ == "__main__":
    main()