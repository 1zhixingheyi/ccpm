"""
熔断器装饰器模块

提供熔断器模式的装饰器实现，防止级联故障
"""

import functools
import time
from enum import Enum
from typing import Any, Optional, Callable, Dict
from dataclasses import dataclass


class CircuitBreakerState(Enum):
    """熔断器状态枚举"""
    CLOSED = "closed"      # 正常状态
    OPEN = "open"          # 熔断状态
    HALF_OPEN = "half_open"  # 半开状态


@dataclass
class CircuitBreakerConfig:
    """熔断器配置"""
    failure_threshold: int = 5      # 失败阈值
    recovery_timeout: int = 60      # 恢复超时时间(秒)
    expected_exception: type = Exception  # 预期异常类型


class CircuitBreaker:
    """熔断器实现"""
    
    def __init__(self, config: CircuitBreakerConfig):
        self.config = config
        self.state = CircuitBreakerState.CLOSED
        self.failure_count = 0
        self.last_failure_time = 0
    
    def can_execute(self) -> bool:
        """检查是否可以执行"""
        if self.state == CircuitBreakerState.CLOSED:
            return True
        elif self.state == CircuitBreakerState.OPEN:
            if time.time() - self.last_failure_time >= self.config.recovery_timeout:
                self.state = CircuitBreakerState.HALF_OPEN
                return True
            return False
        else:  # HALF_OPEN
            return True
    
    def on_success(self):
        """成功回调"""
        self.failure_count = 0
        self.state = CircuitBreakerState.CLOSED
    
    def on_failure(self):
        """失败回调"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.config.failure_threshold:
            self.state = CircuitBreakerState.OPEN


def circuit_breaker(config: Optional[CircuitBreakerConfig] = None):
    """
    熔断器装饰器
    
    Args:
        config: 熔断器配置，默认使用基础配置
    """
    if config is None:
        config = CircuitBreakerConfig()
    
    # 全局熔断器实例
    cb = CircuitBreaker(config)
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            if not cb.can_execute():
                raise Exception("Circuit breaker is open")
            
            try:
                result = await func(*args, **kwargs)
                cb.on_success()
                return result
            except config.expected_exception as e:
                cb.on_failure()
                raise e
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            if not cb.can_execute():
                raise Exception("Circuit breaker is open")
            
            try:
                result = func(*args, **kwargs)
                cb.on_success()
                return result
            except config.expected_exception as e:
                cb.on_failure()
                raise e
                
        # 检测函数是否为异步
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    
    return decorator


def fallback(fallback_func: Callable):
    """
    降级处理装饰器
    
    Args:
        fallback_func: 降级处理函数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception:
                if asyncio.iscoroutinefunction(fallback_func):
                    return await fallback_func(*args, **kwargs)
                else:
                    return fallback_func(*args, **kwargs)
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception:
                return fallback_func(*args, **kwargs)
                
        # 检测函数是否为异步
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    
    return decorator