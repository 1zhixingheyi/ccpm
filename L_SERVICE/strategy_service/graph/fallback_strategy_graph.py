"""
文件系统策略知识图谱

Neo4j连接问题的JSON文件系统替代方案
"""

import json
import os
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from pathlib import Path
import asyncio
from datetime import datetime

@dataclass
class StrategyNode:
    """策略节点"""
    name: str
    type: str
    description: str = ""
    author: str = "Unknown"
    parameters: Dict[str, Any] = None
    performance: Dict[str, float] = None
    
    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}
        if self.performance is None:
            self.performance = {}

@dataclass
class IndicatorNode:
    """指标节点"""
    name: str
    category: str = ""
    formula: str = ""
    period: int = 0
    description: str = ""

@dataclass  
class MarketNode:
    """市场环境节点"""
    name: str
    type: str = ""
    volatility: str = ""
    trend: str = ""
    characteristics: List[str] = None
    
    def __post_init__(self):
        if self.characteristics is None:
            self.characteristics = []

@dataclass
class RelationshipEdge:
    """关系边"""
    source: str
    target: str
    relation_type: str
    properties: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.properties is None:
            self.properties = {}

class FileSystemStrategyGraph:
    """基于文件系统的策略知识图谱"""
    
    def __init__(self, data_dir: str = "strategy_graph_data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        # 数据文件路径
        self.strategies_file = self.data_dir / "strategies.json"
        self.indicators_file = self.data_dir / "indicators.json"
        self.markets_file = self.data_dir / "markets.json"
        self.relationships_file = self.data_dir / "relationships.json"
        
        # 内存缓存
        self.strategies: Dict[str, StrategyNode] = {}
        self.indicators: Dict[str, IndicatorNode] = {}
        self.markets: Dict[str, MarketNode] = {}
        self.relationships: List[RelationshipEdge] = []
        
    async def initialize(self):
        """初始化文件系统图谱"""
        print("📁 初始化文件系统策略知识图谱...")
        
        # 加载现有数据
        await self._load_data()
        
        # 如果没有数据，初始化基础数据
        if not self.strategies:
            await self._initialize_base_data()
            await self._save_data()
            
        print(f"✅ 文件系统图谱初始化完成:")
        print(f"   - 策略: {len(self.strategies)}个")
        print(f"   - 指标: {len(self.indicators)}个")  
        print(f"   - 市场: {len(self.markets)}个")
        print(f"   - 关系: {len(self.relationships)}个")
        
    async def _load_data(self):
        """从文件加载数据"""
        try:
            if self.strategies_file.exists():
                with open(self.strategies_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.strategies = {name: StrategyNode(**info) for name, info in data.items()}
                    
            if self.indicators_file.exists():
                with open(self.indicators_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.indicators = {name: IndicatorNode(**info) for name, info in data.items()}
                    
            if self.markets_file.exists():
                with open(self.markets_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.markets = {name: MarketNode(**info) for name, info in data.items()}
                    
            if self.relationships_file.exists():
                with open(self.relationships_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.relationships = [RelationshipEdge(**rel) for rel in data]
                    
        except Exception as e:
            print(f"⚠️ 数据加载出现问题: {e}")
            
    async def _save_data(self):
        """保存数据到文件"""
        try:
            # 保存策略
            with open(self.strategies_file, 'w', encoding='utf-8') as f:
                data = {name: asdict(strategy) for name, strategy in self.strategies.items()}
                json.dump(data, f, ensure_ascii=False, indent=2)
                
            # 保存指标
            with open(self.indicators_file, 'w', encoding='utf-8') as f:
                data = {name: asdict(indicator) for name, indicator in self.indicators.items()}
                json.dump(data, f, ensure_ascii=False, indent=2)
                
            # 保存市场
            with open(self.markets_file, 'w', encoding='utf-8') as f:
                data = {name: asdict(market) for name, market in self.markets.items()}
                json.dump(data, f, ensure_ascii=False, indent=2)
                
            # 保存关系
            with open(self.relationships_file, 'w', encoding='utf-8') as f:
                data = [asdict(rel) for rel in self.relationships]
                json.dump(data, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            print(f"⚠️ 数据保存出现问题: {e}")
            
    async def _initialize_base_data(self):
        """初始化基础策略数据"""
        # je-suis-tm经典策略
        strategies = [
            StrategyNode(
                name="MACD策略",
                type="技术指标策略",
                description="基于MACD指标的趋势跟踪策略，通过MACD线与信号线交叉判断买卖点",
                author="je-suis-tm",
                parameters={
                    "fast_period": 12,
                    "slow_period": 26, 
                    "signal_period": 9,
                    "threshold": 0.0
                },
                performance={
                    "annual_return": 0.15,
                    "sharpe_ratio": 1.2,
                    "max_drawdown": -0.08
                }
            ),
            StrategyNode(
                name="RSI均值回归策略",
                type="均值回归策略", 
                description="基于RSI超买超卖的均值回归策略，在极值区域进行反向操作",
                author="je-suis-tm",
                parameters={
                    "period": 14,
                    "overbought": 70,
                    "oversold": 30
                },
                performance={
                    "annual_return": 0.12,
                    "sharpe_ratio": 1.1,
                    "max_drawdown": -0.06
                }
            ),
            StrategyNode(
                name="布林带突破策略",
                type="技术指标策略",
                description="基于布林带上下轨突破的交易策略，突破上轨买入，跌破下轨卖出",
                author="je-suis-tm",
                parameters={
                    "period": 20,
                    "std_dev": 2.0
                },
                performance={
                    "annual_return": 0.18,
                    "sharpe_ratio": 1.3,
                    "max_drawdown": -0.12
                }
            ),
            StrategyNode(
                name="配对交易策略",
                type="套利策略",
                description="基于协整关系的配对交易套利策略，利用股票间价差回归获利",
                author="je-suis-tm", 
                parameters={
                    "window": 252,
                    "threshold": 2.0,
                    "lookback": 60
                },
                performance={
                    "annual_return": 0.10,
                    "sharpe_ratio": 1.5,
                    "max_drawdown": -0.04
                }
            )
        ]
        
        # 技术指标
        indicators = [
            IndicatorNode(
                name="MACD",
                category="趋势指标",
                formula="DIF = EMA12 - EMA26; DEA = EMA9(DIF); MACD = 2*(DIF-DEA)",
                period=26,
                description="移动平均收敛分离指标，用于判断趋势变化"
            ),
            IndicatorNode(
                name="RSI", 
                category="震荡指标",
                formula="RSI = 100 - 100/(1 + RS), RS = 平均上涨/平均下跌",
                period=14,
                description="相对强弱指标，用于判断超买超卖"
            ),
            IndicatorNode(
                name="布林带",
                category="波动指标", 
                formula="中轨=SMA(n); 上轨=SMA(n)+2*STD(n); 下轨=SMA(n)-2*STD(n)",
                period=20,
                description="布林带指标，用于判断价格波动区间"
            ),
            IndicatorNode(
                name="EMA",
                category="趋势指标",
                formula="EMA(n) = α*价格 + (1-α)*EMA(n-1), α=2/(n+1)",
                description="指数移动平均线，对近期价格敏感"
            )
        ]
        
        # 市场环境
        markets = [
            MarketNode(
                name="牛市",
                type="上升趋势",
                volatility="低到中",
                trend="持续上涨",
                characteristics=["成交量放大", "情绪乐观", "估值扩张"]
            ),
            MarketNode(
                name="熊市",
                type="下降趋势", 
                volatility="高",
                trend="持续下跌",
                characteristics=["恐慌情绪", "流动性紧缩", "估值收缩"]
            ),
            MarketNode(
                name="震荡市",
                type="无明显趋势",
                volatility="中",
                trend="横盘整理", 
                characteristics=["区间震荡", "成交量萎缩", "方向不明"]
            )
        ]
        
        # 添加到内存
        for strategy in strategies:
            self.strategies[strategy.name] = strategy
            
        for indicator in indicators:
            self.indicators[indicator.name] = indicator
            
        for market in markets:
            self.markets[market.name] = market
            
        # 建立关系
        relationships = [
            # 策略使用指标关系
            RelationshipEdge("MACD策略", "MACD", "USES", {"strength": 1.0, "importance": "核心指标"}),
            RelationshipEdge("MACD策略", "EMA", "USES", {"strength": 0.8, "importance": "辅助指标"}),
            RelationshipEdge("RSI均值回归策略", "RSI", "USES", {"strength": 1.0, "importance": "核心指标"}),
            RelationshipEdge("布林带突破策略", "布林带", "USES", {"strength": 1.0, "importance": "核心指标"}),
            
            # 策略适用市场关系
            RelationshipEdge("MACD策略", "牛市", "PERFORMS_WELL", {"performance": "优秀", "win_rate": 0.72}),
            RelationshipEdge("RSI均值回归策略", "震荡市", "PERFORMS_WELL", {"performance": "优秀", "win_rate": 0.68}),
            RelationshipEdge("布林带突破策略", "牛市", "PERFORMS_WELL", {"performance": "良好", "win_rate": 0.65}),
            RelationshipEdge("配对交易策略", "震荡市", "PERFORMS_WELL", {"performance": "优秀", "win_rate": 0.75}),
            
            # 策略相关性
            RelationshipEdge("MACD策略", "布林带突破策略", "CORRELATES", {"correlation": 0.6, "type": "趋势策略"}),
            RelationshipEdge("RSI均值回归策略", "配对交易策略", "CORRELATES", {"correlation": 0.4, "type": "均值回归"}),
        ]
        
        self.relationships = relationships
        
    def query_strategy_info(self, strategy_name: str) -> Optional[Dict[str, Any]]:
        """查询策略完整信息"""
        if strategy_name not in self.strategies:
            return None
            
        strategy = self.strategies[strategy_name]
        
        # 查找相关指标
        related_indicators = []
        for rel in self.relationships:
            if rel.source == strategy_name and rel.relation_type == "USES":
                if rel.target in self.indicators:
                    indicator = self.indicators[rel.target]
                    related_indicators.append({
                        "indicator": asdict(indicator),
                        "relationship": asdict(rel)
                    })
                    
        # 查找适用市场
        suitable_markets = []
        for rel in self.relationships:
            if rel.source == strategy_name and rel.relation_type == "PERFORMS_WELL":
                if rel.target in self.markets:
                    market = self.markets[rel.target]
                    suitable_markets.append({
                        "market": asdict(market),
                        "relationship": asdict(rel)
                    })
                    
        return {
            "strategy": asdict(strategy),
            "indicators": related_indicators,
            "markets": suitable_markets
        }
        
    def find_strategies_by_market(self, market_name: str) -> List[Dict[str, Any]]:
        """根据市场环境查找适合的策略"""
        suitable_strategies = []
        
        for rel in self.relationships:
            if rel.target == market_name and rel.relation_type == "PERFORMS_WELL":
                if rel.source in self.strategies:
                    strategy = self.strategies[rel.source]
                    suitable_strategies.append({
                        "strategy": asdict(strategy),
                        "relationship": asdict(rel)
                    })
                    
        # 按表现排序
        suitable_strategies.sort(
            key=lambda x: x["relationship"]["properties"].get("win_rate", 0), 
            reverse=True
        )
        
        return suitable_strategies
        
    def find_similar_strategies(self, strategy_name: str) -> List[Dict[str, Any]]:
        """查找相似策略"""
        if strategy_name not in self.strategies:
            return []
            
        target_strategy = self.strategies[strategy_name]
        
        # 查找使用相同指标的策略
        target_indicators = set()
        for rel in self.relationships:
            if rel.source == strategy_name and rel.relation_type == "USES":
                target_indicators.add(rel.target)
                
        similar_strategies = []
        for other_strategy_name, other_strategy in self.strategies.items():
            if other_strategy_name == strategy_name:
                continue
                
            # 计算共同指标数量
            other_indicators = set()
            for rel in self.relationships:
                if rel.source == other_strategy_name and rel.relation_type == "USES":
                    other_indicators.add(rel.target)
                    
            common_indicators = target_indicators & other_indicators
            
            if common_indicators:
                similar_strategies.append({
                    "strategy": asdict(other_strategy),
                    "common_indicators": len(common_indicators),
                    "indicators": list(common_indicators)
                })
                
        # 按共同指标数量排序
        similar_strategies.sort(key=lambda x: x["common_indicators"], reverse=True)
        
        return similar_strategies

class ClaudeFallbackInterface:
    """Claude文件系统图谱接口"""
    
    def __init__(self, data_dir: str = None):
        if data_dir is None:
            data_dir = Path(__file__).parent / "strategy_graph_data"
        self.graph = FileSystemStrategyGraph(data_dir)
        self._initialized = False
        
    async def ensure_initialized(self):
        """确保已初始化"""
        if not self._initialized:
            await self.graph.initialize()
            self._initialized = True
            
    async def claude_query_strategy(self, query_text: str) -> str:
        """Claude策略查询 - 文件系统版本"""
        await self.ensure_initialized()
        
        query_lower = query_text.lower()
        
        # 解析查询意图
        if "推荐" in query_text or "用什么策略" in query_text:
            # 市场推荐
            if "牛市" in query_text:
                strategies = self.graph.find_strategies_by_market("牛市")
                return self._format_market_recommendations("牛市", strategies)
            elif "熊市" in query_text:
                strategies = self.graph.find_strategies_by_market("熊市")
                return self._format_market_recommendations("熊市", strategies)
            elif "震荡" in query_text:
                strategies = self.graph.find_strategies_by_market("震荡市")
                return self._format_market_recommendations("震荡市", strategies)
                
        elif "替代" in query_text or "相似" in query_text:
            # 策略替代查询
            strategy_names = ["MACD策略", "RSI均值回归策略", "布林带突破策略", "配对交易策略"]
            for name in strategy_names:
                if any(keyword in query_text for keyword in name.split("策略")[0].split()):
                    similar = self.graph.find_similar_strategies(name)
                    return self._format_similar_strategies(name, similar)
                    
        else:
            # 策略详细信息查询
            strategy_names = ["MACD策略", "RSI均值回归策略", "布林带突破策略", "配对交易策略"]
            for name in strategy_names:
                if any(keyword in query_text for keyword in name.split("策略")[0].split()):
                    info = self.graph.query_strategy_info(name)
                    return self._format_strategy_info(info) if info else f"❌ 未找到策略: {name}"
                    
        return "🤔 抱歉，我没有理解您的查询。请尝试询问具体策略信息、市场推荐或替代策略。"
        
    def _format_strategy_info(self, info: Dict[str, Any]) -> str:
        """格式化策略信息"""
        strategy = info["strategy"]
        indicators = info["indicators"]
        markets = info["markets"]
        
        result = f"""
🧠 **策略**: {strategy['name']}
📊 **类型**: {strategy['type']}
📝 **描述**: {strategy['description']}
👤 **作者**: {strategy['author']}

🔧 **使用指标**:
{chr(10).join([f"  - {ind['indicator']['name']}: {ind['indicator']['category']} ({ind['relationship']['properties'].get('importance', 'Unknown')})" for ind in indicators])}

🌍 **适用市场**:
{chr(10).join([f"  - {mkt['market']['name']}: {mkt['relationship']['properties'].get('performance', 'Unknown')} (胜率: {mkt['relationship']['properties'].get('win_rate', 0)*100:.0f}%)" for mkt in markets])}

🎯 **参数配置**:
{chr(10).join([f"  - {k}: {v}" for k, v in strategy['parameters'].items()])}

📈 **历史表现**:
{chr(10).join([f"  - {k}: {v*100:.1f}%" if isinstance(v, float) and abs(v) < 1 else f"  - {k}: {v}" for k, v in strategy['performance'].items()])}
        """
        return result.strip()
        
    def _format_market_recommendations(self, market_name: str, strategies: List[Dict]) -> str:
        """格式化市场推荐"""
        if not strategies:
            return f"❌ 未找到适合{market_name}的策略"
            
        result = f"🎯 **{market_name}推荐策略**:\n\n"
        for i, item in enumerate(strategies, 1):
            strategy = item["strategy"]
            rel = item["relationship"]
            result += f"{i}. **{strategy['name']}** ({strategy['type']})\n"
            result += f"   📝 {strategy['description']}\n"
            result += f"   🎯 表现: {rel['properties'].get('performance', 'Unknown')}"
            result += f" (胜率: {rel['properties'].get('win_rate', 0)*100:.0f}%)\n\n"
            
        return result
        
    def _format_similar_strategies(self, strategy_name: str, similar: List[Dict]) -> str:
        """格式化相似策略"""
        if not similar:
            return f"❌ 未找到与{strategy_name}相似的策略"
            
        result = f"🔄 **{strategy_name}的替代策略**:\n\n"
        for i, item in enumerate(similar, 1):
            strategy = item["strategy"]
            result += f"{i}. **{strategy['name']}** ({strategy['type']})\n"
            result += f"   🔗 共同指标数: {item['common_indicators']}\n"
            result += f"   📊 共同指标: {', '.join(item['indicators'])}\n"
            result += f"   📝 {strategy['description']}\n\n"
            
        return result

# 全局实例
_fallback_interface = ClaudeFallbackInterface()

async def claude_fallback_query(query: str) -> str:
    """Claude快捷策略查询 - 文件系统版本"""
    return await _fallback_interface.claude_query_strategy(query)

def sync_claude_fallback_query(query: str) -> str:
    """同步版本的策略查询 - 文件系统版本"""
    return asyncio.run(claude_fallback_query(query))

if __name__ == "__main__":
    # 测试
    async def test_fallback():
        interface = ClaudeFallbackInterface()
        
        test_queries = [
            "MACD策略怎么样？",
            "牛市推荐策略",
            "RSI有什么替代策略？"
        ]
        
        for query in test_queries:
            print(f"\n🤖 查询: {query}")
            result = await interface.claude_query_strategy(query)
            print(result)
            print("-" * 60)
            
    asyncio.run(test_fallback())