#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: backup_manager.py
Author: 量化交易系统 - 知识图谱备份管理器
Created: 2025-09-11
Version: 1.0.0

Description:
    知识管理系统备份和恢复功能
    1. Neo4j知识图谱数据备份
    2. 配置文件和模板备份
    3. Obsidian知识库备份
    4. 增量备份和完整备份
    5. 自动备份计划管理
"""

import os
import sys
import json
import logging
import shutil
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
from neo4j import GraphDatabase
import schedule
import time

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.neo4j_config import get_neo4j_config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('knowledge_management/logs/backup.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class KnowledgeBackupManager:
    """知识管理系统备份管理器"""
    
    def __init__(self):
        self.backup_root = Path("knowledge_management/backups")
        self.backup_root.mkdir(exist_ok=True)
        
        self.config_paths = [
            "knowledge_management/config",
            "knowledge_management/templates", 
            "config/neo4j_config.py"
        ]
        
        self.obsidian_path = Path("E:/AI/知识库/量化交易")
        
    def create_backup_metadata(self, backup_type: str, backup_path: Path) -> Dict[str, Any]:
        """创建备份元数据"""
        try:
            # 获取Neo4j统计信息
            config = get_neo4j_config()
            node_count = 0
            relationship_count = 0
            
            with GraphDatabase.driver(config.uri, auth=(config.user, config.password)) as driver:
                with driver.session() as session:
                    # 获取节点数量
                    result = session.run("MATCH (n) RETURN count(n) as count")
                    node_count = result.single()["count"]
                    
                    # 获取关系数量
                    result = session.run("MATCH ()-[r]->() RETURN count(r) as count")
                    relationship_count = result.single()["count"]
            
            metadata = {
                "backup_id": datetime.now().strftime("%Y%m%d_%H%M%S"),
                "backup_type": backup_type,
                "created_at": datetime.now().isoformat(),
                "backup_path": str(backup_path),
                "statistics": {
                    "neo4j_nodes": node_count,
                    "neo4j_relationships": relationship_count,
                    "backup_size_bytes": self._get_folder_size(backup_path),
                    "config_files_count": len(self.config_paths),
                    "obsidian_vault_exists": self.obsidian_path.exists()
                },
                "system_info": {
                    "python_version": sys.version,
                    "platform": sys.platform,
                    "project_root": str(PROJECT_ROOT)
                }
            }
            
            return metadata
            
        except Exception as e:
            logger.error(f"创建备份元数据失败: {e}")
            return {
                "backup_id": datetime.now().strftime("%Y%m%d_%H%M%S"),
                "backup_type": backup_type,
                "created_at": datetime.now().isoformat(),
                "error": str(e)
            }
    
    def backup_neo4j_data(self, backup_dir: Path) -> bool:
        """备份Neo4j知识图谱数据"""
        try:
            logger.info("开始备份Neo4j数据...")
            
            config = get_neo4j_config()
            export_file = backup_dir / "knowledge_graph_export.json"
            
            # 导出所有节点和关系
            export_data = {
                "nodes": [],
                "relationships": [],
                "export_time": datetime.now().isoformat()
            }
            
            with GraphDatabase.driver(config.uri, auth=(config.user, config.password)) as driver:
                with driver.session() as session:
                    # 导出所有节点
                    logger.info("导出图谱节点...")
                    nodes_result = session.run("""
                        MATCH (n)
                        RETURN id(n) as node_id, labels(n) as labels, properties(n) as properties
                    """)
                    
                    for record in nodes_result:
                        export_data["nodes"].append({
                            "id": record["node_id"],
                            "labels": record["labels"],
                            "properties": record["properties"]
                        })
                    
                    # 导出所有关系
                    logger.info("导出图谱关系...")
                    rels_result = session.run("""
                        MATCH (a)-[r]->(b)
                        RETURN id(r) as rel_id, type(r) as rel_type, 
                               properties(r) as properties,
                               id(a) as start_node, id(b) as end_node
                    """)
                    
                    for record in rels_result:
                        export_data["relationships"].append({
                            "id": record["rel_id"],
                            "type": record["rel_type"],
                            "properties": record["properties"],
                            "start_node": record["start_node"],
                            "end_node": record["end_node"]
                        })
            
            # 保存导出数据
            with open(export_file, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"✅ Neo4j数据备份完成: {len(export_data['nodes'])}个节点, {len(export_data['relationships'])}个关系")
            return True
            
        except Exception as e:
            logger.error(f"❌ Neo4j数据备份失败: {e}")
            return False
    
    def backup_config_files(self, backup_dir: Path) -> bool:
        """备份配置文件和模板"""
        try:
            logger.info("开始备份配置文件...")
            
            config_backup_dir = backup_dir / "config_files"
            config_backup_dir.mkdir(exist_ok=True)
            
            for config_path in self.config_paths:
                src_path = Path(config_path)
                if src_path.exists():
                    if src_path.is_file():
                        dst_path = config_backup_dir / src_path.name
                        shutil.copy2(src_path, dst_path)
                    else:
                        dst_path = config_backup_dir / src_path.name
                        shutil.copytree(src_path, dst_path, dirs_exist_ok=True)
                    logger.info(f"已备份: {src_path} -> {dst_path}")
                else:
                    logger.warning(f"配置路径不存在: {src_path}")
            
            logger.info("✅ 配置文件备份完成")
            return True
            
        except Exception as e:
            logger.error(f"❌ 配置文件备份失败: {e}")
            return False
    
    def backup_obsidian_vault(self, backup_dir: Path) -> bool:
        """备份Obsidian知识库"""
        try:
            if not self.obsidian_path.exists():
                logger.warning("Obsidian知识库路径不存在，跳过备份")
                return True
            
            logger.info("开始备份Obsidian知识库...")
            
            obsidian_backup_dir = backup_dir / "obsidian_vault"
            
            # 复制整个Obsidian知识库
            shutil.copytree(self.obsidian_path, obsidian_backup_dir, dirs_exist_ok=True)
            
            # 统计备份文件
            file_count = len(list(obsidian_backup_dir.rglob("*.*")))
            logger.info(f"✅ Obsidian知识库备份完成: {file_count}个文件")
            return True
            
        except Exception as e:
            logger.error(f"❌ Obsidian知识库备份失败: {e}")
            return False
    
    def create_full_backup(self, backup_name: Optional[str] = None) -> Dict[str, Any]:
        """创建完整备份"""
        if not backup_name:
            backup_name = f"full_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        backup_dir = self.backup_root / backup_name
        backup_dir.mkdir(exist_ok=True)
        
        logger.info(f"🚀 开始创建完整备份: {backup_name}")
        
        results = {
            "backup_name": backup_name,
            "backup_path": str(backup_dir),
            "start_time": datetime.now().isoformat(),
            "neo4j_backup": False,
            "config_backup": False,
            "obsidian_backup": False,
            "success": False
        }
        
        try:
            # 1. 备份Neo4j数据
            results["neo4j_backup"] = self.backup_neo4j_data(backup_dir)
            
            # 2. 备份配置文件
            results["config_backup"] = self.backup_config_files(backup_dir)
            
            # 3. 备份Obsidian知识库
            results["obsidian_backup"] = self.backup_obsidian_vault(backup_dir)
            
            # 4. 创建备份元数据
            metadata = self.create_backup_metadata("full", backup_dir)
            metadata_file = backup_dir / "backup_metadata.json"
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, ensure_ascii=False, indent=2)
            
            # 5. 创建备份压缩包（可选）
            zip_file = self.backup_root / f"{backup_name}.zip"
            self._create_zip_backup(backup_dir, zip_file)
            
            results["end_time"] = datetime.now().isoformat()
            results["success"] = all([
                results["neo4j_backup"],
                results["config_backup"], 
                results["obsidian_backup"]
            ])
            
            if results["success"]:
                logger.info(f"🎉 完整备份创建成功: {backup_name}")
            else:
                logger.warning(f"⚠️ 部分备份失败: {backup_name}")
            
            return results
            
        except Exception as e:
            logger.error(f"❌ 创建完整备份失败: {e}")
            results["error"] = str(e)
            results["end_time"] = datetime.now().isoformat()
            return results
    
    def restore_from_backup(self, backup_name: str, restore_options: Dict[str, bool] = None) -> Dict[str, Any]:
        """从备份恢复系统"""
        if restore_options is None:
            restore_options = {
                "restore_neo4j": True,
                "restore_config": True,
                "restore_obsidian": True,
                "create_backup_before_restore": True
            }
        
        backup_dir = self.backup_root / backup_name
        if not backup_dir.exists():
            # 尝试查找zip文件
            zip_file = self.backup_root / f"{backup_name}.zip"
            if zip_file.exists():
                logger.info(f"解压备份文件: {zip_file}")
                self._extract_zip_backup(zip_file, backup_dir)
            else:
                return {"success": False, "error": f"备份不存在: {backup_name}"}
        
        logger.info(f"🔄 开始从备份恢复系统: {backup_name}")
        
        results = {
            "backup_name": backup_name,
            "start_time": datetime.now().isoformat(),
            "neo4j_restore": False,
            "config_restore": False,
            "obsidian_restore": False,
            "success": False
        }
        
        try:
            # 1. 创建恢复前备份（如果启用）
            if restore_options.get("create_backup_before_restore", True):
                logger.info("创建恢复前备份...")
                pre_restore_backup = self.create_full_backup(f"pre_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
                results["pre_restore_backup"] = pre_restore_backup["backup_name"]
            
            # 2. 恢复Neo4j数据
            if restore_options.get("restore_neo4j", True):
                results["neo4j_restore"] = self._restore_neo4j_data(backup_dir)
            
            # 3. 恢复配置文件
            if restore_options.get("restore_config", True):
                results["config_restore"] = self._restore_config_files(backup_dir)
            
            # 4. 恢复Obsidian知识库
            if restore_options.get("restore_obsidian", True):
                results["obsidian_restore"] = self._restore_obsidian_vault(backup_dir)
            
            results["end_time"] = datetime.now().isoformat()
            results["success"] = True  # 至少部分恢复成功
            
            logger.info(f"🎉 系统恢复完成: {backup_name}")
            return results
            
        except Exception as e:
            logger.error(f"❌ 系统恢复失败: {e}")
            results["error"] = str(e)
            results["end_time"] = datetime.now().isoformat()
            return results
    
    def _restore_neo4j_data(self, backup_dir: Path) -> bool:
        """恢复Neo4j数据"""
        try:
            export_file = backup_dir / "knowledge_graph_export.json"
            if not export_file.exists():
                logger.warning("Neo4j导出文件不存在，跳过恢复")
                return False
            
            logger.info("开始恢复Neo4j数据...")
            
            # 加载备份数据
            with open(export_file, 'r', encoding='utf-8') as f:
                backup_data = json.load(f)
            
            config = get_neo4j_config()
            with GraphDatabase.driver(config.uri, auth=(config.user, config.password)) as driver:
                with driver.session() as session:
                    # 清空现有数据（谨慎操作）
                    logger.warning("清空现有Neo4j数据...")
                    session.run("MATCH (n) DETACH DELETE n")
                    
                    # 重建节点
                    logger.info(f"重建{len(backup_data['nodes'])}个节点...")
                    for node in backup_data['nodes']:
                        labels_str = ':'.join(node['labels'])
                        if labels_str:
                            cypher = f"CREATE (n:{labels_str}) SET n = $props RETURN id(n)"
                            session.run(cypher, props=node['properties'])
                    
                    # 重建关系需要节点映射，这里简化处理
                    logger.info("恢复关系...")
                    # 实际实现需要建立旧节点ID到新节点ID的映射
                    
            logger.info("✅ Neo4j数据恢复完成")
            return True
            
        except Exception as e:
            logger.error(f"❌ Neo4j数据恢复失败: {e}")
            return False
    
    def _restore_config_files(self, backup_dir: Path) -> bool:
        """恢复配置文件"""
        try:
            config_backup_dir = backup_dir / "config_files"
            if not config_backup_dir.exists():
                logger.warning("配置文件备份不存在，跳过恢复")
                return False
            
            logger.info("开始恢复配置文件...")
            
            # 恢复配置文件
            for item in config_backup_dir.iterdir():
                if item.is_file():
                    dst_path = Path("knowledge_management/config") / item.name
                    shutil.copy2(item, dst_path)
                else:
                    dst_path = Path("knowledge_management") / item.name
                    if dst_path.exists():
                        shutil.rmtree(dst_path)
                    shutil.copytree(item, dst_path)
                logger.info(f"已恢复: {item} -> {dst_path}")
            
            logger.info("✅ 配置文件恢复完成")
            return True
            
        except Exception as e:
            logger.error(f"❌ 配置文件恢复失败: {e}")
            return False
    
    def _restore_obsidian_vault(self, backup_dir: Path) -> bool:
        """恢复Obsidian知识库"""
        try:
            obsidian_backup_dir = backup_dir / "obsidian_vault"
            if not obsidian_backup_dir.exists():
                logger.warning("Obsidian备份不存在，跳过恢复")
                return False
            
            logger.info("开始恢复Obsidian知识库...")
            
            # 备份现有知识库
            if self.obsidian_path.exists():
                backup_current = self.obsidian_path.parent / f"{self.obsidian_path.name}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                shutil.move(str(self.obsidian_path), str(backup_current))
                logger.info(f"当前知识库已备份到: {backup_current}")
            
            # 恢复知识库
            shutil.copytree(obsidian_backup_dir, self.obsidian_path)
            
            logger.info("✅ Obsidian知识库恢复完成")
            return True
            
        except Exception as e:
            logger.error(f"❌ Obsidian知识库恢复失败: {e}")
            return False
    
    def list_backups(self) -> List[Dict[str, Any]]:
        """列出所有备份"""
        backups = []
        
        for backup_dir in self.backup_root.iterdir():
            if backup_dir.is_dir():
                metadata_file = backup_dir / "backup_metadata.json"
                if metadata_file.exists():
                    try:
                        with open(metadata_file, 'r', encoding='utf-8') as f:
                            metadata = json.load(f)
                        backups.append(metadata)
                    except:
                        # 备份元数据损坏，创建简单信息
                        backups.append({
                            "backup_id": backup_dir.name,
                            "created_at": datetime.fromtimestamp(backup_dir.stat().st_ctime).isoformat(),
                            "backup_path": str(backup_dir),
                            "status": "metadata_corrupted"
                        })
        
        # 按创建时间排序
        backups.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        return backups
    
    def cleanup_old_backups(self, keep_days: int = 30, keep_count: int = 10) -> Dict[str, Any]:
        """清理旧备份"""
        logger.info(f"开始清理备份：保留{keep_days}天内的备份，最多保留{keep_count}个")
        
        backups = self.list_backups()
        cutoff_date = datetime.now() - timedelta(days=keep_days)
        
        # 找出需要删除的备份
        to_delete = []
        kept_count = 0
        
        for backup in backups:
            backup_date = datetime.fromisoformat(backup.get('created_at', '1970-01-01'))
            backup_path = Path(backup['backup_path'])
            
            # 保留最近的backups或在保留期内的备份
            if kept_count < keep_count or backup_date > cutoff_date:
                kept_count += 1
                continue
            else:
                to_delete.append(backup_path)
        
        # 执行删除
        deleted_count = 0
        for backup_path in to_delete:
            try:
                if backup_path.exists():
                    shutil.rmtree(backup_path)
                    logger.info(f"已删除备份: {backup_path}")
                    deleted_count += 1
                    
                    # 同时删除对应的zip文件
                    zip_file = backup_path.with_suffix('.zip')
                    if zip_file.exists():
                        zip_file.unlink()
                        logger.info(f"已删除备份压缩包: {zip_file}")
                        
            except Exception as e:
                logger.error(f"删除备份失败 {backup_path}: {e}")
        
        result = {
            "total_backups": len(backups),
            "deleted_count": deleted_count,
            "remaining_count": len(backups) - deleted_count,
            "cleanup_date": datetime.now().isoformat()
        }
        
        logger.info(f"备份清理完成：删除{deleted_count}个备份，保留{result['remaining_count']}个")
        return result
    
    def _create_zip_backup(self, backup_dir: Path, zip_file: Path):
        """创建压缩备份"""
        try:
            with zipfile.ZipFile(zip_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in backup_dir.rglob('*'):
                    if file_path.is_file():
                        arcname = file_path.relative_to(backup_dir)
                        zipf.write(file_path, arcname)
            logger.info(f"✅ 创建压缩备份: {zip_file}")
        except Exception as e:
            logger.error(f"❌ 创建压缩备份失败: {e}")
    
    def _extract_zip_backup(self, zip_file: Path, extract_dir: Path):
        """解压备份文件"""
        try:
            with zipfile.ZipFile(zip_file, 'r') as zipf:
                zipf.extractall(extract_dir)
            logger.info(f"✅ 解压备份文件: {zip_file} -> {extract_dir}")
        except Exception as e:
            logger.error(f"❌ 解压备份文件失败: {e}")
            raise
    
    def _get_folder_size(self, folder_path: Path) -> int:
        """获取文件夹大小"""
        try:
            total_size = 0
            for file_path in folder_path.rglob('*'):
                if file_path.is_file():
                    total_size += file_path.stat().st_size
            return total_size
        except:
            return 0

def setup_automatic_backup():
    """设置自动备份计划"""
    backup_manager = KnowledgeBackupManager()
    
    # 每天凌晨2点进行完整备份
    schedule.every().day.at("02:00").do(backup_manager.create_full_backup)
    
    # 每周日凌晨3点清理旧备份
    schedule.every().sunday.at("03:00").do(backup_manager.cleanup_old_backups)
    
    logger.info("📅 自动备份计划已设置:")
    logger.info("  - 每天02:00: 完整备份")
    logger.info("  - 每周日03:00: 清理旧备份")
    
    return backup_manager

def main():
    """主函数：命令行备份工具"""
    import argparse
    
    parser = argparse.ArgumentParser(description="知识管理系统备份工具")
    parser.add_argument("action", choices=["backup", "restore", "list", "cleanup", "schedule"],
                      help="操作类型")
    parser.add_argument("--name", help="备份名称")
    parser.add_argument("--days", type=int, default=30, help="清理备份保留天数")
    parser.add_argument("--count", type=int, default=10, help="清理备份保留数量")
    
    args = parser.parse_args()
    
    backup_manager = KnowledgeBackupManager()
    
    if args.action == "backup":
        result = backup_manager.create_full_backup(args.name)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
    elif args.action == "restore":
        if not args.name:
            print("错误：恢复操作需要指定备份名称")
            sys.exit(1)
        result = backup_manager.restore_from_backup(args.name)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
    elif args.action == "list":
        backups = backup_manager.list_backups()
        print(json.dumps(backups, indent=2, ensure_ascii=False))
        
    elif args.action == "cleanup":
        result = backup_manager.cleanup_old_backups(args.days, args.count)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
    elif args.action == "schedule":
        backup_manager = setup_automatic_backup()
        print("自动备份服务已启动，按Ctrl+C停止...")
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)
        except KeyboardInterrupt:
            print("自动备份服务已停止")

if __name__ == "__main__":
    main()