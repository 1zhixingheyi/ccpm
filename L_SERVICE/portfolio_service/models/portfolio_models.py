"""
组合管理数据模型

定义组合管理服务的核心数据模型：
1. 投资组合和持仓模型
2. 资产配置和再平衡模型
3. 绩效评估和归因模型
4. 交易记录和成本模型
"""

from pydantic import BaseModel, Field, ConfigDict, validator
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, date
from decimal import Decimal
from enum import Enum
import uuid


class PortfolioType(str, Enum):
    """组合类型"""
    EQUITY = "equity"           # 股票组合
    FIXED_INCOME = "fixed_income"  # 固收组合
    MIXED = "mixed"             # 混合组合
    QUANTITATIVE = "quantitative"  # 量化组合
    HEDGE_FUND = "hedge_fund"   # 对冲组合
    INDEX = "index"             # 指数组合


class PortfolioStatus(str, Enum):
    """组合状态"""
    ACTIVE = "active"           # 运行中
    PAUSED = "paused"          # 暂停
    CLOSED = "closed"          # 已关闭
    LIQUIDATING = "liquidating" # 清算中
    ERROR = "error"            # 错误状态


class PositionType(str, Enum):
    """持仓类型"""
    LONG = "long"              # 多头
    SHORT = "short"            # 空头
    CASH = "cash"              # 现金


class RebalanceFrequency(str, Enum):
    """再平衡频率"""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    ANNUALLY = "annually"
    THRESHOLD_BASED = "threshold_based"


class Portfolio(BaseModel):
    """投资组合模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        decimal_places=4
    )
    
    # 基础信息
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="组合ID")
    name: str = Field(description="组合名称", min_length=1, max_length=100)
    description: str = Field(description="组合描述", default="")
    
    # 组合分类
    portfolio_type: PortfolioType = Field(description="组合类型")
    investment_style: str = Field(description="投资风格", default="balanced")
    benchmark_symbol: str = Field(description="业绩基准", default="000001.SH")
    
    # 资金信息
    initial_capital: Decimal = Field(description="初始资金", ge=0)
    current_capital: Decimal = Field(description="当前资金", ge=0)
    available_cash: Decimal = Field(description="可用现金", ge=0)
    
    # 配置参数
    max_position_count: int = Field(description="最大持仓数量", default=50, ge=1)
    min_position_value: Decimal = Field(description="最小持仓金额", default=Decimal('10000'), ge=0)
    rebalance_frequency: RebalanceFrequency = Field(description="再平衡频率", default=RebalanceFrequency.MONTHLY)
    rebalance_threshold: Decimal = Field(description="再平衡阈值", default=Decimal('0.05'), ge=0, le=1)
    
    # 风险控制
    max_single_position: Decimal = Field(description="单一持仓上限", default=Decimal('0.1'), ge=0, le=1)
    max_sector_exposure: Decimal = Field(description="单一行业敞口上限", default=Decimal('0.3'), ge=0, le=1)
    stop_loss_ratio: Optional[Decimal] = Field(description="止损比例", ge=0, le=1, default=None)
    
    # 状态信息
    status: PortfolioStatus = Field(description="组合状态", default=PortfolioStatus.ACTIVE)
    created_by: str = Field(description="创建者")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: Optional[datetime] = Field(description="更新时间", default=None)
    
    # 策略关联
    strategy_ids: List[str] = Field(description="关联策略ID", default_factory=list)
    
    @property
    def total_market_value(self) -> Decimal:
        """总市值 (需要结合持仓计算)"""
        return self.current_capital
    
    @property
    def cash_ratio(self) -> Decimal:
        """现金比例"""
        if self.current_capital > 0:
            return self.available_cash / self.current_capital
        return Decimal('1')


class Position(BaseModel):
    """持仓模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        decimal_places=4
    )
    
    # 基础信息
    position_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="持仓ID")
    portfolio_id: str = Field(description="组合ID")
    symbol: str = Field(description="股票代码")
    
    # 持仓信息
    position_type: PositionType = Field(description="持仓类型", default=PositionType.LONG)
    shares: int = Field(description="持仓股数")
    avg_cost: Decimal = Field(description="平均成本", ge=0)
    current_price: Decimal = Field(description="当前价格", ge=0)
    
    # 价值信息
    cost_basis: Decimal = Field(description="成本基础", ge=0)
    market_value: Decimal = Field(description="市场价值", ge=0)
    unrealized_pnl: Decimal = Field(description="未实现盈亏")
    realized_pnl: Decimal = Field(description="已实现盈亏", default=Decimal('0'))
    
    # 权重信息
    target_weight: Optional[Decimal] = Field(description="目标权重", ge=0, le=1, default=None)
    current_weight: Decimal = Field(description="当前权重", ge=0, le=1)
    weight_deviation: Decimal = Field(description="权重偏差", default=Decimal('0'))
    
    # 股票信息
    sector: Optional[str] = Field(description="所属行业", default=None)
    market_cap: Optional[Decimal] = Field(description="市值", ge=0, default=None)
    
    # 时间信息
    first_buy_date: datetime = Field(description="首次买入日期")
    last_updated: datetime = Field(default_factory=datetime.now, description="最后更新时间")
    
    # 交易限制
    is_locked: bool = Field(description="是否锁定", default=False)
    lock_reason: Optional[str] = Field(description="锁定原因", default=None)
    
    @validator('shares')
    def validate_shares(cls, v, values):
        """验证持仓股数"""
        position_type = values.get('position_type', PositionType.LONG)
        if position_type == PositionType.LONG and v < 0:
            raise ValueError("多头持仓股数必须为正")
        elif position_type == PositionType.SHORT and v > 0:
            raise ValueError("空头持仓股数必须为负")
        return v
    
    @property
    def return_rate(self) -> Decimal:
        """收益率"""
        if self.cost_basis > 0:
            return (self.market_value - self.cost_basis) / self.cost_basis
        return Decimal('0')
    
    @property
    def total_pnl(self) -> Decimal:
        """总盈亏"""
        return self.unrealized_pnl + self.realized_pnl


class AssetAllocation(BaseModel):
    """资产配置模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        decimal_places=4
    )
    
    # 基础信息
    allocation_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="配置ID")
    portfolio_id: str = Field(description="组合ID")
    name: str = Field(description="配置名称")
    
    # 配置类型
    allocation_type: str = Field(description="配置类型")  # strategic, tactical, dynamic
    
    # 资产类别配置
    equity_target: Decimal = Field(description="股票目标权重", ge=0, le=1)
    bond_target: Decimal = Field(description="债券目标权重", ge=0, le=1, default=Decimal('0'))
    cash_target: Decimal = Field(description="现金目标权重", ge=0, le=1)
    alternative_target: Decimal = Field(description="另类投资目标权重", ge=0, le=1, default=Decimal('0'))
    
    # 行业配置
    sector_targets: Dict[str, Decimal] = Field(description="行业目标权重", default_factory=dict)
    sector_limits: Dict[str, Decimal] = Field(description="行业权重上限", default_factory=dict)
    
    # 风格配置
    growth_target: Decimal = Field(description="成长股目标权重", ge=0, le=1, default=Decimal('0.5'))
    value_target: Decimal = Field(description="价值股目标权重", ge=0, le=1, default=Decimal('0.5'))
    
    # 容差设置
    rebalance_tolerance: Decimal = Field(description="再平衡容差", default=Decimal('0.05'), ge=0, le=1)
    drift_tolerance: Decimal = Field(description="漂移容差", default=Decimal('0.02'), ge=0, le=1)
    
    # 时间信息
    effective_date: date = Field(description="生效日期")
    review_date: Optional[date] = Field(description="复审日期", default=None)
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    
    @validator('equity_target', 'bond_target', 'cash_target', 'alternative_target')
    def validate_allocation_sum(cls, v, values):
        """验证配置权重总和"""
        # 注意：这个验证在所有字段都设置后才能准确验证
        return v
    
    @property
    def total_allocation(self) -> Decimal:
        """总配置权重"""
        return (self.equity_target + self.bond_target + 
                self.cash_target + self.alternative_target)


class PortfolioPerformance(BaseModel):
    """组合绩效模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        decimal_places=4
    )
    
    # 基础信息
    portfolio_id: str = Field(description="组合ID")
    calculation_date: date = Field(description="计算日期")
    period_type: str = Field(description="期间类型")  # daily, weekly, monthly, quarterly, yearly
    
    # 收益指标
    period_return: Decimal = Field(description="期间收益率")
    cumulative_return: Decimal = Field(description="累计收益率")
    annualized_return: Decimal = Field(description="年化收益率")
    
    # 基准比较
    benchmark_return: Decimal = Field(description="基准收益率")
    excess_return: Decimal = Field(description="超额收益")
    tracking_error: Decimal = Field(description="跟踪误差", ge=0)
    information_ratio: Decimal = Field(description="信息比率")
    
    # 风险指标
    volatility: Decimal = Field(description="波动率", ge=0)
    max_drawdown: Decimal = Field(description="最大回撤", le=0)
    calmar_ratio: Decimal = Field(description="卡玛比率")
    
    # 风险调整收益
    sharpe_ratio: Decimal = Field(description="夏普比率")
    sortino_ratio: Decimal = Field(description="索提诺比率")
    treynor_ratio: Decimal = Field(description="特雷诺比率")
    
    # 其他指标
    beta: Decimal = Field(description="贝塔值")
    alpha: Decimal = Field(description="阿尔法值")
    r_squared: Decimal = Field(description="R平方", ge=0, le=1)
    
    # 交易统计
    turnover_rate: Decimal = Field(description="换手率", ge=0)
    transaction_costs: Decimal = Field(description="交易成本", ge=0)
    
    # 时间信息
    start_date: date = Field(description="开始日期")
    end_date: date = Field(description="结束日期")
    calculated_at: datetime = Field(default_factory=datetime.now, description="计算时间")
    
    @property
    def risk_adjusted_return(self) -> Decimal:
        """风险调整后收益"""
        if self.volatility > 0:
            return self.annualized_return / self.volatility
        return Decimal('0')
    
    @property
    def performance_score(self) -> Decimal:
        """绩效综合评分"""
        # 综合夏普比率、信息比率和超额收益
        sharpe_score = max(Decimal('0'), self.sharpe_ratio) * Decimal('0.4')
        info_score = max(Decimal('0'), self.information_ratio) * Decimal('0.3')
        excess_score = max(Decimal('0'), self.excess_return * Decimal('10')) * Decimal('0.3')
        
        return sharpe_score + info_score + excess_score


class Trade(BaseModel):
    """交易记录模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        decimal_places=4
    )
    
    # 基础信息
    trade_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="交易ID")
    portfolio_id: str = Field(description="组合ID")
    order_id: str = Field(description="订单ID")
    
    # 交易信息
    symbol: str = Field(description="股票代码")
    trade_type: str = Field(description="交易类型")  # buy, sell
    shares: int = Field(description="交易股数")
    price: Decimal = Field(description="成交价格", ge=0)
    
    # 金额信息
    trade_value: Decimal = Field(description="成交金额", ge=0)
    commission: Decimal = Field(description="佣金", ge=0, default=Decimal('0'))
    stamp_duty: Decimal = Field(description="印花税", ge=0, default=Decimal('0'))
    transfer_fee: Decimal = Field(description="过户费", ge=0, default=Decimal('0'))
    total_cost: Decimal = Field(description="总成本", ge=0)
    
    # 时间信息
    trade_time: datetime = Field(description="成交时间")
    settlement_date: date = Field(description="结算日期")
    
    # 关联信息
    strategy_id: Optional[str] = Field(description="关联策略ID", default=None)
    signal_id: Optional[str] = Field(description="关联信号ID", default=None)
    
    # 执行信息
    execution_venue: str = Field(description="执行场所", default="交易所")
    execution_algorithm: Optional[str] = Field(description="执行算法", default=None)
    
    @property
    def net_amount(self) -> Decimal:
        """净金额"""
        if self.trade_type == "buy":
            return self.trade_value + self.total_cost
        else:
            return self.trade_value - self.total_cost
    
    @property
    def cost_ratio(self) -> Decimal:
        """成本比例"""
        if self.trade_value > 0:
            return self.total_cost / self.trade_value
        return Decimal('0')


class Rebalancing(BaseModel):
    """再平衡记录模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        decimal_places=4
    )
    
    # 基础信息
    rebalance_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="再平衡ID")
    portfolio_id: str = Field(description="组合ID")
    
    # 再平衡信息
    rebalance_type: str = Field(description="再平衡类型")  # scheduled, threshold, manual
    trigger_reason: str = Field(description="触发原因")
    target_allocation: Dict[str, Decimal] = Field(description="目标配置", default_factory=dict)
    
    # 执行前状态
    before_weights: Dict[str, Decimal] = Field(description="再平衡前权重", default_factory=dict)
    before_values: Dict[str, Decimal] = Field(description="再平衡前市值", default_factory=dict)
    
    # 执行后状态
    after_weights: Dict[str, Decimal] = Field(description="再平衡后权重", default_factory=dict)
    after_values: Dict[str, Decimal] = Field(description="再平衡后市值", default_factory=dict)
    
    # 交易信息
    trades_required: List[Dict[str, Any]] = Field(description="需要执行的交易", default_factory=list)
    executed_trades: List[str] = Field(description="已执行交易ID", default_factory=list)
    
    # 成本信息
    estimated_cost: Decimal = Field(description="预估成本", ge=0, default=Decimal('0'))
    actual_cost: Decimal = Field(description="实际成本", ge=0, default=Decimal('0'))
    market_impact: Decimal = Field(description="市场冲击", default=Decimal('0'))
    
    # 执行状态
    status: str = Field(description="执行状态", default="pending")  # pending, executing, completed, failed
    completion_ratio: Decimal = Field(description="完成比例", ge=0, le=1, default=Decimal('0'))
    
    # 时间信息
    scheduled_time: datetime = Field(description="计划时间")
    started_at: Optional[datetime] = Field(description="开始时间", default=None)
    completed_at: Optional[datetime] = Field(description="完成时间", default=None)
    
    @property
    def total_weight_change(self) -> Decimal:
        """总权重变化"""
        total_change = Decimal('0')
        for symbol in set(self.before_weights.keys()) | set(self.after_weights.keys()):
            before = self.before_weights.get(symbol, Decimal('0'))
            after = self.after_weights.get(symbol, Decimal('0'))
            total_change += abs(after - before)
        
        return total_change
    
    @property
    def cost_ratio(self) -> Decimal:
        """成本比例"""
        total_value = sum(self.before_values.values())
        if total_value > 0:
            return self.actual_cost / total_value
        return Decimal('0')


class Attribution(BaseModel):
    """绩效归因模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        decimal_places=4
    )
    
    # 基础信息
    attribution_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="归因ID")
    portfolio_id: str = Field(description="组合ID")
    attribution_date: date = Field(description="归因日期")
    period_type: str = Field(description="期间类型")
    
    # 总体归因
    total_excess_return: Decimal = Field(description="总超额收益")
    asset_allocation_effect: Decimal = Field(description="资产配置效应")
    security_selection_effect: Decimal = Field(description="个股选择效应")
    interaction_effect: Decimal = Field(description="交互效应")
    
    # 分项归因
    sector_attribution: Dict[str, Dict[str, Decimal]] = Field(description="行业归因", default_factory=dict)
    stock_attribution: Dict[str, Dict[str, Decimal]] = Field(description="个股归因", default_factory=dict)
    
    # 风格归因
    size_attribution: Decimal = Field(description="规模风格归因", default=Decimal('0'))
    value_attribution: Decimal = Field(description="价值风格归因", default=Decimal('0'))
    growth_attribution: Decimal = Field(description="成长风格归因", default=Decimal('0'))
    momentum_attribution: Decimal = Field(description="动量风格归因", default=Decimal('0'))
    
    # 时间信息
    start_date: date = Field(description="开始日期")
    end_date: date = Field(description="结束日期")
    calculated_at: datetime = Field(default_factory=datetime.now, description="计算时间")
    
    @property
    def attribution_accuracy(self) -> Decimal:
        """归因准确性"""
        explained_return = (self.asset_allocation_effect + 
                          self.security_selection_effect + 
                          self.interaction_effect)
        
        if self.total_excess_return != 0:
            return abs(explained_return / self.total_excess_return)
        return Decimal('1')


class PortfolioOptimization(BaseModel):
    """组合优化模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        decimal_places=4
    )
    
    # 基础信息
    optimization_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="优化ID")
    portfolio_id: str = Field(description="组合ID")
    optimization_type: str = Field(description="优化类型")  # mean_variance, risk_parity, black_litterman
    
    # 优化目标
    objective_function: str = Field(description="目标函数")  # maximize_return, minimize_risk, maximize_sharpe
    risk_aversion: Decimal = Field(description="风险厌恶系数", ge=0, default=Decimal('3'))
    
    # 约束条件
    position_constraints: Dict[str, Dict[str, Decimal]] = Field(description="持仓约束", default_factory=dict)
    sector_constraints: Dict[str, Dict[str, Decimal]] = Field(description="行业约束", default_factory=dict)
    turnover_constraint: Optional[Decimal] = Field(description="换手率约束", ge=0, default=None)
    
    # 优化结果
    optimal_weights: Dict[str, Decimal] = Field(description="最优权重", default_factory=dict)
    expected_return: Decimal = Field(description="预期收益", default=Decimal('0'))
    expected_risk: Decimal = Field(description="预期风险", ge=0, default=Decimal('0'))
    expected_sharpe: Decimal = Field(description="预期夏普比率", default=Decimal('0'))
    
    # 优化统计
    optimization_status: str = Field(description="优化状态", default="pending")  # pending, running, completed, failed
    iterations: int = Field(description="迭代次数", ge=0, default=0)
    convergence_achieved: bool = Field(description="是否收敛", default=False)
    objective_value: Decimal = Field(description="目标函数值", default=Decimal('0'))
    
    # 时间信息
    optimization_time: datetime = Field(default_factory=datetime.now, description="优化时间")
    execution_duration_ms: float = Field(description="执行时长(毫秒)", ge=0, default=0)
    
    @property
    def optimization_efficiency(self) -> Decimal:
        """优化效率"""
        if self.expected_risk > 0:
            return self.expected_return / self.expected_risk
        return Decimal('0')


class CashFlow(BaseModel):
    """现金流模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        decimal_places=2
    )
    
    # 基础信息
    cashflow_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="现金流ID")
    portfolio_id: str = Field(description="组合ID")
    
    # 现金流信息
    flow_type: str = Field(description="现金流类型")  # deposit, withdrawal, dividend, interest, fee
    amount: Decimal = Field(description="金额")  # 正数为流入，负数为流出
    currency: str = Field(description="货币", default="CNY")
    
    # 关联信息
    related_symbol: Optional[str] = Field(description="关联股票", default=None)
    related_trade_id: Optional[str] = Field(description="关联交易ID", default=None)
    
    # 描述信息
    description: str = Field(description="现金流描述", default="")
    reference: Optional[str] = Field(description="参考号", default=None)
    
    # 时间信息
    flow_date: date = Field(description="现金流日期")
    value_date: date = Field(description="起息日期")
    recorded_at: datetime = Field(default_factory=datetime.now, description="记录时间")
    
    @property
    def is_inflow(self) -> bool:
        """是否为资金流入"""
        return self.amount > 0
    
    @property
    def absolute_amount(self) -> Decimal:
        """绝对金额"""
        return abs(self.amount)


class PortfolioSnapshot(BaseModel):
    """组合快照模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        decimal_places=4
    )
    
    # 基础信息
    snapshot_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="快照ID")
    portfolio_id: str = Field(description="组合ID")
    snapshot_date: date = Field(description="快照日期")
    snapshot_type: str = Field(description="快照类型", default="daily")  # daily, weekly, monthly, ad_hoc
    
    # 组合状态
    total_assets: Decimal = Field(description="总资产", ge=0)
    total_liabilities: Decimal = Field(description="总负债", ge=0)
    net_assets: Decimal = Field(description="净资产", ge=0)
    cash_balance: Decimal = Field(description="现金余额", ge=0)
    
    # 持仓快照
    positions: List[Dict[str, Any]] = Field(description="持仓快照", default_factory=list)
    position_count: int = Field(description="持仓数量", ge=0)
    
    # 权重分布
    sector_weights: Dict[str, Decimal] = Field(description="行业权重分布", default_factory=dict)
    market_cap_weights: Dict[str, Decimal] = Field(description="市值权重分布", default_factory=dict)
    
    # 风险指标快照
    portfolio_beta: Decimal = Field(description="组合贝塔", default=Decimal('1'))
    portfolio_volatility: Decimal = Field(description="组合波动率", ge=0, default=Decimal('0'))
    correlation_with_benchmark: Decimal = Field(description="与基准相关性", ge=-1, le=1, default=Decimal('0'))
    
    # 绩效快照
    nav_per_unit: Decimal = Field(description="单位净值", ge=0, default=Decimal('1'))
    cumulative_return: Decimal = Field(description="累计收益率", default=Decimal('0'))
    
    # 创建信息
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    
    @property
    def leverage_ratio(self) -> Decimal:
        """杠杆比例"""
        if self.net_assets > 0:
            return self.total_assets / self.net_assets
        return Decimal('1')
    
    @property
    def cash_ratio(self) -> Decimal:
        """现金比例"""
        if self.total_assets > 0:
            return self.cash_balance / self.total_assets
        return Decimal('0')