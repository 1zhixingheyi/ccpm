#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: __init__.py
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    负载均衡器模块导出接口
    
    核心组件:
    - LoadBalancer: 智能负载均衡器
    - HealthChecker: 健康检查器
    - ServiceDiscovery: 服务发现
    - UpstreamManager: 上游服务管理器
    
Architecture:
    五层架构设计，网关层负载均衡核心实现
    
Performance:
    - 负载均衡: <1ms
    - 健康检查: <5ms
"""

from L_GATEWAY.api_gateway.src.loadbalancer.load_balancer import LoadBalancer, LoadBalancingAlgorithm
from L_GATEWAY.api_gateway.src.loadbalancer.health_checker import HealthChecker, HealthStatus
from L_GATEWAY.api_gateway.src.loadbalancer.service_discovery import ServiceDiscovery, ServiceRegistry
from L_GATEWAY.api_gateway.src.loadbalancer.upstream_manager import UpstreamManager, UpstreamService

__all__ = [
    "LoadBalancer",
    "LoadBalancingAlgorithm", 
    "HealthChecker",
    "HealthStatus",
    "ServiceDiscovery",
    "ServiceRegistry",
    "UpstreamManager",
    "UpstreamService"
]