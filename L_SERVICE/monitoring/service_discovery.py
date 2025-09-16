"""
Service Layer服务发现
Purpose: 为7大业务服务提供服务注册、发现和负载均衡功能
Author: Claude-06-OPT (Service Layer Optimizer)
Created: 2025-08-29

Features:
- 服务注册和注销
- 健康状态检查集成
- 负载均衡策略
- 服务实例管理
"""

import asyncio
import json
import time
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import logging
import random
import hashlib

logger = logging.getLogger(__name__)


class ServiceStatus(Enum):
    """服务状态枚举"""
    ACTIVE = "active"         # 活跃
    INACTIVE = "inactive"     # 非活跃
    DRAINING = "draining"     # 排水中
    MAINTENANCE = "maintenance" # 维护中


class LoadBalanceStrategy(Enum):
    """负载均衡策略枚举"""
    ROUND_ROBIN = "round_robin"       # 轮询
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"  # 加权轮询
    LEAST_CONNECTIONS = "least_connections"        # 最少连接
    RANDOM = "random"                              # 随机
    CONSISTENT_HASH = "consistent_hash"            # 一致性哈希


@dataclass
class ServiceInstance:
    """服务实例"""
    service_name: str
    instance_id: str
    host: str
    port: int
    status: ServiceStatus = ServiceStatus.ACTIVE
    weight: int = 1
    metadata: Dict[str, str] = field(default_factory=dict)
    health_check_url: Optional[str] = None
    last_heartbeat: datetime = field(default_factory=datetime.now)
    connection_count: int = 0
    version: str = "1.0.0"
    tags: List[str] = field(default_factory=list)
    
    @property
    def endpoint(self) -> str:
        """获取服务端点"""
        return f"http://{self.host}:{self.port}"
    
    @property
    def is_healthy(self) -> bool:
        """检查实例是否健康"""
        # 如果超过30秒没有心跳，认为不健康
        return (datetime.now() - self.last_heartbeat).total_seconds() < 30


@dataclass
class ServiceDefinition:
    """服务定义"""
    name: str
    instances: List[ServiceInstance] = field(default_factory=list)
    load_balance_strategy: LoadBalanceStrategy = LoadBalanceStrategy.ROUND_ROBIN
    health_check_interval: int = 10  # 健康检查间隔（秒）
    heartbeat_timeout: int = 30      # 心跳超时（秒）
    metadata: Dict[str, str] = field(default_factory=dict)
    
    def get_healthy_instances(self) -> List[ServiceInstance]:
        """获取健康的服务实例"""
        return [instance for instance in self.instances if instance.is_healthy and instance.status == ServiceStatus.ACTIVE]


class ServiceDiscovery:
    """企业级服务发现系统"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.services: Dict[str, ServiceDefinition] = {}
        self.load_balancer_state: Dict[str, Dict[str, Any]] = {}  # 负载均衡状态
        self.discovery_listeners: List[Callable] = []
        self.health_check_tasks: Dict[str, asyncio.Task] = {}
        self.cleanup_task: Optional[asyncio.Task] = None
        
        # 初始化默认的Service Layer服务
        self._setup_default_services()
    
    def _setup_default_services(self):
        """设置默认的Service Layer服务"""
        default_services = [
            'market_data_service',
            'strategy_service',
            'trading_service',
            'risk_service',
            'portfolio_service', 
            'backtest_service',
            'notification_service'
        ]
        
        for service_name in default_services:
            self.services[service_name] = ServiceDefinition(
                name=service_name,
                load_balance_strategy=LoadBalanceStrategy.ROUND_ROBIN,
                health_check_interval=10,
                heartbeat_timeout=30
            )
            
            # 初始化负载均衡状态
            self.load_balancer_state[service_name] = {
                'round_robin_index': 0,
                'connection_counts': {}
            }
    
    async def start(self):
        """启动服务发现"""
        # 启动健康检查任务
        for service_name in self.services:
            task = asyncio.create_task(self._health_check_loop(service_name))
            self.health_check_tasks[service_name] = task
        
        # 启动清理任务
        self.cleanup_task = asyncio.create_task(self._cleanup_loop())
        
        logger.info("Service discovery started")
    
    async def stop(self):
        """停止服务发现"""
        # 停止健康检查任务
        for task in self.health_check_tasks.values():
            task.cancel()
        
        await asyncio.gather(*self.health_check_tasks.values(), return_exceptions=True)
        
        # 停止清理任务
        if self.cleanup_task:
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Service discovery stopped")
    
    async def register_service(self, service_name: str, host: str, port: int,
                             instance_id: Optional[str] = None,
                             metadata: Optional[Dict[str, str]] = None,
                             health_check_url: Optional[str] = None,
                             weight: int = 1,
                             tags: Optional[List[str]] = None) -> str:
        """注册服务实例"""
        if instance_id is None:
            instance_id = f"{service_name}-{host}-{port}-{int(time.time())}"
        
        instance = ServiceInstance(
            service_name=service_name,
            instance_id=instance_id,
            host=host,
            port=port,
            metadata=metadata or {},
            health_check_url=health_check_url,
            weight=weight,
            tags=tags or []
        )
        
        # 确保服务存在
        if service_name not in self.services:
            self.services[service_name] = ServiceDefinition(name=service_name)
            self.load_balancer_state[service_name] = {
                'round_robin_index': 0,
                'connection_counts': {}
            }
        
        # 添加实例
        service_def = self.services[service_name]
        
        # 检查是否已存在相同实例
        existing_instance = None
        for i, existing in enumerate(service_def.instances):
            if existing.instance_id == instance_id:
                existing_instance = i
                break
        
        if existing_instance is not None:
            service_def.instances[existing_instance] = instance
            logger.info(f"Updated service instance: {instance_id}")
        else:
            service_def.instances.append(instance)
            logger.info(f"Registered new service instance: {instance_id}")
        
        # 通知监听器
        await self._notify_listeners('register', service_name, instance)
        
        return instance_id
    
    async def deregister_service(self, service_name: str, instance_id: str):
        """注销服务实例"""
        if service_name not in self.services:
            logger.warning(f"Service {service_name} not found for deregistration")
            return
        
        service_def = self.services[service_name]
        instance_to_remove = None
        
        for i, instance in enumerate(service_def.instances):
            if instance.instance_id == instance_id:
                instance_to_remove = i
                break
        
        if instance_to_remove is not None:
            removed_instance = service_def.instances.pop(instance_to_remove)
            logger.info(f"Deregistered service instance: {instance_id}")
            
            # 通知监听器
            await self._notify_listeners('deregister', service_name, removed_instance)
        else:
            logger.warning(f"Instance {instance_id} not found in service {service_name}")
    
    async def update_instance_status(self, service_name: str, instance_id: str, 
                                   status: ServiceStatus):
        """更新服务实例状态"""
        if service_name not in self.services:
            return
        
        service_def = self.services[service_name]
        for instance in service_def.instances:
            if instance.instance_id == instance_id:
                old_status = instance.status
                instance.status = status
                logger.info(f"Updated {instance_id} status: {old_status} -> {status}")
                
                # 通知监听器
                await self._notify_listeners('status_change', service_name, instance)
                break
    
    async def heartbeat(self, service_name: str, instance_id: str):
        """更新服务实例心跳"""
        if service_name not in self.services:
            return
        
        service_def = self.services[service_name]
        for instance in service_def.instances:
            if instance.instance_id == instance_id:
                instance.last_heartbeat = datetime.now()
                logger.debug(f"Updated heartbeat for {instance_id}")
                break
    
    async def discover_service(self, service_name: str, 
                             strategy: Optional[LoadBalanceStrategy] = None) -> Optional[ServiceInstance]:
        """发现并选择一个服务实例"""
        if service_name not in self.services:
            logger.warning(f"Service {service_name} not found")
            return None
        
        service_def = self.services[service_name]
        healthy_instances = service_def.get_healthy_instances()
        
        if not healthy_instances:
            logger.warning(f"No healthy instances found for service {service_name}")
            return None
        
        # 使用指定策略或服务默认策略
        lb_strategy = strategy or service_def.load_balance_strategy
        
        # 根据负载均衡策略选择实例
        selected_instance = await self._select_instance(service_name, healthy_instances, lb_strategy)
        
        if selected_instance:
            # 更新连接计数
            selected_instance.connection_count += 1
            logger.debug(f"Selected instance {selected_instance.instance_id} for {service_name}")
        
        return selected_instance
    
    async def _select_instance(self, service_name: str, instances: List[ServiceInstance],
                             strategy: LoadBalanceStrategy) -> Optional[ServiceInstance]:
        """根据策略选择服务实例"""
        if not instances:
            return None
        
        if strategy == LoadBalanceStrategy.ROUND_ROBIN:
            return await self._round_robin_select(service_name, instances)
        elif strategy == LoadBalanceStrategy.WEIGHTED_ROUND_ROBIN:
            return await self._weighted_round_robin_select(service_name, instances)
        elif strategy == LoadBalanceStrategy.LEAST_CONNECTIONS:
            return await self._least_connections_select(instances)
        elif strategy == LoadBalanceStrategy.RANDOM:
            return await self._random_select(instances)
        elif strategy == LoadBalanceStrategy.CONSISTENT_HASH:
            return await self._consistent_hash_select(service_name, instances)
        else:
            return instances[0]  # 默认返回第一个
    
    async def _round_robin_select(self, service_name: str, 
                                instances: List[ServiceInstance]) -> ServiceInstance:
        """轮询选择"""
        state = self.load_balancer_state[service_name]
        index = state['round_robin_index'] % len(instances)
        state['round_robin_index'] = (index + 1) % len(instances)
        return instances[index]
    
    async def _weighted_round_robin_select(self, service_name: str,
                                         instances: List[ServiceInstance]) -> ServiceInstance:
        """加权轮询选择"""
        # 构建加权实例列表
        weighted_instances = []
        for instance in instances:
            weighted_instances.extend([instance] * instance.weight)
        
        if not weighted_instances:
            return instances[0]
        
        state = self.load_balancer_state[service_name]
        index = state['round_robin_index'] % len(weighted_instances)
        state['round_robin_index'] = (index + 1) % len(weighted_instances)
        return weighted_instances[index]
    
    async def _least_connections_select(self, instances: List[ServiceInstance]) -> ServiceInstance:
        """最少连接选择"""
        return min(instances, key=lambda x: x.connection_count)
    
    async def _random_select(self, instances: List[ServiceInstance]) -> ServiceInstance:
        """随机选择"""
        return random.choice(instances)
    
    async def _consistent_hash_select(self, service_name: str,
                                    instances: List[ServiceInstance],
                                    key: Optional[str] = None) -> ServiceInstance:
        """一致性哈希选择"""
        if key is None:
            key = service_name
        
        # 简单的一致性哈希实现
        hash_value = int(hashlib.md5(key.encode()).hexdigest(), 16)
        index = hash_value % len(instances)
        return instances[index]
    
    async def get_all_services(self) -> Dict[str, ServiceDefinition]:
        """获取所有服务"""
        return self.services.copy()
    
    async def get_service_instances(self, service_name: str) -> List[ServiceInstance]:
        """获取指定服务的所有实例"""
        if service_name not in self.services:
            return []
        return self.services[service_name].instances.copy()
    
    async def get_healthy_instances(self, service_name: str) -> List[ServiceInstance]:
        """获取指定服务的健康实例"""
        if service_name not in self.services:
            return []
        return self.services[service_name].get_healthy_instances()
    
    def add_discovery_listener(self, listener: Callable):
        """添加服务发现监听器"""
        self.discovery_listeners.append(listener)
    
    async def _notify_listeners(self, event_type: str, service_name: str, instance: ServiceInstance):
        """通知监听器"""
        for listener in self.discovery_listeners:
            try:
                await listener(event_type, service_name, instance)
            except Exception as e:
                logger.error(f"Error in discovery listener: {e}")
    
    async def _health_check_loop(self, service_name: str):
        """健康检查循环"""
        if service_name not in self.services:
            return
        
        service_def = self.services[service_name]
        
        while True:
            try:
                await self._check_service_health(service_def)
                await asyncio.sleep(service_def.health_check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in health check for {service_name}: {e}")
                await asyncio.sleep(5)
    
    async def _check_service_health(self, service_def: ServiceDefinition):
        """检查服务健康状态"""
        for instance in service_def.instances:
            if instance.health_check_url:
                try:
                    import aiohttp
                    async with aiohttp.ClientSession() as session:
                        async with session.get(
                            instance.health_check_url,
                            timeout=aiohttp.ClientTimeout(total=5)
                        ) as response:
                            if response.status == 200:
                                instance.last_heartbeat = datetime.now()
                                if instance.status != ServiceStatus.ACTIVE:
                                    instance.status = ServiceStatus.ACTIVE
                                    logger.info(f"Instance {instance.instance_id} is now healthy")
                            else:
                                if instance.status == ServiceStatus.ACTIVE:
                                    instance.status = ServiceStatus.INACTIVE
                                    logger.warning(f"Instance {instance.instance_id} health check failed: {response.status}")
                except Exception as e:
                    if instance.status == ServiceStatus.ACTIVE:
                        instance.status = ServiceStatus.INACTIVE
                        logger.warning(f"Instance {instance.instance_id} health check error: {e}")
    
    async def _cleanup_loop(self):
        """清理循环 - 清理不健康的实例"""
        while True:
            try:
                await self._cleanup_unhealthy_instances()
                await asyncio.sleep(60)  # 每分钟清理一次
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")
                await asyncio.sleep(10)
    
    async def _cleanup_unhealthy_instances(self):
        """清理不健康的实例"""
        for service_name, service_def in self.services.items():
            instances_to_remove = []
            
            for instance in service_def.instances:
                # 如果实例超过5分钟没有心跳，认为已死亡，进行清理
                time_since_heartbeat = (datetime.now() - instance.last_heartbeat).total_seconds()
                if time_since_heartbeat > 300:  # 5分钟
                    instances_to_remove.append(instance)
            
            # 移除死亡实例
            for instance in instances_to_remove:
                service_def.instances.remove(instance)
                logger.info(f"Cleaned up dead instance: {instance.instance_id}")
                
                # 通知监听器
                await self._notify_listeners('cleanup', service_name, instance)
    
    async def get_service_summary(self) -> Dict[str, Any]:
        """获取服务发现摘要"""
        total_services = len(self.services)
        total_instances = sum(len(service.instances) for service in self.services.values())
        healthy_instances = sum(len(service.get_healthy_instances()) for service in self.services.values())
        
        service_details = {}
        for name, service in self.services.items():
            service_details[name] = {
                'total_instances': len(service.instances),
                'healthy_instances': len(service.get_healthy_instances()),
                'load_balance_strategy': service.load_balance_strategy.value,
                'health_check_interval': service.health_check_interval
            }
        
        return {
            'total_services': total_services,
            'total_instances': total_instances,
            'healthy_instances': healthy_instances,
            'health_percentage': (healthy_instances / total_instances * 100) if total_instances > 0 else 0,
            'service_details': service_details,
            'discovery_listeners': len(self.discovery_listeners),
            'health_check_tasks': len(self.health_check_tasks),
            'last_updated': datetime.now().isoformat()
        }