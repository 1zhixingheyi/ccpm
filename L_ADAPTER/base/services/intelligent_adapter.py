"""
智能适配器基类
基于qteasy智能降级和RQAlpha多入口调用设计

File Version: v1.0
Created Date: 2025-08-29
Author: Claude-Sonnet4 (L_ADAPTER专用开发者)
Purpose: 实现qteasy启发的智能降级机制和RQAlpha多入口调用模式
Dependencies: typing, asyncio, logging, traceback
Status: Development
"""

import asyncio
import logging
import traceback
import inspect
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Union, Callable, Type
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass, field
import functools
import sys
from pathlib import Path

from L_ADAPTER.base.interfaces.adapter_interface import IAdapter
from L_ADAPTER.base.models.adapter_models import AdapterRequest, AdapterResponse, AdapterError
from L_ADAPTER.base.exceptions.adapter_exceptions import (
    AdapterException, 
    FallbackException, 
    ConfigurationException,
    ConnectionException
)


class FallbackLevel(Enum):
    """降级级别"""
    NONE = 0           # 无降级
    GRACEFUL = 1       # 优雅降级
    AGGRESSIVE = 2     # 激进降级  
    EMERGENCY = 3      # 紧急降级


class ExecutionMode(Enum):
    """执行模式 - 基于RQAlpha多入口设计"""
    RUN_FILE = "run_file"      # 文件执行模式
    RUN_CODE = "run_code"      # 代码执行模式
    RUN_FUNC = "run_func"      # 函数执行模式
    RUN_STRATEGY = "run_strategy"  # 策略执行模式
    RUN_BACKTEST = "run_backtest"  # 回测执行模式


@dataclass
class FallbackConfig:
    """降级配置"""
    enabled: bool = True
    max_attempts: int = 3
    timeout: float = 30.0
    fallback_delay: float = 1.0
    escalation_threshold: int = 5
    stacklevel_enabled: bool = True  # qteasy启发的stacklevel错误定位


@dataclass
class ExecutionContext:
    """执行上下文"""
    mode: ExecutionMode
    request_id: str
    start_time: datetime
    timeout: Optional[float] = None
    retry_count: int = 0
    fallback_level: FallbackLevel = FallbackLevel.NONE
    metadata: Dict[str, Any] = field(default_factory=dict)
    stacklevel: int = 1  # 错误堆栈级别


class IntelligentAdapter(ABC):
    """智能适配器基类
    
    基于qteasy的智能降级机制和RQAlpha的多入口调用设计，提供：
    1. 智能错误降级和恢复
    2. 多种执行入口模式
    3. stacklevel精确错误定位
    4. 异常链追踪和分析
    5. 自适应性能优化
    """
    
    def __init__(self, adapter_name: str, config: Dict[str, Any]):
        self.adapter_name = adapter_name
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.{adapter_name}")
        
        # 降级配置
        self.fallback_config = FallbackConfig(**config.get('fallback', {}))
        
        # 执行状态跟踪
        self._execution_contexts: Dict[str, ExecutionContext] = {}
        self._health_status = "healthy"
        self._consecutive_failures = 0
        self._last_success_time = datetime.now()
        
        # 性能指标
        self._metrics = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'fallback_triggered': 0,
            'avg_response_time': 0.0
        }
        
        # 多入口执行器映射
        self._execution_handlers: Dict[ExecutionMode, Callable] = {
            ExecutionMode.RUN_FILE: self._execute_file,
            ExecutionMode.RUN_CODE: self._execute_code,
            ExecutionMode.RUN_FUNC: self._execute_function,
            ExecutionMode.RUN_STRATEGY: self._execute_strategy,
            ExecutionMode.RUN_BACKTEST: self._execute_backtest
        }
        
    async def execute(self, request: AdapterRequest) -> AdapterResponse:
        """统一执行入口 - 基于RQAlpha多入口设计"""
        
        # 创建执行上下文
        context = ExecutionContext(
            mode=request.execution_mode or ExecutionMode.RUN_FUNC,
            request_id=request.request_id,
            start_time=datetime.now(),
            timeout=request.timeout,
            metadata=request.metadata or {}
        )
        
        self._execution_contexts[request.request_id] = context
        
        try:
            # 获取执行处理器
            handler = self._execution_handlers.get(context.mode)
            if not handler:
                raise ValueError(f"Unsupported execution mode: {context.mode}")
            
            # 执行适配器逻辑
            result = await self._execute_with_fallback(handler, request, context)
            
            # 更新成功指标
            self._update_success_metrics(context)
            
            return AdapterResponse(
                success=True,
                data=result,
                adapter_name=self.adapter_name,
                execution_time=(datetime.now() - context.start_time).total_seconds(),
                context=context
            )
            
        except Exception as e:
            # 更新失败指标
            self._update_failure_metrics(context, e)
            
            # qteasy启发的stacklevel错误处理
            error_info = self._analyze_error_with_stacklevel(e, context.stacklevel)
            
            return AdapterResponse(
                success=False,
                error=str(e),
                error_type=type(e).__name__,
                error_traceback=error_info['traceback'],
                error_location=error_info['location'],
                stacklevel=error_info['stacklevel'],
                adapter_name=self.adapter_name,
                execution_time=(datetime.now() - context.start_time).total_seconds(),
                context=context
            )
        finally:
            # 清理执行上下文
            self._execution_contexts.pop(request.request_id, None)
    
    async def _execute_with_fallback(self, handler: Callable, request: AdapterRequest, context: ExecutionContext) -> Any:
        """带智能降级的执行逻辑"""
        
        last_exception = None
        
        for attempt in range(self.fallback_config.max_attempts):
            context.retry_count = attempt
            
            try:
                # 设置超时
                if context.timeout:
                    return await asyncio.wait_for(
                        handler(request, context),
                        timeout=context.timeout
                    )
                else:
                    return await handler(request, context)
                    
            except Exception as e:
                last_exception = e
                self.logger.warning(
                    f"Attempt {attempt + 1} failed for {self.adapter_name}: {e}",
                    extra={'stacklevel': context.stacklevel}
                )
                
                # 决定是否进行降级
                if attempt < self.fallback_config.max_attempts - 1:
                    # 升级降级级别
                    context.fallback_level = FallbackLevel(min(attempt + 1, 3))
                    
                    # 尝试降级处理
                    fallback_result = await self._try_fallback(e, context, request)
                    if fallback_result is not None:
                        self.logger.info(f"Fallback successful at level {context.fallback_level}")
                        self._metrics['fallback_triggered'] += 1
                        return fallback_result
                    
                    # 等待后重试
                    await asyncio.sleep(self.fallback_config.fallback_delay * (attempt + 1))
        
        # 所有尝试都失败，抛出最后的异常
        raise last_exception or AdapterException("All fallback attempts failed")
    
    async def _try_fallback(self, exception: Exception, context: ExecutionContext, request: AdapterRequest) -> Optional[Any]:
        """尝试降级处理"""
        
        # 根据异常类型和降级级别选择降级策略
        fallback_strategies = self._get_fallback_strategies(exception, context.fallback_level)
        
        for strategy_name, strategy_func in fallback_strategies.items():
            try:
                self.logger.info(f"Trying fallback strategy: {strategy_name}")
                result = await strategy_func(exception, context, request)
                if result is not None:
                    return result
            except Exception as fallback_error:
                self.logger.debug(f"Fallback strategy {strategy_name} failed: {fallback_error}")
                continue
        
        return None
    
    def _get_fallback_strategies(self, exception: Exception, level: FallbackLevel) -> Dict[str, Callable]:
        """获取降级策略"""
        
        strategies = {}
        
        if level == FallbackLevel.GRACEFUL:
            strategies.update({
                'cache_fallback': self._fallback_to_cache,
                'alternative_source': self._fallback_to_alternative_source,
                'simplified_logic': self._fallback_to_simplified_logic
            })
        
        elif level == FallbackLevel.AGGRESSIVE:
            strategies.update({
                'mock_data': self._fallback_to_mock_data,
                'default_values': self._fallback_to_default_values,
                'partial_service': self._fallback_to_partial_service
            })
        
        elif level == FallbackLevel.EMERGENCY:
            strategies.update({
                'emergency_mode': self._fallback_to_emergency_mode,
                'circuit_breaker': self._fallback_to_circuit_breaker
            })
        
        return strategies
    
    def _analyze_error_with_stacklevel(self, exception: Exception, stacklevel: int) -> Dict[str, Any]:
        """基于qteasy的stacklevel错误分析"""
        
        # 获取完整的异常信息
        exc_type, exc_value, exc_traceback = sys.exc_info()
        
        # 分析调用栈
        stack_info = []
        current_frame = exc_traceback
        
        # 根据stacklevel定位关键帧
        target_frame = exc_traceback
        for _ in range(stacklevel):
            if target_frame and target_frame.tb_next:
                target_frame = target_frame.tb_next
        
        if target_frame:
            frame = target_frame.tb_frame
            filename = frame.f_code.co_filename
            lineno = target_frame.tb_lineno
            function_name = frame.f_code.co_name
            
            # 尝试读取源码行
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    if 0 <= lineno - 1 < len(lines):
                        source_line = lines[lineno - 1].strip()
                    else:
                        source_line = "Unable to read source line"
            except:
                source_line = "Unable to read source file"
            
            location_info = {
                'filename': Path(filename).name,
                'full_path': filename,
                'lineno': lineno,
                'function': function_name,
                'source_line': source_line
            }
        else:
            location_info = {
                'filename': 'unknown',
                'full_path': 'unknown',
                'lineno': 0,
                'function': 'unknown',
                'source_line': 'unknown'
            }
        
        return {
            'traceback': ''.join(traceback.format_exception(exc_type, exc_value, exc_traceback)),
            'location': location_info,
            'stacklevel': stacklevel,
            'exception_chain': self._build_exception_chain(exception)
        }
    
    def _build_exception_chain(self, exception: Exception) -> List[Dict[str, str]]:
        """构建异常链"""
        chain = []
        current = exception
        
        while current:
            chain.append({
                'type': type(current).__name__,
                'message': str(current),
                'module': type(current).__module__
            })
            
            # 获取下一个异常
            current = getattr(current, '__cause__', None) or getattr(current, '__context__', None)
            
            # 防止无限循环
            if len(chain) > 10:
                break
        
        return chain
    
    # RQAlpha启发的多入口执行方法
    async def _execute_file(self, request: AdapterRequest, context: ExecutionContext) -> Any:
        """文件执行模式"""
        file_path = request.data.get('file_path')
        if not file_path:
            raise ValueError("file_path is required for RUN_FILE mode")
        
        return await self._adapter_run_file(file_path, request.data.get('config', {}))
    
    async def _execute_code(self, request: AdapterRequest, context: ExecutionContext) -> Any:
        """代码执行模式"""  
        code_content = request.data.get('code')
        if not code_content:
            raise ValueError("code is required for RUN_CODE mode")
        
        return await self._adapter_run_code(code_content, request.data.get('config', {}))
    
    async def _execute_function(self, request: AdapterRequest, context: ExecutionContext) -> Any:
        """函数执行模式"""
        func_name = request.data.get('function_name')
        func_args = request.data.get('args', [])
        func_kwargs = request.data.get('kwargs', {})
        
        return await self._adapter_run_func(func_name, *func_args, **func_kwargs)
    
    async def _execute_strategy(self, request: AdapterRequest, context: ExecutionContext) -> Any:
        """策略执行模式"""
        strategy_config = request.data.get('strategy_config', {})
        return await self._adapter_run_strategy(strategy_config)
    
    async def _execute_backtest(self, request: AdapterRequest, context: ExecutionContext) -> Any:
        """回测执行模式"""
        backtest_config = request.data.get('backtest_config', {})
        return await self._adapter_run_backtest(backtest_config)
    
    # 降级策略实现
    async def _fallback_to_cache(self, exception: Exception, context: ExecutionContext, request: AdapterRequest) -> Optional[Any]:
        """降级到缓存"""
        # 实现缓存降级逻辑
        return await self._get_cached_result(request)
    
    async def _fallback_to_alternative_source(self, exception: Exception, context: ExecutionContext, request: AdapterRequest) -> Optional[Any]:
        """降级到备用数据源"""
        # 实现备用数据源逻辑
        return await self._get_alternative_data(request)
    
    async def _fallback_to_simplified_logic(self, exception: Exception, context: ExecutionContext, request: AdapterRequest) -> Optional[Any]:
        """降级到简化逻辑"""
        # 实现简化逻辑
        return await self._execute_simplified_logic(request)
    
    async def _fallback_to_mock_data(self, exception: Exception, context: ExecutionContext, request: AdapterRequest) -> Optional[Any]:
        """降级到模拟数据"""
        # 实现模拟数据逻辑
        return await self._get_mock_data(request)
    
    async def _fallback_to_default_values(self, exception: Exception, context: ExecutionContext, request: AdapterRequest) -> Optional[Any]:
        """降级到默认值"""
        # 实现默认值逻辑
        return self._get_default_result(request)
    
    async def _fallback_to_partial_service(self, exception: Exception, context: ExecutionContext, request: AdapterRequest) -> Optional[Any]:
        """降级到部分服务"""
        # 实现部分服务逻辑
        return await self._execute_partial_service(request)
    
    async def _fallback_to_emergency_mode(self, exception: Exception, context: ExecutionContext, request: AdapterRequest) -> Optional[Any]:
        """降级到紧急模式"""
        # 实现紧急模式逻辑
        return await self._execute_emergency_mode(request)
    
    async def _fallback_to_circuit_breaker(self, exception: Exception, context: ExecutionContext, request: AdapterRequest) -> Optional[Any]:
        """降级到熔断器"""
        # 实现熔断器逻辑
        return await self._execute_circuit_breaker_mode(request)
    
    def _update_success_metrics(self, context: ExecutionContext):
        """更新成功指标"""
        self._metrics['total_requests'] += 1
        self._metrics['successful_requests'] += 1
        self._consecutive_failures = 0
        self._last_success_time = datetime.now()
        self._health_status = "healthy"
        
        # 更新平均响应时间
        response_time = (datetime.now() - context.start_time).total_seconds()
        current_avg = self._metrics['avg_response_time']
        total_requests = self._metrics['total_requests']
        self._metrics['avg_response_time'] = (current_avg * (total_requests - 1) + response_time) / total_requests
    
    def _update_failure_metrics(self, context: ExecutionContext, exception: Exception):
        """更新失败指标"""
        self._metrics['total_requests'] += 1
        self._metrics['failed_requests'] += 1
        self._consecutive_failures += 1
        
        # 根据连续失败次数调整健康状态
        if self._consecutive_failures >= 5:
            self._health_status = "unhealthy"
        elif self._consecutive_failures >= 3:
            self._health_status = "degraded"
    
    # 抽象方法 - 需要子类实现
    @abstractmethod
    async def _adapter_run_file(self, file_path: str, config: Dict[str, Any]) -> Any:
        """适配器文件执行实现"""
        pass
    
    @abstractmethod
    async def _adapter_run_code(self, code: str, config: Dict[str, Any]) -> Any:
        """适配器代码执行实现"""
        pass
    
    @abstractmethod
    async def _adapter_run_func(self, func_name: str, *args, **kwargs) -> Any:
        """适配器函数执行实现"""
        pass
    
    @abstractmethod
    async def _adapter_run_strategy(self, config: Dict[str, Any]) -> Any:
        """适配器策略执行实现"""
        pass
    
    @abstractmethod
    async def _adapter_run_backtest(self, config: Dict[str, Any]) -> Any:
        """适配器回测执行实现"""
        pass
    
    # 降级方法 - 可选实现
    async def _get_cached_result(self, request: AdapterRequest) -> Optional[Any]:
        """获取缓存结果"""
        return None
    
    async def _get_alternative_data(self, request: AdapterRequest) -> Optional[Any]:
        """获取备用数据"""
        return None
    
    async def _execute_simplified_logic(self, request: AdapterRequest) -> Optional[Any]:
        """执行简化逻辑"""
        return None
    
    async def _get_mock_data(self, request: AdapterRequest) -> Optional[Any]:
        """获取模拟数据"""
        return None
    
    def _get_default_result(self, request: AdapterRequest) -> Any:
        """获取默认结果"""
        return {}
    
    async def _execute_partial_service(self, request: AdapterRequest) -> Optional[Any]:
        """执行部分服务"""
        return None
    
    async def _execute_emergency_mode(self, request: AdapterRequest) -> Optional[Any]:
        """执行紧急模式"""
        return None
    
    async def _execute_circuit_breaker_mode(self, request: AdapterRequest) -> Optional[Any]:
        """执行熔断器模式"""
        return None
    
    # 公共方法
    def get_health_status(self) -> Dict[str, Any]:
        """获取健康状态"""
        return {
            'adapter_name': self.adapter_name,
            'status': self._health_status,
            'consecutive_failures': self._consecutive_failures,
            'last_success_time': self._last_success_time.isoformat(),
            'metrics': self._metrics.copy()
        }
    
    def get_execution_contexts(self) -> Dict[str, Dict[str, Any]]:
        """获取执行上下文"""
        return {
            request_id: {
                'mode': context.mode.value,
                'start_time': context.start_time.isoformat(),
                'retry_count': context.retry_count,
                'fallback_level': context.fallback_level.value,
                'metadata': context.metadata
            }
            for request_id, context in self._execution_contexts.items()
        }