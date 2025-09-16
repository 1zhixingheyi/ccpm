#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
一次性初始化和验证Claude知识管理系统
One-time Initialization and Validation for Claude Knowledge Management System
"""

import sys
import json
import logging
from pathlib import Path
from datetime import datetime

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

def main():
    """主函数 - 执行完整的初始化流程"""
    print("🚀 Claude知识管理系统一次性初始化...")
    print("=" * 60)
    
    try:
        # 1. 执行系统初始化
        print("\n📋 步骤 1/3: 系统初始化")
        from knowledge_management.scripts.init_system import main as init_main
        
        if not init_main():
            print("❌ 系统初始化失败")
            return False
        
        # 2. 执行系统测试
        print("\n🧪 步骤 2/3: 系统测试")
        from knowledge_management.scripts.test_system import main as test_main
        
        if not test_main():
            print("⚠️ 系统测试未完全通过，但可以继续使用")
        
        # 3. 显示使用指南
        print("\n💡 步骤 3/3: 使用指南")
        print_usage_guide()
        
        print("\n" + "=" * 60)
        print("✅ Claude知识管理系统初始化完成！")
        
        return True
        
    except Exception as e:
        print(f"❌ 初始化过程失败: {e}")
        return False

def print_usage_guide():
    """显示使用指南"""
    print("📚 使用指南:")
    print("")
    print("🔧 启动系统:")
    print("  python knowledge_management/scripts/start_system.py")
    print("")
    print("🧪 测试功能:")
    print("  python knowledge_management/scripts/test_system.py")
    print("")
    print("📖 查看文档:")
    print("  knowledge_management/docs/claude_development_guide.md")
    print("  knowledge_management/docs/user_guide.md")
    print("")
    print("💻 Python集成:")
    print("  # 基础使用")
    print("  from knowledge_management.integration.claude_knowledge_bridge import claude_interaction")
    print("  result = claude_interaction(user_msg, claude_response)")
    print("")
    print("  # 技术决策记录")  
    print("  from knowledge_management.integration.claude_knowledge_bridge import capture_decision")
    print("  capture_decision(title, content, alternatives, reasoning)")
    print("")
    print("  # 知识搜索")
    print("  from knowledge_management.integration.claude_knowledge_bridge import search_development_knowledge")
    print("  results = search_development_knowledge(query)")
    print("")
    print("📁 重要目录:")
    print(f"  配置: knowledge_management/config/")
    print(f"  日志: knowledge_management/logs/") 
    print(f"  会话: knowledge_management/sessions/")
    print(f"  备份: knowledge_management/backups/")
    print("")
    print("🎯 核心特性:")
    print("  ✅ 基于MCP Neo4j服务器的高效知识存储")
    print("  ✅ 实时监控文件变更和开发会话")
    print("  ✅ 自动知识分类和质量过滤")
    print("  ✅ 批量操作和缓存优化")
    print("  ✅ 完整的备份恢复机制")

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)