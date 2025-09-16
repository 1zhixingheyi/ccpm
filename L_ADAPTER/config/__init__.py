#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
⚙️ L_ADAPTER层统一配置管理

基于智能二层配置架构:
- Layer1: config.configuration_manager (统一数据源)
- Layer2: 本模块专业配置模型 (适配器专业验证)

File Version: v1.0
Created Date: 2025-09-04
Author: Claude-Sonnet4 (配置架构重构)
Purpose: 适配器层专业配置管理，十大量化库集成配置
"""

# 版本信息
__version__ = "1.0.0"
__author__ = "Claude-Sonnet4"
__description__ = "L_ADAPTER层统一配置管理"

# TODO: 适配器配置类
# 待实现配置模型:
# - AKShareAdapterConfig
# - TushareAdapterConfig
# - CZSCAdapterConfig
# - FinRLAdapterConfig
# - VeighNaAdapterConfig
# - BacktraderAdapterConfig
# - QUANTAXISAdapterConfig
# - ZVTAdapterConfig
# - QTeasyAdapterConfig
# - EasyTraderAdapterConfig

# 统一配置获取接口
from config.configuration_manager import get_data_source_config

# 配置工厂函数
def get_akshare_config():
    """获取AKShare适配器配置"""
    return get_data_source_config("akshare")

def get_tushare_config():
    """获取Tushare适配器配置"""
    return get_data_source_config("tushare")

def get_environment_config():
    """获取环境配置"""
    return get_data_source_config("environment")

# 模块导出
__all__ = [
    "get_akshare_config",
    "get_tushare_config",
    "get_environment_config",
    "__version__",
    "__author__",
    "__description__"
]