"""
风险限额管理数据模型
实现各类风险限额的统一管理和验证
"""

from typing import List, Dict, Optional, Any
from datetime import datetime, date
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field, ConfigDict, field_validator
from L_SERVICE.risk_service.models.risk_models import BaseRiskModel, RiskLevel


class LimitType(Enum):
    """限额类型"""
    POSITION = "position"              # 持仓限额
    CAPITAL = "capital"                # 资金限额
    CONCENTRATION = "concentration"    # 集中度限额
    LIQUIDITY = "liquidity"           # 流动性限额
    LEVERAGE = "leverage"             # 杠杆限额
    DRAWDOWN = "drawdown"             # 回撤限额
    VAR = "var"                       # VaR限额
    EXPOSURE = "exposure"             # 敞口限额


class LimitScope(Enum):
    """限额适用范围"""
    GLOBAL = "global"                  # 全局
    PORTFOLIO = "portfolio"            # 组合级别
    STRATEGY = "strategy"              # 策略级别
    SYMBOL = "symbol"                  # 个股级别
    INDUSTRY = "industry"              # 行业级别
    REGION = "region"                  # 地区级别


class BaseLimitModel(BaseRiskModel):
    """基础限额模型"""
    limit_id: str = Field(description="限额ID")
    limit_name: str = Field(description="限额名称")
    limit_type: LimitType = Field(description="限额类型")
    scope: LimitScope = Field(description="适用范围")
    
    # 阈值设置
    hard_limit: Decimal = Field(description="硬限额", ge=0)
    soft_limit: Optional[Decimal] = Field(description="软限额(预警)", default=None, ge=0)
    emergency_limit: Optional[Decimal] = Field(description="紧急限额", default=None, ge=0)
    
    # 适用目标
    target_id: Optional[str] = Field(description="目标ID", default=None)
    target_name: Optional[str] = Field(description="目标名称", default=None)
    
    # 状态管理
    is_active: bool = Field(description="是否启用", default=True)
    is_breached: bool = Field(description="是否违规", default=False)
    breach_count: int = Field(description="违规次数", default=0, ge=0)
    last_breach_at: Optional[datetime] = Field(description="最后违规时间", default=None)
    
    # 时间设置
    effective_date: date = Field(description="生效日期", default_factory=date.today)
    expiry_date: Optional[date] = Field(description="失效日期", default=None)
    created_at: datetime = Field(description="创建时间", default_factory=datetime.now)
    updated_at: datetime = Field(description="更新时间", default_factory=datetime.now)
    
    @field_validator('soft_limit')
    def validate_soft_limit(cls, v, info):
        """软限额必须小于硬限额"""
        if v is not None and 'hard_limit' in info.data:
            if v >= info.data['hard_limit']:
                raise ValueError("软限额必须小于硬限额")
        return v
    
    @field_validator('emergency_limit')
    def validate_emergency_limit(cls, v, info):
        """紧急限额必须大于硬限额"""
        if v is not None and 'hard_limit' in info.data:
            if v <= info.data['hard_limit']:
                raise ValueError("紧急限额必须大于硬限额")
        return v
    
    def check_breach(self, current_value: Decimal) -> tuple[bool, RiskLevel]:
        """检查是否违规"""
        if self.emergency_limit and current_value >= self.emergency_limit:
            return True, RiskLevel.CRITICAL
        elif current_value >= self.hard_limit:
            return True, RiskLevel.HIGH
        elif self.soft_limit and current_value >= self.soft_limit:
            return True, RiskLevel.MEDIUM
        else:
            return False, RiskLevel.LOW
    
    def record_breach(self):
        """记录违规"""
        self.is_breached = True
        self.breach_count += 1
        self.last_breach_at = datetime.now()
        self.updated_at = datetime.now()


class PositionLimit(BaseLimitModel):
    """持仓限额"""
    symbol: str = Field(description="股票代码")
    max_position_value: Decimal = Field(description="最大持仓价值", ge=0)
    max_position_shares: Optional[int] = Field(description="最大持仓股数", default=None, ge=0)
    max_position_pct: Decimal = Field(description="最大持仓比例", ge=0, le=1)
    
    # 当前持仓状态
    current_position_value: Decimal = Field(description="当前持仓价值", default=Decimal('0'), ge=0)
    current_position_shares: int = Field(description="当前持仓股数", default=0, ge=0)
    current_position_pct: Decimal = Field(description="当前持仓比例", default=Decimal('0'), ge=0, le=1)
    
    @property
    def utilization_rate(self) -> float:
        """限额使用率"""
        if self.max_position_value > 0:
            return float(self.current_position_value / self.max_position_value)
        return 0.0


class CapitalLimit(BaseLimitModel):
    """资金限额"""
    max_capital: Decimal = Field(description="最大资金限额", ge=0)
    available_capital: Decimal = Field(description="可用资金", ge=0)
    used_capital: Decimal = Field(description="已用资金", default=Decimal('0'), ge=0)
    reserved_capital: Decimal = Field(description="预留资金", default=Decimal('0'), ge=0)
    
    # 分时限额
    intraday_limit: Optional[Decimal] = Field(description="日内限额", default=None, ge=0)
    intraday_used: Decimal = Field(description="日内已用", default=Decimal('0'), ge=0)
    
    @field_validator('used_capital')
    def validate_used_capital(cls, v, info):
        """已用资金不能超过最大限额"""
        if 'max_capital' in info.data and v > info.data['max_capital']:
            raise ValueError("已用资金不能超过最大限额")
        return v
    
    @property
    def capital_utilization_rate(self) -> float:
        """资金使用率"""
        if self.max_capital > 0:
            return float(self.used_capital / self.max_capital)
        return 0.0
    
    def allocate_capital(self, amount: Decimal) -> bool:
        """分配资金"""
        if self.available_capital >= amount:
            self.used_capital += amount
            self.available_capital -= amount
            self.updated_at = datetime.now()
            return True
        return False


class ConcentrationLimit(BaseLimitModel):
    """集中度限额"""
    concentration_type: str = Field(description="集中度类型")  # single_stock, top10, industry
    max_concentration_pct: Decimal = Field(description="最大集中度比例", ge=0, le=1)
    current_concentration_pct: Decimal = Field(description="当前集中度", default=Decimal('0'), ge=0, le=1)
    
    # 行业集中度特有字段
    industry_code: Optional[str] = Field(description="行业代码", default=None)
    industry_name: Optional[str] = Field(description="行业名称", default=None)
    max_industry_pct: Optional[Decimal] = Field(description="最大行业比例", default=None, ge=0, le=1)
    
    # 地区集中度特有字段
    region_code: Optional[str] = Field(description="地区代码", default=None)
    max_region_pct: Optional[Decimal] = Field(description="最大地区比例", default=None, ge=0, le=1)


class LiquidityLimit(BaseLimitModel):
    """流动性限额"""
    min_liquidity_ratio: Decimal = Field(description="最小流动性比例", ge=0, le=1)
    max_illiquid_pct: Decimal = Field(description="最大非流动性持仓比例", ge=0, le=1)
    min_daily_volume: Optional[Decimal] = Field(description="最小日均成交量", default=None, ge=0)
    
    # 当前流动性状态
    current_liquidity_ratio: Decimal = Field(description="当前流动性比例", default=Decimal('1'), ge=0, le=1)
    current_illiquid_pct: Decimal = Field(description="当前非流动性比例", default=Decimal('0'), ge=0, le=1)
    
    # 流动性评级
    liquidity_score: Optional[float] = Field(description="流动性评分", default=None, ge=0, le=10)


class LeverageLimit(BaseLimitModel):
    """杠杆限额"""
    max_leverage_ratio: Decimal = Field(description="最大杠杆比例", ge=0)
    current_leverage_ratio: Decimal = Field(description="当前杠杆比例", default=Decimal('0'), ge=0)
    
    # 分类杠杆限制
    max_gross_exposure: Decimal = Field(description="最大总敞口", ge=0)
    max_net_exposure: Decimal = Field(description="最大净敞口", ge=0)
    current_gross_exposure: Decimal = Field(description="当前总敞口", default=Decimal('0'), ge=0)
    current_net_exposure: Decimal = Field(description="当前净敞口", default=Decimal('0'))
    
    @property
    def gross_leverage_ratio(self) -> float:
        """总杠杆比率"""
        nav = self.max_capital if hasattr(self, 'max_capital') else Decimal('1')
        return float(self.current_gross_exposure / nav) if nav > 0 else 0.0
    
    @property 
    def net_leverage_ratio(self) -> float:
        """净杠杆比率"""
        nav = self.max_capital if hasattr(self, 'max_capital') else Decimal('1')
        return float(abs(self.current_net_exposure) / nav) if nav > 0 else 0.0


class DrawdownLimit(BaseLimitModel):
    """回撤限额"""
    max_drawdown_pct: Decimal = Field(description="最大回撤比例", ge=0, le=1)
    max_daily_loss_pct: Decimal = Field(description="最大日损失比例", ge=0, le=1)
    max_monthly_loss_pct: Decimal = Field(description="最大月损失比例", ge=0, le=1)
    
    # 当前回撤状态
    current_drawdown_pct: Decimal = Field(description="当前回撤比例", default=Decimal('0'), ge=0, le=1)
    peak_value: Decimal = Field(description="历史峰值", default=Decimal('0'), ge=0)
    current_value: Decimal = Field(description="当前价值", default=Decimal('0'), ge=0)
    
    # 回撤持续时间
    drawdown_start_date: Optional[date] = Field(description="回撤开始日期", default=None)
    drawdown_duration_days: int = Field(description="回撤持续天数", default=0, ge=0)
    max_duration_days: int = Field(description="最大允许回撤天数", default=30, ge=1)
    
    def update_drawdown(self, current_nav: Decimal):
        """更新回撤状态"""
        # 更新历史峰值
        if current_nav > self.peak_value:
            self.peak_value = current_nav
            self.drawdown_start_date = None
            self.drawdown_duration_days = 0
        
        # 计算当前回撤
        self.current_value = current_nav
        if self.peak_value > 0:
            self.current_drawdown_pct = (self.peak_value - current_nav) / self.peak_value
        
        # 更新回撤持续时间
        if self.current_drawdown_pct > 0:
            if self.drawdown_start_date is None:
                self.drawdown_start_date = date.today()
                self.drawdown_duration_days = 0
            else:
                self.drawdown_duration_days = (date.today() - self.drawdown_start_date).days
        
        self.updated_at = datetime.now()


class VarLimit(BaseLimitModel):
    """VaR限额"""
    var_type: str = Field(description="VaR类型")  # parametric, historical, monte_carlo
    confidence_level: float = Field(description="置信度", ge=0.5, le=0.999, default=0.95)
    time_horizon: int = Field(description="时间跨度(天)", ge=1, le=22, default=1)
    
    # VaR限额
    max_var_amount: Decimal = Field(description="最大VaR金额", ge=0)
    max_var_pct: Decimal = Field(description="最大VaR比例", ge=0, le=1)
    
    # 当前VaR状态
    current_var_amount: Decimal = Field(description="当前VaR金额", default=Decimal('0'), ge=0)
    current_var_pct: Decimal = Field(description="当前VaR比例", default=Decimal('0'), ge=0, le=1)
    
    # 历史统计
    avg_var_amount: Decimal = Field(description="历史平均VaR", default=Decimal('0'), ge=0)
    max_historical_var: Decimal = Field(description="历史最大VaR", default=Decimal('0'), ge=0)
    var_accuracy: Optional[float] = Field(description="VaR准确性", default=None, ge=0, le=1)


class ExposureLimit(BaseLimitModel):
    """敞口限额"""
    exposure_type: str = Field(description="敞口类型")  # gross, net, delta, gamma
    currency: str = Field(description="货币", default="CNY")
    
    # 敞口限额
    max_gross_exposure: Decimal = Field(description="最大总敞口", ge=0)
    max_net_exposure: Decimal = Field(description="最大净敞口", ge=0) 
    max_long_exposure: Decimal = Field(description="最大多头敞口", ge=0)
    max_short_exposure: Decimal = Field(description="最大空头敞口", ge=0)
    
    # 当前敞口状态
    current_gross_exposure: Decimal = Field(description="当前总敞口", default=Decimal('0'), ge=0)
    current_net_exposure: Decimal = Field(description="当前净敞口", default=Decimal('0'))
    current_long_exposure: Decimal = Field(description="当前多头敞口", default=Decimal('0'), ge=0)
    current_short_exposure: Decimal = Field(description="当前空头敞口", default=Decimal('0'), le=0)
    
    @property
    def exposure_utilization(self) -> Dict[str, float]:
        """敞口使用率"""
        return {
            'gross': float(self.current_gross_exposure / self.max_gross_exposure) if self.max_gross_exposure > 0 else 0.0,
            'net': float(abs(self.current_net_exposure) / self.max_net_exposure) if self.max_net_exposure > 0 else 0.0,
            'long': float(self.current_long_exposure / self.max_long_exposure) if self.max_long_exposure > 0 else 0.0,
            'short': float(abs(self.current_short_exposure) / abs(self.max_short_exposure)) if self.max_short_exposure < 0 else 0.0,
        }


class SectorLimit(BaseLimitModel):
    """行业/板块限额"""
    sector_code: str = Field(description="行业代码")
    sector_name: str = Field(description="行业名称")
    max_sector_pct: Decimal = Field(description="最大行业比例", ge=0, le=1)
    min_sector_pct: Decimal = Field(description="最小行业比例", default=Decimal('0'), ge=0, le=1)
    
    # 当前行业配置
    current_sector_pct: Decimal = Field(description="当前行业比例", default=Decimal('0'), ge=0, le=1)
    current_sector_value: Decimal = Field(description="当前行业价值", default=Decimal('0'), ge=0)
    position_count: int = Field(description="行业内持仓数量", default=0, ge=0)
    
    # 行业相关限制
    max_positions_per_sector: Optional[int] = Field(description="单行业最大持仓数", default=None, ge=1)
    min_market_cap: Optional[Decimal] = Field(description="最小市值要求", default=None, ge=0)
    
    @field_validator('min_sector_pct')
    def validate_min_sector_pct(cls, v, info):
        """最小比例必须小于最大比例"""
        if 'max_sector_pct' in info.data and v > info.data['max_sector_pct']:
            raise ValueError("最小行业比例不能大于最大行业比例")
        return v


class LimitViolation(BaseRiskModel):
    """限额违规记录"""
    violation_id: str = Field(description="违规ID")
    limit_id: str = Field(description="相关限额ID")
    limit_type: LimitType = Field(description="限额类型")
    
    # 违规详情
    violation_value: Decimal = Field(description="违规值")
    limit_value: Decimal = Field(description="限额值")
    excess_amount: Decimal = Field(description="超额金额")
    excess_pct: Decimal = Field(description="超额比例", ge=0)
    
    # 违规上下文
    portfolio_id: Optional[str] = Field(description="组合ID", default=None)
    symbol: Optional[str] = Field(description="股票代码", default=None)
    order_id: Optional[str] = Field(description="相关订单ID", default=None)
    
    # 处理状态
    severity: RiskLevel = Field(description="严重程度")
    is_resolved: bool = Field(description="是否已解决", default=False)
    resolution_action: Optional[str] = Field(description="解决措施", default=None)
    resolved_by: Optional[str] = Field(description="解决人", default=None)
    resolved_at: Optional[datetime] = Field(description="解决时间", default=None)
    
    created_at: datetime = Field(description="发生时间", default_factory=datetime.now)


class LimitTemplate(BaseRiskModel):
    """限额模板"""
    template_id: str = Field(description="模板ID") 
    template_name: str = Field(description="模板名称")
    template_type: str = Field(description="模板类型")  # conservative, moderate, aggressive
    description: str = Field(description="模板描述")
    
    # 模板限额配置
    limit_configs: Dict[str, Dict[str, Any]] = Field(description="限额配置", default_factory=dict)
    
    # 适用条件
    min_portfolio_value: Optional[Decimal] = Field(description="最小组合价值", default=None, ge=0)
    max_portfolio_value: Optional[Decimal] = Field(description="最大组合价值", default=None, ge=0)
    risk_appetite: str = Field(description="风险偏好", default="moderate")  # conservative, moderate, aggressive
    
    is_default: bool = Field(description="是否默认模板", default=False)
    created_at: datetime = Field(description="创建时间", default_factory=datetime.now)
    
    def generate_limits(self, portfolio_id: str, portfolio_value: Decimal) -> List[BaseLimitModel]:
        """根据模板生成限额"""
        limits = []
        
        for limit_type, config in self.limit_configs.items():
            # 根据组合价值调整限额
            adjusted_config = self._adjust_config_by_value(config, portfolio_value)
            
            # 创建相应的限额实例
            if limit_type == "position":
                limit = PositionLimit(
                    limit_id=f"{portfolio_id}_{limit_type}_{datetime.now().timestamp()}",
                    **adjusted_config
                )
            elif limit_type == "capital":
                limit = CapitalLimit(
                    limit_id=f"{portfolio_id}_{limit_type}_{datetime.now().timestamp()}",
                    **adjusted_config
                )
            # 可以继续添加其他类型
            
            if limit:
                limits.append(limit)
        
        return limits
    
    def _adjust_config_by_value(self, config: Dict[str, Any], portfolio_value: Decimal) -> Dict[str, Any]:
        """根据组合价值调整限额配置"""
        adjusted_config = config.copy()
        
        # 按比例调整绝对金额限制
        for key in ['max_capital', 'max_position_value']:
            if key in adjusted_config and isinstance(adjusted_config[key], float):
                adjusted_config[key] = Decimal(adjusted_config[key]) * portfolio_value
        
        return adjusted_config


# 预定义限额模板
CONSERVATIVE_TEMPLATE = {
    "position": {"max_position_pct": 0.05, "max_position_value": 0.05},  # 单股不超过5%
    "concentration": {"max_concentration_pct": 0.2},  # 前十大不超过20%
    "drawdown": {"max_drawdown_pct": 0.03, "max_daily_loss_pct": 0.01},  # 最大回撤3%
    "leverage": {"max_leverage_ratio": 1.0},  # 无杠杆
    "var": {"max_var_pct": 0.01, "confidence_level": 0.95},  # 1日VaR不超过1%
}

MODERATE_TEMPLATE = {
    "position": {"max_position_pct": 0.08, "max_position_value": 0.08},  # 单股不超过8%
    "concentration": {"max_concentration_pct": 0.4},  # 前十大不超过40%
    "drawdown": {"max_drawdown_pct": 0.05, "max_daily_loss_pct": 0.02},  # 最大回撤5%
    "leverage": {"max_leverage_ratio": 1.2},  # 杠杆不超过1.2倍
    "var": {"max_var_pct": 0.02, "confidence_level": 0.95},  # 1日VaR不超过2%
}

AGGRESSIVE_TEMPLATE = {
    "position": {"max_position_pct": 0.1, "max_position_value": 0.1},  # 单股不超过10%
    "concentration": {"max_concentration_pct": 0.6},  # 前十大不超过60%
    "drawdown": {"max_drawdown_pct": 0.08, "max_daily_loss_pct": 0.03},  # 最大回撤8%
    "leverage": {"max_leverage_ratio": 2.0},  # 杠杆不超过2倍
    "var": {"max_var_pct": 0.03, "confidence_level": 0.95},  # 1日VaR不超过3%
}