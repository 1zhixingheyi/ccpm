#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
简化开发流程接口
Simple Development Interface

为终端Claude提供最简化、最直接的开发流程接口，专注核心功能，避免复杂配置。

主要特性:
1. 零配置启动 - 一行代码即可使用
2. 自动化上下文 - 智能感知当前开发状态  
3. 流式输出 - 适合终端实时反馈
4. 错误容错 - 即使服务不可用也能正常工作
5. 性能优先 - 优先使用最快的操作方式
"""

import asyncio
import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Union
import sys

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# 设置简化日志
logging.basicConfig(level=logging.WARNING)

class SimpleDevInterface:
    """简化开发接口"""
    
    def __init__(self):
        """初始化简化接口"""
        self._initialized = False
        self._optimizer = None
        self._fallback_mode = False
        
    def _init_if_needed(self):
        """按需初始化"""
        if self._initialized:
            return
            
        try:
            from knowledge_management.integration.terminal_claude_optimizer import get_terminal_optimizer
            self._optimizer = get_terminal_optimizer()
            self._initialized = True
            print("🚀 知识管理系统已启用")
        except Exception:
            self._fallback_mode = True
            self._initialized = True
            print("⚠️  知识管理系统不可用，使用本地模式")
    
    async def remember(self, content: str, 
                      title: str = None,
                      tags: List[str] = None,
                      knowledge_type: str = "development") -> bool:
        """记住某些内容（最简接口）"""
        self._init_if_needed()
        
        if self._fallback_mode:
            # 本地文件备份模式
            return self._local_remember(content, title, tags, knowledge_type)
        
        try:
            knowledge_data = {
                "knowledge_id": f"simple_{int(datetime.now().timestamp())}",
                "knowledge_type": knowledge_type,
                "title": title or f"记录于 {datetime.now().strftime('%H:%M:%S')}",
                "content": content,
                "confidence": 0.9,
                "source": "simple_interface",
                "tags": tags or ["simple", "terminal"],
                "context": {
                    "working_directory": os.getcwd(),
                    "timestamp": datetime.now().isoformat()
                }
            }
            
            success = await self._optimizer.optimized_knowledge_store(knowledge_data, show_progress=False)
            
            if success:
                print(f"✅ 已记住: {knowledge_data['title']}")
            else:
                print(f"⚠️  记录失败，使用本地备份")
                return self._local_remember(content, title, tags, knowledge_type)
                
            return success
            
        except Exception as e:
            print(f"⚠️  记录异常，使用本地备份: {e}")
            return self._local_remember(content, title, tags, knowledge_type)
    
    async def recall(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """回忆相关内容（最简接口）"""
        self._init_if_needed()
        
        if self._fallback_mode:
            return self._local_recall(query, limit)
        
        try:
            results = await self._optimizer.optimized_search(query, limit, show_progress=False)
            
            if results:
                print(f"💭 回忆到 {len(results)} 个相关内容:")
                for i, result in enumerate(results, 1):
                    title = result.get('title', '无标题')[:50]
                    content = result.get('content', '')[:80]
                    print(f"  {i}. {title}")
                    if content:
                        print(f"     {content}...")
            else:
                print("🤔 没有找到相关回忆")
                # 尝试本地回忆
                return self._local_recall(query, limit)
            
            return results
            
        except Exception as e:
            print(f"⚠️  回忆异常，尝试本地查找: {e}")
            return self._local_recall(query, limit)
    
    async def note_progress(self, task: str, status: str = "进行中") -> bool:
        """记录进度（最简接口）"""
        content = f"任务: {task}\n状态: {status}\n时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        return await self.remember(
            content, 
            title=f"进度: {task}",
            tags=["progress", "task"],
            knowledge_type="progress"
        )
    
    async def note_solution(self, problem: str, solution: str) -> bool:
        """记录解决方案（最简接口）"""
        content = f"问题: {problem}\n\n解决方案: {solution}\n\n记录时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        return await self.remember(
            content,
            title=f"解决方案: {problem[:30]}...",
            tags=["solution", "problem"],
            knowledge_type="solution"
        )
    
    async def quick_context(self, file_path: str = None) -> Dict[str, Any]:
        """快速获取上下文"""
        context = {
            "timestamp": datetime.now().isoformat(),
            "cwd": os.getcwd(),
            "project": Path.cwd().name
        }
        
        if file_path and Path(file_path).exists():
            try:
                stat = os.stat(file_path)
                context["file"] = {
                    "path": file_path,
                    "size": stat.st_size,
                    "modified": datetime.fromtimestamp(stat.st_mtime).isoformat()
                }
            except:
                pass
        
        return context
    
    def _local_remember(self, content: str, title: str = None, 
                       tags: List[str] = None, knowledge_type: str = "development") -> bool:
        """本地文件记录备份"""
        try:
            backup_dir = Path.home() / ".claude_knowledge_backup"
            backup_dir.mkdir(exist_ok=True)
            
            backup_file = backup_dir / f"knowledge_{datetime.now().strftime('%Y%m%d')}.jsonl"
            
            record = {
                "timestamp": datetime.now().isoformat(),
                "title": title or f"记录于 {datetime.now().strftime('%H:%M:%S')}",
                "content": content,
                "tags": tags or [],
                "knowledge_type": knowledge_type,
                "context": {
                    "working_directory": os.getcwd(),
                    "project": Path.cwd().name
                }
            }
            
            with open(backup_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(record, ensure_ascii=False) + '\n')
            
            print(f"📁 本地备份: {record['title']}")
            return True
            
        except Exception as e:
            print(f"❌ 本地备份失败: {e}")
            return False
    
    def _local_recall(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """本地文件查找"""
        try:
            backup_dir = Path.home() / ".claude_knowledge_backup"
            
            if not backup_dir.exists():
                return []
            
            results = []
            query_lower = query.lower()
            
            # 搜索最近7天的备份文件
            for backup_file in sorted(backup_dir.glob("knowledge_*.jsonl"), reverse=True)[:7]:
                try:
                    with open(backup_file, 'r', encoding='utf-8') as f:
                        for line in f:
                            if line.strip():
                                record = json.loads(line)
                                
                                # 简单关键词匹配
                                searchable = f"{record.get('title', '')} {record.get('content', '')}".lower()
                                if query_lower in searchable:
                                    results.append(record)
                                    
                                    if len(results) >= limit:
                                        break
                    
                    if len(results) >= limit:
                        break
                        
                except Exception:
                    continue
            
            if results:
                print(f"📁 本地找到 {len(results)} 个相关记录")
                for i, result in enumerate(results, 1):
                    title = result.get('title', '无标题')[:50]
                    print(f"  {i}. {title}")
            else:
                print("📁 本地未找到相关记录")
            
            return results
            
        except Exception as e:
            print(f"❌ 本地查找失败: {e}")
            return []

# 全局简化接口实例
_simple_dev = None

def get_simple_interface() -> SimpleDevInterface:
    """获取简化接口单例"""
    global _simple_dev
    if _simple_dev is None:
        _simple_dev = SimpleDevInterface()
    return _simple_dev

# 最简化的全局函数
async def remember(content: str, title: str = None, tags: List[str] = None) -> bool:
    """记住内容（全局函数）"""
    interface = get_simple_interface()
    return await interface.remember(content, title, tags)

async def recall(query: str, limit: int = 3) -> List[Dict[str, Any]]:
    """回忆内容（全局函数）"""
    interface = get_simple_interface()
    return await interface.recall(query, limit)

async def note_progress(task: str, status: str = "进行中") -> bool:
    """记录进度（全局函数）"""
    interface = get_simple_interface()
    return await interface.note_progress(task, status)

async def note_solution(problem: str, solution: str) -> bool:
    """记录解决方案（全局函数）"""
    interface = get_simple_interface()
    return await interface.note_solution(problem, solution)

# 同步版本（更简单使用）
def sync_remember(content: str, title: str = None, tags: List[str] = None) -> bool:
    """记住内容（同步版本）"""
    return asyncio.run(remember(content, title, tags))

def sync_recall(query: str, limit: int = 3) -> List[Dict[str, Any]]:
    """回忆内容（同步版本）"""
    return asyncio.run(recall(query, limit))

def sync_note_progress(task: str, status: str = "进行中") -> bool:
    """记录进度（同步版本）"""
    return asyncio.run(note_progress(task, status))

def sync_note_solution(problem: str, solution: str) -> bool:
    """记录解决方案（同步版本）"""
    return asyncio.run(note_solution(problem, solution))

# 使用示例
async def demo_usage():
    """使用演示"""
    print("🧪 简化开发接口演示")
    print("-" * 40)
    
    # 记住一些内容
    await remember(
        "终端Claude架构优化完成，主要改进了路由策略和批量操作性能",
        title="架构优化里程碑",
        tags=["optimization", "architecture"]
    )
    
    # 记录进度
    await note_progress("知识管理系统优化", "已完成")
    
    # 记录解决方案
    await note_solution(
        "终端Claude需要特殊的路由优化",
        "创建了TerminalClaudeOptimizer类，优先使用直连通道，降低批量阈值"
    )
    
    # 回忆相关内容
    await recall("架构优化")
    await recall("终端Claude")
    
    print("\n✅ 演示完成")

if __name__ == "__main__":
    asyncio.run(demo_usage())