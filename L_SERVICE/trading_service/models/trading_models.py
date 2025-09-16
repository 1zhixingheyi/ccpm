"""
Trading Service Data Models

Version: 1.0.0
Last Update: 2025-08-28
Author: Trading Service Team
"""

from pydantic import BaseModel, Field, ConfigDict, validator
from typing import Dict, List, Optional, Any, Union
from decimal import Decimal
from datetime import datetime
from enum import Enum
import uuid


class OrderType(str, Enum):
    """订单类型"""
    MARKET = "market"           # 市价单
    LIMIT = "limit"             # 限价单
    STOP = "stop"               # 止损单
    STOP_LIMIT = "stop_limit"   # 止损限价单
    TWAP = "twap"               # 时间加权平均价格
    VWAP = "vwap"               # 成交量加权平均价格
    ICEBERG = "iceberg"         # 冰山单
    MOC = "moc"                 # 收盘价单
    MOO = "moo"                 # 开盘价单


class OrderSide(str, Enum):
    """订单方向"""
    BUY = "buy"
    SELL = "sell"
    SHORT = "short"
    COVER = "cover"


class OrderStatus(str, Enum):
    """订单状态"""
    PENDING = "pending"           # 待提交
    SUBMITTED = "submitted"       # 已提交
    ACKNOWLEDGED = "acknowledged" # 已确认
    PARTIALLY_FILLED = "partially_filled"  # 部分成交
    FILLED = "filled"             # 完全成交
    CANCELLED = "cancelled"       # 已取消
    REJECTED = "rejected"         # 已拒绝
    EXPIRED = "expired"           # 已过期
    SUSPENDED = "suspended"       # 暂停


class TimeInForce(str, Enum):
    """订单有效期"""
    DAY = "day"                   # 当日有效
    GTC = "gtc"                   # 撤销前有效
    IOC = "ioc"                   # 立即成交或取消
    FOK = "fok"                   # 全额成交或取消
    GTD = "gtd"                   # 指定日期前有效


class ExecutionAlgorithmType(str, Enum):
    """执行算法类型"""
    TWAP = "twap"                 # 时间加权平均价格
    VWAP = "vwap"                 # 成交量加权平均价格
    IMPLEMENTATION_SHORTFALL = "implementation_shortfall"  # 执行缺口
    PARTICIPATION_RATE = "participation_rate"              # 参与率算法
    ARRIVAL_PRICE = "arrival_price"                        # 到达价格算法


class Order(BaseModel):
    """订单模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        arbitrary_types_allowed=True
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="订单ID")
    client_order_id: str = Field(description="客户端订单ID", min_length=1)
    portfolio_id: str = Field(description="组合ID", min_length=1)
    symbol: str = Field(description="交易标的", min_length=1)
    
    order_type: OrderType = Field(description="订单类型")
    order_side: OrderSide = Field(description="订单方向")
    order_status: OrderStatus = Field(default=OrderStatus.PENDING, description="订单状态")
    
    quantity: Decimal = Field(description="订单数量", gt=0)
    price: Optional[Decimal] = Field(default=None, description="订单价格", ge=0)
    stop_price: Optional[Decimal] = Field(default=None, description="止损价格", ge=0)
    
    filled_quantity: Decimal = Field(default=Decimal('0'), description="已成交数量", ge=0)
    avg_fill_price: Decimal = Field(default=Decimal('0'), description="平均成交价格", ge=0)
    
    time_in_force: TimeInForce = Field(default=TimeInForce.DAY, description="订单有效期")
    
    creation_time: datetime = Field(default_factory=datetime.now, description="创建时间")
    submission_time: Optional[datetime] = Field(default=None, description="提交时间")
    fill_time: Optional[datetime] = Field(default=None, description="成交时间")
    cancel_time: Optional[datetime] = Field(default=None, description="取消时间")
    
    commission: Decimal = Field(default=Decimal('0'), description="手续费", ge=0)
    execution_cost: Decimal = Field(default=Decimal('0'), description="执行成本", ge=0)
    
    parent_order_id: Optional[str] = Field(default=None, description="父订单ID")
    execution_algorithm: Optional[ExecutionAlgorithmType] = Field(default=None, description="执行算法")
    
    tags: List[str] = Field(default_factory=list, description="订单标签")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")
    
    @property
    def remaining_quantity(self) -> Decimal:
        """剩余数量"""
        return max(Decimal('0'), self.quantity - self.filled_quantity)
    
    @property
    def fill_ratio(self) -> Decimal:
        """成交比例"""
        return self.filled_quantity / self.quantity if self.quantity > 0 else Decimal('0')
    
    @property
    def is_complete(self) -> bool:
        """是否完全成交"""
        return self.order_status == OrderStatus.FILLED
    
    @property
    def is_active(self) -> bool:
        """是否为活跃订单"""
        return self.order_status in [OrderStatus.SUBMITTED, OrderStatus.ACKNOWLEDGED, OrderStatus.PARTIALLY_FILLED]


class ExecutionReport(BaseModel):
    """执行报告模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="执行报告ID")
    order_id: str = Field(description="订单ID", min_length=1)
    execution_id: str = Field(description="执行ID", min_length=1)
    
    symbol: str = Field(description="交易标的", min_length=1)
    side: OrderSide = Field(description="交易方向")
    
    executed_quantity: Decimal = Field(description="执行数量", gt=0)
    execution_price: Decimal = Field(description="执行价格", gt=0)
    execution_time: datetime = Field(default_factory=datetime.now, description="执行时间")
    
    commission: Decimal = Field(default=Decimal('0'), description="手续费", ge=0)
    execution_cost: Decimal = Field(description="执行成本")
    
    counterparty: Optional[str] = Field(default=None, description="交易对手")
    execution_venue: Optional[str] = Field(default=None, description="执行场所")
    
    slippage: Decimal = Field(default=Decimal('0'), description="滑点", ge=0)
    market_impact: Decimal = Field(default=Decimal('0'), description="市场冲击", ge=0)
    
    metadata: Dict[str, Any] = Field(default_factory=dict, description="执行元数据")


class TradingAccount(BaseModel):
    """交易账户模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    id: str = Field(description="账户ID", min_length=1)
    name: str = Field(description="账户名称", min_length=1)
    account_type: str = Field(description="账户类型", min_length=1)
    
    total_assets: Decimal = Field(description="总资产", ge=0)
    available_cash: Decimal = Field(description="可用资金", ge=0)
    frozen_cash: Decimal = Field(description="冻结资金", ge=0)
    total_market_value: Decimal = Field(description="总市值", ge=0)
    
    buying_power: Decimal = Field(description="购买力", ge=0)
    margin_used: Decimal = Field(default=Decimal('0'), description="占用保证金", ge=0)
    margin_available: Decimal = Field(description="可用保证金", ge=0)
    
    daily_pnl: Decimal = Field(default=Decimal('0'), description="当日盈亏")
    unrealized_pnl: Decimal = Field(default=Decimal('0'), description="浮动盈亏")
    realized_pnl: Decimal = Field(default=Decimal('0'), description="已实现盈亏")
    
    account_status: str = Field(default="active", description="账户状态")
    currency: str = Field(default="CNY", description="基准币种")
    
    last_update: datetime = Field(default_factory=datetime.now, description="最后更新时间")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="账户元数据")
    
    @property
    def total_equity(self) -> Decimal:
        """总权益"""
        return self.total_assets + self.unrealized_pnl
    
    @property
    def cash_ratio(self) -> Decimal:
        """现金比例"""
        return self.available_cash / self.total_assets if self.total_assets > 0 else Decimal('0')


class RiskLimit(BaseModel):
    """风险限制模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="限制ID")
    account_id: str = Field(description="账户ID", min_length=1)
    limit_type: str = Field(description="限制类型", min_length=1)
    
    max_position_value: Optional[Decimal] = Field(default=None, description="最大持仓价值", ge=0)
    max_position_count: Optional[int] = Field(default=None, description="最大持仓数量", ge=1)
    max_single_order: Optional[Decimal] = Field(default=None, description="单笔最大订单", ge=0)
    max_daily_loss: Optional[Decimal] = Field(default=None, description="最大日亏损", le=0)
    max_concentration: Optional[Decimal] = Field(default=None, description="最大集中度", ge=0, le=1)
    
    sector_limits: Dict[str, Decimal] = Field(default_factory=dict, description="行业限制")
    symbol_limits: Dict[str, Decimal] = Field(default_factory=dict, description="个股限制")
    
    is_active: bool = Field(default=True, description="是否启用")
    created_time: datetime = Field(default_factory=datetime.now, description="创建时间")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="限制元数据")


class TradingSession(BaseModel):
    """交易会话模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="会话ID")
    account_id: str = Field(description="账户ID", min_length=1)
    session_type: str = Field(description="会话类型", min_length=1)
    
    start_time: datetime = Field(default_factory=datetime.now, description="开始时间")
    end_time: Optional[datetime] = Field(default=None, description="结束时间")
    
    total_orders: int = Field(default=0, description="总订单数", ge=0)
    filled_orders: int = Field(default=0, description="成交订单数", ge=0)
    cancelled_orders: int = Field(default=0, description="取消订单数", ge=0)
    
    total_volume: Decimal = Field(default=Decimal('0'), description="总成交量", ge=0)
    total_turnover: Decimal = Field(default=Decimal('0'), description="总成交额", ge=0)
    
    session_pnl: Decimal = Field(default=Decimal('0'), description="会话盈亏")
    commission_paid: Decimal = Field(default=Decimal('0'), description="支付手续费", ge=0)
    
    is_active: bool = Field(default=True, description="是否活跃")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="会话元数据")


class OrderBook(BaseModel):
    """订单簿模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    symbol: str = Field(description="交易标的", min_length=1)
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")
    
    bids: List[Dict[str, Decimal]] = Field(description="买盘", min_length=1)  # [{"price": 10.50, "size": 1000}]
    asks: List[Dict[str, Decimal]] = Field(description="卖盘", min_length=1)
    
    last_price: Decimal = Field(description="最新价格", gt=0)
    last_size: Decimal = Field(description="最新成交量", ge=0)
    
    total_bid_size: Decimal = Field(description="买盘总量", ge=0)
    total_ask_size: Decimal = Field(description="卖盘总量", ge=0)
    
    metadata: Dict[str, Any] = Field(default_factory=dict, description="订单簿元数据")
    
    @property
    def best_bid(self) -> Optional[Decimal]:
        """最优买价"""
        return self.bids[0]["price"] if self.bids else None
    
    @property
    def best_ask(self) -> Optional[Decimal]:
        """最优卖价"""
        return self.asks[0]["price"] if self.asks else None
    
    @property
    def bid_ask_spread(self) -> Decimal:
        """买卖价差"""
        if self.best_bid and self.best_ask:
            return self.best_ask - self.best_bid
        return Decimal('0')
    
    @property
    def mid_price(self) -> Optional[Decimal]:
        """中间价格"""
        if self.best_bid and self.best_ask:
            return (self.best_bid + self.best_ask) / 2
        return None


class MarketDepth(BaseModel):
    """市场深度模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    symbol: str = Field(description="交易标的", min_length=1)
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")
    
    depth_levels: int = Field(description="深度档位", ge=1, le=10)
    
    bid_prices: List[Decimal] = Field(description="买价列表")
    bid_sizes: List[Decimal] = Field(description="买量列表")
    ask_prices: List[Decimal] = Field(description="卖价列表")
    ask_sizes: List[Decimal] = Field(description="卖量列表")
    
    total_bid_value: Decimal = Field(description="买盘总价值", ge=0)
    total_ask_value: Decimal = Field(description="卖盘总价值", ge=0)
    
    imbalance_ratio: Decimal = Field(description="不平衡比率")  # (买盘-卖盘)/(买盘+卖盘)
    
    @property
    def liquidity_score(self) -> Decimal:
        """流动性评分"""
        total_liquidity = self.total_bid_value + self.total_ask_value
        return min(total_liquidity / Decimal('1000000'), Decimal('1.0'))  # 标准化到0-1


class ExecutionAlgorithm(BaseModel):
    """执行算法模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="算法ID")
    name: str = Field(description="算法名称", min_length=1)
    algorithm_type: ExecutionAlgorithmType = Field(description="算法类型")
    
    parameters: Dict[str, Any] = Field(default_factory=dict, description="算法参数")
    
    # TWAP/VWAP公共参数
    duration_minutes: Optional[int] = Field(default=None, description="执行时长（分钟）", ge=1)
    participation_rate: Optional[Decimal] = Field(default=None, description="参与率", ge=0, le=1)
    
    # 风险控制参数
    max_volume_rate: Decimal = Field(default=Decimal('0.2'), description="最大成交量比率", gt=0, le=1)
    price_limit_up: Optional[Decimal] = Field(default=None, description="价格上限", gt=0)
    price_limit_down: Optional[Decimal] = Field(default=None, description="价格下限", gt=0)
    
    # 执行状态
    start_time: Optional[datetime] = Field(default=None, description="开始执行时间")
    end_time: Optional[datetime] = Field(default=None, description="结束执行时间")
    is_active: bool = Field(default=True, description="是否活跃")
    
    execution_progress: Decimal = Field(default=Decimal('0'), description="执行进度", ge=0, le=1)
    
    metadata: Dict[str, Any] = Field(default_factory=dict, description="算法元数据")


class SlippageModel(BaseModel):
    """滑点模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    symbol: str = Field(description="交易标的", min_length=1)
    model_type: str = Field(description="滑点模型类型", min_length=1)
    
    # 线性滑点参数
    linear_coefficient: Decimal = Field(default=Decimal('0.001'), description="线性系数", ge=0)
    
    # 平方根滑点参数
    sqrt_coefficient: Decimal = Field(default=Decimal('0.01'), description="平方根系数", ge=0)
    
    # 市场冲击参数
    temporary_impact: Decimal = Field(default=Decimal('0.0005'), description="临时冲击", ge=0)
    permanent_impact: Decimal = Field(default=Decimal('0.0001'), description="永久冲击", ge=0)
    
    # 流动性参数
    average_daily_volume: Decimal = Field(description="平均日成交量", gt=0)
    bid_ask_spread: Decimal = Field(description="买卖价差", ge=0)
    
    # 波动率参数
    volatility: Decimal = Field(description="波动率", ge=0)
    
    last_update: datetime = Field(default_factory=datetime.now, description="最后更新时间")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="滑点模型元数据")
    
    def calculate_expected_slippage(self, order_size: Decimal, participation_rate: Decimal) -> Decimal:
        """计算预期滑点"""
        try:
            # 基于参与率的滑点模型
            volume_ratio = order_size / self.average_daily_volume
            
            # 线性组件
            linear_slippage = self.linear_coefficient * volume_ratio
            
            # 平方根组件
            sqrt_slippage = self.sqrt_coefficient * np.sqrt(float(volume_ratio))
            
            # 流动性组件
            liquidity_penalty = self.bid_ask_spread * (1 + volume_ratio)
            
            # 波动率组件
            volatility_penalty = self.volatility * volume_ratio * Decimal('0.5')
            
            total_slippage = linear_slippage + Decimal(str(sqrt_slippage)) + liquidity_penalty + volatility_penalty
            
            return min(total_slippage, self.volatility)  # 限制在合理范围内
            
        except Exception:
            return self.bid_ask_spread  # 保守估计


class Position(BaseModel):
    """持仓模型（交易服务视角）"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    account_id: str = Field(description="账户ID", min_length=1)
    symbol: str = Field(description="交易标的", min_length=1)
    
    long_quantity: Decimal = Field(default=Decimal('0'), description="多头数量", ge=0)
    short_quantity: Decimal = Field(default=Decimal('0'), description="空头数量", ge=0)
    
    long_avg_price: Decimal = Field(default=Decimal('0'), description="多头均价", ge=0)
    short_avg_price: Decimal = Field(default=Decimal('0'), description="空头均价", ge=0)
    
    current_price: Decimal = Field(description="当前价格", gt=0)
    
    unrealized_pnl: Decimal = Field(default=Decimal('0'), description="浮动盈亏")
    realized_pnl: Decimal = Field(default=Decimal('0'), description="已实现盈亏")
    
    frozen_quantity: Decimal = Field(default=Decimal('0'), description="冻结数量", ge=0)
    available_quantity: Decimal = Field(description="可用数量", ge=0)
    
    last_update: datetime = Field(default_factory=datetime.now, description="最后更新时间")
    
    @property
    def net_quantity(self) -> Decimal:
        """净持仓"""
        return self.long_quantity - self.short_quantity
    
    @property
    def market_value(self) -> Decimal:
        """市场价值"""
        return abs(self.net_quantity) * self.current_price
    
    @property
    def total_pnl(self) -> Decimal:
        """总盈亏"""
        return self.realized_pnl + self.unrealized_pnl


class OrderValidation(BaseModel):
    """订单验证模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    order_id: str = Field(description="订单ID", min_length=1)
    is_valid: bool = Field(description="是否有效")
    
    validation_results: Dict[str, bool] = Field(description="验证结果详情")
    validation_errors: List[str] = Field(default_factory=list, description="验证错误")
    validation_warnings: List[str] = Field(default_factory=list, description="验证警告")
    
    risk_check_passed: bool = Field(description="风险检查是否通过")
    compliance_check_passed: bool = Field(description="合规检查是否通过")
    
    validation_time: datetime = Field(default_factory=datetime.now, description="验证时间")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="验证元数据")