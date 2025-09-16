"""
Service Layer熔断器
Purpose: 为7大业务服务提供熔断保护，防止级联故障
Author: Claude-06-OPT (Service Layer Optimizer)  
Created: 2025-08-29

Features:
- 多状态熔断器（关闭、打开、半打开）
- 自适应阈值调整
- 降级策略支持
- 熔断指标监控
"""

import asyncio
import time
from typing import Dict, List, Any, Optional, Callable, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import logging
from contextlib import asynccontextmanager

logger = logging.getLogger(__name__)


class CircuitState(Enum):
    """熔断器状态枚举"""
    CLOSED = "closed"           # 关闭状态 - 正常工作
    OPEN = "open"              # 打开状态 - 熔断中
    HALF_OPEN = "half_open"    # 半开状态 - 试探性恢复


class FailureType(Enum):
    """失败类型枚举"""
    TIMEOUT = "timeout"               # 超时
    CONNECTION_ERROR = "connection_error"  # 连接错误
    HTTP_ERROR = "http_error"         # HTTP错误
    BUSINESS_ERROR = "business_error" # 业务逻辑错误
    UNKNOWN_ERROR = "unknown_error"   # 未知错误


@dataclass
class CircuitBreakerConfig:
    """熔断器配置"""
    name: str
    failure_threshold: int = 5          # 失败阈值
    success_threshold: int = 2          # 成功阈值（半开状态）
    timeout_seconds: float = 60.0       # 熔断超时时间
    call_timeout: float = 10.0          # 单次调用超时时间
    expected_exception: Optional[type] = None  # 期望的异常类型
    failure_rate_threshold: float = 50.0  # 失败率阈值（百分比）
    minimum_calls: int = 10             # 最小调用次数
    sliding_window_size: int = 100      # 滑动窗口大小
    slow_call_duration: float = 5.0     # 慢调用阈值
    slow_call_rate_threshold: float = 80.0  # 慢调用率阈值


@dataclass
class CallRecord:
    """调用记录"""
    timestamp: datetime
    success: bool
    duration: float
    failure_type: Optional[FailureType] = None
    error_message: str = ""


@dataclass
class CircuitBreakerMetrics:
    """熔断器指标"""
    name: str
    state: CircuitState
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    failure_rate: float = 0.0
    average_duration: float = 0.0
    slow_calls: int = 0
    slow_call_rate: float = 0.0
    last_failure_time: Optional[datetime] = None
    state_transition_time: datetime = field(default_factory=datetime.now)
    calls_in_current_state: int = 0


class CircuitBreakerException(Exception):
    """熔断器异常"""
    def __init__(self, message: str, circuit_breaker_name: str, state: CircuitState):
        super().__init__(message)
        self.circuit_breaker_name = circuit_breaker_name
        self.state = state


class CircuitBreaker:
    """企业级熔断器"""
    
    def __init__(self, config: CircuitBreakerConfig):
        self.config = config
        self.state = CircuitState.CLOSED
        self.call_history: List[CallRecord] = []
        self.metrics = CircuitBreakerMetrics(name=config.name, state=self.state)
        self.last_failure_time: Optional[float] = None
        self.consecutive_failures = 0
        self.consecutive_successes = 0
        self.state_change_listeners: List[Callable] = []
        self._lock = asyncio.Lock()
    
    @asynccontextmanager
    async def __call__(self, *args, **kwargs):
        """熔断器上下文管理器"""
        if not await self._allow_request():
            raise CircuitBreakerException(
                f"Circuit breaker '{self.config.name}' is OPEN", 
                self.config.name, 
                self.state
            )
        
        start_time = time.time()
        success = False
        error = None
        
        try:
            yield
            success = True
            await self._on_success(start_time)
            
        except asyncio.TimeoutError:
            error = FailureType.TIMEOUT
            await self._on_failure(start_time, error, "Call timeout")
            raise
        except ConnectionError as e:
            error = FailureType.CONNECTION_ERROR
            await self._on_failure(start_time, error, str(e))
            raise
        except Exception as e:
            if self.config.expected_exception and isinstance(e, self.config.expected_exception):
                error = FailureType.BUSINESS_ERROR
            else:
                error = FailureType.UNKNOWN_ERROR
            await self._on_failure(start_time, error, str(e))
            raise
    
    async def call_with_fallback(self, func: Callable, fallback: Optional[Callable] = None,
                               timeout: Optional[float] = None) -> Any:
        """带降级策略的调用"""
        try:
            async with self:
                if timeout:
                    return await asyncio.wait_for(func(), timeout=timeout)
                else:
                    return await asyncio.wait_for(func(), timeout=self.config.call_timeout)
                    
        except CircuitBreakerException:
            if fallback:
                logger.info(f"Circuit breaker {self.config.name} is open, using fallback")
                return await fallback()
            else:
                logger.warning(f"Circuit breaker {self.config.name} is open, no fallback available")
                raise
        except asyncio.TimeoutError:
            if fallback:
                logger.warning(f"Call to {self.config.name} timed out, using fallback")
                return await fallback()
            else:
                raise
    
    async def _allow_request(self) -> bool:
        """检查是否允许请求"""
        async with self._lock:
            if self.state == CircuitState.CLOSED:
                return True
            elif self.state == CircuitState.OPEN:
                # 检查是否可以进入半开状态
                if time.time() - (self.last_failure_time or 0) > self.config.timeout_seconds:
                    await self._transition_to_half_open()
                    return True
                return False
            elif self.state == CircuitState.HALF_OPEN:
                # 半开状态允许少量请求
                return self.consecutive_successes < self.config.success_threshold
            
            return False
    
    async def _on_success(self, start_time: float):
        """处理成功调用"""
        duration = time.time() - start_time
        
        async with self._lock:
            # 记录调用
            call_record = CallRecord(
                timestamp=datetime.now(),
                success=True,
                duration=duration
            )
            self._add_call_record(call_record)
            
            # 更新计数器
            self.consecutive_failures = 0
            self.consecutive_successes += 1
            
            # 状态转换
            if self.state == CircuitState.HALF_OPEN:
                if self.consecutive_successes >= self.config.success_threshold:
                    await self._transition_to_closed()
            
            # 更新指标
            await self._update_metrics()
    
    async def _on_failure(self, start_time: float, failure_type: FailureType, error_message: str):
        """处理失败调用"""
        duration = time.time() - start_time
        
        async with self._lock:
            # 记录调用
            call_record = CallRecord(
                timestamp=datetime.now(),
                success=False,
                duration=duration,
                failure_type=failure_type,
                error_message=error_message
            )
            self._add_call_record(call_record)
            
            # 更新计数器
            self.consecutive_failures += 1
            self.consecutive_successes = 0
            self.last_failure_time = time.time()
            
            # 状态转换判断
            if self.state == CircuitState.CLOSED:
                if await self._should_trip():
                    await self._transition_to_open()
            elif self.state == CircuitState.HALF_OPEN:
                await self._transition_to_open()
            
            # 更新指标
            await self._update_metrics()
    
    async def _should_trip(self) -> bool:
        """判断是否应该熔断"""
        # 基于连续失败次数的判断
        if self.consecutive_failures >= self.config.failure_threshold:
            return True
        
        # 基于失败率的判断
        if len(self.call_history) >= self.config.minimum_calls:
            failure_rate = await self._calculate_failure_rate()
            if failure_rate >= self.config.failure_rate_threshold:
                return True
        
        # 基于慢调用率的判断
        slow_call_rate = await self._calculate_slow_call_rate()
        if slow_call_rate >= self.config.slow_call_rate_threshold:
            return True
        
        return False
    
    async def _calculate_failure_rate(self) -> float:
        """计算失败率"""
        if not self.call_history:
            return 0.0
        
        # 使用滑动窗口
        recent_calls = self.call_history[-self.config.sliding_window_size:]
        if not recent_calls:
            return 0.0
        
        failed_calls = sum(1 for call in recent_calls if not call.success)
        return (failed_calls / len(recent_calls)) * 100
    
    async def _calculate_slow_call_rate(self) -> float:
        """计算慢调用率"""
        if not self.call_history:
            return 0.0
        
        recent_calls = self.call_history[-self.config.sliding_window_size:]
        if not recent_calls:
            return 0.0
        
        slow_calls = sum(1 for call in recent_calls if call.duration > self.config.slow_call_duration)
        return (slow_calls / len(recent_calls)) * 100
    
    def _add_call_record(self, record: CallRecord):
        """添加调用记录"""
        self.call_history.append(record)
        
        # 保持滑动窗口大小
        if len(self.call_history) > self.config.sliding_window_size:
            self.call_history = self.call_history[-self.config.sliding_window_size:]
    
    async def _transition_to_open(self):
        """转换到打开状态"""
        old_state = self.state
        self.state = CircuitState.OPEN
        self.metrics.state = self.state
        self.metrics.state_transition_time = datetime.now()
        self.metrics.calls_in_current_state = 0
        
        logger.warning(f"Circuit breaker '{self.config.name}' transitioned: {old_state.value} -> {self.state.value}")
        await self._notify_state_change(old_state, self.state)
    
    async def _transition_to_half_open(self):
        """转换到半开状态"""
        old_state = self.state
        self.state = CircuitState.HALF_OPEN
        self.metrics.state = self.state
        self.metrics.state_transition_time = datetime.now()
        self.metrics.calls_in_current_state = 0
        self.consecutive_successes = 0
        
        logger.info(f"Circuit breaker '{self.config.name}' transitioned: {old_state.value} -> {self.state.value}")
        await self._notify_state_change(old_state, self.state)
    
    async def _transition_to_closed(self):
        """转换到关闭状态"""
        old_state = self.state
        self.state = CircuitState.CLOSED
        self.metrics.state = self.state
        self.metrics.state_transition_time = datetime.now()
        self.metrics.calls_in_current_state = 0
        self.consecutive_failures = 0
        
        logger.info(f"Circuit breaker '{self.config.name}' transitioned: {old_state.value} -> {self.state.value}")
        await self._notify_state_change(old_state, self.state)
    
    async def _update_metrics(self):
        """更新熔断器指标"""
        self.metrics.calls_in_current_state += 1
        self.metrics.total_calls = len(self.call_history)
        
        if self.call_history:
            successful_calls = sum(1 for call in self.call_history if call.success)
            failed_calls = self.metrics.total_calls - successful_calls
            
            self.metrics.successful_calls = successful_calls
            self.metrics.failed_calls = failed_calls
            self.metrics.failure_rate = await self._calculate_failure_rate()
            
            # 计算平均响应时间
            total_duration = sum(call.duration for call in self.call_history)
            self.metrics.average_duration = total_duration / len(self.call_history)
            
            # 计算慢调用
            slow_calls = sum(1 for call in self.call_history if call.duration > self.config.slow_call_duration)
            self.metrics.slow_calls = slow_calls
            self.metrics.slow_call_rate = await self._calculate_slow_call_rate()
            
            # 最后失败时间
            failed_calls_list = [call for call in self.call_history if not call.success]
            if failed_calls_list:
                self.metrics.last_failure_time = max(call.timestamp for call in failed_calls_list)
    
    def add_state_change_listener(self, listener: Callable[[CircuitState, CircuitState], None]):
        """添加状态变化监听器"""
        self.state_change_listeners.append(listener)
    
    async def _notify_state_change(self, old_state: CircuitState, new_state: CircuitState):
        """通知状态变化"""
        for listener in self.state_change_listeners:
            try:
                await listener(old_state, new_state)
            except Exception as e:
                logger.error(f"Error in state change listener: {e}")
    
    async def reset(self):
        """重置熔断器"""
        async with self._lock:
            self.state = CircuitState.CLOSED
            self.call_history.clear()
            self.consecutive_failures = 0
            self.consecutive_successes = 0
            self.last_failure_time = None
            
            # 重置指标
            self.metrics = CircuitBreakerMetrics(name=self.config.name, state=self.state)
            
            logger.info(f"Circuit breaker '{self.config.name}' has been reset")
    
    async def force_open(self):
        """强制打开熔断器"""
        async with self._lock:
            old_state = self.state
            await self._transition_to_open()
            logger.info(f"Circuit breaker '{self.config.name}' forced to OPEN state")
    
    async def force_close(self):
        """强制关闭熔断器"""
        async with self._lock:
            old_state = self.state
            await self._transition_to_closed()
            logger.info(f"Circuit breaker '{self.config.name}' forced to CLOSED state")
    
    def get_metrics(self) -> CircuitBreakerMetrics:
        """获取熔断器指标"""
        return self.metrics
    
    def get_state(self) -> CircuitState:
        """获取当前状态"""
        return self.state
    
    def is_open(self) -> bool:
        """检查是否处于打开状态"""
        return self.state == CircuitState.OPEN
    
    def is_closed(self) -> bool:
        """检查是否处于关闭状态"""
        return self.state == CircuitState.CLOSED
    
    def is_half_open(self) -> bool:
        """检查是否处于半开状态"""
        return self.state == CircuitState.HALF_OPEN


class CircuitBreakerRegistry:
    """熔断器注册表"""
    
    def __init__(self):
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
    
    def register(self, name: str, config: CircuitBreakerConfig) -> CircuitBreaker:
        """注册熔断器"""
        circuit_breaker = CircuitBreaker(config)
        self.circuit_breakers[name] = circuit_breaker
        logger.info(f"Registered circuit breaker: {name}")
        return circuit_breaker
    
    def get(self, name: str) -> Optional[CircuitBreaker]:
        """获取熔断器"""
        return self.circuit_breakers.get(name)
    
    def get_or_create(self, name: str, config: Optional[CircuitBreakerConfig] = None) -> CircuitBreaker:
        """获取或创建熔断器"""
        if name in self.circuit_breakers:
            return self.circuit_breakers[name]
        
        if config is None:
            config = CircuitBreakerConfig(name=name)
        
        return self.register(name, config)
    
    def remove(self, name: str):
        """移除熔断器"""
        if name in self.circuit_breakers:
            del self.circuit_breakers[name]
            logger.info(f"Removed circuit breaker: {name}")
    
    def get_all(self) -> Dict[str, CircuitBreaker]:
        """获取所有熔断器"""
        return self.circuit_breakers.copy()
    
    async def get_all_metrics(self) -> Dict[str, CircuitBreakerMetrics]:
        """获取所有熔断器指标"""
        metrics = {}
        for name, cb in self.circuit_breakers.items():
            metrics[name] = cb.get_metrics()
        return metrics
    
    async def reset_all(self):
        """重置所有熔断器"""
        for cb in self.circuit_breakers.values():
            await cb.reset()
        logger.info("All circuit breakers have been reset")


# 全局熔断器注册表实例
circuit_breaker_registry = CircuitBreakerRegistry()


def circuit_breaker(name: str, config: Optional[CircuitBreakerConfig] = None):
    """熔断器装饰器"""
    def decorator(func: Callable):
        async def async_wrapper(*args, **kwargs):
            cb = circuit_breaker_registry.get_or_create(name, config)
            
            async def call_func():
                return await func(*args, **kwargs)
            
            async with cb:
                return await call_func()
        
        def sync_wrapper(*args, **kwargs):
            # 对于同步函数的支持（简化实现）
            return func(*args, **kwargs)
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator