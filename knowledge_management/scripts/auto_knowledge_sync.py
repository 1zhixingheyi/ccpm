#!/usr/bin/env python3
"""
自动化知识同步定时任务脚本
定期检查文件变更并同步到Neo4j知识图谱

Author: 量化团队
Created: 2025-09-11
"""

import os
import sys
import time
import logging
import schedule
from datetime import datetime
from typing import Dict, List
from pathlib import Path

# 添加项目根目录到Python路径
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from knowledge_management.scripts.knowledge_sync import KnowledgeSync
from config.neo4j_config import get_neo4j_config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/auto_knowledge_sync.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class AutoKnowledgeSync:
    """自动化知识同步管理器"""
    
    def __init__(self):
        self.knowledge_sync = KnowledgeSync()
        self.sync_statistics = {
            'total_runs': 0,
            'successful_runs': 0,
            'failed_runs': 0,
            'last_sync_time': None,
            'last_error': None
        }
        
    def run_sync(self):
        """执行一次完整的知识同步"""
        start_time = datetime.now()
        logger.info("🔄 开始自动知识同步...")
        
        try:
            # 执行知识同步
            result = self.knowledge_sync.run_sync()
            
            # 更新统计信息
            self.sync_statistics['total_runs'] += 1
            self.sync_statistics['successful_runs'] += 1
            self.sync_statistics['last_sync_time'] = start_time
            self.sync_statistics['last_error'] = None
            
            duration = (datetime.now() - start_time).total_seconds()
            logger.info(f"✅ 知识同步完成！耗时: {duration:.2f}秒")
            logger.info(f"📊 同步统计: {result}")
            
            # 生成简要报告
            self._generate_sync_report(result, duration)
            
        except Exception as e:
            self.sync_statistics['total_runs'] += 1
            self.sync_statistics['failed_runs'] += 1
            self.sync_statistics['last_error'] = str(e)
            
            logger.error(f"❌ 知识同步失败: {e}")
            self._handle_sync_error(e)
    
    def _generate_sync_report(self, sync_result: Dict, duration: float):
        """生成同步报告"""
        report_content = f"""# 自动知识同步报告
生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 📊 本次同步统计
- **同步耗时**: {duration:.2f}秒
- **处理文件数**: {sync_result.get('processed_files', 0)}
- **新增文件**: {sync_result.get('new_files', 0)}
- **更新文件**: {sync_result.get('updated_files', 0)}
- **创建关系**: {sync_result.get('new_relationships', 0)}

## 📈 累计统计
- **总运行次数**: {self.sync_statistics['total_runs']}
- **成功次数**: {self.sync_statistics['successful_runs']}
- **失败次数**: {self.sync_statistics['failed_runs']}
- **成功率**: {(self.sync_statistics['successful_runs'] / max(1, self.sync_statistics['total_runs']) * 100):.1f}%

## 📅 运行状态
- **上次同步时间**: {self.sync_statistics['last_sync_time']}
- **运行状态**: {'正常' if not self.sync_statistics['last_error'] else '异常'}

---
*由自动化知识同步系统生成*
"""
        
        # 保存报告
        report_dir = Path("E:/AI/知识库/量化交易/reports")
        report_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_path = report_dir / f"auto_sync_report_{timestamp}.md"
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report_content)
            
        logger.info(f"📋 同步报告已保存: {report_path}")
    
    def _handle_sync_error(self, error: Exception):
        """处理同步错误"""
        error_log = f"""
错误时间: {datetime.now()}
错误类型: {type(error).__name__}
错误信息: {str(error)}
运行统计: {self.sync_statistics}
"""
        
        # 记录错误到文件
        error_log_path = Path("logs/sync_errors.log")
        error_log_path.parent.mkdir(exist_ok=True)
        
        with open(error_log_path, 'a', encoding='utf-8') as f:
            f.write(error_log)
    
    def health_check(self):
        """健康检查：验证Neo4j连接和系统状态"""
        try:
            config = get_neo4j_config()
            from neo4j import GraphDatabase
            
            with GraphDatabase.driver(config.uri, auth=(config.user, config.password)) as driver:
                with driver.session() as session:
                    result = session.run("MATCH (n) RETURN count(n) as node_count")
                    node_count = result.single()["node_count"]
                    
            logger.info(f"💚 健康检查通过 - Neo4j节点数: {node_count}")
            return True
            
        except Exception as e:
            logger.error(f"💔 健康检查失败: {e}")
            return False
    
    def run_scheduled_sync(self):
        """计划任务执行的同步（包含健康检查）"""
        if self.health_check():
            self.run_sync()
        else:
            logger.warning("⚠️ 健康检查失败，跳过本次同步")

def setup_schedule():
    """设置定时任务"""
    sync_manager = AutoKnowledgeSync()
    
    # 每30分钟执行一次知识同步
    schedule.every(30).minutes.do(sync_manager.run_scheduled_sync)
    
    # 每天早上9点执行完整同步
    schedule.every().day.at("09:00").do(sync_manager.run_sync)
    
    # 每天晚上9点执行完整同步
    schedule.every().day.at("21:00").do(sync_manager.run_sync)
    
    # 每小时进行健康检查
    schedule.every().hour.do(sync_manager.health_check)
    
    logger.info("📅 定时任务设置完成:")
    logger.info("  - 每30分钟: 增量知识同步")  
    logger.info("  - 每天09:00: 完整知识同步")
    logger.info("  - 每天21:00: 完整知识同步")
    logger.info("  - 每小时: 系统健康检查")
    
    return sync_manager

def main():
    """主函数：启动自动化知识同步服务"""
    print("========================================")
    print("   量化交易知识管理系统 - 自动同步服务")
    print("========================================")
    
    # 创建日志目录
    os.makedirs("logs", exist_ok=True)
    
    # 设置定时任务
    sync_manager = setup_schedule()
    
    # 立即执行一次同步（启动时）
    logger.info("🚀 启动时执行初始同步...")
    sync_manager.run_sync()
    
    # 开始定时任务循环
    logger.info("⏰ 进入定时任务循环...")
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # 每分钟检查一次
    except KeyboardInterrupt:
        logger.info("🛑 收到停止信号，正在关闭服务...")
    except Exception as e:
        logger.error(f"💥 服务异常退出: {e}")
    finally:
        logger.info("👋 自动同步服务已停止")

if __name__ == "__main__":
    main()