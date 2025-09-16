#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
⚙️ L_UI层统一配置管理

基于智能二层配置架构:
- Layer1: config.configuration_manager (统一数据源)
- Layer2: 本模块专业配置模型 (UI专业验证)

File Version: v1.0
Created Date: 2025-09-04
Author: Claude-Sonnet4 (配置架构重构)
Purpose: UI层专业配置管理，前端和界面配置
"""

# 版本信息
__version__ = "1.0.0"
__author__ = "Claude-Sonnet4"
__description__ = "L_UI层统一配置管理"

# TODO: UI配置类
# 待实现配置模型:
# - WebDashboardConfig
# - MobileAppConfig
# - TradingTerminalConfig
# - APIDocConfig

# 统一配置获取接口
from config.configuration_manager import get_gateway_config

# 配置工厂函数
def get_web_dashboard_config():
    """获取Web控制台配置"""
    return get_gateway_config("web_dashboard")

def get_mobile_app_config():
    """获取移动应用配置"""
    return get_gateway_config("mobile_app")

# 模块导出
__all__ = [
    "get_web_dashboard_config",
    "get_mobile_app_config",
    "__version__",
    "__author__",
    "__description__"
]