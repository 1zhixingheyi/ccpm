"""
Neo4j策略知识图谱模型

基于开源策略库构建的知识图谱，支持策略关系分析和智能推荐
"""

from py2neo import Graph, Node, Relationship
from typing import Dict, List, Optional, Any
import asyncio
from dataclasses import dataclass
from enum import Enum

@dataclass
class Neo4jConfig:
    """Neo4j连接配置"""
    uri: str = "bolt://localhost:7687"
    user: str = "neo4j" 
    password: str = "liuyan860721"
    database: str = "lianghuacelue"

class StrategyType(Enum):
    """策略类型枚举"""
    TECHNICAL = "技术指标策略"
    MOMENTUM = "动量策略"
    MEAN_REVERSION = "均值回归策略"
    ARBITRAGE = "套利策略"
    MACHINE_LEARNING = "机器学习策略"
    CZSC = "CZSC缠论策略"

class RelationType(Enum):
    """关系类型枚举"""
    USES = "使用"           # 策略使用指标
    AFFECTS = "影响"        # 策略影响市场
    CORRELATES = "相关"     # 策略相关性
    OPTIMIZES = "优化"      # 策略优化参数
    CONFLICTS = "冲突"      # 策略冲突
    DERIVES_FROM = "派生于"  # 策略派生关系

class StrategyKnowledgeGraph:
    """策略知识图谱管理器"""
    
    def __init__(self, config: Neo4jConfig = None):
        self.config = config or Neo4jConfig()
        self.graph = None
        
    async def connect(self):
        """连接Neo4j数据库"""
        try:
            self.graph = Graph(
                self.config.uri,
                auth=(self.config.user, self.config.password),
                name=self.config.database
            )
            # 验证连接
            self.graph.run("RETURN 1 as test")
            print(f"✅ Neo4j连接成功: {self.config.uri}")
        except Exception as e:
            print(f"❌ Neo4j连接失败: {e}")
            raise
            
    def create_strategy_node(self, strategy_data: Dict[str, Any]) -> Node:
        """创建策略节点"""
        # Neo4j只支持基本数据类型，将字典转为JSON字符串
        import json
        
        performance_json = json.dumps(strategy_data.get("performance", {}))
        parameters_json = json.dumps(strategy_data.get("parameters", {}))
        
        strategy = Node(
            "Strategy",
            name=strategy_data["name"],
            type=strategy_data["type"],
            description=strategy_data.get("description", ""),
            author=strategy_data.get("author", "Unknown"),
            created_date=strategy_data.get("created_date", ""),
            performance_metrics=performance_json,
            parameters=parameters_json
        )
        self.graph.create(strategy)
        return strategy
        
    def create_indicator_node(self, indicator_data: Dict[str, Any]) -> Node:
        """创建技术指标节点"""
        indicator = Node(
            "Indicator", 
            name=indicator_data["name"],
            category=indicator_data.get("category", ""),
            formula=indicator_data.get("formula", ""),
            period=indicator_data.get("period", 0),
            description=indicator_data.get("description", "")
        )
        self.graph.create(indicator)
        return indicator
        
    def create_market_node(self, market_data: Dict[str, Any]) -> Node:
        """创建市场环境节点"""
        market = Node(
            "Market",
            name=market_data["name"],
            type=market_data.get("type", ""),  # 牛市/熊市/震荡市
            volatility=market_data.get("volatility", ""),
            trend=market_data.get("trend", ""),
            characteristics=market_data.get("characteristics", [])
        )
        self.graph.create(market)
        return market
        
    def create_performance_node(self, performance_data: Dict[str, Any]) -> Node:
        """创建绩效节点"""
        performance = Node(
            "Performance",
            strategy_name=performance_data["strategy_name"],
            return_rate=performance_data.get("return_rate", 0.0),
            sharpe_ratio=performance_data.get("sharpe_ratio", 0.0),
            max_drawdown=performance_data.get("max_drawdown", 0.0),
            win_rate=performance_data.get("win_rate", 0.0),
            period=performance_data.get("period", ""),
            market_condition=performance_data.get("market_condition", "")
        )
        self.graph.create(performance)
        return performance
        
    def create_relationship(self, start_node: Node, end_node: Node, 
                          rel_type: RelationType, properties: Dict = None) -> Relationship:
        """创建节点关系"""
        properties = properties or {}
        relationship = Relationship(start_node, rel_type.value, end_node, **properties)
        self.graph.create(relationship)
        return relationship
        
    async def import_je_suis_tm_strategies(self):
        """导入je-suis-tm策略库数据"""
        
        # 经典技术指标策略
        strategies = [
            {
                "name": "MACD策略",
                "type": StrategyType.TECHNICAL.value,
                "description": "基于MACD指标的趋势跟踪策略",
                "author": "je-suis-tm",
                "parameters": {"fast_period": 12, "slow_period": 26, "signal_period": 9}
            },
            {
                "name": "RSI均值回归策略", 
                "type": StrategyType.MEAN_REVERSION.value,
                "description": "基于RSI超买超卖的均值回归策略",
                "author": "je-suis-tm",
                "parameters": {"period": 14, "overbought": 70, "oversold": 30}
            },
            {
                "name": "布林带突破策略",
                "type": StrategyType.TECHNICAL.value, 
                "description": "基于布林带上下轨突破的交易策略",
                "author": "je-suis-tm",
                "parameters": {"period": 20, "std_dev": 2}
            },
            {
                "name": "配对交易策略",
                "type": StrategyType.ARBITRAGE.value,
                "description": "基于协整关系的配对交易套利策略", 
                "author": "je-suis-tm",
                "parameters": {"window": 252, "threshold": 2.0}
            }
        ]
        
        # 技术指标
        indicators = [
            {"name": "MACD", "category": "趋势指标", "formula": "EMA12 - EMA26"},
            {"name": "RSI", "category": "震荡指标", "formula": "100 - 100/(1 + RS)"},
            {"name": "布林带", "category": "波动指标", "formula": "SMA ± 2*STD"},
            {"name": "EMA", "category": "趋势指标", "formula": "指数移动平均"}
        ]
        
        # 市场环境
        markets = [
            {"name": "牛市", "type": "上升趋势", "volatility": "低", "trend": "上升"},
            {"name": "熊市", "type": "下降趋势", "volatility": "高", "trend": "下降"}, 
            {"name": "震荡市", "type": "横盘整理", "volatility": "中", "trend": "无明显趋势"}
        ]
        
        # 创建节点
        strategy_nodes = {}
        for strategy in strategies:
            node = self.create_strategy_node(strategy)
            strategy_nodes[strategy["name"]] = node
            
        indicator_nodes = {}
        for indicator in indicators:
            node = self.create_indicator_node(indicator)
            indicator_nodes[indicator["name"]] = node
            
        market_nodes = {}
        for market in markets:
            node = self.create_market_node(market)
            market_nodes[market["name"]] = node
            
        # 创建关系
        # MACD策略使用MACD和EMA指标
        self.create_relationship(
            strategy_nodes["MACD策略"], 
            indicator_nodes["MACD"],
            RelationType.USES,
            {"strength": 1.0, "importance": "核心指标"}
        )
        
        self.create_relationship(
            strategy_nodes["MACD策略"],
            indicator_nodes["EMA"], 
            RelationType.USES,
            {"strength": 0.8, "importance": "辅助指标"}
        )
        
        # RSI策略使用RSI指标
        self.create_relationship(
            strategy_nodes["RSI均值回归策略"],
            indicator_nodes["RSI"],
            RelationType.USES,
            {"strength": 1.0, "importance": "核心指标"}
        )
        
        # 布林带策略使用布林带指标
        self.create_relationship(
            strategy_nodes["布林带突破策略"],
            indicator_nodes["布林带"],
            RelationType.USES,
            {"strength": 1.0, "importance": "核心指标"}
        )
        
        # 策略与市场环境关系
        # MACD在牛市表现好
        self.create_relationship(
            strategy_nodes["MACD策略"],
            market_nodes["牛市"],
            RelationType.AFFECTS,
            {"performance": "优秀", "适用性": "高"}
        )
        
        # RSI在震荡市表现好
        self.create_relationship(
            strategy_nodes["RSI均值回归策略"],
            market_nodes["震荡市"], 
            RelationType.AFFECTS,
            {"performance": "优秀", "适用性": "高"}
        )
        
        print(f"✅ 成功导入{len(strategies)}个策略, {len(indicators)}个指标, {len(markets)}个市场环境")
        
    def query_strategy_relationships(self, strategy_name: str) -> Dict:
        """查询策略关系网络"""
        query = """
        MATCH (s:Strategy {name: $strategy_name})
        OPTIONAL MATCH (s)-[r1]-(i:Indicator)
        OPTIONAL MATCH (s)-[r2]-(m:Market)
        OPTIONAL MATCH (s)-[r3]-(p:Performance)
        RETURN s, collect(DISTINCT {type: 'indicator', node: i, rel: r1}) as indicators,
               collect(DISTINCT {type: 'market', node: m, rel: r2}) as markets,
               collect(DISTINCT {type: 'performance', node: p, rel: r3}) as performance
        """
        result = self.graph.run(query, strategy_name=strategy_name).data()
        return result[0] if result else {}
        
    def find_similar_strategies(self, strategy_name: str, limit: int = 5) -> List[Dict]:
        """查找相似策略"""
        query = """
        MATCH (s1:Strategy {name: $strategy_name})-[:使用]->(i:Indicator)<-[:使用]-(s2:Strategy)
        WHERE s1 <> s2
        WITH s2, count(i) as common_indicators
        ORDER BY common_indicators DESC
        LIMIT $limit
        RETURN s2.name as strategy_name, s2.type as strategy_type, 
               common_indicators, s2.description as description
        """
        result = self.graph.run(query, strategy_name=strategy_name, limit=limit).data()
        return result
        
    def get_strategy_performance_by_market(self, market_type: str) -> List[Dict]:
        """根据市场环境查询最佳策略"""
        query = """
        MATCH (s:Strategy)-[r:影响]->(m:Market {name: $market_type})
        WHERE r.performance = '优秀'
        RETURN s.name as strategy_name, s.type as strategy_type,
               r.适用性 as applicability, s.description as description
        ORDER BY r.适用性 DESC
        """
        result = self.graph.run(query, market_type=market_type).data()
        return result

    async def setup_constraints_and_indexes(self):
        """设置约束和索引"""
        constraints = [
            "CREATE CONSTRAINT strategy_name_unique IF NOT EXISTS FOR (s:Strategy) REQUIRE s.name IS UNIQUE",
            "CREATE CONSTRAINT indicator_name_unique IF NOT EXISTS FOR (i:Indicator) REQUIRE i.name IS UNIQUE", 
            "CREATE CONSTRAINT market_name_unique IF NOT EXISTS FOR (m:Market) REQUIRE m.name IS UNIQUE"
        ]
        
        indexes = [
            "CREATE INDEX strategy_type_index IF NOT EXISTS FOR (s:Strategy) ON (s.type)",
            "CREATE INDEX indicator_category_index IF NOT EXISTS FOR (i:Indicator) ON (i.category)",
            "CREATE INDEX market_type_index IF NOT EXISTS FOR (m:Market) ON (m.type)"
        ]
        
        for constraint in constraints:
            try:
                self.graph.run(constraint)
                print(f"✅ 约束创建成功: {constraint.split('FOR')[1].split('REQUIRE')[0].strip()}")
            except Exception as e:
                print(f"⚠️ 约束已存在或创建失败: {e}")
                
        for index in indexes:
            try:
                self.graph.run(index)
                print(f"✅ 索引创建成功: {index.split('ON')[1].strip()}")
            except Exception as e:
                print(f"⚠️ 索引已存在或创建失败: {e}")

class StrategyGraphManager:
    """策略图谱管理器 - Claude使用接口"""
    
    def __init__(self):
        self.kg = StrategyKnowledgeGraph()
        
    async def initialize(self):
        """初始化知识图谱"""
        await self.kg.connect()
        await self.kg.setup_constraints_and_indexes()
        await self.kg.import_je_suis_tm_strategies()
        
    def get_strategy_info(self, strategy_name: str) -> str:
        """获取策略完整信息 - Claude友好格式"""
        import json
        relationships = self.kg.query_strategy_relationships(strategy_name)
        if not relationships:
            return f"❌ 未找到策略: {strategy_name}"
            
        strategy = relationships.get('s', {})
        indicators = relationships.get('indicators', [])
        markets = relationships.get('markets', [])
        
        info = f"""
🧠 **策略**: {strategy.get('name', 'Unknown')}
📊 **类型**: {strategy.get('type', 'Unknown')}  
📝 **描述**: {strategy.get('description', 'No description')}

🔧 **使用指标**:
{chr(10).join([f"  - {ind['node']['name']}: {ind['node']['category']}" for ind in indicators if ind['node']])}

🌍 **适用市场**:
{chr(10).join([f"  - {mkt['node']['name']}: {mkt['rel'].get('performance', 'Unknown')}" for mkt in markets if mkt['node']])}

🎯 **参数配置**:
{chr(10).join([f"  - {k}: {v}" for k, v in (json.loads(strategy.get('parameters', '{}')) if isinstance(strategy.get('parameters'), str) else strategy.get('parameters', {})).items()])}
        """
        return info.strip()
        
    def recommend_strategies(self, market_condition: str) -> str:
        """根据市场条件推荐策略"""
        strategies = self.kg.get_strategy_performance_by_market(market_condition)
        if not strategies:
            return f"❌ 未找到适合{market_condition}的策略"
            
        recommendations = f"🎯 **{market_condition}推荐策略**:\n\n"
        for i, strategy in enumerate(strategies, 1):
            recommendations += f"{i}. **{strategy['strategy_name']}** ({strategy['strategy_type']})\n"
            recommendations += f"   📝 {strategy['description']}\n"
            recommendations += f"   🎯 适用性: {strategy['applicability']}\n\n"
            
        return recommendations
        
    def find_strategy_alternatives(self, strategy_name: str) -> str:
        """寻找策略替代方案"""
        similar = self.kg.find_similar_strategies(strategy_name)
        if not similar:
            return f"❌ 未找到与{strategy_name}相似的策略"
            
        alternatives = f"🔄 **{strategy_name}的替代策略**:\n\n"
        for i, strategy in enumerate(similar, 1):
            alternatives += f"{i}. **{strategy['strategy_name']}** ({strategy['strategy_type']})\n"
            alternatives += f"   🔗 共同指标数: {strategy['common_indicators']}\n"
            alternatives += f"   📝 {strategy['description']}\n\n"
            
        return alternatives

# Claude使用示例
async def claude_strategy_demo():
    """Claude使用示例"""
    manager = StrategyGraphManager()
    await manager.initialize()
    
    # 查询MACD策略信息
    macd_info = manager.get_strategy_info("MACD策略")
    print(macd_info)
    
    # 获取牛市推荐策略
    bull_market_strategies = manager.recommend_strategies("上升趋势")
    print(bull_market_strategies)
    
    # 查找RSI策略的替代方案
    rsi_alternatives = manager.find_strategy_alternatives("RSI均值回归策略")
    print(rsi_alternatives)

if __name__ == "__main__":
    asyncio.run(claude_strategy_demo())