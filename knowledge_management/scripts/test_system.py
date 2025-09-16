#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Claude知识管理系统测试脚本
Claude Knowledge Management System Test Script
"""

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
    
    log_file = log_dir / f"system_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    return logging.getLogger(__name__)

def test_basic_imports(logger):
    """测试基本导入"""
    logger.info("🧪 测试 1/8: 基本模块导入")
    
    try:
        from knowledge_management.tools.development_knowledge_auto_filler import DevelopmentKnowledgeCapture
        logger.info("✅ development_knowledge_auto_filler 导入成功")
        
        from knowledge_management.tools.claude_session_monitor import ClaudeSessionMonitor
        logger.info("✅ claude_session_monitor 导入成功")
        
        from knowledge_management.integration.claude_knowledge_bridge import get_claude_knowledge_bridge
        logger.info("✅ claude_knowledge_bridge 导入成功")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 模块导入失败: {e}")
        return False

def test_config_loading(logger):
    """测试配置加载"""
    logger.info("🧪 测试 2/8: 配置文件加载")
    
    try:
        config_file = project_root / "knowledge_management" / "config" / "claude_knowledge_config.json"
        
        if not config_file.exists():
            logger.error("❌ 配置文件不存在")
            return False
        
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        required_keys = ["neo4j", "project_root", "monitoring", "backup", "quality_filters"]
        for key in required_keys:
            if key not in config:
                logger.error(f"❌ 配置缺少必要字段: {key}")
                return False
        
        logger.info("✅ 配置文件加载成功")
        logger.info(f"  - Neo4j URI: {config['neo4j']['uri']}")
        logger.info(f"  - 监控目录数: {len(config['monitoring']['watch_directories'])}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 配置加载失败: {e}")
        return False

def test_neo4j_connection(logger):
    """测试Neo4j连接"""
    logger.info("🧪 测试 3/8: Neo4j数据库连接")
    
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
            result = session.run("RETURN 'Neo4j Test' as message, datetime() as timestamp")
            record = result.single()
            logger.info(f"✅ Neo4j连接成功: {record['message']}")
            
        driver.close()
        return True
        
    except Exception as e:
        logger.error(f"❌ Neo4j连接失败: {e}")
        logger.warning("Neo4j连接失败不会阻止其他功能测试")
        return False

def test_knowledge_capture(logger):
    """测试知识捕获功能"""
    logger.info("🧪 测试 4/8: 知识捕获功能")
    
    try:
        from knowledge_management.tools.development_knowledge_auto_filler import DevelopmentKnowledgeCapture
        
        capture = DevelopmentKnowledgeCapture()
        
        # 测试对话知识捕获
        knowledge_items = capture.capture_dialogue_knowledge(
            user_message="这是一个测试用户消息，涉及架构设计",
            claude_response="这是Claude的测试回应，包含技术选型和代码分析的内容",
            context={"test": True, "module": "test_module"}
        )
        
        logger.info(f"✅ 对话知识捕获成功，提取了 {len(knowledge_items)} 个知识点")
        
        # 测试代码分析知识捕获
        code_knowledge = capture.capture_code_analysis_knowledge(
            file_path="test_file.py",
            analysis_result="测试代码分析结果：包含类和函数定义",
            confidence=0.8
        )
        
        logger.info("✅ 代码分析知识捕获成功")
        
        # 测试技术决策捕获
        decision_knowledge = capture.capture_decision_knowledge(
            decision_title="测试技术决策",
            decision_content="选择测试框架的决策过程",
            alternatives=["方案A", "方案B"],
            reasoning="基于性能和易用性的考虑"
        )
        
        logger.info("✅ 技术决策知识捕获成功")
        
        capture.close()
        return True
        
    except Exception as e:
        logger.error(f"❌ 知识捕获测试失败: {e}")
        return False

def test_bridge_functionality(logger):
    """测试桥接器功能"""
    logger.info("🧪 测试 5/8: 知识管理桥接器")
    
    try:
        from knowledge_management.integration.claude_knowledge_bridge import (
            claude_interaction, capture_decision, search_development_knowledge
        )
        
        # 测试Claude交互处理
        result = claude_interaction(
            user_message="测试用户消息：请分析系统架构",
            claude_response="这是测试回应：系统采用五层架构设计，包括L_UI、L_GATEWAY等层级",
            context={"test": True, "session_type": "testing"}
        )
        
        logger.info(f"✅ Claude交互处理成功: 捕获了 {result['knowledge_captured']} 个知识点")
        
        # 测试技术决策记录
        decision_result = capture_decision(
            title="测试决策记录",
            content="这是一个测试的技术决策",
            alternatives=["测试方案A", "测试方案B"],
            reasoning="测试决策的原因说明"
        )
        
        if decision_result["success"]:
            logger.info("✅ 技术决策记录成功")
        else:
            logger.warning("⚠️ 技术决策记录失败（可能是Neo4j连接问题）")
        
        # 测试知识搜索
        search_results = search_development_knowledge("测试", limit=3)
        logger.info(f"✅ 知识搜索成功: 找到 {len(search_results)} 个结果")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 桥接器功能测试失败: {e}")
        return False

def test_file_monitoring(logger):
    """测试文件监控功能"""
    logger.info("🧪 测试 6/8: 文件监控功能")
    
    try:
        from knowledge_management.tools.claude_session_monitor import ClaudeSessionMonitor
        
        monitor = ClaudeSessionMonitor(
            project_root=str(project_root),
            neo4j_config={
                "uri": "neo4j://localhost:7687",
                "user": "neo4j",
                "password": "liuyan860721"
            }
        )
        
        # 测试监控器初始化
        logger.info("✅ 文件监控器初始化成功")
        
        # 测试监控启动（短时间）
        test_dirs = [str(project_root / "knowledge_management")]
        monitor.start_monitoring(test_dirs)
        logger.info("✅ 文件监控启动成功")
        
        # 立即停止监控
        monitor.stop_monitoring()
        logger.info("✅ 文件监控停止成功")
        
        monitor.close()
        return True
        
    except Exception as e:
        logger.error(f"❌ 文件监控测试失败: {e}")
        return False

def test_backup_functionality(logger):
    """测试备份功能"""
    logger.info("🧪 测试 7/8: 备份管理功能")
    
    try:
        from knowledge_management.tools.backup_manager import KnowledgeBackupManager
        
        backup_manager = KnowledgeBackupManager()
        
        # 测试配置备份
        config_backup = backup_manager.backup_configuration()
        if config_backup:
            logger.info("✅ 配置备份功能正常")
        else:
            logger.warning("⚠️ 配置备份功能异常")
        
        # 测试备份列表
        backups = backup_manager.list_backups()
        logger.info(f"✅ 备份列表功能正常，当前有 {len(backups)} 个备份")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 备份功能测试失败: {e}")
        return False

def test_system_integration(logger):
    """测试系统集成"""
    logger.info("🧪 测试 8/8: 系统集成测试")
    
    try:
        from knowledge_management.integration.claude_knowledge_bridge import get_knowledge_system_status
        
        # 获取系统状态
        status = get_knowledge_system_status()
        
        logger.info("✅ 系统状态获取成功")
        logger.info(f"  - 桥接器统计: {status.get('bridge_statistics', {})}")
        logger.info(f"  - 组件状态: {status.get('components_status', {})}")
        
        # 测试系统信息文件
        info_file = project_root / "knowledge_management" / "system_info.json"
        if info_file.exists():
            with open(info_file, 'r', encoding='utf-8') as f:
                system_info = json.load(f)
            logger.info(f"✅ 系统信息文件存在，版本: {system_info.get('version', 'unknown')}")
        else:
            logger.warning("⚠️ 系统信息文件不存在")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 系统集成测试失败: {e}")
        return False

def generate_test_report(logger, test_results):
    """生成测试报告"""
    logger.info("📊 生成测试报告...")
    
    total_tests = len(test_results)
    passed_tests = sum(1 for result in test_results.values() if result)
    
    report = {
        "test_timestamp": datetime.now().isoformat(),
        "total_tests": total_tests,
        "passed_tests": passed_tests,
        "success_rate": f"{passed_tests/total_tests*100:.1f}%",
        "test_results": test_results,
        "system_ready": passed_tests >= 6  # 至少6个测试通过认为系统可用
    }
    
    report_file = project_root / "knowledge_management" / "logs" / f"test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    logger.info(f"📋 测试报告已保存: {report_file}")
    
    return report

def main():
    """主函数"""
    print("🧪 Claude知识管理系统测试...")
    print("=" * 50)
    
    logger = setup_logging()
    
    # 定义测试函数列表
    tests = [
        ("基本模块导入", test_basic_imports),
        ("配置文件加载", test_config_loading),
        ("Neo4j数据库连接", test_neo4j_connection),
        ("知识捕获功能", test_knowledge_capture),
        ("桥接器功能", test_bridge_functionality),
        ("文件监控功能", test_file_monitoring),
        ("备份管理功能", test_backup_functionality),
        ("系统集成测试", test_system_integration)
    ]
    
    # 执行测试
    test_results = {}
    
    for test_name, test_func in tests:
        try:
            result = test_func(logger)
            test_results[test_name] = result
            status = "通过" if result else "失败"
            logger.info(f"{'✅' if result else '❌'} {test_name}: {status}\n")
        except Exception as e:
            test_results[test_name] = False
            logger.error(f"❌ {test_name}: 异常 - {e}\n")
    
    # 生成测试报告
    report = generate_test_report(logger, test_results)
    
    # 显示最终结果
    print("=" * 50)
    print(f"🧪 测试完成！通过率: {report['success_rate']}")
    print(f"📊 通过测试: {report['passed_tests']}/{report['total_tests']}")
    
    if report['system_ready']:
        print("🎉 系统已就绪，可以正常使用！")
        print("\n💡 建议下一步:")
        print("1. 运行: python knowledge_management/scripts/start_system.py")
        print("2. 查看文档: knowledge_management/docs/claude_development_guide.md")
    else:
        print("⚠️ 系统存在问题，请检查失败的测试项")
        print("📋 建议:")
        print("1. 确保Neo4j服务正在运行")
        print("2. 检查配置文件是否正确")
        print("3. 确认所有依赖已安装")
    
    return report['system_ready']

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)