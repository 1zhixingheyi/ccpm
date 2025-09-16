#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: __init__.py
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    网关服务模块导出接口
    
    核心组件:
    - InitStatusManager: 初始化状态管理器（UI高频更新）
    - ProxyService: 代理服务
    - HealthCheckService: 健康检查服务
    - MetricsCollector: 指标收集器
    
Architecture:
    支持UI模块的高频状态更新需求（100ms间隔）
    
Performance:
    - 状态更新: <1ms
    - WebSocket推送: <10ms
    - 事件处理: <5ms
"""

from L_GATEWAY.api_gateway.src.services.init_status import (
    InitStatusManager,
    InitPhase,
    ComponentType,
    InitStep,
    InitEvent,
    get_init_status_manager,
    init_gateway_with_status_tracking
)

try:
    from L_GATEWAY.api_gateway.src.services.proxy import ProxyService
except ImportError:
    ProxyService = None

try:
    from L_GATEWAY.api_gateway.src.services.health_check import HealthCheckService
except ImportError:
    HealthCheckService = None

try:
    from L_GATEWAY.api_gateway.src.services.metrics import MetricsCollector
except ImportError:
    MetricsCollector = None

__all__ = [
    "InitStatusManager",
    "InitPhase", 
    "ComponentType",
    "InitStep",
    "InitEvent",
    "get_init_status_manager",
    "init_gateway_with_status_tracking",
    "ProxyService",
    "HealthCheckService", 
    "MetricsCollector"
]