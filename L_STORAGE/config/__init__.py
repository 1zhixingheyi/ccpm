#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
⚙️ 存储路由器配置管理 - 路由策略和性能配置

File Version: v1.0
Created Date: 2025-08-29
Author: Claude-22 (存储路由专家)
Dependencies: pydantic, typing
Status: PRODUCTION_READY
"""

# 版本信息
__version__ = "1.0.0"
__author__ = "Claude-22 (存储路由专家)"
__description__ = "存储路由器配置管理"

# 配置类导出 - 更新为智能二层配置架构
from L_STORAGE.config.router_config import StorageLayer  # 添加：存储层枚举
from L_STORAGE.config.router_config import StrategyType  # 添加：策略类型枚举
from L_STORAGE.config.router_config import UnifiedLayerConfig  # 更新：使用新的统一配置类
from L_STORAGE.config.router_config import (
    HealthCheckConfig,
    PerformanceConfig,
    RouterConfig,
    RoutingRuleConfig,
    StrategyConfig,
)

# 模块元数据 - 更新导出列表
__all__ = [
    "RouterConfig",
    "StrategyConfig",
    "HealthCheckConfig",
    "PerformanceConfig",
    "UnifiedLayerConfig",  # 更新：使用新的统一配置类
    "RoutingRuleConfig",
    "StorageLayer",  # 添加：存储层枚举
    "StrategyType",  # 添加：策略类型枚举
    "__version__",
    "__author__",
    "__description__",
]
