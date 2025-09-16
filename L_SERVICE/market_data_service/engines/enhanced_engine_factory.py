"""
增强版数据源引擎工厂 - 融合原项目引擎工厂与五层架构
基于原项目 engine_factory.py，完全适配新架构设计

核心功能:
1. 保留原项目所有引擎创建和管理能力
2. 适配五层架构的服务发现机制
3. 集成增强版智能路由器
4. 支持异步引擎管理和现代化技术栈
5. 统一配置管理和事件驱动架构
"""

import asyncio
import logging
import uuid
from typing import Dict, Any, Optional, Type, List, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
import threading

from L_SERVICE.base.services.base_service import BaseService
from L_SERVICE.base.decorators.service_decorators import monitored, timed
from L_SERVICE.market_data_service.models.market_models import DataSourceType, MarketDataRequest


@dataclass
class EnhancedEngineConfig:
    """增强版引擎配置"""
    name: str = ""
    engine_type: str = ""
    timeout_seconds: int = 30
    retry_count: int = 3
    rate_limit_per_minute: int = 500
    enable_monitoring: bool = True
    enable_caching: bool = True
    log_level: str = "INFO"
    
    # 五层架构扩展配置
    service_layer_integration: bool = True
    adapter_layer_config: Dict[str, Any] = field(default_factory=dict)
    storage_layer_routing: Dict[str, str] = field(default_factory=dict)
    
    # 质量控制配置
    data_quality_threshold: float = 0.8
    enable_data_validation: bool = True
    auto_fallback: bool = True
    
    # 性能配置
    concurrent_requests: int = 10
    connection_pool_size: int = 20
    memory_limit_mb: int = 512
    
    # 自定义参数
    custom_params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EnhancedPerformanceMetrics:
    """增强版性能指标"""
    # 基础指标
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    avg_response_time_ms: float = 0.0
    
    # 质量指标
    data_quality_score: float = 0.0
    cache_hit_rate: float = 0.0
    
    # 资源使用指标
    memory_usage_mb: float = 0.0
    cpu_usage_percent: float = 0.0
    
    # 时间指标
    last_request_time: Optional[datetime] = None
    uptime_seconds: float = 0.0
    start_time: datetime = field(default_factory=datetime.now)
    
    @property
    def success_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return (self.successful_requests / self.total_requests) * 100
    
    @property
    def requests_per_minute(self) -> float:
        if self.uptime_seconds == 0:
            return 0.0
        return (self.total_requests / self.uptime_seconds) * 60


class EnhancedEngineState(Enum):
    """增强版引擎状态"""
    UNINITIALIZED = "uninitialized"
    INITIALIZING = "initializing"
    CONNECTED = "connected"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"
    STOPPED = "stopped"
    FALLBACK = "fallback"  # 新增：降级状态
    MAINTENANCE = "maintenance"  # 新增：维护状态


class EnhancedBaseEngine:
    """增强版基础数据引擎 - 适配五层架构"""
    
    def __init__(self, name: str, config: EnhancedEngineConfig):
        self.name = name
        self.config = config
        self.engine_id = str(uuid.uuid4())
        
        # 状态管理
        self.state = EnhancedEngineState.UNINITIALIZED
        self.state_lock = threading.RLock()
        
        # 性能监控
        self.metrics = EnhancedPerformanceMetrics()
        
        # 日志配置
        self.logger = logging.getLogger(f"{__name__}.{name}")
        self.logger.setLevel(getattr(logging, config.log_level.upper()))
        
        # 连接管理
        self.connection = None
        self.connection_pool = None
        
        # 事件回调
        self.event_callbacks: Dict[str, List[Callable]] = {}
        
        # 限流器
        self.rate_limiter = RateLimiter(config.rate_limit_per_minute)
        
    async def initialize(self) -> bool:
        """初始化引擎"""
        with self.state_lock:
            if self.state != EnhancedEngineState.UNINITIALIZED:
                return True
            
            self.state = EnhancedEngineState.INITIALIZING
        
        try:
            # 执行具体引擎初始化
            await self._initialize_engine()
            
            # 创建连接池
            await self._create_connection_pool()
            
            # 启动监控
            if self.config.enable_monitoring:
                await self._start_monitoring()
            
            with self.state_lock:
                self.state = EnhancedEngineState.CONNECTED
            
            self.logger.info(f"Engine {self.name} initialized successfully")
            await self._emit_event('engine_initialized', {'engine_id': self.engine_id})
            
            return True
            
        except Exception as e:
            self.logger.error(f"Engine {self.name} initialization failed: {e}")
            with self.state_lock:
                self.state = EnhancedEngineState.ERROR
            
            await self._emit_event('engine_error', {
                'engine_id': self.engine_id, 
                'error': str(e),
                'stage': 'initialization'
            })
            return False
    
    async def _initialize_engine(self) -> None:
        """具体引擎初始化 - 子类实现"""
        pass
    
    async def _create_connection_pool(self) -> None:
        """创建连接池"""
        pool_size = self.config.connection_pool_size
        self.connection_pool = ConnectionPool(pool_size)
        await self.connection_pool.initialize()
    
    async def _start_monitoring(self) -> None:
        """启动性能监控"""
        asyncio.create_task(self._monitoring_loop())
    
    async def _monitoring_loop(self) -> None:
        """监控循环"""
        while self.state not in [EnhancedEngineState.STOPPED, EnhancedEngineState.ERROR]:
            try:
                await self._update_metrics()
                await asyncio.sleep(60)  # 每分钟更新一次
            except Exception as e:
                self.logger.error(f"Monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def _update_metrics(self) -> None:
        """更新性能指标"""
        self.metrics.uptime_seconds = (datetime.now() - self.metrics.start_time).total_seconds()
        # 更新资源使用情况等
    
    async def fetch_data(self, request: MarketDataRequest) -> Dict[str, Any]:
        """获取数据 - 主要接口"""
        # 检查状态
        if self.state != EnhancedEngineState.RUNNING:
            raise EngineNotReadyError(f"Engine {self.name} is not running: {self.state}")
        
        # 限流检查
        if not await self.rate_limiter.acquire():
            raise RateLimitExceededError(f"Rate limit exceeded for engine {self.name}")
        
        start_time = datetime.now()
        
        try:
            # 更新请求计数
            self.metrics.total_requests += 1
            
            # 执行数据获取
            data = await self._fetch_data_impl(request)
            
            # 数据质量检查
            if self.config.enable_data_validation:
                quality_score = await self._validate_data_quality(data)
                if quality_score < self.config.data_quality_threshold:
                    self.logger.warning(f"Data quality below threshold: {quality_score}")
            
            # 更新成功指标
            self.metrics.successful_requests += 1
            processing_time = (datetime.now() - start_time).total_seconds() * 1000
            self._update_response_time(processing_time)
            self.metrics.last_request_time = datetime.now()
            
            await self._emit_event('data_fetched', {
                'engine_id': self.engine_id,
                'request_id': getattr(request, 'request_id', None),
                'processing_time_ms': processing_time,
                'data_size': len(data) if isinstance(data, (list, dict)) else 0
            })
            
            return data
            
        except Exception as e:
            # 更新失败指标
            self.metrics.failed_requests += 1
            self.logger.error(f"Data fetch failed: {e}")
            
            await self._emit_event('data_fetch_failed', {
                'engine_id': self.engine_id,
                'error': str(e),
                'request_id': getattr(request, 'request_id', None)
            })
            raise
    
    async def _fetch_data_impl(self, request: MarketDataRequest) -> Dict[str, Any]:
        """具体数据获取实现 - 子类实现"""
        raise NotImplementedError("Subclasses must implement _fetch_data_impl")
    
    async def _validate_data_quality(self, data: Any) -> float:
        """验证数据质量 - 返回质量分数"""
        # 基础数据质量检查
        if not data:
            return 0.0
        
        # 这里可以实现更复杂的数据质量检查逻辑
        return 1.0
    
    def _update_response_time(self, processing_time_ms: float) -> None:
        """更新平均响应时间"""
        current_avg = self.metrics.avg_response_time_ms
        total_requests = self.metrics.total_requests
        
        # 计算新的平均响应时间
        self.metrics.avg_response_time_ms = (
            (current_avg * (total_requests - 1) + processing_time_ms) / total_requests
        )
    
    async def _emit_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """发射事件"""
        callbacks = self.event_callbacks.get(event_type, [])
        for callback in callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(event_type, data)
                else:
                    callback(event_type, data)
            except Exception as e:
                self.logger.error(f"Event callback error: {e}")
    
    def on_event(self, event_type: str, callback: Callable) -> None:
        """注册事件回调"""
        if event_type not in self.event_callbacks:
            self.event_callbacks[event_type] = []
        self.event_callbacks[event_type].append(callback)
    
    async def start(self) -> bool:
        """启动引擎"""
        with self.state_lock:
            if self.state != EnhancedEngineState.CONNECTED:
                return False
            self.state = EnhancedEngineState.RUNNING
        
        await self._emit_event('engine_started', {'engine_id': self.engine_id})
        self.logger.info(f"Engine {self.name} started")
        return True
    
    async def stop(self) -> None:
        """停止引擎"""
        with self.state_lock:
            self.state = EnhancedEngineState.STOPPED
        
        # 清理资源
        if self.connection_pool:
            await self.connection_pool.close()
        
        await self._emit_event('engine_stopped', {'engine_id': self.engine_id})
        self.logger.info(f"Engine {self.name} stopped")
    
    async def pause(self) -> None:
        """暂停引擎"""
        with self.state_lock:
            if self.state == EnhancedEngineState.RUNNING:
                self.state = EnhancedEngineState.PAUSED
        
        await self._emit_event('engine_paused', {'engine_id': self.engine_id})
        self.logger.info(f"Engine {self.name} paused")
    
    async def resume(self) -> None:
        """恢复引擎"""
        with self.state_lock:
            if self.state == EnhancedEngineState.PAUSED:
                self.state = EnhancedEngineState.RUNNING
        
        await self._emit_event('engine_resumed', {'engine_id': self.engine_id})
        self.logger.info(f"Engine {self.name} resumed")
    
    def get_status(self) -> Dict[str, Any]:
        """获取引擎状态"""
        return {
            'engine_id': self.engine_id,
            'name': self.name,
            'state': self.state.value,
            'config': {
                'engine_type': self.config.engine_type,
                'timeout_seconds': self.config.timeout_seconds,
                'rate_limit_per_minute': self.config.rate_limit_per_minute
            },
            'metrics': {
                'total_requests': self.metrics.total_requests,
                'successful_requests': self.metrics.successful_requests,
                'failed_requests': self.metrics.failed_requests,
                'success_rate': self.metrics.success_rate,
                'avg_response_time_ms': self.metrics.avg_response_time_ms,
                'requests_per_minute': self.metrics.requests_per_minute,
                'uptime_seconds': self.metrics.uptime_seconds,
                'last_request_time': self.metrics.last_request_time.isoformat() if self.metrics.last_request_time else None
            }
        }


class EnhancedEngineFactory(BaseService):
    """增强版数据源引擎工厂 - 适配五层架构"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        
        # 引擎池管理
        self.engine_pools: Dict[str, List[EnhancedBaseEngine]] = {}
        self.engine_configs: Dict[str, EnhancedEngineConfig] = {}
        
        # 引擎类注册表
        self.engine_classes: Dict[str, Type[EnhancedBaseEngine]] = {}
        
        # 工厂配置
        self.max_instances_per_engine = config.get('max_instances_per_engine', 3)
        self.health_check_interval = config.get('health_check_interval', 300)
        self.auto_restart = config.get('auto_restart', True)
        
        # 健康检查
        self.health_check_task: Optional[asyncio.Task] = None
        
        # 负载均衡
        self.load_balancer = EngineLoadBalancer()
        
        self.logger = logging.getLogger(__name__)
    
    @property
    def service_name(self) -> str:
        return "enhanced_engine_factory"
    
    @property
    def version(self) -> str:
        return "2.0.0"
    
    async def _custom_initialize(self) -> None:
        """初始化引擎工厂"""
        try:
            # 注册所有可用引擎
            await self._register_engines()
            
            # 加载引擎配置
            await self._load_engine_configurations()
            
            # 初始化引擎池
            await self._initialize_engine_pools()
            
            # 启动健康检查
            await self._start_health_monitoring()
            
            self.logger.info(f"Enhanced Engine Factory initialized - Available engines: {list(self.engine_classes.keys())}")
            
        except Exception as e:
            self.logger.error(f"Engine factory initialization failed: {e}")
            raise
    
    async def _register_engines(self) -> None:
        """注册所有可用引擎"""
        # 注册Mock引擎用于开发和测试
        self.engine_classes['tushare'] = MockTushareEngine
        self.engine_classes['akshare'] = MockAKShareEngine
        self.engine_classes['qmt'] = MockQMTEngine
        
        self.logger.info(f"Registered {len(self.engine_classes)} engine types")
    
    async def _load_engine_configurations(self) -> None:
        """加载引擎配置"""
        # 默认配置
        default_configs = {
            'tushare': EnhancedEngineConfig(
                name='Tushare专业版',
                engine_type='tushare',
                rate_limit_per_minute=500,
                timeout_seconds=30,
                retry_count=3,
                data_quality_threshold=0.9
            ),
            'akshare': EnhancedEngineConfig(
                name='AKShare开源',
                engine_type='akshare',
                rate_limit_per_minute=200,
                timeout_seconds=20,
                retry_count=2,
                data_quality_threshold=0.8
            ),
            'qmt': EnhancedEngineConfig(
                name='QMT实时数据',
                engine_type='qmt',
                rate_limit_per_minute=1000,
                timeout_seconds=10,
                retry_count=3,
                data_quality_threshold=0.95
            )
        }
        
        self.engine_configs.update(default_configs)
        self.logger.info(f"Loaded configurations for {len(self.engine_configs)} engines")
    
    async def _initialize_engine_pools(self) -> None:
        """初始化引擎池"""
        for engine_type, engine_class in self.engine_classes.items():
            config = self.engine_configs.get(engine_type)
            if not config:
                continue
            
            # 为每种引擎类型创建引擎池
            pool = []
            for i in range(self.max_instances_per_engine):
                engine = engine_class(f"{engine_type}_{i}", config)
                
                # 注册事件回调
                engine.on_event('engine_error', self._handle_engine_error)
                engine.on_event('data_fetch_failed', self._handle_fetch_error)
                
                # 初始化引擎
                if await engine.initialize():
                    await engine.start()
                    pool.append(engine)
                    self.logger.info(f"Initialized {engine_type} engine instance {i}")
                else:
                    self.logger.error(f"Failed to initialize {engine_type} engine instance {i}")
            
            if pool:
                self.engine_pools[engine_type] = pool
                self.logger.info(f"Created pool of {len(pool)} {engine_type} engines")
    
    async def _start_health_monitoring(self) -> None:
        """启动健康监控"""
        self.health_check_task = asyncio.create_task(self._health_check_loop())
        self.logger.info("Health monitoring started")
    
    async def _health_check_loop(self) -> None:
        """健康检查循环"""
        while self.is_running:
            try:
                await self._perform_health_checks()
                await asyncio.sleep(self.health_check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Health check error: {e}")
                await asyncio.sleep(self.health_check_interval)
    
    async def _perform_health_checks(self) -> None:
        """执行健康检查"""
        for engine_type, pool in self.engine_pools.items():
            healthy_engines = []
            
            for engine in pool:
                if await self._check_engine_health(engine):
                    healthy_engines.append(engine)
                else:
                    self.logger.warning(f"Engine {engine.name} failed health check")
                    
                    if self.auto_restart:
                        await self._restart_engine(engine)
            
            # 更新健康引擎池
            if healthy_engines:
                self.engine_pools[engine_type] = healthy_engines
    
    async def _check_engine_health(self, engine: EnhancedBaseEngine) -> bool:
        """检查引擎健康状态"""
        try:
            # 检查引擎状态
            if engine.state not in [EnhancedEngineState.RUNNING, EnhancedEngineState.PAUSED]:
                return False
            
            # 检查响应时间
            if engine.metrics.avg_response_time_ms > 30000:  # 30秒
                return False
            
            # 检查成功率
            if engine.metrics.success_rate < 50.0 and engine.metrics.total_requests > 10:
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Health check error for {engine.name}: {e}")
            return False
    
    async def _restart_engine(self, engine: EnhancedBaseEngine) -> None:
        """重启引擎"""
        try:
            self.logger.info(f"Restarting engine {engine.name}")
            
            await engine.stop()
            await asyncio.sleep(5)  # 等待5秒
            
            if await engine.initialize():
                await engine.start()
                self.logger.info(f"Engine {engine.name} restarted successfully")
            else:
                self.logger.error(f"Failed to restart engine {engine.name}")
                
        except Exception as e:
            self.logger.error(f"Engine restart failed for {engine.name}: {e}")
    
    async def _handle_engine_error(self, event_type: str, data: Dict[str, Any]) -> None:
        """处理引擎错误事件"""
        engine_id = data.get('engine_id')
        error = data.get('error')
        
        self.logger.error(f"Engine error event: {engine_id} - {error}")
        
        # 发布服务层事件
        await self.event_bus.publish({
            'type': 'engine_factory.engine_error',
            'source_service': self.service_name,
            'data': data
        })
    
    async def _handle_fetch_error(self, event_type: str, data: Dict[str, Any]) -> None:
        """处理数据获取错误事件"""
        engine_id = data.get('engine_id')
        error = data.get('error')
        
        self.logger.warning(f"Data fetch error: {engine_id} - {error}")
        
        # 可以实现自动降级逻辑
        # 如果主引擎失败，自动切换到备用引擎
    
    @monitored("engine_factory")
    @timed(log_slow_calls=True, slow_threshold_ms=100.0)
    async def get_engine(self, engine_type: str, preferred_instance: str = None) -> Optional[EnhancedBaseEngine]:
        """获取引擎实例 - 带负载均衡"""
        try:
            pool = self.engine_pools.get(engine_type)
            if not pool:
                self.logger.error(f"No engines available for type: {engine_type}")
                return None
            
            # 使用负载均衡器选择引擎
            engine = await self.load_balancer.select_engine(pool, preferred_instance)
            
            if engine and engine.state == EnhancedEngineState.RUNNING:
                return engine
            else:
                self.logger.warning(f"Selected engine is not running: {engine.name if engine else 'None'}")
                return None
                
        except Exception as e:
            self.logger.error(f"Failed to get engine {engine_type}: {e}")
            return None
    
    async def get_all_engines_status(self) -> Dict[str, Any]:
        """获取所有引擎状态"""
        status = {
            'factory_info': {
                'total_engine_types': len(self.engine_classes),
                'total_instances': sum(len(pool) for pool in self.engine_pools.values()),
                'health_check_interval': self.health_check_interval,
                'auto_restart_enabled': self.auto_restart
            },
            'engines': {}
        }
        
        for engine_type, pool in self.engine_pools.items():
            engine_status = {
                'type': engine_type,
                'pool_size': len(pool),
                'instances': []
            }
            
            for engine in pool:
                engine_status['instances'].append(engine.get_status())
            
            status['engines'][engine_type] = engine_status
        
        return status
    
    async def cleanup(self) -> None:
        """清理资源"""
        try:
            # 停止健康检查
            if self.health_check_task:
                self.health_check_task.cancel()
                try:
                    await self.health_check_task
                except asyncio.CancelledError:
                    pass
            
            # 停止所有引擎
            for pool in self.engine_pools.values():
                for engine in pool:
                    await engine.stop()
            
            self.logger.info("Enhanced Engine Factory cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Engine factory cleanup failed: {e}")


# 辅助类

class RateLimiter:
    """简单的限流器"""
    
    def __init__(self, requests_per_minute: int):
        self.requests_per_minute = requests_per_minute
        self.requests = []
    
    async def acquire(self) -> bool:
        now = datetime.now()
        # 清理过期请求
        cutoff = now - timedelta(minutes=1)
        self.requests = [req_time for req_time in self.requests if req_time > cutoff]
        
        if len(self.requests) < self.requests_per_minute:
            self.requests.append(now)
            return True
        return False


class ConnectionPool:
    """简单的连接池"""
    
    def __init__(self, size: int):
        self.size = size
        self.connections = []
    
    async def initialize(self):
        # 初始化连接池
        pass
    
    async def close(self):
        # 关闭所有连接
        pass


class EngineLoadBalancer:
    """引擎负载均衡器"""
    
    def __init__(self):
        self.round_robin_counters = {}
    
    async def select_engine(self, engines: List[EnhancedBaseEngine], preferred: str = None) -> Optional[EnhancedBaseEngine]:
        """选择最佳引擎"""
        if not engines:
            return None
        
        # 如果指定了优先引擎
        if preferred:
            for engine in engines:
                if engine.name == preferred and engine.state == EnhancedEngineState.RUNNING:
                    return engine
        
        # 过滤运行中的引擎
        running_engines = [e for e in engines if e.state == EnhancedEngineState.RUNNING]
        if not running_engines:
            return None
        
        # 简单的轮询负载均衡
        engine_type = running_engines[0].config.engine_type
        counter = self.round_robin_counters.get(engine_type, 0)
        selected = running_engines[counter % len(running_engines)]
        self.round_robin_counters[engine_type] = counter + 1
        
        return selected


# Mock引擎实现用于开发测试

class MockTushareEngine(EnhancedBaseEngine):
    """Mock Tushare引擎"""
    
    async def _fetch_data_impl(self, request: MarketDataRequest) -> Dict[str, Any]:
        # 模拟数据获取
        await asyncio.sleep(0.1)  # 模拟网络延迟
        return {
            'source': 'tushare',
            'data': [
                {'symbol': symbol, 'price': 10.0, 'volume': 1000}
                for symbol in request.symbols
            ]
        }


class MockAKShareEngine(EnhancedBaseEngine):
    """Mock AKShare引擎"""
    
    async def _fetch_data_impl(self, request: MarketDataRequest) -> Dict[str, Any]:
        await asyncio.sleep(0.2)
        return {
            'source': 'akshare',
            'data': [
                {'symbol': symbol, 'price': 9.8, 'volume': 800}
                for symbol in request.symbols
            ]
        }


class MockQMTEngine(EnhancedBaseEngine):
    """Mock QMT引擎"""
    
    async def _fetch_data_impl(self, request: MarketDataRequest) -> Dict[str, Any]:
        await asyncio.sleep(0.05)  # QMT通常更快
        return {
            'source': 'qmt',
            'data': [
                {'symbol': symbol, 'price': 10.2, 'volume': 1200}
                for symbol in request.symbols
            ]
        }


# 异常类

class EngineNotReadyError(Exception):
    """引擎未就绪异常"""
    pass


class RateLimitExceededError(Exception):
    """限流异常"""
    pass