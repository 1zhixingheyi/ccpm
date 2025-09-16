#!/usr/bin/env python3
"""
配置引用修复脚本
系统性地将旧的配置引用更新为统一的config目录
"""

import os
import re
from pathlib import Path
from typing import List, Tuple

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent

def find_old_config_imports(file_path: Path) -> List[Tuple[int, str, str]]:
    """查找文件中的旧配置引用"""
    fixes = []
    
    if not file_path.exists() or file_path.suffix != '.py':
        return fixes
        
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except:
        return fixes
    
    for line_no, line in enumerate(lines, 1):
        original_line = line.strip()
        
        # 匹配各种旧的配置引用模式
        patterns = [
            # 直接从子层config目录导入
            (r'from\s+\.\.config\.redis_config\s+import', 'from config.configuration_manager import get_redis_config'),
            (r'from\s+\.\.config\.mysql_config\s+import', 'from config.configuration_manager import get_mysql_config'),
            (r'from\s+\.\.config\.clickhouse_config\s+import', 'from config.configuration_manager import get_clickhouse_config'),
            (r'from\s+\.\.config\.minio_config\s+import', 'from config.configuration_manager import get_minio_config'),
            
            # 从更深层级导入
            (r'from\s+\.\.\.config\.storage_config_adapter\s+import\s+get_redis_config', 'from config.configuration_manager import get_redis_config'),
            (r'from\s+\.\.\.config\.storage_config_adapter\s+import\s+get_mysql_config', 'from config.configuration_manager import get_mysql_config'),
            (r'from\s+\.\.\.config\.storage_config_adapter\s+import\s+get_clickhouse_config', 'from config.configuration_manager import get_clickhouse_config'),
            (r'from\s+\.\.\.config\.storage_config_adapter\s+import\s+get_minio_config', 'from config.configuration_manager import get_minio_config'),
            
            # 从服务层config导入
            (r'from\s+\.\.config\.settings\s+import', 'from config.configuration_manager import'),
            (r'from\s+\.config\.settings\s+import', 'from config.configuration_manager import'),
            
            # 相对路径config导入
            (r'from\s+.*\.config\.redis_config\s+import.*get_redis_config', 'from config.configuration_manager import get_redis_config'),
            (r'from\s+.*\.config\.mysql_config\s+import.*get_mysql_config', 'from config.configuration_manager import get_mysql_config'),
            (r'from\s+.*\.config\.clickhouse_config\s+import.*get_clickhouse_config', 'from config.configuration_manager import get_clickhouse_config'),
            (r'from\s+.*\.config\.minio_config\s+import.*get_minio_config', 'from config.configuration_manager import get_minio_config'),
        ]
        
        for pattern, replacement in patterns:
            if re.search(pattern, original_line):
                fixes.append((line_no, original_line, replacement))
                break
                
    return fixes

def apply_fixes(file_path: Path, fixes: List[Tuple[int, str, str]]) -> bool:
    """应用修复到文件"""
    if not fixes:
        return False
        
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except:
        return False
    
    # 按行号倒序处理，避免行号变化
    for line_no, old_line, new_line in sorted(fixes, reverse=True):
        if line_no <= len(lines):
            lines[line_no - 1] = lines[line_no - 1].replace(old_line.strip(), new_line)
    
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        return True
    except:
        return False

def main():
    """主函数"""
    print("🔧 开始修复配置引用...")
    
    total_files = 0
    fixed_files = 0
    total_fixes = 0
    
    # 遍历所有Python文件
    for py_file in PROJECT_ROOT.rglob('*.py'):
        # 跳过统一config目录本身
        if 'config' in py_file.parts and py_file.parts[-2] == 'config':
            continue
            
        # 跳过缓存和测试目录
        if any(skip in str(py_file) for skip in ['__pycache__', '.git', 'node_modules']):
            continue
            
        total_files += 1
        fixes = find_old_config_imports(py_file)
        
        if fixes:
            print(f"📝 修复文件: {py_file.relative_to(PROJECT_ROOT)}")
            for line_no, old_line, new_line in fixes:
                print(f"  行 {line_no}: {old_line} -> {new_line}")
            
            if apply_fixes(py_file, fixes):
                fixed_files += 1
                total_fixes += len(fixes)
                print(f"  ✅ 已修复 {len(fixes)} 处引用")
            else:
                print(f"  ❌ 修复失败")
    
    print(f"\n📊 修复统计:")
    print(f"  总文件数: {total_files}")
    print(f"  修复文件数: {fixed_files}")
    print(f"  总修复数: {total_fixes}")
    print("\n✅ 配置引用修复完成!")

if __name__ == "__main__":
    main()