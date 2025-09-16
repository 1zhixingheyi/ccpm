#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
数据清理工具
功能：清理Claude对话管理系统的历史数据和临时文件
位置：scripts目录下的数据清理工具
"""

import json
import os
import sys
import shutil
from datetime import datetime, timedelta
from pathlib import Path
import argparse
from typing import Dict, List, Any, Optional

class DataCleanup:
    def __init__(self):
        self.base_dir = Path(__file__).parent.parent  # Claude对话历史整理目录
        self.cleanup_log_file = self.base_dir / "cleanup_log.json"
        
        # 可清理的目录和文件模式
        self.cleanup_targets = {
            "analysis_output": {
                "path": self.base_dir / "output_directories" / "analysis_output",
                "pattern": ["*.json", "*.md"],
                "keep_days": 30,
                "description": "对话分析输出文件"
            },
            "project_reports": {
                "path": self.base_dir / "output_directories" / "project_reports",
                "pattern": ["*.json", "*.md"],
                "keep_days": 60,
                "description": "项目报告文件"
            },
            "comprehensive_reports": {
                "path": self.base_dir / "output_directories" / "comprehensive_reports", 
                "pattern": ["*.json", "*.md"],
                "keep_days": 90,
                "description": "综合分析报告"
            },
            "neo4j_reports": {
                "path": self.base_dir / "output_directories" / "neo4j_reports",
                "pattern": ["*.json", "*.md"],
                "keep_days": 30,
                "description": "Neo4j知识图谱报告"
            },
            "config_backups": {
                "path": self.base_dir,
                "pattern": ["*_backup_*.json"],
                "keep_days": 30,
                "description": "配置文件备份"
            },
            "temp_files": {
                "path": self.base_dir,
                "pattern": ["*.tmp", "*.temp", "*~"],
                "keep_days": 1,
                "description": "临时文件"
            }
        }
    
    def get_file_age_days(self, file_path: Path) -> int:
        """获取文件年龄（天数）"""
        try:
            file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
            return (datetime.now() - file_time).days
        except:
            return 0
    
    def scan_cleanup_candidates(self, keep_days: int = None) -> Dict:
        """扫描可清理的文件"""
        candidates = {
            "total_files": 0,
            "total_size": 0,
            "categories": {}
        }
        
        for category, config in self.cleanup_targets.items():
            target_path = config["path"]
            patterns = config["pattern"]
            category_keep_days = keep_days if keep_days else config["keep_days"]
            
            category_info = {
                "files": [],
                "count": 0,
                "size": 0,
                "description": config["description"]
            }
            
            if not target_path.exists():
                candidates["categories"][category] = category_info
                continue
            
            # 扫描匹配的文件
            for pattern in patterns:
                for file_path in target_path.glob(pattern):
                    if file_path.is_file():
                        file_age = self.get_file_age_days(file_path)
                        
                        if file_age > category_keep_days:
                            try:
                                file_size = file_path.stat().st_size
                                category_info["files"].append({
                                    "path": str(file_path),
                                    "age_days": file_age,
                                    "size": file_size,
                                    "modified": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
                                })
                                category_info["count"] += 1
                                category_info["size"] += file_size
                            except:
                                continue
            
            candidates["categories"][category] = category_info
            candidates["total_files"] += category_info["count"]
            candidates["total_size"] += category_info["size"]
        
        return candidates
    
    def create_backup(self, files_to_clean: List[str]) -> Optional[str]:
        """创建清理前的备份"""
        if not files_to_clean:
            return None
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_dir = self.base_dir / f"cleanup_backup_{timestamp}"
        
        try:
            backup_dir.mkdir(exist_ok=True)
            
            for file_path in files_to_clean:
                source_path = Path(file_path)
                if source_path.exists() and source_path.is_file():
                    # 保持相对路径结构
                    relative_path = source_path.relative_to(self.base_dir)
                    backup_file_path = backup_dir / relative_path
                    
                    # 创建父目录
                    backup_file_path.parent.mkdir(parents=True, exist_ok=True)
                    
                    # 复制文件
                    shutil.copy2(source_path, backup_file_path)
            
            print(f"✅ 备份创建完成: {backup_dir}")
            return str(backup_dir)
            
        except Exception as e:
            print(f"❌ 备份创建失败: {e}")
            return None
    
    def perform_cleanup(self, candidates: Dict, create_backup: bool = True) -> Dict:
        """执行清理操作"""
        cleanup_result = {
            "timestamp": datetime.now().isoformat(),
            "backup_created": False,
            "backup_path": "",
            "cleaned_categories": {},
            "total_cleaned": 0,
            "total_size_freed": 0,
            "errors": []
        }
        
        # 收集所有要清理的文件
        all_files_to_clean = []
        for category, info in candidates["categories"].items():
            for file_info in info["files"]:
                all_files_to_clean.append(file_info["path"])
        
        # 创建备份
        if create_backup and all_files_to_clean:
            backup_path = self.create_backup(all_files_to_clean)
            if backup_path:
                cleanup_result["backup_created"] = True
                cleanup_result["backup_path"] = backup_path
        
        # 执行清理
        for category, info in candidates["categories"].items():
            category_result = {
                "cleaned_count": 0,
                "size_freed": 0,
                "failed_files": []
            }
            
            for file_info in info["files"]:
                file_path = Path(file_info["path"])
                try:
                    if file_path.exists():
                        file_size = file_info["size"]
                        file_path.unlink()  # 删除文件
                        
                        category_result["cleaned_count"] += 1
                        category_result["size_freed"] += file_size
                        cleanup_result["total_cleaned"] += 1
                        cleanup_result["total_size_freed"] += file_size
                        
                except Exception as e:
                    category_result["failed_files"].append({
                        "path": str(file_path),
                        "error": str(e)
                    })
                    cleanup_result["errors"].append(f"清理失败: {file_path} - {e}")
            
            cleanup_result["cleaned_categories"][category] = category_result
        
        return cleanup_result
    
    def format_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} TB"
    
    def show_cleanup_preview(self, candidates: Dict):
        """显示清理预览"""
        print("🧹 数据清理预览")
        print("=" * 50)
        print(f"📍 系统位置: {self.base_dir}")
        print()
        
        if candidates["total_files"] == 0:
            print("✨ 没有找到需要清理的文件")
            return
        
        print(f"📊 总计: {candidates['total_files']} 个文件, {self.format_size(candidates['total_size'])}")
        print()
        
        for category, info in candidates["categories"].items():
            if info["count"] > 0:
                print(f"📁 {info['description']}:")
                print(f"   文件数量: {info['count']}")
                print(f"   占用空间: {self.format_size(info['size'])}")
                
                # 显示最老的几个文件
                sorted_files = sorted(info["files"], key=lambda x: x["age_days"], reverse=True)
                print("   最老文件:")
                for file_info in sorted_files[:3]:
                    file_name = Path(file_info["path"]).name
                    print(f"     - {file_name} ({file_info['age_days']}天前, {self.format_size(file_info['size'])})")
                
                if len(sorted_files) > 3:
                    print(f"     ... 还有 {len(sorted_files) - 3} 个文件")
                print()
    
    def interactive_cleanup(self):
        """交互式清理"""
        print("🧹 交互式数据清理")
        print(f"📍 系统位置: {self.base_dir}")
        print("=" * 40)
        
        # 获取保留天数
        keep_days_input = input("请输入数据保留天数 (默认按类别设置): ").strip()
        keep_days = None
        if keep_days_input.isdigit():
            keep_days = int(keep_days_input)
        
        # 扫描文件
        print("🔍 正在扫描可清理的文件...")
        candidates = self.scan_cleanup_candidates(keep_days)
        
        # 显示预览
        self.show_cleanup_preview(candidates)
        
        if candidates["total_files"] == 0:
            return
        
        # 确认清理
        print("\n清理选项:")
        print("1. 全部清理")
        print("2. 按类别选择清理")
        print("0. 取消")
        
        choice = input("\n请选择 (0-2): ").strip()
        
        if choice == "1":
            # 确认操作
            confirm = input(f"\n确认清理 {candidates['total_files']} 个文件? (y/N): ").strip().lower()
            if confirm == 'y':
                # 是否创建备份
                backup_choice = input("清理前创建备份? (Y/n): ").strip().lower()
                create_backup = backup_choice != 'n'
                
                print("🚀 开始清理...")
                result = self.perform_cleanup(candidates, create_backup)
                self.show_cleanup_result(result)
                self.log_cleanup_operation(result)
            else:
                print("操作已取消")
                
        elif choice == "2":
            # 按类别选择
            selected_categories = {}
            
            for category, info in candidates["categories"].items():
                if info["count"] > 0:
                    choice = input(f"清理 {info['description']} ({info['count']}个文件)? (y/N): ").strip().lower()
                    if choice == 'y':
                        selected_categories[category] = info
            
            if selected_categories:
                # 计算选中的总数
                total_selected = sum(info["count"] for info in selected_categories.values())
                total_size = sum(info["size"] for info in selected_categories.values())
                
                print(f"\n将清理 {total_selected} 个文件, {self.format_size(total_size)}")
                confirm = input("确认执行? (y/N): ").strip().lower()
                
                if confirm == 'y':
                    # 创建筛选后的候选列表
                    filtered_candidates = {
                        "total_files": total_selected,
                        "total_size": total_size,
                        "categories": selected_categories
                    }
                    
                    backup_choice = input("清理前创建备份? (Y/n): ").strip().lower()
                    create_backup = backup_choice != 'n'
                    
                    print("🚀 开始清理...")
                    result = self.perform_cleanup(filtered_candidates, create_backup)
                    self.show_cleanup_result(result)
                    self.log_cleanup_operation(result)
                else:
                    print("操作已取消")
            else:
                print("未选择任何类别")
        else:
            print("操作已取消")
    
    def show_cleanup_result(self, result: Dict):
        """显示清理结果"""
        print("\n" + "=" * 50)
        print("🎉 清理完成!")
        print("=" * 50)
        
        print(f"📊 总计清理: {result['total_cleaned']} 个文件")
        print(f"💾 释放空间: {self.format_size(result['total_size_freed'])}")
        
        if result["backup_created"]:
            print(f"💼 备份位置: {result['backup_path']}")
        
        if result["errors"]:
            print(f"\n⚠️ 发现 {len(result['errors'])} 个错误:")
            for error in result["errors"][:5]:  # 最多显示5个错误
                print(f"   - {error}")
            
            if len(result["errors"]) > 5:
                print(f"   ... 还有 {len(result['errors']) - 5} 个错误")
        
        print(f"\n📅 清理时间: {result['timestamp']}")
    
    def log_cleanup_operation(self, result: Dict):
        """记录清理操作"""
        # 读取现有日志
        logs = []
        if self.cleanup_log_file.exists():
            try:
                with open(self.cleanup_log_file, 'r', encoding='utf-8') as f:
                    logs = json.load(f)
            except:
                logs = []
        
        # 添加新日志
        logs.append(result)
        
        # 保留最近50条记录
        logs = logs[-50:]
        
        # 保存日志
        try:
            with open(self.cleanup_log_file, 'w', encoding='utf-8') as f:
                json.dump(logs, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ 清理日志保存失败: {e}")
    
    def show_cleanup_history(self, limit: int = 10):
        """显示清理历史"""
        print(f"📚 清理历史记录 - 系统位置: {self.base_dir}")
        print("=" * 60)
        
        if not self.cleanup_log_file.exists():
            print("📝 暂无清理历史记录")
            return
        
        try:
            with open(self.cleanup_log_file, 'r', encoding='utf-8') as f:
                logs = json.load(f)
        except Exception as e:
            print(f"❌ 读取清理历史失败: {e}")
            return
        
        if not logs:
            print("📝 暂无清理历史记录")
            return
        
        print(f"最近 {min(limit, len(logs))} 次清理记录:")
        print("-" * 60)
        
        # 显示最近的记录
        for log in logs[-limit:]:
            timestamp = log.get('timestamp', 'N/A')
            cleaned_count = log.get('total_cleaned', 0)
            size_freed = log.get('total_size_freed', 0)
            backup_created = log.get('backup_created', False)
            
            print(f"🕒 {timestamp}")
            print(f"   清理文件: {cleaned_count} 个")
            print(f"   释放空间: {self.format_size(size_freed)}")
            print(f"   备份状态: {'已创建' if backup_created else '未创建'}")
            
            if log.get('errors'):
                print(f"   错误数量: {len(log['errors'])}")
            print()

def main():
    parser = argparse.ArgumentParser(description="数据清理工具")
    parser.add_argument('--preview', action='store_true',
                       help='预览可清理的文件')
    parser.add_argument('--interactive', action='store_true',
                       help='交互式清理')
    parser.add_argument('--auto-clean', type=int, metavar='DAYS',
                       help='自动清理超过指定天数的文件')
    parser.add_argument('--no-backup', action='store_true',
                       help='清理时不创建备份')
    parser.add_argument('--history', action='store_true',
                       help='显示清理历史')
    parser.add_argument('--history-limit', type=int, default=10,
                       help='显示历史记录数量限制')
    
    args = parser.parse_args()
    
    cleaner = DataCleanup()
    
    if args.history:
        cleaner.show_cleanup_history(args.history_limit)
        
    elif args.preview:
        print("🔍 扫描可清理的文件...")
        candidates = cleaner.scan_cleanup_candidates()
        cleaner.show_cleanup_preview(candidates)
        
    elif args.auto_clean is not None:
        keep_days = args.auto_clean
        print(f"🚀 自动清理超过 {keep_days} 天的文件...")
        print(f"📍 系统位置: {cleaner.base_dir}")
        
        candidates = cleaner.scan_cleanup_candidates(keep_days)
        
        if candidates["total_files"] > 0:
            print(f"发现 {candidates['total_files']} 个文件待清理")
            result = cleaner.perform_cleanup(candidates, not args.no_backup)
            cleaner.show_cleanup_result(result)
            cleaner.log_cleanup_operation(result)
        else:
            print("✨ 没有找到需要清理的文件")
            
    elif args.interactive:
        cleaner.interactive_cleanup()
        
    else:
        print("🧹 数据清理工具")
        print(f"📍 系统位置: {cleaner.base_dir}")
        print("=" * 50)
        print("请指定操作参数：")
        print("  --preview     预览可清理的文件")
        print("  --interactive 交互式清理")
        print("  --auto-clean DAYS 自动清理超过指定天数的文件")
        print("  --history     显示清理历史")
        print("\n使用 --help 查看完整帮助信息。")
        print("推荐：使用 --preview 预览可清理的文件")
        print("或使用 --interactive 进行交互式清理")

if __name__ == "__main__":
    main()