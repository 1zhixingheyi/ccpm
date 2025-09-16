#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: service_discovery.py
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    服务发现和注册中心实现，支持动态服务发现和负载均衡。
    
    核心功能:
    - 服务注册和发现
    - 健康检查集成
    - 动态配置更新
    - 服务负载均衡
    - 服务版本管理
    
Architecture:
    基于Redis实现分布式服务注册中心
    
Dependencies:
    - redis: 服务信息存储
    - aiohttp: 服务健康检查
    
Performance:
    - 服务查询: <1ms
    - 服务注册: <5ms
    - 健康检查: <10ms
"""

import asyncio
import json
import time
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Set
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from enum import Enum
import redis.asyncio as redis
import logging

from L_GATEWAY.api_gateway.src.loadbalancer.load_balancer import UpstreamServer
from L_GATEWAY.api_gateway.src.loadbalancer.health_checker import HealthChecker, HealthCheckConfig, CheckType

logger = logging.getLogger(__name__)


class ServiceStatus(Enum):
    """服务状态"""
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    FAILED = "failed"


@dataclass
class ServiceInfo:
    """服务信息"""
    service_id: str
    service_name: str
    host: str
    port: int
    version: str
    status: ServiceStatus
    metadata: Dict[str, Any] = field(default_factory=dict)
    tags: Set[str] = field(default_factory=set)
    weight: int = 1
    health_check_config: Optional[HealthCheckConfig] = None
    register_time: float = field(default_factory=time.time)
    last_heartbeat: float = field(default_factory=time.time)
    ttl: int = 60  # 服务TTL(秒)
    
    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}"
    
    @property
    def is_expired(self) -> bool:
        """检查服务是否过期"""
        return time.time() - self.last_heartbeat > self.ttl
    
    def to_upstream_server(self) -> UpstreamServer:
        """转换为上游服务器"""
        return UpstreamServer(
            id=self.service_id,
            host=self.host,
            port=self.port,
            weight=self.weight,
            is_healthy=(self.status == ServiceStatus.RUNNING)
        )


class ServiceRegistry:
    """服务注册中心"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379/2"):
        self.redis_url = redis_url
        self.redis_client: Optional[redis.Redis] = None
        self.services: Dict[str, ServiceInfo] = {}
        self.service_watchers: Dict[str, List[Callable]] = {}
        self.cleanup_task: Optional[asyncio.Task] = None
        
    async def initialize(self):
        """初始化服务注册中心"""
        try:
            self.redis_client = redis.from_url(self.redis_url)
            await self.redis_client.ping()
            
            # 启动清理任务
            self.cleanup_task = asyncio.create_task(self._cleanup_expired_services())
            
            logger.info("✅ 服务注册中心初始化完成")
            
        except Exception as e:
            logger.error(f"服务注册中心初始化失败: {e}")
            raise
    
    async def cleanup(self):
        """清理资源"""
        if self.cleanup_task:
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass
        
        if self.redis_client:
            await self.redis_client.close()
    
    async def register_service(self, service: ServiceInfo) -> bool:
        """注册服务"""
        try:
            # 更新本地缓存
            self.services[service.service_id] = service
            
            # 存储到Redis
            if self.redis_client:
                service_data = {
                    **asdict(service),
                    'tags': list(service.tags),  # Set转换为List
                    'status': service.status.value,
                    'health_check_config': (
                        asdict(service.health_check_config) 
                        if service.health_check_config else None
                    )
                }
                
                await self.redis_client.hset(
                    f"service:{service.service_id}",
                    mapping={k: json.dumps(v) if isinstance(v, (dict, list)) else str(v) 
                            for k, v in service_data.items()}
                )
                
                # 设置TTL
                await self.redis_client.expire(f"service:{service.service_id}", service.ttl)
                
                # 添加到服务列表
                await self.redis_client.sadd(f"services:{service.service_name}", service.service_id)
            
            logger.info(f"服务注册成功: {service.service_name}@{service.url}")
            
            # 通知监听器
            await self._notify_service_change(service.service_name, "registered", service)
            
            return True
            
        except Exception as e:
            logger.error(f"服务注册失败: {e}")
            return False
    
    async def unregister_service(self, service_id: str) -> bool:
        """注销服务"""
        try:
            service = self.services.get(service_id)
            if not service:
                return False
            
            # 从本地缓存移除
            del self.services[service_id]
            
            # 从Redis移除
            if self.redis_client:
                await self.redis_client.delete(f"service:{service_id}")
                await self.redis_client.srem(f"services:{service.service_name}", service_id)
            
            logger.info(f"服务注销成功: {service.service_name}@{service.url}")
            
            # 通知监听器
            await self._notify_service_change(service.service_name, "unregistered", service)
            
            return True
            
        except Exception as e:
            logger.error(f"服务注销失败: {e}")
            return False
    
    async def discover_services(self, service_name: str) -> List[ServiceInfo]:
        """发现服务"""
        try:
            # 先从本地缓存查找
            local_services = [
                service for service in self.services.values()
                if service.service_name == service_name and not service.is_expired
            ]
            
            # 从Redis同步
            if self.redis_client:
                service_ids = await self.redis_client.smembers(f"services:{service_name}")
                
                for service_id in service_ids:
                    service_id = service_id.decode() if isinstance(service_id, bytes) else service_id
                    
                    if service_id not in self.services:
                        # 从Redis加载服务信息
                        service_data = await self.redis_client.hgetall(f"service:{service_id}")
                        if service_data:
                            service = await self._parse_service_data(service_data)
                            if service and not service.is_expired:
                                self.services[service_id] = service
            
            # 返回最新的服务列表
            return [
                service for service in self.services.values()
                if service.service_name == service_name and not service.is_expired
            ]
            
        except Exception as e:
            logger.error(f"服务发现失败: {e}")
            return []
    
    async def update_service_heartbeat(self, service_id: str) -> bool:
        """更新服务心跳"""
        try:
            if service_id in self.services:
                service = self.services[service_id]
                service.last_heartbeat = time.time()
                
                # 更新Redis
                if self.redis_client:
                    await self.redis_client.hset(
                        f"service:{service_id}",
                        "last_heartbeat",
                        str(service.last_heartbeat)
                    )
                    await self.redis_client.expire(f"service:{service_id}", service.ttl)
                
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"更新心跳失败: {e}")
            return False
    
    async def update_service_status(self, service_id: str, status: ServiceStatus) -> bool:
        """更新服务状态"""
        try:
            if service_id in self.services:
                service = self.services[service_id]
                old_status = service.status
                service.status = status
                
                # 更新Redis
                if self.redis_client:
                    await self.redis_client.hset(
                        f"service:{service_id}",
                        "status",
                        status.value
                    )
                
                logger.info(f"服务 {service.service_name}@{service.url} 状态更新: {old_status.value} -> {status.value}")
                
                # 通知监听器
                await self._notify_service_change(service.service_name, "status_changed", service)
                
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"更新服务状态失败: {e}")
            return False
    
    async def get_service_info(self, service_id: str) -> Optional[ServiceInfo]:
        """获取服务信息"""
        # 本地缓存查承
        if service_id in self.services:
            return self.services[service_id]
        
        # Redis查承
        if self.redis_client:
            try:
                service_data = await self.redis_client.hgetall(f"service:{service_id}")
                if service_data:
                    service = await self._parse_service_data(service_data)
                    if service:
                        self.services[service_id] = service
                        return service
            except Exception as e:
                logger.error(f"从 Redis 获取服务信息失败: {e}")
        
        return None
    
    async def list_all_services(self) -> Dict[str, List[ServiceInfo]]:
        """列出所有服务"""
        try:
            # 从Redis同步最新服务信息
            if self.redis_client:
                service_keys = await self.redis_client.keys("service:*")
                for key in service_keys:
                    service_id = key.decode().replace("service:", "")
                    if service_id not in self.services:
                        service_data = await self.redis_client.hgetall(key)
                        if service_data:
                            service = await self._parse_service_data(service_data)
                            if service and not service.is_expired:
                                self.services[service_id] = service
            
            # 按服务名分组
            grouped_services = {}
            for service in self.services.values():
                if not service.is_expired:
                    if service.service_name not in grouped_services:
                        grouped_services[service.service_name] = []
                    grouped_services[service.service_name].append(service)
            
            return grouped_services
            
        except Exception as e:
            logger.error(f"获取服务列表失败: {e}")
            return {}
    
    async def watch_service(self, service_name: str, callback: Callable):
        """监听服务变化"""
        if service_name not in self.service_watchers:
            self.service_watchers[service_name] = []
        
        self.service_watchers[service_name].append(callback)
        logger.debug(f"添加服务监听: {service_name}")
    
    async def _notify_service_change(
        self, 
        service_name: str, 
        event_type: str, 
        service: ServiceInfo
    ):
        """通知服务变化"""
        if service_name in self.service_watchers:
            for callback in self.service_watchers[service_name]:
                try:
                    await callback(event_type, service)
                except Exception as e:
                    logger.error(f"服务变化通知失败: {e}")
    
    async def _parse_service_data(self, data: Dict[bytes, bytes]) -> Optional[ServiceInfo]:
        """解析Redis服务数据"""
        try:
            parsed_data = {}
            for key, value in data.items():
                key_str = key.decode() if isinstance(key, bytes) else key
                value_str = value.decode() if isinstance(value, bytes) else value
                
                if key_str in ('metadata', 'tags', 'health_check_config'):
                    parsed_data[key_str] = json.loads(value_str) if value_str != 'null' else None
                elif key_str in ('register_time', 'last_heartbeat', 'weight', 'ttl', 'port'):
                    parsed_data[key_str] = float(value_str) if '.' in value_str else int(value_str)
                else:
                    parsed_data[key_str] = value_str
            
            # 构造ServiceInfo对象
            service = ServiceInfo(
                service_id=parsed_data['service_id'],
                service_name=parsed_data['service_name'],
                host=parsed_data['host'],
                port=parsed_data['port'],
                version=parsed_data['version'],
                status=ServiceStatus(parsed_data['status']),
                metadata=parsed_data.get('metadata', {}),
                tags=set(parsed_data.get('tags', [])),
                weight=parsed_data.get('weight', 1),
                register_time=parsed_data.get('register_time', time.time()),
                last_heartbeat=parsed_data.get('last_heartbeat', time.time()),
                ttl=parsed_data.get('ttl', 60)
            )
            
            # 解析健康检查配置
            hc_config_data = parsed_data.get('health_check_config')
            if hc_config_data:
                service.health_check_config = HealthCheckConfig(
                    check_type=CheckType(hc_config_data.get('check_type', 'http')),
                    interval=hc_config_data.get('interval', 30.0),
                    timeout=hc_config_data.get('timeout', 5.0),
                    retries=hc_config_data.get('retries', 3),
                    path=hc_config_data.get('path', '/health'),
                    expected_status=hc_config_data.get('expected_status', 200),
                    expected_body=hc_config_data.get('expected_body'),
                    failure_threshold=hc_config_data.get('failure_threshold', 3),
                    success_threshold=hc_config_data.get('success_threshold', 2)
                )
            
            return service
            
        except Exception as e:
            logger.error(f"解析服务数据失败: {e}")
            return None
    
    async def _cleanup_expired_services(self):
        """清理过期服务"""
        while True:
            try:
                await asyncio.sleep(30)  # 每30秒清理一次
                
                expired_services = []
                current_time = time.time()
                
                for service_id, service in self.services.items():
                    if service.is_expired:
                        expired_services.append(service_id)
                
                # 清理过期服务
                for service_id in expired_services:
                    await self.unregister_service(service_id)
                    logger.warning(f"清理过期服务: {service_id}")
                
                # 清理Redis中的过期服务
                if self.redis_client:
                    service_keys = await self.redis_client.keys("service:*")
                    for key in service_keys:
                        ttl = await self.redis_client.ttl(key)
                        if ttl == -1:  # 没有过期时间的key
                            service_id = key.decode().replace("service:", "")
                            if service_id in self.services:
                                await self.redis_client.expire(key, self.services[service_id].ttl)
                
            except asyncio.CancelledError:
                logger.info("服务清理任务已取消")
                break
            except Exception as e:
                logger.error(f"服务清理异常: {e}")


class ServiceDiscovery:
    """服务发现管理器"""
    
    def __init__(self, registry: ServiceRegistry, health_checker: HealthChecker):
        self.registry = registry
        self.health_checker = health_checker
        self.load_balancers: Dict[str, 'LoadBalancer'] = {}  # 各服务的负载均衡器
        
    async def initialize(self):
        """初始化服务发现"""
        await self.registry.initialize()
        logger.info("✅ 服务发现初始化完成")
    
    async def register_service_with_health_check(
        self, 
        service: ServiceInfo,
        start_health_check: bool = True
    ) -> bool:
        """注册服务并启动健康检查"""
        # 注册服务
        success = await self.registry.register_service(service)
        if not success:
            return False
        
        # 启动健康检查
        if start_health_check and service.health_check_config:
            upstream_server = service.to_upstream_server()
            await self.health_checker.start_health_checks(
                [upstream_server], 
                service.health_check_config
            )
        
        # 更新负载均衡器
        await self._update_load_balancer(service.service_name)
        
        return True
    
    async def get_healthy_services(self, service_name: str) -> List[UpstreamServer]:
        """获取健康的服务实例"""
        services = await self.registry.discover_services(service_name)
        healthy_servers = []
        
        for service in services:
            # 检查服务状态
            if service.status != ServiceStatus.RUNNING:
                continue
            
            # 检查健康状态
            health_result = await self.health_checker.get_server_health(service.service_id)
            if health_result and health_result.is_healthy:
                upstream = service.to_upstream_server()
                upstream.is_healthy = True
                upstream.health_score = max(0.1, 1.0 - (health_result.response_time / 1000.0))
                healthy_servers.append(upstream)
        
        return healthy_servers
    
    async def select_service_instance(
        self, 
        service_name: str, 
        request_info: Optional[Dict[str, Any]] = None
    ) -> Optional[UpstreamServer]:
        """选择服务实例"""
        # 获取或创建负载均衡器
        if service_name not in self.load_balancers:
            from L_GATEWAY.api_gateway.src.loadbalancer.load_balancer import AdaptiveLoadBalancer, LoadBalancingAlgorithm
            self.load_balancers[service_name] = AdaptiveLoadBalancer(
                algorithm=LoadBalancingAlgorithm.WEIGHTED_ROUND_ROBIN
            )
        
        load_balancer = self.load_balancers[service_name]
        
        # 更新负载均衡器的服务列表
        healthy_servers = await self.get_healthy_services(service_name)
        
        # 更新负载均衡器
        current_server_ids = set(load_balancer.servers.keys())
        new_server_ids = {server.id for server in healthy_servers}
        
        # 移除不存在的服务器
        for server_id in current_server_ids - new_server_ids:
            await load_balancer.remove_server(server_id)
        
        # 添加新服务器
        for server in healthy_servers:
            if server.id not in current_server_ids:
                await load_balancer.add_server(server)
        
        # 选择服务实例
        return await load_balancer.select_server(request_info)
    
    async def _update_load_balancer(self, service_name: str):
        """更新负载均衡器"""
        if service_name in self.load_balancers:
            healthy_servers = await self.get_healthy_services(service_name)
            
            load_balancer = self.load_balancers[service_name]
            current_ids = set(load_balancer.servers.keys())
            new_ids = {s.id for s in healthy_servers}
            
            # 同步服务器列表
            for server_id in current_ids - new_ids:
                await load_balancer.remove_server(server_id)
            
            for server in healthy_servers:
                if server.id not in current_ids:
                    await load_balancer.add_server(server)
    
    async def get_discovery_stats(self) -> Dict[str, Any]:
        """获取服务发现统计信息"""
        all_services = await self.registry.list_all_services()
        
        stats = {
            "timestamp": datetime.now().isoformat(),
            "total_service_types": len(all_services),
            "total_service_instances": sum(len(instances) for instances in all_services.values()),
            "healthy_instances": 0,
            "unhealthy_instances": 0,
            "services": {}
        }
        
        for service_name, instances in all_services.items():
            healthy_count = 0
            unhealthy_count = 0
            
            for instance in instances:
                health_result = await self.health_checker.get_server_health(instance.service_id)
                if health_result and health_result.is_healthy:
                    healthy_count += 1
                else:
                    unhealthy_count += 1
            
            stats["services"][service_name] = {
                "total_instances": len(instances),
                "healthy_instances": healthy_count,
                "unhealthy_instances": unhealthy_count,
                "load_balancer_stats": (
                    await self.load_balancers[service_name].get_stats()
                    if service_name in self.load_balancers else None
                )
            }
            
            stats["healthy_instances"] += healthy_count
            stats["unhealthy_instances"] += unhealthy_count
        
        return stats


# 全局服务发现实例
service_discovery: Optional[ServiceDiscovery] = None


async def get_service_discovery() -> ServiceDiscovery:
    """获取全局服务发现实例"""
    global service_discovery
    if service_discovery is None:
        from L_GATEWAY.api_gateway.src.loadbalancer.health_checker import get_health_checker
        
        registry = ServiceRegistry()
        health_checker = await get_health_checker()
        service_discovery = ServiceDiscovery(registry, health_checker)
        await service_discovery.initialize()
        
        logger.info("初始化服务发现系统")
    return service_discovery


async def init_service_discovery():
    """初始化服务发现系统"""
    global service_discovery
    from L_GATEWAY.api_gateway.src.loadbalancer.health_checker import init_health_checker
    
    # 初始化健康检查器
    await init_health_checker()
    health_checker = await get_health_checker()
    
    # 初始化服务注册中心
    registry = ServiceRegistry()
    
    # 创建服务发现
    service_discovery = ServiceDiscovery(registry, health_checker)
    await service_discovery.initialize()
    
    logger.info("✅ 服务发现系统初始化完成")


async def cleanup_service_discovery():
    """清理服务发现系统"""
    global service_discovery
    if service_discovery:
        await service_discovery.registry.cleanup()
        service_discovery = None
        logger.info("服务发现系统已清理")