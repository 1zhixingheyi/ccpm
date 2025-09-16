"""
Backtest Service Data Models

Version: 1.0.0
Last Update: 2025-08-28
Author: Backtest Service Team
"""

from pydantic import BaseModel, Field, ConfigDict, validator
from typing import Dict, List, Optional, Any, Union
from decimal import Decimal
from datetime import datetime, date
from enum import Enum
import uuid


class BacktestStatus(str, Enum):
    """回测状态"""
    PENDING = "pending"           # 待开始
    RUNNING = "running"           # 运行中
    COMPLETED = "completed"       # 已完成
    FAILED = "failed"             # 已失败
    CANCELLED = "cancelled"       # 已取消


class SimulationEngineType(str, Enum):
    """仿真引擎类型"""
    EVENT_DRIVEN = "event_driven"        # 事件驱动
    VECTORIZED = "vectorized"            # 向量化
    MONTE_CARLO = "monte_carlo"          # 蒙特卡洛
    AGENT_BASED = "agent_based"          # 基于代理


class MarketModelType(str, Enum):
    """市场模型类型"""
    HISTORICAL = "historical"            # 历史数据
    GEOMETRIC_BROWNIAN = "geometric_brownian"  # 几何布朗运动
    JUMP_DIFFUSION = "jump_diffusion"    # 跳跃扩散
    REGIME_SWITCHING = "regime_switching"  # 制度转换
    GARCH = "garch"                      # GARCH模型


class BacktestConfig(BaseModel):
    """回测配置模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="回测配置ID")
    name: str = Field(description="回测名称", min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, description="回测描述")
    
    # 时间参数
    start_date: date = Field(description="回测开始日期")
    end_date: date = Field(description="回测结束日期")
    
    # 策略参数
    strategy_ids: List[str] = Field(description="策略ID列表", min_length=1)
    strategy_weights: Dict[str, Decimal] = Field(default_factory=dict, description="策略权重")
    
    # 资金参数
    initial_capital: Decimal = Field(description="初始资金", gt=0)
    benchmark_symbol: Optional[str] = Field(default="000300.SH", description="基准指标")
    
    # 交易参数
    commission_rate: Decimal = Field(default=Decimal('0.001'), description="手续费率", ge=0)
    slippage_model: str = Field(default="linear", description="滑点模型")
    max_position_size: Decimal = Field(default=Decimal('0.1'), description="最大单一持仓", gt=0, le=1)
    
    # 仿真参数
    simulation_engine: SimulationEngineType = Field(default=SimulationEngineType.EVENT_DRIVEN, description="仿真引擎")
    market_model: MarketModelType = Field(default=MarketModelType.HISTORICAL, description="市场模型")
    frequency: str = Field(default="daily", description="回测频率")  # daily, hourly, minute
    
    # 风险参数
    max_drawdown_limit: Optional[Decimal] = Field(default=None, description="最大回撤限制")
    stop_loss_pct: Optional[Decimal] = Field(default=None, description="止损比例")
    
    # 高级参数
    warmup_period: int = Field(default=252, description="预热期（交易日）", ge=0)
    lookahead_bias: bool = Field(default=False, description="是否允许前视偏差")
    survivorship_bias: bool = Field(default=False, description="是否考虑幸存者偏差")
    
    created_time: datetime = Field(default_factory=datetime.now, description="创建时间")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="配置元数据")
    
    @validator('end_date')
    def validate_dates(cls, v, values):
        start_date = values.get('start_date')
        if start_date and v <= start_date:
            raise ValueError('结束日期必须晚于开始日期')
        return v


class TradeSimulation(BaseModel):
    """交易仿真模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="交易ID")
    backtest_id: str = Field(description="回测ID", min_length=1)
    strategy_id: str = Field(description="策略ID", min_length=1)
    
    symbol: str = Field(description="交易标的", min_length=1)
    trade_type: str = Field(description="交易类型")  # buy, sell, short, cover
    
    signal_time: datetime = Field(description="信号时间")
    execution_time: datetime = Field(description="执行时间")
    
    signal_price: Decimal = Field(description="信号价格", gt=0)
    execution_price: Decimal = Field(description="执行价格", gt=0)
    
    quantity: Decimal = Field(description="交易数量", gt=0)
    commission: Decimal = Field(default=Decimal('0'), description="手续费", ge=0)
    slippage: Decimal = Field(default=Decimal('0'), description="滑点", ge=0)
    
    pnl: Decimal = Field(default=Decimal('0'), description="盈亏")
    
    metadata: Dict[str, Any] = Field(default_factory=dict, description="交易元数据")


class BacktestMetrics(BaseModel):
    """回测指标模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    # 收益指标
    total_return: Decimal = Field(description="总收益率")
    annualized_return: Decimal = Field(description="年化收益率")
    benchmark_return: Decimal = Field(description="基准收益率")
    excess_return: Decimal = Field(description="超额收益率")
    
    # 风险指标
    volatility: Decimal = Field(description="波动率")
    sharpe_ratio: Decimal = Field(description="夏普比率")
    sortino_ratio: Decimal = Field(description="Sortino比率")
    calmar_ratio: Decimal = Field(description="Calmar比率")
    
    # 回撤指标
    max_drawdown: Decimal = Field(description="最大回撤")
    max_drawdown_duration: int = Field(description="最大回撤持续期", ge=0)
    avg_drawdown: Decimal = Field(description="平均回撤")
    
    # 交易指标
    total_trades: int = Field(description="总交易次数", ge=0)
    win_rate: Decimal = Field(description="胜率", ge=0, le=1)
    profit_factor: Decimal = Field(description="盈利因子", ge=0)
    
    # Beta和Alpha
    beta: Decimal = Field(description="贝塔系数")
    alpha: Decimal = Field(description="阿尔法")
    
    # VaR指标
    var_95: Decimal = Field(description="95% VaR")
    cvar_95: Decimal = Field(description="95% CVaR")
    
    # 其他指标
    information_ratio: Decimal = Field(description="信息比率")
    tracking_error: Decimal = Field(description="跟踪误差")


class DrawdownAnalysis(BaseModel):
    """回撤分析模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    max_drawdown: Decimal = Field(description="最大回撤")
    max_drawdown_start: datetime = Field(description="最大回撤开始时间")
    max_drawdown_end: datetime = Field(description="最大回撤结束时间")
    max_drawdown_duration: int = Field(description="最大回撤持续天数", ge=0)
    
    avg_drawdown: Decimal = Field(description="平均回撤")
    drawdown_frequency: Decimal = Field(description="回撤频率")
    
    recovery_time_avg: Decimal = Field(description="平均恢复时间（天）", ge=0)
    recovery_time_max: int = Field(description="最长恢复时间（天）", ge=0)
    
    drawdown_periods: List[Dict[str, Any]] = Field(description="回撤期间详情")
    
    # 回撤分布分析
    drawdown_percentiles: Dict[str, Decimal] = Field(description="回撤分位数")


class PerformanceMetrics(BaseModel):
    """绩效指标模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    # 基础收益指标
    cumulative_return: Decimal = Field(description="累计收益率")
    annualized_return: Decimal = Field(description="年化收益率")
    monthly_returns: List[Decimal] = Field(description="月度收益率")
    
    # 风险调整指标
    sharpe_ratio: Decimal = Field(description="夏普比率")
    sortino_ratio: Decimal = Field(description="Sortino比率")
    omega_ratio: Decimal = Field(description="Omega比率")
    
    # 相对表现指标
    tracking_error: Decimal = Field(description="跟踪误差")
    information_ratio: Decimal = Field(description="信息比率")
    upside_capture: Decimal = Field(description="上行捕获率")
    downside_capture: Decimal = Field(description="下行捕获率")
    
    # 统计特征
    skewness: Decimal = Field(description="偏度")
    kurtosis: Decimal = Field(description="峰度")
    var_ratio: Decimal = Field(description="方差比率")


class RiskMetrics(BaseModel):
    """风险指标模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    # VaR指标
    var_1d_95: Decimal = Field(description="1日95% VaR")
    var_1d_99: Decimal = Field(description="1日99% VaR")
    var_10d_95: Decimal = Field(description="10日95% VaR")
    
    # CVaR指标
    cvar_95: Decimal = Field(description="95% CVaR")
    cvar_99: Decimal = Field(description="99% CVaR")
    
    # 极值风险
    maximum_loss: Decimal = Field(description="最大单日亏损")
    tail_ratio: Decimal = Field(description="尾部比率")
    
    # 流动性风险
    liquidity_risk_score: Decimal = Field(description="流动性风险评分", ge=0, le=1)
    
    # 集中度风险
    concentration_risk: Dict[str, Decimal] = Field(description="集中度风险")
    herfindahl_index: Decimal = Field(description="赫芬达尔指数", ge=0, le=1)


class BacktestResult(BaseModel):
    """回测结果模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="回测结果ID")
    config_id: str = Field(description="配置ID", min_length=1)
    backtest_name: str = Field(description="回测名称", min_length=1)
    
    status: BacktestStatus = Field(description="回测状态")
    
    start_time: datetime = Field(description="开始时间")
    end_time: Optional[datetime] = Field(default=None, description="结束时间")
    
    # 核心结果
    performance_metrics: PerformanceMetrics = Field(description="绩效指标")
    risk_metrics: RiskMetrics = Field(description="风险指标")
    drawdown_analysis: DrawdownAnalysis = Field(description="回撤分析")
    
    # 交易记录
    trade_simulations: List[TradeSimulation] = Field(description="交易仿真记录")
    
    # 时间序列数据
    equity_curve: Dict[str, Decimal] = Field(description="资金曲线")  # date -> equity
    returns_series: Dict[str, Decimal] = Field(description="收益率序列")  # date -> return
    positions_over_time: Dict[str, Dict[str, Decimal]] = Field(description="持仓变化")  # date -> {symbol: weight}
    
    # 基准比较
    benchmark_metrics: Optional[PerformanceMetrics] = Field(default=None, description="基准指标")
    relative_performance: Optional[Dict[str, Decimal]] = Field(default=None, description="相对表现")
    
    # 成本分析
    total_commission: Decimal = Field(description="总手续费", ge=0)
    total_slippage: Decimal = Field(description="总滑点成本", ge=0)
    turnover_rate: Decimal = Field(description="换手率", ge=0)
    
    metadata: Dict[str, Any] = Field(default_factory=dict, description="回测元数据")
    
    @property
    def duration_days(self) -> int:
        """回测持续天数"""
        if self.end_time:
            return (self.end_time - self.start_time).days
        return 0
    
    @property
    def profit_factor(self) -> Decimal:
        """盈利因子"""
        winning_trades = [t for t in self.trade_simulations if t.pnl > 0]
        losing_trades = [t for t in self.trade_simulations if t.pnl < 0]
        
        total_profits = sum(t.pnl for t in winning_trades)
        total_losses = sum(abs(t.pnl) for t in losing_trades)
        
        return total_profits / total_losses if total_losses > 0 else Decimal('0')


class BacktestReport(BaseModel):
    """回测报告模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="报告ID")
    backtest_result_id: str = Field(description="回测结果ID", min_length=1)
    
    report_type: str = Field(description="报告类型")  # summary, detailed, risk_analysis
    generation_time: datetime = Field(default_factory=datetime.now, description="生成时间")
    
    # 执行摘要
    executive_summary: Dict[str, Any] = Field(description="执行摘要")
    
    # 详细分析
    performance_analysis: Dict[str, Any] = Field(description="绩效分析")
    risk_analysis: Dict[str, Any] = Field(description="风险分析")
    trade_analysis: Dict[str, Any] = Field(description="交易分析")
    
    # 策略分析
    strategy_attribution: Dict[str, Any] = Field(description="策略归因")
    factor_exposure: Dict[str, Any] = Field(description="因子暴露")
    
    # 建议
    recommendations: List[str] = Field(default_factory=list, description="优化建议")
    risk_warnings: List[str] = Field(default_factory=list, description="风险警告")
    
    # 图表数据
    charts_data: Dict[str, Any] = Field(default_factory=dict, description="图表数据")
    
    metadata: Dict[str, Any] = Field(default_factory=dict, description="报告元数据")


class SimulationEngine(BaseModel):
    """仿真引擎模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="引擎ID")
    name: str = Field(description="引擎名称", min_length=1)
    engine_type: SimulationEngineType = Field(description="引擎类型")
    
    # 配置参数
    parameters: Dict[str, Any] = Field(default_factory=dict, description="引擎参数")
    
    # 性能参数
    max_concurrent_backtests: int = Field(default=5, description="最大并发回测数", ge=1)
    memory_limit_mb: int = Field(default=4096, description="内存限制(MB)", gt=0)
    
    # 精度参数
    price_precision: int = Field(default=4, description="价格精度", ge=2, le=8)
    time_precision: str = Field(default="second", description="时间精度")
    
    # 优化参数
    enable_parallel: bool = Field(default=True, description="是否启用并行")
    chunk_size: int = Field(default=1000, description="数据块大小", gt=0)
    
    created_time: datetime = Field(default_factory=datetime.now, description="创建时间")
    last_used: Optional[datetime] = Field(default=None, description="最后使用时间")
    
    is_active: bool = Field(default=True, description="是否激活")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="引擎元数据")


class MarketSimulator(BaseModel):
    """市场仿真器模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="仿真器ID")
    name: str = Field(description="仿真器名称", min_length=1)
    market_model: MarketModelType = Field(description="市场模型类型")
    
    # 模型参数
    drift: Optional[Decimal] = Field(default=None, description="漂移项")
    volatility: Optional[Decimal] = Field(default=None, description="波动率")
    jump_intensity: Optional[Decimal] = Field(default=None, description="跳跃强度")
    jump_mean: Optional[Decimal] = Field(default=None, description="跳跃均值")
    jump_std: Optional[Decimal] = Field(default=None, description="跳跃标准差")
    
    # 制度转换参数（如果适用）
    regime_params: Optional[Dict[str, Any]] = Field(default=None, description="制度转换参数")
    
    # 历史数据参数
    use_historical_correlation: bool = Field(default=True, description="使用历史相关性")
    correlation_window: int = Field(default=252, description="相关性窗口", gt=0)
    
    # 仿真质量参数
    random_seed: Optional[int] = Field(default=None, description="随机种子")
    simulation_paths: int = Field(default=1000, description="仿真路径数", gt=0)
    
    metadata: Dict[str, Any] = Field(default_factory=dict, description="仿真器元数据")


class BacktestBenchmark(BaseModel):
    """回测基准模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    symbol: str = Field(description="基准标的", min_length=1)
    name: str = Field(description="基准名称", min_length=1)
    
    # 基准数据
    returns_series: Dict[str, Decimal] = Field(description="基准收益率序列")
    cumulative_returns: Dict[str, Decimal] = Field(description="基准累计收益")
    
    # 基准指标
    total_return: Decimal = Field(description="基准总收益")
    volatility: Decimal = Field(description="基准波动率")
    max_drawdown: Decimal = Field(description="基准最大回撤")
    sharpe_ratio: Decimal = Field(description="基准夏普比率")
    
    metadata: Dict[str, Any] = Field(default_factory=dict, description="基准元数据")


class BacktestValidation(BaseModel):
    """回测验证模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    backtest_id: str = Field(description="回测ID", min_length=1)
    validation_type: str = Field(description="验证类型")  # walk_forward, monte_carlo, bootstrap
    
    # 验证结果
    is_robust: bool = Field(description="是否稳健")
    confidence_level: Decimal = Field(description="置信水平", ge=0, le=1)
    
    # 样本外测试
    out_of_sample_return: Optional[Decimal] = Field(default=None, description="样本外收益")
    out_of_sample_sharpe: Optional[Decimal] = Field(default=None, description="样本外夏普比率")
    
    # 稳健性指标
    return_stability: Decimal = Field(description="收益稳定性", ge=0, le=1)
    parameter_sensitivity: Dict[str, Decimal] = Field(description="参数敏感性")
    
    # 验证详情
    validation_periods: List[Dict[str, Any]] = Field(description="验证期间")
    validation_metrics: Dict[str, Any] = Field(description="验证指标")
    
    validation_date: datetime = Field(default_factory=datetime.now, description="验证日期")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="验证元数据")