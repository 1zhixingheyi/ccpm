"""
Service Layer性能监控器
Purpose: 监控7大业务服务的性能指标，提供性能分析和优化建议
Author: Claude-06-OPT (Service Layer Optimizer)
Created: 2025-08-29

Features:
- 实时性能指标监控
- 性能基线和阈值管理
- 性能异常检测和告警
- 性能趋势分析和报告
"""

import asyncio
import time
import psutil
import threading
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from collections import defaultdict, deque
import statistics
import logging

logger = logging.getLogger(__name__)


class PerformanceLevel(Enum):
    """性能水平枚举"""
    EXCELLENT = "excellent"      # 优秀
    GOOD = "good"               # 良好  
    ACCEPTABLE = "acceptable"    # 可接受
    POOR = "poor"               # 差
    CRITICAL = "critical"        # 严重


@dataclass
class PerformanceMetric:
    """性能指标数据"""
    service_name: str
    metric_name: str
    value: float
    unit: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class PerformanceBaseline:
    """性能基线配置"""
    metric_name: str
    excellent_threshold: float
    good_threshold: float
    acceptable_threshold: float
    poor_threshold: float
    # critical_threshold 由 poor_threshold 以下自动确定


@dataclass
class PerformanceAlert:
    """性能告警"""
    service_name: str
    metric_name: str
    current_value: float
    threshold_value: float
    level: PerformanceLevel
    message: str
    timestamp: datetime = field(default_factory=datetime.now)
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ServicePerformanceSnapshot:
    """服务性能快照"""
    service_name: str
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    response_time: float = 0.0
    throughput: float = 0.0
    error_rate: float = 0.0
    active_connections: int = 0
    queue_length: int = 0
    custom_metrics: Dict[str, float] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    overall_performance: PerformanceLevel = PerformanceLevel.ACCEPTABLE


class PerformanceMonitor:
    """企业级性能监控器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.metrics_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.service_snapshots: Dict[str, ServicePerformanceSnapshot] = {}
        self.performance_baselines: Dict[str, PerformanceBaseline] = {}
        self.active_alerts: List[PerformanceAlert] = []
        self.alert_handlers: List[Callable] = []
        self.monitoring_tasks: Dict[str, asyncio.Task] = {}
        self.collection_interval = config.get('collection_interval', 10)  # 10秒间隔
        self.baseline_window = config.get('baseline_window', 3600)  # 1小时基线窗口
        self.enable_system_monitoring = config.get('enable_system_monitoring', True)
        
        # 初始化默认性能基线
        self._setup_default_baselines()
    
    def _setup_default_baselines(self):
        """设置默认性能基线"""
        # 响应时间基线 (毫秒)
        self.performance_baselines['response_time'] = PerformanceBaseline(
            metric_name='response_time',
            excellent_threshold=50.0,    # < 50ms 优秀
            good_threshold=100.0,        # < 100ms 良好
            acceptable_threshold=500.0,  # < 500ms 可接受
            poor_threshold=1000.0        # < 1000ms 差，>= 1000ms 严重
        )
        
        # CPU使用率基线 (百分比)
        self.performance_baselines['cpu_usage'] = PerformanceBaseline(
            metric_name='cpu_usage',
            excellent_threshold=30.0,    # < 30% 优秀
            good_threshold=60.0,         # < 60% 良好  
            acceptable_threshold=80.0,   # < 80% 可接受
            poor_threshold=90.0          # < 90% 差，>= 90% 严重
        )
        
        # 内存使用率基线 (百分比)
        self.performance_baselines['memory_usage'] = PerformanceBaseline(
            metric_name='memory_usage',
            excellent_threshold=40.0,    # < 40% 优秀
            good_threshold=70.0,         # < 70% 良好
            acceptable_threshold=85.0,   # < 85% 可接受  
            poor_threshold=95.0          # < 95% 差，>= 95% 严重
        )
        
        # 错误率基线 (百分比)
        self.performance_baselines['error_rate'] = PerformanceBaseline(
            metric_name='error_rate',
            excellent_threshold=0.1,     # < 0.1% 优秀
            good_threshold=1.0,          # < 1% 良好
            acceptable_threshold=5.0,    # < 5% 可接受
            poor_threshold=10.0          # < 10% 差，>= 10% 严重
        )
        
        # 吞吐量基线 (请求/秒) - 这里是最小值，越高越好
        self.performance_baselines['throughput'] = PerformanceBaseline(
            metric_name='throughput',
            excellent_threshold=1000.0,  # >= 1000 req/s 优秀
            good_threshold=500.0,        # >= 500 req/s 良好
            acceptable_threshold=100.0,  # >= 100 req/s 可接受
            poor_threshold=50.0          # >= 50 req/s 差，< 50 req/s 严重
        )
    
    async def start_monitoring(self, service_names: Optional[List[str]] = None):
        """开始性能监控"""
        services = service_names or ['all_services']  # 如果没有指定，监控所有服务
        
        for service in services:
            if service in self.monitoring_tasks and not self.monitoring_tasks[service].done():
                continue
                
            if service == 'all_services':
                task = asyncio.create_task(self._monitor_system_performance())
            else:
                task = asyncio.create_task(self._monitor_service_performance(service))
            
            self.monitoring_tasks[service] = task
            logger.info(f"Started performance monitoring for {service}")
    
    async def stop_monitoring(self, service_names: Optional[List[str]] = None):
        """停止性能监控"""
        services = service_names or list(self.monitoring_tasks.keys())
        
        for service in services:
            if service in self.monitoring_tasks:
                self.monitoring_tasks[service].cancel()
                try:
                    await self.monitoring_tasks[service]
                except asyncio.CancelledError:
                    pass
                del self.monitoring_tasks[service]
                logger.info(f"Stopped performance monitoring for {service}")
    
    async def _monitor_system_performance(self):
        """监控系统整体性能"""
        while True:
            try:
                if self.enable_system_monitoring:
                    await self._collect_system_metrics()
                await self._analyze_performance_trends()
                await self._check_performance_alerts()
                await asyncio.sleep(self.collection_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in system performance monitoring: {e}")
                await asyncio.sleep(5)
    
    async def _monitor_service_performance(self, service_name: str):
        """监控单个服务性能"""
        while True:
            try:
                await self._collect_service_metrics(service_name)
                await asyncio.sleep(self.collection_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error monitoring {service_name} performance: {e}")
                await asyncio.sleep(5)
    
    async def _collect_system_metrics(self):
        """收集系统级性能指标"""
        try:
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=1)
            await self.record_metric("system", "cpu_usage", cpu_percent, "percent")
            
            # 内存使用率
            memory = psutil.virtual_memory()
            await self.record_metric("system", "memory_usage", memory.percent, "percent")
            await self.record_metric("system", "memory_available", memory.available / (1024**3), "GB")
            
            # 磁盘使用率
            disk = psutil.disk_usage('/')
            await self.record_metric("system", "disk_usage", disk.percent, "percent")
            
            # 网络I/O
            network = psutil.net_io_counters()
            await self.record_metric("system", "network_bytes_sent", network.bytes_sent, "bytes")
            await self.record_metric("system", "network_bytes_recv", network.bytes_recv, "bytes")
            
            # 进程数量
            process_count = len(psutil.pids())
            await self.record_metric("system", "process_count", process_count, "count")
            
            # 负载均衡 (Unix系统)
            try:
                load_avg = psutil.getloadavg()
                await self.record_metric("system", "load_1m", load_avg[0], "")
                await self.record_metric("system", "load_5m", load_avg[1], "")  
                await self.record_metric("system", "load_15m", load_avg[2], "")
            except AttributeError:
                # Windows系统不支持getloadavg
                pass
            
        except Exception as e:
            logger.error(f"Failed to collect system metrics: {e}")
    
    async def _collect_service_metrics(self, service_name: str):
        """收集单个服务的性能指标"""
        try:
            # 这里应该根据实际服务实现收集指标
            # 现在提供一个基础框架
            
            # 创建或更新服务性能快照
            if service_name not in self.service_snapshots:
                self.service_snapshots[service_name] = ServicePerformanceSnapshot(service_name)
            
            snapshot = self.service_snapshots[service_name]
            
            # 示例：收集基础指标（实际实现应该从服务实例获取）
            # 这里需要与具体的服务集成来获取真实指标
            
            # 模拟指标收集
            import random
            
            # 响应时间 (模拟)
            base_response_time = 50.0
            response_time = base_response_time + random.uniform(-20, 100)
            snapshot.response_time = response_time
            await self.record_metric(service_name, "response_time", response_time, "ms")
            
            # 吞吐量 (模拟)
            base_throughput = 200.0
            throughput = base_throughput + random.uniform(-50, 200)
            snapshot.throughput = max(0, throughput)
            await self.record_metric(service_name, "throughput", snapshot.throughput, "req/s")
            
            # 错误率 (模拟)
            error_rate = random.uniform(0, 2.0)  
            snapshot.error_rate = error_rate
            await self.record_metric(service_name, "error_rate", error_rate, "percent")
            
            # 活跃连接数 (模拟)
            active_connections = random.randint(10, 100)
            snapshot.active_connections = active_connections
            await self.record_metric(service_name, "active_connections", active_connections, "count")
            
            # 队列长度 (模拟)
            queue_length = random.randint(0, 20)
            snapshot.queue_length = queue_length
            await self.record_metric(service_name, "queue_length", queue_length, "count")
            
            # 更新整体性能评级
            snapshot.overall_performance = self._calculate_overall_performance(snapshot)
            snapshot.timestamp = datetime.now()
            
        except Exception as e:
            logger.error(f"Failed to collect metrics for {service_name}: {e}")
    
    async def record_metric(self, service_name: str, metric_name: str, 
                          value: float, unit: str = "", 
                          labels: Optional[Dict[str, str]] = None):
        """记录性能指标"""
        metric = PerformanceMetric(
            service_name=service_name,
            metric_name=metric_name,
            value=value,
            unit=unit,
            labels=labels or {}
        )
        
        # 添加到历史记录
        key = f"{service_name}.{metric_name}"
        self.metrics_history[key].append(metric)
        
        logger.debug(f"Recorded metric: {key}={value}{unit}")
    
    def _calculate_overall_performance(self, snapshot: ServicePerformanceSnapshot) -> PerformanceLevel:
        """计算服务整体性能等级"""
        scores = []
        
        # 评估响应时间
        response_time_score = self._evaluate_metric_performance('response_time', snapshot.response_time)
        scores.append(response_time_score.value)
        
        # 评估错误率
        error_rate_score = self._evaluate_metric_performance('error_rate', snapshot.error_rate)
        scores.append(error_rate_score.value)
        
        # 评估吞吐量 (吞吐量是越高越好)
        throughput_score = self._evaluate_throughput_performance(snapshot.throughput)
        scores.append(throughput_score.value)
        
        # 计算平均分数
        if scores:
            avg_score = statistics.mean([self._performance_level_to_score(PerformanceLevel(score)) for score in scores])
            return self._score_to_performance_level(avg_score)
        
        return PerformanceLevel.ACCEPTABLE
    
    def _evaluate_metric_performance(self, metric_name: str, value: float) -> PerformanceLevel:
        """评估单个指标的性能等级（值越小越好）"""
        if metric_name not in self.performance_baselines:
            return PerformanceLevel.ACCEPTABLE
            
        baseline = self.performance_baselines[metric_name]
        
        if value <= baseline.excellent_threshold:
            return PerformanceLevel.EXCELLENT
        elif value <= baseline.good_threshold:
            return PerformanceLevel.GOOD
        elif value <= baseline.acceptable_threshold:
            return PerformanceLevel.ACCEPTABLE
        elif value <= baseline.poor_threshold:
            return PerformanceLevel.POOR
        else:
            return PerformanceLevel.CRITICAL
    
    def _evaluate_throughput_performance(self, throughput: float) -> PerformanceLevel:
        """评估吞吐量性能等级（值越大越好）"""
        baseline = self.performance_baselines.get('throughput')
        if not baseline:
            return PerformanceLevel.ACCEPTABLE
        
        if throughput >= baseline.excellent_threshold:
            return PerformanceLevel.EXCELLENT
        elif throughput >= baseline.good_threshold:
            return PerformanceLevel.GOOD
        elif throughput >= baseline.acceptable_threshold:
            return PerformanceLevel.ACCEPTABLE
        elif throughput >= baseline.poor_threshold:
            return PerformanceLevel.POOR
        else:
            return PerformanceLevel.CRITICAL
    
    def _performance_level_to_score(self, level: PerformanceLevel) -> float:
        """将性能等级转换为数值分数"""
        score_map = {
            PerformanceLevel.EXCELLENT: 5.0,
            PerformanceLevel.GOOD: 4.0,
            PerformanceLevel.ACCEPTABLE: 3.0,
            PerformanceLevel.POOR: 2.0,
            PerformanceLevel.CRITICAL: 1.0
        }
        return score_map.get(level, 3.0)
    
    def _score_to_performance_level(self, score: float) -> PerformanceLevel:
        """将数值分数转换为性能等级"""
        if score >= 4.5:
            return PerformanceLevel.EXCELLENT
        elif score >= 3.5:
            return PerformanceLevel.GOOD
        elif score >= 2.5:
            return PerformanceLevel.ACCEPTABLE
        elif score >= 1.5:
            return PerformanceLevel.POOR
        else:
            return PerformanceLevel.CRITICAL
    
    async def _analyze_performance_trends(self):
        """分析性能趋势"""
        try:
            # 分析最近的性能趋势
            for service_name, snapshot in self.service_snapshots.items():
                await self._analyze_service_trends(service_name, snapshot)
                
        except Exception as e:
            logger.error(f"Error analyzing performance trends: {e}")
    
    async def _analyze_service_trends(self, service_name: str, snapshot: ServicePerformanceSnapshot):
        """分析单个服务的性能趋势"""
        # 获取最近的指标历史
        response_time_key = f"{service_name}.response_time"
        throughput_key = f"{service_name}.throughput"
        error_rate_key = f"{service_name}.error_rate"
        
        # 分析响应时间趋势
        if response_time_key in self.metrics_history:
            recent_response_times = list(self.metrics_history[response_time_key])[-10:]  # 最近10个数据点
            if len(recent_response_times) >= 5:
                trend = self._calculate_trend([m.value for m in recent_response_times])
                if trend > 0.1:  # 响应时间增长趋势
                    logger.warning(f"{service_name} response time trend is increasing: {trend:.2f}ms/sample")
        
        # 类似地分析其他指标趋势...
    
    def _calculate_trend(self, values: List[float]) -> float:
        """计算数据趋势（线性回归斜率）"""
        if len(values) < 2:
            return 0.0
            
        n = len(values)
        x = list(range(n))
        
        # 计算线性回归斜率
        x_mean = statistics.mean(x)
        y_mean = statistics.mean(values)
        
        numerator = sum((x[i] - x_mean) * (values[i] - y_mean) for i in range(n))
        denominator = sum((x[i] - x_mean) ** 2 for i in range(n))
        
        return numerator / denominator if denominator != 0 else 0.0
    
    async def _check_performance_alerts(self):
        """检查性能告警"""
        current_alerts = []
        
        for service_name, snapshot in self.service_snapshots.items():
            # 检查响应时间告警
            response_time_level = self._evaluate_metric_performance('response_time', snapshot.response_time)
            if response_time_level in [PerformanceLevel.POOR, PerformanceLevel.CRITICAL]:
                alert = PerformanceAlert(
                    service_name=service_name,
                    metric_name='response_time',
                    current_value=snapshot.response_time,
                    threshold_value=self.performance_baselines['response_time'].poor_threshold,
                    level=response_time_level,
                    message=f"Response time is {response_time_level.value}: {snapshot.response_time:.2f}ms"
                )
                current_alerts.append(alert)
            
            # 检查错误率告警
            error_rate_level = self._evaluate_metric_performance('error_rate', snapshot.error_rate)
            if error_rate_level in [PerformanceLevel.POOR, PerformanceLevel.CRITICAL]:
                alert = PerformanceAlert(
                    service_name=service_name,
                    metric_name='error_rate',
                    current_value=snapshot.error_rate,
                    threshold_value=self.performance_baselines['error_rate'].poor_threshold,
                    level=error_rate_level,
                    message=f"Error rate is {error_rate_level.value}: {snapshot.error_rate:.2f}%"
                )
                current_alerts.append(alert)
            
            # 检查吞吐量告警
            throughput_level = self._evaluate_throughput_performance(snapshot.throughput)
            if throughput_level in [PerformanceLevel.POOR, PerformanceLevel.CRITICAL]:
                alert = PerformanceAlert(
                    service_name=service_name,
                    metric_name='throughput',
                    current_value=snapshot.throughput,
                    threshold_value=self.performance_baselines['throughput'].poor_threshold,
                    level=throughput_level,
                    message=f"Throughput is {throughput_level.value}: {snapshot.throughput:.2f} req/s"
                )
                current_alerts.append(alert)
        
        # 更新活跃告警并触发告警处理
        new_alerts = [alert for alert in current_alerts if alert not in self.active_alerts]
        self.active_alerts = current_alerts
        
        # 处理新告警
        for alert in new_alerts:
            await self._handle_performance_alert(alert)
    
    async def _handle_performance_alert(self, alert: PerformanceAlert):
        """处理性能告警"""
        logger.warning(f"Performance alert: {alert.service_name}.{alert.metric_name} - {alert.message}")
        
        # 调用注册的告警处理器
        for handler in self.alert_handlers:
            try:
                await handler(alert)
            except Exception as e:
                logger.error(f"Error in alert handler: {e}")
    
    def add_alert_handler(self, handler: Callable[[PerformanceAlert], None]):
        """添加告警处理器"""
        self.alert_handlers.append(handler)
    
    def set_performance_baseline(self, metric_name: str, baseline: PerformanceBaseline):
        """设置性能基线"""
        self.performance_baselines[metric_name] = baseline
        logger.info(f"Updated performance baseline for {metric_name}")
    
    async def get_service_performance(self, service_name: str) -> Optional[ServicePerformanceSnapshot]:
        """获取服务性能快照"""
        return self.service_snapshots.get(service_name)
    
    async def get_all_services_performance(self) -> Dict[str, ServicePerformanceSnapshot]:
        """获取所有服务的性能快照"""
        return self.service_snapshots.copy()
    
    async def get_metric_history(self, service_name: str, metric_name: str, 
                                limit: int = 100) -> List[PerformanceMetric]:
        """获取指标历史数据"""
        key = f"{service_name}.{metric_name}"
        if key not in self.metrics_history:
            return []
        
        history = list(self.metrics_history[key])
        return history[-limit:] if len(history) > limit else history
    
    async def get_performance_summary(self) -> Dict[str, Any]:
        """获取性能监控摘要"""
        total_services = len(self.service_snapshots)
        excellent_services = sum(1 for s in self.service_snapshots.values() 
                               if s.overall_performance == PerformanceLevel.EXCELLENT)
        good_services = sum(1 for s in self.service_snapshots.values() 
                           if s.overall_performance == PerformanceLevel.GOOD)
        poor_services = sum(1 for s in self.service_snapshots.values() 
                           if s.overall_performance in [PerformanceLevel.POOR, PerformanceLevel.CRITICAL])
        
        # 系统级性能指标
        system_metrics = {}
        system_keys = ['system.cpu_usage', 'system.memory_usage', 'system.disk_usage']
        for key in system_keys:
            if key in self.metrics_history and self.metrics_history[key]:
                latest_metric = list(self.metrics_history[key])[-1]
                system_metrics[key.split('.')[1]] = latest_metric.value
        
        return {
            "total_services": total_services,
            "excellent_services": excellent_services,
            "good_services": good_services,
            "poor_services": poor_services,
            "active_alerts": len(self.active_alerts),
            "monitoring_tasks": len(self.monitoring_tasks),
            "system_metrics": system_metrics,
            "collection_interval": self.collection_interval,
            "last_updated": datetime.now().isoformat()
        }