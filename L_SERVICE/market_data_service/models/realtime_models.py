"""
实时数据模型

定义实时行情数据的标准模型，支持：
1. Tick数据和Level2数据
2. 实时交易数据和委托数据  
3. 数据订阅和推送模型
4. 实时数据质量监控
"""

from pydantic import BaseModel, Field, ConfigDict, validator
from typing import Dict, Any, List, Optional
from datetime import datetime
from decimal import Decimal
from enum import Enum
try:
    # 提供旧名兼容：部分模块从realtime_models导入RealtimeSubscription
    from .subscription_models import SubscriptionRequest as RealtimeSubscription  # type: ignore
except Exception:
    RealtimeSubscription = None  # 占位，避免导入失败


class TickDirection(str, Enum):
    """成交方向"""
    BUY = "B"       # 买入
    SELL = "S"      # 卖出
    NEUTRAL = "N"   # 中性


class OrderSide(str, Enum):
    """委托方向"""
    BUY = "buy"
    SELL = "sell"


class TickData(BaseModel):
    """Tick数据模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        decimal_places=4
    )
    
    # 基础标识
    symbol: str = Field(description="股票代码")
    timestamp: datetime = Field(description="数据时间戳")
    
    # 价格数据
    last_price: Decimal = Field(description="最新价", ge=0, decimal_places=4)
    open_price: Decimal = Field(description="开盘价", ge=0, decimal_places=4)
    high_price: Decimal = Field(description="最高价", ge=0, decimal_places=4)
    low_price: Decimal = Field(description="最低价", ge=0, decimal_places=4)
    prev_close: Decimal = Field(description="昨收价", ge=0, decimal_places=4)
    
    # 成交数据
    volume: int = Field(description="累计成交量", ge=0)
    amount: Decimal = Field(description="累计成交额", ge=0, decimal_places=2)
    
    # 买卖盘数据
    bid_price_1: Decimal = Field(description="买一价", ge=0, decimal_places=4)
    bid_volume_1: int = Field(description="买一量", ge=0)
    ask_price_1: Decimal = Field(description="卖一价", ge=0, decimal_places=4)
    ask_volume_1: int = Field(description="卖一量", ge=0)
    
    # 涨跌信息
    change: Decimal = Field(description="涨跌额", decimal_places=4)
    change_percent: Decimal = Field(description="涨跌幅(%)", decimal_places=2)
    
    # 扩展信息
    turnover_rate: Optional[Decimal] = Field(description="换手率(%)", ge=0, le=100, default=None)
    pe_ratio: Optional[Decimal] = Field(description="动态市盈率", default=None)
    
    # 数据质量
    data_source: str = Field(description="数据源")
    delay_ms: int = Field(description="数据延迟(毫秒)", ge=0, default=0)
    
    @property
    def mid_price(self) -> Decimal:
        """中间价计算"""
        return (self.bid_price_1 + self.ask_price_1) / 2
    
    @property
    def spread(self) -> Decimal:
        """买卖价差"""
        return self.ask_price_1 - self.bid_price_1
    
    @property
    def spread_bps(self) -> Decimal:
        """价差基点"""
        if self.mid_price > 0:
            return (self.spread / self.mid_price) * 10000
        return Decimal('0')


class Level2Data(BaseModel):
    """Level2深度行情数据"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        decimal_places=4
    )
    
    symbol: str = Field(description="股票代码")
    timestamp: datetime = Field(description="数据时间戳")
    
    # 10档买卖盘数据
    bid_prices: List[Decimal] = Field(description="买盘价格", max_items=10, min_items=10)
    bid_volumes: List[int] = Field(description="买盘数量", max_items=10, min_items=10)
    ask_prices: List[Decimal] = Field(description="卖盘价格", max_items=10, min_items=10)
    ask_volumes: List[int] = Field(description="卖盘数量", max_items=10, min_items=10)
    
    # 成交统计
    total_bid_volume: int = Field(description="买盘总量", ge=0)
    total_ask_volume: int = Field(description="卖盘总量", ge=0)
    
    # 数据质量
    data_source: str = Field(description="数据源")
    sequence_number: int = Field(description="序列号", ge=0)
    
    @property
    def order_book_imbalance(self) -> float:
        """订单簿不平衡度"""
        total_volume = self.total_bid_volume + self.total_ask_volume
        if total_volume == 0:
            return 0.0
        return (self.total_bid_volume - self.total_ask_volume) / total_volume


class TradeData(BaseModel):
    """逐笔成交数据"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        decimal_places=4
    )
    
    # 基础信息
    symbol: str = Field(description="股票代码")
    timestamp: datetime = Field(description="成交时间")
    trade_id: str = Field(description="成交编号")
    
    # 成交信息  
    trade_price: Decimal = Field(description="成交价格", ge=0, decimal_places=4)
    trade_volume: int = Field(description="成交数量", ge=0)
    trade_amount: Decimal = Field(description="成交金额", ge=0, decimal_places=2)
    
    # 成交方向
    direction: TickDirection = Field(description="成交方向")
    
    # 订单信息
    buy_order_no: Optional[str] = Field(description="买方委托号", default=None)
    sell_order_no: Optional[str] = Field(description="卖方委托号", default=None)
    
    # 数据源
    data_source: str = Field(description="数据源")
    
    @property
    def is_large_trade(self, threshold: int = 1000000) -> bool:
        """判断是否为大额交易"""
        return float(self.trade_amount) > threshold


class OrderBookData(BaseModel):
    """委托簿数据"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        decimal_places=4
    )
    
    symbol: str = Field(description="股票代码")
    timestamp: datetime = Field(description="数据时间")
    
    # 委托数据
    order_id: str = Field(description="委托编号")
    side: OrderSide = Field(description="委托方向")
    price: Decimal = Field(description="委托价格", ge=0, decimal_places=4)
    volume: int = Field(description="委托数量", ge=0)
    order_type: str = Field(description="委托类型", default="limit")
    
    # 状态信息
    status: str = Field(description="委托状态")  # new, partial, filled, cancelled
    filled_volume: int = Field(description="已成交数量", ge=0, default=0)
    avg_fill_price: Optional[Decimal] = Field(description="平均成交价", ge=0, default=None)
    
    # 时间信息
    order_time: datetime = Field(description="委托时间")
    last_update_time: datetime = Field(description="最后更新时间")
    
    @property
    def remaining_volume(self) -> int:
        """剩余委托数量"""
        return max(0, self.volume - self.filled_volume)
    
    @property
    def fill_ratio(self) -> float:
        """成交比例"""
        if self.volume == 0:
            return 0.0
        return self.filled_volume / self.volume


class RealtimeDataPacket(BaseModel):
    """实时数据包模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    # 数据包信息
    packet_id: str = Field(description="数据包ID")
    timestamp: datetime = Field(default_factory=datetime.now, description="数据包时间")
    data_type: str = Field(description="数据类型")  # tick, level2, trade
    
    # 数据内容
    symbols: List[str] = Field(description="股票代码列表")
    tick_data: Dict[str, TickData] = Field(description="Tick数据", default_factory=dict)
    level2_data: Dict[str, Level2Data] = Field(description="Level2数据", default_factory=dict)
    trade_data: List[TradeData] = Field(description="交易数据", default_factory=list)
    
    # 质量指标
    data_integrity: float = Field(description="数据完整性", ge=0, le=1, default=1.0)
    latency_ms: int = Field(description="数据延迟(毫秒)", ge=0)
    
    # 数据源信息
    source: str = Field(description="数据源")
    sequence_number: int = Field(description="序列号", ge=0)
    
    @property
    def total_records(self) -> int:
        """总数据记录数"""
        return len(self.tick_data) + len(self.level2_data) + len(self.trade_data)
    
    @property
    def is_high_quality(self) -> bool:
        """判断是否为高质量数据"""
        return (
            self.data_integrity >= 0.95 and
            self.latency_ms <= 100 and
            self.total_records > 0
        )
