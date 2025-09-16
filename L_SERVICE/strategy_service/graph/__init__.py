"""
策略知识图谱模块

集成Neo4j的策略关系分析和智能推荐系统
"""

from L_SERVICE.strategy_service.graph.neo4j_strategy_model import (
    StrategyKnowledgeGraph,
    StrategyGraphManager,
    StrategyType,
    RelationType,
    Neo4jConfig
)

from L_SERVICE.strategy_service.graph.claude_strategy_interface import (
    ClaudeStrategyInterface,
    claude_strategy_query,
    claude_strategy_status,
    sync_claude_strategy_query,
    sync_claude_strategy_status
)

__all__ = [
    # 核心模型
    "StrategyKnowledgeGraph",
    "StrategyGraphManager", 
    "StrategyType",
    "RelationType",
    "Neo4jConfig",
    
    # Claude接口
    "ClaudeStrategyInterface",
    "claude_strategy_query",
    "claude_strategy_status", 
    "sync_claude_strategy_query",
    "sync_claude_strategy_status"
]

__version__ = "1.0.0"
__author__ = "Claude-Strategy-Graph"
__description__ = "基于Neo4j的策略知识图谱系统，专为Claude AI优化"