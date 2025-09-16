#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Claude知识管理系统启动脚本
Claude Knowledge Management System Startup Script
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
    
    log_file = log_dir / f"system_startup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    return logging.getLogger(__name__)

def load_config():
    """加载配置"""
    config_file = project_root / "knowledge_management" / "config" / "claude_knowledge_config.json"
    
    if config_file.exists():
        with open(config_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    else:
        raise FileNotFoundError(f"配置文件不存在: {config_file}")

def main():
    print("🚀 启动Claude知识管理系统...")
    print("=" * 50)
    
    logger = setup_logging()
    
    try:
        # 1. 加载配置
        logger.info("📋 加载系统配置...")
        config = load_config()
        logger.info("✅ 配置加载成功")
        
        # 2. 启动知识管理桥接器
        logger.info("🌉 启动知识管理桥接器...")
        from knowledge_management.integration.claude_knowledge_bridge import get_claude_knowledge_bridge
        
        bridge = get_claude_knowledge_bridge(config)
        logger.info("✅ 桥接器初始化完成")
        
        # 3. 启动集成监控
        if config.get("monitoring", {}).get("enabled", True):
            logger.info("👁️ 启动集成监控...")
            success = bridge.start_integrated_monitoring()
            if success:
                logger.info("✅ 集成监控启动成功")
                
                # 显示监控目录
                watch_dirs = config["monitoring"]["watch_directories"]
                logger.info("📁 监控目录:")
                for i, dir_name in enumerate(watch_dirs, 1):
                    logger.info(f"  {i}. {dir_name}")
                    
            else:
                logger.error("❌ 集成监控启动失败")
                return False
        
        # 4. 显示系统状态
        logger.info("📊 获取系统状态...")
        status = bridge.get_system_status()
        
        logger.info("✅ 系统状态:")
        logger.info(f"  - 处理知识总数: {status['bridge_statistics']['total_processed']}")
        logger.info(f"  - 会话监控: {status['components_status']['session_monitor']}")
        logger.info(f"  - 知识捕获器: {status['components_status']['knowledge_capture']}")
        
        # 5. 创建会话记录
        session_info = {
            "session_id": bridge.knowledge_capture.current_session_id,
            "started_at": datetime.now().isoformat(),
            "config": config,
            "system_status": status
        }
        
        session_file = project_root / "knowledge_management" / "sessions" / f"session_{bridge.knowledge_capture.current_session_id}.json"
        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(session_info, f, indent=2, ensure_ascii=False)
        
        logger.info(f"📝 会话记录已创建: {session_file}")
        
        # 6. 显示使用指南
        print("\n" + "=" * 50)
        print("🎉 Claude知识管理系统启动成功！")
        print("\n💡 使用方法:")
        print("1. 在Python中使用:")
        print("   from knowledge_management.integration.claude_knowledge_bridge import claude_interaction")
        print("   result = claude_interaction(user_message, claude_response)")
        print("")
        print("2. 捕获技术决策:")
        print("   from knowledge_management.integration.claude_knowledge_bridge import capture_decision")
        print("   capture_decision(title, content, alternatives, reasoning)")
        print("")
        print("3. 搜索知识:")
        print("   from knowledge_management.integration.claude_knowledge_bridge import search_development_knowledge")
        print("   results = search_development_knowledge(query)")
        print("")
        print("4. 查看系统状态:")
        print("   from knowledge_management.integration.claude_knowledge_bridge import get_knowledge_system_status")
        print("   status = get_knowledge_system_status()")
        print("")
        print(f"📋 会话ID: {bridge.knowledge_capture.current_session_id}")
        print(f"📁 日志位置: knowledge_management/logs/")
        print(f"⚙️ 配置文件: knowledge_management/config/claude_knowledge_config.json")
        
        # 保持系统运行
        input("\n按Enter键停止系统...")
        
        # 停止系统
        logger.info("🛑 停止系统...")
        bridge.close()
        logger.info("✅ 系统已关闭")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 系统启动失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)