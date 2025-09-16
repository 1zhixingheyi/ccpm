#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: upstream_manager.py
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    上游服务管理器，负责统一管理所有上游服务的生命周期。
    
    核心功能:
    - 服务注册和注销
    - 动态配置更新
    - 负载均衡集成
    - 健康状态管理
    - 服务版本管理
    
Architecture:
    集成负载均衡器、健康检查器和服务发现
    
Performance:
    - 服务注册: <5ms
    - 状态更新: <1ms
    - 负载路由: <2ms
"""

import asyncio
import time
import json
from typing import Dict, Any, Optional, List, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import logging

from L_GATEWAY.api_gateway.src.loadbalancer.load_balancer import LoadBalancer, UpstreamServer, LoadBalancingAlgorithm
from L_GATEWAY.api_gateway.src.loadbalancer.health_checker import (
    HealthChecker, HealthCheckConfig, CheckType, HealthStatus, HealthCheckResult
)
from L_GATEWAY.api_gateway.src.loadbalancer.service_discovery import ServiceDiscovery, ServiceRegistry, ServiceInfo, ServiceStatus

logger = logging.getLogger(__name__)


class UpstreamType(Enum):
    """上游服务类型"""
    TRADING_SERVICE = "trading_service"
    MARKET_DATA_SERVICE = "market_data_service"
    STRATEGY_SERVICE = "strategy_service"
    PORTFOLIO_SERVICE = "portfolio_service"
    RISK_SERVICE = "risk_service"
    NOTIFICATION_SERVICE = "notification_service"


@dataclass
class UpstreamService:
    """上游服务定义"""
    service_type: UpstreamType
    service_name: str
    instances: List[UpstreamServer] = field(default_factory=list)
    load_balancer: Optional[LoadBalancer] = None
    health_config: Optional[HealthCheckConfig] = None
    is_enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_instance(self, server: UpstreamServer):
        """添加服务实例"""
        if server not in self.instances:
            self.instances.append(server)
    
    def remove_instance(self, server_id: str) -> bool:
        """移除服务实例"""
        for i, instance in enumerate(self.instances):
            if instance.id == server_id:
                del self.instances[i]
                return True
        return False
    
    @property
    def healthy_instances(self) -> List[UpstreamServer]:
        """获取健康实例"""
        return [instance for instance in self.instances if instance.is_healthy]
    
    @property
    def total_capacity(self) -> int:
        """总容量"""
        return sum(instance.max_connections for instance in self.healthy_instances)
    
    @property
    def current_load(self) -> float:
        """当前负载率"""
        if not self.instances:
            return 0.0
        
        total_connections = sum(instance.current_connections for instance in self.instances)
        max_connections = sum(instance.max_connections for instance in self.instances)
        
        return total_connections / max_connections if max_connections > 0 else 0.0


class UpstreamManager:
    """上游服务管理器"""
    
    def __init__(self):
        self.services: Dict[str, UpstreamService] = {}
        self.service_discovery: Optional[ServiceDiscovery] = None
        self.default_health_config = HealthCheckConfig(
            check_type=CheckType.HTTP,
            interval=15.0,  # 15秒检查一次
            timeout=3.0,
            retries=2,
            path="/health",
            expected_status=200,
            failure_threshold=3,
            success_threshold=2
        )
        self.monitoring_task: Optional[asyncio.Task] = None
        
    async def initialize(self):
        """初始化上游管理器"""
        try:
            # 初始化服务发现
            from L_GATEWAY.api_gateway.src.loadbalancer.service_discovery import init_service_discovery, get_service_discovery
            await init_service_discovery()
            self.service_discovery = await get_service_discovery()
            
            # 初始化默认服务
            await self._register_default_services()
            
            # 启动服务监控
            self.monitoring_task = asyncio.create_task(self._monitor_services())
            
            logger.info("✅ 上游服务管理器初始化完成")
            
        except Exception as e:
            logger.error(f"上游服务管理器初始化失败: {e}")
            raise
    
    async def cleanup(self):
        """清理资源"""
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        if self.service_discovery:
            await self.service_discovery.registry.cleanup()
    
    async def _register_default_services(self):
        """注册默认服务"""
        default_services = [
            {
                "type": UpstreamType.TRADING_SERVICE,
                "name": "trading-service",
                "instances": [
                    {"host": "localhost", "port": 8001, "weight": 1},
                    {"host": "localhost", "port": 8002, "weight": 1}
                ]
            },
            {
                "type": UpstreamType.MARKET_DATA_SERVICE,
                "name": "market-data-service",
                "instances": [
                    {"host": "localhost", "port": 8003, "weight": 2},
                    {"host": "localhost", "port": 8004, "weight": 1}
                ]
            },
            {
                "type": UpstreamType.STRATEGY_SERVICE,
                "name": "strategy-service", 
                "instances": [
                    {"host": "localhost", "port": 8005, "weight": 1}
                ]
            },
            {
                "type": UpstreamType.PORTFOLIO_SERVICE,
                "name": "portfolio-service",
                "instances": [
                    {"host": "localhost", "port": 8006, "weight": 1}
                ]
            },
            {
                "type": UpstreamType.RISK_SERVICE,
                "name": "risk-service",
                "instances": [
                    {"host": "localhost", "port": 8007, "weight": 2}
                ]
            }
        ]
        
        for service_def in default_services:
            await self._create_upstream_service(
                service_def["type"],
                service_def["name"],
                service_def["instances"]
            )
    
    async def _create_upstream_service(
        self,
        service_type: UpstreamType,
        service_name: str,
        instances: List[Dict[str, Any]]
    ):
        """创建上游服务"""
        try:
            # 创建服务实例
            upstream_servers = []
            for i, instance_config in enumerate(instances):
                server = UpstreamServer(
                    id=f"{service_name}-{i+1}",
                    host=instance_config["host"],
                    port=instance_config["port"],
                    weight=instance_config.get("weight", 1),
                    max_connections=instance_config.get("max_connections", 1000)
                )
                upstream_servers.append(server)
            
            # 创建负载均衡器
            load_balancer = LoadBalancer(
                algorithm=LoadBalancingAlgorithm.WEIGHTED_ROUND_ROBIN
            )
            
            # 添加服务器
            for server in upstream_servers:
                await load_balancer.add_server(server)
            
            # 创建上游服务
            upstream_service = UpstreamService(
                service_type=service_type,
                service_name=service_name,
                instances=upstream_servers,
                load_balancer=load_balancer,
                health_config=self.default_health_config,
                metadata={
                    "created_at": datetime.now().isoformat(),
                    "total_instances": len(upstream_servers)
                }
            )
            
            self.services[service_name] = upstream_service
            
            # 注册到服务发现
            if self.service_discovery:
                for server in upstream_servers:
                    service_info = ServiceInfo(
                        service_id=server.id,
                        service_name=service_name,
                        host=server.host,
                        port=server.port,
                        version="1.0.0",
                        status=ServiceStatus.RUNNING,
                        weight=server.weight,
                        health_check_config=self.default_health_config,
                        metadata={
                            "service_type": service_type.value,
                            "max_connections": server.max_connections
                        }
                    )
                    
                    await self.service_discovery.register_service_with_health_check(
                        service_info, start_health_check=True
                    )
            
            logger.info(f"✅ 创建上游服务: {service_name} (实例数: {len(upstream_servers)})")
            
        except Exception as e:
            logger.error(f"创建上游服务失败 {service_name}: {e}")
            raise
    
    async def add_service_instance(
        self,
        service_name: str,
        host: str,
        port: int,
        weight: int = 1,
        max_connections: int = 1000
    ) -> bool:
        """添加服务实例"""
        try:
            if service_name not in self.services:
                logger.error(f"服务不存在: {service_name}")
                return False
            
            service = self.services[service_name]
            
            # 创建新实例
            instance_id = f"{service_name}-{len(service.instances)+1}"
            new_server = UpstreamServer(
                id=instance_id,
                host=host,
                port=port,
                weight=weight,
                max_connections=max_connections
            )
            
            # 添加到服务
            service.add_instance(new_server)
            
            # 添加到负载均衡器
            if service.load_balancer:
                await service.load_balancer.add_server(new_server)
            
            # 注册到服务发现
            if self.service_discovery:
                service_info = ServiceInfo(
                    service_id=instance_id,
                    service_name=service_name,
                    host=host,
                    port=port,
                    version="1.0.0",
                    status=ServiceStatus.RUNNING,
                    weight=weight,
                    health_check_config=service.health_config,
                    metadata={
                        "service_type": service.service_type.value,
                        "max_connections": max_connections
                    }
                )
                
                await self.service_discovery.register_service_with_health_check(
                    service_info, start_health_check=True
                )
            
            logger.info(f"➕ 添加服务实例: {service_name}@{host}:{port}")
            return True
            
        except Exception as e:
            logger.error(f"添加服务实例失败: {e}")
            return False
    
    async def remove_service_instance(self, service_name: str, instance_id: str) -> bool:
        """移除服务实例"""
        try:
            if service_name not in self.services:
                return False
            
            service = self.services[service_name]
            
            # 从服务移除
            if not service.remove_instance(instance_id):
                return False
            
            # 从负载均衡器移除
            if service.load_balancer:
                await service.load_balancer.remove_server(instance_id)
            
            # 从服务发现注销
            if self.service_discovery:
                await self.service_discovery.registry.unregister_service(instance_id)
            
            logger.info(f"➖ 移除服务实例: {service_name}/{instance_id}")
            return True
            
        except Exception as e:
            logger.error(f"移除服务实例失败: {e}")
            return False
    
    async def route_request(
        self,
        service_name: str,
        request_info: Optional[Dict[str, Any]] = None
    ) -> Optional[UpstreamServer]:
        """路由请求到上游服务"""
        try:
            if service_name not in self.services:
                logger.warning(f"未知的服务: {service_name}")
                return None
            
            service = self.services[service_name]
            
            if not service.is_enabled:
                logger.warning(f"服务已禁用: {service_name}")
                return None
            
            if not service.healthy_instances:
                logger.warning(f"没有健康的服务实例: {service_name}")
                return None
            
            # 使用负载均衡器选择实例
            if service.load_balancer:
                selected = await service.load_balancer.select_server(request_info)
                
                if selected:
                    logger.debug(
                        f"路由请求: {service_name} -> {selected.url} "
                        f"[连接: {selected.current_connections}/{selected.max_connections}]"
                    )
                
                return selected
            else:
                # 备用简单轮询
                if service.instances:
                    return service.instances[0]  # 简单返回第一个
            
            return None
            
        except Exception as e:
            logger.error(f"请求路由失败: {e}")
            return None
    
    async def update_service_health(
        self,
        service_name: str,
        instance_id: str,
        is_healthy: bool,
        health_score: float = None
    ) -> bool:
        """更新服务健康状态"""
        try:
            if service_name not in self.services:
                return False
            
            service = self.services[service_name]
            
            # 查找实例
            instance = next(
                (inst for inst in service.instances if inst.id == instance_id),
                None
            )
            
            if not instance:
                return False
            
            # 更新健康状态
            old_status = instance.is_healthy
            instance.is_healthy = is_healthy
            
            if health_score is not None:
                instance.health_score = health_score
            
            # 更新负载均衡器
            if service.load_balancer:
                await service.load_balancer.update_server_health(
                    instance_id, is_healthy, health_score
                )
            
            # 更新服务发现
            if self.service_discovery:
                status = ServiceStatus.RUNNING if is_healthy else ServiceStatus.FAILED
                await self.service_discovery.registry.update_service_status(
                    instance_id, status
                )
            
            if old_status != is_healthy:
                status_text = "健康" if is_healthy else "不健康"
                logger.info(f"服务实例 {service_name}/{instance_id} 状态变更: {status_text}")
            
            return True
            
        except Exception as e:
            logger.error(f"更新服务健康状态失败: {e}")
            return False
    
    async def get_service_stats(self) -> Dict[str, Any]:
        """获取服务统计信息"""
        stats = {
            "timestamp": datetime.now().isoformat(),
            "total_services": len(self.services),
            "enabled_services": sum(1 for s in self.services.values() if s.is_enabled),
            "total_instances": sum(len(s.instances) for s in self.services.values()),
            "healthy_instances": sum(len(s.healthy_instances) for s in self.services.values()),
            "services": {}
        }
        
        for service_name, service in self.services.items():
            service_stats = {
                "service_type": service.service_type.value,
                "is_enabled": service.is_enabled,
                "total_instances": len(service.instances),
                "healthy_instances": len(service.healthy_instances),
                "total_capacity": service.total_capacity,
                "current_load": round(service.current_load, 3),
                "load_balancer_stats": (
                    await service.load_balancer.get_stats()
                    if service.load_balancer else None
                )
            }
            
            stats["services"][service_name] = service_stats
        
        return stats
    
    async def _monitor_services(self):
        """监控服务状态"""
        while True:
            try:
                await asyncio.sleep(10)  # 每10秒检查一次
                
                # 检查服务健康状态
                for service_name, service in self.services.items():
                    if not service.is_enabled:
                        continue
                    
                    # 统计健康实例数
                    healthy_count = len(service.healthy_instances)
                    total_count = len(service.instances)
                    
                    if healthy_count == 0:
                        logger.warning(f"⚠️ 服务 {service_name} 没有健康实例")
                    elif healthy_count < total_count:
                        logger.warning(
                            f"⚠️ 服务 {service_name} 部分实例不健康 "
                            f"({healthy_count}/{total_count})"
                        )
                    
                    # 检查负载情况
                    if service.current_load > 0.8:
                        logger.warning(
                            f"⚠️ 服务 {service_name} 负载过高: {service.current_load:.1%}"
                        )
                
                # 同步服务发现状态
                if self.service_discovery:
                    discovery_stats = await self.service_discovery.get_discovery_stats()
                    logger.debug(f"服务发现状态: {discovery_stats['total_service_instances']}个实例")
                
            except asyncio.CancelledError:
                logger.info("服务监控任务已取消")
                break
            except Exception as e:
                logger.error(f"服务监控异常: {e}")
    
    async def enable_service(self, service_name: str) -> bool:
        """启用服务"""
        if service_name in self.services:
            self.services[service_name].is_enabled = True
            logger.info(f"✅ 启用服务: {service_name}")
            return True
        return False
    
    async def disable_service(self, service_name: str) -> bool:
        """禁用服务"""
        if service_name in self.services:
            self.services[service_name].is_enabled = False
            logger.warning(f"⛔ 禁用服务: {service_name}")
            return True
        return False
    
    async def get_service_health_summary(self) -> Dict[str, Any]:
        """获取服务健康摘要"""
        summary = {
            "timestamp": datetime.now().isoformat(),
            "overall_health": "healthy",
            "services": {}
        }
        
        unhealthy_services = 0
        
        for service_name, service in self.services.items():
            healthy_count = len(service.healthy_instances)
            total_count = len(service.instances)
            
            service_health = "healthy"
            if healthy_count == 0:
                service_health = "critical"
                unhealthy_services += 1
            elif healthy_count < total_count * 0.5:
                service_health = "degraded"
            
            summary["services"][service_name] = {
                "health": service_health,
                "healthy_instances": healthy_count,
                "total_instances": total_count,
                "load": round(service.current_load, 3),
                "is_enabled": service.is_enabled
            }
        
        # 总体健康状态
        if unhealthy_services > 0:
            summary["overall_health"] = "degraded"
        if unhealthy_services > len(self.services) * 0.5:
            summary["overall_health"] = "critical"
        
        summary["unhealthy_services"] = unhealthy_services
        
        return summary


# 全局上游服务管理器
upstream_manager: Optional[UpstreamManager] = None


async def get_upstream_manager() -> UpstreamManager:
    """获取上游服务管理器"""
    global upstream_manager
    if upstream_manager is None:
        upstream_manager = UpstreamManager()
        await upstream_manager.initialize()
        logger.info("初始化上游服务管理器")
    return upstream_manager


async def init_upstream_manager():
    """初始化上游服务管理组件"""
    global upstream_manager
    upstream_manager = UpstreamManager()
    await upstream_manager.initialize()
    logger.info("✅ 上游服务管理组件初始化完成")


async def cleanup_upstream_manager():
    """清理上游服务管理组件"""
    global upstream_manager
    if upstream_manager:
        await upstream_manager.cleanup()
        upstream_manager = None
        logger.info("上游服务管理组件已清理")