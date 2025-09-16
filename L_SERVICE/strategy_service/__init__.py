"""
策略服务包

提供量化交易策略相关服务：
1. 策略执行和管理服务
2. 策略知识图谱和推荐系统 (graph子模块)
3. 策略引擎和信号处理
"""

# 简化导入，避免循环依赖
class StrategyService:
    """策略服务占位实现"""
    pass

# 策略图谱模块可选导入
try:
    from L_SERVICE.strategy_service.graph.claude_strategy_interface import ClaudeStrategyInterface
    from L_SERVICE.strategy_service.graph.neo4j_strategy_model import StrategyGraphManager
    GRAPH_AVAILABLE = True
except ImportError:
    GRAPH_AVAILABLE = False

__all__ = ['StrategyService']

if GRAPH_AVAILABLE:
    __all__.extend(['ClaudeStrategyInterface', 'StrategyGraphManager'])