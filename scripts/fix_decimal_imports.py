#!/usr/bin/env python3
"""
修复Decimal导入问题
检查所有使用Decimal但没有导入的文件
"""

import os
import re
from pathlib import Path

def check_and_fix_decimal_imports():
    """检查和修复Decimal导入问题"""
    project_root = Path(__file__).parent.parent
    fixed_files = []
    
    # 遍历所有Python文件
    for py_file in project_root.rglob('*.py'):
        try:
            with open(py_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 检查是否使用了Decimal但没有导入
            uses_decimal = bool(re.search(r'\bDecimal\s*\(', content))
            has_decimal_import = bool(re.search(r'from decimal import Decimal', content))
            
            if uses_decimal and not has_decimal_import:
                print(f"修复文件: {py_file.relative_to(project_root)}")
                
                # 查找合适的插入位置（在其他导入之后）
                lines = content.split('\n')
                insert_pos = 0
                
                # 找到最后一个import行的位置
                for i, line in enumerate(lines):
                    if line.strip().startswith('import ') or line.strip().startswith('from '):
                        insert_pos = i + 1
                
                # 插入Decimal导入
                if insert_pos > 0:
                    lines.insert(insert_pos, 'from decimal import Decimal')
                else:
                    # 如果没找到import，插入到文件开头
                    lines.insert(0, 'from decimal import Decimal')
                
                # 写回文件
                with open(py_file, 'w', encoding='utf-8') as f:
                    f.write('\n'.join(lines))
                
                fixed_files.append(py_file)
                
        except Exception as e:
            print(f"处理文件 {py_file} 时出错: {e}")
    
    return fixed_files

if __name__ == "__main__":
    print("🔧 检查和修复Decimal导入问题...")
    fixed = check_and_fix_decimal_imports()
    
    if fixed:
        print(f"✅ 已修复 {len(fixed)} 个文件:")
        for f in fixed:
            print(f"  - {f.name}")
    else:
        print("✅ 未发现需要修复的Decimal导入问题")