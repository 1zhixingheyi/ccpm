#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
🧠 策略服务专业配置模型

基于智能二层配置架构:
- Layer1: config.configuration_manager (统一数据源)
- Layer2: 专业配置模型 (策略执行专业验证)

File Version: v1.0
Created Date: 2025-09-04
Author: Claude-Sonnet4 (L_SERVICE层配置实施)
Purpose: 策略服务的专业配置管理和策略执行参数验证
"""

from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field, validator
from enum import Enum
from decimal import Decimal

# 导入统一配置管理器
from config.configuration_manager import get_service_config


class StrategyType(str, Enum):
    """策略类型"""
    TREND_FOLLOWING = "trend_following"    # 趋势跟踪
    MEAN_REVERSION = "mean_reversion"      # 均值回归
    MOMENTUM = "momentum"                  # 动量策略
    ARBITRAGE = "arbitrage"               # 套利策略
    MULTI_FACTOR = "multi_factor"         # 多因子模型
    MACHINE_LEARNING = "machine_learning" # 机器学习策略


class RebalanceFrequency(str, Enum):
    """再平衡频率"""
    INTRADAY = "intraday"        # 日内
    DAILY = "daily"              # 每日
    WEEKLY = "weekly"            # 每周
    MONTHLY = "monthly"          # 每月
    QUARTERLY = "quarterly"      # 每季度


class ExecutionMode(str, Enum):
    """执行模式"""
    SIMULATION = "simulation"    # 模拟执行
    PAPER_TRADING = "paper"     # 纸上交易
    LIVE_TRADING = "live"       # 实盘交易


class StrategyServiceConfig(BaseModel):
    """策略服务专业配置模型"""
    
    # 基础配置
    service_name: str = Field(default="strategy_service", description="服务名称")
    enabled: bool = Field(default=True, description="服务是否启用")
    execution_mode: ExecutionMode = Field(default=ExecutionMode.SIMULATION, description="执行模式")
    
    # 策略管理
    max_concurrent_strategies: int = Field(default=5, ge=1, le=20, description="最大并发策略数")
    default_strategy_type: StrategyType = Field(default=StrategyType.MULTI_FACTOR, description="默认策略类型")
    strategy_timeout_seconds: int = Field(default=300, ge=30, le=3600, description="策略执行超时时间")
    
    # 交易配置
    min_trade_amount: Decimal = Field(default=Decimal("1000"), ge=0, description="最小交易金额")
    max_trade_amount: Decimal = Field(default=Decimal("100000"), ge=0, description="最大交易金额")
    commission_rate: Decimal = Field(default=Decimal("0.0003"), ge=0, le=0.01, description="手续费率")
    slippage_rate: Decimal = Field(default=Decimal("0.001"), ge=0, le=0.01, description="滑点率")
    
    # 再平衡配置
    rebalance_frequency: RebalanceFrequency = Field(default=RebalanceFrequency.DAILY, description="再平衡频率")
    rebalance_threshold: float = Field(default=0.05, ge=0.01, le=0.5, description="再平衡阈值")
    enable_auto_rebalance: bool = Field(default=True, description="启用自动再平衡")
    
    # 风险控制
    max_drawdown_threshold: float = Field(default=0.15, ge=0.05, le=0.5, description="最大回撤阈值")
    stop_strategy_on_drawdown: bool = Field(default=True, description="回撤时停止策略")
    risk_budget_per_strategy: Decimal = Field(default=Decimal("0.05"), ge=0, le=1, description="每个策略风险预算")
    
    # 回测配置
    backtest_start_date: Optional[str] = Field(default=None, description="回测开始日期")
    backtest_end_date: Optional[str] = Field(default=None, description="回测结束日期")
    backtest_initial_capital: Decimal = Field(default=Decimal("1000000"), ge=10000, description="回测初始资金")
    
    # 机器学习策略配置
    ml_model_retrain_frequency: int = Field(default=30, ge=1, le=365, description="ML模型重训练频率(天)")
    ml_feature_lookback_days: int = Field(default=252, ge=20, le=1000, description="ML特征回看天数")
    ml_validation_split: float = Field(default=0.2, ge=0.1, le=0.5, description="ML验证集比例")
    
    # 监控配置
    performance_monitor_interval: int = Field(default=300, ge=60, le=3600, description="性能监控间隔(秒)")
    enable_strategy_alerts: bool = Field(default=True, description="启用策略告警")
    alert_performance_threshold: float = Field(default=-0.05, le=0, description="告警性能阈值")
    
    @classmethod
    def from_unified_config(cls) -> "StrategyServiceConfig":
        """从统一配置源创建策略服务配置"""
        # Layer1: 获取统一配置数据
        strategy_config = get_service_config("strategy")
        
        # Layer2: 结合专业配置验证
        return cls(
            # 基础策略配置
            max_strategies=strategy_config.get("max_strategies", 5),
            rebalance_frequency=RebalanceFrequency(strategy_config.get("rebalance_frequency", "daily")),
            min_trade_amount=Decimal(str(strategy_config.get("min_trade_amount", "1000"))),
            commission_rate=Decimal(str(strategy_config.get("commission_rate", "0.0003"))),
            
            # 字段映射处理
            max_concurrent_strategies=strategy_config.get("max_strategies", 5),
            
            # 默认配置
            execution_mode=ExecutionMode.SIMULATION,
            default_strategy_type=StrategyType.MULTI_FACTOR,
            enable_auto_rebalance=True
        )
    
    @validator('max_concurrent_strategies')
    def validate_concurrent_strategies(cls, v):
        """验证并发策略数的合理性"""
        if v > 10:
            import warnings
            warnings.warn(f"并发策略数{v}可能过多，建议不超过10个")
        return v
    
    @validator('commission_rate', 'slippage_rate')
    def validate_trading_costs(cls, v, field):
        """验证交易成本合理性"""
        if field.name == 'commission_rate' and v > Decimal("0.005"):
            raise ValueError("手续费率不应超过0.5%")
        if field.name == 'slippage_rate' and v > Decimal("0.005"):
            raise ValueError("滑点率不应超过0.5%")
        return v
    
    @validator('max_trade_amount')
    def validate_trade_amounts(cls, v, values):
        """验证交易金额关系"""
        if 'min_trade_amount' in values and v < values['min_trade_amount']:
            raise ValueError("最大交易金额不能小于最小交易金额")
        return v
    
    @validator('rebalance_threshold')
    def validate_rebalance_threshold(cls, v):
        """验证再平衡阈值"""
        if v < 0.01:
            raise ValueError("再平衡阈值不应低于1%")
        if v > 0.2:
            import warnings
            warnings.warn(f"再平衡阈值{v:.1%}可能过高，可能导致频繁交易")
        return v
    
    def get_strategy_risk_budget(self, portfolio_value: Decimal) -> Decimal:
        """计算策略风险预算"""
        return portfolio_value * self.risk_budget_per_strategy / self.max_concurrent_strategies
    
    def calculate_position_size(
        self, 
        signal_strength: float, 
        portfolio_value: Decimal,
        volatility: float = None
    ) -> Decimal:
        """基于信号强度和波动率计算仓位大小"""
        base_position = self.get_strategy_risk_budget(portfolio_value)
        
        # 根据信号强度调整
        adjusted_position = base_position * Decimal(str(abs(signal_strength)))
        
        # 根据波动率调整（如果提供）
        if volatility:
            vol_adjustment = min(1.0, 0.1 / volatility) if volatility > 0 else 1.0
            adjusted_position *= Decimal(str(vol_adjustment))
        
        # 限制在交易金额范围内
        return max(
            self.min_trade_amount,
            min(adjusted_position, self.max_trade_amount)
        )
    
    def is_rebalance_needed(self, time_since_last_rebalance: int, drift_ratio: float) -> bool:
        """判断是否需要再平衡"""
        if not self.enable_auto_rebalance:
            return False
        
        # 基于时间的再平衡
        time_based_rebalance = False
        if self.rebalance_frequency == RebalanceFrequency.DAILY and time_since_last_rebalance >= 1:
            time_based_rebalance = True
        elif self.rebalance_frequency == RebalanceFrequency.WEEKLY and time_since_last_rebalance >= 7:
            time_based_rebalance = True
        elif self.rebalance_frequency == RebalanceFrequency.MONTHLY and time_since_last_rebalance >= 30:
            time_based_rebalance = True
        
        # 基于偏离度的再平衡
        drift_based_rebalance = abs(drift_ratio) > self.rebalance_threshold
        
        return time_based_rebalance or drift_based_rebalance
    
    class Config:
        extra = "allow"
        json_schema_extra = {
            "example": {
                "service_name": "strategy_service",
                "enabled": True,
                "execution_mode": "simulation",
                "max_concurrent_strategies": 5,
                "rebalance_frequency": "daily",
                "min_trade_amount": "1000",
                "commission_rate": "0.0003",
                "max_drawdown_threshold": 0.15
            }
        }