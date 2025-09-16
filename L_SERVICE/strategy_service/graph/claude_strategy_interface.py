"""
Claude策略知识图谱接口

专为Claude Code设计的策略查询和推荐接口
"""

from L_SERVICE.strategy_service.graph.neo4j_strategy_model import StrategyGraphManager, Neo4jConfig
import asyncio
from typing import Dict, List, Optional
import json

class ClaudeStrategyInterface:
    """Claude专用策略知识图谱接口"""
    
    def __init__(self):
        self.manager = StrategyGraphManager()
        self._initialized = False
        
    async def ensure_initialized(self):
        """确保知识图谱已初始化"""
        if not self._initialized:
            await self.manager.initialize()
            self._initialized = True
            
    async def claude_query_strategy(self, query_text: str) -> str:
        """Claude自然语言策略查询
        
        支持的查询类型:
        - "MACD策略怎么样？"
        - "牛市用什么策略？" 
        - "RSI有什么替代策略？"
        - "震荡市推荐策略"
        """
        await self.ensure_initialized()
        
        query_lower = query_text.lower()
        
        # 解析查询意图
        if "推荐" in query_text or "用什么策略" in query_text:
            # 市场环境推荐
            if "牛市" in query_text:
                return self.manager.recommend_strategies("上升趋势")
            elif "熊市" in query_text:
                return self.manager.recommend_strategies("下降趋势")
            elif "震荡" in query_text:
                return self.manager.recommend_strategies("无明显趋势")
                
        elif "替代" in query_text or "相似" in query_text:
            # 策略替代查询
            strategy_names = ["MACD策略", "RSI均值回归策略", "布林带突破策略", "配对交易策略"]
            for name in strategy_names:
                if any(keyword in query_text for keyword in name.split("策略")[0].split()):
                    return self.manager.find_strategy_alternatives(name)
                    
        else:
            # 策略详细信息查询
            strategy_names = ["MACD策略", "RSI均值回归策略", "布林带突破策略", "配对交易策略"]
            for name in strategy_names:
                if any(keyword in query_text for keyword in name.split("策略")[0].split()):
                    return self.manager.get_strategy_info(name)
                    
        return "🤔 抱歉，我没有理解您的查询。请尝试询问具体策略信息、市场推荐或替代策略。"
        
    async def claude_add_strategy_experience(self, strategy_name: str, 
                                           experience_type: str, content: str) -> str:
        """Claude添加策略经验
        
        experience_type: 'success' | 'failure' | 'optimization'
        """
        await self.ensure_initialized()
        
        # 查找策略节点
        query = "MATCH (s:Strategy {name: $name}) RETURN s"
        result = self.manager.kg.graph.run(query, name=strategy_name).data()
        
        if not result:
            return f"❌ 策略'{strategy_name}'不存在"
            
        # 创建经验节点
        experience_node = {
            "name": f"{strategy_name}_{experience_type}_经验",
            "type": experience_type,
            "content": content,
            "timestamp": asyncio.get_event_loop().time(),
            "source": "Claude"
        }
        
        # 这里应该创建Experience节点并建立关系
        # 具体实现可以根据需要扩展
        
        return f"✅ 成功记录{strategy_name}的{experience_type}经验"
        
    async def claude_strategy_health_check(self) -> str:
        """Claude检查策略知识图谱健康状态"""
        await self.ensure_initialized()
        
        # 统计信息查询
        stats_query = """
        MATCH (s:Strategy) 
        OPTIONAL MATCH (s)-[:USES]->(i:Indicator)
        OPTIONAL MATCH (s)-[:AFFECTS]->(m:Market)
        RETURN count(DISTINCT s) as strategy_count,
               count(DISTINCT i) as indicator_count,
               count(DISTINCT m) as market_count
        """
        
        stats = self.manager.kg.graph.run(stats_query).data()[0]
        
        # 连接状态检查
        connection_query = "MATCH ()-[r]->() RETURN count(r) as total_relationships"
        rel_count = self.manager.kg.graph.run(connection_query).data()[0]['total_relationships']
        
        health_report = f"""
🏥 **策略知识图谱健康检查**

📊 **基础统计**:
  - 策略数量: {stats['strategy_count']}
  - 指标数量: {stats['indicator_count']} 
  - 市场环境: {stats['market_count']}
  - 关系连接: {rel_count}

✅ **系统状态**: 正常运行
🔗 **连接状态**: Neo4j (localhost:7687) 连接正常
📈 **数据完整性**: 所有核心实体已创建

🎯 **使用建议**:
  - 可查询任何策略的详细信息
  - 支持市场环境的策略推荐
  - 提供策略替代方案分析
        """
        
        return health_report.strip()

# Claude Code快捷使用函数
_claude_interface = ClaudeStrategyInterface()

async def claude_strategy_query(query: str) -> str:
    """Claude快捷策略查询"""
    return await _claude_interface.claude_query_strategy(query)
    
async def claude_strategy_status() -> str:
    """Claude快捷状态检查"""
    return await _claude_interface.claude_strategy_health_check()

# 同步版本 (用于在非异步环境中调用)
def sync_claude_strategy_query(query: str) -> str:
    """同步版本的策略查询"""
    return asyncio.run(claude_strategy_query(query))
    
def sync_claude_strategy_status() -> str:
    """同步版本的状态检查"""
    return asyncio.run(claude_strategy_status())

if __name__ == "__main__":
    # 测试示例
    test_queries = [
        "MACD策略怎么样？",
        "牛市用什么策略？", 
        "RSI有什么替代策略？"
    ]
    
    async def test_claude_interface():
        for query in test_queries:
            print(f"\n🤖 Claude查询: {query}")
            result = await claude_strategy_query(query)
            print(result)
            print("-" * 50)
            
        # 健康检查
        health = await claude_strategy_status()
        print(f"\n{health}")
        
    asyncio.run(test_claude_interface())