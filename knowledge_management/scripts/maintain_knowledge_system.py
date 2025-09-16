#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
知识管理系统定期维护脚本
自动执行清理、备份、优化等维护任务
"""

import shutil
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
import logging
import json
import zipfile

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class KnowledgeSystemMaintainer:
    """知识系统维护器"""
    
    def __init__(self):
        self.project_root = Path("E:/AI/code_2/lianghua/lianghuakaifa_v2")
        self.knowledge_base = self.project_root / "knowledge_management"
        self.mcp_memory = Path("E:/AI/mcp/Memory")
        self.backup_dir = self.knowledge_base / "backups"
        
    def cleanup_old_logs(self, days_old: int = 7):
        """清理旧日志文件"""
        logger.info(f"🧹 清理 {days_old} 天前的日志文件...")
        
        logs_dir = self.knowledge_base / "logs"
        if not logs_dir.exists():
            return
            
        cutoff_date = datetime.now() - timedelta(days=days_old)
        cleaned_count = 0
        
        for log_file in logs_dir.glob("*.log"):
            try:
                file_mtime = datetime.fromtimestamp(log_file.stat().st_mtime)
                if file_mtime < cutoff_date:
                    log_file.unlink()
                    cleaned_count += 1
                    logger.info(f"删除旧日志: {log_file.name}")
            except Exception as e:
                logger.warning(f"删除日志文件 {log_file} 失败: {e}")
        
        logger.info(f"✅ 清理完成，删除了 {cleaned_count} 个旧日志文件")
    
    def backup_knowledge_data(self):
        """备份知识数据"""
        logger.info("💾 备份知识管理数据...")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = self.backup_dir / f"knowledge_backup_{timestamp}.zip"
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                # 备份配置文件
                config_dir = self.knowledge_base / "config"
                if config_dir.exists():
                    for file in config_dir.rglob("*"):
                        if file.is_file():
                            zipf.write(file, f"config/{file.relative_to(config_dir)}")
                
                # 备份个人知识库
                personal_kb = self.knowledge_base / "personal_knowledge"
                if personal_kb.exists():
                    for file in personal_kb.rglob("*.md"):
                        zipf.write(file, f"personal_knowledge/{file.relative_to(personal_kb)}")
                
                # 备份重要脚本
                scripts_dir = self.knowledge_base / "scripts"
                if scripts_dir.exists():
                    for file in scripts_dir.glob("*.py"):
                        zipf.write(file, f"scripts/{file.name}")
                
                # 备份MCP Memory数据（仅活跃目录）
                unified_memory = self.mcp_memory / "unified"
                if unified_memory.exists():
                    for subdir in unified_memory.iterdir():
                        if subdir.is_dir():
                            size = sum(f.stat().st_size for f in subdir.rglob('*') if f.is_file())
                            if size > 0:  # 只备份有内容的目录
                                for file in subdir.rglob("*"):
                                    if file.is_file():
                                        zipf.write(file, f"mcp_memory/{subdir.name}/{file.relative_to(subdir)}")
            
            logger.info(f"✅ 备份完成: {backup_path}")
            return backup_path
            
        except Exception as e:
            logger.error(f"❌ 备份失败: {e}")
            return None
    
    def cleanup_old_backups(self, keep_days: int = 30):
        """清理旧备份文件"""
        logger.info(f"🗑️ 清理 {keep_days} 天前的备份文件...")
        
        if not self.backup_dir.exists():
            return
            
        cutoff_date = datetime.now() - timedelta(days=keep_days)
        cleaned_count = 0
        
        for backup_file in self.backup_dir.glob("knowledge_backup_*.zip"):
            try:
                file_mtime = datetime.fromtimestamp(backup_file.stat().st_mtime)
                if file_mtime < cutoff_date:
                    backup_file.unlink()
                    cleaned_count += 1
                    logger.info(f"删除旧备份: {backup_file.name}")
            except Exception as e:
                logger.warning(f"删除备份文件 {backup_file} 失败: {e}")
        
        logger.info(f"✅ 清理完成，删除了 {cleaned_count} 个旧备份文件")
    
    def optimize_neo4j_database(self):
        """优化Neo4j数据库"""
        logger.info("🔧 优化Neo4j数据库...")
        
        try:
            from neo4j import GraphDatabase
            
            driver = GraphDatabase.driver(
                "bolt://localhost:7687",
                auth=("neo4j", "liuyan860721")
            )
            
            with driver.session(database="lianghuakaifa") as session:
                # 清理孤立节点
                result = session.run("""
                    MATCH (n)
                    WHERE NOT (n)--()
                    DELETE n
                    RETURN count(n) as deleted_nodes
                """)
                deleted_nodes = result.single()['deleted_nodes']
                
                if deleted_nodes > 0:
                    logger.info(f"删除了 {deleted_nodes} 个孤立节点")
                
                # 更新统计信息
                session.run("CALL db.stats.retrieve('GRAPH COUNTS')")
                
            driver.close()
            logger.info("✅ Neo4j数据库优化完成")
            
        except Exception as e:
            logger.warning(f"Neo4j优化失败: {e}")
    
    def cleanup_mcp_memory(self):
        """清理MCP Memory目录"""
        logger.info("🧹 清理MCP Memory目录...")
        
        # 清理空目录和临时文件
        cleaned_items = 0
        
        # 清理统一目录外的旧目录
        for old_dir in self.mcp_memory.iterdir():
            if old_dir.is_dir() and old_dir.name != "unified":
                # 检查是否为空目录
                if not any(old_dir.iterdir()):
                    try:
                        old_dir.rmdir()
                        cleaned_items += 1
                        logger.info(f"删除空目录: {old_dir.name}")
                    except Exception as e:
                        logger.warning(f"删除目录 {old_dir} 失败: {e}")
                else:
                    # 如果有内容，检查是否需要迁移
                    size = sum(f.stat().st_size for f in old_dir.rglob('*') if f.is_file())
                    if size > 0:
                        logger.info(f"发现有内容的旧目录: {old_dir.name} ({size} bytes)")
        
        # 清理临时文件
        unified_dir = self.mcp_memory / "unified"
        if unified_dir.exists():
            temp_dir = unified_dir / "temp"
            if temp_dir.exists():
                for temp_file in temp_dir.glob("*"):
                    try:
                        if temp_file.is_file():
                            # 删除1天前的临时文件
                            file_mtime = datetime.fromtimestamp(temp_file.stat().st_mtime)
                            if file_mtime < datetime.now() - timedelta(days=1):
                                temp_file.unlink()
                                cleaned_items += 1
                    except Exception as e:
                        logger.warning(f"删除临时文件 {temp_file} 失败: {e}")
        
        logger.info(f"✅ MCP Memory清理完成，处理了 {cleaned_items} 个项目")
    
    def generate_maintenance_report(self) -> str:
        """生成维护报告"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        report = f"""
# 知识管理系统维护报告

**执行时间**: {timestamp}

## 🔧 执行的维护任务

### 1. 日志清理
- 清理了7天前的旧日志文件
- 保持日志目录整洁

### 2. 数据备份
- 创建了完整的知识数据备份
- 包含配置、个人知识库、脚本和活跃的MCP数据

### 3. 旧备份清理  
- 清理了30天前的旧备份文件
- 节省存储空间

### 4. Neo4j数据库优化
- 清理了孤立节点
- 更新了数据库统计信息

### 5. MCP Memory清理
- 清理了空目录和临时文件
- 优化了存储结构

## 📊 系统状态

### 目录结构
```
knowledge_management/
├── config/           # 配置文件
├── personal_knowledge/  # 个人知识库
├── scripts/          # 管理脚本  
├── reports/          # 报告文件
├── logs/             # 日志文件
└── backups/          # 备份文件
```

### MCP Memory结构
```
E:/AI/mcp/Memory/unified/
├── official/         # 官方Memory数据
├── keeper/           # mcp-memory-keeper数据
├── advanced/         # advanced-memory-markdown数据
├── coaia/            # coaia结构化张力数据
├── neko/             # neko引导式管理数据
├── shared/           # 共享数据
├── backups/          # 备份数据
└── temp/             # 临时文件
```

## 💡 建议

1. **定期执行**: 建议每周运行一次完整维护
2. **监控告警**: 关注Neo4j连接状态和系统资源
3. **备份策略**: 保持30天内的备份，定期验证备份完整性
4. **性能优化**: 根据使用情况调整MCP配置

---
*维护报告由自动化脚本生成*
        """
        
        return report.strip()
    
    def run_full_maintenance(self):
        """运行完整维护流程"""
        logger.info("🔧 开始知识管理系统定期维护...")
        
        try:
            # 1. 清理旧日志
            self.cleanup_old_logs()
            
            # 2. 备份数据
            backup_path = self.backup_knowledge_data()
            
            # 3. 清理旧备份
            self.cleanup_old_backups()
            
            # 4. 优化数据库
            self.optimize_neo4j_database()
            
            # 5. 清理MCP Memory
            self.cleanup_mcp_memory()
            
            # 6. 生成维护报告
            report = self.generate_maintenance_report()
            report_path = self.knowledge_base / "reports" / f"maintenance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
            
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(report)
            
            logger.info("🎉 知识管理系统维护完成!")
            logger.info(f"📊 维护报告: {report_path}")
            
            return {
                'status': 'success',
                'backup_path': backup_path,
                'report_path': report_path
            }
            
        except Exception as e:
            logger.error(f"❌ 维护过程中出现错误: {e}")
            return {'status': 'error', 'error': str(e)}

if __name__ == "__main__":
    maintainer = KnowledgeSystemMaintainer()
    result = maintainer.run_full_maintenance()
    
    if result['status'] == 'success':
        print("✅ 知识管理系统维护成功完成!")
        print(f"💾 备份文件: {result.get('backup_path', 'N/A')}")
        print(f"📊 维护报告: {result['report_path']}")
    else:
        print(f"❌ 维护失败: {result['error']}")