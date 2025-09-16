"""
策略数据模型

定义策略服务的核心数据模型：
1. 策略定义和配置模型
2. 策略参数和优化模型
3. 策略执行结果模型
4. 策略绩效评估模型
"""

from pydantic import BaseModel, Field, ConfigDict, validator
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, date
from decimal import Decimal
from enum import Enum
import uuid


class StrategyType(str, Enum):
    """策略类型"""
    TECHNICAL = "technical"         # 技术分析策略
    FUNDAMENTAL = "fundamental"     # 基本面策略
    QUANTITATIVE = "quantitative"   # 量化策略
    MACHINE_LEARNING = "ml"         # 机器学习策略
    CZSC = "czsc"                  # 缠中说禅策略
    ARBITRAGE = "arbitrage"        # 套利策略


class StrategyStatus(str, Enum):
    """策略状态"""
    DRAFT = "draft"                # 草稿
    TESTING = "testing"            # 测试中
    ACTIVE = "active"              # 运行中
    PAUSED = "paused"              # 暂停
    STOPPED = "stopped"            # 停止
    ERROR = "error"                # 错误


class SignalType(str, Enum):
    """信号类型"""
    BUY = "buy"
    SELL = "sell"  
    HOLD = "hold"
    CLOSE = "close"


class Strategy(BaseModel):
    """策略定义模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        extra="forbid"
    )
    
    # 基础信息
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="策略ID")
    name: str = Field(description="策略名称", min_length=1, max_length=100)
    description: str = Field(description="策略描述", default="")
    version: str = Field(description="策略版本", default="1.0.0")
    
    # 策略分类
    strategy_type: StrategyType = Field(description="策略类型")
    tags: List[str] = Field(description="策略标签", default_factory=list)
    category: Optional[str] = Field(description="策略分类", default=None)
    
    # 策略配置
    parameters: Dict[str, Any] = Field(description="策略参数", default_factory=dict)
    universe: List[str] = Field(description="股票池", default_factory=list)
    benchmark: str = Field(description="基准指数", default="000001.SH")
    
    # 风险控制
    max_position_ratio: Decimal = Field(description="最大持仓比例", default=Decimal('0.1'), ge=0, le=1)
    stop_loss_ratio: Optional[Decimal] = Field(description="止损比例", ge=0, le=1, default=None)
    take_profit_ratio: Optional[Decimal] = Field(description="止盈比例", ge=0, default=None)
    
    # 运行配置
    frequency: str = Field(description="运行频率", default="1d")  # 1d, 1h, 5m等
    start_date: Optional[date] = Field(description="策略开始日期", default=None)
    end_date: Optional[date] = Field(description="策略结束日期", default=None)
    
    # 状态信息
    status: StrategyStatus = Field(description="策略状态", default=StrategyStatus.DRAFT)
    created_by: str = Field(description="创建者")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: Optional[datetime] = Field(description="更新时间", default=None)
    
    # 策略代码
    strategy_code: Optional[str] = Field(description="策略代码", default=None)
    entry_logic: Dict[str, Any] = Field(description="入场逻辑", default_factory=dict)
    exit_logic: Dict[str, Any] = Field(description="出场逻辑", default_factory=dict)
    
    @validator('universe')
    def validate_universe(cls, v):
        """验证股票池"""
        if v:
            for symbol in v:
                if not (symbol.endswith('.SZ') or symbol.endswith('.SH') or symbol.endswith('.BJ')):
                    raise ValueError(f'股票代码格式错误: {symbol}')
        return v


class StrategyParameter(BaseModel):
    """策略参数模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    name: str = Field(description="参数名称")
    display_name: str = Field(description="显示名称")
    parameter_type: str = Field(description="参数类型")  # int, float, str, bool
    
    # 参数约束
    default_value: Any = Field(description="默认值")
    min_value: Optional[Union[int, float]] = Field(description="最小值", default=None)
    max_value: Optional[Union[int, float]] = Field(description="最大值", default=None)
    choices: Optional[List[Any]] = Field(description="可选值列表", default=None)
    
    # 参数描述
    description: str = Field(description="参数描述", default="")
    unit: Optional[str] = Field(description="参数单位", default=None)
    
    # 优化配置
    is_optimizable: bool = Field(description="是否可优化", default=True)
    optimization_range: Optional[Dict[str, Any]] = Field(description="优化范围", default=None)


class TradingSignal(BaseModel):
    """交易信号模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        decimal_places=4
    )
    
    # 信号基础信息
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="信号ID")
    strategy_id: str = Field(description="策略ID")
    symbol: str = Field(description="股票代码")
    
    # 信号内容
    signal_type: SignalType = Field(description="信号类型")
    confidence: float = Field(description="信号置信度", ge=0, le=1)
    strength: float = Field(description="信号强度", ge=0, le=1, default=0.5)
    
    # 交易建议
    suggested_price: Optional[Decimal] = Field(description="建议价格", ge=0, default=None)
    suggested_quantity: Optional[int] = Field(description="建议数量", ge=0, default=None)
    position_size: Optional[Decimal] = Field(description="建议仓位", ge=0, le=1, default=None)
    
    # 时间信息
    signal_time: datetime = Field(default_factory=datetime.now, description="信号时间")
    valid_until: Optional[datetime] = Field(description="信号有效期", default=None)
    
    # 策略信息
    strategy_name: str = Field(description="策略名称")
    trigger_conditions: Dict[str, Any] = Field(description="触发条件", default_factory=dict)
    
    # 风险信息
    expected_return: Optional[Decimal] = Field(description="预期收益", default=None)
    expected_risk: Optional[Decimal] = Field(description="预期风险", ge=0, default=None)
    max_loss: Optional[Decimal] = Field(description="最大损失", default=None)
    
    @property
    def is_valid(self) -> bool:
        """检查信号是否有效"""
        if self.valid_until is None:
            return True
        return datetime.now() <= self.valid_until
    
    @property
    def risk_reward_ratio(self) -> Optional[Decimal]:
        """风险收益比"""
        if self.expected_return and self.expected_risk and self.expected_risk > 0:
            return abs(self.expected_return / self.expected_risk)
        return None


class StrategyExecutionResult(BaseModel):
    """策略执行结果模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    # 执行信息
    execution_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="执行ID")
    strategy_id: str = Field(description="策略ID")
    execution_time: datetime = Field(default_factory=datetime.now, description="执行时间")
    
    # 执行结果
    success: bool = Field(description="执行是否成功")
    signals_generated: List[TradingSignal] = Field(description="生成的信号", default_factory=list)
    execution_duration_ms: float = Field(description="执行时长(毫秒)", ge=0)
    
    # 数据统计
    symbols_processed: List[str] = Field(description="处理的股票", default_factory=list)
    data_points_used: int = Field(description="使用的数据点数", ge=0, default=0)
    
    # 错误信息
    error_message: Optional[str] = Field(description="错误信息", default=None)
    warnings: List[str] = Field(description="警告信息", default_factory=list)
    
    # 性能指标
    memory_usage_mb: Optional[float] = Field(description="内存使用(MB)", ge=0, default=None)
    cpu_time_ms: Optional[float] = Field(description="CPU时间(毫秒)", ge=0, default=None)
    
    @property
    def signals_count(self) -> int:
        """信号数量"""
        return len(self.signals_generated)
    
    @property
    def buy_signals_count(self) -> int:
        """买入信号数量"""
        return len([s for s in self.signals_generated if s.signal_type == SignalType.BUY])
    
    @property
    def sell_signals_count(self) -> int:
        """卖出信号数量"""
        return len([s for s in self.signals_generated if s.signal_type == SignalType.SELL])


class StrategyPerformance(BaseModel):
    """策略绩效模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        decimal_places=4
    )
    
    # 基础信息
    strategy_id: str = Field(description="策略ID")
    evaluation_period_start: date = Field(description="评估期开始")
    evaluation_period_end: date = Field(description="评估期结束")
    
    # 收益指标
    total_return: Decimal = Field(description="总收益率", decimal_places=4)
    annualized_return: Decimal = Field(description="年化收益率", decimal_places=4)
    benchmark_return: Decimal = Field(description="基准收益率", decimal_places=4)
    alpha: Decimal = Field(description="超额收益(Alpha)", decimal_places=4)
    
    # 风险指标
    volatility: Decimal = Field(description="波动率", ge=0, decimal_places=4)
    max_drawdown: Decimal = Field(description="最大回撤", ge=0, decimal_places=4)
    var_95: Decimal = Field(description="95% VaR", decimal_places=4)
    beta: Decimal = Field(description="贝塔值", decimal_places=4)
    
    # 风险调整收益
    sharpe_ratio: Decimal = Field(description="夏普比率", decimal_places=4)
    sortino_ratio: Decimal = Field(description="索提诺比率", decimal_places=4)
    calmar_ratio: Decimal = Field(description="卡玛比率", decimal_places=4)
    
    # 交易统计
    total_trades: int = Field(description="总交易次数", ge=0)
    winning_trades: int = Field(description="盈利交易次数", ge=0)
    losing_trades: int = Field(description="亏损交易次数", ge=0)
    win_rate: Decimal = Field(description="胜率", ge=0, le=1, decimal_places=4)
    
    # 其他指标
    profit_factor: Decimal = Field(description="盈利因子", ge=0, decimal_places=4)
    avg_trade_return: Decimal = Field(description="平均交易收益", decimal_places=4)
    turnover_rate: Decimal = Field(description="换手率", ge=0, decimal_places=4)
    
    @property
    def information_ratio(self) -> Decimal:
        """信息比率"""
        if self.volatility > 0:
            return self.alpha / self.volatility
        return Decimal('0')
    
    @property
    def loss_rate(self) -> Decimal:
        """败率"""
        return Decimal('1') - self.win_rate