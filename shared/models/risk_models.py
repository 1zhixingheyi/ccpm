"""
风险管理相关数据模型

Author: lianghuakaifa_v2 开发团队
Created: 2025-08-31
Version: v1.0

功能说明:
- VaR/CVaR计算请求和响应模型
- 压力测试相关模型
- 风险限额监控模型
- 组合风险分解模型

依赖:
- pydantic: 数据验证和序列化
- typing: 类型注解
"""

from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field, validator
from enum import Enum


class RiskMethod(str, Enum):
    """风险计算方法枚举"""
    HISTORICAL_SIMULATION = "历史模拟法"
    MONTE_CARLO = "蒙特卡洛模拟"
    PARAMETRIC = "参数化方法"
    FILTERED_HISTORICAL = "过滤历史模拟法"


class DistributionType(str, Enum):
    """分布类型枚举"""
    NORMAL = "正态分布"
    T_DISTRIBUTION = "T分布" 
    SKEWED_T = "偏斜T分布"
    GENERALIZED_ERROR = "广义误差分布"


class RiskLevel(str, Enum):
    """风险等级枚举"""
    LOW = "低风险"
    MEDIUM = "中风险"
    HIGH = "高风险"
    EXTREME = "极高风险"


# VaR/CVaR相关模型
class VaRRequest(BaseModel):
    """VaR计算请求"""
    symbol: str = Field(..., description="标的代码")
    method: RiskMethod = Field(RiskMethod.HISTORICAL_SIMULATION, description="计算方法")
    confidence_level: float = Field(0.95, ge=0.5, le=0.999, description="置信水平")
    holding_period: int = Field(1, ge=1, le=252, description="持有期(天)")
    lookback_period: int = Field(252, ge=50, le=2000, description="历史数据回望期(天)")
    distribution: DistributionType = Field(DistributionType.NORMAL, description="分布类型")
    monte_carlo_simulations: int = Field(10000, ge=1000, le=100000, description="蒙特卡洛模拟次数")
    
    @validator('confidence_level')
    def validate_confidence_level(cls, v):
        if not 0.5 <= v <= 0.999:
            raise ValueError('置信水平必须在0.5到0.999之间')
        return v


class VaRResult(BaseModel):
    """VaR计算结果"""
    method: str = Field(..., description="计算方法")
    confidence_level: float = Field(..., description="置信水平")
    holding_period: int = Field(..., description="持有期")
    var_value: float = Field(..., description="VaR值")
    cvar_value: float = Field(..., description="CVaR值")
    statistics: Dict[str, Any] = Field(default_factory=dict, description="统计信息")
    calculation_date: datetime = Field(..., description="计算时间")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class CVaRResult(BaseModel):
    """CVaR计算结果"""
    method: str = Field(..., description="计算方法")
    confidence_level: float = Field(..., description="置信水平")
    cvar_value: float = Field(..., description="CVaR值")
    expected_shortfall: float = Field(..., description="预期损失")
    tail_expectation: float = Field(..., description="尾部期望")
    calculation_date: datetime = Field(..., description="计算时间")


# 压力测试相关模型
class StressScenarioRequest(BaseModel):
    """压力测试场景请求"""
    scenario_name: str = Field(..., description="场景名称")
    market_shocks: Dict[str, float] = Field(..., description="市场冲击")
    correlation_shocks: Dict[str, float] = Field(default_factory=dict, description="相关性冲击")
    volatility_multiplier: float = Field(1.0, ge=0.1, le=10.0, description="波动率倍数")


class StressTestRequest(BaseModel):
    """压力测试请求"""
    portfolio_symbols: List[str] = Field(..., description="组合标的列表")
    scenario_names: List[str] = Field(..., description="压力场景列表")
    confidence_levels: List[float] = Field([0.95, 0.99], description="置信水平列表")
    base_date: Optional[datetime] = Field(None, description="基准日期")
    
    @validator('confidence_levels')
    def validate_confidence_levels(cls, v):
        for level in v:
            if not 0.5 <= level <= 0.999:
                raise ValueError('置信水平必须在0.5到0.999之间')
        return v


class StressTestResult(BaseModel):
    """压力测试结果"""
    scenario_name: str = Field(..., description="场景名称")
    scenario_description: str = Field(..., description="场景描述")
    normal_var: Dict[str, float] = Field(..., description="正常情况VaR")
    stressed_var: Dict[str, float] = Field(..., description="压力情况VaR")
    stress_impact: Dict[str, float] = Field(..., description="压力冲击影响")
    test_date: datetime = Field(..., description="测试日期")


# 组合风险分解模型
class PortfolioVaR(BaseModel):
    """组合VaR分解"""
    total_var: float = Field(..., description="组合总VaR")
    marginal_vars: List[float] = Field(..., description="边际VaR列表")
    component_vars: List[float] = Field(..., description="成分VaR列表")
    risk_contributions: List[float] = Field(..., description="风险贡献度列表")
    asset_weights: List[float] = Field(..., description="资产权重列表")
    asset_symbols: List[str] = Field(..., description="资产代码列表")
    confidence_level: float = Field(..., description="置信水平")
    decomposition_date: datetime = Field(..., description="分解日期")


class RiskMetrics(BaseModel):
    """综合风险指标"""
    var_95: float = Field(..., description="95%置信水平VaR")
    var_99: float = Field(..., description="99%置信水平VaR")
    cvar_95: float = Field(..., description="95%置信水平CVaR")
    cvar_99: float = Field(..., description="99%置信水平CVaR")
    max_drawdown: float = Field(..., description="最大回撤")
    volatility: float = Field(..., description="年化波动率")
    sharpe_ratio: float = Field(..., description="夏普比率")
    skewness: float = Field(..., description="偏度")
    kurtosis: float = Field(..., description="峰度")
    calculation_method: str = Field(..., description="计算方法")
    metrics_date: datetime = Field(..., description="计算日期")


# 风险限额监控模型
class RiskLimit(BaseModel):
    """风险限额设置"""
    limit_name: str = Field(..., description="限额名称")
    limit_type: str = Field(..., description="限额类型")
    limit_value: float = Field(..., description="限额值")
    warning_threshold: float = Field(..., description="预警阈值")
    breach_threshold: float = Field(..., description="违规阈值")
    currency: str = Field("CNY", description="币种")
    effective_date: datetime = Field(..., description="生效日期")
    expiry_date: Optional[datetime] = Field(None, description="到期日期")


class RiskAlert(BaseModel):
    """风险预警"""
    alert_id: str = Field(..., description="预警ID")
    alert_type: str = Field(..., description="预警类型")
    risk_level: RiskLevel = Field(..., description="风险等级")
    asset_symbol: Optional[str] = Field(None, description="资产代码")
    sector: Optional[str] = Field(None, description="行业")
    current_value: float = Field(..., description="当前值")
    limit_value: float = Field(..., description="限额值")
    breach_ratio: float = Field(..., description="违规比例")
    alert_message: str = Field(..., description="预警信息")
    alert_time: datetime = Field(..., description="预警时间")
    is_resolved: bool = Field(False, description="是否已解决")


class RiskMonitoringResult(BaseModel):
    """风险监控结果"""
    monitoring_date: datetime = Field(..., description="监控日期")
    overall_risk_status: str = Field(..., description="整体风险状态")
    total_alerts: int = Field(..., description="预警总数")
    high_risk_alerts: int = Field(..., description="高风险预警数")
    medium_risk_alerts: int = Field(..., description="中风险预警数")
    alerts: List[RiskAlert] = Field(default_factory=list, description="预警详情")
    risk_limits: Dict[str, RiskLimit] = Field(default_factory=dict, description="风险限额配置")
    portfolio_summary: Dict[str, Any] = Field(default_factory=dict, description="组合概要")


# 风险归因分析模型
class RiskAttribution(BaseModel):
    """风险归因分析"""
    attribution_date: datetime = Field(..., description="归因日期")
    total_risk: float = Field(..., description="总风险")
    systematic_risk: float = Field(..., description="系统性风险")
    idiosyncratic_risk: float = Field(..., description="特质风险")
    factor_risks: Dict[str, float] = Field(default_factory=dict, description="因子风险")
    asset_risks: Dict[str, float] = Field(default_factory=dict, description="资产风险")
    sector_risks: Dict[str, float] = Field(default_factory=dict, description="行业风险")
    attribution_method: str = Field(..., description="归因方法")


class BacktestValidation(BaseModel):
    """回测验证结果"""
    validation_period: str = Field(..., description="验证期间")
    var_violations: int = Field(..., description="VaR违规次数")
    expected_violations: int = Field(..., description="预期违规次数")
    violation_rate: float = Field(..., description="违规率")
    kupiec_test_pvalue: float = Field(..., description="Kupiec检验P值")
    christoffersen_test_pvalue: float = Field(..., description="Christoffersen检验P值")
    test_result: str = Field(..., description="检验结果")
    validation_date: datetime = Field(..., description="验证日期")


# 市场风险因子模型
class RiskFactor(BaseModel):
    """风险因子"""
    factor_name: str = Field(..., description="因子名称")
    factor_type: str = Field(..., description="因子类型")
    factor_value: float = Field(..., description="因子值")
    factor_weight: float = Field(..., description="因子权重")
    factor_volatility: float = Field(..., description="因子波动率")
    factor_description: str = Field("", description="因子描述")


class MultiFactorRiskModel(BaseModel):
    """多因子风险模型"""
    model_name: str = Field(..., description="模型名称")
    model_date: datetime = Field(..., description="模型日期")
    risk_factors: List[RiskFactor] = Field(..., description="风险因子列表")
    factor_covariance: List[List[float]] = Field(..., description="因子协方差矩阵")
    specific_risks: Dict[str, float] = Field(default_factory=dict, description="特质风险")
    r_squared: float = Field(..., description="模型拟合优度")
    model_performance: Dict[str, float] = Field(default_factory=dict, description="模型表现指标")


# 流动性风险模型
class LiquidityRisk(BaseModel):
    """流动性风险"""
    asset_symbol: str = Field(..., description="资产代码")
    bid_ask_spread: float = Field(..., description="买卖价差")
    market_impact: float = Field(..., description="市场冲击成本")
    trading_volume: float = Field(..., description="交易量")
    days_to_liquidate: int = Field(..., description="变现天数")
    liquidity_score: float = Field(..., ge=0, le=1, description="流动性评分")
    liquidity_risk_level: RiskLevel = Field(..., description="流动性风险等级")
    assessment_date: datetime = Field(..., description="评估日期")


# 信用风险模型 (扩展用)
class CreditRisk(BaseModel):
    """信用风险"""
    counterparty: str = Field(..., description="交易对手")
    credit_rating: str = Field(..., description="信用评级")
    probability_of_default: float = Field(..., ge=0, le=1, description="违约概率")
    loss_given_default: float = Field(..., ge=0, le=1, description="违约损失率")
    exposure_at_default: float = Field(..., description="违约时敞口")
    expected_loss: float = Field(..., description="预期损失")
    credit_var: float = Field(..., description="信用VaR")
    assessment_date: datetime = Field(..., description="评估日期")


# 操作风险模型 (扩展用)
class OperationalRisk(BaseModel):
    """操作风险"""
    risk_type: str = Field(..., description="操作风险类型")
    business_line: str = Field(..., description="业务条线")
    frequency: int = Field(..., description="风险事件频率")
    severity: float = Field(..., description="风险事件严重程度")
    annual_loss_expectancy: float = Field(..., description="年度预期损失")
    operational_var: float = Field(..., description="操作风险VaR")
    mitigation_measures: List[str] = Field(default_factory=list, description="缓释措施")
    assessment_date: datetime = Field(..., description="评估日期")


# 风险报告模型
class RiskReport(BaseModel):
    """风险报告"""
    report_id: str = Field(..., description="报告ID")
    report_date: datetime = Field(..., description="报告日期")
    report_period: str = Field(..., description="报告期间")
    portfolio_name: str = Field(..., description="组合名称")
    
    # 市场风险
    market_risk: RiskMetrics = Field(..., description="市场风险指标")
    var_analysis: Dict[str, Any] = Field(default_factory=dict, description="VaR分析")
    stress_test_results: List[StressTestResult] = Field(default_factory=list, description="压力测试结果")
    
    # 其他风险类型
    liquidity_risk: Optional[List[LiquidityRisk]] = Field(None, description="流动性风险")
    credit_risk: Optional[List[CreditRisk]] = Field(None, description="信用风险")
    operational_risk: Optional[List[OperationalRisk]] = Field(None, description="操作风险")
    
    # 风险监控
    risk_alerts: List[RiskAlert] = Field(default_factory=list, description="风险预警")
    risk_attribution: Optional[RiskAttribution] = Field(None, description="风险归因")
    
    # 报告摘要
    executive_summary: str = Field("", description="执行摘要")
    key_findings: List[str] = Field(default_factory=list, description="关键发现")
    recommendations: List[str] = Field(default_factory=list, description="建议")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }