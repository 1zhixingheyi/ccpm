#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: __init__.py
Author: Claude-08 (Gateway Layer Developer) - 多实例并行开发
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0
Task Status: ✅ 已完成 95% (核心网关功能全部完成，等待集成测试)

Description:
    API网关层主模块导出接口，集成所有网关组件。
    专为多实例并行开发设计，支持UI模块高频状态更新需求。
    
    并行开发集成:
    - 🤝 与Claude-06 (Service Layer) 松耦合集成
    - 🎨 为Claude-09 (UI Layer) 提供高频状态API
    - 🔄 支持其他Claude实例的动态服务注册
    
    核心组件:
    - 中间件系统: 认证、限流、熔断、CORS、日志 ✅
    - 负载均衡: 智能负载均衡、健康检查、服务发现 ✅ 
    - 状态管理: UI高频状态更新系统（100ms间隔） ✅
    - API路由: 交易、市场数据、策略、组合、认证 ✅
    - 服务集成: 代理、健康检查、指标收集 🔄
    
Architecture:
    五层渐进式架构设计，位UI层和Service层之间的统一网关
    
Multi-Instance Integration:
    - 并行开发API暴露: /api/v1/gateway/*
    - 实时状态WebSocket: /ws/init-status (UI模块专用100ms高频更新)
    - 服务健康监控: /api/v1/services/health
    - 负载均衡统计: /api/v1/loadbalancer/stats
    - Claude-06集成接口: Service Layer松耦合代理
    - Claude-09状态推送: 初始化进度实时WebSocket推送
    
Performance:
    - 目标QPS: >10,000
    - 平均延迟: <50ms  
    - UI状态更新: 100ms间隔 (UI模块专用)
    - 并发连接: 10K+
    - 服务发现: <5ms
"""

# 中间件系统
from L_GATEWAY.api_gateway.src.middleware import (
    AuthMiddleware,
    RateLimitingMiddleware,
    CircuitBreakerMiddleware,
    CustomCORSMiddleware,
    LoggingMiddleware
)

# 负载均衡系统
from L_GATEWAY.api_gateway.src.loadbalancer import (
    LoadBalancer,
    LoadBalancingAlgorithm,
    HealthChecker,
    HealthStatus,
    ServiceDiscovery,
    ServiceRegistry,
    UpstreamManager,
    UpstreamService
)

# 状态管理系统（UI高频更新支持）
from L_GATEWAY.api_gateway.src.services import (
    InitStatusManager,
    InitPhase,
    ComponentType,
    InitStep,
    InitEvent,
    get_init_status_manager,
    init_gateway_with_status_tracking,
    ProxyService,
    HealthCheckService,
    MetricsCollector
)

# API路由系统
from L_GATEWAY.api_gateway.src import routers

# 主应用
from L_GATEWAY.api_gateway.src.main import app, create_app, lifespan

__all__ = [
    # 中间件系统
    "AuthMiddleware",
    "RateLimitingMiddleware", 
    "CircuitBreakerMiddleware",
    "CustomCORSMiddleware",
    "LoggingMiddleware",
    
    # 负载均衡系统
    "LoadBalancer",
    "LoadBalancingAlgorithm",
    "HealthChecker",
    "HealthStatus", 
    "ServiceDiscovery",
    "ServiceRegistry",
    "UpstreamManager",
    "UpstreamService",
    
    # UI状态管理系统（高频更新）
    "InitStatusManager",
    "InitPhase",
    "ComponentType", 
    "InitStep",
    "InitEvent",
    "get_init_status_manager",
    "init_gateway_with_status_tracking",
    
    # 服务组件
    "ProxyService",
    "HealthCheckService",
    "MetricsCollector",
    
    # 路由系统
    "routers",
    
    # 主应用
    "app",
    "create_app",
    "lifespan"
]