#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
🎯 存储路由器组件协调中心 - 解决组件通信断裂问题

基于多专家决策系统分析，解决P0级组件协调问题：
- 实时健康状态同步
- 统一的事件通信机制
- 组件间数据共享
- 协调决策冲突解决

File Version: v1.0
Created Date: 2025-08-29
Author: Claude-22 (基于多专家决策系统优化)
Purpose: 统一协调存储路由器各组件，解决通信断裂问题
Dependencies: asyncio, typing
Status: PRODUCTION_READY
"""

import asyncio
import logging
import weakref
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set

from L_STORAGE.config.router_config import (
    RouterConfig,
    StorageLayer,
    get_layer_config,
    get_unified_config,
)


class ComponentType(str, Enum):
    """组件类型"""
    ROUTER_SERVICE = "router_service"
    HEALTH_MONITOR = "health_monitor"
    STRATEGY_ENGINE = "strategy_engine" 
    METRICS_COLLECTOR = "metrics_collector"


class EventType(str, Enum):
    """事件类型"""
    HEALTH_STATUS_CHANGED = "health_status_changed"
    PERFORMANCE_THRESHOLD_EXCEEDED = "performance_threshold_exceeded"
    STORAGE_LAYER_UNAVAILABLE = "storage_layer_unavailable"
    ROUTING_DECISION_UPDATED = "routing_decision_updated"
    CONFIGURATION_CHANGED = "configuration_changed"
    FAILOVER_TRIGGERED = "failover_triggered"


@dataclass
class ComponentEvent:
    """组件事件"""
    event_type: EventType
    source_component: ComponentType
    target_components: Optional[List[ComponentType]] = None
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    priority: int = 5  # 1-10, 10最高优先级
    correlation_id: Optional[str] = None


@dataclass
class ComponentHealthStatus:
    """组件健康状态"""
    component: ComponentType
    healthy: bool
    last_check: datetime
    issues: List[str] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StorageLayerStatus:
    """存储层状态"""
    layer: StorageLayer
    available: bool
    response_time_ms: float
    error_rate: float
    last_updated: datetime
    health_score: float  # 0.0-1.0


class StorageRouterCoordinator:
    """存储路由器组件协调中心
    
    解决多专家分析发现的关键问题：
    1. 健康监控与路由决策实时同步
    2. 组件间统一事件通信
    3. 配置变更的协调通知
    4. 资源共享和冲突解决
    """
    
    def __init__(self, config: Optional[RouterConfig] = None):
        self.config = config or get_unified_config()
        self.logger = logging.getLogger(__name__)
        
        # 组件注册表
        self._registered_components: Dict[ComponentType, weakref.ref] = {}
        self._component_health: Dict[ComponentType, ComponentHealthStatus] = {}
        
        # 事件系统
        self._event_listeners: Dict[EventType, List[Callable]] = defaultdict(list)
        self._event_queue: asyncio.Queue = asyncio.Queue(maxsize=1000)
        self._event_processing_task: Optional[asyncio.Task] = None
        
        # 状态管理 - 解决健康状态同步问题
        self._storage_layer_status: Dict[StorageLayer, StorageLayerStatus] = {}
        self._last_health_sync: datetime = datetime.now()
        
        # 共享资源管理
        self._shared_resources: Dict[str, Any] = {}
        self._resource_locks: Dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        
        # 协调配置
        self._coordination_config = self.config.coordination_config
        
        # 启动协调服务
        self._start_coordination_services()
    
    def _start_coordination_services(self):
        """启动协调服务"""
        # 启动事件处理循环
        if self._event_processing_task is None:
            self._event_processing_task = asyncio.create_task(self._process_events())
        
        # 启动健康同步循环
        asyncio.create_task(self._health_sync_loop())
        
        self.logger.info("存储路由器协调中心已启动")
    
    # ==================== 组件注册管理 ====================
    
    def register_component(self, component_type: ComponentType, component_instance: Any) -> bool:
        """注册组件到协调中心"""
        try:
            self._registered_components[component_type] = weakref.ref(component_instance)
            self._component_health[component_type] = ComponentHealthStatus(
                component=component_type,
                healthy=True,
                last_check=datetime.now()
            )
            
            self.logger.info(f"组件已注册: {component_type}")
            
            # 发送组件注册事件
            asyncio.create_task(self.emit_event(ComponentEvent(
                event_type=EventType.CONFIGURATION_CHANGED,
                source_component=ComponentType.ROUTER_SERVICE,  # coordinator作为router_service的一部分
                data={"action": "component_registered", "component": component_type.value}
            )))
            
            return True
            
        except Exception as e:
            self.logger.error(f"组件注册失败 {component_type}: {e}")
            return False
    
    def unregister_component(self, component_type: ComponentType):
        """注销组件"""
        if component_type in self._registered_components:
            del self._registered_components[component_type]
            if component_type in self._component_health:
                del self._component_health[component_type]
            self.logger.info(f"组件已注销: {component_type}")
    
    def get_component(self, component_type: ComponentType) -> Optional[Any]:
        """获取注册的组件实例"""
        if component_type in self._registered_components:
            component_ref = self._registered_components[component_type]
            component = component_ref()
            if component is not None:
                return component
            else:
                # 弱引用已失效，清理注册表
                self.unregister_component(component_type)
        return None
    
    # ==================== 事件系统 ====================
    
    async def emit_event(self, event: ComponentEvent):
        """发送事件"""
        try:
            await self._event_queue.put(event)
            self.logger.debug(f"事件已发送: {event.event_type} from {event.source_component}")
        except asyncio.QueueFull:
            self.logger.warning("事件队列已满，丢弃事件")
    
    def subscribe_event(self, event_type: EventType, callback: Callable):
        """订阅事件"""
        self._event_listeners[event_type].append(callback)
        self.logger.debug(f"事件订阅: {event_type}")
    
    def unsubscribe_event(self, event_type: EventType, callback: Callable):
        """取消事件订阅"""
        if callback in self._event_listeners[event_type]:
            self._event_listeners[event_type].remove(callback)
    
    async def _process_events(self):
        """事件处理循环"""
        while True:
            try:
                event = await self._event_queue.get()
                await self._handle_event(event)
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"事件处理失败: {e}")
    
    async def _handle_event(self, event: ComponentEvent):
        """处理单个事件"""
        # 调用事件监听器
        listeners = self._event_listeners.get(event.event_type, [])
        for listener in listeners:
            try:
                if asyncio.iscoroutinefunction(listener):
                    await listener(event)
                else:
                    listener(event)
            except Exception as e:
                self.logger.error(f"事件监听器执行失败: {e}")
        
        # 处理特殊事件类型
        if event.event_type == EventType.HEALTH_STATUS_CHANGED:
            await self._handle_health_status_changed(event)
        elif event.event_type == EventType.STORAGE_LAYER_UNAVAILABLE:
            await self._handle_storage_layer_unavailable(event)
        elif event.event_type == EventType.PERFORMANCE_THRESHOLD_EXCEEDED:
            await self._handle_performance_threshold_exceeded(event)
    
    # ==================== 健康状态同步 ====================
    
    async def update_storage_layer_status(self, layer: StorageLayer, status: StorageLayerStatus):
        """更新存储层状态 - 解决健康状态同步问题"""
        old_status = self._storage_layer_status.get(layer)
        self._storage_layer_status[layer] = status
        
        # 如果可用性发生变化，发送事件
        if old_status is None or old_status.available != status.available:
            event_type = EventType.HEALTH_STATUS_CHANGED if status.available else EventType.STORAGE_LAYER_UNAVAILABLE
            
            await self.emit_event(ComponentEvent(
                event_type=event_type,
                source_component=ComponentType.HEALTH_MONITOR,
                data={
                    "layer": layer.value,
                    "available": status.available,
                    "response_time_ms": status.response_time_ms,
                    "error_rate": status.error_rate,
                    "health_score": status.health_score
                }
            ))
    
    def get_storage_layer_status(self, layer: StorageLayer) -> Optional[StorageLayerStatus]:
        """获取存储层状态"""
        return self._storage_layer_status.get(layer)
    
    def get_all_storage_status(self) -> Dict[StorageLayer, StorageLayerStatus]:
        """获取所有存储层状态"""
        return self._storage_layer_status.copy()
    
    async def _health_sync_loop(self):
        """健康状态同步循环"""
        sync_interval = self._coordination_config.get("health_sync_interval_seconds", 5)
        
        while True:
            try:
                await asyncio.sleep(sync_interval)
                await self._sync_health_status()
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"健康状态同步失败: {e}")
    
    async def _sync_health_status(self):
        """同步健康状态到所有组件"""
        # 从健康监控获取最新状态
        health_monitor = self.get_component(ComponentType.HEALTH_MONITOR)
        if health_monitor and hasattr(health_monitor, 'get_all_layer_status'):
            try:
                layer_statuses = await health_monitor.get_all_layer_status()
                
                # 更新路由器服务的健康状态
                router_service = self.get_component(ComponentType.ROUTER_SERVICE)
                if router_service and hasattr(router_service, 'update_layer_health'):
                    await router_service.update_layer_health(layer_statuses)
                
                # 更新策略引擎的健康状态
                strategy_engine = self.get_component(ComponentType.STRATEGY_ENGINE)
                if strategy_engine and hasattr(strategy_engine, 'update_layer_health'):
                    await strategy_engine.update_layer_health(layer_statuses)
                
                self._last_health_sync = datetime.now()
                
            except Exception as e:
                self.logger.error(f"健康状态同步执行失败: {e}")
    
    # ==================== 事件处理器 ====================
    
    async def _handle_health_status_changed(self, event: ComponentEvent):
        """处理健康状态变化事件"""
        layer = StorageLayer(event.data.get("layer"))
        available = event.data.get("available")
        
        self.logger.info(f"存储层 {layer} 状态变化: {'可用' if available else '不可用'}")
        
        # 如果存储层不可用，触发故障转移
        if not available:
            await self.emit_event(ComponentEvent(
                event_type=EventType.FAILOVER_TRIGGERED,
                source_component=ComponentType.HEALTH_MONITOR,
                data={
                    "failed_layer": layer.value,
                    "trigger_reason": "health_check_failed",
                    "timestamp": datetime.now().isoformat()
                }
            ))
    
    async def _handle_storage_layer_unavailable(self, event: ComponentEvent):
        """处理存储层不可用事件"""
        layer = StorageLayer(event.data.get("layer"))
        
        # 通知路由器避免使用该存储层
        router_service = self.get_component(ComponentType.ROUTER_SERVICE)
        if router_service and hasattr(router_service, 'mark_layer_unavailable'):
            await router_service.mark_layer_unavailable(layer)
        
        self.logger.warning(f"存储层 {layer} 已标记为不可用")
    
    async def _handle_performance_threshold_exceeded(self, event: ComponentEvent):
        """处理性能阈值超标事件"""
        layer = StorageLayer(event.data.get("layer"))
        metric = event.data.get("metric")
        threshold = event.data.get("threshold")
        current_value = event.data.get("current_value")
        
        self.logger.warning(f"存储层 {layer} 性能超标: {metric}={current_value}, 阈值={threshold}")
        
        # 可以触发自动调整策略权重
        strategy_engine = self.get_component(ComponentType.STRATEGY_ENGINE)
        if strategy_engine and hasattr(strategy_engine, 'adjust_layer_weight'):
            await strategy_engine.adjust_layer_weight(layer, -0.1)  # 降低权重
    
    # ==================== 资源共享管理 ====================
    
    async def get_shared_resource(self, resource_key: str, factory_func: Optional[Callable] = None) -> Any:
        """获取共享资源 - 解决资源重复问题"""
        async with self._resource_locks[resource_key]:
            if resource_key not in self._shared_resources:
                if factory_func:
                    self._shared_resources[resource_key] = await factory_func() if asyncio.iscoroutinefunction(factory_func) else factory_func()
                else:
                    return None
            return self._shared_resources[resource_key]
    
    async def set_shared_resource(self, resource_key: str, resource: Any):
        """设置共享资源"""
        async with self._resource_locks[resource_key]:
            self._shared_resources[resource_key] = resource
    
    async def remove_shared_resource(self, resource_key: str):
        """移除共享资源"""
        async with self._resource_locks[resource_key]:
            if resource_key in self._shared_resources:
                del self._shared_resources[resource_key]
    
    # ==================== 配置管理 ====================
    
    async def update_configuration(self, new_config: RouterConfig):
        """更新配置 - 通知所有组件"""
        self.config = new_config
        
        # 发送配置变更事件
        await self.emit_event(ComponentEvent(
            event_type=EventType.CONFIGURATION_CHANGED,
            source_component=ComponentType.ROUTER_SERVICE,
            data={"config_version": new_config.version}
        ))
        
        # 通知所有组件更新配置
        for component_type in self._registered_components:
            component = self.get_component(component_type)
            if component and hasattr(component, 'update_config'):
                try:
                    await component.update_config(new_config)
                except Exception as e:
                    self.logger.error(f"组件 {component_type} 配置更新失败: {e}")
    
    # ==================== 状态监控 ====================
    
    def get_coordinator_status(self) -> Dict[str, Any]:
        """获取协调中心状态"""
        return {
            "registered_components": list(self._registered_components.keys()),
            "component_health": {
                comp_type.value: {
                    "healthy": health.healthy,
                    "last_check": health.last_check.isoformat(),
                    "issues": health.issues
                }
                for comp_type, health in self._component_health.items()
            },
            "storage_layer_status": {
                layer.value: {
                    "available": status.available,
                    "response_time_ms": status.response_time_ms,
                    "error_rate": status.error_rate,
                    "health_score": status.health_score,
                    "last_updated": status.last_updated.isoformat()
                }
                for layer, status in self._storage_layer_status.items()
            },
            "event_queue_size": self._event_queue.qsize(),
            "shared_resources": list(self._shared_resources.keys()),
            "last_health_sync": self._last_health_sync.isoformat(),
            "configuration_version": self.config.version
        }
    
    # ==================== 生命周期管理 ====================
    
    async def start(self):
        """启动协调中心"""
        if self._event_processing_task is None:
            self._start_coordination_services()
        self.logger.info("存储路由器协调中心已启动")
    
    async def stop(self):
        """停止协调中心"""
        if self._event_processing_task:
            self._event_processing_task.cancel()
            try:
                await self._event_processing_task
            except asyncio.CancelledError:
                pass
            self._event_processing_task = None
        
        self.logger.info("存储路由器协调中心已停止")
    
    async def __aenter__(self):
        await self.start()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.stop()


# 全局协调中心实例
_global_coordinator: Optional[StorageRouterCoordinator] = None


def get_coordinator() -> StorageRouterCoordinator:
    """获取全局协调中心实例"""
    global _global_coordinator
    if _global_coordinator is None:
        _global_coordinator = StorageRouterCoordinator()
    return _global_coordinator


async def initialize_coordination_system():
    """初始化协调系统"""
    coordinator = get_coordinator()
    await coordinator.start()
    return coordinator