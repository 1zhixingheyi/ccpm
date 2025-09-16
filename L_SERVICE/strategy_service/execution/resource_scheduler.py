"""
智能资源调度系统
================

智能资源调度器，实现动态资源分配、负载均衡和性能优化

核心功能:
- 动态资源分配和回收
- 多维度负载均衡算法
- 实时性能监控和预警
- 自适应调度策略
- 资源使用优化

作者: 量化策略开发团队
版本: v1.0
创建时间: 2025-08-31
"""

import asyncio
import time
import psutil
from typing import Dict, List, Optional, Set, Any, Tuple, NamedTuple
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import deque, defaultdict
import statistics
import threading
from contextlib import asynccontextmanager

from L_SERVICE.strategy_service.execution.async_execution_engine import ExecutionPriority, ExecutionTask, ResourcePool
from shared.utils.monitoring import PerformanceMonitor
from shared.utils.exceptions import ResourceSchedulerError, ResourceExhaustionError


class LoadBalanceStrategy(Enum):
    """负载均衡策略"""
    ROUND_ROBIN = "round_robin"          # 轮询
    WEIGHTED_ROUND_ROBIN = "weighted_rr" # 加权轮询
    LEAST_CONNECTIONS = "least_conn"     # 最少连接
    RESOURCE_BASED = "resource_based"    # 基于资源使用率
    PRIORITY_WEIGHTED = "priority_weighted" # 优先级加权
    ADAPTIVE = "adaptive"                # 自适应策略


class ResourceType(Enum):
    """资源类型"""
    CPU = "cpu"
    MEMORY = "memory"
    NETWORK = "network"
    DISK_IO = "disk_io"
    STRATEGY_SLOTS = "strategy_slots"


@dataclass
class ResourceMetrics:
    """资源使用指标"""
    cpu_percent: float = 0.0
    memory_percent: float = 0.0
    memory_mb: float = 0.0
    disk_io_percent: float = 0.0
    network_io_mbps: float = 0.0
    active_strategies: int = 0
    timestamp: float = field(default_factory=time.time)


@dataclass
class WorkerNode:
    """工作节点 (可以是进程、线程池或协程池)"""
    node_id: str
    node_type: str = "thread_pool"
    max_capacity: int = 10
    current_load: int = 0
    weight: float = 1.0
    health_score: float = 100.0
    last_updated: float = field(default_factory=time.time)
    resource_metrics: ResourceMetrics = field(default_factory=ResourceMetrics)
    assigned_strategies: Set[str] = field(default_factory=set)
    avg_execution_time: float = 0.0
    success_rate: float = 100.0


class ResourceWindow:
    """资源使用滑动窗口"""
    
    def __init__(self, window_size: int = 60):
        self.window_size = window_size
        self.metrics: deque[ResourceMetrics] = deque(maxlen=window_size)
        self._lock = threading.Lock()
    
    def add_metric(self, metric: ResourceMetrics) -> None:
        """添加指标数据"""
        with self._lock:
            self.metrics.append(metric)
    
    def get_average_metrics(self) -> Optional[ResourceMetrics]:
        """获取平均指标"""
        with self._lock:
            if not self.metrics:
                return None
            
            return ResourceMetrics(
                cpu_percent=statistics.mean(m.cpu_percent for m in self.metrics),
                memory_percent=statistics.mean(m.memory_percent for m in self.metrics),
                memory_mb=statistics.mean(m.memory_mb for m in self.metrics),
                disk_io_percent=statistics.mean(m.disk_io_percent for m in self.metrics),
                network_io_mbps=statistics.mean(m.network_io_mbps for m in self.metrics),
                active_strategies=int(statistics.mean(m.active_strategies for m in self.metrics))
            )
    
    def get_trend(self, metric_name: str) -> Tuple[float, str]:
        """获取指标趋势"""
        with self._lock:
            if len(self.metrics) < 2:
                return 0.0, "stable"
            
            values = [getattr(m, metric_name) for m in self.metrics if hasattr(m, metric_name)]
            if len(values) < 2:
                return 0.0, "stable"
            
            # 计算线性趋势
            n = len(values)
            x = list(range(n))
            
            # 简单线性回归计算斜率
            x_mean = statistics.mean(x)
            y_mean = statistics.mean(values)
            
            numerator = sum((x[i] - x_mean) * (values[i] - y_mean) for i in range(n))
            denominator = sum((x[i] - x_mean) ** 2 for i in range(n))
            
            if denominator == 0:
                return 0.0, "stable"
            
            slope = numerator / denominator
            
            # 判断趋势
            if slope > 0.1:
                return slope, "increasing"
            elif slope < -0.1:
                return slope, "decreasing"
            else:
                return slope, "stable"


class IntelligentResourceScheduler:
    """智能资源调度器"""
    
    def __init__(
        self,
        load_balance_strategy: LoadBalanceStrategy = LoadBalanceStrategy.ADAPTIVE,
        max_nodes: int = 10,
        resource_threshold: Dict[ResourceType, float] = None
    ):
        """初始化资源调度器"""
        self.load_balance_strategy = load_balance_strategy
        self.max_nodes = max_nodes
        self.resource_threshold = resource_threshold or {
            ResourceType.CPU: 80.0,
            ResourceType.MEMORY: 85.0,
            ResourceType.DISK_IO: 90.0,
            ResourceType.NETWORK: 85.0,
            ResourceType.STRATEGY_SLOTS: 90.0
        }
        
        self.logger = logging.getLogger(__name__)
        
        # 工作节点管理
        self._worker_nodes: Dict[str, WorkerNode] = {}
        self._node_counter = 0
        self._node_lock = asyncio.Lock()
        
        # 资源监控
        self._resource_window = ResourceWindow(window_size=120)  # 2分钟窗口
        self._performance_monitor = PerformanceMonitor()
        
        # 调度统计
        self._scheduling_stats = {
            "total_scheduled": 0,
            "successful_scheduled": 0,
            "failed_scheduled": 0,
            "load_balance_switches": 0,
            "resource_scaling_events": 0
        }
        
        # 控制标志
        self._running = False
        self._monitoring_task: Optional[asyncio.Task] = None
        
        # 自适应参数
        self._adaptive_params = {
            "cpu_weight": 0.3,
            "memory_weight": 0.3,
            "load_weight": 0.2,
            "performance_weight": 0.2,
            "adjustment_rate": 0.1
        }
        
    async def start(self) -> None:
        """启动资源调度器"""
        if self._running:
            return
            
        self._running = True
        
        # 初始化默认工作节点
        await self._initialize_default_nodes()
        
        # 启动监控任务
        self._monitoring_task = asyncio.create_task(
            self._monitoring_loop(),
            name="resource_scheduler_monitor"
        )
        
        self.logger.info("智能资源调度器已启动")
    
    async def stop(self) -> None:
        """停止资源调度器"""
        if not self._running:
            return
            
        self._running = False
        
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("智能资源调度器已停止")
    
    async def schedule_strategy(
        self,
        strategy_id: str,
        task: ExecutionTask,
        constraints: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """调度策略到最优工作节点"""
        try:
            self._scheduling_stats["total_scheduled"] += 1
            
            # 获取最优节点
            best_node = await self._find_best_node(task, constraints)
            if not best_node:
                # 尝试创建新节点
                best_node = await self._create_new_node_if_needed(task)
                
            if not best_node:
                self.logger.error(f"无法为策略 {strategy_id} 找到合适的工作节点")
                self._scheduling_stats["failed_scheduled"] += 1
                return None
            
            # 分配策略到节点
            await self._assign_strategy_to_node(strategy_id, best_node, task)
            
            self._scheduling_stats["successful_scheduled"] += 1
            self.logger.debug(f"策略 {strategy_id} 已调度到节点 {best_node.node_id}")
            
            return best_node.node_id
            
        except Exception as e:
            self.logger.error(f"策略调度失败: {e}")
            self._scheduling_stats["failed_scheduled"] += 1
            return None
    
    async def release_strategy(self, strategy_id: str, node_id: str) -> None:
        """释放策略占用的资源"""
        async with self._node_lock:
            if node_id in self._worker_nodes:
                node = self._worker_nodes[node_id]
                if strategy_id in node.assigned_strategies:
                    node.assigned_strategies.remove(strategy_id)
                    node.current_load = max(0, node.current_load - 1)
                    node.last_updated = time.time()
                    
                    self.logger.debug(f"策略 {strategy_id} 已从节点 {node_id} 释放")
    
    async def update_strategy_performance(
        self, 
        strategy_id: str, 
        node_id: str, 
        execution_time: float, 
        success: bool
    ) -> None:
        """更新策略执行性能数据"""
        async with self._node_lock:
            if node_id in self._worker_nodes:
                node = self._worker_nodes[node_id]
                
                # 更新平均执行时间
                if node.avg_execution_time == 0:
                    node.avg_execution_time = execution_time
                else:
                    # 指数移动平均
                    alpha = 0.2
                    node.avg_execution_time = (
                        alpha * execution_time + 
                        (1 - alpha) * node.avg_execution_time
                    )
                
                # 更新成功率
                # 这里简化处理，实际应该维护成功失败计数
                if success:
                    node.success_rate = min(100.0, node.success_rate + 0.1)
                else:
                    node.success_rate = max(0.0, node.success_rate - 0.5)
                
                # 更新健康评分
                await self._update_node_health(node)
    
    def get_scheduling_stats(self) -> Dict[str, Any]:
        """获取调度统计信息"""
        stats = self._scheduling_stats.copy()
        
        # 添加实时统计
        stats["active_nodes"] = len(self._worker_nodes)
        stats["total_capacity"] = sum(node.max_capacity for node in self._worker_nodes.values())
        stats["current_load"] = sum(node.current_load for node in self._worker_nodes.values())
        stats["average_health"] = statistics.mean(
            node.health_score for node in self._worker_nodes.values()
        ) if self._worker_nodes else 0
        
        return stats
    
    def get_node_status(self) -> List[Dict[str, Any]]:
        """获取所有工作节点状态"""
        return [
            {
                "node_id": node.node_id,
                "node_type": node.node_type,
                "capacity": node.max_capacity,
                "current_load": node.current_load,
                "load_percent": (node.current_load / node.max_capacity * 100) if node.max_capacity > 0 else 0,
                "weight": node.weight,
                "health_score": node.health_score,
                "avg_execution_time": node.avg_execution_time,
                "success_rate": node.success_rate,
                "active_strategies": len(node.assigned_strategies),
                "resource_metrics": {
                    "cpu_percent": node.resource_metrics.cpu_percent,
                    "memory_percent": node.resource_metrics.memory_percent,
                    "memory_mb": node.resource_metrics.memory_mb
                }
            }
            for node in self._worker_nodes.values()
        ]
    
    async def _initialize_default_nodes(self) -> None:
        """初始化默认工作节点"""
        # 创建基于CPU核心数的默认节点
        cpu_cores = psutil.cpu_count()
        default_node_count = min(cpu_cores, 4)  # 最多4个默认节点
        
        for i in range(default_node_count):
            node = WorkerNode(
                node_id=f"default_node_{i}",
                node_type="thread_pool",
                max_capacity=20,  # 每个节点最多20个并发策略
                weight=1.0
            )
            self._worker_nodes[node.node_id] = node
        
        self.logger.info(f"已初始化 {default_node_count} 个默认工作节点")
    
    async def _find_best_node(
        self, 
        task: ExecutionTask, 
        constraints: Optional[Dict[str, Any]]
    ) -> Optional[WorkerNode]:
        """找到最佳工作节点"""
        async with self._node_lock:
            available_nodes = [
                node for node in self._worker_nodes.values()
                if node.current_load < node.max_capacity and node.health_score > 50
            ]
            
            if not available_nodes:
                return None
            
            # 根据负载均衡策略选择节点
            if self.load_balance_strategy == LoadBalanceStrategy.ROUND_ROBIN:
                return self._select_round_robin(available_nodes)
            elif self.load_balance_strategy == LoadBalanceStrategy.LEAST_CONNECTIONS:
                return self._select_least_connections(available_nodes)
            elif self.load_balance_strategy == LoadBalanceStrategy.RESOURCE_BASED:
                return self._select_resource_based(available_nodes)
            elif self.load_balance_strategy == LoadBalanceStrategy.PRIORITY_WEIGHTED:
                return self._select_priority_weighted(available_nodes, task.priority)
            elif self.load_balance_strategy == LoadBalanceStrategy.ADAPTIVE:
                return await self._select_adaptive(available_nodes, task)
            else:
                return available_nodes[0]  # 默认选择第一个
    
    def _select_round_robin(self, nodes: List[WorkerNode]) -> WorkerNode:
        """轮询选择"""
        self._node_counter = (self._node_counter + 1) % len(nodes)
        return nodes[self._node_counter]
    
    def _select_least_connections(self, nodes: List[WorkerNode]) -> WorkerNode:
        """最少连接选择"""
        return min(nodes, key=lambda node: node.current_load)
    
    def _select_resource_based(self, nodes: List[WorkerNode]) -> WorkerNode:
        """基于资源使用率选择"""
        def resource_score(node: WorkerNode) -> float:
            metrics = node.resource_metrics
            # 计算综合资源使用率 (越低越好)
            return (
                metrics.cpu_percent * 0.4 + 
                metrics.memory_percent * 0.4 + 
                (node.current_load / node.max_capacity * 100) * 0.2
            )
        
        return min(nodes, key=resource_score)
    
    def _select_priority_weighted(
        self, 
        nodes: List[WorkerNode], 
        priority: ExecutionPriority
    ) -> WorkerNode:
        """优先级加权选择"""
        # 高优先级任务倾向于选择性能更好的节点
        priority_weights = {
            ExecutionPriority.CRITICAL: 2.0,
            ExecutionPriority.HIGH: 1.5,
            ExecutionPriority.NORMAL: 1.0,
            ExecutionPriority.LOW: 0.5
        }
        
        weight_factor = priority_weights.get(priority, 1.0)
        
        def weighted_score(node: WorkerNode) -> float:
            base_score = node.health_score * node.weight
            load_penalty = (node.current_load / node.max_capacity) * 50
            return (base_score - load_penalty) * weight_factor
        
        return max(nodes, key=weighted_score)
    
    async def _select_adaptive(
        self, 
        nodes: List[WorkerNode], 
        task: ExecutionTask
    ) -> WorkerNode:
        """自适应选择策略"""
        def adaptive_score(node: WorkerNode) -> float:
            params = self._adaptive_params
            
            # CPU使用率因子 (越低越好)
            cpu_factor = (100 - node.resource_metrics.cpu_percent) / 100
            
            # 内存使用率因子 (越低越好)
            memory_factor = (100 - node.resource_metrics.memory_percent) / 100
            
            # 负载因子 (越低越好)
            load_factor = (node.max_capacity - node.current_load) / node.max_capacity
            
            # 性能因子 (成功率和执行时间)
            perf_factor = node.success_rate / 100
            if node.avg_execution_time > 0:
                perf_factor *= 1.0 / (1 + node.avg_execution_time / 1000)  # 执行时间越短越好
            
            # 综合评分
            score = (
                cpu_factor * params["cpu_weight"] +
                memory_factor * params["memory_weight"] +
                load_factor * params["load_weight"] +
                perf_factor * params["performance_weight"]
            ) * node.weight
            
            return score
        
        return max(nodes, key=adaptive_score)
    
    async def _create_new_node_if_needed(self, task: ExecutionTask) -> Optional[WorkerNode]:
        """根据需要创建新工作节点"""
        if len(self._worker_nodes) >= self.max_nodes:
            return None
        
        # 检查是否真的需要新节点
        avg_load = statistics.mean(
            node.current_load / node.max_capacity 
            for node in self._worker_nodes.values()
        ) if self._worker_nodes else 1.0
        
        if avg_load < 0.8:  # 平均负载不到80%，不创建新节点
            return None
        
        # 创建新节点
        node_id = f"dynamic_node_{int(time.time())}"
        new_node = WorkerNode(
            node_id=node_id,
            node_type="thread_pool",
            max_capacity=15,  # 动态节点容量稍小
            weight=0.8  # 动态节点权重稍低
        )
        
        async with self._node_lock:
            self._worker_nodes[node_id] = new_node
        
        self._scheduling_stats["resource_scaling_events"] += 1
        self.logger.info(f"创建新工作节点: {node_id}")
        
        return new_node
    
    async def _assign_strategy_to_node(
        self, 
        strategy_id: str, 
        node: WorkerNode, 
        task: ExecutionTask
    ) -> None:
        """分配策略到工作节点"""
        async with self._node_lock:
            node.assigned_strategies.add(strategy_id)
            node.current_load += 1
            node.last_updated = time.time()
    
    async def _update_node_health(self, node: WorkerNode) -> None:
        """更新节点健康评分"""
        # 基于多个因子计算健康评分
        health_factors = []
        
        # 成功率因子
        health_factors.append(node.success_rate)
        
        # 资源使用因子
        resource_health = 100 - max(
            node.resource_metrics.cpu_percent,
            node.resource_metrics.memory_percent
        )
        health_factors.append(max(0, resource_health))
        
        # 负载因子
        load_health = (1 - node.current_load / node.max_capacity) * 100
        health_factors.append(load_health)
        
        # 响应时间因子
        if node.avg_execution_time > 0:
            # 假设理想执行时间为100ms
            time_health = max(0, 100 - (node.avg_execution_time - 100) / 10)
            health_factors.append(min(100, time_health))
        
        # 计算加权平均健康评分
        node.health_score = statistics.mean(health_factors)
        
        # 平滑更新
        if hasattr(node, '_prev_health'):
            alpha = 0.3
            node.health_score = alpha * node.health_score + (1 - alpha) * node._prev_health
        
        node._prev_health = node.health_score
    
    async def _monitoring_loop(self) -> None:
        """资源监控循环"""
        while self._running:
            try:
                # 收集系统资源指标
                current_metrics = ResourceMetrics(
                    cpu_percent=psutil.cpu_percent(),
                    memory_percent=psutil.virtual_memory().percent,
                    memory_mb=psutil.virtual_memory().used / 1024 / 1024,
                    disk_io_percent=0.0,  # 简化处理
                    network_io_mbps=0.0,  # 简化处理
                    active_strategies=sum(len(node.assigned_strategies) for node in self._worker_nodes.values())
                )
                
                self._resource_window.add_metric(current_metrics)
                
                # 更新节点资源指标
                async with self._node_lock:
                    for node in self._worker_nodes.values():
                        node.resource_metrics = current_metrics
                        await self._update_node_health(node)
                
                # 检查资源警告
                await self._check_resource_warnings(current_metrics)
                
                # 自适应调整
                await self._adaptive_adjustment()
                
                await asyncio.sleep(5)  # 每5秒监控一次
                
            except Exception as e:
                self.logger.error(f"资源监控异常: {e}")
                await asyncio.sleep(5)
    
    async def _check_resource_warnings(self, metrics: ResourceMetrics) -> None:
        """检查资源警告"""
        if metrics.cpu_percent > self.resource_threshold[ResourceType.CPU]:
            self.logger.warning(f"CPU使用率过高: {metrics.cpu_percent:.1f}%")
        
        if metrics.memory_percent > self.resource_threshold[ResourceType.MEMORY]:
            self.logger.warning(f"内存使用率过高: {metrics.memory_percent:.1f}%")
        
        # 检查节点负载
        overloaded_nodes = [
            node for node in self._worker_nodes.values()
            if node.current_load / node.max_capacity > 0.9
        ]
        
        if overloaded_nodes:
            node_ids = [node.node_id for node in overloaded_nodes]
            self.logger.warning(f"节点负载过高: {node_ids}")
    
    async def _adaptive_adjustment(self) -> None:
        """自适应参数调整"""
        # 获取最近的性能趋势
        avg_metrics = self._resource_window.get_average_metrics()
        if not avg_metrics:
            return
        
        # 根据系统状态调整权重参数
        if avg_metrics.cpu_percent > 70:
            self._adaptive_params["cpu_weight"] = min(0.5, self._adaptive_params["cpu_weight"] + 0.05)
        elif avg_metrics.cpu_percent < 30:
            self._adaptive_params["cpu_weight"] = max(0.1, self._adaptive_params["cpu_weight"] - 0.02)
        
        if avg_metrics.memory_percent > 80:
            self._adaptive_params["memory_weight"] = min(0.5, self._adaptive_params["memory_weight"] + 0.05)
        elif avg_metrics.memory_percent < 40:
            self._adaptive_params["memory_weight"] = max(0.1, self._adaptive_params["memory_weight"] - 0.02)
        
        # 确保权重总和合理
        total_weight = sum(self._adaptive_params.values())
        if total_weight > 1.2:
            scale_factor = 1.0 / total_weight
            for key in self._adaptive_params:
                if not key.endswith("_rate"):
                    self._adaptive_params[key] *= scale_factor


# 全局资源调度器实例
_global_resource_scheduler: Optional[IntelligentResourceScheduler] = None


def get_resource_scheduler() -> IntelligentResourceScheduler:
    """获取全局资源调度器实例"""
    global _global_resource_scheduler
    if _global_resource_scheduler is None:
        _global_resource_scheduler = IntelligentResourceScheduler()
    return _global_resource_scheduler


async def initialize_resource_scheduler(
    load_balance_strategy: LoadBalanceStrategy = LoadBalanceStrategy.ADAPTIVE,
    max_nodes: int = 10
) -> IntelligentResourceScheduler:
    """初始化资源调度器"""
    global _global_resource_scheduler
    if _global_resource_scheduler is not None:
        await _global_resource_scheduler.stop()
    
    _global_resource_scheduler = IntelligentResourceScheduler(
        load_balance_strategy=load_balance_strategy,
        max_nodes=max_nodes
    )
    await _global_resource_scheduler.start()
    return _global_resource_scheduler


async def shutdown_resource_scheduler() -> None:
    """关闭资源调度器"""
    global _global_resource_scheduler
    if _global_resource_scheduler is not None:
        await _global_resource_scheduler.stop()
        _global_resource_scheduler = None