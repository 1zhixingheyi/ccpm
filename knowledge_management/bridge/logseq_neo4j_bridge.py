#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Logseq-Neo4j 数据同步桥梁
实现 Logseq Markdown 文件与 Neo4j 知识图谱的双向同步
"""

import asyncio
import hashlib
import json
import logging
import re
import os
from pathlib import Path
from typing import Dict, List, Optional, Set, Any
from dataclasses import dataclass, field
from datetime import datetime
import threading
from queue import Queue

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileModifiedEvent, FileCreatedEvent, FileDeletedEvent

try:
    from neo4j import GraphDatabase
    NEO4J_AVAILABLE = True
except ImportError:
    NEO4J_AVAILABLE = False
    print("警告: neo4j包未安装，将使用模拟模式")

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('E:/AI/code_2/lianghua/lianghuakaifa_v2/knowledge_management/logs/bridge.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class KnowledgeNode:
    """知识节点数据结构"""
    title: str
    content: str
    file_path: str
    tags: List[str] = field(default_factory=list)
    links: List[str] = field(default_factory=list)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    content_hash: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

class SecureHashCalculator:
    """安全哈希计算器 - 使用SHA256替代MD5"""
    
    @staticmethod
    def calculate_file_hash(file_path: Path) -> Optional[str]:
        """计算文件的SHA-256哈希值（Git风格）"""
        try:
            if not file_path.exists():
                return None
                
            with open(file_path, 'rb') as f:
                content = f.read()
            
            # Git风格blob哈希: "blob {size}\0{content}"
            blob_data = f"blob {len(content)}\0".encode() + content
            return hashlib.sha256(blob_data).hexdigest()
            
        except Exception as e:
            logger.error(f"哈希计算失败 {file_path}: {e}")
            return None

class LogseqParser:
    """Logseq Markdown解析器"""
    
    def __init__(self):
        self.block_ref_pattern = re.compile(r'\(\(([^)]+)\)\)')  # ((block-ref))
        self.page_link_pattern = re.compile(r'\[\[([^\]]+)\]\]')  # [[page-link]]
        self.tag_pattern = re.compile(r'#([a-zA-Z\u4e00-\u9fff][a-zA-Z0-9\u4e00-\u9fff_-]*)')  # #标签
        self.metadata_pattern = re.compile(r'^```metadata\s*\n(.*?)\n```', re.MULTILINE | re.DOTALL)
        self.yaml_frontmatter = re.compile(r'^---\s*\n(.*?)\n---\s*\n', re.MULTILINE | re.DOTALL)
    
    def parse_markdown_file(self, file_path: Path) -> Optional[KnowledgeNode]:
        """解析Logseq Markdown文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 提取基本信息
            title = self._extract_title(file_path, content)
            links = self._extract_links(content)
            tags = self._extract_tags(content)
            block_refs = self._extract_block_refs(content)
            metadata = self._extract_metadata(content)
            
            # 获取文件时间信息
            stat = file_path.stat()
            created_at = datetime.fromtimestamp(stat.st_ctime)
            updated_at = datetime.fromtimestamp(stat.st_mtime)
            
            # 计算内容哈希
            content_hash = SecureHashCalculator.calculate_file_hash(file_path)
            
            return KnowledgeNode(
                title=title,
                content=content,
                file_path=str(file_path),
                tags=tags,
                links=links + block_refs,  # 合并页面链接和块引用
                created_at=created_at,
                updated_at=updated_at,
                content_hash=content_hash,
                metadata=metadata
            )
            
        except Exception as e:
            logger.error(f"解析文件失败 {file_path}: {e}")
            return None
    
    def _extract_title(self, file_path: Path, content: str) -> str:
        """提取文件标题"""
        # 1. 优先使用YAML frontmatter中的title
        yaml_match = self.yaml_frontmatter.search(content)
        if yaml_match:
            try:
                import yaml
                frontmatter = yaml.safe_load(yaml_match.group(1))
                if isinstance(frontmatter, dict) and 'title' in frontmatter:
                    return str(frontmatter['title'])
            except:
                pass
        
        # 2. 使用第一个#标题
        title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        if title_match:
            return title_match.group(1).strip()
        
        # 3. 使用文件名（去掉.md扩展名）
        return file_path.stem
    
    def _extract_links(self, content: str) -> List[str]:
        """提取双向链接 [[链接名]]"""
        return [match.group(1) for match in self.page_link_pattern.finditer(content)]
    
    def _extract_tags(self, content: str) -> List[str]:
        """提取标签 #标签名"""
        return list(set(match.group(1) for match in self.tag_pattern.finditer(content)))
    
    def _extract_block_refs(self, content: str) -> List[str]:
        """提取块引用 ((block-ref))"""
        return [match.group(1) for match in self.block_ref_pattern.finditer(content)]
    
    def _extract_metadata(self, content: str) -> Dict[str, Any]:
        """提取元数据"""
        metadata = {}
        
        # 从YAML frontmatter提取
        yaml_match = self.yaml_frontmatter.search(content)
        if yaml_match:
            try:
                import yaml
                yaml_data = yaml.safe_load(yaml_match.group(1))
                if isinstance(yaml_data, dict):
                    metadata.update(yaml_data)
            except:
                pass
        
        # 从metadata代码块提取
        metadata_match = self.metadata_pattern.search(content)
        if metadata_match:
            try:
                metadata_content = metadata_match.group(1)
                # 尝试解析为JSON
                if metadata_content.strip().startswith('{'):
                    metadata.update(json.loads(metadata_content))
                else:
                    # 尝试解析为YAML
                    import yaml
                    yaml_data = yaml.safe_load(metadata_content)
                    if isinstance(yaml_data, dict):
                        metadata.update(yaml_data)
            except:
                pass
        
        return metadata

class Neo4jSyncManager:
    """Neo4j同步管理器"""
    
    def __init__(self, neo4j_config: Dict):
        self.config = neo4j_config
        self.driver = None
        self.hash_cache = {}
        self.connected = False
        
        if NEO4J_AVAILABLE:
            self._connect()
        else:
            logger.warning("Neo4j不可用，使用模拟模式")
    
    def _connect(self):
        """连接Neo4j数据库"""
        try:
            self.driver = GraphDatabase.driver(
                self.config['uri'],
                auth=(self.config['user'], self.config['password'])
            )
            # 测试连接
            with self.driver.session() as session:
                result = session.run("RETURN 1 as test")
                if result.single():
                    self.connected = True
                    logger.info("Neo4j连接成功")
                    self._create_indexes()
        except Exception as e:
            logger.error(f"Neo4j连接失败: {e}")
            self.connected = False
    
    def _create_indexes(self):
        """创建必要的索引"""
        if not self.connected:
            return
            
        indexes = [
            "CREATE INDEX page_title_idx IF NOT EXISTS FOR (p:Page) ON (p.title)",
            "CREATE INDEX page_hash_idx IF NOT EXISTS FOR (p:Page) ON (p.content_hash)",
            "CREATE INDEX tag_name_idx IF NOT EXISTS FOR (t:Tag) ON (t.name)",
            "CREATE FULLTEXT INDEX page_content_idx IF NOT EXISTS FOR (p:Page) ON EACH [p.title, p.content]"
        ]
        
        try:
            with self.driver.session() as session:
                for index in indexes:
                    try:
                        session.run(index)
                    except Exception as e:
                        logger.debug(f"索引创建跳过（可能已存在）: {e}")
            logger.info("数据库索引检查完成")
        except Exception as e:
            logger.error(f"索引创建失败: {e}")
    
    async def sync_knowledge_node(self, node: KnowledgeNode) -> bool:
        """同步知识节点到Neo4j"""
        if not self.connected:
            logger.warning(f"Neo4j未连接，跳过同步: {node.title}")
            return False
            
        try:
            with self.driver.session() as session:
                # 1. 创建或更新页面节点
                result = session.run("""
                    MERGE (p:Page {title: $title})
                    SET p.content = $content,
                        p.file_path = $file_path,
                        p.created_at = $created_at,
                        p.updated_at = $updated_at,
                        p.content_hash = $content_hash,
                        p.metadata = $metadata
                    RETURN p.title as title
                """, 
                    title=node.title,
                    content=node.content,
                    file_path=node.file_path,
                    created_at=node.created_at.isoformat() if node.created_at else None,
                    updated_at=node.updated_at.isoformat() if node.updated_at else None,
                    content_hash=node.content_hash,
                    metadata=json.dumps(node.metadata, ensure_ascii=False)
                )
                
                if not result.single():
                    logger.error(f"页面节点创建失败: {node.title}")
                    return False
                
                # 2. 处理标签关系
                for tag in node.tags:
                    session.run("""
                        MATCH (p:Page {title: $title})
                        MERGE (t:Tag {name: $tag})
                        MERGE (p)-[:TAGGED_WITH]->(t)
                    """, title=node.title, tag=tag)
                
                # 3. 处理链接关系
                for link in node.links:
                    session.run("""
                        MATCH (p1:Page {title: $title})
                        MERGE (p2:Page {title: $link})
                        MERGE (p1)-[:LINKS_TO]->(p2)
                    """, title=node.title, link=link)
                
                logger.info(f"成功同步节点: {node.title}")
                return True
                
        except Exception as e:
            logger.error(f"同步节点失败 {node.title}: {e}")
            return False
    
    def get_stored_hash(self, file_path: str) -> Optional[str]:
        """获取存储的文件哈希"""
        if not self.connected:
            return None
            
        try:
            with self.driver.session() as session:
                result = session.run("""
                    MATCH (p:Page {file_path: $file_path})
                    RETURN p.content_hash as hash
                """, file_path=file_path)
                
                record = result.single()
                return record['hash'] if record else None
                
        except Exception as e:
            logger.error(f"获取哈希失败 {file_path}: {e}")
            return None
    
    def close(self):
        """关闭数据库连接"""
        if self.driver:
            self.driver.close()
            logger.info("Neo4j连接已关闭")

class LogseqBridge:
    """Logseq-Neo4j数据同步桥梁主类"""
    
    def __init__(self, config_path: str = None):
        self.config = self._load_config(config_path)
        self.logseq_path = Path(self.config['logseq_path'])
        self.parser = LogseqParser()
        self.sync_manager = Neo4jSyncManager(self.config['neo4j'])
        self.observer = None
        self.sync_queue = Queue()
        self.is_running = False
        
        # 创建必要目录
        self.logseq_path.mkdir(exist_ok=True)
        (self.logseq_path / 'logs').mkdir(exist_ok=True)
        
        logger.info(f"Logseq桥梁初始化完成，监控路径: {self.logseq_path}")
    
    def _load_config(self, config_path: str = None) -> Dict:
        """加载配置"""
        if config_path and Path(config_path).exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"配置文件加载失败: {e}")
        
        # 默认配置
        return {
            'logseq_path': 'E:/AI/knowledge_management',
            'neo4j': {
                'uri': 'bolt://localhost:7687',
                'user': 'neo4j',
                'password': 'liuyan860721',
                'database': 'lianghuakaifa'
            },
            'sync_settings': {
                'batch_size': 50,
                'sync_interval': 5,
                'auto_sync': True
            }
        }
    
    def start_monitoring(self):
        """启动文件监控"""
        try:
            event_handler = LogseqFileHandler(self)
            self.observer = Observer()
            self.observer.schedule(
                event_handler, 
                str(self.logseq_path), 
                recursive=True
            )
            self.observer.start()
            self.is_running = True
            logger.info(f"开始监控Logseq目录: {self.logseq_path}")
            
            # 启动后台同步处理线程
            sync_thread = threading.Thread(target=self._process_sync_queue)
            sync_thread.daemon = True
            sync_thread.start()
            
        except Exception as e:
            logger.error(f"启动监控失败: {e}")
    
    def stop_monitoring(self):
        """停止文件监控"""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self.is_running = False
            logger.info("文件监控已停止")
    
    def _process_sync_queue(self):
        """处理同步队列（后台线程）"""
        while self.is_running:
            try:
                if not self.sync_queue.empty():
                    file_path = self.sync_queue.get(timeout=1)
                    asyncio.run(self.sync_file(file_path))
            except Exception as e:
                logger.debug(f"队列处理: {e}")
    
    def add_to_sync_queue(self, file_path: Path):
        """添加文件到同步队列"""
        if file_path.suffix == '.md' and not file_path.name.startswith('.'):
            self.sync_queue.put(file_path)
            logger.debug(f"文件加入同步队列: {file_path}")
    
    async def sync_file(self, file_path: Path):
        """同步单个文件"""
        try:
            if not file_path.suffix == '.md' or file_path.name.startswith('.'):
                return
            
            # 解析Markdown文件
            node = self.parser.parse_markdown_file(file_path)
            if not node:
                logger.warning(f"文件解析失败: {file_path}")
                return
            
            # 检查是否需要同步（增量检测）
            stored_hash = self.sync_manager.get_stored_hash(str(file_path))
            if stored_hash == node.content_hash:
                logger.debug(f"文件未变更，跳过同步: {file_path}")
                return
            
            # 同步到Neo4j
            success = await self.sync_manager.sync_knowledge_node(node)
            if success:
                logger.info(f"文件同步成功: {file_path}")
            else:
                logger.error(f"文件同步失败: {file_path}")
                
        except Exception as e:
            logger.error(f"同步文件异常 {file_path}: {e}")
    
    async def full_sync(self):
        """全量同步所有Markdown文件"""
        md_files = list(self.logseq_path.rglob('*.md'))
        logger.info(f"开始全量同步，共 {len(md_files)} 个文件")
        
        success_count = 0
        failed_count = 0
        
        for file_path in md_files:
            if file_path.name.startswith('.'):
                continue
                
            try:
                await self.sync_file(file_path)
                success_count += 1
            except Exception as e:
                logger.error(f"全量同步失败 {file_path}: {e}")
                failed_count += 1
        
        logger.info(f"全量同步完成: 成功 {success_count}, 失败 {failed_count}")
        return success_count, failed_count

class LogseqFileHandler(FileSystemEventHandler):
    """Logseq文件变更处理器"""
    
    def __init__(self, bridge: LogseqBridge):
        self.bridge = bridge
        super().__init__()
    
    def on_modified(self, event):
        if event.is_directory:
            return
        
        file_path = Path(event.src_path)
        if file_path.suffix == '.md' and not file_path.name.startswith('.'):
            logger.debug(f"检测到文件变更: {file_path}")
            self.bridge.add_to_sync_queue(file_path)
    
    def on_created(self, event):
        if event.is_directory:
            return
            
        file_path = Path(event.src_path)
        if file_path.suffix == '.md' and not file_path.name.startswith('.'):
            logger.info(f"检测到新文件: {file_path}")
            self.bridge.add_to_sync_queue(file_path)

# CLI接口
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Logseq-Neo4j数据同步桥梁")
    parser.add_argument("--config", help="配置文件路径")
    parser.add_argument("--full-sync", action="store_true", help="执行全量同步")
    parser.add_argument("--daemon", action="store_true", help="以守护进程模式运行")
    
    args = parser.parse_args()
    
    bridge = LogseqBridge(args.config)
    
    try:
        if args.full_sync:
            # 执行全量同步
            asyncio.run(bridge.full_sync())
        elif args.daemon:
            # 守护进程模式
            bridge.start_monitoring()
            print("按 Ctrl+C 停止服务...")
            try:
                while True:
                    asyncio.sleep(1)
            except KeyboardInterrupt:
                print("\n正在停止服务...")
        else:
            # 交互式模式
            bridge.start_monitoring()
            print("监控已启动，输入 'q' 退出")
            print("输入 'sync' 执行全量同步")
            print("输入 'status' 查看状态")
            
            while True:
                command = input("> ").strip().lower()
                if command == 'q':
                    break
                elif command == 'sync':
                    asyncio.run(bridge.full_sync())
                elif command == 'status':
                    print(f"监控状态: {'运行中' if bridge.is_running else '已停止'}")
                    print(f"Neo4j连接: {'已连接' if bridge.sync_manager.connected else '未连接'}")
                    print(f"队列大小: {bridge.sync_queue.qsize()}")
                else:
                    print("未知命令。可用命令: q, sync, status")
    
    finally:
        bridge.stop_monitoring()
        bridge.sync_manager.close()
        print("服务已停止")