#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: realtime_updater.py
Author: 量化交易系统 - 实时知识图谱更新器
Created: 2025-09-11
Version: 1.0.0

Description:
    实时知识图谱增量更新系统
    1. 文件系统监控和实时变更检测
    2. 增量分析和知识图谱更新
    3. 细颗粒度变更追踪
    4. 实时关系更新和维护
    5. 性能优化的批量更新
"""

import os
import sys
import json
import logging
import hashlib
import time
from pathlib import Path
from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict
import threading
from queue import Queue, Empty
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileModifiedEvent, FileCreatedEvent, FileDeletedEvent
from neo4j import GraphDatabase

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.neo4j_config import get_neo4j_config
from knowledge_management.tools.fine_grained_analyzer import FineGrainedAnalyzer

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('knowledge_management/logs/realtime_updater.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

@dataclass
class FileChangeEvent:
    """文件变更事件"""
    file_path: str
    event_type: str  # created, modified, deleted
    timestamp: datetime
    file_hash: Optional[str] = None
    previous_hash: Optional[str] = None

@dataclass
class UpdateTask:
    """更新任务"""
    task_id: str
    file_path: str
    change_type: str
    priority: int = 1  # 1=高, 2=中, 3=低
    created_at: datetime = field(default_factory=datetime.now)
    dependencies: List[str] = field(default_factory=list)

class KnowledgeFileWatcher(FileSystemEventHandler):
    """知识文件监控处理器"""
    
    def __init__(self, update_queue: Queue):
        self.update_queue = update_queue
        self.file_hashes = {}
        self.supported_extensions = {'.py', '.md', '.yaml', '.yml', '.json', '.txt', '.rst'}
        self.ignore_patterns = {
            '__pycache__', '.git', '.venv', 'node_modules', 
            '.pytest_cache', 'htmlcov', 'build', 'dist'
        }
    
    def should_process_file(self, file_path: str) -> bool:
        """判断是否应该处理该文件"""
        path_obj = Path(file_path)
        
        # 检查文件扩展名
        if path_obj.suffix not in self.supported_extensions:
            return False
        
        # 检查是否在忽略目录中
        for ignore_pattern in self.ignore_patterns:
            if ignore_pattern in path_obj.parts:
                return False
        
        return True
    
    def get_file_hash(self, file_path: str) -> Optional[str]:
        """计算文件哈希值"""
        try:
            with open(file_path, 'rb') as f:
                return hashlib.md5(f.read()).hexdigest()
        except:
            return None
    
    def on_modified(self, event):
        """文件修改事件处理"""
        if not event.is_directory and self.should_process_file(event.src_path):
            current_hash = self.get_file_hash(event.src_path)
            previous_hash = self.file_hashes.get(event.src_path)
            
            # 只有当哈希值确实改变时才处理
            if current_hash != previous_hash:
                change_event = FileChangeEvent(
                    file_path=event.src_path,
                    event_type="modified",
                    timestamp=datetime.now(),
                    file_hash=current_hash,
                    previous_hash=previous_hash
                )
                
                self.update_queue.put(change_event)
                self.file_hashes[event.src_path] = current_hash
                
                logger.info(f"📝 文件修改: {event.src_path}")
    
    def on_created(self, event):
        """文件创建事件处理"""
        if not event.is_directory and self.should_process_file(event.src_path):
            file_hash = self.get_file_hash(event.src_path)
            
            change_event = FileChangeEvent(
                file_path=event.src_path,
                event_type="created",
                timestamp=datetime.now(),
                file_hash=file_hash
            )
            
            self.update_queue.put(change_event)
            self.file_hashes[event.src_path] = file_hash
            
            logger.info(f"📄 文件创建: {event.src_path}")
    
    def on_deleted(self, event):
        """文件删除事件处理"""
        if not event.is_directory and self.should_process_file(event.src_path):
            change_event = FileChangeEvent(
                file_path=event.src_path,
                event_type="deleted",
                timestamp=datetime.now()
            )
            
            self.update_queue.put(change_event)
            self.file_hashes.pop(event.src_path, None)
            
            logger.info(f"🗑️ 文件删除: {event.src_path}")

class RealtimeKnowledgeUpdater:
    """实时知识图谱更新器"""
    
    def __init__(self, watch_directories: List[str] = None):
        self.watch_directories = watch_directories or [str(PROJECT_ROOT)]
        self.update_queue = Queue()
        self.task_queue = Queue()
        self.analyzer = FineGrainedAnalyzer()
        self.observer = Observer()
        self.workers = []
        self.is_running = False
        
        # 更新统计
        self.update_stats = {
            "processed_files": 0,
            "created_nodes": 0,
            "updated_nodes": 0,
            "deleted_nodes": 0,
            "created_relationships": 0,
            "errors": 0,
            "start_time": None
        }
        
        # 批量更新缓存
        self.batch_cache = defaultdict(list)
        self.batch_timer = None
        self.batch_interval = 30  # 30秒批量更新一次
    
    def start_monitoring(self):
        """启动文件监控"""
        if self.is_running:
            logger.warning("监控已经在运行中")
            return
        
        self.is_running = True
        self.update_stats["start_time"] = datetime.now()
        
        # 设置文件监控
        event_handler = KnowledgeFileWatcher(self.update_queue)
        
        for directory in self.watch_directories:
            self.observer.schedule(event_handler, directory, recursive=True)
            logger.info(f"📂 开始监控目录: {directory}")
        
        # 启动文件系统监控
        self.observer.start()
        
        # 启动更新处理线程
        self._start_update_workers()
        
        # 启动批量更新定时器
        self._start_batch_timer()
        
        logger.info("🚀 实时知识图谱更新服务已启动")
    
    def stop_monitoring(self):
        """停止文件监控"""
        if not self.is_running:
            return
        
        self.is_running = False
        
        # 停止文件系统监控
        self.observer.stop()
        self.observer.join()
        
        # 停止工作线程
        for worker in self.workers:
            worker.join(timeout=5)
        
        # 停止批量更新定时器
        if self.batch_timer:
            self.batch_timer.cancel()
        
        # 处理剩余的批量更新
        self._process_batch_updates()
        
        logger.info("🛑 实时知识图谱更新服务已停止")
        self._print_final_stats()
    
    def _start_update_workers(self):
        """启动更新工作线程"""
        num_workers = 2  # 使用2个工作线程
        
        for i in range(num_workers):
            worker = threading.Thread(
                target=self._update_worker,
                name=f"UpdateWorker-{i}",
                daemon=True
            )
            worker.start()
            self.workers.append(worker)
            logger.info(f"🔧 启动更新工作线程: {worker.name}")
    
    def _update_worker(self):
        """更新工作线程主循环"""
        while self.is_running:
            try:
                # 获取文件变更事件
                change_event = self.update_queue.get(timeout=1)
                
                # 创建更新任务
                task = self._create_update_task(change_event)
                
                # 执行更新任务
                self._execute_update_task(task)
                
                self.update_queue.task_done()
                
            except Empty:
                continue
            except Exception as e:
                logger.error(f"❌ 更新工作线程错误: {e}")
                self.update_stats["errors"] += 1
    
    def _create_update_task(self, change_event: FileChangeEvent) -> UpdateTask:
        """创建更新任务"""
        task_id = f"{change_event.event_type}_{change_event.timestamp.timestamp()}"
        
        # 根据文件类型和变更类型确定优先级
        priority = 1  # 默认高优先级
        if change_event.file_path.endswith('.md'):
            priority = 2  # 文档中等优先级
        elif change_event.event_type == "deleted":
            priority = 1  # 删除事件高优先级
        
        return UpdateTask(
            task_id=task_id,
            file_path=change_event.file_path,
            change_type=change_event.event_type,
            priority=priority
        )
    
    def _execute_update_task(self, task: UpdateTask):
        """执行更新任务"""
        try:
            logger.info(f"🔄 执行更新任务: {task.file_path} ({task.change_type})")
            
            if task.change_type == "deleted":
                self._handle_file_deletion(task)
            elif task.change_type in ["created", "modified"]:
                self._handle_file_update(task)
            
            self.update_stats["processed_files"] += 1
            
        except Exception as e:
            logger.error(f"❌ 执行更新任务失败 {task.file_path}: {e}")
            self.update_stats["errors"] += 1
    
    def _handle_file_deletion(self, task: UpdateTask):
        """处理文件删除"""
        try:
            config = get_neo4j_config()
            
            with GraphDatabase.driver(config.uri, auth=(config.user, config.password)) as driver:
                with driver.session() as session:
                    # 删除相关的所有节点
                    result = session.run("""
                        MATCH (n) 
                        WHERE n.file_path = $file_path OR n.path = $file_path
                        DETACH DELETE n
                        RETURN count(n) as deleted_count
                    """, file_path=task.file_path)
                    
                    deleted_count = result.single()["deleted_count"]
                    self.update_stats["deleted_nodes"] += deleted_count
                    
                    logger.info(f"🗑️ 删除{deleted_count}个节点: {task.file_path}")
                    
        except Exception as e:
            logger.error(f"❌ 处理文件删除失败 {task.file_path}: {e}")
            raise
    
    def _handle_file_update(self, task: UpdateTask):
        """处理文件更新或创建"""
        try:
            file_path = task.file_path
            
            # 根据文件类型选择分析方法
            if file_path.endswith('.py'):
                analysis_result = self.analyzer.analyze_python_file_detailed(file_path)
            elif file_path.endswith('.md'):
                analysis_result = self.analyzer.analyze_markdown_document_detailed(file_path)
            else:
                # 其他文件类型的简单处理
                analysis_result = self._analyze_generic_file(file_path)
            
            # 添加到批量更新缓存
            file_type = Path(file_path).suffix
            self.batch_cache[file_type].append(analysis_result)
            
            logger.info(f"✅ 文件分析完成: {file_path}")
            
        except Exception as e:
            logger.error(f"❌ 处理文件更新失败 {task.file_path}: {e}")
            raise
    
    def _analyze_generic_file(self, file_path: str) -> Dict[str, Any]:
        """分析通用文件类型"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            return {
                "file_path": file_path,
                "file_type": Path(file_path).suffix,
                "content_length": len(content),
                "line_count": len(content.split('\n')),
                "word_count": len(content.split()),
                "last_modified": datetime.now().isoformat(),
                "content_hash": hashlib.md5(content.encode()).hexdigest()
            }
            
        except Exception as e:
            logger.error(f"分析通用文件失败 {file_path}: {e}")
            return {"error": str(e), "file_path": file_path}
    
    def _start_batch_timer(self):
        """启动批量更新定时器"""
        self._process_batch_updates()
        
        if self.is_running:
            self.batch_timer = threading.Timer(
                self.batch_interval,
                self._start_batch_timer
            )
            self.batch_timer.start()
    
    def _process_batch_updates(self):
        """处理批量更新"""
        if not self.batch_cache:
            return
        
        logger.info(f"📦 开始处理批量更新: {sum(len(v) for v in self.batch_cache.values())}个文件")
        
        try:
            # 合并所有分析结果
            all_analyses = []
            for file_type, analyses in self.batch_cache.items():
                all_analyses.extend(analyses)
            
            # 同步到Neo4j
            if all_analyses:
                sync_result = self.analyzer.sync_fine_grained_analysis_to_neo4j(all_analyses)
                
                # 更新统计
                self.update_stats["created_nodes"] += sync_result.get("created_function_nodes", 0)
                self.update_stats["created_nodes"] += sync_result.get("created_concept_nodes", 0)
                self.update_stats["created_relationships"] += sync_result.get("created_relationships", 0)
                self.update_stats["errors"] += len(sync_result.get("errors", []))
            
            # 清空缓存
            self.batch_cache.clear()
            
            logger.info("✅ 批量更新完成")
            
        except Exception as e:
            logger.error(f"❌ 批量更新失败: {e}")
            self.update_stats["errors"] += 1
    
    def get_real_time_status(self) -> Dict[str, Any]:
        """获取实时状态"""
        uptime = datetime.now() - self.update_stats["start_time"] if self.update_stats["start_time"] else timedelta()
        
        status = {
            "is_running": self.is_running,
            "uptime_seconds": uptime.total_seconds() if hasattr(uptime, 'total_seconds') else 0,
            "watched_directories": self.watch_directories,
            "queue_size": self.update_queue.qsize(),
            "batch_cache_size": sum(len(v) for v in self.batch_cache.values()),
            "worker_threads": len(self.workers),
            "statistics": self.update_stats.copy(),
            "current_time": datetime.now().isoformat()
        }
        
        return status
    
    def _print_final_stats(self):
        """打印最终统计信息"""
        if self.update_stats["start_time"]:
            uptime = datetime.now() - self.update_stats["start_time"]
            logger.info(f"""
📊 实时更新服务统计报告:
  - 运行时长: {uptime}
  - 处理文件: {self.update_stats['processed_files']}
  - 创建节点: {self.update_stats['created_nodes']}
  - 更新节点: {self.update_stats['updated_nodes']}
  - 删除节点: {self.update_stats['deleted_nodes']}
  - 创建关系: {self.update_stats['created_relationships']}
  - 错误次数: {self.update_stats['errors']}
            """)
    
    def force_full_resync(self, directory: str = None) -> Dict[str, Any]:
        """强制完整重同步"""
        sync_dir = directory or self.watch_directories[0]
        logger.info(f"🔄 开始强制完整重同步: {sync_dir}")
        
        try:
            # 暂停实时更新
            was_running = self.is_running
            if was_running:
                self.stop_monitoring()
            
            # 执行完整分析
            analyzer = FineGrainedAnalyzer()
            all_analyses = []
            
            sync_path = Path(sync_dir)
            
            # 分析Python文件
            for py_file in sync_path.rglob("*.py"):
                if any(ignore in str(py_file) for ignore in ['__pycache__', '.venv', '.git']):
                    continue
                
                analysis = analyzer.analyze_python_file_detailed(str(py_file))
                all_analyses.append(analysis)
                logger.info(f"📝 已分析: {py_file}")
            
            # 分析Markdown文件
            for md_file in sync_path.rglob("*.md"):
                if any(ignore in str(md_file) for ignore in ['.git']):
                    continue
                
                analysis = analyzer.analyze_markdown_document_detailed(str(md_file))
                all_analyses.append(analysis)
                logger.info(f"📄 已分析: {md_file}")
            
            # 同步到Neo4j
            sync_result = analyzer.sync_fine_grained_analysis_to_neo4j(all_analyses)
            
            # 重新启动实时更新
            if was_running:
                self.start_monitoring()
            
            logger.info(f"✅ 强制完整重同步完成: {sync_result}")
            return sync_result
            
        except Exception as e:
            logger.error(f"❌ 强制完整重同步失败: {e}")
            return {"success": False, "error": str(e)}

def main():
    """主函数：命令行实时更新工具"""
    import argparse
    import signal
    
    parser = argparse.ArgumentParser(description="实时知识图谱更新工具")
    parser.add_argument("action", choices=["start", "status", "resync"],
                      help="操作类型")
    parser.add_argument("--directory", help="监控目录路径")
    parser.add_argument("--interval", type=int, default=30, help="批量更新间隔(秒)")
    
    args = parser.parse_args()
    
    if args.action == "start":
        directories = [args.directory] if args.directory else None
        updater = RealtimeKnowledgeUpdater(directories)
        
        # 设置信号处理
        def signal_handler(signum, frame):
            logger.info("收到停止信号，正在关闭服务...")
            updater.stop_monitoring()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        try:
            updater.start_monitoring()
            
            # 保持主线程运行
            while updater.is_running:
                time.sleep(1)
                
        except KeyboardInterrupt:
            logger.info("收到键盘中断信号")
        finally:
            updater.stop_monitoring()
    
    elif args.action == "status":
        # 这里应该连接到运行中的服务获取状态
        print("状态查询功能待实现")
    
    elif args.action == "resync":
        directories = [args.directory] if args.directory else None
        updater = RealtimeKnowledgeUpdater(directories)
        result = updater.force_full_resync(args.directory)
        print(json.dumps(result, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()