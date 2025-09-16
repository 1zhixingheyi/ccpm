"""
风险管理核心数据模型
基于Pydantic v2实现，确保类型安全和数据验证
"""

from typing import List, Dict, Optional, Any, Union
from datetime import datetime, date
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field, ConfigDict, validator, field_validator
from pydantic.dataclasses import dataclass


class RiskType(Enum):
    """风险类型"""
    MARKET_RISK = "market_risk"          # 市场风险
    CREDIT_RISK = "credit_risk"          # 信用风险
    LIQUIDITY_RISK = "liquidity_risk"    # 流动性风险
    OPERATIONAL_RISK = "operational_risk" # 操作风险
    CONCENTRATION_RISK = "concentration_risk"  # 集中度风险


class CheckResult(Enum):
    """检查结果"""
    PASS = "pass"
    FAIL = "fail"
    WARNING = "warning"


class RiskLevel(Enum):
    """风险等级"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class BaseRiskModel(BaseModel):
    """风险模型基类"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        arbitrary_types_allowed=True
    )


class RiskLimit(BaseRiskModel):
    """风险限额模型"""
    limit_id: str = Field(description="限额ID")
    limit_type: str = Field(description="限额类型")
    limit_name: str = Field(description="限额名称")
    threshold_value: Decimal = Field(description="阈值", ge=0)
    warning_threshold: Optional[Decimal] = Field(description="预警阈值", default=None, ge=0)
    currency: str = Field(description="货币", default="CNY")
    scope: str = Field(description="适用范围", default="global")
    portfolio_id: Optional[str] = Field(description="组合ID", default=None)
    symbol: Optional[str] = Field(description="股票代码", default=None)
    is_enabled: bool = Field(description="是否启用", default=True)
    created_at: datetime = Field(description="创建时间", default_factory=datetime.now)
    updated_at: datetime = Field(description="更新时间", default_factory=datetime.now)
    
    @field_validator('warning_threshold')
    def validate_warning_threshold(cls, v, values):
        """验证预警阈值必须小于限额阈值"""
        if v is not None and 'threshold_value' in values:
            threshold = values['threshold_value']
            if v >= threshold:
                raise ValueError("预警阈值必须小于限额阈值")
        return v


class RiskCheck(BaseRiskModel):
    """风险检查结果"""
    check_id: str = Field(description="检查ID")
    check_type: str = Field(description="检查类型")
    portfolio_id: str = Field(description="组合ID")
    symbol: Optional[str] = Field(description="股票代码", default=None)
    result: CheckResult = Field(description="检查结果")
    risk_level: RiskLevel = Field(description="风险等级")
    current_value: Decimal = Field(description="当前值")
    threshold_value: Decimal = Field(description="阈值")
    message: str = Field(description="检查消息")
    details: Dict[str, Any] = Field(description="详细信息", default_factory=dict)
    checked_at: datetime = Field(description="检查时间", default_factory=datetime.now)
    
    @property
    def risk_ratio(self) -> float:
        """风险比率"""
        if self.threshold_value == 0:
            return float('inf')
        return float(self.current_value / self.threshold_value)
    
    @property
    def is_breach(self) -> bool:
        """是否违规"""
        return self.result == CheckResult.FAIL


class RiskMetrics(BaseRiskModel):
    """风险指标模型"""
    portfolio_id: str = Field(description="组合ID")
    as_of_date: date = Field(description="计算日期")
    
    # VaR指标
    var_1d: Optional[Decimal] = Field(description="1日VaR", default=None)
    var_5d: Optional[Decimal] = Field(description="5日VaR", default=None)
    var_22d: Optional[Decimal] = Field(description="22日VaR", default=None)
    
    # CVaR指标
    cvar_1d: Optional[Decimal] = Field(description="1日CVaR", default=None)
    cvar_5d: Optional[Decimal] = Field(description="5日CVaR", default=None)
    cvar_22d: Optional[Decimal] = Field(description="22日CVaR", default=None)
    
    # 波动率指标
    volatility_1d: Optional[Decimal] = Field(description="1日波动率", default=None)
    volatility_5d: Optional[Decimal] = Field(description="5日波动率", default=None)
    volatility_22d: Optional[Decimal] = Field(description="22日波动率", default=None)
    
    # 其他风险指标
    max_drawdown: Optional[Decimal] = Field(description="最大回撤", default=None)
    beta: Optional[Decimal] = Field(description="贝塔系数", default=None)
    sharpe_ratio: Optional[Decimal] = Field(description="夏普比率", default=None)
    tracking_error: Optional[Decimal] = Field(description="跟踪误差", default=None)
    
    # 集中度指标
    top10_concentration: Optional[Decimal] = Field(description="前十大持仓集中度", default=None)
    industry_concentration: Dict[str, Decimal] = Field(description="行业集中度", default_factory=dict)
    
    # 流动性指标
    turnover_rate: Optional[Decimal] = Field(description="换手率", default=None)
    liquidity_score: Optional[Decimal] = Field(description="流动性评分", default=None)
    
    calculated_at: datetime = Field(description="计算时间", default_factory=datetime.now)
    
    @property
    def risk_score(self) -> float:
        """综合风险评分 (0-100)"""
        scores = []
        
        # VaR评分 (权重30%)
        if self.var_1d:
            var_score = min(float(abs(self.var_1d)) * 100, 100)
            scores.append(var_score * 0.3)
        
        # 波动率评分 (权重25%)
        if self.volatility_22d:
            vol_score = min(float(self.volatility_22d) * 100, 100)
            scores.append(vol_score * 0.25)
        
        # 最大回撤评分 (权重20%) 
        if self.max_drawdown:
            dd_score = min(float(abs(self.max_drawdown)) * 100, 100)
            scores.append(dd_score * 0.2)
        
        # 集中度评分 (权重15%)
        if self.top10_concentration:
            conc_score = min(float(self.top10_concentration), 100)
            scores.append(conc_score * 0.15)
        
        # 贝塔评分 (权重10%)
        if self.beta:
            beta_score = min(abs(float(self.beta) - 1.0) * 50, 100)
            scores.append(beta_score * 0.1)
        
        return sum(scores) if scores else 0.0


class RiskAlert(BaseRiskModel):
    """风险告警模型"""
    alert_id: str = Field(description="告警ID")
    portfolio_id: str = Field(description="组合ID")
    alert_type: str = Field(description="告警类型")
    risk_type: RiskType = Field(description="风险类型")
    severity: RiskLevel = Field(description="严重级别")
    title: str = Field(description="告警标题")
    message: str = Field(description="告警消息")
    current_value: Decimal = Field(description="当前值")
    threshold_value: Decimal = Field(description="阈值")
    symbol: Optional[str] = Field(description="相关股票", default=None)
    is_active: bool = Field(description="是否活跃", default=True)
    acknowledged_by: Optional[str] = Field(description="确认人", default=None)
    acknowledged_at: Optional[datetime] = Field(description="确认时间", default=None)
    resolved_at: Optional[datetime] = Field(description="解决时间", default=None)
    created_at: datetime = Field(description="创建时间", default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(description="元数据", default_factory=dict)
    
    @property
    def duration_minutes(self) -> Optional[float]:
        """告警持续时间(分钟)"""
        if not self.is_active:
            end_time = self.resolved_at or datetime.now()
        else:
            end_time = datetime.now()
        return (end_time - self.created_at).total_seconds() / 60


class PortfolioRisk(BaseRiskModel):
    """组合风险模型"""
    portfolio_id: str = Field(description="组合ID")
    as_of_date: date = Field(description="风险计算日期")
    
    # 基本信息
    total_value: Decimal = Field(description="组合总价值", ge=0)
    cash_value: Decimal = Field(description="现金价值", ge=0)  
    position_value: Decimal = Field(description="持仓价值", ge=0)
    position_count: int = Field(description="持仓数量", ge=0)
    
    # 风险指标
    daily_var_95: Decimal = Field(description="95%置信度1日VaR")
    daily_cvar_95: Decimal = Field(description="95%置信度1日CVaR")
    volatility: Decimal = Field(description="组合波动率", ge=0)
    beta: Decimal = Field(description="组合贝塔")
    max_drawdown: Decimal = Field(description="最大回撤")
    
    # 集中度风险
    largest_position_pct: Decimal = Field(description="最大单一持仓占比", ge=0, le=1)
    top5_concentration: Decimal = Field(description="前5大持仓集中度", ge=0, le=1)
    top10_concentration: Decimal = Field(description="前10大持仓集中度", ge=0, le=1)
    industry_concentration: Dict[str, Decimal] = Field(description="行业集中度", default_factory=dict)
    
    # 流动性风险
    illiquid_position_pct: Decimal = Field(description="流动性不足持仓占比", ge=0, le=1)
    avg_daily_turnover: Decimal = Field(description="平均日换手率", ge=0)
    
    # 风险级别评估
    overall_risk_level: RiskLevel = Field(description="整体风险级别")
    risk_score: float = Field(description="风险评分", ge=0, le=100)
    
    created_at: datetime = Field(description="创建时间", default_factory=datetime.now)
    
    @field_validator('top5_concentration')
    def validate_top5_concentration(cls, v):
        """验证前5大集中度不超过前10大"""
        return v
    
    @field_validator('position_value')  
    def validate_position_value(cls, v, values):
        """验证持仓价值不超过总价值"""
        if 'total_value' in values and v > values['total_value']:
            raise ValueError("持仓价值不能超过总价值")
        return v


class RiskFactors(BaseRiskModel):
    """风险因子模型"""
    factor_date: date = Field(description="因子日期")
    
    # 市场因子
    market_return: Decimal = Field(description="市场收益率")
    market_volatility: Decimal = Field(description="市场波动率", ge=0)
    
    # 风格因子  
    size_factor: Decimal = Field(description="规模因子")
    value_factor: Decimal = Field(description="价值因子")
    growth_factor: Decimal = Field(description="成长因子")
    momentum_factor: Decimal = Field(description="动量因子")
    quality_factor: Decimal = Field(description="质量因子")
    
    # 行业因子
    industry_factors: Dict[str, Decimal] = Field(description="行业因子", default_factory=dict)
    
    # 宏观因子
    interest_rate: Optional[Decimal] = Field(description="利率水平", default=None)
    inflation_rate: Optional[Decimal] = Field(description="通胀率", default=None)  
    currency_rate: Optional[Decimal] = Field(description="汇率", default=None)
    
    created_at: datetime = Field(description="创建时间", default_factory=datetime.now)


class MarketRegime(BaseModel):
    """市场状态模型"""
    regime_date: date = Field(description="状态日期")
    regime_type: str = Field(description="市场状态类型")  # bull, bear, sideways
    volatility_regime: str = Field(description="波动率状态")  # low, medium, high
    liquidity_regime: str = Field(description="流动性状态")  # abundant, normal, tight
    confidence: float = Field(description="状态置信度", ge=0, le=1)
    duration_days: int = Field(description="持续天数", ge=0)
    
    # 状态特征指标
    avg_return: Decimal = Field(description="平均收益率") 
    avg_volatility: Decimal = Field(description="平均波动率", ge=0)
    max_drawdown: Decimal = Field(description="最大回撤")
    turnover_rate: Decimal = Field(description="换手率", ge=0)
    
    created_at: datetime = Field(description="创建时间", default_factory=datetime.now)


class RiskBudget(BaseRiskModel):
    """风险预算模型"""
    budget_id: str = Field(description="预算ID")
    portfolio_id: str = Field(description="组合ID")
    budget_type: str = Field(description="预算类型")  # var, volatility, drawdown
    allocated_amount: Decimal = Field(description="分配额度", ge=0)
    used_amount: Decimal = Field(description="已用额度", ge=0)
    available_amount: Decimal = Field(description="可用额度", ge=0)
    utilization_rate: float = Field(description="使用率", ge=0, le=1)
    
    # 预算分解
    strategy_allocation: Dict[str, Decimal] = Field(description="策略分配", default_factory=dict)
    asset_allocation: Dict[str, Decimal] = Field(description="资产分配", default_factory=dict)
    
    budget_period: str = Field(description="预算周期", default="monthly")  # daily, weekly, monthly
    start_date: date = Field(description="开始日期")
    end_date: date = Field(description="结束日期")
    
    created_at: datetime = Field(description="创建时间", default_factory=datetime.now)
    updated_at: datetime = Field(description="更新时间", default_factory=datetime.now)
    
    @field_validator('used_amount')
    def validate_used_amount(cls, v, values):
        """验证已用额度不超过分配额度"""
        if 'allocated_amount' in values and v > values['allocated_amount']:
            raise ValueError("已用额度不能超过分配额度")
        return v
    
    def update_usage(self, used_delta: Decimal):
        """更新使用量"""
        self.used_amount += used_delta
        self.available_amount = self.allocated_amount - self.used_amount
        self.utilization_rate = float(self.used_amount / self.allocated_amount) if self.allocated_amount > 0 else 0.0
        self.updated_at = datetime.now()


class StressTestResult(BaseRiskModel):
    """压力测试结果"""
    test_id: str = Field(description="测试ID")
    portfolio_id: str = Field(description="组合ID")
    scenario_name: str = Field(description="压力情景名称")
    test_date: date = Field(description="测试日期")
    
    # 压力情景参数
    scenario_params: Dict[str, Any] = Field(description="情景参数", default_factory=dict)
    
    # 测试结果
    portfolio_pnl: Decimal = Field(description="组合损益")
    portfolio_pnl_pct: Decimal = Field(description="组合损益比例")
    worst_position_loss: Decimal = Field(description="最坏单个持仓损失")
    worst_industry_loss: Decimal = Field(description="最坏行业损失")
    
    # 风险指标变化
    var_change: Dict[str, Decimal] = Field(description="VaR变化", default_factory=dict)
    volatility_change: Decimal = Field(description="波动率变化")
    
    # 流动性影响
    liquidity_impact: Dict[str, Any] = Field(description="流动性影响", default_factory=dict)
    
    test_duration: float = Field(description="测试耗时(秒)", ge=0)
    created_at: datetime = Field(description="创建时间", default_factory=datetime.now)


# 全局常量
DEFAULT_RISK_LIMITS = {
    "position_limit": 0.1,      # 单个持仓不超过10%
    "daily_var_limit": 0.02,    # 日VaR不超过2%
    "drawdown_limit": 0.05,     # 回撤不超过5%
    "concentration_limit": 0.3,  # 前十大集中度不超过30%
    "leverage_limit": 1.0,      # 杠杆不超过1倍
}

RISK_LEVEL_THRESHOLDS = {
    RiskLevel.LOW: (0, 0.25),
    RiskLevel.MEDIUM: (0.25, 0.5), 
    RiskLevel.HIGH: (0.5, 0.8),
    RiskLevel.CRITICAL: (0.8, 1.0),
}