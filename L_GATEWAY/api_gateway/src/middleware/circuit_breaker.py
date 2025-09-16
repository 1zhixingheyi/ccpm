#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: circuit_breaker.py
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    熔断中间件实现，提供服务故障保护和自动恢复。
    
    核心功能:
    - 三状态熔断器（关闭、打开、半开）
    - 基于失败率的熔断策略
    - 自动恢复机制
    - 降级服务支持
    
Architecture:
    基于Redis实现分布式熔断状态管理
    
Dependencies:
    - redis: 熔断状态存储
    - asyncio: 异步超时控制
    
Performance:
    - 熔断检查: <1ms
    - 状态切换: <5ms
"""

import asyncio
import time
import json
from enum import Enum
from typing import Dict, Any, Optional, Callable, Union
from fastapi import Request, Response, HTTPException, status
from fastapi.responses import JSONResponse
import redis.asyncio as redis
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class CircuitState(str, Enum):
    """熔断器状态枚举"""
    CLOSED = "closed"        # 关闭状态：正常工作
    OPEN = "open"           # 开启状态：熔断保护
    HALF_OPEN = "half_open" # 半开状态：尝试恢复


class CircuitBreakerConfig(BaseModel):
    """熔断器配置模型"""
    failure_threshold: int = Field(5, description="失败阈值")
    recovery_timeout: int = Field(60, description="恢复超时时间（秒）")
    request_timeout: int = Field(30, description="请求超时时间（秒）")
    success_threshold: int = Field(3, description="恢复成功阈值")
    window_size: int = Field(60, description="统计窗口大小（秒）")


class CircuitBreaker:
    """熔断器核心实现"""
    
    def __init__(
        self, 
        service_name: str,
        config: CircuitBreakerConfig,
        redis_client: redis.Redis
    ):
        self.service_name = service_name
        self.config = config
        self.redis = redis_client
        
        # Redis键名
        self.state_key = f"circuit_breaker:state:{service_name}"
        self.stats_key = f"circuit_breaker:stats:{service_name}"
        self.failures_key = f"circuit_breaker:failures:{service_name}"
        
    async def get_state(self) -> CircuitState:
        """获取熔断器状态"""
        try:
            state_data = await self.redis.hget(self.state_key, "state")
            if state_data:
                return CircuitState(state_data.decode())
            return CircuitState.CLOSED
        except Exception as e:
            logger.warning(f"获取熔断器状态失败: {e}")
            return CircuitState.CLOSED
    
    async def set_state(self, state: CircuitState):
        """设置熔断器状态"""
        try:
            await self.redis.hset(
                self.state_key,
                mapping={
                    "state": state.value,
                    "timestamp": time.time()
                }
            )
            await self.redis.expire(self.state_key, 3600)  # 1小时过期
        except Exception as e:
            logger.error(f"设置熔断器状态失败: {e}")
    
    async def record_success(self):
        """记录成功请求"""
        try:
            current_time = time.time()
            
            # 记录成功统计
            await self.redis.hincrby(self.stats_key, "success_count", 1)
            await self.redis.hset(self.stats_key, "last_success", current_time)
            await self.redis.expire(self.stats_key, 3600)
            
            # 检查是否需要状态转换
            current_state = await self.get_state()
            if current_state == CircuitState.HALF_OPEN:
                # 半开状态下的成功，检查是否达到恢复阈值
                success_count = await self.redis.hget(self.stats_key, "half_open_success")
                success_count = int(success_count) if success_count else 0
                success_count += 1
                
                await self.redis.hset(self.stats_key, "half_open_success", success_count)
                
                if success_count >= self.config.success_threshold:
                    await self.set_state(CircuitState.CLOSED)
                    await self.redis.hset(self.stats_key, "half_open_success", 0)
                    logger.info(f"熔断器恢复正常: {self.service_name}")
            
        except Exception as e:
            logger.error(f"记录成功请求失败: {e}")
    
    async def record_failure(self, error: Exception):
        """记录失败请求"""
        try:
            current_time = time.time()
            
            # 记录失败统计
            await self.redis.hincrby(self.stats_key, "failure_count", 1)
            await self.redis.hset(self.stats_key, "last_failure", current_time)
            await self.redis.expire(self.stats_key, 3600)
            
            # 在时间窗口内记录失败
            await self.redis.zadd(
                self.failures_key,
                {f"{current_time}_{id(error)}": current_time}
            )
            await self.redis.expire(self.failures_key, self.config.window_size)
            
            # 检查是否需要熔断
            current_state = await self.get_state()
            if current_state == CircuitState.CLOSED:
                failure_count = await self._get_recent_failures()
                if failure_count >= self.config.failure_threshold:
                    await self.set_state(CircuitState.OPEN)
                    logger.warning(f"服务熔断触发: {self.service_name}, 失败次数: {failure_count}")
            
        except Exception as e:
            logger.error(f"记录失败请求失败: {e}")
    
    async def _get_recent_failures(self) -> int:
        """获取最近窗口内的失败次数"""
        try:
            current_time = time.time()
            window_start = current_time - self.config.window_size
            
            # 清理过期记录
            await self.redis.zremrangebyscore(self.failures_key, 0, window_start)
            
            # 统计当前窗口内的失败次数
            return await self.redis.zcard(self.failures_key)
        except Exception as e:
            logger.error(f"获取失败统计失败: {e}")
            return 0
    
    async def can_execute(self) -> bool:
        """检查是否可以执行请求"""
        try:
            current_state = await self.get_state()
            
            if current_state == CircuitState.CLOSED:
                return True
            elif current_state == CircuitState.OPEN:
                # 检查是否可以转为半开状态
                state_data = await self.redis.hget(self.state_key, "timestamp")
                if state_data:
                    state_timestamp = float(state_data)
                    if time.time() - state_timestamp > self.config.recovery_timeout:
                        await self.set_state(CircuitState.HALF_OPEN)
                        await self.redis.hset(self.stats_key, "half_open_success", 0)
                        logger.info(f"熔断器进入半开状态: {self.service_name}")
                        return True
                
                return False
            elif current_state == CircuitState.HALF_OPEN:
                return True
            
            return False
        except Exception as e:
            logger.error(f"熔断器状态检查失败: {e}")
            return True  # 异常时允许执行
    
    async def execute(self, func: Callable, *args, **kwargs) -> Any:
        """执行函数调用，带熔断保护"""
        
        # 检查是否可以执行
        if not await self.can_execute():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"服务 {self.service_name} 当前不可用（熔断保护）"
            )
        
        try:
            # 带超时的函数调用
            result = await asyncio.wait_for(
                func(*args, **kwargs),
                timeout=self.config.request_timeout
            )
            
            # 记录成功
            await self.record_success()
            return result
            
        except asyncio.TimeoutError:
            timeout_error = HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail=f"服务 {self.service_name} 请求超时"
            )
            await self.record_failure(timeout_error)
            raise timeout_error
            
        except Exception as e:
            await self.record_failure(e)
            raise


class CircuitBreakerMiddleware:
    """熔断器中间件"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379/2"):
        self.redis_url = redis_url
        self.redis_client: Optional[redis.Redis] = None
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        
    async def initialize(self):
        """初始化熔断器组件"""
        try:
            self.redis_client = redis.from_url(self.redis_url)
            await self.redis_client.ping()
            
            # 创建各服务的熔断器
            services = [
                "market_data_service",
                "trading_service", 
                "strategy_service",
                "portfolio_service",
                "risk_service"
            ]
            
            for service in services:
                config = CircuitBreakerConfig()
                self.circuit_breakers[service] = CircuitBreaker(
                    service_name=service,
                    config=config,
                    redis_client=self.redis_client
                )
            
            logger.info("✅ 熔断器组件初始化完成")
        except Exception as e:
            logger.error(f"熔断器初始化失败: {e}")
            raise
    
    async def cleanup(self):
        """清理资源"""
        if self.redis_client:
            await self.redis_client.close()
    
    async def __call__(self, request: Request, call_next):
        """中间件处理函数"""
        try:
            # 根据请求路径确定服务名称
            service_name = self._get_service_name(request.url.path)
            
            if service_name and service_name in self.circuit_breakers:
                circuit_breaker = self.circuit_breakers[service_name]
                
                # 使用熔断器执行请求
                async def execute_request():
                    return await call_next(request)
                
                return await circuit_breaker.execute(execute_request)
            else:
                # 非服务API直接执行
                return await call_next(request)
                
        except HTTPException as e:
            # HTTP异常直接抛出
            raise
        except Exception as e:
            logger.error(f"熔断中间件处理异常: {e}")
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={
                    "error": {
                        "type": "ServiceUnavailable",
                        "message": "服务暂时不可用，请稍后重试",
                        "timestamp": datetime.now().isoformat()
                    }
                }
            )
    
    def _get_service_name(self, path: str) -> Optional[str]:
        """根据路径获取服务名称"""
        path_service_mapping = {
            "/api/v1/market": "market_data_service",
            "/api/v1/trading": "trading_service",
            "/api/v1/strategy": "strategy_service", 
            "/api/v1/portfolio": "portfolio_service"
        }
        
        for prefix, service in path_service_mapping.items():
            if path.startswith(prefix):
                return service
        
        return None
    
    async def get_circuit_status(self) -> Dict[str, Any]:
        """获取所有熔断器状态"""
        status_info = {}
        
        for service_name, circuit_breaker in self.circuit_breakers.items():
            try:
                state = await circuit_breaker.get_state()
                
                # 获取统计信息
                stats = await self.redis_client.hgetall(circuit_breaker.stats_key)
                stats_decoded = {k.decode(): v.decode() for k, v in stats.items()} if stats else {}
                
                status_info[service_name] = {
                    "state": state.value,
                    "stats": stats_decoded,
                    "healthy": state == CircuitState.CLOSED
                }
                
            except Exception as e:
                logger.error(f"获取熔断器状态失败 {service_name}: {e}")
                status_info[service_name] = {
                    "state": "unknown",
                    "error": str(e),
                    "healthy": False
                }
        
        return status_info
    
    async def force_reset_circuit(self, service_name: str) -> bool:
        """强制重置熔断器（管理员操作）"""
        try:
            if service_name in self.circuit_breakers:
                circuit_breaker = self.circuit_breakers[service_name]
                await circuit_breaker.set_state(CircuitState.CLOSED)
                
                # 清理失败统计
                await self.redis_client.delete(circuit_breaker.failures_key)
                await self.redis_client.hset(circuit_breaker.stats_key, "failure_count", 0)
                
                logger.info(f"熔断器强制重置: {service_name}")
                return True
            
            return False
        except Exception as e:
            logger.error(f"强制重置熔断器失败: {e}")
            return False


class AdvancedCircuitBreaker(CircuitBreaker):
    """高级熔断器，支持更多特性"""
    
    def __init__(self, service_name: str, config: CircuitBreakerConfig, redis_client: redis.Redis):
        super().__init__(service_name, config, redis_client)
        self.degraded_response_key = f"circuit_breaker:degraded:{service_name}"
    
    async def execute_with_fallback(
        self, 
        func: Callable,
        fallback_func: Optional[Callable] = None,
        *args, 
        **kwargs
    ) -> Any:
        """执行函数调用，支持降级处理"""
        
        try:
            return await self.execute(func, *args, **kwargs)
        except HTTPException as e:
            if e.status_code == status.HTTP_503_SERVICE_UNAVAILABLE and fallback_func:
                logger.info(f"服务 {self.service_name} 熔断，执行降级逻辑")
                try:
                    return await fallback_func(*args, **kwargs)
                except Exception as fallback_error:
                    logger.error(f"降级逻辑执行失败: {fallback_error}")
                    raise e
            else:
                raise
    
    async def set_degraded_response(self, response_data: Dict[str, Any]):
        """设置降级响应数据"""
        try:
            await self.redis.set(
                self.degraded_response_key,
                json.dumps(response_data),
                ex=3600  # 1小时过期
            )
        except Exception as e:
            logger.error(f"设置降级响应失败: {e}")
    
    async def get_degraded_response(self) -> Optional[Dict[str, Any]]:
        """获取降级响应数据"""
        try:
            data = await self.redis.get(self.degraded_response_key)
            if data:
                return json.loads(data.decode())
            return None
        except Exception as e:
            logger.error(f"获取降级响应失败: {e}")
            return None


class SmartCircuitBreakerMiddleware(CircuitBreakerMiddleware):
    """智能熔断中间件，支持降级策略"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379/2"):
        super().__init__(redis_url)
        self.fallback_responses = self._init_fallback_responses()
    
    def _init_fallback_responses(self) -> Dict[str, Dict[str, Any]]:
        """初始化降级响应"""
        return {
            "market_data_service": {
                "type": "cached_data",
                "message": "使用缓存数据",
                "data_source": "local_cache"
            },
            "trading_service": {
                "type": "read_only_mode", 
                "message": "交易服务维护中，仅支持查询",
                "allowed_operations": ["query", "view"]
            },
            "strategy_service": {
                "type": "basic_strategy",
                "message": "使用基础策略模式",
                "available_strategies": ["simple_ma", "basic_momentum"]
            }
        }
    
    async def __call__(self, request: Request, call_next):
        """智能熔断处理"""
        try:
            service_name = self._get_service_name(request.url.path)
            
            if service_name and service_name in self.circuit_breakers:
                circuit_breaker = self.circuit_breakers[service_name]
                
                # 检查熔断状态
                if not await circuit_breaker.can_execute():
                    # 返回降级响应
                    fallback_response = self.fallback_responses.get(service_name, {})
                    return JSONResponse(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        content={
                            "error": {
                                "type": "CircuitBreakerOpen",
                                "message": f"服务 {service_name} 当前不可用",
                                "circuit_state": "open",
                                "fallback": fallback_response,
                                "retry_after": self.circuit_breakers[service_name].config.recovery_timeout,
                                "timestamp": datetime.now().isoformat()
                            }
                        },
                        headers={"Retry-After": str(self.circuit_breakers[service_name].config.recovery_timeout)}
                    )
                
                # 执行请求并处理结果
                try:
                    start_time = time.time()
                    response = await asyncio.wait_for(
                        call_next(request),
                        timeout=circuit_breaker.config.request_timeout
                    )
                    
                    # 检查响应状态
                    if 200 <= response.status_code < 400:
                        await circuit_breaker.record_success()
                    elif response.status_code >= 500:
                        await circuit_breaker.record_failure(
                            Exception(f"HTTP {response.status_code}")
                        )
                    
                    # 添加熔断器信息到响应头
                    response.headers["X-Circuit-Breaker"] = (await circuit_breaker.get_state()).value
                    response.headers["X-Service-Name"] = service_name
                    
                    return response
                    
                except asyncio.TimeoutError:
                    await circuit_breaker.record_failure(
                        Exception("Request timeout")
                    )
                    raise HTTPException(
                        status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                        detail=f"服务 {service_name} 请求超时"
                    )
            
            else:
                # 非服务API直接执行
                return await call_next(request)
                
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"智能熔断中间件异常: {e}")
            return await call_next(request)


# 全局熔断器管理器
circuit_breaker_middleware: Optional[SmartCircuitBreakerMiddleware] = None


async def get_circuit_breaker() -> SmartCircuitBreakerMiddleware:
    """获取全局熔断器中间件"""
    global circuit_breaker_middleware
    if circuit_breaker_middleware is None:
        circuit_breaker_middleware = SmartCircuitBreakerMiddleware()
        await circuit_breaker_middleware.initialize()
    return circuit_breaker_middleware


async def init_circuit_breaker():
    """初始化熔断器组件"""
    global circuit_breaker_middleware
    circuit_breaker_middleware = SmartCircuitBreakerMiddleware()
    await circuit_breaker_middleware.initialize()


async def cleanup_circuit_breaker():
    """清理熔断器组件"""
    global circuit_breaker_middleware
    if circuit_breaker_middleware:
        await circuit_breaker_middleware.cleanup()
        circuit_breaker_middleware = None


# 熔断器监控API支持
class CircuitBreakerMonitor:
    """熔断器监控器"""
    
    def __init__(self, middleware: CircuitBreakerMiddleware):
        self.middleware = middleware
    
    async def get_all_status(self) -> Dict[str, Any]:
        """获取所有熔断器状态"""
        return await self.middleware.get_circuit_status()
    
    async def get_service_metrics(self, service_name: str) -> Dict[str, Any]:
        """获取特定服务的熔断指标"""
        try:
            if service_name in self.middleware.circuit_breakers:
                circuit_breaker = self.middleware.circuit_breakers[service_name]
                
                # 获取详细统计
                stats = await self.middleware.redis_client.hgetall(circuit_breaker.stats_key)
                stats_decoded = {k.decode(): v.decode() for k, v in stats.items()} if stats else {}
                
                # 获取近期失败次数
                recent_failures = await circuit_breaker._get_recent_failures()
                
                return {
                    "service_name": service_name,
                    "current_state": (await circuit_breaker.get_state()).value,
                    "recent_failures": recent_failures,
                    "stats": stats_decoded,
                    "config": circuit_breaker.config.dict(),
                    "timestamp": datetime.now().isoformat()
                }
            else:
                return {"error": f"服务 {service_name} 不存在"}
                
        except Exception as e:
            logger.error(f"获取服务指标失败: {e}")
            return {"error": str(e)}
    
    async def reset_circuit_breaker(self, service_name: str) -> bool:
        """重置熔断器"""
        return await self.middleware.force_reset_circuit(service_name)