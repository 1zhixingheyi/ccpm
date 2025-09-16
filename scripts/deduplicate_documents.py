#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文档内容去重工具
删除待整理文档目录中内容完全重复的文档
"""

import os
import hashlib
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Set

def calculate_file_hash(file_path: Path) -> str:
    """计算文件内容的MD5哈希值"""
    try:
        with open(file_path, 'rb') as f:
            content = f.read()
            return hashlib.md5(content).hexdigest()
    except Exception as e:
        print(f"无法读取文件 {file_path}: {e}")
        return ""

def find_duplicate_files(directory: Path) -> Dict[str, List[Path]]:
    """找到目录中所有重复的文件"""
    hash_to_files = defaultdict(list)
    
    # 递归扫描所有文件
    for file_path in directory.rglob('*'):
        if file_path.is_file():
            file_hash = calculate_file_hash(file_path)
            if file_hash:
                hash_to_files[file_hash].append(file_path)
    
    # 只返回有重复的文件组
    duplicates = {h: files for h, files in hash_to_files.items() if len(files) > 1}
    return duplicates

def select_file_to_keep(duplicate_files: List[Path]) -> Path:
    """选择要保留的文件（优先保留路径较短、名称较简洁的）"""
    # 按路径长度和文件名长度排序，优先保留较简洁的
    return min(duplicate_files, key=lambda f: (len(str(f)), len(f.name)))

def remove_duplicate_documents(base_dir: str) -> None:
    """删除重复文档的主函数"""
    base_path = Path(base_dir)
    if not base_path.exists():
        print(f"目录不存在: {base_dir}")
        return
    
    print(f"🔍 扫描目录: {base_path}")
    print("正在计算文件哈希值...")
    
    # 查找重复文件
    duplicates = find_duplicate_files(base_path)
    
    if not duplicates:
        print("✅ 未发现重复文件")
        return
    
    print(f"🔍 发现 {len(duplicates)} 组重复文件:")
    
    total_removed = 0
    total_saved_space = 0
    
    for file_hash, duplicate_files in duplicates.items():
        print(f"\n📁 重复文件组 (共{len(duplicate_files)}个文件):")
        
        # 选择要保留的文件
        file_to_keep = select_file_to_keep(duplicate_files)
        files_to_remove = [f for f in duplicate_files if f != file_to_keep]
        
        print(f"  ✅ 保留: {file_to_keep}")
        
        # 删除其他重复文件
        for file_path in files_to_remove:
            try:
                file_size = file_path.stat().st_size
                file_path.unlink()
                total_removed += 1
                total_saved_space += file_size
                print(f"  ❌ 删除: {file_path} (节省 {file_size} 字节)")
            except Exception as e:
                print(f"  ⚠️ 删除失败: {file_path} - {e}")
    
    print(f"\n📊 去重完成统计:")
    print(f"  - 删除重复文件: {total_removed} 个")
    print(f"  - 节省存储空间: {total_saved_space:,} 字节 ({total_saved_space/1024:.2f} KB)")
    print(f"  - 保留唯一文件组: {len(duplicates)} 组")

def main():
    """主函数"""
    # 设置待整理文档目录路径
    project_root = Path(__file__).parent.parent
    docs_dir = project_root / "待整理文档"
    
    print("=== 文档内容去重工具 ===")
    print(f"项目根目录: {project_root}")
    print(f"目标目录: {docs_dir}")
    
    if not docs_dir.exists():
        print(f"❌ 目标目录不存在: {docs_dir}")
        return
    
    # 执行去重
    remove_duplicate_documents(str(docs_dir))
    
    print("\n✅ 文档去重操作完成")

if __name__ == "__main__":
    main()