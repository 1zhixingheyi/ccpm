"""
市场数据专用模型

专门为AKShare、Tushare等市场数据源定义的数据模型，
补充base.py的基础模型，提供市场数据特有的验证和处理逻辑。

Author: 数据模型团队
Created: 2025-08-31
"""

from typing import Dict, List, Optional, Any, Union
from datetime import datetime, date
from decimal import Decimal
from enum import Enum
from dataclasses import dataclass

from pydantic import BaseModel, Field, field_validator
from .base import BaseSystemModel, MarketType, DataFrequency


class SentimentLevel(str, Enum):
    """市场情绪等级枚举"""
    EXTREMELY_BULLISH = "extremely_bullish"
    BULLISH = "bullish"
    SLIGHTLY_BULLISH = "slightly_bullish"
    NEUTRAL = "neutral"
    SLIGHTLY_BEARISH = "slightly_bearish"
    BEARISH = "bearish"
    EXTREMELY_BEARISH = "extremely_bearish"


class MarketStrength(str, Enum):
    """市场强度枚举"""
    VERY_STRONG = "very_strong"
    STRONG = "strong"
    NORMAL = "normal"
    WEAK = "weak"
    VERY_WEAK = "very_weak"


class DataSource(str, Enum):
    """数据源枚举"""
    AKSHARE = "akshare"
    TUSHARE = "tushare"
    QMT = "qmt"
    VNPY = "vnpy"
    COMBINED = "combined"


@dataclass
class MarketSentimentData:
    """市场情绪数据模型
    
    用于AKShare市场情绪相关数据的标准化存储
    """
    source: DataSource
    timestamp: datetime
    sentiment_type: str
    
    def __init__(self, source: DataSource, timestamp: datetime, sentiment_type: str, **kwargs):
        self.source = source
        self.timestamp = timestamp
        self.sentiment_type = sentiment_type
        # 动态添加其他情绪相关字段
        for key, value in kwargs.items():
            setattr(self, key, value)


@dataclass  
class TechnicalIndicatorData:
    """技术指标数据模型
    
    用于存储各种技术分析指标的计算结果
    """
    source: DataSource
    timestamp: datetime
    indicator_type: str
    
    def __init__(self, source: DataSource, timestamp: datetime, indicator_type: str, **kwargs):
        self.source = source
        self.timestamp = timestamp
        self.indicator_type = indicator_type
        # 动态添加技术指标字段
        for key, value in kwargs.items():
            setattr(self, key, value)


class LimitStockData(BaseSystemModel):
    """涨停跌停股票数据模型"""
    
    symbol: str = Field(..., description="股票代码")
    name: str = Field(..., description="股票名称")
    latest_price: Decimal = Field(..., description="最新价", decimal_places=2)
    change_percent: Decimal = Field(..., description="涨跌幅(%)", decimal_places=2)
    turnover_rate: Optional[Decimal] = Field(None, description="换手率(%)", decimal_places=2)
    volume_ratio: Optional[Decimal] = Field(None, description="量比", decimal_places=2)
    pe_ratio: Optional[Decimal] = Field(None, description="市盈率", decimal_places=2)
    market_value: Optional[Decimal] = Field(None, description="总市值", decimal_places=0)
    limit_type: str = Field(..., description="涨停/跌停类型")
    first_limit_time: Optional[str] = Field(None, description="首次涨停时间")
    open_count: Optional[int] = Field(None, description="打开次数")
    trade_date: date = Field(..., description="交易日期")


class ConceptBoardData(BaseSystemModel):
    """概念板块数据模型"""
    
    board_name: str = Field(..., description="板块名称")
    board_code: str = Field(..., description="板块代码")
    stock_count: int = Field(..., description="成分股数量", ge=0)
    average_change: Decimal = Field(..., description="平均涨跌幅(%)", decimal_places=2)
    leading_stock: Optional[str] = Field(None, description="领涨股")
    leading_stock_change: Optional[Decimal] = Field(None, description="领涨股涨幅", decimal_places=2)
    total_market_value: Optional[Decimal] = Field(None, description="总市值", decimal_places=0)
    turnover_rate: Optional[Decimal] = Field(None, description="换手率(%)", decimal_places=2)
    fund_inflow: Optional[Decimal] = Field(None, description="资金流入", decimal_places=0)
    heat_ranking: Optional[int] = Field(None, description="热度排名")
    concept_type: str = Field(default="概念", description="板块类型")


class StockNewsData(BaseSystemModel):
    """股票新闻数据模型"""
    
    title: str = Field(..., description="新闻标题")
    content: Optional[str] = Field(None, description="新闻内容")
    publish_time: datetime = Field(..., description="发布时间")
    source: str = Field(..., description="新闻来源")
    url: Optional[str] = Field(None, description="新闻链接")
    related_stocks: List[str] = Field(default_factory=list, description="相关股票")
    sentiment_score: Optional[float] = Field(None, description="情绪评分", ge=-1, le=1)
    sentiment_label: Optional[str] = Field(None, description="情绪标签")
    keywords: List[str] = Field(default_factory=list, description="关键词")
    category: Optional[str] = Field(None, description="新闻类别")
    importance: Optional[int] = Field(None, description="重要性评级(1-10)", ge=1, le=10)


class FundFlowData(BaseSystemModel):
    """资金流向数据模型"""
    
    target: str = Field(..., description="资金流向目标")
    target_type: str = Field(..., description="目标类型")  # stock/sector/market
    net_inflow: Decimal = Field(..., description="净流入(万元)", decimal_places=2)
    inflow_amount: Decimal = Field(..., description="流入金额(万元)", decimal_places=2)
    outflow_amount: Decimal = Field(..., description="流出金额(万元)", decimal_places=2)
    main_net_inflow: Optional[Decimal] = Field(None, description="主力净流入", decimal_places=2)
    retail_net_inflow: Optional[Decimal] = Field(None, description="散户净流入", decimal_places=2)
    institution_net_inflow: Optional[Decimal] = Field(None, description="机构净流入", decimal_places=2)
    flow_ratio: Optional[Decimal] = Field(None, description="流入流出比", decimal_places=2)
    ranking: Optional[int] = Field(None, description="资金流入排名")


class MarketBreadthData(BaseSystemModel):
    """市场宽度数据模型"""
    
    total_stocks: int = Field(..., description="总股票数", ge=0)
    up_stocks: int = Field(..., description="上涨股票数", ge=0)
    down_stocks: int = Field(..., description="下跌股票数", ge=0)
    flat_stocks: int = Field(default=0, description="平盘股票数", ge=0)
    limit_up_stocks: int = Field(default=0, description="涨停股票数", ge=0)
    limit_down_stocks: int = Field(default=0, description="跌停股票数", ge=0)
    up_down_ratio: Decimal = Field(..., description="涨跌比", decimal_places=3)
    advance_decline_line: Optional[Decimal] = Field(None, description="腾落指标", decimal_places=2)
    market_strength: MarketStrength = Field(default=MarketStrength.NORMAL, description="市场强度")
    breadth_divergence: Optional[bool] = Field(None, description="是否存在背离")
    
    @field_validator('total_stocks')
    @classmethod
    def validate_total_stocks(cls, v, info):
        """验证总股票数逻辑"""
        data = info.data if hasattr(info, 'data') else {}
        up_stocks = data.get('up_stocks', 0)
        down_stocks = data.get('down_stocks', 0)
        flat_stocks = data.get('flat_stocks', 0)
        
        calculated_total = up_stocks + down_stocks + flat_stocks
        if v < calculated_total:
            raise ValueError(f"总股票数({v})不能小于各类股票数之和({calculated_total})")
        
        return v


class SectorPerformanceData(BaseSystemModel):
    """行业表现数据模型"""
    
    sector_name: str = Field(..., description="行业名称")
    sector_code: str = Field(..., description="行业代码")
    stock_count: int = Field(..., description="成分股数量", ge=0)
    average_change: Decimal = Field(..., description="平均涨跌幅(%)", decimal_places=2)
    median_change: Optional[Decimal] = Field(None, description="涨跌幅中位数", decimal_places=2)
    up_stock_ratio: Decimal = Field(..., description="上涨股票比例", ge=0, le=1)
    total_market_value: Optional[Decimal] = Field(None, description="行业总市值", decimal_places=0)
    pe_ratio: Optional[Decimal] = Field(None, description="行业平均PE", decimal_places=2)
    pb_ratio: Optional[Decimal] = Field(None, description="行业平均PB", decimal_places=2)
    fund_flow: Optional[Decimal] = Field(None, description="资金净流入", decimal_places=2)
    momentum: Optional[str] = Field(None, description="动量状态")  # strong/weak/neutral
    relative_strength: Optional[Decimal] = Field(None, description="相对强度", decimal_places=3)


class MarketSummaryData(BaseSystemModel):
    """市场综合数据模型"""
    
    trade_date: date = Field(..., description="交易日期")
    market_grade: str = Field(..., description="市场评级")  # A+, A, B+, B, C+, C, D
    overall_score: float = Field(..., description="综合评分", ge=0, le=100)
    sentiment_score: float = Field(..., description="情绪评分", ge=0, le=100)
    technical_score: float = Field(..., description="技术评分", ge=0, le=100)
    breadth_score: float = Field(..., description="宽度评分", ge=0, le=100)
    trading_suggestion: str = Field(..., description="交易建议")
    
    # 详细数据
    limit_analysis: Optional[Dict[str, Any]] = Field(None, description="涨跌停分析")
    sentiment_analysis: Optional[Dict[str, Any]] = Field(None, description="情绪分析")
    technical_analysis: Optional[Dict[str, Any]] = Field(None, description="技术分析")
    sector_analysis: Optional[Dict[str, Any]] = Field(None, description="行业分析")
    
    # 风险因子
    risk_factors: List[str] = Field(default_factory=list, description="风险因素")
    opportunity_factors: List[str] = Field(default_factory=list, description="机会因素")
    
    # 数据质量
    data_completeness: float = Field(..., description="数据完整性", ge=0, le=1)
    analysis_quality: str = Field(..., description="分析质量等级")
    
    @field_validator('market_grade')
    @classmethod
    def validate_market_grade(cls, v):
        """验证市场评级格式"""
        valid_grades = ['A+', 'A', 'B+', 'B', 'C+', 'C', 'D']
        if v not in valid_grades:
            raise ValueError(f"无效的市场评级: {v}，必须是 {valid_grades} 之一")
        return v
    
    @field_validator('trading_suggestion')
    @classmethod
    def validate_trading_suggestion(cls, v):
        """验证交易建议格式"""
        valid_suggestions = ['积极买入', '谨慎买入', '中性观望', '谨慎卖出', '积极卖出']
        if v not in valid_suggestions:
            raise ValueError(f"无效的交易建议: {v}，必须是 {valid_suggestions} 之一")
        return v


# 便捷构造函数
def create_market_sentiment_data(source: DataSource, sentiment_type: str, **kwargs) -> MarketSentimentData:
    """创建市场情绪数据实例"""
    return MarketSentimentData(
        source=source,
        timestamp=datetime.now(),
        sentiment_type=sentiment_type,
        **kwargs
    )


def create_technical_indicator_data(source: DataSource, indicator_type: str, **kwargs) -> TechnicalIndicatorData:
    """创建技术指标数据实例"""
    return TechnicalIndicatorData(
        source=source,
        timestamp=datetime.now(),
        indicator_type=indicator_type,
        **kwargs
    )


# 导出所有模型
__all__ = [
    "SentimentLevel",
    "MarketStrength", 
    "DataSource",
    "MarketSentimentData",
    "TechnicalIndicatorData",
    "LimitStockData",
    "ConceptBoardData", 
    "StockNewsData",
    "FundFlowData",
    "MarketBreadthData",
    "SectorPerformanceData",
    "MarketSummaryData",
    "create_market_sentiment_data",
    "create_technical_indicator_data"
]