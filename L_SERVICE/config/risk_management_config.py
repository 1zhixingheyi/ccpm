#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
🛡️ 风险管理服务专业配置模型

基于智能二层配置架构:
- Layer1: config.configuration_manager (统一数据源)
- Layer2: 专业配置模型 (风险管理业务验证)

File Version: v1.0
Created Date: 2025-09-04
Author: Claude-Sonnet4 (L_SERVICE层配置实施)
Purpose: 风险管理服务的专业配置管理和风险参数验证
"""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, validator
from enum import Enum
from decimal import Decimal

# 导入统一配置管理器
from config.configuration_manager import get_service_config


class RiskLevel(str, Enum):
    """风险等级"""
    CONSERVATIVE = "conservative"    # 保守型
    MODERATE = "moderate"           # 稳健型
    AGGRESSIVE = "aggressive"       # 激进型


class VaRMethod(str, Enum):
    """VaR计算方法"""
    HISTORICAL = "historical"       # 历史模拟法
    PARAMETRIC = "parametric"      # 参数法
    MONTE_CARLO = "monte_carlo"    # 蒙特卡洛法


class RiskManagementConfig(BaseModel):
    """风险管理服务专业配置模型"""
    
    # 基础配置
    service_name: str = Field(default="risk_management_service", description="服务名称")
    enabled: bool = Field(default=True, description="服务是否启用")
    risk_level: RiskLevel = Field(default=RiskLevel.MODERATE, description="默认风险等级")
    
    # 仓位控制
    max_position_ratio: Decimal = Field(default=Decimal("0.10"), ge=0, le=1, description="单个资产最大仓位比例")
    max_total_exposure: Decimal = Field(default=Decimal("0.95"), ge=0, le=1, description="总暴露度上限")
    max_sector_exposure: Decimal = Field(default=Decimal("0.30"), ge=0, le=1, description="单个行业最大暴露度")
    
    # 风险限额
    daily_loss_limit: Decimal = Field(default=Decimal("0.02"), ge=0, le=1, description="日亏损限额")
    weekly_loss_limit: Decimal = Field(default=Decimal("0.05"), ge=0, le=1, description="周亏损限额")
    monthly_loss_limit: Decimal = Field(default=Decimal("0.15"), ge=0, le=1, description="月亏损限额")
    
    # 止损设置
    stop_loss_ratio: Decimal = Field(default=Decimal("0.05"), ge=0, le=1, description="止损比例")
    take_profit_ratio: Decimal = Field(default=Decimal("0.15"), ge=0, description="止盈比例")
    trailing_stop_ratio: Decimal = Field(default=Decimal("0.03"), ge=0, le=1, description="追踪止损比例")
    
    # VaR配置
    var_confidence_level: float = Field(default=0.95, ge=0.8, le=0.99, description="VaR置信水平")
    var_holding_period: int = Field(default=1, ge=1, le=30, description="VaR持有期(天)")
    var_method: VaRMethod = Field(default=VaRMethod.HISTORICAL, description="VaR计算方法")
    var_lookback_days: int = Field(default=252, ge=30, le=1000, description="VaR历史数据回看天数")
    
    # 相关性控制
    max_correlation_threshold: float = Field(default=0.7, ge=0.0, le=1.0, description="最大相关性阈值")
    correlation_lookback_days: int = Field(default=60, ge=10, le=252, description="相关性计算回看天数")
    
    # 压力测试
    enable_stress_testing: bool = Field(default=True, description="启用压力测试")
    stress_test_scenarios: List[str] = Field(
        default_factory=lambda: ["market_crash", "interest_rate_shock", "sector_rotation"],
        description="压力测试场景"
    )
    
    # 监控配置
    risk_monitor_interval_seconds: int = Field(default=60, ge=1, le=3600, description="风险监控间隔")
    alert_threshold_breach_count: int = Field(default=3, ge=1, le=10, description="告警触发次数阈值")
    
    @classmethod
    def from_unified_config(cls) -> "RiskManagementConfig":
        """从统一配置源创建风险管理配置"""
        # Layer1: 获取统一配置数据
        risk_config = get_service_config("risk_management")
        
        # Layer2: 结合专业配置验证
        return cls(
            # 基础风险参数
            max_position_ratio=Decimal(str(risk_config.get("max_position_ratio", "0.10"))),
            risk_limit_daily=Decimal(str(risk_config.get("risk_limit_daily", "0.02"))),
            stop_loss_pct=Decimal(str(risk_config.get("stop_loss_pct", "0.05"))),
            take_profit_pct=Decimal(str(risk_config.get("take_profit_pct", "0.15"))),
            var_confidence_level=risk_config.get("var_confidence_level", 0.95),
            
            # 字段映射处理
            daily_loss_limit=Decimal(str(risk_config.get("risk_limit_daily", "0.02"))),
            
            # 默认配置
            risk_level=RiskLevel.MODERATE,
            var_method=VaRMethod.HISTORICAL,
            enable_stress_testing=True
        )
    
    @validator('max_position_ratio')
    def validate_position_ratio(cls, v):
        """验证仓位比例合理性"""
        if v > Decimal("0.20"):
            import warnings
            warnings.warn(f"单个资产仓位比例{v}可能过高，建议不超过20%")
        return v
    
    @validator('stop_loss_ratio', 'take_profit_ratio')
    def validate_stop_ratios(cls, v, field):
        """验证止损止盈比例"""
        if field.name == 'stop_loss_ratio' and v > Decimal("0.10"):
            raise ValueError("止损比例不应超过10%")
        if field.name == 'take_profit_ratio' and v < Decimal("0.05"):
            raise ValueError("止盈比例不应低于5%")
        return v
    
    @validator('take_profit_ratio')
    def validate_profit_vs_loss(cls, v, values):
        """验证止盈止损比例关系"""
        if 'stop_loss_ratio' in values:
            profit_loss_ratio = v / values['stop_loss_ratio']
            if profit_loss_ratio < Decimal("2"):
                import warnings
                warnings.warn(f"盈亏比{profit_loss_ratio:.2f}偏低，建议至少2:1")
        return v
    
    def get_risk_limits_by_level(self) -> Dict[str, Decimal]:
        """根据风险等级获取风险限额"""
        base_limits = {
            "max_position_ratio": self.max_position_ratio,
            "daily_loss_limit": self.daily_loss_limit,
            "stop_loss_ratio": self.stop_loss_ratio
        }
        
        if self.risk_level == RiskLevel.CONSERVATIVE:
            return {k: v * Decimal("0.7") for k, v in base_limits.items()}
        elif self.risk_level == RiskLevel.AGGRESSIVE:
            return {k: v * Decimal("1.5") for k, v in base_limits.items()}
        else:
            return base_limits
    
    def calculate_position_size(self, portfolio_value: Decimal, risk_per_trade: Decimal = None) -> Decimal:
        """计算建议仓位大小"""
        if risk_per_trade is None:
            risk_per_trade = self.daily_loss_limit
        
        max_position_value = portfolio_value * self.max_position_ratio
        risk_based_position = portfolio_value * risk_per_trade / self.stop_loss_ratio
        
        return min(max_position_value, risk_based_position)
    
    class Config:
        extra = "allow"
        json_schema_extra = {
            "example": {
                "service_name": "risk_management_service",
                "enabled": True,
                "risk_level": "moderate",
                "max_position_ratio": "0.10",
                "daily_loss_limit": "0.02",
                "stop_loss_ratio": "0.05",
                "take_profit_ratio": "0.15",
                "var_confidence_level": 0.95
            }
        }