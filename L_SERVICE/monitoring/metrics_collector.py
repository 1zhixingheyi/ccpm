"""
Service Layer指标收集器
Purpose: 收集和聚合服务层各个服务的性能指标和业务指标
Author: Claude-06-OPT (Service Layer Optimizer)
Created: 2025-08-29

Features:
- Prometheus指标集成
- 自定义业务指标收集
- 指标聚合和存储
- 实时指标查询API
"""

import time
import asyncio
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import logging
from contextlib import asynccontextmanager

try:
    from prometheus_client import Counter, Histogram, Gauge, Info, start_http_server
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    logging.warning("Prometheus client not available. Metrics will be collected in memory only.")

logger = logging.getLogger(__name__)


class MetricType(Enum):
    """指标类型枚举"""
    COUNTER = "counter"          # 计数器：只增不减，如请求总数
    GAUGE = "gauge"             # 仪表盘：可增可减，如内存使用量
    HISTOGRAM = "histogram"      # 直方图：观察值分布，如响应时间
    INFO = "info"               # 信息：元数据信息


@dataclass
class Metric:
    """指标数据类"""
    name: str
    metric_type: MetricType
    value: float
    labels: Dict[str, str] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    description: str = ""


@dataclass
class ServiceMetrics:
    """服务指标汇总"""
    service_name: str
    request_count: int = 0
    error_count: int = 0
    avg_response_time: float = 0.0
    active_connections: int = 0
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    custom_metrics: Dict[str, float] = field(default_factory=dict)
    last_updated: datetime = field(default_factory=datetime.now)


class MetricsCollector:
    """企业级服务指标收集器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.service_metrics: Dict[str, ServiceMetrics] = {}
        self.metrics_history: List[Metric] = []
        self.prometheus_metrics: Dict[str, Any] = {}
        self.collection_interval = config.get('collection_interval', 30)  # 30秒收集间隔
        self.metrics_retention_hours = config.get('retention_hours', 24)  # 24小时数据保留
        self._collection_task: Optional[asyncio.Task] = None
        
        # 初始化Prometheus指标
        if PROMETHEUS_AVAILABLE and config.get('enable_prometheus', True):
            self._init_prometheus_metrics()
            self._start_prometheus_server()
    
    def _init_prometheus_metrics(self):
        """初始化Prometheus指标"""
        try:
            # 服务请求指标
            self.prometheus_metrics['requests_total'] = Counter(
                'service_requests_total',
                'Total service requests',
                ['service', 'method', 'status']
            )
            
            # 服务响应时间指标
            self.prometheus_metrics['request_duration'] = Histogram(
                'service_request_duration_seconds',
                'Service request duration',
                ['service', 'method']
            )
            
            # 活跃连接数指标
            self.prometheus_metrics['active_connections'] = Gauge(
                'service_active_connections',
                'Active service connections',
                ['service']
            )
            
            # 服务健康状态指标
            self.prometheus_metrics['service_health'] = Gauge(
                'service_health_status',
                'Service health status (1=healthy, 0=unhealthy)',
                ['service']
            )
            
            # 业务指标
            self.prometheus_metrics['trading_volume'] = Gauge(
                'trading_volume_total',
                'Total trading volume',
                ['symbol', 'side']
            )
            
            self.prometheus_metrics['strategy_signals'] = Counter(
                'strategy_signals_total',
                'Total strategy signals generated',
                ['strategy_id', 'signal_type']
            )
            
            self.prometheus_metrics['risk_violations'] = Counter(
                'risk_violations_total', 
                'Total risk violations',
                ['violation_type', 'severity']
            )
            
            logger.info("Prometheus metrics initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Prometheus metrics: {e}")
    
    def _start_prometheus_server(self):
        """启动Prometheus指标服务器"""
        try:
            port = self.config.get('prometheus_port', 8000)
            start_http_server(port)
            logger.info(f"Prometheus metrics server started on port {port}")
        except Exception as e:
            logger.error(f"Failed to start Prometheus server: {e}")
    
    async def start_collection(self):
        """启动指标收集任务"""
        if self._collection_task is None or self._collection_task.done():
            self._collection_task = asyncio.create_task(self._collection_loop())
            logger.info("Metrics collection started")
    
    async def stop_collection(self):
        """停止指标收集任务"""
        if self._collection_task and not self._collection_task.done():
            self._collection_task.cancel()
            try:
                await self._collection_task
            except asyncio.CancelledError:
                pass
            logger.info("Metrics collection stopped")
    
    async def _collection_loop(self):
        """指标收集循环"""
        while True:
            try:
                await self._collect_system_metrics()
                await self._cleanup_old_metrics()
                await asyncio.sleep(self.collection_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in metrics collection loop: {e}")
                await asyncio.sleep(5)  # 出错时等待5秒再重试
    
    async def _collect_system_metrics(self):
        """收集系统级指标"""
        try:
            import psutil
            
            # CPU使用率
            cpu_usage = psutil.cpu_percent(interval=1)
            await self.record_metric("system_cpu_usage", cpu_usage, MetricType.GAUGE)
            
            # 内存使用率
            memory = psutil.virtual_memory()
            await self.record_metric("system_memory_usage", memory.percent, MetricType.GAUGE)
            
            # 磁盘使用率
            disk = psutil.disk_usage('/')
            await self.record_metric("system_disk_usage", disk.percent, MetricType.GAUGE)
            
        except ImportError:
            logger.warning("psutil not available, system metrics collection disabled")
        except Exception as e:
            logger.error(f"Failed to collect system metrics: {e}")
    
    async def _cleanup_old_metrics(self):
        """清理过期指标数据"""
        cutoff_time = datetime.now() - timedelta(hours=self.metrics_retention_hours)
        self.metrics_history = [
            metric for metric in self.metrics_history 
            if metric.timestamp > cutoff_time
        ]
    
    async def record_metric(self, name: str, value: float, metric_type: MetricType,
                           labels: Optional[Dict[str, str]] = None, 
                           description: str = ""):
        """记录指标"""
        labels = labels or {}
        
        # 创建指标对象
        metric = Metric(
            name=name,
            metric_type=metric_type,
            value=value,
            labels=labels,
            description=description
        )
        
        # 添加到历史记录
        self.metrics_history.append(metric)
        
        # 更新Prometheus指标
        await self._update_prometheus_metric(metric)
        
        logger.debug(f"Recorded metric: {name}={value}, labels={labels}")
    
    async def _update_prometheus_metric(self, metric: Metric):
        """更新Prometheus指标"""
        if not PROMETHEUS_AVAILABLE or metric.name not in self.prometheus_metrics:
            return
            
        try:
            prom_metric = self.prometheus_metrics[metric.name]
            
            if metric.metric_type == MetricType.COUNTER:
                if hasattr(prom_metric, 'labels'):
                    prom_metric.labels(**metric.labels).inc(metric.value)
                else:
                    prom_metric.inc(metric.value)
            elif metric.metric_type == MetricType.GAUGE:
                if hasattr(prom_metric, 'labels'):
                    prom_metric.labels(**metric.labels).set(metric.value)
                else:
                    prom_metric.set(metric.value)
            elif metric.metric_type == MetricType.HISTOGRAM:
                if hasattr(prom_metric, 'labels'):
                    prom_metric.labels(**metric.labels).observe(metric.value)
                else:
                    prom_metric.observe(metric.value)
                    
        except Exception as e:
            logger.error(f"Failed to update Prometheus metric {metric.name}: {e}")
    
    @asynccontextmanager
    async def measure_time(self, metric_name: str, labels: Optional[Dict[str, str]] = None):
        """测量代码执行时间的上下文管理器"""
        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            await self.record_metric(
                f"{metric_name}_duration_seconds", 
                duration, 
                MetricType.HISTOGRAM,
                labels
            )
    
    async def increment_counter(self, metric_name: str, 
                              labels: Optional[Dict[str, str]] = None,
                              value: float = 1.0):
        """递增计数器指标"""
        await self.record_metric(metric_name, value, MetricType.COUNTER, labels)
    
    async def set_gauge(self, metric_name: str, value: float,
                       labels: Optional[Dict[str, str]] = None):
        """设置仪表盘指标"""
        await self.record_metric(metric_name, value, MetricType.GAUGE, labels)
    
    async def observe_histogram(self, metric_name: str, value: float,
                              labels: Optional[Dict[str, str]] = None):
        """观察直方图指标"""
        await self.record_metric(metric_name, value, MetricType.HISTOGRAM, labels)
    
    async def update_service_metrics(self, service_name: str, 
                                   metrics_data: Dict[str, Any]):
        """更新服务指标汇总"""
        if service_name not in self.service_metrics:
            self.service_metrics[service_name] = ServiceMetrics(service_name=service_name)
        
        service_metrics = self.service_metrics[service_name]
        
        # 更新基础指标
        for key, value in metrics_data.items():
            if hasattr(service_metrics, key):
                setattr(service_metrics, key, value)
            else:
                service_metrics.custom_metrics[key] = value
        
        service_metrics.last_updated = datetime.now()
    
    async def get_service_metrics(self, service_name: str) -> Optional[ServiceMetrics]:
        """获取服务指标"""
        return self.service_metrics.get(service_name)
    
    async def get_all_service_metrics(self) -> Dict[str, ServiceMetrics]:
        """获取所有服务指标"""
        return self.service_metrics.copy()
    
    async def query_metrics(self, metric_name: str, 
                          start_time: Optional[datetime] = None,
                          end_time: Optional[datetime] = None,
                          labels: Optional[Dict[str, str]] = None) -> List[Metric]:
        """查询历史指标数据"""
        start_time = start_time or (datetime.now() - timedelta(hours=1))
        end_time = end_time or datetime.now()
        
        filtered_metrics = []
        for metric in self.metrics_history:
            if (metric.name == metric_name and 
                start_time <= metric.timestamp <= end_time):
                
                # 检查标签过滤
                if labels:
                    if all(metric.labels.get(k) == v for k, v in labels.items()):
                        filtered_metrics.append(metric)
                else:
                    filtered_metrics.append(metric)
        
        return sorted(filtered_metrics, key=lambda m: m.timestamp)
    
    async def get_metrics_summary(self) -> Dict[str, Any]:
        """获取指标概要统计"""
        total_metrics = len(self.metrics_history)
        service_count = len(self.service_metrics)
        
        # 计算最近1小时的指标统计
        one_hour_ago = datetime.now() - timedelta(hours=1)
        recent_metrics = [
            m for m in self.metrics_history 
            if m.timestamp > one_hour_ago
        ]
        
        return {
            "total_metrics": total_metrics,
            "recent_metrics_count": len(recent_metrics),
            "monitored_services": service_count,
            "collection_interval": self.collection_interval,
            "retention_hours": self.metrics_retention_hours,
            "prometheus_enabled": PROMETHEUS_AVAILABLE,
            "last_collection": datetime.now().isoformat()
        }


# 监控装饰器
def monitored_service(service_name: str, metrics_collector: MetricsCollector):
    """服务监控装饰器"""
    def decorator(func: Callable):
        async def async_wrapper(*args, **kwargs):
            method_name = func.__name__
            labels = {"service": service_name, "method": method_name}
            
            # 记录请求开始
            await metrics_collector.increment_counter("requests_total", labels)
            
            start_time = time.time()
            try:
                # 执行被装饰的方法
                result = await func(*args, **kwargs)
                
                # 记录成功
                success_labels = {**labels, "status": "success"}
                await metrics_collector.increment_counter("requests_total", success_labels)
                
                return result
                
            except Exception as e:
                # 记录失败
                error_labels = {**labels, "status": "error", "error_type": type(e).__name__}
                await metrics_collector.increment_counter("requests_total", error_labels)
                raise
                
            finally:
                # 记录执行时间
                duration = time.time() - start_time
                await metrics_collector.observe_histogram("request_duration", duration, labels)
        
        def sync_wrapper(*args, **kwargs):
            # 对于同步函数的包装
            return func(*args, **kwargs)
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator