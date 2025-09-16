#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-21 (Redis专家兼职Storage Router)
Purpose: Storage Router接口模块统一导出
Dependencies: storage_interface, routing_interface
Status: Active

Description:
    Storage Router模块的接口层统一导出，提供四层存储路由的
    标准接口定义和抽象规范。
"""

# 存储接口导出
from L_STORAGE.interfaces.storage_interface import (
    DataCategory,
    IStorageAdapter,
    IStorageRouter,
    IStorageService,
    MigrationError,
    OperationType,
    RoutingError,
    StorageError,
    StorageLayer,
    StorageQuery,
    StorageResult,
    StorageTimeoutError,
    StorageUnavailableError,
)

# 路由接口导出
from L_STORAGE.storage_router.interfaces.routing_interface import (
    ICacheManager,
    IFailoverManager,
    ILoadBalancer,
    IMetricsCollector,
    IPerformancePredictor,
    IRoutingEngine,
    IRoutingStrategy,
    RoutingContext,
    RoutingDecision,
    RoutingMetrics,
    RoutingStrategy,
)

__version__ = "1.0.0"
__author__ = "Claude-21"
__description__ = "Storage Router接口定义模块"

__all__ = [
    # 存储接口
    "StorageLayer",
    "OperationType",
    "DataCategory",
    "StorageQuery",
    "StorageResult",
    "IStorageService",
    "IStorageAdapter",
    "IStorageRouter",
    # 路由接口
    "RoutingStrategy",
    "RoutingDecision",
    "RoutingContext",
    "IRoutingStrategy",
    "IRoutingEngine",
    "ILoadBalancer",
    "IFailoverManager",
    "IPerformancePredictor",
    "ICacheManager",
    "RoutingMetrics",
    "IMetricsCollector",
    # 异常类
    "StorageError",
    "StorageUnavailableError",
    "StorageTimeoutError",
    "RoutingError",
    "MigrationError",
]
