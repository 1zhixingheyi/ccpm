#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
⚙️ L_SERVICE层统一配置管理

基于智能二层配置架构:
- Layer1: config.configuration_manager (统一数据源)
- Layer2: 本模块专业配置模型 (业务验证和类型安全)

File Version: v1.0
Created Date: 2025-09-04
Author: Claude-Sonnet4 (配置架构重构)
Purpose: 服务层专业配置管理，支持from_unified_config()模式
"""

# 版本信息
__version__ = "1.0.0"
__author__ = "Claude-Sonnet4"
__description__ = "L_SERVICE层统一配置管理"

# 专业配置模型导入
from L_SERVICE.config.market_data_config import MarketDataServiceConfig
from L_SERVICE.config.risk_management_config import RiskManagementConfig  
from L_SERVICE.config.strategy_config import StrategyServiceConfig

# 统一配置获取接口
from config.configuration_manager import get_service_config

# 专业配置工厂函数
def get_market_data_config() -> MarketDataServiceConfig:
    """获取市场数据服务专业配置"""
    return MarketDataServiceConfig.from_unified_config()

def get_risk_management_config() -> RiskManagementConfig:
    """获取风险管理服务专业配置"""
    return RiskManagementConfig.from_unified_config()

def get_strategy_config() -> StrategyServiceConfig:
    """获取策略服务专业配置"""
    return StrategyServiceConfig.from_unified_config()

# 向后兼容的简化接口
def get_market_data_service_config():
    """获取市场数据服务配置（向后兼容）"""
    return get_service_config("market_data")

def get_risk_service_config():
    """获取风险管理服务配置（向后兼容）"""
    return get_service_config("risk_management")

def get_strategy_service_config():
    """获取策略服务配置（向后兼容）"""
    return get_service_config("strategy")

# TODO: 待实现的其他服务配置模型
# - TradingServiceConfig
# - PortfolioServiceConfig  
# - NotificationServiceConfig
# - BacktestServiceConfig

# 模块导出
__all__ = [
    # 专业配置模型类
    "MarketDataServiceConfig",
    "RiskManagementConfig", 
    "StrategyServiceConfig",
    
    # 专业配置工厂函数
    "get_market_data_config",
    "get_risk_management_config",
    "get_strategy_config",
    
    # 向后兼容接口
    "get_market_data_service_config",
    "get_risk_service_config", 
    "get_strategy_service_config",
    
    # 元数据
    "__version__",
    "__author__",
    "__description__"
]