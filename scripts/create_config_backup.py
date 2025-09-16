#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: create_config_backup.py
Author: 多专家决策系统 - 配置安全专家
Created: 2025-08-31
Version: v1.0

Description:
    配置文件完整备份工具 - 专家建议的P0级安全准备
    
    核心功能:
    - 自动发现所有配置文件
    - 创建时间戳备份目录
    - 完整备份配置和依赖文件
    - 生成备份清单和恢复脚本
    - 验证备份完整性
"""

import os
import sys
import shutil
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import hashlib
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ConfigBackupManager:
    """配置备份管理器"""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.backup_root = project_root / "config_backup"
        self.backup_dir = self.backup_root / f"backup_{self.timestamp}"
        
        self.backup_manifest = {
            "timestamp": datetime.now().isoformat(),
            "backup_id": self.timestamp,
            "project_root": str(project_root),
            "backup_directory": str(self.backup_dir),
            "files_backed_up": [],
            "directories_backed_up": [],
            "file_hashes": {},
            "total_files": 0,
            "total_size_bytes": 0,
            "backup_status": "in_progress"
        }
    
    def discover_config_files(self) -> List[Path]:
        """发现所有配置文件"""
        logger.info("🔍 发现项目中的所有配置文件...")
        
        config_files = []
        
        # 配置文件模式
        config_patterns = [
            "**/*config*.py",
            "**/*settings*.py",
            "**/config.json",
            "**/settings.json",
            "**/*.yaml",
            "**/*.yml",
            "**/.env*",
            "**/requirements*.txt",
            "**/docker-compose*.yml",
            "**/Dockerfile*"
        ]
        
        # 排除模式
        exclude_patterns = [
            "__pycache__",
            "*.pyc", 
            ".git",
            "node_modules",
            ".venv",
            "venv",
            "tests/__pycache__",
            "*.egg-info"
        ]
        
        for pattern in config_patterns:
            for file_path in self.project_root.rglob(pattern):
                if file_path.is_file():
                    # 检查是否应该排除
                    should_exclude = False
                    for exclude_pattern in exclude_patterns:
                        if exclude_pattern in str(file_path):
                            should_exclude = True
                            break
                    
                    if not should_exclude:
                        config_files.append(file_path)
        
        # 去重并排序
        config_files = sorted(list(set(config_files)))
        logger.info(f"发现 {len(config_files)} 个配置相关文件")
        
        return config_files
    
    def calculate_file_hash(self, file_path: Path) -> str:
        """计算文件哈希值"""
        hash_md5 = hashlib.md5()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception as e:
            logger.warning(f"无法计算文件哈希 {file_path}: {e}")
            return ""
    
    def backup_file(self, source_file: Path) -> bool:
        """备份单个文件"""
        try:
            # 计算相对路径
            rel_path = source_file.relative_to(self.project_root)
            backup_file = self.backup_dir / rel_path
            
            # 创建目标目录
            backup_file.parent.mkdir(parents=True, exist_ok=True)
            
            # 复制文件
            shutil.copy2(source_file, backup_file)
            
            # 记录文件信息
            file_info = {
                "source_path": str(source_file),
                "backup_path": str(backup_file),
                "relative_path": str(rel_path),
                "file_size": source_file.stat().st_size,
                "modified_time": datetime.fromtimestamp(source_file.stat().st_mtime).isoformat(),
                "hash": self.calculate_file_hash(source_file)
            }
            
            self.backup_manifest["files_backed_up"].append(file_info)
            self.backup_manifest["file_hashes"][str(rel_path)] = file_info["hash"]
            self.backup_manifest["total_size_bytes"] += file_info["file_size"]
            
            return True
            
        except Exception as e:
            logger.error(f"备份文件失败 {source_file}: {e}")
            return False
    
    def backup_directory(self, source_dir: Path, dir_name: str) -> bool:
        """备份整个目录"""
        try:
            if not source_dir.exists():
                logger.warning(f"目录不存在: {source_dir}")
                return False
            
            backup_target = self.backup_dir / dir_name
            shutil.copytree(source_dir, backup_target, ignore=shutil.ignore_patterns(
                "__pycache__", "*.pyc", ".git", "node_modules", ".venv"
            ))
            
            self.backup_manifest["directories_backed_up"].append({
                "source_path": str(source_dir),
                "backup_path": str(backup_target),
                "directory_name": dir_name
            })
            
            logger.info(f"✅ 目录备份完成: {dir_name}")
            return True
            
        except Exception as e:
            logger.error(f"备份目录失败 {source_dir}: {e}")
            return False
    
    def create_full_backup(self) -> bool:
        """创建完整备份"""
        logger.info("📦 开始创建配置文件完整备份...")
        
        try:
            # 创建备份目录
            self.backup_dir.mkdir(parents=True, exist_ok=True)
            
            # 发现配置文件
            config_files = self.discover_config_files()
            self.backup_manifest["total_files"] = len(config_files)
            
            # 备份配置文件
            success_count = 0
            for config_file in config_files:
                if self.backup_file(config_file):
                    success_count += 1
            
            # 备份关键目录
            critical_directories = [
                ("config", "config_directory"),
                ("scripts", "scripts_directory"),
                ("shared", "shared_directory")
            ]
            
            for dir_name, backup_name in critical_directories:
                source_dir = self.project_root / dir_name
                if source_dir.exists():
                    self.backup_directory(source_dir, backup_name)
            
            # 更新备份状态
            self.backup_manifest["backup_status"] = "completed"
            self.backup_manifest["success_rate"] = f"{success_count}/{len(config_files)}"
            
            logger.info(f"✅ 备份完成: {success_count}/{len(config_files)} 个文件")
            logger.info(f"备份大小: {self.backup_manifest['total_size_bytes'] / 1024 / 1024:.2f} MB")
            
            return success_count == len(config_files)
            
        except Exception as e:
            logger.error(f"创建备份失败: {e}")
            self.backup_manifest["backup_status"] = "failed"
            self.backup_manifest["error"] = str(e)
            return False
    
    def save_manifest(self) -> Path:
        """保存备份清单"""
        manifest_file = self.backup_dir / "backup_manifest.json"
        
        try:
            with open(manifest_file, 'w', encoding='utf-8') as f:
                json.dump(self.backup_manifest, f, indent=2, ensure_ascii=False)
            
            logger.info(f"📋 备份清单已保存: {manifest_file}")
            return manifest_file
            
        except Exception as e:
            logger.error(f"保存备份清单失败: {e}")
            raise
    
    def create_rollback_script(self) -> Path:
        """创建回滚脚本"""
        rollback_script = self.backup_dir / "emergency_rollback.py"
        
        rollback_content = f'''#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
自动生成的紧急回滚脚本
备份时间: {self.backup_manifest['timestamp']}
备份ID: {self.backup_manifest['backup_id']}
"""

import os
import sys
import shutil
import json
from pathlib import Path
from datetime import datetime

def emergency_rollback():
    """紧急回滚函数"""
    print("🚨 开始紧急配置回滚...")
    
    # 加载备份清单
    backup_dir = Path(__file__).parent
    manifest_file = backup_dir / "backup_manifest.json"
    
    if not manifest_file.exists():
        print("❌ 未找到备份清单文件")
        return False
    
    with open(manifest_file, 'r', encoding='utf-8') as f:
        manifest = json.load(f)
    
    project_root = Path("{str(self.project_root)}")
    success_count = 0
    
    # 恢复文件
    for file_info in manifest["files_backed_up"]:
        try:
            source = Path(file_info["backup_path"])
            target = Path(file_info["source_path"])
            
            if source.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                success_count += 1
                print(f"✅ 恢复: {{file_info['relative_path']}}")
            else:
                print(f"⚠️  备份文件不存在: {{source}}")
                
        except Exception as e:
            print(f"❌ 恢复失败 {{file_info['relative_path']}}: {{e}}")
    
    # 恢复目录
    for dir_info in manifest["directories_backed_up"]:
        try:
            source = Path(dir_info["backup_path"])
            target = Path(dir_info["source_path"])
            
            if source.exists():
                if target.exists():
                    shutil.rmtree(target)
                shutil.copytree(source, target)
                print(f"✅ 恢复目录: {{dir_info['directory_name']}}")
                
        except Exception as e:
            print(f"❌ 恢复目录失败 {{dir_info['directory_name']}}: {{e}}")
    
    total_files = len(manifest["files_backed_up"])
    print(f"🎉 回滚完成: {{success_count}}/{{total_files}} 个文件")
    print(f"备份时间: {{manifest['timestamp']}}")
    
    return success_count == total_files

if __name__ == "__main__":
    try:
        start_time = datetime.now()
        success = emergency_rollback()
        duration = (datetime.now() - start_time).total_seconds()
        
        print(f"⏱️  回滚耗时: {{duration:.2f}} 秒")
        
        if success:
            print("✅ 紧急回滚成功")
            sys.exit(0)
        else:
            print("❌ 紧急回滚部分失败")
            sys.exit(1)
            
    except Exception as e:
        print(f"❌ 紧急回滚异常: {{e}}")
        sys.exit(1)
'''
        
        try:
            with open(rollback_script, 'w', encoding='utf-8') as f:
                f.write(rollback_content)
            
            # 设置执行权限
            rollback_script.chmod(0o755)
            
            logger.info(f"🔄 回滚脚本已创建: {rollback_script}")
            return rollback_script
            
        except Exception as e:
            logger.error(f"创建回滚脚本失败: {e}")
            raise
    
    def verify_backup_integrity(self) -> bool:
        """验证备份完整性"""
        logger.info("🔍 验证备份完整性...")
        
        try:
            verification_results = {
                "files_verified": 0,
                "files_missing": 0,
                "hash_mismatches": 0,
                "verification_passed": False
            }
            
            for file_info in self.backup_manifest["files_backed_up"]:
                backup_path = Path(file_info["backup_path"])
                
                if not backup_path.exists():
                    verification_results["files_missing"] += 1
                    logger.warning(f"备份文件缺失: {backup_path}")
                    continue
                
                # 验证哈希值
                current_hash = self.calculate_file_hash(backup_path)
                expected_hash = file_info["hash"]
                
                if current_hash != expected_hash:
                    verification_results["hash_mismatches"] += 1
                    logger.warning(f"文件哈希不匹配: {backup_path}")
                else:
                    verification_results["files_verified"] += 1
            
            # 判断验证是否通过
            total_files = len(self.backup_manifest["files_backed_up"])
            verification_results["verification_passed"] = (
                verification_results["files_verified"] == total_files and
                verification_results["files_missing"] == 0 and
                verification_results["hash_mismatches"] == 0
            )
            
            # 保存验证结果
            verification_file = self.backup_dir / "verification_results.json"
            with open(verification_file, 'w', encoding='utf-8') as f:
                json.dump(verification_results, f, indent=2, ensure_ascii=False)
            
            if verification_results["verification_passed"]:
                logger.info("✅ 备份完整性验证通过")
            else:
                logger.warning(f"⚠️  备份完整性验证失败: "
                              f"缺失{verification_results['files_missing']}个文件, "
                              f"{verification_results['hash_mismatches']}个哈希不匹配")
            
            return verification_results["verification_passed"]
            
        except Exception as e:
            logger.error(f"备份完整性验证失败: {e}")
            return False
    
    def generate_backup_report(self) -> str:
        """生成备份报告"""
        report_content = f"""
# 配置文件备份报告

## 基本信息
- **备份时间**: {self.backup_manifest['timestamp']}
- **备份ID**: {self.backup_manifest['backup_id']}
- **项目根目录**: {self.backup_manifest['project_root']}
- **备份目录**: {self.backup_manifest['backup_directory']}

## 备份统计
- **备份文件总数**: {self.backup_manifest['total_files']}
- **备份成功率**: {self.backup_manifest.get('success_rate', 'N/A')}
- **备份总大小**: {self.backup_manifest['total_size_bytes'] / 1024 / 1024:.2f} MB
- **备份状态**: {self.backup_manifest['backup_status']}

## 备份目录
{chr(10).join(f"- {dir_info['directory_name']}: {dir_info['source_path']}" for dir_info in self.backup_manifest['directories_backed_up'])}

## 关键文件备份
{chr(10).join(f"- {file_info['relative_path']} ({file_info['file_size']} bytes)" for file_info in self.backup_manifest['files_backed_up'][:20])}
{"... (更多文件请查看 backup_manifest.json)" if len(self.backup_manifest['files_backed_up']) > 20 else ""}

## 使用说明

### 紧急回滚
如果配置迁移过程中出现问题，可以使用以下命令快速回滚：

```bash
cd {self.backup_dir}
python emergency_rollback.py
```

### 手动恢复特定文件
```bash
# 查看备份清单
cat backup_manifest.json

# 手动复制特定文件
cp backup_path/to/config/file original_path/to/config/file
```

### 验证备份完整性
```bash
# 验证结果已保存在 verification_results.json
cat verification_results.json
```

## 安全提示
1. 备份目录包含敏感配置信息，请妥善保管
2. 定期清理过期备份，建议保留最近3个备份
3. 重要备份建议异地存储或云存储
4. 回滚前建议先停止相关服务

---
*备份报告生成时间: {datetime.now().isoformat()}*
"""
        
        report_file = self.backup_dir / "backup_report.md"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        return str(report_file)

def main():
    """主函数"""
    project_root = Path(__file__).parent.parent
    
    print("📦 启动配置文件备份工具")
    print(f"项目根目录: {project_root}")
    print("="*60)
    
    backup_manager = ConfigBackupManager(project_root)
    
    try:
        # 创建完整备份
        if backup_manager.create_full_backup():
            print("✅ 配置文件备份成功")
        else:
            print("⚠️  配置文件备份部分失败")
        
        # 保存备份清单
        manifest_file = backup_manager.save_manifest()
        
        # 创建回滚脚本
        rollback_script = backup_manager.create_rollback_script()
        
        # 验证备份完整性
        integrity_ok = backup_manager.verify_backup_integrity()
        
        # 生成备份报告
        report_file = backup_manager.generate_backup_report()
        
        print("="*60)
        print("📋 备份完成摘要:")
        print(f"📁 备份目录: {backup_manager.backup_dir}")
        print(f"📄 备份清单: {manifest_file}")
        print(f"🔄 回滚脚本: {rollback_script}")
        print(f"📊 备份报告: {report_file}")
        print(f"🔍 完整性验证: {'✅ 通过' if integrity_ok else '❌ 失败'}")
        print()
        print("🚀 现在可以安全地进行配置迁移！")
        print("🚨 如有问题，使用以下命令快速回滚：")
        print(f"   python {rollback_script}")
        
        return 0 if integrity_ok else 1
        
    except Exception as e:
        logger.error(f"备份过程异常: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())