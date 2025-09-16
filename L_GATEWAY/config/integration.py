#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: integration.py
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-29
Modified: 2025-08-29
Version: 1.0.0

Description:
    Gateway Layer与其他层级的集成配置和服务发现
    
    核心功能:
    - Service Layer服务发现和路由
    - Storage Layer连接配置
    - Adapter Layer集成配置
    - 服务健康检查和故障转移
"""

import os
import asyncio
from typing import Dict, Any, Optional, List
from pydantic import BaseSettings, Field
import redis.asyncio as aioredis
import logging

logger = logging.getLogger(__name__)


class ServiceLayerConfig(BaseSettings):
    """Service Layer集成配置"""
    host: str = Field(default="localhost", env="SERVICE_LAYER_HOST")
    port: int = Field(default=8001, env="SERVICE_LAYER_PORT")
    timeout: int = Field(default=30, env="SERVICE_LAYER_TIMEOUT")
    retry_attempts: int = Field(default=3, env="SERVICE_LAYER_RETRY")
    
    # 具体服务端点配置
    auth_service_port: int = Field(default=8002, env="AUTH_SERVICE_PORT")
    user_service_port: int = Field(default=8003, env="USER_SERVICE_PORT")
    strategy_service_port: int = Field(default=8004, env="STRATEGY_SERVICE_PORT")
    trading_service_port: int = Field(default=8005, env="TRADING_SERVICE_PORT")
    market_data_service_port: int = Field(default=8006, env="MARKET_DATA_SERVICE_PORT")
    portfolio_service_port: int = Field(default=8007, env="PORTFOLIO_SERVICE_PORT")
    risk_service_port: int = Field(default=8008, env="RISK_SERVICE_PORT")
    
    class Config:
        env_prefix = "SERVICE_LAYER_"


class StorageLayerConfig(BaseSettings):
    """Storage Layer集成配置"""
    redis_url: str = Field(default="redis://localhost:6379/0", env="REDIS_URL")
    mysql_url: str = Field(
        default="mysql://root:860721@localhost:3306/lianghua_mysql",
        env="MYSQL_URL"
    )
    clickhouse_url: str = Field(
        default="http://localhost:8123",
        env="CLICKHOUSE_URL"
    )
    minio_endpoint: str = Field(default="localhost:9000", env="MINIO_ENDPOINT")
    minio_access_key: str = Field(default="lianghua_minio", env="MINIO_ACCESS_KEY")
    minio_secret_key: str = Field(default="liuyan860721", env="MINIO_SECRET_KEY")
    
    class Config:
        env_prefix = "STORAGE_LAYER_"


class AdapterLayerConfig(BaseSettings):
    """Adapter Layer集成配置"""
    host: str = Field(default="localhost", env="ADAPTER_LAYER_HOST")
    port: int = Field(default=8009, env="ADAPTER_LAYER_PORT")
    
    # 数据适配器端点
    tushare_adapter_port: int = Field(default=8010, env="TUSHARE_ADAPTER_PORT")
    akshare_adapter_port: int = Field(default=8011, env="AKSHARE_ADAPTER_PORT")
    qmt_adapter_port: int = Field(default=8012, env="QMT_ADAPTER_PORT")
    
    # 策略适配器端点
    czsc_adapter_port: int = Field(default=8013, env="CZSC_ADAPTER_PORT")
    finrl_adapter_port: int = Field(default=8014, env="FINRL_ADAPTER_PORT")
    vnpy_adapter_port: int = Field(default=8015, env="VNPY_ADAPTER_PORT")
    
    class Config:
        env_prefix = "ADAPTER_LAYER_"


class GatewayIntegrationConfig:
    """Gateway Layer集成配置管理器"""
    
    def __init__(self):
        self.service_layer = ServiceLayerConfig()
        self.storage_layer = StorageLayerConfig()
        self.adapter_layer = AdapterLayerConfig()
        
        # Redis连接（用于服务发现）
        self.redis_client: Optional[aioredis.Redis] = None
        
        # 服务发现缓存
        self.service_registry: Dict[str, Dict[str, Any]] = {}
        
    async def initialize(self):
        """初始化集成配置"""
        try:
            # 初始化Redis连接
            self.redis_client = await aioredis.from_url(
                self.storage_layer.redis_url,
                decode_responses=True
            )
            await self.redis_client.ping()
            
            # 初始化服务发现
            await self._setup_service_discovery()
            
            logger.info("✅ Gateway集成配置初始化完成")
            
        except Exception as e:
            logger.error(f"Gateway集成配置初始化失败: {e}")
            raise
    
    async def _setup_service_discovery(self):
        """设置服务发现"""
        # 注册Service Layer服务
        service_endpoints = {
            "auth_service": f"http://{self.service_layer.host}:{self.service_layer.auth_service_port}",
            "user_service": f"http://{self.service_layer.host}:{self.service_layer.user_service_port}",
            "strategy_service": f"http://{self.service_layer.host}:{self.service_layer.strategy_service_port}",
            "trading_service": f"http://{self.service_layer.host}:{self.service_layer.trading_service_port}",
            "market_data_service": f"http://{self.service_layer.host}:{self.service_layer.market_data_service_port}",
            "portfolio_service": f"http://{self.service_layer.host}:{self.service_layer.portfolio_service_port}",
            "risk_service": f"http://{self.service_layer.host}:{self.service_layer.risk_service_port}",
        }
        
        # 注册Adapter Layer服务
        adapter_endpoints = {
            "tushare_adapter": f"http://{self.adapter_layer.host}:{self.adapter_layer.tushare_adapter_port}",
            "akshare_adapter": f"http://{self.adapter_layer.host}:{self.adapter_layer.akshare_adapter_port}",
            "qmt_adapter": f"http://{self.adapter_layer.host}:{self.adapter_layer.qmt_adapter_port}",
            "czsc_adapter": f"http://{self.adapter_layer.host}:{self.adapter_layer.czsc_adapter_port}",
            "finrl_adapter": f"http://{self.adapter_layer.host}:{self.adapter_layer.finrl_adapter_port}",
            "vnpy_adapter": f"http://{self.adapter_layer.host}:{self.adapter_layer.vnpy_adapter_port}",
        }
        
        # 合并所有服务端点
        all_endpoints = {**service_endpoints, **adapter_endpoints}
        
        # 将服务端点注册到Redis
        if self.redis_client:
            for service_name, endpoint in all_endpoints.items():
                await self.redis_client.hset(
                    "gateway:service_registry",
                    service_name,
                    endpoint
                )
                
                # 设置服务状态为健康
                await self.redis_client.hset(
                    "gateway:service_health",
                    service_name,
                    "healthy"
                )
        
        # 更新本地缓存
        for service_name, endpoint in all_endpoints.items():
            self.service_registry[service_name] = {
                "endpoint": endpoint,
                "status": "healthy",
                "last_check": 0
            }
        
        logger.info(f"注册了 {len(all_endpoints)} 个服务端点到服务发现")
    
    def get_service_endpoint(self, service_name: str) -> Optional[str]:
        """获取服务端点"""
        service_info = self.service_registry.get(service_name)
        if service_info and service_info["status"] == "healthy":
            return service_info["endpoint"]
        return None
    
    async def health_check_service(self, service_name: str) -> bool:
        """健康检查指定服务"""
        endpoint = self.get_service_endpoint(service_name)
        if not endpoint:
            return False
        
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{endpoint}/health",
                    timeout=aiohttp.ClientTimeout(total=5.0)
                ) as response:
                    is_healthy = response.status == 200
                    
                    # 更新服务状态
                    self.service_registry[service_name]["status"] = "healthy" if is_healthy else "unhealthy"
                    
                    if self.redis_client:
                        await self.redis_client.hset(
                            "gateway:service_health",
                            service_name,
                            "healthy" if is_healthy else "unhealthy"
                        )
                    
                    return is_healthy
        except Exception as e:
            logger.warning(f"服务 {service_name} 健康检查失败: {e}")
            
            # 标记服务为不健康
            self.service_registry[service_name]["status"] = "unhealthy"
            
            if self.redis_client:
                await self.redis_client.hset(
                    "gateway:service_health",
                    service_name,
                    "unhealthy"
                )
            
            return False
    
    async def start_health_monitor(self):
        """启动健康监控任务"""
        async def health_monitor_task():
            while True:
                try:
                    # 检查所有注册的服务
                    for service_name in self.service_registry.keys():
                        await self.health_check_service(service_name)
                    
                    # 等待下一次检查
                    await asyncio.sleep(30)  # 30秒检查一次
                    
                except Exception as e:
                    logger.error(f"健康监控任务异常: {e}")
                    await asyncio.sleep(10)
        
        # 启动后台任务
        asyncio.create_task(health_monitor_task())
        logger.info("✅ 服务健康监控已启动")
    
    async def close(self):
        """关闭集成配置"""
        if self.redis_client:
            await self.redis_client.close()
        logger.info("Gateway集成配置已关闭")


# 全局集成配置实例
_integration_config: Optional[GatewayIntegrationConfig] = None


async def get_integration_config() -> GatewayIntegrationConfig:
    """获取全局集成配置"""
    global _integration_config
    if _integration_config is None:
        _integration_config = GatewayIntegrationConfig()
        await _integration_config.initialize()
        await _integration_config.start_health_monitor()
    return _integration_config


async def get_service_endpoint(service_name: str) -> Optional[str]:
    """便捷函数：获取服务端点"""
    config = await get_integration_config()
    return config.get_service_endpoint(service_name)


# 服务集成辅助函数
async def call_service_layer(service_name: str, endpoint: str, method: str = "GET", **kwargs) -> Any:
    """调用Service Layer服务的通用函数"""
    try:
        integration_config = await get_integration_config()
        service_endpoint = integration_config.get_service_endpoint(service_name)
        
        if not service_endpoint:
            raise Exception(f"Service {service_name} not available")
        
        import aiohttp
        async with aiohttp.ClientSession() as session:
            url = f"{service_endpoint}{endpoint}"
            
            if method.upper() == "GET":
                async with session.get(url, **kwargs) as response:
                    return await response.json()
            elif method.upper() == "POST":
                async with session.post(url, **kwargs) as response:
                    return await response.json()
            elif method.upper() == "PUT":
                async with session.put(url, **kwargs) as response:
                    return await response.json()
            elif method.upper() == "DELETE":
                async with session.delete(url, **kwargs) as response:
                    return await response.json()
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
                
    except Exception as e:
        logger.error(f"调用 {service_name} 服务失败: {e}")
        raise