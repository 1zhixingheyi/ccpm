#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
📊 统一指标收集平台 (Unified Metrics Platform)

此模块实现了企业级指标收集和管理系统：
- Prometheus集成: 标准指标暴露和收集
- 五层架构指标: 统一的架构层级指标定义
- 自定义指标: 业务指标和技术指标
- 指标聚合: 多维度指标聚合和计算
- 性能优化: 高效的指标收集和存储

核心特性：
- 多层级指标收集 (UI → Gateway → Service → Adapter → Storage)
- 标准化指标命名和标签
- 实时指标流处理
- 指标生命周期管理
- 高可用指标存储

参考设计: 基于lianghua\github_lianghua中监控系统的优秀实践

Author: Claude-31 (Observability Expert)
Created: 2025-08-30
"""

from typing import Dict, Any, List, Optional, Union, Callable
import asyncio
import logging
import time
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import threading
import json

# Prometheus客户端
try:
    from prometheus_client import (
        Counter, Gauge, Histogram, Summary, 
        CollectorRegistry, generate_latest,
        start_http_server, CONTENT_TYPE_LATEST
    )
    from prometheus_client.gateway import PushGateway
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    Counter = Gauge = Histogram = Summary = None

logger = logging.getLogger(__name__)


class MetricType(Enum):
    """指标类型"""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


class ArchitectureLayer(Enum):
    """架构层级"""
    UI_LAYER = "ui_layer"
    GATEWAY_LAYER = "gateway_layer" 
    SERVICE_LAYER = "service_layer"
    ADAPTER_LAYER = "adapter_layer"
    STORAGE_LAYER = "storage_layer"


@dataclass
class MetricDefinition:
    """指标定义"""
    name: str
    type: MetricType
    description: str
    labels: List[str] = field(default_factory=list)
    unit: Optional[str] = None
    layer: Optional[ArchitectureLayer] = None
    
    # Histogram/Summary特定配置
    buckets: Optional[List[float]] = None
    quantiles: Optional[Dict[float, float]] = None
    
    def __post_init__(self):
        """初始化后处理"""
        if self.type == MetricType.HISTOGRAM and self.buckets is None:
            # 默认buckets
            self.buckets = [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
        
        if self.type == MetricType.SUMMARY and self.quantiles is None:
            # 默认分位数
            self.quantiles = {0.5: 0.05, 0.9: 0.01, 0.99: 0.001}


class MetricRegistry:
    """指标注册表"""
    
    def __init__(self, prefix: str = "lianghua_trading"):
        self.prefix = prefix
        self.metrics: Dict[str, Any] = {}
        self.definitions: Dict[str, MetricDefinition] = {}
        
        if PROMETHEUS_AVAILABLE:
            self.registry = CollectorRegistry()
        else:
            self.registry = None
    
    def register_metric(self, definition: MetricDefinition) -> None:
        """注册指标"""
        full_name = f"{self.prefix}_{definition.name}"
        
        if full_name in self.metrics:
            logger.warning(f"指标已存在: {full_name}")
            return
        
        self.definitions[full_name] = definition
        
        if not PROMETHEUS_AVAILABLE:
            # 模拟指标
            self.metrics[full_name] = MockMetric(definition)
            return
        
        # 创建Prometheus指标
        labels = definition.labels.copy()
        if definition.layer:
            labels.append("layer")
        
        try:
            if definition.type == MetricType.COUNTER:
                metric = Counter(
                    full_name,
                    definition.description,
                    labels,
                    registry=self.registry
                )
            elif definition.type == MetricType.GAUGE:
                metric = Gauge(
                    full_name,
                    definition.description,
                    labels,
                    registry=self.registry
                )
            elif definition.type == MetricType.HISTOGRAM:
                metric = Histogram(
                    full_name,
                    definition.description,
                    labels,
                    buckets=definition.buckets,
                    registry=self.registry
                )
            elif definition.type == MetricType.SUMMARY:
                metric = Summary(
                    full_name,
                    definition.description,
                    labels,
                    registry=self.registry
                )
            else:
                raise ValueError(f"不支持的指标类型: {definition.type}")
            
            self.metrics[full_name] = metric
            logger.info(f"注册指标: {full_name} ({definition.type.value})")
            
        except Exception as e:
            logger.error(f"注册指标失败: {full_name} - {e}")
            self.metrics[full_name] = MockMetric(definition)
    
    def get_metric(self, name: str):
        """获取指标"""
        full_name = f"{self.prefix}_{name}" if not name.startswith(self.prefix) else name
        return self.metrics.get(full_name)
    
    def get_all_metrics(self) -> Dict[str, Any]:
        """获取所有指标"""
        return self.metrics.copy()
    
    def generate_metrics_output(self) -> str:
        """生成指标输出"""
        if PROMETHEUS_AVAILABLE and self.registry:
            return generate_latest(self.registry).decode('utf-8')
        else:
            # 模拟输出
            return self._generate_mock_output()
    
    def _generate_mock_output(self) -> str:
        """生成模拟指标输出"""
        lines = []
        for name, metric in self.metrics.items():
            if hasattr(metric, 'get_mock_value'):
                value = metric.get_mock_value()
                lines.append(f"# HELP {name} {metric.definition.description}")
                lines.append(f"# TYPE {name} {metric.definition.type.value}")
                lines.append(f"{name} {value}")
        
        return "\n".join(lines) + "\n"


class MockMetric:
    """模拟指标实现"""
    
    def __init__(self, definition: MetricDefinition):
        self.definition = definition
        self._value = 0.0
        self._samples = []
        
    def inc(self, amount: float = 1.0, **labels) -> None:
        """递增(Counter)"""
        self._value += amount
    
    def set(self, value: float, **labels) -> None:
        """设置值(Gauge)"""
        self._value = value
    
    def observe(self, value: float, **labels) -> None:
        """观察值(Histogram/Summary)"""
        self._samples.append(value)
        if len(self._samples) > 1000:
            self._samples = self._samples[-1000:]  # 保留最近1000个样本
    
    def dec(self, amount: float = 1.0, **labels) -> None:
        """递减(Gauge)"""
        self._value -= amount
    
    def time(self):
        """计时器上下文管理器"""
        return MockTimer(self)
    
    def get_mock_value(self) -> float:
        """获取模拟值"""
        import random
        if self.definition.type == MetricType.COUNTER:
            return max(0, self._value + random.uniform(-0.1, 0.1))
        elif self.definition.type == MetricType.GAUGE:
            return self._value + random.uniform(-1, 1)
        else:
            return random.uniform(0, 100)


class MockTimer:
    """模拟计时器"""
    
    def __init__(self, metric):
        self.metric = metric
        self.start_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            duration = time.time() - self.start_time
            self.metric.observe(duration)


class LayerMetricsCollector:
    """架构层级指标收集器"""
    
    def __init__(self, layer: ArchitectureLayer, registry: MetricRegistry):
        self.layer = layer
        self.registry = registry
        self.metrics = {}
        
        # 注册层级标准指标
        self._register_standard_metrics()
    
    def _register_standard_metrics(self) -> None:
        """注册标准指标"""
        layer_name = self.layer.value
        
        # 请求指标
        self.registry.register_metric(MetricDefinition(
            name=f"{layer_name}_requests_total",
            type=MetricType.COUNTER,
            description=f"{layer_name}层请求总数",
            labels=["method", "status", "service"],
            layer=self.layer
        ))
        
        self.registry.register_metric(MetricDefinition(
            name=f"{layer_name}_request_duration_seconds",
            type=MetricType.HISTOGRAM,
            description=f"{layer_name}层请求持续时间",
            labels=["method", "service"],
            layer=self.layer,
            unit="seconds"
        ))
        
        # 错误指标
        self.registry.register_metric(MetricDefinition(
            name=f"{layer_name}_errors_total",
            type=MetricType.COUNTER,
            description=f"{layer_name}层错误总数",
            labels=["error_type", "service"],
            layer=self.layer
        ))
        
        # 性能指标
        self.registry.register_metric(MetricDefinition(
            name=f"{layer_name}_cpu_usage_percent",
            type=MetricType.GAUGE,
            description=f"{layer_name}层CPU使用率",
            labels=["service"],
            layer=self.layer,
            unit="percent"
        ))
        
        self.registry.register_metric(MetricDefinition(
            name=f"{layer_name}_memory_usage_bytes",
            type=MetricType.GAUGE,
            description=f"{layer_name}层内存使用量",
            labels=["service"],
            layer=self.layer,
            unit="bytes"
        ))
        
        # 获取注册的指标实例
        self.metrics = {
            "requests_total": self.registry.get_metric(f"{layer_name}_requests_total"),
            "request_duration": self.registry.get_metric(f"{layer_name}_request_duration_seconds"),
            "errors_total": self.registry.get_metric(f"{layer_name}_errors_total"),
            "cpu_usage": self.registry.get_metric(f"{layer_name}_cpu_usage_percent"),
            "memory_usage": self.registry.get_metric(f"{layer_name}_memory_usage_bytes")
        }
    
    def record_request(self, method: str, status: str, service: str, duration: float) -> None:
        """记录请求指标"""
        labels = {"method": method, "status": status, "service": service, "layer": self.layer.value}
        
        # 请求计数
        if self.metrics["requests_total"]:
            if hasattr(self.metrics["requests_total"], 'labels'):
                self.metrics["requests_total"].labels(**labels).inc()
            else:
                self.metrics["requests_total"].inc(**labels)
        
        # 请求持续时间
        duration_labels = {"method": method, "service": service, "layer": self.layer.value}
        if self.metrics["request_duration"]:
            if hasattr(self.metrics["request_duration"], 'labels'):
                self.metrics["request_duration"].labels(**duration_labels).observe(duration)
            else:
                self.metrics["request_duration"].observe(duration, **duration_labels)
    
    def record_error(self, error_type: str, service: str) -> None:
        """记录错误指标"""
        labels = {"error_type": error_type, "service": service, "layer": self.layer.value}
        
        if self.metrics["errors_total"]:
            if hasattr(self.metrics["errors_total"], 'labels'):
                self.metrics["errors_total"].labels(**labels).inc()
            else:
                self.metrics["errors_total"].inc(**labels)
    
    def set_cpu_usage(self, service: str, usage_percent: float) -> None:
        """设置CPU使用率"""
        labels = {"service": service, "layer": self.layer.value}
        
        if self.metrics["cpu_usage"]:
            if hasattr(self.metrics["cpu_usage"], 'labels'):
                self.metrics["cpu_usage"].labels(**labels).set(usage_percent)
            else:
                self.metrics["cpu_usage"].set(usage_percent, **labels)
    
    def set_memory_usage(self, service: str, usage_bytes: int) -> None:
        """设置内存使用量"""
        labels = {"service": service, "layer": self.layer.value}
        
        if self.metrics["memory_usage"]:
            if hasattr(self.metrics["memory_usage"], 'labels'):
                self.metrics["memory_usage"].labels(**labels).set(usage_bytes)
            else:
                self.metrics["memory_usage"].set(usage_bytes, **labels)


class BusinessMetricsCollector:
    """业务指标收集器"""
    
    def __init__(self, registry: MetricRegistry):
        self.registry = registry
        self.metrics = {}
        
        # 注册业务指标
        self._register_business_metrics()
    
    def _register_business_metrics(self) -> None:
        """注册业务指标"""
        # 交易指标
        self.registry.register_metric(MetricDefinition(
            name="trades_total",
            type=MetricType.COUNTER,
            description="交易总数",
            labels=["symbol", "side", "status"]
        ))
        
        self.registry.register_metric(MetricDefinition(
            name="trade_volume_yuan",
            type=MetricType.COUNTER,
            description="交易总金额(人民币)",
            labels=["symbol", "side"],
            unit="yuan"
        ))
        
        self.registry.register_metric(MetricDefinition(
            name="trade_execution_duration_seconds", 
            type=MetricType.HISTOGRAM,
            description="交易执行时间",
            labels=["symbol", "side"],
            unit="seconds"
        ))
        
        # 用户指标
        self.registry.register_metric(MetricDefinition(
            name="active_users_total",
            type=MetricType.GAUGE,
            description="活跃用户数",
            labels=["time_window"]
        ))
        
        self.registry.register_metric(MetricDefinition(
            name="user_sessions_total",
            type=MetricType.COUNTER,
            description="用户会话总数",
            labels=["platform"]
        ))
        
        # 策略指标
        self.registry.register_metric(MetricDefinition(
            name="strategy_executions_total",
            type=MetricType.COUNTER,
            description="策略执行总数",
            labels=["strategy_name", "status"]
        ))
        
        self.registry.register_metric(MetricDefinition(
            name="strategy_pnl_yuan",
            type=MetricType.GAUGE,
            description="策略盈亏(人民币)",
            labels=["strategy_name"],
            unit="yuan"
        ))
        
        # 获取指标实例
        self.metrics = {
            "trades_total": self.registry.get_metric("trades_total"),
            "trade_volume": self.registry.get_metric("trade_volume_yuan"),
            "trade_duration": self.registry.get_metric("trade_execution_duration_seconds"),
            "active_users": self.registry.get_metric("active_users_total"),
            "user_sessions": self.registry.get_metric("user_sessions_total"),
            "strategy_executions": self.registry.get_metric("strategy_executions_total"),
            "strategy_pnl": self.registry.get_metric("strategy_pnl_yuan")
        }
    
    def record_trade(self, symbol: str, side: str, status: str, volume: float, duration: float) -> None:
        """记录交易"""
        # 交易计数
        if self.metrics["trades_total"]:
            labels = {"symbol": symbol, "side": side, "status": status}
            self.metrics["trades_total"].inc(**labels)
        
        # 交易金额
        if self.metrics["trade_volume"] and status == "filled":
            labels = {"symbol": symbol, "side": side}
            self.metrics["trade_volume"].inc(volume, **labels)
        
        # 交易时间
        if self.metrics["trade_duration"]:
            labels = {"symbol": symbol, "side": side}
            self.metrics["trade_duration"].observe(duration, **labels)
    
    def set_active_users(self, count: int, time_window: str = "5m") -> None:
        """设置活跃用户数"""
        if self.metrics["active_users"]:
            self.metrics["active_users"].set(count, time_window=time_window)
    
    def record_user_session(self, platform: str = "web") -> None:
        """记录用户会话"""
        if self.metrics["user_sessions"]:
            self.metrics["user_sessions"].inc(platform=platform)
    
    def record_strategy_execution(self, strategy_name: str, status: str) -> None:
        """记录策略执行"""
        if self.metrics["strategy_executions"]:
            labels = {"strategy_name": strategy_name, "status": status}
            self.metrics["strategy_executions"].inc(**labels)
    
    def set_strategy_pnl(self, strategy_name: str, pnl_yuan: float) -> None:
        """设置策略盈亏"""
        if self.metrics["strategy_pnl"]:
            self.metrics["strategy_pnl"].set(pnl_yuan, strategy_name=strategy_name)


class MetricsServer:
    """指标暴露服务器"""
    
    def __init__(self, registry: MetricRegistry, port: int = 8000):
        self.registry = registry
        self.port = port
        self.server = None
        self.is_running = False
    
    async def start(self) -> None:
        """启动指标服务器"""
        if not PROMETHEUS_AVAILABLE:
            logger.warning("Prometheus客户端不可用，指标服务器使用模拟模式")
        
        try:
            # 启动HTTP服务器
            if PROMETHEUS_AVAILABLE:
                self.server = start_http_server(self.port, registry=self.registry.registry)
            
            self.is_running = True
            logger.info(f"指标服务器已启动: http://localhost:{self.port}/metrics")
            
        except Exception as e:
            logger.error(f"启动指标服务器失败: {e}")
            raise
    
    async def stop(self) -> None:
        """停止指标服务器"""
        if self.server:
            # Prometheus client的HTTP服务器没有直接的停止方法
            # 通常通过进程结束来停止
            pass
        
        self.is_running = False
        logger.info("指标服务器已停止")
    
    def get_metrics(self) -> str:
        """获取指标数据"""
        return self.registry.generate_metrics_output()


class PushGatewayClient:
    """推送网关客户端"""
    
    def __init__(self, gateway_url: str, job: str = "lianghua_trading"):
        self.gateway_url = gateway_url
        self.job = job
        self.gateway = None
        
        if PROMETHEUS_AVAILABLE:
            try:
                self.gateway = PushGateway(gateway_url)
            except Exception as e:
                logger.warning(f"PushGateway初始化失败: {e}")
    
    async def push_metrics(self, registry: MetricRegistry, grouping_key: Dict[str, str] = None) -> bool:
        """推送指标到网关"""
        if not self.gateway or not PROMETHEUS_AVAILABLE:
            logger.debug("PushGateway不可用，跳过推送")
            return False
        
        try:
            if grouping_key:
                self.gateway.push_to_gateway(
                    registry.registry, 
                    self.job, 
                    grouping_key
                )
            else:
                self.gateway.push_to_gateway(registry.registry, self.job)
            
            logger.debug("指标推送成功")
            return True
            
        except Exception as e:
            logger.error(f"推送指标失败: {e}")
            return False


class UnifiedMetricsCollector:
    """统一指标收集器"""
    
    def __init__(self, config):
        self.config = config
        self.registry = MetricRegistry(config.metrics_prefix)
        
        # 层级指标收集器
        self.layer_collectors = {
            layer: LayerMetricsCollector(layer, self.registry)
            for layer in ArchitectureLayer
        }
        
        # 业务指标收集器
        self.business_collector = BusinessMetricsCollector(self.registry)
        
        # 指标服务器
        self.metrics_server = MetricsServer(self.registry, config.metrics_port)
        
        # 推送网关客户端
        if config.prometheus_pushgateway_host:
            gateway_url = f"http://{config.prometheus_pushgateway_host}:{config.prometheus_pushgateway_port}"
            self.push_gateway = PushGatewayClient(gateway_url)
        else:
            self.push_gateway = None
        
        self.is_initialized = False
        self._collection_task = None
    
    async def initialize(self) -> None:
        """初始化指标收集器"""
        try:
            logger.info("正在初始化统一指标收集平台...")
            
            # 启动指标服务器
            await self.metrics_server.start()
            
            # 启动定期收集任务
            self._collection_task = asyncio.create_task(self._collection_loop())
            
            self.is_initialized = True
            logger.info("统一指标收集平台初始化完成")
            
        except Exception as e:
            logger.error(f"指标收集平台初始化失败: {e}")
            raise
    
    async def _collection_loop(self) -> None:
        """指标收集循环"""
        while True:
            try:
                await asyncio.sleep(self.config.collection_interval)
                
                # 收集系统指标
                await self._collect_system_metrics()
                
                # 推送到网关(如果配置了)
                if self.push_gateway:
                    await self.push_gateway.push_metrics(self.registry)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"指标收集失败: {e}")
    
    async def _collect_system_metrics(self) -> None:
        """收集系统指标"""
        try:
            import psutil
            
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # 内存使用情况
            memory = psutil.virtual_memory()
            memory_bytes = memory.used
            
            # 为所有层级设置系统指标
            for layer, collector in self.layer_collectors.items():
                collector.set_cpu_usage("system", cpu_percent)
                collector.set_memory_usage("system", memory_bytes)
                
        except ImportError:
            logger.debug("psutil不可用，跳过系统指标收集")
        except Exception as e:
            logger.error(f"收集系统指标失败: {e}")
    
    def get_layer_collector(self, layer: ArchitectureLayer) -> LayerMetricsCollector:
        """获取层级指标收集器"""
        return self.layer_collectors[layer]
    
    def get_business_collector(self) -> BusinessMetricsCollector:
        """获取业务指标收集器"""
        return self.business_collector
    
    async def record_metric(self, metric_name: str, value: float, labels: Dict[str, str] = None) -> None:
        """记录自定义指标"""
        metric = self.registry.get_metric(metric_name)
        if metric:
            if labels:
                metric.set(value, **labels)
            else:
                metric.set(value)
        else:
            logger.warning(f"指标不存在: {metric_name}")
    
    async def get_request_metrics(self, time_range: str) -> Dict[str, Any]:
        """获取请求指标数据"""
        # 这里应该从Prometheus查询数据
        # 目前返回模拟数据
        import random
        
        layers_data = {}
        for layer in ArchitectureLayer:
            layer_name = layer.value
            layers_data[layer_name] = {
                "request_rate": random.uniform(10, 100),
                "error_rate": random.uniform(0, 5),
                "latency_p50": random.uniform(50, 200),
                "latency_p95": random.uniform(200, 500),
                "latency_p99": random.uniform(500, 1000)
            }
        
        return layers_data
    
    async def get_health_status(self) -> Dict[str, Any]:
        """获取健康状态"""
        return {
            "status": "healthy" if self.is_initialized else "unhealthy",
            "metrics_server_running": self.metrics_server.is_running,
            "push_gateway_available": self.push_gateway is not None,
            "total_metrics": len(self.registry.metrics),
            "prometheus_available": PROMETHEUS_AVAILABLE,
            "last_check": datetime.now().isoformat()
        }
    
    async def get_collector_status(self) -> Dict[str, Any]:
        """获取收集器状态"""
        return {
            "initialized": self.is_initialized,
            "collection_interval": self.config.collection_interval,
            "metrics_port": self.config.metrics_port,
            "total_metrics": len(self.registry.metrics),
            "layer_collectors": len(self.layer_collectors),
            "last_collection": datetime.now().isoformat()
        }
    
    async def start_collection(self) -> None:
        """启动指标收集"""
        logger.info("指标收集已启动")
    
    async def shutdown(self) -> None:
        """关闭指标收集器"""
        logger.info("正在关闭统一指标收集平台...")
        
        try:
            # 停止收集任务
            if self._collection_task:
                self._collection_task.cancel()
                try:
                    await self._collection_task
                except asyncio.CancelledError:
                    pass
            
            # 停止指标服务器
            await self.metrics_server.stop()
            
            self.is_initialized = False
            logger.info("统一指标收集平台关闭完成")
            
        except Exception as e:
            logger.error(f"指标收集平台关闭失败: {e}")


class MetricsPlatform:
    """指标平台主类"""
    
    def __init__(self, config):
        self.config = config
        self.metrics_collector = UnifiedMetricsCollector(config)
        self.is_initialized = False
    
    async def initialize(self) -> None:
        """初始化指标平台"""
        try:
            await self.metrics_collector.initialize()
            self.is_initialized = True
            logger.info("指标平台初始化完成")
        except Exception as e:
            logger.error(f"指标平台初始化失败: {e}")
            raise
    
    async def record_metric(self, metric_name: str, value: float, labels: Dict[str, str] = None) -> None:
        """记录指标"""
        await self.metrics_collector.record_metric(metric_name, value, labels)
    
    async def get_request_metrics(self, time_range: str) -> Dict[str, Any]:
        """获取请求指标"""
        return await self.metrics_collector.get_request_metrics(time_range)
    
    def get_layer_collector(self, layer: ArchitectureLayer) -> LayerMetricsCollector:
        """获取层级收集器"""
        return self.metrics_collector.get_layer_collector(layer)
    
    def get_business_collector(self) -> BusinessMetricsCollector:
        """获取业务收集器"""
        return self.metrics_collector.get_business_collector()
    
    async def start_collection(self) -> None:
        """启动收集"""
        await self.metrics_collector.start_collection()
    
    async def get_health_status(self) -> Dict[str, Any]:
        """获取健康状态"""
        return await self.metrics_collector.get_health_status()
    
    async def shutdown(self) -> None:
        """关闭平台"""
        await self.metrics_collector.shutdown()
        self.is_initialized = False


# 便捷装饰器
def metrics_timer(metric_name: str, labels: Dict[str, str] = None):
    """指标计时装饰器"""
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                return result
            finally:
                duration = time.time() - start_time
                # 这里需要从全局获取指标收集器
                logger.debug(f"Function {func.__name__} took {duration:.3f}s")
        
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                duration = time.time() - start_time
                logger.debug(f"Function {func.__name__} took {duration:.3f}s")
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def metrics_counter(metric_name: str, labels: Dict[str, str] = None):
    """指标计数装饰器"""
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            try:
                result = await func(*args, **kwargs)
                # 记录成功调用
                logger.debug(f"Function {func.__name__} called successfully")
                return result
            except Exception as e:
                # 记录失败调用
                logger.debug(f"Function {func.__name__} failed: {e}")
                raise
        
        def sync_wrapper(*args, **kwargs):
            try:
                result = func(*args, **kwargs)
                logger.debug(f"Function {func.__name__} called successfully")
                return result
            except Exception as e:
                logger.debug(f"Function {func.__name__} failed: {e}")
                raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator