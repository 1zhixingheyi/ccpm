#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Claude开发过程知识自动填充工具
Claude Development Knowledge Auto-Filler

在Claude开发过程中自动捕获、处理和存储项目相关知识到Neo4j知识库中。
支持代码分析过程、开发决策、问题诊断等多种场景的知识自动提取和存储。

主要功能:
1. 开发会话知识捕获 - 捕获Claude与用户的开发对话内容
2. 代码分析知识提取 - 从代码分析过程中提取架构和设计知识  
3. 决策过程知识记录 - 记录技术选型和架构决策的推理过程
4. 问题解决知识积累 - 积累问题诊断和解决方案的知识
5. 实时知识图谱更新 - 实时更新Neo4j知识图谱
"""

import json
import re
import time
import hashlib
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass, asdict
from neo4j import GraphDatabase
import yaml

@dataclass
class DevelopmentKnowledge:
    """开发知识数据结构"""
    knowledge_id: str
    knowledge_type: str  # code_analysis, decision_making, problem_solving, architecture_insight
    title: str
    content: str
    context: Dict[str, Any]  # 上下文信息: 文件路径、函数名、模块等
    tags: List[str]
    confidence: float  # 知识的可信度 0.0-1.0
    source: str  # claude_session, code_analysis, user_interaction
    created_at: str
    related_files: List[str]
    related_concepts: List[str]

class DevelopmentKnowledgeCapture:
    """开发知识捕获器"""
    
    def __init__(self, neo4j_uri="neo4j://localhost:7687", neo4j_user="neo4j", neo4j_password="liuyan860721"):
        self.driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))
        self.session_knowledge = []
        self.current_session_id = self._generate_session_id()
        
        # 知识提取模式
        self.knowledge_patterns = {
            'architecture_insight': [
                r'架构[设计|模式|思路]',
                r'设计[原则|理念|思路]',
                r'五层架构',
                r'依赖关系',
                r'模块[划分|设计]'
            ],
            'code_analysis': [
                r'函数[作用|功能|职责]',
                r'类[设计|用途|责任]',
                r'接口[定义|规范]',
                r'数据流',
                r'调用关系'
            ],
            'decision_making': [
                r'选择[.*?]的原因',
                r'技术选型',
                r'权衡[考虑|分析]',
                r'决策[依据|理由]',
                r'方案[对比|选择]'
            ],
            'problem_solving': [
                r'问题[原因|根因]',
                r'解决[方案|思路]',
                r'错误[分析|诊断]',
                r'调试[过程|发现]',
                r'修复[方法|步骤]'
            ]
        }
    
    def _generate_session_id(self) -> str:
        """生成会话ID"""
        return f"claude_session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    def _generate_knowledge_id(self, content: str) -> str:
        """生成知识ID"""
        hash_obj = hashlib.md5(content.encode())
        return f"dev_knowledge_{hash_obj.hexdigest()[:12]}"
    
    def capture_dialogue_knowledge(self, user_message: str, claude_response: str, context: Dict[str, Any] = None) -> List[DevelopmentKnowledge]:
        """捕获对话过程中的开发知识"""
        knowledge_items = []
        
        # 分析Claude回应中的知识点
        for knowledge_type, patterns in self.knowledge_patterns.items():
            for pattern in patterns:
                matches = re.findall(f'.{{0,50}}{pattern}.{{0,100}}', claude_response, re.IGNORECASE | re.DOTALL)
                for match in matches:
                    knowledge = self._create_knowledge_item(
                        knowledge_type=knowledge_type,
                        title=f"{knowledge_type}: {pattern}",
                        content=match.strip(),
                        context=context or {},
                        source="claude_session"
                    )
                    knowledge_items.append(knowledge)
        
        return knowledge_items
    
    def capture_code_analysis_knowledge(self, file_path: str, analysis_result: str, confidence: float = 0.8) -> DevelopmentKnowledge:
        """捕获代码分析过程的知识"""
        return self._create_knowledge_item(
            knowledge_type="code_analysis",
            title=f"代码分析: {Path(file_path).name}",
            content=analysis_result,
            context={
                "file_path": file_path,
                "analysis_timestamp": datetime.now().isoformat(),
                "module": self._extract_module_from_path(file_path)
            },
            source="code_analysis",
            confidence=confidence,
            related_files=[file_path]
        )
    
    def capture_decision_knowledge(self, decision_title: str, decision_content: str, alternatives: List[str] = None, reasoning: str = "") -> DevelopmentKnowledge:
        """捕获技术决策知识"""
        context = {
            "alternatives": alternatives or [],
            "reasoning": reasoning,
            "decision_timestamp": datetime.now().isoformat()
        }
        
        return self._create_knowledge_item(
            knowledge_type="decision_making",
            title=decision_title,
            content=decision_content,
            context=context,
            source="claude_session",
            confidence=0.9
        )
    
    def capture_problem_solving_knowledge(self, problem_description: str, solution: str, root_cause: str = "", related_files: List[str] = None) -> DevelopmentKnowledge:
        """捕获问题解决知识"""
        context = {
            "root_cause": root_cause,
            "solution_steps": solution,
            "problem_timestamp": datetime.now().isoformat()
        }
        
        return self._create_knowledge_item(
            knowledge_type="problem_solving",
            title=f"问题解决: {problem_description[:50]}...",
            content=f"问题: {problem_description}\n解决方案: {solution}",
            context=context,
            source="claude_session",
            confidence=0.85,
            related_files=related_files or []
        )
    
    def _create_knowledge_item(self, knowledge_type: str, title: str, content: str, 
                             context: Dict[str, Any], source: str, 
                             confidence: float = 0.7, related_files: List[str] = None,
                             related_concepts: List[str] = None) -> DevelopmentKnowledge:
        """创建知识项"""
        knowledge_id = self._generate_knowledge_id(content)
        tags = self._extract_tags_from_content(content)
        
        return DevelopmentKnowledge(
            knowledge_id=knowledge_id,
            knowledge_type=knowledge_type,
            title=title,
            content=content,
            context=context,
            tags=tags,
            confidence=confidence,
            source=source,
            created_at=datetime.now().isoformat(),
            related_files=related_files or [],
            related_concepts=related_concepts or []
        )
    
    def _extract_tags_from_content(self, content: str) -> List[str]:
        """从内容中提取标签"""
        tags = []
        
        # 技术标签
        tech_patterns = {
            'python': r'\b[Pp]ython\b',
            'fastapi': r'\b[Ff]ast[Aa][Pp][Ii]\b',
            'neo4j': r'\b[Nn]eo4j\b',
            'redis': r'\b[Rr]edis\b',
            'mysql': r'\b[Mm]y[Ss][Qq][Ll]\b',
            'async': r'\basync\b|\bawait\b',
            'class': r'\bclass\b',
            'function': r'\bdef\b|\bfunction\b'
        }
        
        for tag, pattern in tech_patterns.items():
            if re.search(pattern, content):
                tags.append(tag)
        
        # 架构标签
        arch_patterns = {
            'L_UI': r'L_UI',
            'L_GATEWAY': r'L_GATEWAY',
            'L_SERVICE': r'L_SERVICE',
            'L_ADAPTER': r'L_ADAPTER',
            'L_STORAGE': r'L_STORAGE'
        }
        
        for tag, pattern in arch_patterns.items():
            if re.search(pattern, content):
                tags.append(tag)
        
        return tags
    
    def _extract_module_from_path(self, file_path: str) -> str:
        """从文件路径提取模块名"""
        path = Path(file_path)
        if any(layer in str(path) for layer in ['L_UI', 'L_GATEWAY', 'L_SERVICE', 'L_ADAPTER', 'L_STORAGE']):
            for part in path.parts:
                if part.startswith('L_'):
                    return part
        return "unknown"
    
    def store_knowledge_to_neo4j(self, knowledge: DevelopmentKnowledge) -> bool:
        """将知识存储到Neo4j"""
        try:
            with self.driver.session() as session:
                # 创建知识节点
                result = session.run("""
                    MERGE (k:DevelopmentKnowledge {knowledge_id: $knowledge_id})
                    SET k.knowledge_type = $knowledge_type,
                        k.title = $title,
                        k.content = $content,
                        k.context = $context,
                        k.tags = $tags,
                        k.confidence = $confidence,
                        k.source = $source,
                        k.created_at = $created_at,
                        k.updated_at = $updated_at
                    RETURN k
                """, 
                    knowledge_id=knowledge.knowledge_id,
                    knowledge_type=knowledge.knowledge_type,
                    title=knowledge.title,
                    content=knowledge.content,
                    context=json.dumps(knowledge.context),
                    tags=knowledge.tags,
                    confidence=knowledge.confidence,
                    source=knowledge.source,
                    created_at=knowledge.created_at,
                    updated_at=datetime.now().isoformat()
                )
                
                # 创建与相关文件的关系
                for file_path in knowledge.related_files:
                    session.run("""
                        MATCH (k:DevelopmentKnowledge {knowledge_id: $knowledge_id})
                        MERGE (f:File {path: $file_path})
                        MERGE (k)-[:RELATES_TO_FILE]->(f)
                    """, knowledge_id=knowledge.knowledge_id, file_path=file_path)
                
                # 创建与相关概念的关系
                for concept in knowledge.related_concepts:
                    session.run("""
                        MATCH (k:DevelopmentKnowledge {knowledge_id: $knowledge_id})
                        MERGE (c:Concept {name: $concept})
                        MERGE (k)-[:RELATES_TO_CONCEPT]->(c)
                    """, knowledge_id=knowledge.knowledge_id, concept=concept)
                
                # 创建会话关系
                session.run("""
                    MATCH (k:DevelopmentKnowledge {knowledge_id: $knowledge_id})
                    MERGE (s:DevelopmentSession {session_id: $session_id})
                    MERGE (s)-[:CONTAINS_KNOWLEDGE]->(k)
                """, knowledge_id=knowledge.knowledge_id, session_id=self.current_session_id)
                
                return True
                
        except Exception as e:
            print(f"存储知识到Neo4j失败: {e}")
            return False
    
    def batch_store_knowledge(self, knowledge_list: List[DevelopmentKnowledge]) -> int:
        """批量存储知识"""
        success_count = 0
        for knowledge in knowledge_list:
            if self.store_knowledge_to_neo4j(knowledge):
                success_count += 1
        return success_count
    
    def get_session_knowledge(self, session_id: str = None) -> List[Dict[str, Any]]:
        """获取会话知识"""
        session_id = session_id or self.current_session_id
        
        try:
            with self.driver.session() as session:
                result = session.run("""
                    MATCH (s:DevelopmentSession {session_id: $session_id})-[:CONTAINS_KNOWLEDGE]->(k:DevelopmentKnowledge)
                    RETURN k.knowledge_id as knowledge_id,
                           k.knowledge_type as knowledge_type,
                           k.title as title,
                           k.content as content,
                           k.confidence as confidence,
                           k.created_at as created_at
                    ORDER BY k.created_at DESC
                """, session_id=session_id)
                
                return [dict(record) for record in result]
                
        except Exception as e:
            print(f"获取会话知识失败: {e}")
            return []
    
    def search_similar_knowledge(self, query: str, knowledge_type: str = None, limit: int = 10) -> List[Dict[str, Any]]:
        """搜索相似知识"""
        try:
            with self.driver.session() as session:
                cypher_query = """
                    MATCH (k:DevelopmentKnowledge)
                    WHERE k.content CONTAINS $query OR k.title CONTAINS $query
                """
                
                params = {"query": query, "limit": limit}
                
                if knowledge_type:
                    cypher_query += " AND k.knowledge_type = $knowledge_type"
                    params["knowledge_type"] = knowledge_type
                
                cypher_query += """
                    RETURN k.knowledge_id as knowledge_id,
                           k.knowledge_type as knowledge_type,
                           k.title as title,
                           k.content as content,
                           k.confidence as confidence,
                           k.created_at as created_at
                    ORDER BY k.confidence DESC, k.created_at DESC
                    LIMIT $limit
                """
                
                result = session.run(cypher_query, params)
                return [dict(record) for record in result]
                
        except Exception as e:
            print(f"搜索相似知识失败: {e}")
            return []
    
    def close(self):
        """关闭连接"""
        if self.driver:
            self.driver.close()

class ClaudeKnowledgeIntegration:
    """Claude知识集成器 - 与现有知识管理系统集成"""
    
    def __init__(self, knowledge_capture: DevelopmentKnowledgeCapture):
        self.knowledge_capture = knowledge_capture
        self.project_root = Path(__file__).parent.parent.parent
        
    def integrate_with_existing_knowledge_system(self):
        """与现有知识管理系统集成"""
        
        # 1. 与fine_grained_analyzer集成
        self._integrate_with_fine_grained_analyzer()
        
        # 2. 与git_integration集成  
        self._integrate_with_git_integration()
        
        # 3. 与realtime_updater集成
        self._integrate_with_realtime_updater()
    
    def _integrate_with_fine_grained_analyzer(self):
        """与细粒度分析器集成"""
        try:
            from .fine_grained_analyzer import FinegrainedAnalyzer
            
            analyzer = FinegrainedAnalyzer()
            
            # 扩展分析器以捕获开发知识
            original_analyze_file = analyzer.analyze_file
            
            def enhanced_analyze_file(file_path, *args, **kwargs):
                result = original_analyze_file(file_path, *args, **kwargs)
                
                # 从分析结果中提取知识
                if result:
                    knowledge = self.knowledge_capture.capture_code_analysis_knowledge(
                        file_path=file_path,
                        analysis_result=str(result),
                        confidence=0.85
                    )
                    self.knowledge_capture.store_knowledge_to_neo4j(knowledge)
                
                return result
            
            analyzer.analyze_file = enhanced_analyze_file
            
        except ImportError:
            print("fine_grained_analyzer未找到，跳过集成")
    
    def _integrate_with_git_integration(self):
        """与Git集成分析器集成"""
        # 可以在Git提交分析时自动提取开发决策知识
        pass
    
    def _integrate_with_realtime_updater(self):
        """与实时更新器集成"""
        # 可以在文件变更时自动触发知识更新
        pass

# 使用示例和接口函数
def create_claude_knowledge_session() -> DevelopmentKnowledgeCapture:
    """为Claude创建知识捕获会话"""
    return DevelopmentKnowledgeCapture()

def capture_claude_response_knowledge(knowledge_capture: DevelopmentKnowledgeCapture, 
                                    user_message: str, claude_response: str,
                                    context: Dict[str, Any] = None) -> int:
    """捕获Claude响应中的知识"""
    knowledge_items = knowledge_capture.capture_dialogue_knowledge(
        user_message, claude_response, context
    )
    return knowledge_capture.batch_store_knowledge(knowledge_items)

def capture_code_analysis_session(knowledge_capture: DevelopmentKnowledgeCapture,
                                 file_path: str, analysis_content: str) -> bool:
    """捕获代码分析会话知识"""
    knowledge = knowledge_capture.capture_code_analysis_knowledge(
        file_path, analysis_content
    )
    return knowledge_capture.store_knowledge_to_neo4j(knowledge)

def capture_technical_decision(knowledge_capture: DevelopmentKnowledgeCapture,
                              decision_title: str, decision_content: str,
                              alternatives: List[str] = None, reasoning: str = "") -> bool:
    """捕获技术决策知识"""
    knowledge = knowledge_capture.capture_decision_knowledge(
        decision_title, decision_content, alternatives, reasoning
    )
    return knowledge_capture.store_knowledge_to_neo4j(knowledge)

def get_development_knowledge_summary(knowledge_capture: DevelopmentKnowledgeCapture) -> Dict[str, Any]:
    """获取开发知识汇总"""
    session_knowledge = knowledge_capture.get_session_knowledge()
    
    # 按类型统计
    type_counts = {}
    for item in session_knowledge:
        knowledge_type = item['knowledge_type']
        type_counts[knowledge_type] = type_counts.get(knowledge_type, 0) + 1
    
    return {
        "session_id": knowledge_capture.current_session_id,
        "total_knowledge_items": len(session_knowledge),
        "knowledge_by_type": type_counts,
        "latest_items": session_knowledge[:5]  # 最新5个知识项
    }

if __name__ == "__main__":
    # 演示用法
    print("🧠 Claude开发知识自动填充工具演示")
    
    # 创建知识捕获会话
    knowledge_capture = create_claude_knowledge_session()
    
    # 模拟捕获开发对话知识
    user_msg = "请分析L_SERVICE模块的架构设计"
    claude_response = "L_SERVICE模块采用了分层架构设计，主要职责是处理业务逻辑。该模块的设计原则是单一职责，每个服务类只处理特定的业务领域。"
    
    captured_count = capture_claude_response_knowledge(
        knowledge_capture, user_msg, claude_response,
        {"module": "L_SERVICE", "analysis_type": "architecture"}
    )
    print(f"✅ 捕获对话知识 {captured_count} 个")
    
    # 捕获代码分析知识
    success = capture_code_analysis_session(
        knowledge_capture,
        "L_SERVICE/core/business_service.py",
        "此类实现了核心业务逻辑，使用了工厂模式和依赖注入。主要方法包括process_order()和validate_data()。"
    )
    print(f"✅ 代码分析知识捕获: {'成功' if success else '失败'}")
    
    # 捕获技术决策
    success = capture_technical_decision(
        knowledge_capture,
        "选择FastAPI作为Web框架",
        "选择FastAPI是因为其异步支持和自动API文档生成功能",
        ["Django", "Flask", "Tornado"],
        "FastAPI在性能和开发效率上都有优势"
    )
    print(f"✅ 技术决策知识捕获: {'成功' if success else '失败'}")
    
    # 获取知识汇总
    summary = get_development_knowledge_summary(knowledge_capture)
    print(f"📊 知识汇总: {json.dumps(summary, indent=2, ensure_ascii=False)}")
    
    knowledge_capture.close()