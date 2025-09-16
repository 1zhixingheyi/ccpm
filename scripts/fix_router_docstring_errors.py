#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
批量修复路由文件中的文档字符串语法错误
修复 """"""xxx""" 格式为 """xxx"""

Author: lianghuakaifa_v2
Created: 2025/09/02
"""

import os
import re
from pathlib import Path
from typing import List, Tuple

def fix_docstring_errors_in_file(file_path: Path) -> Tuple[bool, int]:
    """修复单个文件中的文档字符串错误"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        original_content = content
        
        # 修复 """"""xxx""" 格式为 """xxx"""
        fixed_content = re.sub(r'""""""([^"]*?)"""', r'"""\1"""', content)
        
        if fixed_content != original_content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(fixed_content)
            
            # 计算修复的数量
            fixes_count = content.count('""""""') - fixed_content.count('""""""')
            return True, fixes_count
        else:
            return False, 0
            
    except Exception as e:
        print(f"修复文件 {file_path} 时出错: {e}")
        return False, 0

def fix_all_router_docstring_errors():
    """批量修复所有路由文件的文档字符串错误"""
    print("🔧 开始批量修复路由文件文档字符串语法错误")
    print("=" * 60)
    
    router_dir = Path("L_GATEWAY/api_gateway/src/routers")
    if not router_dir.exists():
        print(f"❌ 路由目录不存在: {router_dir}")
        return
        
    router_files = list(router_dir.glob("*.py"))
    total_fixes = 0
    fixed_files = 0
    
    for router_file in router_files:
        print(f"🔍 检查文件: {router_file.name}")
        
        was_fixed, fixes_count = fix_docstring_errors_in_file(router_file)
        
        if was_fixed:
            print(f"✅ 修复 {router_file.name}: {fixes_count} 处错误")
            fixed_files += 1
            total_fixes += fixes_count
        else:
            print(f"⏭️  跳过 {router_file.name}: 无需修复")
    
    print(f"\n📊 修复完成统计:")
    print(f"   检查文件: {len(router_files)} 个")
    print(f"   修复文件: {fixed_files} 个")  
    print(f"   修复错误: {total_fixes} 处")
    print(f"\n🎉 所有路由文件语法错误修复完成!")

if __name__ == "__main__":
    fix_all_router_docstring_errors()