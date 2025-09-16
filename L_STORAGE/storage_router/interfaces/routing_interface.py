#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-21 (Redis专家兼职Storage Router)
Purpose: 路由策略接口定义
Dependencies: pydantic, abc
Status: Active

Description:
    定义智能路由决策接口，支持多种路由策略的插件化实现。
    基于Redis专家的高性能路由经验设计。
"""

from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel

from L_STORAGE.interfaces.storage_interface import (
    DataCategory,
    OperationType,
    StorageLayer,
)


class RoutingStrategy(str, Enum):
    """路由策略类型"""

    TIME_BASED = "time_based"  # 基于时间的路由
    SIZE_BASED = "size_based"  # 基于数据大小的路由
    ACCESS_BASED = "access_based"  # 基于访问频率的路由
    PRIORITY_BASED = "priority_based"  # 基于优先级的路由
    COST_BASED = "cost_based"  # 基于成本的路由
    HYBRID = "hybrid"  # 混合路由策略


class RoutingDecision(BaseModel):
    """路由决策结果"""

    primary_layer: StorageLayer
    backup_layers: List[StorageLayer] = []
    strategy: RoutingStrategy
    confidence: float  # 0.0-1.0
    reasoning: str
    expected_latency_ms: float
    estimated_cost: float = 0.0
    metadata: Dict[str, Any] = {}


class RoutingContext(BaseModel):
    """路由上下文"""

    operation: OperationType
    data_category: DataCategory
    data_size_bytes: int = 0
    access_pattern: str = "random"  # random, sequential, hot_spot
    priority: int = 0  # 0-10, 10为最高
    user_preferences: Dict[str, Any] = {}
    system_constraints: Dict[str, Any] = {}
    historical_data: Dict[str, Any] = {}


class IRoutingStrategy(ABC):
    """路由策略接口

    定义路由策略的标准接口，支持多种路由算法的插件化实现
    """

    @property
    @abstractmethod
    def strategy_name(self) -> RoutingStrategy:
        """策略名称"""
        pass

    @property
    @abstractmethod
    def priority(self) -> int:
        """策略优先级 (0-10, 10为最高)"""
        pass

    @abstractmethod
    async def evaluate(self, context: RoutingContext) -> RoutingDecision:
        """评估并返回路由决策"""
        pass

    @abstractmethod
    async def can_handle(self, context: RoutingContext) -> bool:
        """判断是否能处理该上下文"""
        pass

    @abstractmethod
    async def get_cost_estimate(
        self, layer: StorageLayer, context: RoutingContext
    ) -> float:
        """获取成本估算"""
        pass


class IRoutingEngine(ABC):
    """路由引擎接口"""

    @abstractmethod
    async def register_strategy(self, strategy: IRoutingStrategy) -> None:
        """注册路由策略"""
        pass

    @abstractmethod
    async def unregister_strategy(self, strategy_name: RoutingStrategy) -> None:
        """注销路由策略"""
        pass

    @abstractmethod
    async def route(self, context: RoutingContext) -> RoutingDecision:
        """执行路由决策"""
        pass

    @abstractmethod
    async def optimize_routes(
        self, historical_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """基于历史数据优化路由"""
        pass


class ILoadBalancer(ABC):
    """负载均衡器接口"""

    @abstractmethod
    async def select_instance(
        self,
        layer: StorageLayer,
        available_instances: List[str],
        context: RoutingContext,
    ) -> str:
        """选择具体存储实例"""
        pass

    @abstractmethod
    async def update_instance_metrics(
        self, instance_id: str, metrics: Dict[str, Any]
    ) -> None:
        """更新实例指标"""
        pass

    @abstractmethod
    async def mark_instance_unhealthy(self, instance_id: str) -> None:
        """标记实例不健康"""
        pass


class IFailoverManager(ABC):
    """故障切换管理器接口"""

    @abstractmethod
    async def detect_failure(self, layer: StorageLayer, instance_id: str) -> bool:
        """检测故障"""
        pass

    @abstractmethod
    async def initiate_failover(
        self, failed_layer: StorageLayer, backup_layers: List[StorageLayer]
    ) -> StorageLayer:
        """启动故障切换"""
        pass

    @abstractmethod
    async def recover_layer(self, layer: StorageLayer) -> bool:
        """恢复存储层"""
        pass

    @abstractmethod
    async def get_failover_status(self) -> Dict[str, Any]:
        """获取故障切换状态"""
        pass


class IPerformancePredictor(ABC):
    """性能预测器接口"""

    @abstractmethod
    async def predict_latency(
        self, layer: StorageLayer, context: RoutingContext
    ) -> float:
        """预测延迟时间"""
        pass

    @abstractmethod
    async def predict_throughput(
        self, layer: StorageLayer, context: RoutingContext
    ) -> float:
        """预测吞吐量"""
        pass

    @abstractmethod
    async def predict_resource_usage(
        self, layer: StorageLayer, context: RoutingContext
    ) -> Dict[str, float]:
        """预测资源使用"""
        pass

    @abstractmethod
    async def update_prediction_model(
        self, actual_metrics: List[Dict[str, Any]]
    ) -> None:
        """更新预测模型"""
        pass


class ICacheManager(ABC):
    """路由缓存管理器接口"""

    @abstractmethod
    async def cache_decision(
        self, context: RoutingContext, decision: RoutingDecision
    ) -> None:
        """缓存路由决策"""
        pass

    @abstractmethod
    async def get_cached_decision(
        self, context: RoutingContext
    ) -> Optional[RoutingDecision]:
        """获取缓存的决策"""
        pass

    @abstractmethod
    async def invalidate_cache(self, pattern: str = None) -> None:
        """失效缓存"""
        pass

    @abstractmethod
    async def warm_up_cache(self, contexts: List[RoutingContext]) -> None:
        """预热缓存"""
        pass


# 路由指标模型
class RoutingMetrics(BaseModel):
    """路由指标"""

    total_requests: int = 0
    successful_routes: int = 0
    failed_routes: int = 0
    average_decision_time_ms: float = 0.0
    layer_distribution: Dict[str, int] = {}
    strategy_usage: Dict[str, int] = {}
    failover_count: int = 0
    cache_hit_rate: float = 0.0


class IMetricsCollector(ABC):
    """路由指标收集器接口"""

    @abstractmethod
    async def record_routing_decision(
        self,
        context: RoutingContext,
        decision: RoutingDecision,
        execution_time_ms: float,
    ) -> None:
        """记录路由决策"""
        pass

    @abstractmethod
    async def record_operation_result(
        self,
        layer: StorageLayer,
        operation: OperationType,
        success: bool,
        latency_ms: float,
    ) -> None:
        """记录操作结果"""
        pass

    @abstractmethod
    async def get_metrics(
        self, time_range: Tuple[datetime, datetime] = None
    ) -> RoutingMetrics:
        """获取路由指标"""
        pass

    @abstractmethod
    async def export_metrics(self, format: str = "prometheus") -> str:
        """导出指标"""
        pass


__all__ = [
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
]
