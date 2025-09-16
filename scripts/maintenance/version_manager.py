"""
版本管理器
基于CZSC Namespace和多库优秀实践的统一版本管理工具

File Version: v1.0
Created Date: 2025-08-29
Author: Claude-Sonnet4 (版本管理专用开发者)
Purpose: 实现CZSC启发的Namespace版本管理和企业级版本控制
Dependencies: pydantic, gitpython, semver, packaging
Status: Development
"""

import os
import re
import json
import yaml
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional, Union, Tuple
from enum import Enum
from dataclasses import dataclass, field, asdict
from packaging import version as pkg_version
import shutil
import tempfile

try:
    import git
    GIT_AVAILABLE = True
except ImportError:
    GIT_AVAILABLE = False
    git = None

try:
    import semver
    SEMVER_AVAILABLE = True
except ImportError:
    SEMVER_AVAILABLE = False
    semver = None

from pydantic import BaseModel, Field, validator


class VersionType(Enum):
    """版本类型枚举"""
    MAJOR = "major"       # 主版本：不兼容的API变更
    MINOR = "minor"       # 次版本：向后兼容的功能增加
    PATCH = "patch"       # 修订版本：向后兼容的问题修正
    PRERELEASE = "prerelease"  # 预发布版本
    BUILD = "build"       # 构建版本


class ReleaseStage(Enum):
    """发布阶段枚举"""
    DEVELOPMENT = "dev"    # 开发版本
    ALPHA = "alpha"        # Alpha版本
    BETA = "beta"          # Beta版本
    RC = "rc"              # Release Candidate
    STABLE = "stable"      # 稳定版本
    LTS = "lts"           # 长期支持版本


class LayerVersion(BaseModel):
    """层级版本信息"""
    layer_name: str = Field(..., description="层级名称")
    version: str = Field(..., description="版本号")
    release_stage: ReleaseStage = Field(ReleaseStage.DEVELOPMENT, description="发布阶段")
    compatibility_version: str = Field(..., description="兼容版本")
    last_modified: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    dependencies: Dict[str, str] = Field(default_factory=dict, description="依赖版本")
    breaking_changes: List[str] = Field(default_factory=list, description="破坏性变更")
    
    @validator('version')
    def validate_version(cls, v):
        """验证版本号格式"""
        if SEMVER_AVAILABLE:
            try:
                semver.VersionInfo.parse(v)
            except ValueError:
                # 如果不是标准语义化版本，尝试解析为简单版本
                if not re.match(r'^\d+\.\d+\.\d+', v):
                    raise ValueError(f"Invalid version format: {v}")
        return v


@dataclass
class VersionSnapshot:
    """版本快照"""
    timestamp: datetime
    commit_hash: Optional[str]
    branch: str
    layer_versions: Dict[str, LayerVersion]
    global_version: str
    release_notes: str = ""
    author: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "timestamp": self.timestamp.isoformat(),
            "commit_hash": self.commit_hash,
            "branch": self.branch,
            "layer_versions": {k: v.dict() for k, v in self.layer_versions.items()},
            "global_version": self.global_version,
            "release_notes": self.release_notes,
            "author": self.author
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'VersionSnapshot':
        """从字典创建"""
        return cls(
            timestamp=datetime.fromisoformat(data["timestamp"]),
            commit_hash=data["commit_hash"],
            branch=data["branch"],
            layer_versions={k: LayerVersion(**v) for k, v in data["layer_versions"].items()},
            global_version=data["global_version"],
            release_notes=data.get("release_notes", ""),
            author=data.get("author", "")
        )


class NamespaceVersionManager:
    """命名空间版本管理器 - 基于CZSC设计理念"""
    
    def __init__(self, project_root: Path):
        self.project_root = Path(project_root)
        self.version_file = self.project_root / ".version.yaml"
        self.history_dir = self.project_root / ".version_history"
        self.history_dir.mkdir(exist_ok=True)
        
        # Git仓库
        self.repo = None
        if GIT_AVAILABLE and (self.project_root / ".git").exists():
            try:
                self.repo = git.Repo(self.project_root)
            except Exception:
                pass
        
        # 五层架构配置
        self.layers = [
            "L_UI",
            "L_GATEWAY",
            "L_SERVICE",
            "L_ADAPTER",
            "L_STORAGE"
        ]
        
        # 版本信息缓存
        self._current_versions: Optional[Dict[str, LayerVersion]] = None
        self._version_history: List[VersionSnapshot] = []
        
        # 依赖关系映射（下层 -> 上层依赖）
        self.layer_dependencies = {
            "L_STORAGE": [],
            "L_ADAPTER": ["L_STORAGE"],
            "L_SERVICE": ["L_ADAPTER", "L_STORAGE"],
            "L_GATEWAY": ["L_SERVICE"],
            "L_UI": ["L_GATEWAY"]
        }
        
    def initialize(self) -> bool:
        """初始化版本管理系统"""
        try:
            # 加载现有版本信息
            if self.version_file.exists():
                self._load_version_info()
            else:
                self._create_initial_versions()
            
            # 加载版本历史
            self._load_version_history()
            
            return True
            
        except Exception as e:
            print(f"Failed to initialize NamespaceVersionManager: {e}")
            return False
    
    def _create_initial_versions(self):
        """创建初始版本信息"""
        self._current_versions = {}
        
        for layer in self.layers:
            self._current_versions[layer] = LayerVersion(
                layer_name=layer,
                version="0.1.0",
                release_stage=ReleaseStage.DEVELOPMENT,
                compatibility_version="0.1.0",
                dependencies={dep: "0.1.0" for dep in self.layer_dependencies[layer]}
            )
        
        self._save_version_info()
    
    def _load_version_info(self):
        """加载版本信息"""
        try:
            with open(self.version_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            
            self._current_versions = {}
            for layer_name, layer_data in data.get('layers', {}).items():
                self._current_versions[layer_name] = LayerVersion(**layer_data)
                
        except Exception as e:
            print(f"Error loading version info: {e}")
            self._create_initial_versions()
    
    def _save_version_info(self):
        """保存版本信息"""
        data = {
            'project_name': 'lianghuakaifa_v2',
            'global_version': self._calculate_global_version(),
            'last_updated': datetime.now(timezone.utc).isoformat(),
            'layers': {name: layer.dict() for name, layer in self._current_versions.items()}
        }
        
        with open(self.version_file, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, default_flow_style=False, allow_unicode=True)
    
    def _load_version_history(self):
        """加载版本历史"""
        self._version_history = []
        
        for history_file in sorted(self.history_dir.glob("*.json")):
            try:
                with open(history_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    snapshot = VersionSnapshot.from_dict(data)
                    self._version_history.append(snapshot)
            except Exception as e:
                print(f"Error loading history file {history_file}: {e}")
    
    def _save_snapshot(self, snapshot: VersionSnapshot):
        """保存版本快照"""
        filename = f"snapshot_{snapshot.timestamp.strftime('%Y%m%d_%H%M%S')}.json"
        filepath = self.history_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(snapshot.to_dict(), f, indent=2, ensure_ascii=False)
        
        self._version_history.append(snapshot)
    
    def _calculate_global_version(self) -> str:
        """计算全局版本号"""
        if not self._current_versions:
            return "0.1.0"
        
        # 找到最高的版本号作为全局版本
        versions = [pkg_version.parse(layer.version) for layer in self._current_versions.values()]
        max_version = max(versions)
        return str(max_version)
    
    def get_layer_version(self, layer_name: str) -> Optional[LayerVersion]:
        """获取层级版本"""
        return self._current_versions.get(layer_name) if self._current_versions else None
    
    def get_all_versions(self) -> Dict[str, LayerVersion]:
        """获取所有层级版本"""
        return self._current_versions.copy() if self._current_versions else {}
    
    def bump_version(self, layer_name: str, version_type: VersionType, 
                    prerelease_tag: Optional[str] = None,
                    release_notes: str = "") -> bool:
        """升级版本号"""
        
        if not self._current_versions or layer_name not in self._current_versions:
            return False
        
        try:
            current = self._current_versions[layer_name]
            old_version = current.version
            
            # 解析当前版本
            if SEMVER_AVAILABLE:
                ver = semver.VersionInfo.parse(current.version)
                
                if version_type == VersionType.MAJOR:
                    new_ver = ver.bump_major()
                elif version_type == VersionType.MINOR:
                    new_ver = ver.bump_minor()
                elif version_type == VersionType.PATCH:
                    new_ver = ver.bump_patch()
                elif version_type == VersionType.PRERELEASE:
                    new_ver = ver.bump_prerelease(prerelease_tag or "dev")
                else:
                    return False
                
                new_version = str(new_ver)
            else:
                # 简单版本号处理
                parts = old_version.split('.')
                major, minor, patch = int(parts[0]), int(parts[1]), int(parts[2]) if len(parts) > 2 else 0
                
                if version_type == VersionType.MAJOR:
                    major += 1
                    minor = 0 
                    patch = 0
                elif version_type == VersionType.MINOR:
                    minor += 1
                    patch = 0
                elif version_type == VersionType.PATCH:
                    patch += 1
                
                new_version = f"{major}.{minor}.{patch}"
            
            # 更新版本信息
            current.version = new_version
            current.last_modified = datetime.now(timezone.utc)
            
            # 检查依赖兼容性
            self._check_compatibility(layer_name, version_type)
            
            # 保存版本信息
            self._save_version_info()
            
            # 创建版本快照
            self._create_snapshot(f"Bump {layer_name} version: {old_version} -> {new_version}", release_notes)
            
            print(f"Successfully bumped {layer_name} version: {old_version} -> {new_version}")
            return True
            
        except Exception as e:
            print(f"Error bumping version for {layer_name}: {e}")
            return False
    
    def _check_compatibility(self, changed_layer: str, version_type: VersionType):
        """检查兼容性并更新依赖版本"""
        
        # 如果是主版本更新，需要更新依赖此层的其他层
        if version_type == VersionType.MAJOR:
            new_version = self._current_versions[changed_layer].version
            
            # 找到依赖此层的其他层
            dependent_layers = []
            for layer, deps in self.layer_dependencies.items():
                if changed_layer in deps:
                    dependent_layers.append(layer)
            
            # 更新依赖版本
            for dep_layer in dependent_layers:
                if dep_layer in self._current_versions:
                    self._current_versions[dep_layer].dependencies[changed_layer] = new_version
                    
                    # 记录破坏性变更
                    breaking_change = f"Dependency {changed_layer} updated to {new_version} (breaking change)"
                    if breaking_change not in self._current_versions[dep_layer].breaking_changes:
                        self._current_versions[dep_layer].breaking_changes.append(breaking_change)
    
    def _create_snapshot(self, message: str, release_notes: str = ""):
        """创建版本快照"""
        
        commit_hash = None
        branch = "unknown"
        author = "system"
        
        if self.repo:
            try:
                commit_hash = self.repo.head.commit.hexsha
                branch = self.repo.active_branch.name
                author = f"{self.repo.head.commit.author.name} <{self.repo.head.commit.author.email}>"
            except Exception:
                pass
        
        snapshot = VersionSnapshot(
            timestamp=datetime.now(timezone.utc),
            commit_hash=commit_hash,
            branch=branch,
            layer_versions=self._current_versions.copy(),
            global_version=self._calculate_global_version(),
            release_notes=release_notes or message,
            author=author
        )
        
        self._save_snapshot(snapshot)
    
    def create_release(self, release_version: str, release_stage: ReleaseStage, 
                      release_notes: str = "") -> bool:
        """创建发布版本"""
        
        try:
            # 更新所有层的发布阶段
            for layer in self._current_versions.values():
                layer.release_stage = release_stage
                layer.last_modified = datetime.now(timezone.utc)
            
            # 如果指定了发布版本，更新全局版本
            if release_version:
                # 可以选择更新所有层或仅更新全局版本
                pass
            
            # 保存版本信息
            self._save_version_info()
            
            # 创建发布快照
            self._create_snapshot(f"Create release {release_version} ({release_stage.value})", release_notes)
            
            # 如果有Git仓库，创建标签
            if self.repo and release_version:
                try:
                    self.repo.create_tag(f"v{release_version}", message=f"Release {release_version}\n\n{release_notes}")
                    print(f"Created Git tag: v{release_version}")
                except Exception as e:
                    print(f"Warning: Failed to create Git tag: {e}")
            
            print(f"Successfully created release {release_version} ({release_stage.value})")
            return True
            
        except Exception as e:
            print(f"Error creating release: {e}")
            return False
    
    def rollback_to_snapshot(self, snapshot_index: int) -> bool:
        """回滚到指定快照"""
        
        if not 0 <= snapshot_index < len(self._version_history):
            print(f"Invalid snapshot index: {snapshot_index}")
            return False
        
        try:
            target_snapshot = self._version_history[snapshot_index]
            
            # 恢复版本信息
            self._current_versions = target_snapshot.layer_versions.copy()
            
            # 保存回滚后的版本信息
            self._save_version_info()
            
            # 创建回滚快照
            self._create_snapshot(f"Rollback to snapshot {snapshot_index} ({target_snapshot.timestamp})")
            
            print(f"Successfully rolled back to snapshot {snapshot_index}")
            return True
            
        except Exception as e:
            print(f"Error rolling back to snapshot: {e}")
            return False
    
    def get_version_history(self) -> List[VersionSnapshot]:
        """获取版本历史"""
        return self._version_history.copy()
    
    def get_compatibility_matrix(self) -> Dict[str, Dict[str, str]]:
        """获取兼容性矩阵"""
        matrix = {}
        
        for layer_name, layer in self._current_versions.items():
            matrix[layer_name] = {
                "current_version": layer.version,
                "compatibility_version": layer.compatibility_version,
                "dependencies": layer.dependencies.copy()
            }
        
        return matrix
    
    def validate_dependencies(self) -> List[str]:
        """验证依赖关系"""
        errors = []
        
        for layer_name, layer in self._current_versions.items():
            for dep_name, dep_version in layer.dependencies.items():
                if dep_name not in self._current_versions:
                    errors.append(f"{layer_name}: Unknown dependency {dep_name}")
                    continue
                
                actual_version = self._current_versions[dep_name].version
                
                # 简单版本兼容性检查
                try:
                    if SEMVER_AVAILABLE:
                        dep_ver = semver.VersionInfo.parse(dep_version)
                        actual_ver = semver.VersionInfo.parse(actual_version)
                        
                        # 检查主版本兼容性
                        if dep_ver.major != actual_ver.major:
                            errors.append(f"{layer_name}: Incompatible dependency {dep_name} "
                                        f"(required: {dep_version}, actual: {actual_version})")
                    else:
                        # 简单字符串比较
                        if dep_version != actual_version:
                            errors.append(f"{layer_name}: Version mismatch for dependency {dep_name} "
                                        f"(required: {dep_version}, actual: {actual_version})")
                            
                except Exception as e:
                    errors.append(f"{layer_name}: Error validating dependency {dep_name}: {e}")
        
        return errors
    
    def export_version_info(self, output_file: Path, format: str = "yaml") -> bool:
        """导出版本信息"""
        try:
            data = {
                "project": "lianghuakaifa_v2",
                "global_version": self._calculate_global_version(),
                "export_timestamp": datetime.now(timezone.utc).isoformat(),
                "layers": {name: layer.dict() for name, layer in self._current_versions.items()},
                "compatibility_matrix": self.get_compatibility_matrix(),
                "validation_errors": self.validate_dependencies()
            }
            
            with open(output_file, 'w', encoding='utf-8') as f:
                if format.lower() == "json":
                    json.dump(data, f, indent=2, ensure_ascii=False, default=str)
                else:  # yaml
                    yaml.dump(data, f, default_flow_style=False, allow_unicode=True)
            
            print(f"Version info exported to {output_file}")
            return True
            
        except Exception as e:
            print(f"Error exporting version info: {e}")
            return False
    
    def cleanup_old_snapshots(self, keep_count: int = 50):
        """清理旧的版本快照"""
        try:
            snapshot_files = sorted(self.history_dir.glob("*.json"))
            
            if len(snapshot_files) > keep_count:
                files_to_remove = snapshot_files[:-keep_count]
                
                for file_path in files_to_remove:
                    file_path.unlink()
                    print(f"Removed old snapshot: {file_path.name}")
                
                # 重新加载历史
                self._load_version_history()
                
                print(f"Cleaned up {len(files_to_remove)} old snapshots, kept {keep_count} recent ones")
            
        except Exception as e:
            print(f"Error cleaning up snapshots: {e}")


# 命令行接口
def main():
    """命令行主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="lianghuakaifa_v2 版本管理工具")
    parser.add_argument("--project-root", type=Path, default=".", help="项目根目录")
    
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    # 初始化命令
    init_parser = subparsers.add_parser("init", help="初始化版本管理")
    
    # 版本信息命令
    info_parser = subparsers.add_parser("info", help="显示版本信息")
    info_parser.add_argument("--layer", help="显示指定层的版本")
    
    # 升级版本命令
    bump_parser = subparsers.add_parser("bump", help="升级版本")
    bump_parser.add_argument("layer", help="层名称")
    bump_parser.add_argument("type", choices=["major", "minor", "patch", "prerelease"], help="版本类型")
    bump_parser.add_argument("--notes", default="", help="发布说明")
    
    # 创建发布命令
    release_parser = subparsers.add_parser("release", help="创建发布")
    release_parser.add_argument("version", help="发布版本")
    release_parser.add_argument("--stage", choices=["alpha", "beta", "rc", "stable", "lts"], 
                              default="stable", help="发布阶段")
    release_parser.add_argument("--notes", default="", help="发布说明")
    
    # 历史命令
    history_parser = subparsers.add_parser("history", help="显示版本历史")
    history_parser.add_argument("--limit", type=int, default=10, help="显示数量限制")
    
    # 验证命令
    validate_parser = subparsers.add_parser("validate", help="验证依赖关系")
    
    # 导出命令
    export_parser = subparsers.add_parser("export", help="导出版本信息")
    export_parser.add_argument("output", type=Path, help="输出文件")
    export_parser.add_argument("--format", choices=["yaml", "json"], default="yaml", help="输出格式")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # 创建版本管理器
    manager = NamespaceVersionManager(args.project_root)
    
    if args.command == "init":
        if manager.initialize():
            print("版本管理系统初始化成功")
        else:
            print("版本管理系统初始化失败")
        return
    
    # 其他命令需要先初始化
    if not manager.initialize():
        print("错误：无法初始化版本管理系统")
        return
    
    if args.command == "info":
        if args.layer:
            layer_version = manager.get_layer_version(args.layer)
            if layer_version:
                print(f"{args.layer}: {layer_version.version} ({layer_version.release_stage.value})")
            else:
                print(f"未找到层级: {args.layer}")
        else:
            versions = manager.get_all_versions()
            print(f"全局版本: {manager._calculate_global_version()}")
            print("层级版本:")
            for layer_name, layer_version in versions.items():
                print(f"  {layer_name}: {layer_version.version} ({layer_version.release_stage.value})")
    
    elif args.command == "bump":
        version_type = VersionType(args.type)
        if manager.bump_version(args.layer, version_type, release_notes=args.notes):
            print(f"成功升级 {args.layer} 版本")
        else:
            print(f"升级 {args.layer} 版本失败")
    
    elif args.command == "release":
        release_stage = ReleaseStage(args.stage)
        if manager.create_release(args.version, release_stage, args.notes):
            print(f"成功创建发布 {args.version}")
        else:
            print(f"创建发布 {args.version} 失败")
    
    elif args.command == "history":
        history = manager.get_version_history()
        for i, snapshot in enumerate(reversed(history[-args.limit:])):
            print(f"{len(history)-i-1}: {snapshot.timestamp.strftime('%Y-%m-%d %H:%M:%S')} "
                  f"- {snapshot.global_version} ({snapshot.branch})")
            if snapshot.release_notes:
                print(f"    {snapshot.release_notes}")
    
    elif args.command == "validate":
        errors = manager.validate_dependencies()
        if errors:
            print("发现依赖关系错误:")
            for error in errors:
                print(f"  - {error}")
        else:
            print("依赖关系验证通过")
    
    elif args.command == "export":
        if manager.export_version_info(args.output, args.format):
            print(f"版本信息已导出到 {args.output}")
        else:
            print("导出版本信息失败")


if __name__ == "__main__":
    main()