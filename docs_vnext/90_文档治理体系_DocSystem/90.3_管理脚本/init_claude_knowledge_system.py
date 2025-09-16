#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
初始化Claude知识管理系统
Initialize Claude Knowledge Management System

检查系统依赖、创建目录结构、验证数据库连接、设置基础配置
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def create_directory_structure():
    """创建目录结构"""
    directories = [
        "knowledge_management/integration",
        "knowledge_management/sessions", 
        "knowledge_management/logs",
        "knowledge_management/config",
        "knowledge_management/backups"
    ]
    
    for dir_path in directories:
        full_path = project_root / dir_path
        full_path.mkdir(parents=True, exist_ok=True)
        print(f"✅ 目录已创建: {dir_path}")

def check_dependencies():
    """检查依赖"""
    required_packages = [
        ("neo4j", "Neo4j数据库驱动"),
        ("watchdog", "文件监控"),
        ("yaml", "YAML配置文件处理")
    ]
    
    missing_packages = []
    
    for package, description in required_packages:
        try:
            __import__(package)
            print(f"✅ {description} ({package}): 已安装")
        except ImportError:
            print(f"❌ {description} ({package}): 未安装")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n请安装缺失的依赖包:")
        print(f"pip install {' '.join(missing_packages)}")
        return False
    
    return True

def test_neo4j_connection():
    """测试Neo4j连接"""
    try:
        from neo4j import GraphDatabase
        
        driver = GraphDatabase.driver(
            "neo4j://localhost:7687", 
            auth=("neo4j", "liuyan860721")
        )
        
        with driver.session() as session:
            result = session.run("RETURN 'Hello Neo4j' as message")
            record = result.single()
            print(f"✅ Neo4j连接成功: {record['message']}")
            
        driver.close()
        return True
        
    except Exception as e:
        print(f"❌ Neo4j连接失败: {e}")
        print("请确保Neo4j服务已启动且密码配置正确")
        return False

def create_default_config():
    """创建默认配置文件"""
    config = {
        "neo4j": {
            "uri": "neo4j://localhost:7687",
            "user": "neo4j",
            "password": "liuyan860721"
        },
        "project_root": str(project_root),
        "monitoring": {
            "enabled": True,
            "watch_directories": [
                "L_SERVICE",
                "L_GATEWAY", 
                "L_ADAPTER",
                "L_STORAGE",
                "L_UI",
                "knowledge_management"
            ]
        },
        "backup": {
            "enabled": True,
            "frequency": "daily"
        },
        "quality_filters": {
            "min_content_length": 20,
            "max_content_length": 10000,
            "min_confidence": 0.3,
            "duplicate_threshold": 0.9
        }
    }
    
    config_file = project_root / "knowledge_management" / "config" / "claude_knowledge_config.json"
    
    with open(config_file, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    print(f"✅ 默认配置已创建: {config_file}")
    return config_file

def create_startup_script():
    """创建启动脚本"""
    script_content = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Claude知识管理系统启动脚本
Claude Knowledge Management System Startup Script
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from knowledge_management.integration.claude_knowledge_bridge import get_claude_knowledge_bridge

def main():
    print("🚀 启动Claude知识管理系统...")
    
    # 获取桥接器实例
    bridge = get_claude_knowledge_bridge()
    
    # 启动集成监控
    success = bridge.start_integrated_monitoring()
    if success:
        print("✅ Claude知识管理系统启动成功！")
        print("📊 系统正在监控以下目录:")
        for dir_name in bridge.config["monitoring"]["watch_directories"]:
            print(f"  - {dir_name}")
        print("\\n💡 系统将自动捕获开发过程中的知识点")
        print("🔗 使用claude_interaction()函数来记录开发对话")
    else:
        print("❌ 系统启动失败，请检查配置和依赖")
        return False
    
    return True

if __name__ == "__main__":
    main()
'''
    
    script_file = project_root / "scripts" / "start_claude_knowledge.py"
    
    with open(script_file, 'w', encoding='utf-8') as f:
        f.write(script_content)
    
    print(f"✅ 启动脚本已创建: {script_file}")
    return script_file

def create_test_script():
    """创建测试脚本"""
    test_content = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Claude知识管理系统测试脚本
"""

import sys
import json
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from knowledge_management.integration.claude_knowledge_bridge import (
    claude_interaction, capture_decision, search_development_knowledge, get_knowledge_system_status
)

def test_system():
    print("🧪 测试Claude知识管理系统...")
    
    # 1. 测试基础交互
    print("\\n1. 测试对话知识捕获...")
    result = claude_interaction(
        user_message="这是一个测试消息",
        claude_response="这是Claude的测试回应，包含架构设计和技术选型的内容",
        context={"test": True}
    )
    print(f"  捕获结果: {result}")
    
    # 2. 测试决策记录
    print("\\n2. 测试技术决策记录...")
    decision_result = capture_decision(
        title="测试技术决策",
        content="这是一个测试的技术决策内容",
        alternatives=["方案A", "方案B"],
        reasoning="测试原因"
    )
    print(f"  决策记录: {decision_result}")
    
    # 3. 测试知识搜索
    print("\\n3. 测试知识搜索...")
    search_results = search_development_knowledge("测试", limit=3)
    print(f"  搜索结果数: {len(search_results)}")
    
    # 4. 测试系统状态
    print("\\n4. 测试系统状态...")
    status = get_knowledge_system_status()
    print(f"  系统状态: {json.dumps(status, indent=2, ensure_ascii=False)}")
    
    print("\\n✅ 系统测试完成！")

if __name__ == "__main__":
    test_system()
'''
    
    test_file = project_root / "scripts" / "test_claude_knowledge.py"
    
    with open(test_file, 'w', encoding='utf-8') as f:
        f.write(test_content)
    
    print(f"✅ 测试脚本已创建: {test_file}")
    return test_file

def main():
    """主函数"""
    print("🚀 初始化Claude知识管理系统...")
    print("="*50)
    
    # 1. 检查依赖
    print("\n1. 检查系统依赖...")
    if not check_dependencies():
        print("❌ 依赖检查失败，请先安装缺失的包")
        return False
    
    # 2. 创建目录结构
    print("\n2. 创建目录结构...")
    create_directory_structure()
    
    # 3. 测试数据库连接
    print("\n3. 测试Neo4j数据库连接...")
    if not test_neo4j_connection():
        print("⚠️ Neo4j连接失败，但可以继续初始化其他组件")
    
    # 4. 创建配置文件
    print("\n4. 创建默认配置...")
    config_file = create_default_config()
    
    # 5. 创建启动和测试脚本
    print("\n5. 创建启动和测试脚本...")
    startup_script = create_startup_script()
    test_script = create_test_script()
    
    # 6. 显示后续步骤
    print("\n" + "="*50)
    print("✅ Claude知识管理系统初始化完成！")
    print("\n📋 后续手动操作:")
    print(f"1. 配置文件位置: {config_file}")
    print(f"2. 启动系统: python {startup_script}")
    print(f"3. 测试系统: python {test_script}")
    print("\n💡 使用建议:")
    print("- 修改配置文件中的Neo4j连接参数（如需要）")
    print("- 运行测试脚本验证系统功能")
    print("- 在Claude开发过程中启动知识监控")
    
    return True

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)