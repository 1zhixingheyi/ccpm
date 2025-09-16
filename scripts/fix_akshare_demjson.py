#!/usr/bin/env python3
"""
修复AKShare demjson库的缩进问题
适配Python 3.12的语法要求
"""

import os
import re

def fix_demjson_indentation():
    """修复demjson.py文件的缩进问题"""
    
    # demjson文件路径
    demjson_path = r"E:\AI\code_2\lianghua\lianghuakaifa_v2\.venv\Lib\site-packages\akshare\utils\demjson.py"
    
    if not os.path.exists(demjson_path):
        print(f"文件不存在: {demjson_path}")
        return False
    
    print(f"🔧 修复AKShare demjson库缩进问题...")
    
    try:
        # 读取文件内容
        with open(demjson_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 创建备份
        backup_path = demjson_path + '.backup'
        with open(backup_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ 已创建备份: {backup_path}")
        
        # 分行处理
        lines = content.split('\n')
        
        # 修复从第6714行开始的缩进问题
        # 这些行应该在函数内部，需要4个空格的缩进
        fix_ranges = [
            (6713, 6800),  # 主要的缩进修复区域
        ]
        
        for start_line, end_line in fix_ranges:
            for i in range(start_line, min(end_line, len(lines))):
                line = lines[i]
                
                # 跳过空行和注释
                if not line.strip() or line.strip().startswith('#'):
                    continue
                
                # 如果行以8个或更多空格开始，减少到4个空格
                if line.startswith('        '):  # 8个空格
                    lines[i] = '    ' + line[8:]  # 改为4个空格
                # 如果行没有缩进但应该有缩进(非函数定义行)
                elif line and not line.startswith(' ') and not line.startswith('def ') and not line.startswith('class '):
                    # 检查是否是应该缩进的行
                    stripped = line.strip()
                    if (stripped.startswith('recursion_limit') or 
                        stripped.startswith('success') or 
                        stripped.startswith('verbose') or 
                        stripped.startswith('reformat') or 
                        stripped.startswith('show_stats') or 
                        stripped.startswith('output_filename') or 
                        stripped.startswith('input_encoding') or 
                        stripped.startswith('output_encoding') or 
                        stripped.startswith('kwoptions') or 
                        stripped.startswith('try:') or 
                        stripped.startswith('opts') or 
                        stripped.startswith('except') or 
                        stripped.startswith('for ') or 
                        stripped.startswith('if ') or 
                        stripped.startswith('return')):
                        lines[i] = '    ' + line
        
        # 重新组合内容
        fixed_content = '\n'.join(lines)
        
        # 写回文件
        with open(demjson_path, 'w', encoding='utf-8') as f:
            f.write(fixed_content)
        
        print("✅ demjson.py缩进修复完成")
        return True
        
    except Exception as e:
        print(f"❌ 修复demjson.py时出错: {e}")
        return False

def test_akshare_import():
    """测试AKShare是否可以正常导入"""
    try:
        import akshare as ak
        print(f"✅ AKShare导入成功, 版本: {ak.__version__}")
        return True
    except Exception as e:
        print(f"❌ AKShare导入失败: {e}")
        return False

if __name__ == "__main__":
    print("🚀 开始修复AKShare demjson库问题...")
    
    # 1. 修复缩进问题
    if fix_demjson_indentation():
        print("✅ 缩进修复完成")
    else:
        print("❌ 缩进修复失败")
        exit(1)
    
    # 2. 测试导入
    if test_akshare_import():
        print("✅ AKShare修复成功，可以正常使用")
    else:
        print("❌ AKShare仍然无法导入，可能需要手动修复")
        exit(1)
    
    print("🎉 AKShare demjson库修复完成！")