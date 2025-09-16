"""
服务基类实现

提供所有量化服务的统一基础实现，包括：
1. 服务生命周期管理
2. 健康检查和监控指标
3. 事件总线集成
4. 错误处理和恢复机制
5. 异步资源管理
"""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from typing import Dict, Any, List, Optional, Set, Type
from datetime import datetime, timedelta

from L_SERVICE.base.interfaces.service_interface import (
    IQuantService, HealthStatus, ServiceMetrics, ServiceStatus, HealthCheckLevel
)
from L_SERVICE.base.models.service_models import ServiceConfig, ServiceEnvironment
from L_SERVICE.base.models.event_models import ServiceEvent, EventSeverity


class ServiceError(Exception):
    """服务异常基类"""
    
    def __init__(self, message: str, error_code: str = None, details: Dict[str, Any] = None):
        super().__init__(message)
        self.error_code = error_code or "SERVICE_ERROR"
        self.details = details or {}
        self.timestamp = datetime.now()


class ServiceInitializationError(ServiceError):
    """服务初始化异常"""
    pass


class ServiceUnavailableError(ServiceError):
    """服务不可用异常"""
    pass


class BaseService(IQuantService, ABC):
    """量化服务基类
    
    提供所有量化服务的通用功能实现：
    - 统一的配置管理和环境设置
    - 标准的生命周期管理
    - 内置的健康检查和性能监控
    - 事件总线集成和服务间通信
    - 优雅关闭和资源清理
    """
    
    def __init__(self, config: ServiceConfig, environment: ServiceEnvironment = None):
        # 基础配置
        self.config = config
        self.environment = environment or ServiceEnvironment(environment="dev")
        
        # 服务状态
        self._status = ServiceStatus.INITIALIZING
        self._initialized = False
        self._running = False
        
        # 日志配置
        self.logger = self._setup_logger()
        
        # 运行时组件
        self.event_bus = None
        self.service_registry = None
        self.metrics_collector = None
        self.circuit_breakers = {}
        
        # 资源管理
        self._cleanup_tasks: Set[asyncio.Task] = set()
        self._background_tasks: Set[asyncio.Task] = set()
        self._connections: Dict[str, Any] = {}
        
        # 性能监控
        self._metrics = {
            'request_count': 0,
            'error_count': 0,
            'total_response_time': 0.0,
            'memory_usage': 0.0,
            'cpu_usage': 0.0,
            'active_connections': 0,
            'cache_hits': 0,
            'cache_misses': 0
        }
        self._start_time = None
        
        self.logger.info(f"Service {self.service_name} initialized with config: {config.dict()}")
    
    def _setup_logger(self) -> logging.Logger:
        """设置日志记录器"""
        logger = logging.getLogger(f"{self.config.service_name}")
        logger.setLevel(getattr(logging, self.environment.log_level))
        
        if not logger.handlers:
            # 控制台处理器
            console_handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)
        
        return logger
    
    @property
    def service_name(self) -> str:
        """服务名称"""
        return self.config.service_name
    
    @property
    def version(self) -> str:
        """服务版本"""
        return self.config.version
    
    @property
    def status(self) -> ServiceStatus:
        """当前服务状态"""
        return self._status
    
    async def initialize(self) -> None:
        """
        服务初始化
        
        执行顺序：
        1. 验证配置
        2. 初始化数据库连接
        3. 初始化缓存连接
        4. 初始化事件总线
        5. 初始化服务注册
        6. 执行自定义初始化
        """
        try:
            self.logger.info(f"Initializing service {self.service_name}...")
            self._status = ServiceStatus.INITIALIZING
            
            # 1. 验证配置
            await self._validate_config()
            
            # 2. 初始化数据库连接
            if self.config.database_config:
                await self._initialize_database()
            
            # 3. 初始化缓存连接
            if self.config.cache_config:
                await self._initialize_cache()
            
            # 4. 初始化事件总线
            await self._initialize_event_bus()
            
            # 5. 初始化服务注册
            await self._initialize_service_registry()
            
            # 6. 执行自定义初始化
            await self._custom_initialize()
            
            # 7. 设置健康检查任务
            self._start_health_check_task()
            
            self._initialized = True
            self.logger.info(f"Service {self.service_name} initialized successfully")
            
        except Exception as e:
            self._status = ServiceStatus.ERROR
            self.logger.error(f"Failed to initialize service {self.service_name}: {e}")
            raise ServiceInitializationError(f"Service initialization failed: {e}")
    
    async def start(self) -> None:
        """启动服务"""
        if not self._initialized:
            await self.initialize()
        
        try:
            self.logger.info(f"Starting service {self.service_name}...")
            
            # 启动后台任务
            await self._start_background_tasks()
            
            # 注册到服务发现
            if self.service_registry:
                await self.service_registry.register_service(
                    self.service_name,
                    self.config.host,
                    self.config.port,
                    self._get_health_check_url()
                )
            
            # 发布服务启动事件
            if self.event_bus:
                await self._publish_service_event("service.started")
            
            self._status = ServiceStatus.RUNNING
            self._running = True
            self._start_time = datetime.now()
            
            self.logger.info(f"Service {self.service_name} started successfully")
            
        except Exception as e:
            self._status = ServiceStatus.ERROR
            self.logger.error(f"Failed to start service {self.service_name}: {e}")
            raise
    
    async def stop(self) -> None:
        """停止服务（优雅关闭）"""
        self.logger.info(f"Stopping service {self.service_name}...")
        self._status = ServiceStatus.STOPPING
        self._running = False
        
        try:
            # 1. 停止接收新请求
            await self._stop_accepting_requests()
            
            # 2. 等待现有请求完成
            await self._wait_for_active_requests()
            
            # 3. 停止后台任务
            await self._stop_background_tasks()
            
            # 4. 从服务发现中注销
            if self.service_registry:
                await self.service_registry.unregister_service(self.service_name)
            
            # 5. 发布服务停止事件
            if self.event_bus:
                await self._publish_service_event("service.stopped")
            
            # 6. 清理资源
            await self._cleanup_resources()
            
            self._status = ServiceStatus.STOPPED
            self.logger.info(f"Service {self.service_name} stopped successfully")
            
        except Exception as e:
            self.logger.error(f"Error during service shutdown: {e}")
            self._status = ServiceStatus.ERROR
            raise
    
    async def health_check(self, level: HealthCheckLevel = HealthCheckLevel.BASIC) -> HealthStatus:
        """健康检查实现"""
        try:
            start_time = time.time()
            
            # 基础检查
            if level == HealthCheckLevel.BASIC:
                is_healthy = self._running and self._status == ServiceStatus.RUNNING
                return HealthStatus(
                    status=self._status,
                    message="Service is running" if is_healthy else "Service not running",
                    timestamp=datetime.now()
                )
            
            # 详细检查
            elif level == HealthCheckLevel.DETAILED:
                dependencies = await self._check_dependencies()
                metrics = await self.get_metrics()
                
                all_deps_healthy = all(dependencies.values()) if dependencies else True
                is_healthy = self._running and all_deps_healthy
                
                return HealthStatus(
                    status=ServiceStatus.RUNNING if is_healthy else ServiceStatus.DEGRADED,
                    message="Service and dependencies healthy" if is_healthy else "Some dependencies unhealthy",
                    timestamp=datetime.now(),
                    dependencies=dependencies,
                    metrics=metrics.dict()
                )
            
            # 深度检查
            elif level == HealthCheckLevel.DEEP:
                dependencies = await self._check_dependencies()
                metrics = await self.get_metrics()
                business_checks = await self._perform_business_checks()
                
                all_healthy = (
                    self._running and 
                    all(dependencies.values()) if dependencies else True and
                    all(business_checks.values()) if business_checks else True
                )
                
                return HealthStatus(
                    status=ServiceStatus.RUNNING if all_healthy else ServiceStatus.DEGRADED,
                    message="Complete health check passed" if all_healthy else "Some checks failed",
                    timestamp=datetime.now(),
                    dependencies=dependencies,
                    metrics=metrics.dict(),
                    details=business_checks
                )
            
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return HealthStatus(
                status=ServiceStatus.ERROR,
                message=f"Health check error: {e}",
                timestamp=datetime.now()
            )
    
    async def get_metrics(self) -> ServiceMetrics:
        """获取服务指标"""
        current_time = datetime.now()
        uptime = (current_time - self._start_time).total_seconds() if self._start_time else 0
        
        # 计算平均响应时间
        avg_response_time = 0.0
        if self._metrics['request_count'] > 0:
            avg_response_time = self._metrics['total_response_time'] / self._metrics['request_count']
        
        # 计算缓存命中率
        cache_hit_rate = 0.0
        total_cache_requests = self._metrics['cache_hits'] + self._metrics['cache_misses']
        if total_cache_requests > 0:
            cache_hit_rate = self._metrics['cache_hits'] / total_cache_requests
        
        return ServiceMetrics(
            service_name=self.service_name,
            request_count=self._metrics['request_count'],
            error_count=self._metrics['error_count'],
            avg_response_time=avg_response_time,
            memory_usage_mb=self._metrics['memory_usage'],
            cpu_usage_percent=self._metrics['cpu_usage'],
            active_connections=self._metrics['active_connections'],
            cache_hit_rate=cache_hit_rate,
            timestamp=current_time
        )
    
    async def reset_metrics(self) -> None:
        """重置服务指标"""
        self._metrics = {
            'request_count': 0,
            'error_count': 0,
            'total_response_time': 0.0,
            'memory_usage': 0.0,
            'cpu_usage': 0.0,
            'active_connections': 0,
            'cache_hits': 0,
            'cache_misses': 0
        }
        self.logger.info("Service metrics reset")
    
    # 辅助方法
    
    async def _validate_config(self) -> None:
        """验证服务配置"""
        if not self.config.service_name:
            raise ServiceInitializationError("Service name is required")
        
        if self.config.port < 1024 or self.config.port > 65535:
            raise ServiceInitializationError("Invalid port number")
        
        self.logger.debug("Service configuration validated")
    
    async def _initialize_database(self) -> None:
        """初始化数据库连接"""
        # 子类实现具体数据库初始化逻辑
        self.logger.debug("Database connections initialized")
    
    async def _initialize_cache(self) -> None:
        """初始化缓存连接"""
        # 子类实现具体缓存初始化逻辑
        self.logger.debug("Cache connections initialized")
    
    async def _initialize_event_bus(self) -> None:
        """初始化事件总线"""
        from L_SERVICE.base.services.event_bus import EventBus
        self.event_bus = EventBus()
        await self.event_bus.initialize()
        self.logger.debug("Event bus initialized")
    
    async def _initialize_service_registry(self) -> None:
        """初始化服务注册"""
        from L_SERVICE.base.services.service_registry import ServiceRegistry
        self.service_registry = ServiceRegistry()
        await self.service_registry.initialize()
        self.logger.debug("Service registry initialized")
    
    @abstractmethod
    async def _custom_initialize(self) -> None:
        """自定义初始化逻辑（子类实现）"""
        pass
    
    def _start_health_check_task(self) -> None:
        """启动健康检查任务"""
        if self.environment.enable_monitoring:
            interval = self.config.health_check_interval
            task = asyncio.create_task(self._health_check_loop(interval))
            self._background_tasks.add(task)
    
    async def _health_check_loop(self, interval: int) -> None:
        """健康检查循环"""
        while self._running:
            try:
                health = await self.health_check(HealthCheckLevel.BASIC)
                if not health.is_healthy:
                    self.logger.warning(f"Health check failed: {health.message}")
                await asyncio.sleep(interval)
            except Exception as e:
                self.logger.error(f"Health check loop error: {e}")
                await asyncio.sleep(interval)
    
    async def _start_background_tasks(self) -> None:
        """启动后台任务"""
        # 启动指标收集任务
        if self.environment.enable_monitoring:
            metrics_task = asyncio.create_task(self._collect_metrics_loop())
            self._background_tasks.add(metrics_task)
        
        # 启动自定义后台任务
        await self._start_custom_background_tasks()
    
    async def _start_custom_background_tasks(self) -> None:
        """启动自定义后台任务（子类实现）"""
        pass
    
    async def _collect_metrics_loop(self) -> None:
        """指标收集循环"""
        while self._running:
            try:
                await self._update_system_metrics()
                await asyncio.sleep(10)  # 每10秒更新一次指标
            except Exception as e:
                self.logger.error(f"Metrics collection error: {e}")
                await asyncio.sleep(10)
    
    async def _update_system_metrics(self) -> None:
        """更新系统指标"""
        try:
            import psutil
            import os
            
            # 获取进程信息
            process = psutil.Process(os.getpid())
            
            # 更新内存使用
            memory_info = process.memory_info()
            self._metrics['memory_usage'] = memory_info.rss / 1024 / 1024  # MB
            
            # 更新CPU使用率
            self._metrics['cpu_usage'] = process.cpu_percent()
            
        except ImportError:
            # psutil未安装时的降级处理
            pass
        except Exception as e:
            self.logger.warning(f"Failed to update system metrics: {e}")
    
    async def _check_dependencies(self) -> Dict[str, bool]:
        """检查依赖服务"""
        dependencies = {}
        
        # 检查数据库连接
        if self.config.database_config:
            dependencies['database'] = await self._check_database_connection()
        
        # 检查缓存连接
        if self.config.cache_config:
            dependencies['cache'] = await self._check_cache_connection()
        
        # 检查外部API
        if self.config.external_apis:
            for api_name, api_config in self.config.external_apis.items():
                dependencies[f'api_{api_name}'] = await self._check_external_api(api_config)
        
        return dependencies
    
    async def _check_database_connection(self) -> bool:
        """检查数据库连接"""
        try:
            # 子类实现具体检查逻辑
            return True
        except Exception:
            return False
    
    async def _check_cache_connection(self) -> bool:
        """检查缓存连接"""
        try:
            # 子类实现具体检查逻辑
            return True
        except Exception:
            return False
    
    async def _check_external_api(self, api_config: Dict[str, Any]) -> bool:
        """检查外部API连接"""
        try:
            # 子类实现具体检查逻辑
            return True
        except Exception:
            return False
    
    async def _perform_business_checks(self) -> Dict[str, bool]:
        """执行业务逻辑检查（子类实现）"""
        return {}
    
    async def _publish_service_event(self, event_type: str, data: Dict[str, Any] = None) -> None:
        """发布服务事件"""
        if self.event_bus:
            event = ServiceEvent(
                type=event_type,
                source_service=self.service_name,
                service_version=self.version,
                current_status=self._status.value,
                data=data or {}
            )
            await self.event_bus.publish(event)
    
    @asynccontextmanager
    async def _track_request(self, method_name: str):
        """请求追踪上下文管理器"""
        start_time = time.time()
        self._metrics['request_count'] += 1
        self._metrics['active_connections'] += 1
        
        try:
            yield
        except Exception as e:
            self._metrics['error_count'] += 1
            # 发布错误事件
            if self.event_bus:
                await self._publish_service_event(
                    "service.error",
                    {
                        'method': method_name,
                        'error_type': type(e).__name__,
                        'error_message': str(e)
                    }
                )
            raise
        finally:
            # 更新响应时间统计
            execution_time = (time.time() - start_time) * 1000  # 转为毫秒
            self._metrics['total_response_time'] += execution_time
            self._metrics['active_connections'] -= 1
    
    async def _handle_service_error(self, error: Exception, method: str, 
                                  context: Dict[str, Any] = None) -> None:
        """统一错误处理"""
        error_data = {
            'service': self.service_name,
            'method': method,
            'error_type': type(error).__name__,
            'error_message': str(error),
            'context': context or {}
        }
        
        self.logger.error(f"Service error in {method}: {error}", extra=error_data)
        
        # 发布错误事件
        if self.event_bus:
            await self._publish_service_event("service.error", error_data)
    
    def _get_health_check_url(self) -> str:
        """获取健康检查URL"""
        return f"http://{self.config.host}:{self.config.port}/health"
    
    async def _stop_accepting_requests(self) -> None:
        """停止接收新请求"""
        # 子类实现具体逻辑
        pass
    
    async def _wait_for_active_requests(self, max_wait_time: int = 30) -> None:
        """等待活跃请求完成"""
        wait_start = time.time()
        
        while self._metrics['active_connections'] > 0:
            if time.time() - wait_start > max_wait_time:
                self.logger.warning(f"Force shutdown - {self._metrics['active_connections']} requests still active")
                break
            await asyncio.sleep(0.1)
    
    async def _stop_background_tasks(self) -> None:
        """停止后台任务"""
        # 取消所有后台任务
        for task in self._background_tasks:
            if not task.done():
                task.cancel()
        
        # 等待任务完成或取消
        if self._background_tasks:
            await asyncio.gather(*self._background_tasks, return_exceptions=True)
        
        self._background_tasks.clear()
    
    async def _cleanup_resources(self) -> None:
        """清理资源"""
        # 清理数据库连接
        for conn_name, connection in self._connections.items():
            try:
                if hasattr(connection, 'close'):
                    await connection.close()
                elif hasattr(connection, 'disconnect'):
                    await connection.disconnect()
                self.logger.debug(f"Closed connection: {conn_name}")
            except Exception as e:
                self.logger.warning(f"Error closing connection {conn_name}: {e}")
        
        self._connections.clear()
        
        # 执行清理任务
        for task in self._cleanup_tasks:
            try:
                await task
            except Exception as e:
                self.logger.warning(f"Cleanup task error: {e}")
        
        self._cleanup_tasks.clear()
    
    def add_cleanup_task(self, coro) -> None:
        """添加清理任务"""
        task = asyncio.create_task(coro)
        self._cleanup_tasks.add(task)
    
    def add_connection(self, name: str, connection: Any) -> None:
        """添加连接对象"""
        self._connections[name] = connection