"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 适配器基类实现
Dependencies: abc、asyncio、typing、logging
Status: Development

Description:
    适配器层的核心基类，定义所有第三方量化库适配器的通用行为和接口。
    提供统一的初始化、错误处理、监控、缓存等基础功能。

Change History:
- v1.0 (2025-08-28): 初始版本，实现适配器基类核心功能
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, TypeVar, Generic, Union
import asyncio
import logging
import time
import json
from concurrent.futures import ThreadPoolExecutor
from L_ADAPTER.base.models.adapter_models import (
    AdapterConfig, 
    AdapterInfo, 
    HealthStatus, 
    AdapterStatus,
    AdapterType,
    HealthLevel,
    AdapterMetrics
)
from L_ADAPTER.base.models.response_models import AdapterResponse, ErrorResponse
from L_ADAPTER.base.exceptions.adapter_exceptions import (
    AdapterError, 
    AdapterTimeoutError,
    AdapterNotInitializedError
)

T = TypeVar('T')
logger = logging.getLogger(__name__)


class BaseAdapter(ABC):
    """适配器基类
    
    所有第三方量化库适配器的基类，提供统一的基础功能：
    - 生命周期管理 (初始化、关闭)
    - 错误处理和重试机制
    - 健康监控和性能统计
    - 缓存管理和限流控制
    - 异步操作支持
    """
    
    def __init__(self, config: AdapterConfig):
        """初始化适配器基类
        
        Args:
            config: 适配器配置
        """
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.{config.name}")
        
        # 状态管理
        self._status = AdapterStatus.INITIALIZING
        self._is_initialized = False
        self._initialization_time: Optional[float] = None
        self._started_at: Optional[datetime] = None
        
        # 错误管理
        self._last_error: Optional[Exception] = None
        self._error_count = 0
        
        # 性能统计
        self._metrics = AdapterMetrics(
            adapter_name=config.name,
            collected_at=datetime.now()
        )
        
        # 线程池 (用于同步操作转异步)
        self._executor = ThreadPoolExecutor(
            max_workers=min(32, (config.custom_params.get('max_workers', 4))),
            thread_name_prefix=f"{config.name}_executor"
        )
        
        # 健康检查
        self._last_health_check: Optional[datetime] = None
        self._health_status = HealthStatus(
            is_healthy=False,
            level=HealthLevel.UNKNOWN,
            message="适配器未初始化",
            checked_at=datetime.now(),
            response_time=0.0
        )
        
        self.logger.info(f"适配器 {config.name} 基类初始化完成")
    
    # ============ 生命周期管理 ============
    
    async def initialize(self) -> None:
        """初始化适配器
        
        执行具体适配器的初始化逻辑，包括连接建立、认证等。
        
        Raises:
            AdapterError: 初始化失败时抛出
        """
        if self._is_initialized:
            self.logger.warning("适配器已经初始化，跳过重复初始化")
            return
        
        start_time = time.time()
        self._status = AdapterStatus.INITIALIZING
        
        try:
            self.logger.info(f"开始初始化适配器 {self.config.name}")
            
            # 调用具体适配器的初始化逻辑
            await self._do_initialize()
            
            # 记录初始化完成
            self._initialization_time = time.time() - start_time
            self._started_at = datetime.now()
            self._is_initialized = True
            self._status = AdapterStatus.READY
            
            # 执行首次健康检查
            await self._update_health_status()
            
            self.logger.info(
                f"适配器 {self.config.name} 初始化成功，"
                f"耗时 {self._initialization_time:.3f}秒"
            )
            
        except Exception as e:
            self._initialization_time = time.time() - start_time
            self._status = AdapterStatus.ERROR
            self._last_error = e
            self.logger.error(f"适配器 {self.config.name} 初始化失败: {e}")
            raise AdapterError(f"适配器初始化失败: {e}") from e
    
    @abstractmethod
    async def _do_initialize(self) -> None:
        """具体适配器的初始化实现
        
        子类必须实现此方法，执行具体的初始化逻辑。
        """
        pass
    
    async def shutdown(self) -> None:
        """关闭适配器
        
        清理资源、关闭连接、停止后台任务。
        """
        if not self._is_initialized:
            return
        
        try:
            self.logger.info(f"开始关闭适配器 {self.config.name}")
            
            # 更改状态
            self._status = AdapterStatus.SHUTDOWN
            
            # 调用具体适配器的关闭逻辑
            await self._do_shutdown()
            
            # 关闭线程池
            self._executor.shutdown(wait=True)
            
            # 重置状态
            self._is_initialized = False
            
            self.logger.info(f"适配器 {self.config.name} 已关闭")
            
        except Exception as e:
            self.logger.error(f"适配器 {self.config.name} 关闭失败: {e}")
            raise
    
    async def _do_shutdown(self) -> None:
        """具体适配器的关闭实现
        
        子类可重写此方法，执行具体的清理逻辑。
        """
        pass
    
    # ============ 健康检查 ============
    
    async def health_check(self) -> HealthStatus:
        """执行健康检查
        
        Returns:
            HealthStatus: 健康状态信息
        """
        start_time = time.time()
        
        try:
            # 基础状态检查
            if not self._is_initialized:
                return HealthStatus(
                    is_healthy=False,
                    level=HealthLevel.CRITICAL,
                    message="适配器未初始化",
                    checked_at=datetime.now(),
                    response_time=0.0,
                    last_error="Adapter not initialized"
                )
            
            # 调用具体适配器的健康检查
            health_details = await self._do_health_check()
            
            response_time = (time.time() - start_time) * 1000  # 转换为毫秒
            
            # 更新健康状态
            self._health_status = HealthStatus(
                is_healthy=health_details.get('is_healthy', True),
                level=health_details.get('level', HealthLevel.HEALTHY),
                message=health_details.get('message', '适配器运行正常'),
                checked_at=datetime.now(),
                response_time=response_time,
                details=health_details.get('details', {}),
                last_error=str(self._last_error) if self._last_error else None,
                error_count=self._error_count
            )
            
            self._last_health_check = datetime.now()
            
            return self._health_status
            
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            self._last_error = e
            self._error_count += 1
            
            error_health = HealthStatus(
                is_healthy=False,
                level=HealthLevel.CRITICAL,
                message=f"健康检查失败: {e}",
                checked_at=datetime.now(),
                response_time=response_time,
                last_error=str(e),
                error_count=self._error_count
            )
            
            self._health_status = error_health
            return error_health
    
    async def _do_health_check(self) -> Dict[str, Any]:
        """具体适配器的健康检查实现
        
        子类可重写此方法，执行具体的健康检查逻辑。
        
        Returns:
            Dict[str, Any]: 健康检查详情
        """
        return {
            'is_healthy': True,
            'level': HealthLevel.HEALTHY,
            'message': '基础健康检查通过',
            'details': {
                'status': self._status.value,
                'uptime': self._get_uptime(),
                'error_count': self._error_count
            }
        }
    
    # ============ 错误处理 ============
    
    async def _handle_error(self, 
                          error: Exception, 
                          operation: str, 
                          context: Optional[Dict[str, Any]] = None) -> None:
        """统一错误处理
        
        Args:
            error: 发生的异常
            operation: 操作名称
            context: 错误上下文信息
        """
        self._last_error = error
        self._error_count += 1
        
        error_info = {
            'adapter': self.config.name,
            'operation': operation,
            'error_type': type(error).__name__,
            'error_message': str(error),
            'timestamp': datetime.now().isoformat(),
            'context': context or {}
        }
        
        self.logger.error(f"适配器操作失败: {json.dumps(error_info, ensure_ascii=False)}")
        
        # 更新指标
        self._metrics.failed_requests += 1
    
    async def _retry_with_backoff(self, 
                                operation, 
                                *args, 
                                max_retries: Optional[int] = None,
                                **kwargs) -> Any:
        """带退避的重试机制
        
        Args:
            operation: 要重试的操作函数
            max_retries: 最大重试次数
            *args, **kwargs: 操作参数
            
        Returns:
            Any: 操作结果
        """
        max_retries = max_retries or self.config.max_retries
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                return await operation(*args, **kwargs)
            except Exception as e:
                last_exception = e
                
                if attempt == max_retries:
                    break
                
                # 指数退避
                wait_time = min(self.config.retry_delay * (2 ** attempt), 60)
                self.logger.warning(
                    f"操作失败，{wait_time}秒后重试 "
                    f"(第{attempt + 1}/{max_retries + 1}次): {e}"
                )
                await asyncio.sleep(wait_time)
        
        # 所有重试失败
        await self._handle_error(last_exception, operation.__name__)
        raise last_exception
    
    # ============ 异步工具方法 ============
    
    async def _run_sync_in_executor(self, func, *args, **kwargs) -> Any:
        """在线程池中执行同步函数
        
        Args:
            func: 同步函数
            *args, **kwargs: 函数参数
            
        Returns:
            Any: 函数返回值
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self._executor, func, *args, **kwargs)
    
    async def _async_with_timeout(self, 
                                operation, 
                                timeout: Optional[float] = None,
                                *args, 
                                **kwargs) -> Any:
        """带超时的异步操作
        
        Args:
            operation: 异步操作
            timeout: 超时时间(秒)
            *args, **kwargs: 操作参数
            
        Returns:
            Any: 操作结果
            
        Raises:
            AdapterTimeoutError: 超时时抛出
        """
        timeout = timeout or self.config.timeout
        
        try:
            return await asyncio.wait_for(operation(*args, **kwargs), timeout=timeout)
        except asyncio.TimeoutError as e:
            error_msg = f"操作超时({timeout}秒): {operation.__name__}"
            self.logger.error(error_msg)
            raise AdapterTimeoutError(error_msg) from e
    
    # ============ 性能统计 ============
    
    def _record_request(self, success: bool, duration: float) -> None:
        """记录请求统计
        
        Args:
            success: 是否成功
            duration: 请求耗时(毫秒)
        """
        self._metrics.total_requests += 1
        
        if success:
            self._metrics.successful_requests += 1
        else:
            self._metrics.failed_requests += 1
        
        # 更新响应时间统计
        if self._metrics.total_requests == 1:
            self._metrics.avg_response_time = duration
            self._metrics.max_response_time = duration
            self._metrics.min_response_time = duration
        else:
            # 计算移动平均
            total_time = (self._metrics.avg_response_time * 
                         (self._metrics.total_requests - 1) + duration)
            self._metrics.avg_response_time = total_time / self._metrics.total_requests
            
            # 更新最大最小值
            self._metrics.max_response_time = max(self._metrics.max_response_time, duration)
            self._metrics.min_response_time = min(self._metrics.min_response_time, duration)
    
    async def get_metrics(self) -> AdapterMetrics:
        """获取性能指标
        
        Returns:
            AdapterMetrics: 性能指标信息
        """
        # 更新收集时间
        self._metrics.collected_at = datetime.now()
        return self._metrics.model_copy()
    
    # ============ 工具方法 ============
    
    def _get_uptime(self) -> float:
        """获取运行时间(秒)
        
        Returns:
            float: 运行时间
        """
        if not self._started_at:
            return 0.0
        return (datetime.now() - self._started_at).total_seconds()
    
    def _check_initialized(self) -> None:
        """检查是否已初始化
        
        Raises:
            AdapterNotInitializedError: 未初始化时抛出
        """
        if not self._is_initialized:
            raise AdapterNotInitializedError(f"适配器 {self.config.name} 未初始化")
    
    async def _update_health_status(self) -> None:
        """更新健康状态"""
        try:
            await self.health_check()
        except Exception as e:
            self.logger.error(f"更新健康状态失败: {e}")
    
    # ============ 缓存支持 ============
    
    def _generate_cache_key(self, method: str, **params) -> str:
        """生成缓存键
        
        Args:
            method: 方法名称
            **params: 参数
            
        Returns:
            str: 缓存键
        """
        import hashlib
        
        # 排序参数确保一致性
        sorted_params = sorted(params.items())
        param_str = json.dumps(sorted_params, sort_keys=True, default=str)
        
        # 生成唯一键
        key_data = f"{self.config.name}:{method}:{param_str}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    async def _get_from_cache(self, cache_key: str) -> Optional[Any]:
        """从缓存获取数据(可重写)
        
        Args:
            cache_key: 缓存键
            
        Returns:
            Optional[Any]: 缓存数据，None表示未命中
        """
        # 基类不实现缓存，子类可重写
        return None
    
    async def _set_cache(self, 
                       cache_key: str, 
                       data: Any, 
                       ttl: Optional[int] = None) -> bool:
        """设置缓存数据(可重写)
        
        Args:
            cache_key: 缓存键
            data: 要缓存的数据
            ttl: 缓存TTL(秒)
            
        Returns:
            bool: 是否成功设置
        """
        # 基类不实现缓存，子类可重写
        return False
    
    # ============ 装饰器方法 ============
    
    def _with_performance_monitoring(self, func):
        """性能监控装饰器
        
        监控方法执行时间和成功率。
        """
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            success = False
            
            try:
                result = await func(*args, **kwargs)
                success = True
                return result
            finally:
                duration = (time.time() - start_time) * 1000  # 转换为毫秒
                self._record_request(success, duration)
        
        return wrapper
    
    def _with_error_handling(self, func):
        """错误处理装饰器"""
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                await self._handle_error(e, func.__name__, {
                    'args': args,
                    'kwargs': kwargs
                })
                raise
        
        return wrapper
    
    # ============ 状态查询 ============
    
    @property
    def status(self) -> AdapterStatus:
        """获取适配器状态"""
        return self._status
    
    @property
    def is_ready(self) -> bool:
        """判断适配器是否就绪"""
        return self._is_initialized and self._status == AdapterStatus.READY
    
    @property
    def is_healthy(self) -> bool:
        """判断适配器是否健康"""
        return self._health_status.is_healthy
    
    async def get_info(self) -> AdapterInfo:
        """获取适配器信息
        
        Returns:
            AdapterInfo: 适配器详细信息
        """
        return AdapterInfo(
            name=self.config.name,
            type=self.config.type,
            version=self.config.version,
            description=self.config.description,
            status=self._status,
            health_level=self._health_status.level,
            created_at=datetime.now(),  # 简化实现
            started_at=self._started_at,
            last_health_check=self._last_health_check,
            config=self.config,
            is_initialized=self._is_initialized,
            initialization_time=self._initialization_time
        )
    
    # ============ 抽象方法(子类必须实现) ============
    
    @abstractmethod
    async def _do_health_check(self) -> Dict[str, Any]:
        """具体适配器的健康检查实现
        
        Returns:
            Dict[str, Any]: 健康检查详情
        """
        pass
    
    # ============ 上下文管理器支持 ============
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.shutdown()
    
    # ============ 字符串表示 ============
    
    def __str__(self) -> str:
        return (f"<{self.__class__.__name__} "
                f"name={self.config.name} "
                f"status={self._status.value} "
                f"healthy={self.is_healthy}>")
    
    def __repr__(self) -> str:
        return self.__str__()