"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 适配器注册中心实现
Dependencies: typing、asyncio、threading、weakref
Status: Development

Description:
    适配器注册中心，负责管理所有第三方量化库适配器的注册、发现、
    生命周期管理、负载均衡和故障转移。

Change History:
- v1.0 (2025-08-28): 初始版本，实现适配器注册中心核心功能
"""

import asyncio
import logging
import threading
import weakref
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Type, Callable, Set
from collections import defaultdict
from L_ADAPTER.base.models.adapter_models import (
    AdapterInfo, 
    AdapterType, 
    AdapterStatus, 
    HealthStatus,
    HealthLevel
)
from L_ADAPTER.base.exceptions.adapter_exceptions import (
    AdapterError,
    AdapterNotFoundError,
    ServiceUnavailableError
)
from L_ADAPTER.base.services.base_adapter import BaseAdapter

logger = logging.getLogger(__name__)


class AdapterRegistration:
    """适配器注册信息"""
    
    def __init__(self, 
                 adapter_class: Type[BaseAdapter],
                 adapter_type: AdapterType,
                 priority: int = 0):
        self.adapter_class = adapter_class
        self.adapter_type = adapter_type
        self.priority = priority  # 优先级，数字越大优先级越高
        self.registered_at = datetime.now()
        self.instances: weakref.WeakSet = weakref.WeakSet()
        self.creation_count = 0
        self.last_created_at: Optional[datetime] = None
    
    def create_instance(self, config: Any) -> BaseAdapter:
        """创建适配器实例"""
        instance = self.adapter_class(config)
        self.instances.add(instance)
        self.creation_count += 1
        self.last_created_at = datetime.now()
        return instance
    
    @property
    def active_instance_count(self) -> int:
        """获取活跃实例数量"""
        return len(self.instances)


class AdapterRegistry:
    """适配器注册中心
    
    负责管理所有第三方量化库适配器的注册、发现和生命周期管理。
    支持动态注册、自动发现、负载均衡和故障转移。
    """
    
    def __init__(self):
        self._registrations: Dict[str, AdapterRegistration] = {}
        self._type_mapping: Dict[AdapterType, List[str]] = defaultdict(list)
        self._instances: Dict[str, weakref.ReferenceType] = {}
        self._health_cache: Dict[str, HealthStatus] = {}
        self._lock = threading.RLock()
        
        # 监控和统计
        self._stats = {
            'total_registrations': 0,
            'total_instances_created': 0,
            'active_instances': 0,
            'health_check_count': 0,
            'last_cleanup_at': datetime.now()
        }
        
        logger.info("适配器注册中心初始化完成")
    
    # ============ 注册管理 ============
    
    def register_adapter(self, 
                        name: str,
                        adapter_class: Type[BaseAdapter],
                        adapter_type: AdapterType,
                        priority: int = 0) -> None:
        """注册适配器类
        
        Args:
            name: 适配器名称(唯一标识)
            adapter_class: 适配器类
            adapter_type: 适配器类型
            priority: 优先级(用于负载均衡)
            
        Raises:
            ValueError: 适配器名称已存在时抛出
        """
        with self._lock:
            if name in self._registrations:
                raise ValueError(f"适配器 '{name}' 已注册")
            
            # 验证适配器类
            if not issubclass(adapter_class, BaseAdapter):
                raise ValueError(f"适配器类必须继承自BaseAdapter")
            
            # 创建注册信息
            registration = AdapterRegistration(
                adapter_class=adapter_class,
                adapter_type=adapter_type,
                priority=priority
            )
            
            # 注册适配器
            self._registrations[name] = registration
            self._type_mapping[adapter_type].append(name)
            
            # 按优先级排序
            self._type_mapping[adapter_type].sort(
                key=lambda x: self._registrations[x].priority,
                reverse=True
            )
            
            self._stats['total_registrations'] += 1
            
            logger.info(
                f"适配器 '{name}' 注册成功 "
                f"(类型: {adapter_type.value}, 优先级: {priority})"
            )
    
    def unregister_adapter(self, name: str) -> bool:
        """注销适配器
        
        Args:
            name: 适配器名称
            
        Returns:
            bool: 是否成功注销
        """
        with self._lock:
            if name not in self._registrations:
                logger.warning(f"尝试注销不存在的适配器: {name}")
                return False
            
            registration = self._registrations[name]
            
            # 清理实例引用
            instance_ref = self._instances.get(name)
            if instance_ref:
                instance = instance_ref()
                if instance:
                    # 异步关闭实例
                    asyncio.create_task(instance.shutdown())
                del self._instances[name]
            
            # 移除注册信息
            self._type_mapping[registration.adapter_type].remove(name)
            del self._registrations[name]
            
            # 清理健康缓存
            if name in self._health_cache:
                del self._health_cache[name]
            
            logger.info(f"适配器 '{name}' 注销成功")
            return True
    
    # ============ 实例管理 ============
    
    async def create_adapter_instance(self, 
                                    name: str, 
                                    config: Any) -> BaseAdapter:
        """创建适配器实例
        
        Args:
            name: 适配器名称
            config: 适配器配置
            
        Returns:
            BaseAdapter: 适配器实例
            
        Raises:
            AdapterNotFoundError: 适配器未找到
        """
        with self._lock:
            if name not in self._registrations:
                raise AdapterNotFoundError(name)
            
            registration = self._registrations[name]
            
            # 创建实例
            instance = registration.create_instance(config)
            
            # 存储弱引用
            self._instances[name] = weakref.ref(instance)
            self._stats['total_instances_created'] += 1
            
            logger.info(f"适配器实例创建成功: {name}")
            
            return instance
    
    async def get_adapter_instance(self, name: str) -> Optional[BaseAdapter]:
        """获取适配器实例
        
        Args:
            name: 适配器名称
            
        Returns:
            Optional[BaseAdapter]: 适配器实例，不存在返回None
        """
        instance_ref = self._instances.get(name)
        if instance_ref:
            instance = instance_ref()
            if instance:
                return instance
            else:
                # 清理失效引用
                del self._instances[name]
        
        return None
    
    # ============ 发现和查询 ============
    
    def list_adapters(self, adapter_type: Optional[AdapterType] = None) -> List[str]:
        """列出适配器
        
        Args:
            adapter_type: 适配器类型过滤，None为全部
            
        Returns:
            List[str]: 适配器名称列表
        """
        with self._lock:
            if adapter_type is None:
                return list(self._registrations.keys())
            else:
                return self._type_mapping[adapter_type].copy()
    
    def get_adapters_by_type(self, adapter_type: AdapterType) -> List[str]:
        """按类型获取适配器
        
        Args:
            adapter_type: 适配器类型
            
        Returns:
            List[str]: 适配器名称列表 (按优先级排序)
        """
        return self._type_mapping[adapter_type].copy()
    
    def adapter_exists(self, name: str) -> bool:
        """检查适配器是否存在
        
        Args:
            name: 适配器名称
            
        Returns:
            bool: 是否存在
        """
        return name in self._registrations
    
    def get_adapter_info(self, name: str) -> Optional[Dict[str, Any]]:
        """获取适配器注册信息
        
        Args:
            name: 适配器名称
            
        Returns:
            Optional[Dict]: 注册信息，不存在返回None
        """
        registration = self._registrations.get(name)
        if not registration:
            return None
        
        return {
            'name': name,
            'class_name': registration.adapter_class.__name__,
            'type': registration.adapter_type.value,
            'priority': registration.priority,
            'registered_at': registration.registered_at.isoformat(),
            'creation_count': registration.creation_count,
            'active_instances': registration.active_instance_count,
            'last_created_at': registration.last_created_at.isoformat() if registration.last_created_at else None
        }
    
    # ============ 负载均衡 ============
    
    async def get_best_adapter(self, 
                             adapter_type: AdapterType,
                             exclude_unhealthy: bool = True) -> Optional[str]:
        """获取最佳适配器
        
        根据优先级、健康状态、负载情况选择最佳适配器。
        
        Args:
            adapter_type: 适配器类型
            exclude_unhealthy: 是否排除不健康的适配器
            
        Returns:
            Optional[str]: 最佳适配器名称，无可用返回None
        """
        candidates = self.get_adapters_by_type(adapter_type)
        
        if not candidates:
            return None
        
        # 过滤不健康的适配器
        if exclude_unhealthy:
            healthy_candidates = []
            for name in candidates:
                health = await self._get_cached_health_status(name)
                if health and health.is_healthy:
                    healthy_candidates.append(name)
            candidates = healthy_candidates
        
        if not candidates:
            return None
        
        # 返回优先级最高的适配器 (列表已按优先级排序)
        return candidates[0]
    
    async def get_available_adapters(self, 
                                   adapter_type: AdapterType,
                                   min_health_level: HealthLevel = HealthLevel.WARNING) -> List[str]:
        """获取可用适配器列表
        
        Args:
            adapter_type: 适配器类型
            min_health_level: 最低健康级别要求
            
        Returns:
            List[str]: 可用适配器名称列表
        """
        candidates = self.get_adapters_by_type(adapter_type)
        available = []
        
        health_level_order = {
            HealthLevel.HEALTHY: 3,
            HealthLevel.WARNING: 2, 
            HealthLevel.CRITICAL: 1,
            HealthLevel.UNKNOWN: 0
        }
        
        min_level_score = health_level_order.get(min_health_level, 0)
        
        for name in candidates:
            health = await self._get_cached_health_status(name)
            if health:
                level_score = health_level_order.get(health.level, 0)
                if level_score >= min_level_score:
                    available.append(name)
        
        return available
    
    # ============ 健康监控 ============
    
    async def _get_cached_health_status(self, name: str) -> Optional[HealthStatus]:
        """获取缓存的健康状态
        
        Args:
            name: 适配器名称
            
        Returns:
            Optional[HealthStatus]: 健康状态，无缓存返回None
        """
        cached_health = self._health_cache.get(name)
        
        if cached_health:
            # 检查缓存是否过期 (默认60秒)
            cache_expire_time = timedelta(seconds=60)
            if datetime.now() - cached_health.checked_at < cache_expire_time:
                return cached_health
        
        # 缓存过期或不存在，尝试实时检查
        instance = await self.get_adapter_instance(name)
        if instance:
            try:
                health = await instance.health_check()
                self._health_cache[name] = health
                self._stats['health_check_count'] += 1
                return health
            except Exception as e:
                logger.error(f"适配器 {name} 健康检查失败: {e}")
        
        return None
    
    async def check_all_adapters_health(self) -> Dict[str, HealthStatus]:
        """检查所有适配器健康状态
        
        Returns:
            Dict[str, HealthStatus]: 适配器健康状态映射
        """
        health_results = {}
        
        for name in self._registrations.keys():
            try:
                health = await self._get_cached_health_status(name)
                if health:
                    health_results[name] = health
            except Exception as e:
                logger.error(f"检查适配器 {name} 健康状态失败: {e}")
        
        return health_results
    
    # ============ 故障转移 ============
    
    async def get_failover_adapter(self, 
                                 failed_adapter: str,
                                 adapter_type: AdapterType) -> Optional[str]:
        """获取故障转移适配器
        
        Args:
            failed_adapter: 失败的适配器名称
            adapter_type: 适配器类型
            
        Returns:
            Optional[str]: 故障转移适配器名称
        """
        candidates = self.get_adapters_by_type(adapter_type)
        
        # 排除失败的适配器
        candidates = [name for name in candidates if name != failed_adapter]
        
        # 选择健康的适配器
        for name in candidates:
            health = await self._get_cached_health_status(name)
            if health and health.is_healthy:
                logger.info(f"为失败适配器 {failed_adapter} 选择故障转移目标: {name}")
                return name
        
        logger.warning(f"未找到适配器类型 {adapter_type.value} 的故障转移目标")
        return None
    
    # ============ 批量操作 ============
    
    async def initialize_all_adapters(self, 
                                    adapter_configs: Dict[str, Any],
                                    adapter_type: Optional[AdapterType] = None) -> Dict[str, bool]:
        """批量初始化适配器
        
        Args:
            adapter_configs: 适配器配置字典 {adapter_name: config}
            adapter_type: 适配器类型过滤，None为全部
            
        Returns:
            Dict[str, bool]: 初始化结果 {adapter_name: success}
        """
        targets = self.list_adapters(adapter_type)
        results = {}
        
        # 并发初始化
        tasks = []
        for name in targets:
            if name in adapter_configs:
                task = self._initialize_single_adapter(name, adapter_configs[name])
                tasks.append((name, task))
        
        # 等待所有初始化完成
        for name, task in tasks:
            try:
                await task
                results[name] = True
                logger.info(f"适配器 {name} 初始化成功")
            except Exception as e:
                results[name] = False
                logger.error(f"适配器 {name} 初始化失败: {e}")
        
        return results
    
    async def _initialize_single_adapter(self, name: str, config: Any) -> None:
        """初始化单个适配器"""
        instance = await self.create_adapter_instance(name, config)
        await instance.initialize()
    
    async def shutdown_all_adapters(self, 
                                  adapter_type: Optional[AdapterType] = None) -> Dict[str, bool]:
        """批量关闭适配器
        
        Args:
            adapter_type: 适配器类型过滤，None为全部
            
        Returns:
            Dict[str, bool]: 关闭结果 {adapter_name: success}
        """
        results = {}
        
        # 获取要关闭的实例
        instances_to_shutdown = []
        for name in self.list_adapters(adapter_type):
            instance = await self.get_adapter_instance(name)
            if instance:
                instances_to_shutdown.append((name, instance))
        
        # 并发关闭
        tasks = []
        for name, instance in instances_to_shutdown:
            task = self._shutdown_single_adapter(name, instance)
            tasks.append((name, task))
        
        for name, task in tasks:
            try:
                await task
                results[name] = True
            except Exception as e:
                results[name] = False
                logger.error(f"适配器 {name} 关闭失败: {e}")
        
        return results
    
    async def _shutdown_single_adapter(self, name: str, instance: BaseAdapter) -> None:
        """关闭单个适配器"""
        await instance.shutdown()
        
        # 清理引用
        if name in self._instances:
            del self._instances[name]
        if name in self._health_cache:
            del self._health_cache[name]
    
    # ============ 统计和监控 ============
    
    def get_registry_stats(self) -> Dict[str, Any]:
        """获取注册中心统计信息
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        with self._lock:
            # 更新活跃实例数
            active_count = 0
            for name in self._registrations:
                instance = self._instances.get(name)
                if instance and instance():
                    active_count += 1
            
            self._stats['active_instances'] = active_count
            
            return {
                'total_registrations': len(self._registrations),
                'active_instances': active_count,
                'registrations_by_type': {
                    adapter_type.value: len(adapters) 
                    for adapter_type, adapters in self._type_mapping.items()
                },
                'health_cache_size': len(self._health_cache),
                'stats': self._stats.copy()
            }
    
    async def cleanup_registry(self) -> None:
        """清理注册中心
        
        清理失效的实例引用、过期的健康缓存等。
        """
        cleaned_instances = 0
        cleaned_health_cache = 0
        
        # 清理失效实例引用
        for name in list(self._instances.keys()):
            instance_ref = self._instances[name]
            if not instance_ref():  # 实例已被垃圾回收
                del self._instances[name]
                cleaned_instances += 1
        
        # 清理过期健康缓存
        expire_time = datetime.now() - timedelta(minutes=5)
        for name in list(self._health_cache.keys()):
            health = self._health_cache[name]
            if health.checked_at < expire_time:
                del self._health_cache[name]
                cleaned_health_cache += 1
        
        self._stats['last_cleanup_at'] = datetime.now()
        
        if cleaned_instances > 0 or cleaned_health_cache > 0:
            logger.info(
                f"注册中心清理完成: "
                f"清理实例引用 {cleaned_instances} 个, "
                f"清理健康缓存 {cleaned_health_cache} 个"
            )
    
    # ============ 注册中心状态 ============
    
    async def get_registry_health(self) -> HealthStatus:
        """获取注册中心健康状态
        
        Returns:
            HealthStatus: 注册中心健康状态
        """
        # 检查注册的适配器健康状态
        health_results = await self.check_all_adapters_health()
        
        total_adapters = len(self._registrations)
        healthy_adapters = sum(1 for h in health_results.values() if h.is_healthy)
        
        if total_adapters == 0:
            is_healthy = True
            level = HealthLevel.HEALTHY
            message = "注册中心运行正常，暂无适配器"
        elif healthy_adapters / total_adapters >= 0.8:
            is_healthy = True
            level = HealthLevel.HEALTHY
            message = f"注册中心健康，{healthy_adapters}/{total_adapters} 个适配器正常"
        elif healthy_adapters / total_adapters >= 0.5:
            is_healthy = False
            level = HealthLevel.WARNING
            message = f"注册中心警告，仅 {healthy_adapters}/{total_adapters} 个适配器正常"
        else:
            is_healthy = False
            level = HealthLevel.CRITICAL
            message = f"注册中心严重，仅 {healthy_adapters}/{total_adapters} 个适配器正常"
        
        return HealthStatus(
            is_healthy=is_healthy,
            level=level,
            message=message,
            checked_at=datetime.now(),
            response_time=0.0,
            details={
                'total_adapters': total_adapters,
                'healthy_adapters': healthy_adapters,
                'stats': self.get_registry_stats()
            }
        )


# 全局单例注册中心
_global_registry: Optional[AdapterRegistry] = None
_registry_lock = threading.Lock()


def get_global_registry() -> AdapterRegistry:
    """获取全局适配器注册中心单例
    
    Returns:
        AdapterRegistry: 全局注册中心实例
    """
    global _global_registry
    
    if _global_registry is None:
        with _registry_lock:
            if _global_registry is None:
                _global_registry = AdapterRegistry()
    
    return _global_registry


# 便捷函数
async def register_adapter(name: str, 
                         adapter_class: Type[BaseAdapter],
                         adapter_type: AdapterType,
                         priority: int = 0) -> None:
    """注册适配器到全局注册中心"""
    registry = get_global_registry()
    registry.register_adapter(name, adapter_class, adapter_type, priority)


async def get_adapter(name: str) -> Optional[BaseAdapter]:
    """从全局注册中心获取适配器实例"""
    registry = get_global_registry()
    return await registry.get_adapter_instance(name)


async def list_all_adapters() -> List[str]:
    """列出全局注册中心的所有适配器"""
    registry = get_global_registry()
    return registry.list_adapters()