#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""调试解析器"""

import json
import sys
from pathlib import Path

# 直接执行解析器代码
exec(open(Path(__file__).parent / 'conversation-parser.py').read())

def debug_parser():
    parser = ClaudeConversationParser()
    
    # 测试消息内容提取
    jsonl_file = Path.home() / '.claude' / 'projects' / 'E--AI-code-2-lianghua-lianghuakaifa-v2' / 'a943883b-33c6-43f7-b5f7-8c85bdef7df3.jsonl'
    
    with open(jsonl_file, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f):
            if i >= 5:  # 只测试前5条消息
                break
            
            message = json.loads(line.strip())
            content = parser.extract_message_content(message)
            
            print(f"消息 {i+1}:")
            print(f"  类型: {message.get('type')}")
            print(f"  角色: {message.get('message', {}).get('role')}")
            print(f"  内容长度: {len(content)}")
            print(f"  内容预览: {content[:100]}")
            print(f"  时间戳: {message.get('timestamp')}")
            print()

if __name__ == "__main__":
    debug_parser()