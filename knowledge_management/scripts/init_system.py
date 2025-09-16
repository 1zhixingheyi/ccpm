#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Claude知识管理系统初始化脚本
Claude Knowledge Management System Initialization Script

一次性完成系统初始化的所有操作
"""

import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

def setup_logging():
    """设置日志"""
    log_dir = project_root / "knowledge_management" / "logs"
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / "init_system.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    return logging.getLogger(__name__)

def check_dependencies(logger):
    """检查系统依赖"""
    logger.info("检查系统依赖...")
    
    required_packages = [
        ("neo4j", "Neo4j数据库驱动"),
        ("watchdog", "文件监控"),
        ("yaml", "YAML配置文件处理"),
        ("json", "JSON处理"),
        ("pathlib", "路径处理")
    ]
    
    missing_packages = []
    
    for package, description in required_packages:
        try:
            __import__(package)
            logger.info(f"✅ {description} ({package}): 已安装")
        except ImportError:
            logger.error(f"❌ {description} ({package}): 未安装")
            missing_packages.append(package)
    
    if missing_packages:
        logger.error(f"请安装缺失的依赖包: pip install {' '.join(missing_packages)}")
        return False
    
    logger.info("✅ 所有依赖检查通过")
    return True

def test_neo4j_connection(logger):
    """测试Neo4j连接"""
    logger.info("测试Neo4j数据库连接...")
    
    try:
        from neo4j import GraphDatabase
        
        # 从配置文件读取连接信息
        config_file = project_root / "knowledge_management" / "config" / "claude_knowledge_config.json"
        
        if config_file.exists():
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            neo4j_config = config["neo4j"]
        else:
            neo4j_config = {
                "uri": "neo4j://localhost:7687",
                "user": "neo4j",
                "password": "liuyan860721"
            }
        
        driver = GraphDatabase.driver(
            neo4j_config["uri"], 
            auth=(neo4j_config["user"], neo4j_config["password"])
        )
        
        with driver.session() as session:
            result = session.run("RETURN 'Hello Neo4j' as message")
            record = result.single()
            logger.info(f"✅ Neo4j连接成功: {record['message']}")
            
            # 创建知识管理相关的约束和索引
            session.run("""
                CREATE CONSTRAINT development_knowledge_id IF NOT EXISTS
                FOR (k:DevelopmentKnowledge) REQUIRE k.knowledge_id IS UNIQUE
            """)
            
            session.run("""
                CREATE INDEX development_knowledge_type IF NOT EXISTS
                FOR (k:DevelopmentKnowledge) ON (k.knowledge_type)
            """)
            
            session.run("""
                CREATE INDEX development_knowledge_created_at IF NOT EXISTS
                FOR (k:DevelopmentKnowledge) ON (k.created_at)
            """)
            
            logger.info("✅ Neo4j索引和约束创建完成")
            
        driver.close()
        return True
        
    except Exception as e:
        logger.error(f"❌ Neo4j连接失败: {e}")
        logger.warning("Neo4j连接失败，但系统仍可继续初始化其他组件")
        return False

def initialize_knowledge_graph(logger):
    """初始化知识图谱结构"""
    logger.info("初始化知识图谱基础结构...")
    
    try:
        from neo4j import GraphDatabase
        
        config_file = project_root / "knowledge_management" / "config" / "claude_knowledge_config.json"
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        neo4j_config = config["neo4j"]
        
        driver = GraphDatabase.driver(
            neo4j_config["uri"], 
            auth=(neo4j_config["user"], neo4j_config["password"])
        )
        
        with driver.session() as session:
            # 创建系统元节点
            session.run("""
                MERGE (system:System {name: 'Claude Knowledge Management'})
                SET system.initialized_at = $timestamp,
                    system.version = '1.0.0',
                    system.project_root = $project_root
            """, timestamp=datetime.now().isoformat(), project_root=str(project_root))
            
            # 创建知识类型节点
            knowledge_types = [
                "dialogue_knowledge",
                "code_analysis", 
                "tool_usage",
                "technical_decision",
                "problem_solving",
                "architecture_insight",
                "file_operation",
                "system_operation"
            ]
            
            for kt in knowledge_types:
                session.run("""
                    MERGE (type:KnowledgeType {name: $type_name})
                    SET type.created_at = $timestamp
                """, type_name=kt, timestamp=datetime.now().isoformat())
            
            # 创建项目模块节点
            modules = config["monitoring"]["watch_directories"]
            for module in modules:
                session.run("""
                    MERGE (mod:ProjectModule {name: $module_name})
                    SET mod.created_at = $timestamp,
                        mod.path = $module_path
                """, module_name=module, module_path=module, timestamp=datetime.now().isoformat())
            
            logger.info("✅ 知识图谱基础结构初始化完成")
            
        driver.close()
        return True
        
    except Exception as e:
        logger.error(f"❌ 知识图谱初始化失败: {e}")
        return False

def create_system_info_file(logger):
    """创建系统信息文件"""
    logger.info("创建系统信息文件...")
    
    system_info = {
        "name": "Claude Knowledge Management System",
        "version": "1.0.0",
        "initialized_at": datetime.now().isoformat(),
        "project_root": str(project_root),
        "components": {
            "development_knowledge_auto_filler": "knowledge_management/tools/development_knowledge_auto_filler.py",
            "claude_session_monitor": "knowledge_management/tools/claude_session_monitor.py", 
            "claude_knowledge_bridge": "knowledge_management/integration/claude_knowledge_bridge.py",
            "fine_grained_analyzer": "knowledge_management/tools/fine_grained_analyzer.py",
            "realtime_updater": "knowledge_management/tools/realtime_updater.py",
            "backup_manager": "knowledge_management/tools/backup_manager.py"
        },
        "directories": {
            "config": "knowledge_management/config/",
            "logs": "knowledge_management/logs/",
            "sessions": "knowledge_management/sessions/",
            "backups": "knowledge_management/backups/",
            "scripts": "knowledge_management/scripts/",
            "docs": "knowledge_management/docs/"
        },
        "status": "initialized"
    }
    
    info_file = project_root / "knowledge_management" / "system_info.json"
    
    with open(info_file, 'w', encoding='utf-8') as f:
        json.dump(system_info, f, indent=2, ensure_ascii=False)
    
    logger.info(f"✅ 系统信息文件已创建: {info_file}")
    return info_file

def main():
    """主函数"""
    print("🚀 初始化Claude知识管理系统...")
    print("=" * 60)
    
    logger = setup_logging()
    logger.info("开始系统初始化...")
    
    success_count = 0
    total_tasks = 5
    
    # 1. 检查依赖
    logger.info("\n📋 步骤 1/5: 检查系统依赖")
    if check_dependencies(logger):
        success_count += 1
    
    # 2. 测试数据库连接
    logger.info("\n🔌 步骤 2/5: 测试Neo4j数据库连接")
    neo4j_available = test_neo4j_connection(logger)
    if neo4j_available:
        success_count += 1
    
    # 3. 初始化知识图谱
    if neo4j_available:
        logger.info("\n🧠 步骤 3/5: 初始化知识图谱结构")
        if initialize_knowledge_graph(logger):
            success_count += 1
    else:
        logger.warning("⏭️ 跳过知识图谱初始化（Neo4j不可用）")
    
    # 4. 创建系统信息文件
    logger.info("\n📄 步骤 4/5: 创建系统信息文件")
    if create_system_info_file(logger):
        success_count += 1
    
    # 5. 验证系统组件
    logger.info("\n✅ 步骤 5/5: 验证系统组件")
    components_valid = True
    
    required_components = [
        "knowledge_management/tools/development_knowledge_auto_filler.py",
        "knowledge_management/tools/claude_session_monitor.py",
        "knowledge_management/integration/claude_knowledge_bridge.py",
        "knowledge_management/config/claude_knowledge_config.json"
    ]
    
    for component in required_components:
        component_path = project_root / component
        if component_path.exists():
            logger.info(f"✅ 组件存在: {component}")
        else:
            logger.error(f"❌ 组件缺失: {component}")
            components_valid = False
    
    if components_valid:
        success_count += 1
    
    # 显示最终结果
    logger.info("\n" + "=" * 60)
    logger.info(f"✅ 系统初始化完成！成功率: {success_count}/{total_tasks}")
    
    if success_count >= 4:  # 允许Neo4j连接失败
        logger.info("🎉 Claude知识管理系统已就绪！")
        logger.info("\n📋 下一步操作:")
        logger.info("1. 运行测试: python knowledge_management/scripts/test_system.py")
        logger.info("2. 启动系统: python knowledge_management/scripts/start_system.py")
        logger.info("3. 查看文档: knowledge_management/docs/claude_development_guide.md")
        
        return True
    else:
        logger.error("❌ 系统初始化失败，请检查错误日志")
        return False

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)