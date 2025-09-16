#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Claude会话监控器
Claude Session Monitor

实时监控Claude的开发会话，自动捕获和存储开发过程中的关键知识点。
支持多种监控模式：对话监控、文件操作监控、工具调用监控。

主要功能:
1. 会话内容实时捕获 - 监控Claude与用户的对话内容
2. 工具调用知识提取 - 从工具调用结果中提取技术知识
3. 文件操作追踪 - 跟踪代码文件的创建、修改过程
4. 知识自动分类 - 根据内容自动分类和标记知识
5. 实时Neo4j存储 - 实时更新知识图谱
"""

import json
import re
import time
import threading
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable
from pathlib import Path
import logging
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from development_knowledge_auto_filler import DevelopmentKnowledgeCapture, DevelopmentKnowledge

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ClaudeSessionHandler(FileSystemEventHandler):
    """Claude会话文件监控处理器"""
    
    def __init__(self, knowledge_capture: DevelopmentKnowledgeCapture, 
                 session_callback: Optional[Callable] = None):
        self.knowledge_capture = knowledge_capture
        self.session_callback = session_callback
        self.processed_files = set()
        
    def on_modified(self, event):
        """文件修改时触发"""
        if event.is_directory:
            return
            
        file_path = event.src_path
        if self._is_relevant_file(file_path) and file_path not in self.processed_files:
            self._process_file_change(file_path)
            self.processed_files.add(file_path)
    
    def _is_relevant_file(self, file_path: str) -> bool:
        """判断是否为相关文件"""
        relevant_extensions = {'.py', '.md', '.yaml', '.yml', '.json', '.txt'}
        file_path_obj = Path(file_path)
        
        # 排除不相关的文件
        exclude_patterns = [
            '__pycache__', '.git', '.venv', 'node_modules', 
            '.pyc', '.log', '.tmp', '.cache'
        ]
        
        if any(pattern in str(file_path_obj) for pattern in exclude_patterns):
            return False
            
        return file_path_obj.suffix in relevant_extensions
    
    def _process_file_change(self, file_path: str):
        """处理文件变更"""
        try:
            # 读取文件内容
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 提取知识
            knowledge = self._extract_knowledge_from_file(file_path, content)
            if knowledge:
                success = self.knowledge_capture.store_knowledge_to_neo4j(knowledge)
                if success:
                    logger.info(f"✅ 从文件 {file_path} 提取并存储知识")
                    
                    # 调用回调函数
                    if self.session_callback:
                        self.session_callback(knowledge)
                        
        except Exception as e:
            logger.error(f"❌ 处理文件 {file_path} 时出错: {e}")
    
    def _extract_knowledge_from_file(self, file_path: str, content: str) -> Optional[DevelopmentKnowledge]:
        """从文件内容中提取知识"""
        file_path_obj = Path(file_path)
        
        # 根据文件类型提取不同的知识
        if file_path_obj.suffix == '.py':
            return self._extract_python_knowledge(file_path, content)
        elif file_path_obj.suffix in ['.md', '.txt']:
            return self._extract_documentation_knowledge(file_path, content)
        elif file_path_obj.suffix in ['.yaml', '.yml', '.json']:
            return self._extract_config_knowledge(file_path, content)
            
        return None
    
    def _extract_python_knowledge(self, file_path: str, content: str) -> Optional[DevelopmentKnowledge]:
        """提取Python代码知识"""
        # 提取类和函数定义
        class_matches = re.findall(r'class\s+(\w+).*?:\s*\n(.*?)(?=\nclass|\n\n|\Z)', content, re.DOTALL)
        func_matches = re.findall(r'def\s+(\w+)\([^)]*\).*?:\s*\n(.*?)(?=\ndef|\nclass|\n\n|\Z)', content, re.DOTALL)
        
        if class_matches or func_matches:
            analysis_content = ""
            
            for class_name, class_body in class_matches:
                analysis_content += f"类 {class_name}: {class_body[:200]}...\n"
            
            for func_name, func_body in func_matches:
                analysis_content += f"函数 {func_name}: {func_body[:200]}...\n"
            
            return self.knowledge_capture.capture_code_analysis_knowledge(
                file_path=file_path,
                analysis_result=analysis_content,
                confidence=0.8
            )
        
        return None
    
    def _extract_documentation_knowledge(self, file_path: str, content: str) -> Optional[DevelopmentKnowledge]:
        """提取文档知识"""
        # 提取标题和关键段落
        title_matches = re.findall(r'^#+\s+(.+)$', content, re.MULTILINE)
        
        if title_matches:
            title = title_matches[0] if title_matches else "文档更新"
            
            return DevelopmentKnowledge(
                knowledge_id=self.knowledge_capture._generate_knowledge_id(content),
                knowledge_type="documentation",
                title=f"文档知识: {title}",
                content=content[:500] + "..." if len(content) > 500 else content,
                context={"file_path": file_path, "doc_type": "markdown"},
                tags=self.knowledge_capture._extract_tags_from_content(content),
                confidence=0.7,
                source="file_monitor",
                created_at=datetime.now().isoformat(),
                related_files=[file_path],
                related_concepts=title_matches
            )
        
        return None
    
    def _extract_config_knowledge(self, file_path: str, content: str) -> Optional[DevelopmentKnowledge]:
        """提取配置知识"""
        return DevelopmentKnowledge(
            knowledge_id=self.knowledge_capture._generate_knowledge_id(content),
            knowledge_type="configuration",
            title=f"配置更新: {Path(file_path).name}",
            content=content[:300] + "..." if len(content) > 300 else content,
            context={"file_path": file_path, "config_type": Path(file_path).suffix},
            tags=["configuration"] + self.knowledge_capture._extract_tags_from_content(content),
            confidence=0.6,
            source="file_monitor",
            created_at=datetime.now().isoformat(),
            related_files=[file_path],
            related_concepts=[]
        )

class ClaudeDialogueCapture:
    """Claude对话捕获器"""
    
    def __init__(self, knowledge_capture: DevelopmentKnowledgeCapture):
        self.knowledge_capture = knowledge_capture
        self.dialogue_history = []
        self.current_context = {}
    
    def capture_user_message(self, message: str, context: Dict[str, Any] = None):
        """捕获用户消息"""
        self.dialogue_history.append({
            "type": "user",
            "content": message,
            "timestamp": datetime.now().isoformat(),
            "context": context or {}
        })
        self.current_context.update(context or {})
    
    def capture_claude_response(self, response: str, tool_calls: List[Dict] = None, context: Dict[str, Any] = None):
        """捕获Claude响应"""
        self.dialogue_history.append({
            "type": "claude",
            "content": response,
            "tool_calls": tool_calls or [],
            "timestamp": datetime.now().isoformat(),
            "context": context or {}
        })
        
        # 从最近的对话中提取知识
        self._extract_and_store_dialogue_knowledge(response, tool_calls or [])
    
    def _extract_and_store_dialogue_knowledge(self, claude_response: str, tool_calls: List[Dict]):
        """从对话中提取并存储知识"""
        try:
            # 获取最近的用户消息
            user_messages = [item for item in self.dialogue_history if item["type"] == "user"]
            if user_messages:
                latest_user_message = user_messages[-1]["content"]
                
                # 捕获对话知识
                knowledge_items = self.knowledge_capture.capture_dialogue_knowledge(
                    user_message=latest_user_message,
                    claude_response=claude_response,
                    context=self.current_context
                )
                
                # 存储知识
                stored_count = self.knowledge_capture.batch_store_knowledge(knowledge_items)
                if stored_count > 0:
                    logger.info(f"✅ 从对话中捕获并存储 {stored_count} 个知识点")
            
            # 处理工具调用知识
            for tool_call in tool_calls:
                self._process_tool_call_knowledge(tool_call)
                
        except Exception as e:
            logger.error(f"❌ 提取对话知识时出错: {e}")
    
    def _process_tool_call_knowledge(self, tool_call: Dict):
        """处理工具调用知识"""
        tool_name = tool_call.get("name", "")
        tool_params = tool_call.get("parameters", {})
        tool_result = tool_call.get("result", "")
        
        # 特殊处理不同类型的工具调用
        if "read" in tool_name.lower() or "grep" in tool_name.lower():
            # 文件读取/搜索工具
            self._process_file_operation_knowledge(tool_name, tool_params, tool_result)
        elif "write" in tool_name.lower() or "edit" in tool_name.lower():
            # 文件写入/编辑工具  
            self._process_file_creation_knowledge(tool_name, tool_params, tool_result)
        elif "bash" in tool_name.lower():
            # 命令行工具
            self._process_command_knowledge(tool_name, tool_params, tool_result)
    
    def _process_file_operation_knowledge(self, tool_name: str, params: Dict, result: str):
        """处理文件操作知识"""
        file_path = params.get("file_path", "") or params.get("pattern", "")
        if file_path and result:
            knowledge = DevelopmentKnowledge(
                knowledge_id=self.knowledge_capture._generate_knowledge_id(f"{tool_name}_{file_path}"),
                knowledge_type="file_operation",
                title=f"文件操作: {tool_name} - {file_path}",
                content=f"工具: {tool_name}\n参数: {params}\n结果: {result[:500]}...",
                context={"tool_name": tool_name, "file_path": file_path},
                tags=["file_operation", tool_name],
                confidence=0.6,
                source="tool_call",
                created_at=datetime.now().isoformat(),
                related_files=[file_path] if file_path else [],
                related_concepts=[]
            )
            self.knowledge_capture.store_knowledge_to_neo4j(knowledge)
    
    def _process_file_creation_knowledge(self, tool_name: str, params: Dict, result: str):
        """处理文件创建知识"""
        file_path = params.get("file_path", "")
        content = params.get("content", "")
        
        if file_path:
            knowledge = DevelopmentKnowledge(
                knowledge_id=self.knowledge_capture._generate_knowledge_id(f"{tool_name}_{file_path}"),
                knowledge_type="file_creation",
                title=f"文件创建: {Path(file_path).name}",
                content=f"创建文件: {file_path}\n内容概要: {content[:300]}...",
                context={"tool_name": tool_name, "file_path": file_path, "operation": "create"},
                tags=["file_creation", "development"],
                confidence=0.8,
                source="tool_call",
                created_at=datetime.now().isoformat(),
                related_files=[file_path],
                related_concepts=[]
            )
            self.knowledge_capture.store_knowledge_to_neo4j(knowledge)
    
    def _process_command_knowledge(self, tool_name: str, params: Dict, result: str):
        """处理命令行知识"""
        command = params.get("command", "")
        if command:
            knowledge = DevelopmentKnowledge(
                knowledge_id=self.knowledge_capture._generate_knowledge_id(f"{tool_name}_{command}"),
                knowledge_type="command_execution",
                title=f"命令执行: {command[:50]}...",
                content=f"命令: {command}\n结果: {result[:400]}...",
                context={"tool_name": tool_name, "command": command},
                tags=["command", "bash"],
                confidence=0.5,
                source="tool_call", 
                created_at=datetime.now().isoformat(),
                related_files=[],
                related_concepts=[]
            )
            self.knowledge_capture.store_knowledge_to_neo4j(knowledge)

class ClaudeSessionMonitor:
    """Claude会话综合监控器"""
    
    def __init__(self, project_root: str = None, neo4j_config: Dict[str, str] = None):
        self.project_root = Path(project_root or ".")
        self.knowledge_capture = DevelopmentKnowledgeCapture(
            neo4j_uri=neo4j_config.get("uri", "neo4j://localhost:7687"),
            neo4j_user=neo4j_config.get("user", "neo4j"),
            neo4j_password=neo4j_config.get("password", "liuyan860721")
        )
        
        self.dialogue_capture = ClaudeDialogueCapture(self.knowledge_capture)
        self.file_observer = None
        self.is_monitoring = False
        self.knowledge_stats = {
            "total_captured": 0,
            "by_type": {},
            "session_start": datetime.now().isoformat()
        }
    
    def start_monitoring(self, watch_directories: List[str] = None):
        """开始监控"""
        if self.is_monitoring:
            logger.warning("监控已在运行中")
            return
        
        self.is_monitoring = True
        
        # 设置文件监控
        watch_dirs = watch_directories or [str(self.project_root)]
        
        event_handler = ClaudeSessionHandler(
            self.knowledge_capture, 
            session_callback=self._on_knowledge_captured
        )
        
        self.file_observer = Observer()
        for watch_dir in watch_dirs:
            if Path(watch_dir).exists():
                self.file_observer.schedule(event_handler, watch_dir, recursive=True)
                logger.info(f"📁 开始监控目录: {watch_dir}")
        
        self.file_observer.start()
        logger.info("🚀 Claude会话监控已启动")
    
    def stop_monitoring(self):
        """停止监控"""
        if not self.is_monitoring:
            return
        
        self.is_monitoring = False
        
        if self.file_observer:
            self.file_observer.stop()
            self.file_observer.join()
        
        logger.info("🛑 Claude会话监控已停止")
        
        # 生成会话总结
        self._generate_session_summary()
    
    def capture_interaction(self, user_message: str, claude_response: str, 
                          tool_calls: List[Dict] = None, context: Dict[str, Any] = None):
        """捕获Claude交互"""
        self.dialogue_capture.capture_user_message(user_message, context)
        self.dialogue_capture.capture_claude_response(claude_response, tool_calls, context)
    
    def _on_knowledge_captured(self, knowledge: DevelopmentKnowledge):
        """知识捕获回调"""
        self.knowledge_stats["total_captured"] += 1
        knowledge_type = knowledge.knowledge_type
        self.knowledge_stats["by_type"][knowledge_type] = self.knowledge_stats["by_type"].get(knowledge_type, 0) + 1
    
    def _generate_session_summary(self):
        """生成会话总结"""
        session_summary = {
            "session_id": self.knowledge_capture.current_session_id,
            "session_duration": f"从 {self.knowledge_stats['session_start']} 到 {datetime.now().isoformat()}",
            "knowledge_statistics": self.knowledge_stats,
            "dialogue_entries": len(self.dialogue_capture.dialogue_history)
        }
        
        # 保存会话总结
        summary_file = self.project_root / "knowledge_management" / "sessions" / f"{self.knowledge_capture.current_session_id}_summary.json"
        summary_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(session_summary, f, indent=2, ensure_ascii=False)
        
        logger.info(f"📄 会话总结已保存: {summary_file}")
        logger.info(f"📊 本次会话共捕获 {self.knowledge_stats['total_captured']} 个知识点")
    
    def get_session_status(self) -> Dict[str, Any]:
        """获取会话状态"""
        return {
            "is_monitoring": self.is_monitoring,
            "session_id": self.knowledge_capture.current_session_id,
            "knowledge_stats": self.knowledge_stats,
            "dialogue_count": len(self.dialogue_capture.dialogue_history)
        }
    
    def close(self):
        """关闭监控器"""
        self.stop_monitoring()
        self.knowledge_capture.close()

# 便捷接口函数
_global_monitor = None

def start_claude_session_monitoring(project_root: str = None, watch_directories: List[str] = None) -> ClaudeSessionMonitor:
    """启动Claude会话监控"""
    global _global_monitor
    
    if _global_monitor is None:
        _global_monitor = ClaudeSessionMonitor(project_root)
        _global_monitor.start_monitoring(watch_directories)
    
    return _global_monitor

def stop_claude_session_monitoring():
    """停止Claude会话监控"""
    global _global_monitor
    
    if _global_monitor:
        _global_monitor.stop_monitoring()
        _global_monitor = None

def capture_claude_interaction(user_message: str, claude_response: str, 
                             tool_calls: List[Dict] = None, context: Dict[str, Any] = None):
    """捕获Claude交互（需要先启动监控）"""
    global _global_monitor
    
    if _global_monitor:
        _global_monitor.capture_interaction(user_message, claude_response, tool_calls, context)
    else:
        logger.warning("请先启动Claude会话监控")

def get_monitoring_status() -> Optional[Dict[str, Any]]:
    """获取监控状态"""
    global _global_monitor
    
    if _global_monitor:
        return _global_monitor.get_session_status()
    return None

if __name__ == "__main__":
    # 演示用法
    print("🧠 Claude会话监控器演示")
    
    # 启动监控
    monitor = start_claude_session_monitoring(
        project_root="E:/AI/code_2/lianghua/lianghuakaifa_v2",
        watch_directories=[
            "E:/AI/code_2/lianghua/lianghuakaifa_v2/L_SERVICE",
            "E:/AI/code_2/lianghua/lianghuakaifa_v2/knowledge_management"
        ]
    )
    
    try:
        # 模拟捕获交互
        capture_claude_interaction(
            user_message="请分析这个项目的架构",
            claude_response="这个项目采用五层架构设计，包括L_UI、L_GATEWAY、L_SERVICE、L_ADAPTER、L_STORAGE五个层级。",
            context={"task_type": "architecture_analysis"}
        )
        
        # 运行一段时间来监控文件变化
        print("监控运行中，请修改一些项目文件来测试...")
        time.sleep(10)  # 实际使用中可以根据需要调整
        
        # 查看状态
        status = get_monitoring_status()
        print(f"📊 监控状态: {json.dumps(status, indent=2, ensure_ascii=False)}")
        
    finally:
        # 停止监控
        stop_claude_session_monitoring()
        print("✅ 监控已停止")