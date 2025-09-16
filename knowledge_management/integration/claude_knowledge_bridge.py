#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Claude知识管理桥接器
Claude Knowledge Management Bridge

整合Claude开发知识自动填充工具与现有知识管理系统，提供统一的接口和工作流。
支持与MCP服务、Neo4j知识图谱、实时更新器等系统的无缝集成。

主要功能:
1. 统一知识管理接口 - 为Claude提供单一入口点
2. 智能知识路由 - 根据知识类型自动选择存储和处理方式
3. 多系统集成 - 整合现有的所有知识管理组件
4. 工作流自动化 - 提供预定义的知识管理工作流
5. 知识质量保证 - 自动去重、验证和优化知识内容
"""

import json
import asyncio
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from pathlib import Path
import logging
import sys

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from knowledge_management.tools.development_knowledge_auto_filler import (
    DevelopmentKnowledgeCapture, DevelopmentKnowledge
)
from knowledge_management.integration.mcp_neo4j_adapter import OptimizedKnowledgeManager
from knowledge_management.tools.claude_session_monitor import ClaudeSessionMonitor
from knowledge_management.tools.fine_grained_analyzer import FinegrainedAnalyzer
from knowledge_management.tools.realtime_updater import RealtimeKnowledgeUpdater
from knowledge_management.tools.backup_manager import KnowledgeBackupManager

logger = logging.getLogger(__name__)

class ClaudeKnowledgeBridge:
    """Claude知识管理统一桥接器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """初始化桥接器"""
        self.config = config or self._load_default_config()
        
        # 初始化各个组件 - 优先使用MCP服务器
        self.mcp_knowledge_manager = OptimizedKnowledgeManager()
        
        # 保留原有接口兼容性（降级使用）
        self.knowledge_capture = DevelopmentKnowledgeCapture(
            neo4j_uri=self.config.get("neo4j", {}).get("uri", "neo4j://localhost:7687"),
            neo4j_user=self.config.get("neo4j", {}).get("user", "neo4j"),
            neo4j_password=self.config.get("neo4j", {}).get("password", "liuyan860721")
        )
        
        self.session_monitor = ClaudeSessionMonitor(
            project_root=self.config.get("project_root", str(project_root)),
            neo4j_config=self.config.get("neo4j", {})
        )
        
        self.fine_analyzer = FinegrainedAnalyzer()
        self.realtime_updater = RealtimeKnowledgeUpdater()
        self.backup_manager = KnowledgeBackupManager()
        
        # 知识处理统计
        self.statistics = {
            "total_processed": 0,
            "by_source": {},
            "by_type": {},
            "errors": 0,
            "session_start": datetime.now().isoformat()
        }
        
        # 知识质量过滤器
        self.quality_filters = {
            "min_content_length": 20,
            "max_content_length": 10000,
            "min_confidence": 0.3,
            "duplicate_threshold": 0.9
        }
        
    def _load_default_config(self) -> Dict[str, Any]:
        """加载默认配置"""
        return {
            "neo4j": {
                "uri": "neo4j://localhost:7687",
                "user": "neo4j", 
                "password": "liuyan860721"
            },
            "project_root": str(project_root),
            "monitoring": {
                "enabled": True,
                "watch_directories": [
                    "L_SERVICE", "L_GATEWAY", "L_ADAPTER", 
                    "L_STORAGE", "L_UI", "knowledge_management"
                ]
            },
            "backup": {
                "enabled": True,
                "frequency": "hourly"
            }
        }
    
    def start_integrated_monitoring(self):
        """启动集成监控"""
        try:
            if self.config.get("monitoring", {}).get("enabled", True):
                watch_dirs = []
                for dir_name in self.config["monitoring"]["watch_directories"]:
                    full_path = project_root / dir_name
                    if full_path.exists():
                        watch_dirs.append(str(full_path))
                
                self.session_monitor.start_monitoring(watch_dirs)
                logger.info("✅ 集成监控已启动")
                return True
        except Exception as e:
            logger.error(f"❌ 启动集成监控失败: {e}")
            return False
    
    def stop_integrated_monitoring(self):
        """停止集成监控"""
        try:
            self.session_monitor.stop_monitoring()
            logger.info("✅ 集成监控已停止")
        except Exception as e:
            logger.error(f"❌ 停止集成监控失败: {e}")
    
    def process_claude_interaction(self, user_message: str, claude_response: str,
                                 tool_calls: List[Dict] = None, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """处理Claude交互的统一入口"""
        result = {
            "success": True,
            "knowledge_captured": 0,
            "knowledge_items": [],
            "processing_time": 0,
            "errors": []
        }
        
        start_time = datetime.now()
        
        try:
            # 1. 基础对话知识捕获
            dialogue_knowledge = self.knowledge_capture.capture_dialogue_knowledge(
                user_message, claude_response, context or {}
            )
            
            # 2. 工具调用知识处理
            if tool_calls:
                tool_knowledge = self._process_tool_calls(tool_calls)
                dialogue_knowledge.extend(tool_knowledge)
            
            # 3. 知识质量过滤
            filtered_knowledge = self._filter_knowledge_quality(dialogue_knowledge)
            
            # 4. 批量存储知识
            stored_count = self.knowledge_capture.batch_store_knowledge(filtered_knowledge)
            
            # 5. 更新统计信息
            self._update_statistics(filtered_knowledge, "claude_interaction")
            
            # 6. 触发实时更新
            if self.config.get("realtime_update", True):
                self._trigger_realtime_updates(filtered_knowledge)
            
            result.update({
                "knowledge_captured": stored_count,
                "knowledge_items": [k.title for k in filtered_knowledge],
                "processing_time": (datetime.now() - start_time).total_seconds()
            })
            
        except Exception as e:
            logger.error(f"❌ 处理Claude交互失败: {e}")
            result["success"] = False
            result["errors"].append(str(e))
            self.statistics["errors"] += 1
        
        return result
    
    def process_file_analysis(self, file_path: str, analysis_type: str = "comprehensive") -> Dict[str, Any]:
        """处理文件分析的统一入口"""
        result = {
            "success": True,
            "analysis_results": {},
            "knowledge_captured": 0,
            "processing_time": 0,
            "errors": []
        }
        
        start_time = datetime.now()
        
        try:
            # 1. 细粒度分析
            if analysis_type in ["comprehensive", "fine_grained"]:
                fine_analysis = self.fine_analyzer.analyze_file(file_path)
                if fine_analysis:
                    result["analysis_results"]["fine_grained"] = fine_analysis
                    
                    # 转换为知识对象
                    knowledge = self.knowledge_capture.capture_code_analysis_knowledge(
                        file_path=file_path,
                        analysis_result=json.dumps(fine_analysis, ensure_ascii=False),
                        confidence=0.85
                    )
                    
                    if self.knowledge_capture.store_knowledge_to_neo4j(knowledge):
                        result["knowledge_captured"] += 1
            
            # 2. 基础代码分析
            if analysis_type in ["comprehensive", "basic"]:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    basic_analysis = self._basic_code_analysis(content)
                    result["analysis_results"]["basic"] = basic_analysis
                    
                    # 创建基础知识
                    knowledge = self.knowledge_capture.capture_code_analysis_knowledge(
                        file_path=file_path,
                        analysis_result=basic_analysis,
                        confidence=0.7
                    )
                    
                    if self.knowledge_capture.store_knowledge_to_neo4j(knowledge):
                        result["knowledge_captured"] += 1
                        
                except Exception as e:
                    result["errors"].append(f"基础分析失败: {e}")
            
            result["processing_time"] = (datetime.now() - start_time).total_seconds()
            
        except Exception as e:
            logger.error(f"❌ 文件分析失败: {e}")
            result["success"] = False
            result["errors"].append(str(e))
        
        return result
    
    def capture_technical_decision(self, decision: Dict[str, Any]) -> Dict[str, Any]:
        """捕获技术决策"""
        result = {"success": True, "knowledge_id": None, "errors": []}
        
        try:
            knowledge = self.knowledge_capture.capture_decision_knowledge(
                decision_title=decision.get("title", ""),
                decision_content=decision.get("content", ""),
                alternatives=decision.get("alternatives", []),
                reasoning=decision.get("reasoning", "")
            )
            
            success = self.knowledge_capture.store_knowledge_to_neo4j(knowledge)
            if success:
                result["knowledge_id"] = knowledge.knowledge_id
                self._update_statistics([knowledge], "technical_decision")
            else:
                result["success"] = False
                result["errors"].append("存储决策知识失败")
                
        except Exception as e:
            logger.error(f"❌ 捕获技术决策失败: {e}")
            result["success"] = False
            result["errors"].append(str(e))
        
        return result
    
    def capture_problem_solution(self, problem: Dict[str, Any]) -> Dict[str, Any]:
        """捕获问题解决方案"""
        result = {"success": True, "knowledge_id": None, "errors": []}
        
        try:
            knowledge = self.knowledge_capture.capture_problem_solving_knowledge(
                problem_description=problem.get("description", ""),
                solution=problem.get("solution", ""),
                root_cause=problem.get("root_cause", ""),
                related_files=problem.get("related_files", [])
            )
            
            success = self.knowledge_capture.store_knowledge_to_neo4j(knowledge)
            if success:
                result["knowledge_id"] = knowledge.knowledge_id
                self._update_statistics([knowledge], "problem_solution")
            else:
                result["success"] = False
                result["errors"].append("存储问题解决方案失败")
                
        except Exception as e:
            logger.error(f"❌ 捕获问题解决方案失败: {e}")
            result["success"] = False
            result["errors"].append(str(e))
        
        return result
    
    def search_knowledge(self, query: str, knowledge_type: str = None, limit: int = 10) -> List[Dict[str, Any]]:
        """搜索知识"""
        try:
            return self.knowledge_capture.search_similar_knowledge(query, knowledge_type, limit)
        except Exception as e:
            logger.error(f"❌ 搜索知识失败: {e}")
            return []
    
    def create_knowledge_backup(self) -> Dict[str, Any]:
        """创建知识备份"""
        if not self.config.get("backup", {}).get("enabled", True):
            return {"success": False, "message": "备份功能未启用"}
        
        try:
            backup_info = self.backup_manager.create_full_backup()
            return {"success": True, "backup_info": backup_info}
        except Exception as e:
            logger.error(f"❌ 创建知识备份失败: {e}")
            return {"success": False, "error": str(e)}
    
    def _process_tool_calls(self, tool_calls: List[Dict]) -> List[DevelopmentKnowledge]:
        """处理工具调用，提取知识"""
        knowledge_items = []
        
        for tool_call in tool_calls:
            try:
                tool_name = tool_call.get("name", "")
                params = tool_call.get("parameters", {})
                result = tool_call.get("result", "")
                
                # 根据工具类型提取不同的知识
                if self._is_file_operation_tool(tool_name):
                    knowledge = self._extract_file_operation_knowledge(tool_name, params, result)
                elif self._is_analysis_tool(tool_name):
                    knowledge = self._extract_analysis_knowledge(tool_name, params, result)
                elif self._is_system_tool(tool_name):
                    knowledge = self._extract_system_knowledge(tool_name, params, result)
                else:
                    knowledge = self._extract_generic_tool_knowledge(tool_name, params, result)
                
                if knowledge:
                    knowledge_items.append(knowledge)
                    
            except Exception as e:
                logger.error(f"❌ 处理工具调用 {tool_call.get('name', '未知')} 失败: {e}")
        
        return knowledge_items
    
    def _is_file_operation_tool(self, tool_name: str) -> bool:
        """判断是否为文件操作工具"""
        file_tools = ["read", "write", "edit", "multiedit", "grep", "glob"]
        return any(tool in tool_name.lower() for tool in file_tools)
    
    def _is_analysis_tool(self, tool_name: str) -> bool:
        """判断是否为分析工具"""
        analysis_tools = ["task", "websearch", "webfetch"]
        return any(tool in tool_name.lower() for tool in analysis_tools)
    
    def _is_system_tool(self, tool_name: str) -> bool:
        """判断是否为系统工具"""
        system_tools = ["bash", "todowrite"]
        return any(tool in tool_name.lower() for tool in system_tools)
    
    def _extract_file_operation_knowledge(self, tool_name: str, params: Dict, result: str) -> Optional[DevelopmentKnowledge]:
        """提取文件操作知识"""
        file_path = params.get("file_path", "") or params.get("pattern", "")
        if not file_path:
            return None
        
        return DevelopmentKnowledge(
            knowledge_id=self.knowledge_capture._generate_knowledge_id(f"{tool_name}_{file_path}_{datetime.now().timestamp()}"),
            knowledge_type="file_operation",
            title=f"文件操作: {tool_name} - {Path(file_path).name}",
            content=f"工具: {tool_name}\n文件: {file_path}\n操作结果: {result[:500]}...",
            context={"tool_name": tool_name, "operation_type": "file"},
            tags=["file_operation", tool_name.lower()],
            confidence=0.6,
            source="tool_extraction",
            created_at=datetime.now().isoformat(),
            related_files=[file_path] if file_path else [],
            related_concepts=[]
        )
    
    def _extract_analysis_knowledge(self, tool_name: str, params: Dict, result: str) -> Optional[DevelopmentKnowledge]:
        """提取分析工具知识"""
        return DevelopmentKnowledge(
            knowledge_id=self.knowledge_capture._generate_knowledge_id(f"{tool_name}_{datetime.now().timestamp()}"),
            knowledge_type="analysis_result",
            title=f"分析工具: {tool_name}",
            content=f"工具: {tool_name}\n参数: {json.dumps(params, ensure_ascii=False)}\n结果: {result[:400]}...",
            context={"tool_name": tool_name, "operation_type": "analysis"},
            tags=["analysis", tool_name.lower()],
            confidence=0.7,
            source="tool_extraction",
            created_at=datetime.now().isoformat(),
            related_files=[],
            related_concepts=[]
        )
    
    def _extract_system_knowledge(self, tool_name: str, params: Dict, result: str) -> Optional[DevelopmentKnowledge]:
        """提取系统工具知识"""
        command = params.get("command", "") or params.get("description", "")
        
        return DevelopmentKnowledge(
            knowledge_id=self.knowledge_capture._generate_knowledge_id(f"{tool_name}_{command}_{datetime.now().timestamp()}"),
            knowledge_type="system_operation",
            title=f"系统操作: {tool_name}",
            content=f"工具: {tool_name}\n命令/描述: {command}\n结果: {result[:300]}...",
            context={"tool_name": tool_name, "operation_type": "system"},
            tags=["system", tool_name.lower()],
            confidence=0.5,
            source="tool_extraction", 
            created_at=datetime.now().isoformat(),
            related_files=[],
            related_concepts=[]
        )
    
    def _extract_generic_tool_knowledge(self, tool_name: str, params: Dict, result: str) -> Optional[DevelopmentKnowledge]:
        """提取通用工具知识"""
        return DevelopmentKnowledge(
            knowledge_id=self.knowledge_capture._generate_knowledge_id(f"{tool_name}_{datetime.now().timestamp()}"),
            knowledge_type="tool_usage",
            title=f"工具使用: {tool_name}",
            content=f"工具: {tool_name}\n参数: {json.dumps(params, ensure_ascii=False)[:200]}...\n结果: {result[:200]}...",
            context={"tool_name": tool_name, "operation_type": "generic"},
            tags=["tool_usage", tool_name.lower()],
            confidence=0.4,
            source="tool_extraction",
            created_at=datetime.now().isoformat(),
            related_files=[],
            related_concepts=[]
        )
    
    def _filter_knowledge_quality(self, knowledge_list: List[DevelopmentKnowledge]) -> List[DevelopmentKnowledge]:
        """过滤知识质量"""
        filtered = []
        
        for knowledge in knowledge_list:
            # 内容长度过滤
            if len(knowledge.content) < self.quality_filters["min_content_length"]:
                continue
            if len(knowledge.content) > self.quality_filters["max_content_length"]:
                knowledge.content = knowledge.content[:self.quality_filters["max_content_length"]] + "..."
            
            # 可信度过滤
            if knowledge.confidence < self.quality_filters["min_confidence"]:
                continue
            
            # 去重过滤（简单实现）
            is_duplicate = False
            for existing in filtered:
                if self._calculate_similarity(knowledge.content, existing.content) > self.quality_filters["duplicate_threshold"]:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                filtered.append(knowledge)
        
        return filtered
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度（简单实现）"""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        return intersection / union if union > 0 else 0.0
    
    def _basic_code_analysis(self, content: str) -> str:
        """基础代码分析"""
        import re
        
        analysis = []
        
        # 统计基本信息
        lines = content.split('\n')
        analysis.append(f"文件行数: {len(lines)}")
        
        # 提取类和函数
        classes = re.findall(r'class\s+(\w+)', content)
        functions = re.findall(r'def\s+(\w+)', content)
        
        if classes:
            analysis.append(f"包含类: {', '.join(classes)}")
        if functions:
            analysis.append(f"包含函数: {', '.join(functions[:10])}{'...' if len(functions) > 10 else ''}")
        
        # 导入分析
        imports = re.findall(r'(?:from\s+[\w.]+\s+)?import\s+([\w.,\s*]+)', content)
        if imports:
            analysis.append(f"主要导入: {', '.join(imports[:5])}{'...' if len(imports) > 5 else ''}")
        
        return '\n'.join(analysis)
    
    def _update_statistics(self, knowledge_list: List[DevelopmentKnowledge], source: str):
        """更新统计信息"""
        count = len(knowledge_list)
        self.statistics["total_processed"] += count
        self.statistics["by_source"][source] = self.statistics["by_source"].get(source, 0) + count
        
        for knowledge in knowledge_list:
            knowledge_type = knowledge.knowledge_type
            self.statistics["by_type"][knowledge_type] = self.statistics["by_type"].get(knowledge_type, 0) + 1
    
    def _trigger_realtime_updates(self, knowledge_list: List[DevelopmentKnowledge]):
        """触发实时更新"""
        try:
            # 可以在这里触发实时更新器的相关操作
            # 例如更新相关文件的知识关联等
            pass
        except Exception as e:
            logger.error(f"❌ 触发实时更新失败: {e}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """获取系统状态"""
        try:
            session_status = self.session_monitor.get_session_status() if self.session_monitor else {}
            
            return {
                "bridge_statistics": self.statistics,
                "session_monitor": session_status,
                "components_status": {
                    "knowledge_capture": "active" if self.knowledge_capture else "inactive",
                    "session_monitor": "active" if self.session_monitor.is_monitoring else "inactive",
                    "fine_analyzer": "available" if self.fine_analyzer else "unavailable",
                    "realtime_updater": "available" if self.realtime_updater else "unavailable",
                    "backup_manager": "available" if self.backup_manager else "unavailable"
                },
                "quality_filters": self.quality_filters,
                "config": self.config
            }
        except Exception as e:
            logger.error(f"❌ 获取系统状态失败: {e}")
            return {"error": str(e)}
    
    def close(self):
        """关闭桥接器"""
        try:
            self.stop_integrated_monitoring()
            if self.knowledge_capture:
                self.knowledge_capture.close()
            logger.info("✅ Claude知识管理桥接器已关闭")
        except Exception as e:
            logger.error(f"❌ 关闭桥接器失败: {e}")

# 全局桥接器实例
_global_bridge = None

def get_claude_knowledge_bridge(config: Dict[str, Any] = None) -> ClaudeKnowledgeBridge:
    """获取全局Claude知识桥接器实例"""
    global _global_bridge
    
    if _global_bridge is None:
        _global_bridge = ClaudeKnowledgeBridge(config)
    
    return _global_bridge

def close_claude_knowledge_bridge():
    """关闭全局Claude知识桥接器"""
    global _global_bridge
    
    if _global_bridge:
        _global_bridge.close()
        _global_bridge = None

# 便捷接口函数
def claude_interaction(user_message: str, claude_response: str, 
                      tool_calls: List[Dict] = None, context: Dict[str, Any] = None) -> Dict[str, Any]:
    """处理Claude交互的便捷接口"""
    bridge = get_claude_knowledge_bridge()
    return bridge.process_claude_interaction(user_message, claude_response, tool_calls, context)

def analyze_file_with_knowledge_capture(file_path: str, analysis_type: str = "comprehensive") -> Dict[str, Any]:
    """分析文件并捕获知识的便捷接口"""
    bridge = get_claude_knowledge_bridge()
    return bridge.process_file_analysis(file_path, analysis_type)

def capture_decision(title: str, content: str, alternatives: List[str] = None, reasoning: str = "") -> Dict[str, Any]:
    """捕获技术决策的便捷接口"""
    bridge = get_claude_knowledge_bridge()
    decision = {
        "title": title,
        "content": content,
        "alternatives": alternatives or [],
        "reasoning": reasoning
    }
    return bridge.capture_technical_decision(decision)

def capture_solution(description: str, solution: str, root_cause: str = "", related_files: List[str] = None) -> Dict[str, Any]:
    """捕获问题解决方案的便捷接口"""
    bridge = get_claude_knowledge_bridge()
    problem = {
        "description": description,
        "solution": solution,
        "root_cause": root_cause,
        "related_files": related_files or []
    }
    return bridge.capture_problem_solution(problem)

def search_development_knowledge(query: str, knowledge_type: str = None, limit: int = 10) -> List[Dict[str, Any]]:
    """搜索开发知识的便捷接口"""
    bridge = get_claude_knowledge_bridge()
    return bridge.search_knowledge(query, knowledge_type, limit)

def get_knowledge_system_status() -> Dict[str, Any]:
    """获取知识系统状态的便捷接口"""
    bridge = get_claude_knowledge_bridge()
    return bridge.get_system_status()

if __name__ == "__main__":
    # 演示用法
    print("🌉 Claude知识管理桥接器演示")
    
    # 获取桥接器实例
    bridge = get_claude_knowledge_bridge()
    
    # 启动集成监控
    bridge.start_integrated_monitoring()
    
    try:
        # 演示处理Claude交互
        result = claude_interaction(
            user_message="分析L_SERVICE模块的设计模式",
            claude_response="L_SERVICE模块采用了工厂模式和依赖注入模式，提高了代码的可测试性和可维护性。",
            context={"module": "L_SERVICE", "task": "design_analysis"}
        )
        print(f"📝 交互处理结果: {json.dumps(result, indent=2, ensure_ascii=False)}")
        
        # 演示捕获技术决策
        decision_result = capture_decision(
            title="选择FastAPI框架",
            content="基于性能和开发效率的考虑，选择FastAPI作为主要的Web框架",
            alternatives=["Django", "Flask"],
            reasoning="FastAPI提供了更好的异步支持和自动API文档生成"
        )
        print(f"🎯 决策捕获结果: {json.dumps(decision_result, indent=2, ensure_ascii=False)}")
        
        # 演示搜索知识
        search_results = search_development_knowledge("FastAPI", limit=3)
        print(f"🔍 搜索结果: {json.dumps(search_results, indent=2, ensure_ascii=False)}")
        
        # 获取系统状态
        status = get_knowledge_system_status()
        print(f"📊 系统状态: {json.dumps(status, indent=2, ensure_ascii=False)}")
        
    finally:
        # 关闭桥接器
        close_claude_knowledge_bridge()
        print("✅ 演示完成")