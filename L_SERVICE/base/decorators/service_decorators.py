"""
服务装饰器实现

提供服务方法的通用装饰器功能：
1. 性能监控和指标收集
2. 权限验证和安全控制
3. 输入验证和异常处理
4. 限流和并发控制
5. 日志记录和调用追踪
"""

import asyncio
import time
import logging
import functools
from typing import Any, Callable, Dict, List, Optional, Union
from datetime import datetime, timedelta
from contextlib import asynccontextmanager

from pydantic import BaseModel, ValidationError


def monitored(service_name: str = None, track_performance: bool = True):
    """服务监控装饰器
    
    自动收集方法调用的性能指标和状态信息
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(self, *args, **kwargs):
            method_name = func.__name__
            start_time = time.time()
            
            # 获取服务名称
            svc_name = service_name or getattr(self, 'service_name', 'unknown')
            
            try:
                # 增加活跃连接计数
                if hasattr(self, '_metrics'):
                    self._metrics['active_connections'] += 1
                    self._metrics['request_count'] += 1
                
                # 执行原方法
                if asyncio.iscoroutinefunction(func):
                    result = await func(self, *args, **kwargs)
                else:
                    result = func(self, *args, **kwargs)
                
                # 记录成功指标
                if track_performance and hasattr(self, '_metrics'):
                    execution_time = (time.time() - start_time) * 1000
                    self._metrics['total_response_time'] += execution_time
                
                return result
                
            except Exception as e:
                # 记录错误指标
                if hasattr(self, '_metrics'):
                    self._metrics['error_count'] += 1
                
                # 记录错误日志
                logger = getattr(self, 'logger', logging.getLogger(svc_name))
                logger.error(f"Method {method_name} failed: {e}")
                
                raise
            finally:
                # 减少活跃连接计数
                if hasattr(self, '_metrics'):
                    self._metrics['active_connections'] -= 1
        
        @functools.wraps(func)
        def sync_wrapper(self, *args, **kwargs):
            # 同步方法的监控逻辑
            method_name = func.__name__
            start_time = time.time()
            
            try:
                if hasattr(self, '_metrics'):
                    self._metrics['request_count'] += 1
                
                result = func(self, *args, **kwargs)
                
                if track_performance and hasattr(self, '_metrics'):
                    execution_time = (time.time() - start_time) * 1000
                    self._metrics['total_response_time'] += execution_time
                
                return result
                
            except Exception as e:
                if hasattr(self, '_metrics'):
                    self._metrics['error_count'] += 1
                raise
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator


def timed(log_slow_calls: bool = True, slow_threshold_ms: float = 1000.0):
    """方法执行时间装饰器"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            
            try:
                result = await func(*args, **kwargs)
                return result
            finally:
                execution_time = (time.time() - start_time) * 1000
                
                if log_slow_calls and execution_time > slow_threshold_ms:
                    logger = logging.getLogger(func.__module__)
                    logger.warning(f"Slow method call: {func.__name__} took {execution_time:.2f}ms")
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                execution_time = (time.time() - start_time) * 1000
                
                if log_slow_calls and execution_time > slow_threshold_ms:
                    logger = logging.getLogger(func.__module__)
                    logger.warning(f"Slow method call: {func.__name__} took {execution_time:.2f}ms")
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator


def rate_limited(calls_per_minute: int = 100, per_user: bool = False):
    """限流装饰器"""
    # 简化的令牌桶算法实现
    last_reset = {}
    call_counts = {}
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # 确定限流键
            key = func.__name__
            if per_user and len(args) > 0:
                # 尝试从第一个参数获取用户信息
                user_id = getattr(args[0], 'user_id', None) or str(id(args[0]))
                key = f"{func.__name__}:{user_id}"
            
            current_time = time.time()
            
            # 重置计数器（每分钟）
            if key not in last_reset or current_time - last_reset[key] >= 60:
                last_reset[key] = current_time
                call_counts[key] = 0
            
            # 检查限流
            if call_counts[key] >= calls_per_minute:
                raise Exception(f"Rate limit exceeded for {func.__name__}: {calls_per_minute} calls/minute")
            
            # 增加调用计数
            call_counts[key] += 1
            
            # 执行原方法
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator


def requires_permission(permission: str, check_user_context: bool = True):
    """权限验证装饰器"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(self, *args, **kwargs):
            if check_user_context:
                # 检查用户上下文
                user_context = getattr(self, 'user_context', None)
                if not user_context:
                    raise PermissionError("No user context found")
                
                user_permissions = user_context.get('permissions', [])
                if permission not in user_permissions:
                    raise PermissionError(f"Permission {permission} required")
            
            return await func(self, *args, **kwargs)
        return wrapper
    return decorator


def validate_input(input_model: type, validate_output: bool = False, 
                  output_model: type = None):
    """输入验证装饰器"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # 验证输入
            if len(args) > 1:  # 第一个参数通常是self
                try:
                    # 如果第二个参数不是模型实例，尝试验证
                    if not isinstance(args[1], input_model):
                        if isinstance(args[1], dict):
                            validated_input = input_model(**args[1])
                            args = (args[0], validated_input) + args[2:]
                        else:
                            validated_input = input_model(args[1])
                            args = (args[0], validated_input) + args[2:]
                except ValidationError as e:
                    raise ValueError(f"Input validation failed: {e}")
            
            # 执行方法
            result = await func(*args, **kwargs)
            
            # 验证输出
            if validate_output and output_model and result is not None:
                try:
                    if not isinstance(result, output_model):
                        if isinstance(result, dict):
                            result = output_model(**result)
                        else:
                            result = output_model(result)
                except ValidationError as e:
                    logger = logging.getLogger(func.__module__)
                    logger.error(f"Output validation failed for {func.__name__}: {e}")
                    # 不抛出异常，只记录警告
            
            return result
        return wrapper
    return decorator


def handle_exceptions(default_return: Any = None, 
                     log_exceptions: bool = True,
                     reraise_exceptions: List[type] = None):
    """异常处理装饰器"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                if log_exceptions:
                    logger = logging.getLogger(func.__module__)
                    logger.error(f"Exception in {func.__name__}: {e}", exc_info=True)
                
                # 检查是否需要重新抛出特定异常
                if reraise_exceptions:
                    for exc_type in reraise_exceptions:
                        if isinstance(e, exc_type):
                            raise
                
                return default_return
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if log_exceptions:
                    logger = logging.getLogger(func.__module__)
                    logger.error(f"Exception in {func.__name__}: {e}", exc_info=True)
                
                if reraise_exceptions:
                    for exc_type in reraise_exceptions:
                        if isinstance(e, exc_type):
                            raise
                
                return default_return
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator


def retry(max_attempts: int = 3, delay: float = 1.0, 
         exponential_backoff: bool = True,
         retry_exceptions: List[type] = None):
    """重试装饰器"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            attempt = 0
            current_delay = delay
            
            while attempt < max_attempts:
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    attempt += 1
                    
                    # 检查是否是可重试的异常
                    if retry_exceptions and not any(isinstance(e, exc_type) for exc_type in retry_exceptions):
                        raise
                    
                    # 最后一次尝试失败，抛出异常
                    if attempt >= max_attempts:
                        raise
                    
                    # 等待后重试
                    logger = logging.getLogger(func.__module__)
                    logger.warning(f"Retry attempt {attempt} for {func.__name__}: {e}")
                    
                    await asyncio.sleep(current_delay)
                    
                    # 指数退避
                    if exponential_backoff:
                        current_delay *= 2
            
            # 理论上不会到达这里
            raise Exception(f"Method {func.__name__} failed after {max_attempts} attempts")
        
        return wrapper
    return decorator


class PerformanceTracker:
    """性能追踪器"""
    
    def __init__(self):
        self.call_stats: Dict[str, Dict[str, Any]] = {}
    
    def record_call(self, method_name: str, execution_time: float, 
                   success: bool, error: str = None) -> None:
        """记录方法调用"""
        if method_name not in self.call_stats:
            self.call_stats[method_name] = {
                'total_calls': 0,
                'successful_calls': 0,
                'failed_calls': 0,
                'total_time': 0.0,
                'min_time': float('inf'),
                'max_time': 0.0,
                'errors': []
            }
        
        stats = self.call_stats[method_name]
        stats['total_calls'] += 1
        stats['total_time'] += execution_time
        stats['min_time'] = min(stats['min_time'], execution_time)
        stats['max_time'] = max(stats['max_time'], execution_time)
        
        if success:
            stats['successful_calls'] += 1
        else:
            stats['failed_calls'] += 1
            if error:
                stats['errors'].append({
                    'error': error,
                    'timestamp': datetime.now()
                })
    
    def get_stats(self, method_name: str = None) -> Dict[str, Any]:
        """获取统计信息"""
        if method_name:
            stats = self.call_stats.get(method_name, {})
            if stats and stats['total_calls'] > 0:
                stats['avg_time'] = stats['total_time'] / stats['total_calls']
                stats['success_rate'] = stats['successful_calls'] / stats['total_calls']
            return stats
        else:
            # 返回所有方法的统计
            result = {}
            for name, stats in self.call_stats.items():
                if stats['total_calls'] > 0:
                    enhanced_stats = stats.copy()
                    enhanced_stats['avg_time'] = stats['total_time'] / stats['total_calls']
                    enhanced_stats['success_rate'] = stats['successful_calls'] / stats['total_calls']
                    result[name] = enhanced_stats
            return result


# 全局性能追踪器实例
performance_tracker = PerformanceTracker()


def performance_tracked(func: Callable) -> Callable:
    """性能追踪装饰器"""
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        method_name = f"{func.__module__}.{func.__name__}"
        
        try:
            result = await func(*args, **kwargs)
            execution_time = (time.time() - start_time) * 1000
            performance_tracker.record_call(method_name, execution_time, True)
            return result
            
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            performance_tracker.record_call(method_name, execution_time, False, str(e))
            raise
    
    return wrapper


@asynccontextmanager
async def service_call_context(service_instance, method_name: str, 
                             track_metrics: bool = True):
    """服务调用上下文管理器"""
    start_time = time.time()
    
    # 增加活跃连接
    if track_metrics and hasattr(service_instance, '_metrics'):
        service_instance._metrics['active_connections'] += 1
        service_instance._metrics['request_count'] += 1
    
    try:
        yield
    except Exception as e:
        # 记录错误
        if track_metrics and hasattr(service_instance, '_metrics'):
            service_instance._metrics['error_count'] += 1
        
        # 发布错误事件
        if hasattr(service_instance, 'event_bus') and service_instance.event_bus:
            await service_instance._publish_service_event(
                "service.error",
                {
                    'method': method_name,
                    'error_type': type(e).__name__,
                    'error_message': str(e)
                }
            )
        raise
    finally:
        # 更新性能指标
        if track_metrics and hasattr(service_instance, '_metrics'):
            execution_time = (time.time() - start_time) * 1000
            service_instance._metrics['total_response_time'] += execution_time
            service_instance._metrics['active_connections'] -= 1


class RequestValidator:
    """请求验证器"""
    
    @staticmethod
    def validate_symbol_list(symbols: List[str]) -> List[str]:
        """验证股票代码列表"""
        if not symbols:
            raise ValueError("Symbol list cannot be empty")
        
        validated_symbols = []
        for symbol in symbols:
            symbol = symbol.strip().upper()
            
            # 验证A股股票代码格式
            if not (symbol.endswith('.SZ') or symbol.endswith('.SH')):
                raise ValueError(f"Invalid symbol format: {symbol}")
            
            validated_symbols.append(symbol)
        
        return validated_symbols
    
    @staticmethod
    def validate_date_range(start_date: str, end_date: str) -> tuple:
        """验证日期范围"""
        try:
            from datetime import datetime
            start = datetime.strptime(start_date, '%Y-%m-%d')
            end = datetime.strptime(end_date, '%Y-%m-%d')
            
            if start > end:
                raise ValueError("Start date must be before end date")
            
            if end > datetime.now():
                raise ValueError("End date cannot be in the future")
            
            return start, end
            
        except ValueError as e:
            if "time data" in str(e):
                raise ValueError("Date format must be YYYY-MM-DD")
            raise
    
    @staticmethod
    def validate_quantity(quantity: float, min_quantity: float = 0) -> float:
        """验证交易数量"""
        if quantity <= min_quantity:
            raise ValueError(f"Quantity must be greater than {min_quantity}")
        
        # A股最小交易单位是100股
        if quantity % 100 != 0:
            raise ValueError("A股交易数量必须是100的整数倍")
        
        return quantity


def input_validated(validation_func: Callable = None):
    """通用输入验证装饰器"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            if validation_func:
                # 执行自定义验证
                validation_func(*args, **kwargs)
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator