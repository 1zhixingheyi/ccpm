#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
统一知识管理桥梁
整合项目知识管理与个人全域知识管理
"""

import asyncio
import json
import logging
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

try:
    from neo4j import GraphDatabase
    NEO4J_AVAILABLE = True
except ImportError:
    NEO4J_AVAILABLE = False
    print("警告: neo4j包未安装，将使用模拟模式")

# 导入现有模块
try:
    from knowledge_management.tools.realtime_updater import RealTimeKnowledgeUpdater
    from knowledge_management.integration.混合Neo4j管理器 import 混合Neo4j管理器
    EXISTING_MODULES_AVAILABLE = True
except ImportError:
    EXISTING_MODULES_AVAILABLE = False
    print("警告: 现有知识管理模块不可用")

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(
            'E:/AI/code_2/lianghua/lianghuakaifa_v2/knowledge_management/logs/unified_bridge.log',
            encoding='utf-8'
        ),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class UnifiedKnowledgeManager:
    """统一知识管理器 - 整合项目和个人知识"""
    
    def __init__(self, config_path: str = None):
        self.config = self._load_config(config_path)
        self.neo4j_manager = None
        self.project_updater = None
        self.personal_bridge = None
        self.is_initialized = False
        
        logger.info("统一知识管理器初始化...")
    
    def _load_config(self, config_path: str = None) -> Dict:
        """加载统一配置"""
        if not config_path:
            config_path = "E:/AI/code_2/lianghua/lianghuakaifa_v2/knowledge_management/config/unified_knowledge_config.json"
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            logger.info(f"配置加载成功: {config_path}")
            return config
        except Exception as e:
            logger.error(f"配置加载失败: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict:
        """获取默认配置"""
        return {
            "neo4j_config": {
                "uri": "bolt://localhost:7687",
                "user": "neo4j",
                "password": "liuyan860721",
                "database": "lianghuakaifa"
            },
            "knowledge_sources": {
                "project_knowledge": {
                    "path": "E:/AI/code_2/lianghua/lianghuakaifa_v2",
                    "type": "project_files",
                    "namespace": "Project"
                },
                "personal_knowledge": {
                    "path": "E:/AI/code_2/lianghua/lianghuakaifa_v2/knowledge_management/personal_knowledge",
                    "type": "logseq_markdown", 
                    "namespace": "Personal"
                }
            }
        }
    
    async def initialize(self):
        """初始化统一知识管理系统"""
        try:
            # 1. 初始化Neo4j连接
            if NEO4J_AVAILABLE:
                await self._initialize_neo4j()
            
            # 2. 初始化项目知识管理
            if EXISTING_MODULES_AVAILABLE:
                await self._initialize_project_knowledge()
            
            # 3. 初始化个人知识管理
            await self._initialize_personal_knowledge()
            
            # 4. 设置命名空间和索引
            await self._setup_namespaces()
            
            self.is_initialized = True
            logger.info("统一知识管理系统初始化完成")
            
        except Exception as e:
            logger.error(f"初始化失败: {e}")
            raise
    
    async def _initialize_neo4j(self):
        """初始化Neo4j连接"""
        try:
            neo4j_config = self.config['neo4j_config']
            
            if EXISTING_MODULES_AVAILABLE:
                # 使用现有的混合管理器
                self.neo4j_manager = 混合Neo4j管理器(neo4j_config)
                await self.neo4j_manager.initialize()
            else:
                # 使用基础Neo4j驱动
                self.driver = GraphDatabase.driver(
                    neo4j_config['uri'],
                    auth=(neo4j_config['user'], neo4j_config['password'])
                )
                
                # 测试连接
                with self.driver.session() as session:
                    result = session.run("RETURN 1 as test")
                    if result.single():
                        logger.info("Neo4j连接成功")
            
        except Exception as e:
            logger.error(f"Neo4j初始化失败: {e}")
            raise
    
    async def _initialize_project_knowledge(self):
        """初始化项目知识管理"""
        try:
            project_config = self.config['knowledge_sources']['project_knowledge']
            
            if EXISTING_MODULES_AVAILABLE:
                # 使用现有的实时更新器
                self.project_updater = RealTimeKnowledgeUpdater(
                    project_path=project_config['path'],
                    neo4j_config=self.config['neo4j_config']
                )
                logger.info("项目知识管理初始化成功")
            
        except Exception as e:
            logger.error(f"项目知识管理初始化失败: {e}")
    
    async def _initialize_personal_knowledge(self):
        """初始化个人知识管理"""
        try:
            personal_config = self.config['knowledge_sources']['personal_knowledge']
            personal_path = Path(personal_config['path'])
            
            # 确保目录存在
            personal_path.mkdir(parents=True, exist_ok=True)
            (personal_path / 'pages').mkdir(exist_ok=True)
            (personal_path / 'journals').mkdir(exist_ok=True)
            (personal_path / 'assets').mkdir(exist_ok=True)
            
            # 导入个人知识桥梁（如果需要）
            from .logseq_bridge import LogseqPersonalBridge
            self.personal_bridge = LogseqPersonalBridge(
                logseq_path=str(personal_path),
                neo4j_config=self.config['neo4j_config'],
                namespace="Personal"
            )
            
            logger.info("个人知识管理初始化成功")
            
        except Exception as e:
            logger.info("个人知识管理使用基础模式")
    
    async def _setup_namespaces(self):
        """设置命名空间和索引"""
        if not NEO4J_AVAILABLE:
            return
        
        try:
            with self.driver.session() as session:
                # 创建命名空间索引
                indexes = [
                    "CREATE INDEX unified_page_idx IF NOT EXISTS FOR (p:Page) ON (p.namespace, p.title)",
                    "CREATE INDEX unified_tag_idx IF NOT EXISTS FOR (t:Tag) ON (t.namespace, t.name)",
                    "CREATE FULLTEXT INDEX unified_content_idx IF NOT EXISTS FOR (p:Page) ON EACH [p.title, p.content]"
                ]
                
                for index in indexes:
                    try:
                        session.run(index)
                    except Exception as e:
                        logger.debug(f"索引创建跳过: {e}")
                
                logger.info("命名空间和索引设置完成")
                
        except Exception as e:
            logger.error(f"命名空间设置失败: {e}")
    
    async def sync_all_knowledge(self):
        """同步所有知识源"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            # 同步项目知识
            if self.project_updater:
                logger.info("开始同步项目知识...")
                await self.project_updater.full_update()
            
            # 同步个人知识
            if self.personal_bridge:
                logger.info("开始同步个人知识...")
                await self.personal_bridge.full_sync()
            
            logger.info("所有知识源同步完成")
            
        except Exception as e:
            logger.error(f"知识同步失败: {e}")
    
    async def search_unified_knowledge(self, query: str, 
                                     namespace: str = None,
                                     limit: int = 10) -> List[Dict]:
        """统一知识搜索"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            if self.neo4j_manager:
                # 使用混合管理器搜索
                return await self.neo4j_manager.search_knowledge(
                    query=query,
                    namespace=namespace,
                    limit=limit
                )
            else:
                # 使用基础搜索
                return await self._basic_search(query, namespace, limit)
            
        except Exception as e:
            logger.error(f"统一搜索失败: {e}")
            return []
    
    async def _basic_search(self, query: str, namespace: str, limit: int) -> List[Dict]:
        """基础搜索实现"""
        if not NEO4J_AVAILABLE:
            return []
        
        try:
            with self.driver.session() as session:
                cypher = """
                MATCH (p:Page)
                WHERE ($namespace IS NULL OR p.namespace = $namespace)
                  AND (p.title CONTAINS $query OR p.content CONTAINS $query)
                RETURN p.namespace as namespace, p.title as title, 
                       p.content as content, p.tags as tags
                ORDER BY 
                  CASE WHEN p.title CONTAINS $query THEN 1 ELSE 2 END,
                  size(p.content) DESC
                LIMIT $limit
                """
                
                result = session.run(cypher, 
                    query=query, 
                    namespace=namespace, 
                    limit=limit
                )
                
                return [dict(record) for record in result]
                
        except Exception as e:
            logger.error(f"基础搜索失败: {e}")
            return []
    
    def start_monitoring(self):
        """启动监控服务"""
        logger.info("启动统一知识管理监控...")
        
        # 启动项目文件监控
        if self.project_updater:
            self.project_updater.start_monitoring()
        
        # 启动个人知识监控
        if self.personal_bridge:
            self.personal_bridge.start_monitoring()
    
    def stop_monitoring(self):
        """停止监控服务"""
        logger.info("停止统一知识管理监控...")
        
        if self.project_updater:
            self.project_updater.stop_monitoring()
        
        if self.personal_bridge:
            self.personal_bridge.stop_monitoring()
    
    async def generate_status_report(self) -> Dict:
        """生成状态报告"""
        try:
            status = {
                "timestamp": datetime.now().isoformat(),
                "system_status": "running" if self.is_initialized else "stopped",
                "knowledge_sources": {},
                "neo4j_status": "unknown"
            }
            
            # 检查Neo4j状态
            if NEO4J_AVAILABLE and hasattr(self, 'driver'):
                try:
                    with self.driver.session() as session:
                        result = session.run("""
                            MATCH (p:Page) 
                            RETURN p.namespace as namespace, count(*) as count
                        """)
                        
                        namespace_counts = {}
                        for record in result:
                            namespace_counts[record['namespace']] = record['count']
                        
                        status["knowledge_sources"] = namespace_counts
                        status["neo4j_status"] = "connected"
                        
                except Exception as e:
                    status["neo4j_status"] = f"error: {e}"
            
            return status
            
        except Exception as e:
            logger.error(f"状态报告生成失败: {e}")
            return {"error": str(e)}
    
    def close(self):
        """关闭连接"""
        if hasattr(self, 'driver') and self.driver:
            self.driver.close()
        
        if self.neo4j_manager:
            self.neo4j_manager.close()
        
        logger.info("统一知识管理器已关闭")

class LogseqPersonalBridge:
    """Logseq个人知识桥梁"""
    
    def __init__(self, logseq_path: str, neo4j_config: Dict, namespace: str = "Personal"):
        self.logseq_path = Path(logseq_path)
        self.namespace = namespace
        self.neo4j_config = neo4j_config
        
    async def full_sync(self):
        """全量同步个人知识"""
        logger.info(f"开始同步个人知识: {self.logseq_path}")
        # 这里实现Logseq Markdown文件的同步逻辑
        pass
    
    def start_monitoring(self):
        """启动文件监控"""
        logger.info("启动个人知识文件监控")
        pass
    
    def stop_monitoring(self):
        """停止文件监控"""
        logger.info("停止个人知识文件监控")
        pass

# CLI接口
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="统一知识管理系统")
    parser.add_argument("--config", help="配置文件路径")
    parser.add_argument("--sync", action="store_true", help="执行全量同步")
    parser.add_argument("--daemon", action="store_true", help="守护进程模式")
    parser.add_argument("--search", help="搜索知识库")
    parser.add_argument("--status", action="store_true", help="查看系统状态")
    
    args = parser.parse_args()
    
    async def main():
        manager = UnifiedKnowledgeManager(args.config)
        
        try:
            if args.sync:
                await manager.sync_all_knowledge()
            elif args.search:
                results = await manager.search_unified_knowledge(args.search)
                for result in results:
                    print(f"[{result.get('namespace', 'Unknown')}] {result.get('title', 'No Title')}")
                    print(f"  {result.get('content', '')[:100]}...")
                    print()
            elif args.status:
                status = await manager.generate_status_report()
                print(json.dumps(status, indent=2, ensure_ascii=False))
            elif args.daemon:
                await manager.initialize()
                manager.start_monitoring()
                print("统一知识管理系统已启动，按 Ctrl+C 停止...")
                try:
                    while True:
                        await asyncio.sleep(1)
                except KeyboardInterrupt:
                    print("\n正在停止服务...")
            else:
                print("请指定操作: --sync, --search, --status, 或 --daemon")
        
        finally:
            manager.stop_monitoring()
            manager.close()
    
    asyncio.run(main())