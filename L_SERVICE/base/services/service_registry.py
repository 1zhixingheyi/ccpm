"""
服务注册中心实现

提供服务发现和注册功能，支持：
1. 服务自动注册和注销
2. 服务健康检查和状态管理
3. 负载均衡和服务选择
4. 服务版本管理和灰度发布
5. 服务拓扑监控
"""

import asyncio
import aiohttp
import logging
from typing import Dict, List, Optional, Set, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
import uuid
import random

from L_SERVICE.base.models.service_models import ServiceConfig, ServiceDependency


@dataclass
class ServiceInfo:
    """服务信息"""
    id: str
    name: str
    version: str
    host: str
    port: int
    status: str = "running"
    health_check_url: Optional[str] = None
    last_heartbeat: datetime = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.last_heartbeat is None:
            self.last_heartbeat = datetime.now()
        if self.metadata is None:
            self.metadata = {}
    
    @property
    def base_url(self) -> str:
        """服务基础URL"""
        return f"http://{self.host}:{self.port}"
    
    @property
    def is_healthy(self) -> bool:
        """检查服务是否健康"""
        if self.last_heartbeat is None:
            return False
        
        # 5分钟内有心跳认为是健康的
        return datetime.now() - self.last_heartbeat < timedelta(minutes=5)


class ServiceRegistry:
    """服务注册中心实现
    
    基于内存的服务注册中心，支持：
    - 服务注册和自动发现
    - 健康检查和故障转移
    - 负载均衡算法
    - 服务版本管理
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        # 服务注册表
        self.services: Dict[str, List[ServiceInfo]] = {}
        self.service_configs: Dict[str, ServiceConfig] = {}
        
        # 健康检查
        self.health_check_interval = self.config.get('health_check_interval', 30)
        self.health_check_timeout = self.config.get('health_check_timeout', 5)
        
        # 负载均衡
        self.load_balance_strategy = self.config.get('load_balance_strategy', 'round_robin')
        self.round_robin_counters: Dict[str, int] = {}
        
        # 运行时状态
        self._running = False
        self._health_check_tasks: Set[asyncio.Task] = set()
        
        self.logger = logging.getLogger(f"{__name__}.ServiceRegistry")
        self.session = None
    
    async def initialize(self) -> None:
        """初始化服务注册中心"""
        self.logger.info("Initializing ServiceRegistry...")
        
        # 创建HTTP会话
        timeout = aiohttp.ClientTimeout(total=self.health_check_timeout)
        self.session = aiohttp.ClientSession(timeout=timeout)
        
        # 启动健康检查任务
        health_check_task = asyncio.create_task(self._health_check_loop())
        self._health_check_tasks.add(health_check_task)
        
        self._running = True
        self.logger.info("ServiceRegistry initialized")
    
    async def shutdown(self) -> None:
        """关闭服务注册中心"""
        self.logger.info("Shutting down ServiceRegistry...")
        self._running = False
        
        # 取消健康检查任务
        for task in self._health_check_tasks:
            task.cancel()
        
        if self._health_check_tasks:
            await asyncio.gather(*self._health_check_tasks, return_exceptions=True)
        
        # 关闭HTTP会话
        if self.session:
            await self.session.close()
        
        self.logger.info("ServiceRegistry shutdown complete")
    
    async def register_service(self, service_name: str, host: str, port: int,
                             health_check_url: str = None, 
                             metadata: Dict[str, Any] = None) -> str:
        """注册服务"""
        service_id = str(uuid.uuid4())
        
        service_info = ServiceInfo(
            id=service_id,
            name=service_name,
            version="1.0.0",  # 默认版本
            host=host,
            port=port,
            health_check_url=health_check_url or f"http://{host}:{port}/health",
            metadata=metadata or {}
        )
        
        # 添加到服务列表
        if service_name not in self.services:
            self.services[service_name] = []
        
        self.services[service_name].append(service_info)
        
        # 初始化轮询计数器
        if service_name not in self.round_robin_counters:
            self.round_robin_counters[service_name] = 0
        
        self.logger.info(f"Registered service: {service_name} at {host}:{port}")
        return service_id
    
    async def unregister_service(self, service_name: str, service_id: str = None) -> bool:
        """注销服务"""
        if service_name not in self.services:
            return False
        
        if service_id:
            # 注销特定实例
            original_count = len(self.services[service_name])
            self.services[service_name] = [
                service for service in self.services[service_name]
                if service.id != service_id
            ]
            success = len(self.services[service_name]) < original_count
        else:
            # 注销所有实例
            self.services[service_name] = []
            success = True
        
        # 清理空服务列表
        if not self.services[service_name]:
            del self.services[service_name]
            if service_name in self.round_robin_counters:
                del self.round_robin_counters[service_name]
        
        if success:
            self.logger.info(f"Unregistered service: {service_name}")
        
        return success
    
    async def discover_service(self, service_name: str, 
                             healthy_only: bool = True) -> List[ServiceInfo]:
        """发现服务实例"""
        if service_name not in self.services:
            return []
        
        services = self.services[service_name]
        
        if healthy_only:
            services = [service for service in services if service.is_healthy]
        
        return services.copy()
    
    async def get_service_instance(self, service_name: str,
                                 strategy: str = None) -> Optional[ServiceInfo]:
        """获取服务实例（负载均衡）"""
        available_services = await self.discover_service(service_name, healthy_only=True)
        
        if not available_services:
            return None
        
        # 选择负载均衡策略
        lb_strategy = strategy or self.load_balance_strategy
        
        if lb_strategy == 'round_robin':
            return self._round_robin_select(service_name, available_services)
        elif lb_strategy == 'random':
            return random.choice(available_services)
        elif lb_strategy == 'least_connections':
            return self._least_connections_select(available_services)
        else:
            # 默认轮询
            return self._round_robin_select(service_name, available_services)
    
    def _round_robin_select(self, service_name: str, services: List[ServiceInfo]) -> ServiceInfo:
        """轮询选择算法"""
        if service_name not in self.round_robin_counters:
            self.round_robin_counters[service_name] = 0
        
        index = self.round_robin_counters[service_name] % len(services)
        self.round_robin_counters[service_name] += 1
        
        return services[index]
    
    def _least_connections_select(self, services: List[ServiceInfo]) -> ServiceInfo:
        """最少连接选择算法"""
        # 简化实现：随机选择
        # 实际应该维护每个服务的活跃连接数
        return random.choice(services)
    
    async def get_all_services(self) -> Dict[str, List[ServiceInfo]]:
        """获取所有注册服务"""
        return {
            name: services.copy() 
            for name, services in self.services.items()
        }
    
    async def get_service_topology(self) -> Dict[str, Any]:
        """获取服务拓扑"""
        topology = {
            'services': {},
            'total_services': len(self.services),
            'total_instances': sum(len(instances) for instances in self.services.values()),
            'healthy_instances': 0,
            'timestamp': datetime.now()
        }
        
        for service_name, instances in self.services.items():
            healthy_count = sum(1 for instance in instances if instance.is_healthy)
            topology['healthy_instances'] += healthy_count
            
            topology['services'][service_name] = {
                'total_instances': len(instances),
                'healthy_instances': healthy_count,
                'instances': [
                    {
                        'id': instance.id,
                        'host': instance.host,
                        'port': instance.port,
                        'status': instance.status,
                        'is_healthy': instance.is_healthy,
                        'last_heartbeat': instance.last_heartbeat
                    }
                    for instance in instances
                ]
            }
        
        return topology
    
    # 健康检查相关方法
    
    async def _health_check_loop(self) -> None:
        """健康检查循环"""
        self.logger.info("Health check loop started")
        
        while self._running:
            try:
                await self._perform_health_checks()
                await asyncio.sleep(self.health_check_interval)
            except Exception as e:
                self.logger.error(f"Health check loop error: {e}")
                await asyncio.sleep(self.health_check_interval)
    
    async def _perform_health_checks(self) -> None:
        """执行健康检查"""
        check_tasks = []
        
        for service_name, instances in self.services.items():
            for instance in instances:
                if instance.health_check_url:
                    task = asyncio.create_task(
                        self._check_service_health(instance)
                    )
                    check_tasks.append(task)
        
        # 并行执行所有健康检查
        if check_tasks:
            results = await asyncio.gather(*check_tasks, return_exceptions=True)
            
            # 统计健康检查结果
            healthy_count = sum(1 for r in results if r is True)
            total_count = len(results)
            
            self.logger.debug(f"Health checks: {healthy_count}/{total_count} healthy")
    
    async def _check_service_health(self, service: ServiceInfo) -> bool:
        """检查单个服务健康状态"""
        try:
            async with self.session.get(service.health_check_url) as response:
                if response.status == 200:
                    service.status = "running"
                    service.last_heartbeat = datetime.now()
                    return True
                else:
                    service.status = "unhealthy"
                    return False
                    
        except Exception as e:
            service.status = "error"
            self.logger.debug(f"Health check failed for {service.name}: {e}")
            return False
    
    async def update_service_metadata(self, service_name: str, service_id: str,
                                    metadata: Dict[str, Any]) -> bool:
        """更新服务元数据"""
        if service_name not in self.services:
            return False
        
        for service in self.services[service_name]:
            if service.id == service_id:
                service.metadata.update(metadata)
                self.logger.info(f"Updated metadata for {service_name}:{service_id}")
                return True
        
        return False
    
    async def get_service_dependencies(self, service_name: str) -> List[ServiceDependency]:
        """获取服务依赖关系"""
        if service_name not in self.service_configs:
            return []
        
        # 从配置中解析依赖关系
        # 实际实现需要根据配置结构调整
        return []
    
    async def check_service_dependencies(self, service_name: str) -> Dict[str, bool]:
        """检查服务依赖状态"""
        dependencies = await self.get_service_dependencies(service_name)
        dependency_status = {}
        
        for dep in dependencies:
            available_services = await self.discover_service(dep.service_name)
            dependency_status[dep.service_name] = len(available_services) > 0
        
        return dependency_status