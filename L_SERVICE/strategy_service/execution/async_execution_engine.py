"""
异步并发策略执行引擎
====================

高性能异步执行引擎，支持100+策略并行运行，延迟<50ms

核心功能:
- 异步策略执行管理
- 资源池管理和调度
- 并发控制和限流
- 实时性能监控
- 故障恢复机制

作者: 量化策略开发团队
版本: v1.0
创建时间: 2025-08-31
"""

import asyncio
import time
from typing import Dict, List, Optional, Set, Any, Callable, Awaitable
from dataclasses import dataclass, field
from enum import Enum
from concurrent.futures import ThreadPoolExecutor
import logging
from contextlib import asynccontextmanager

from shared.models.strategy_models import BaseStrategy, StrategyStatus, StrategyExecutionResult
from shared.models.data_models import MarketData, DataResponse
from shared.utils.monitoring import PerformanceMonitor
from shared.utils.exceptions import ExecutionEngineError, ResourceLimitError


class ExecutionPriority(Enum):
    """执行优先级"""
    CRITICAL = 1    # 关键策略 (实盘交易)
    HIGH = 2       # 高优先级 (重要策略)
    NORMAL = 3     # 正常优先级
    LOW = 4        # 低优先级 (回测、研究)


@dataclass
class ExecutionTask:
    """执行任务"""
    strategy_id: str
    strategy: BaseStrategy
    market_data: MarketData
    priority: ExecutionPriority
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    retry_count: int = 0
    max_retries: int = 3
    timeout_seconds: float = 30.0


@dataclass
class ResourcePool:
    """资源池配置"""
    max_concurrent_strategies: int = 100
    max_concurrent_per_priority: Dict[ExecutionPriority, int] = field(default_factory=lambda: {
        ExecutionPriority.CRITICAL: 20,
        ExecutionPriority.HIGH: 30,
        ExecutionPriority.NORMAL: 40,
        ExecutionPriority.LOW: 10
    })
    thread_pool_size: int = 50
    max_memory_mb: int = 8192
    max_cpu_percent: float = 80.0


@dataclass
class ExecutionMetrics:
    """执行指标"""
    total_executed: int = 0
    successful_executed: int = 0
    failed_executed: int = 0
    average_latency_ms: float = 0.0
    current_concurrent: int = 0
    peak_concurrent: int = 0
    memory_usage_mb: float = 0.0
    cpu_usage_percent: float = 0.0


class AsyncExecutionEngine:
    """异步并发策略执行引擎"""
    
    def __init__(self, resource_pool: Optional[ResourcePool] = None):
        """初始化执行引擎"""
        self.resource_pool = resource_pool or ResourcePool()
        self.logger = logging.getLogger(__name__)
        
        # 执行状态管理
        self._active_tasks: Dict[str, ExecutionTask] = {}
        self._task_queues: Dict[ExecutionPriority, asyncio.Queue] = {
            priority: asyncio.Queue() for priority in ExecutionPriority
        }
        self._semaphores: Dict[ExecutionPriority, asyncio.Semaphore] = {
            priority: asyncio.Semaphore(limit) 
            for priority, limit in self.resource_pool.max_concurrent_per_priority.items()
        }
        
        # 工作线程池
        self._thread_pool = ThreadPoolExecutor(
            max_workers=self.resource_pool.thread_pool_size,
            thread_name_prefix="strategy_execution"
        )
        
        # 监控和指标
        self._metrics = ExecutionMetrics()
        self._performance_monitor = PerformanceMonitor()
        
        # 控制标志
        self._running = False
        self._shutdown_event = asyncio.Event()
        
        # 执行器任务
        self._executor_tasks: List[asyncio.Task] = []
        
        # 回调函数
        self._on_strategy_complete: Optional[Callable[[str, StrategyExecutionResult], Awaitable[None]]] = None
        self._on_strategy_error: Optional[Callable[[str, Exception], Awaitable[None]]] = None

    async def start(self) -> None:
        """启动执行引擎"""
        if self._running:
            return
            
        self._running = True
        self._shutdown_event.clear()
        
        # 启动优先级队列处理器
        for priority in ExecutionPriority:
            task = asyncio.create_task(
                self._process_priority_queue(priority),
                name=f"executor_{priority.name.lower()}"
            )
            self._executor_tasks.append(task)
        
        # 启动监控任务
        monitoring_task = asyncio.create_task(
            self._monitor_performance(),
            name="performance_monitor"
        )
        self._executor_tasks.append(monitoring_task)
        
        self.logger.info(f"异步执行引擎已启动 - 最大并发: {self.resource_pool.max_concurrent_strategies}")

    async def stop(self) -> None:
        """停止执行引擎"""
        if not self._running:
            return
            
        self.logger.info("开始关闭异步执行引擎...")
        
        self._running = False
        self._shutdown_event.set()
        
        # 等待所有活跃任务完成
        if self._active_tasks:
            self.logger.info(f"等待 {len(self._active_tasks)} 个活跃任务完成...")
            await asyncio.sleep(1)  # 给任务一些时间自然结束
        
        # 取消执行器任务
        for task in self._executor_tasks:
            task.cancel()
        
        # 等待任务取消完成
        await asyncio.gather(*self._executor_tasks, return_exceptions=True)
        self._executor_tasks.clear()
        
        # 关闭线程池
        self._thread_pool.shutdown(wait=True)
        
        self.logger.info("异步执行引擎已关闭")

    async def submit_strategy(
        self,
        strategy_id: str,
        strategy: BaseStrategy,
        market_data: MarketData,
        priority: ExecutionPriority = ExecutionPriority.NORMAL,
        timeout_seconds: float = 30.0
    ) -> bool:
        """提交策略执行任务"""
        if not self._running:
            raise ExecutionEngineError("执行引擎未运行")
        
        if strategy_id in self._active_tasks:
            self.logger.warning(f"策略 {strategy_id} 已在执行队列中")
            return False
        
        # 检查资源限制
        current_count = sum(len(self._active_tasks) for _ in ExecutionPriority)
        if current_count >= self.resource_pool.max_concurrent_strategies:
            raise ResourceLimitError(f"达到最大并发限制 ({self.resource_pool.max_concurrent_strategies})")
        
        # 创建执行任务
        task = ExecutionTask(
            strategy_id=strategy_id,
            strategy=strategy,
            market_data=market_data,
            priority=priority,
            timeout_seconds=timeout_seconds
        )
        
        # 添加到对应优先级队列
        await self._task_queues[priority].put(task)
        self.logger.debug(f"策略 {strategy_id} 已提交到 {priority.name} 优先级队列")
        
        return True

    async def cancel_strategy(self, strategy_id: str) -> bool:
        """取消策略执行"""
        if strategy_id not in self._active_tasks:
            return False
        
        task = self._active_tasks[strategy_id]
        # 实际的取消逻辑需要在执行层面实现
        # 这里只是标记为取消
        task.strategy.status = StrategyStatus.CANCELLED
        self.logger.info(f"策略 {strategy_id} 已标记为取消")
        
        return True

    def get_execution_status(self, strategy_id: str) -> Optional[Dict[str, Any]]:
        """获取策略执行状态"""
        if strategy_id not in self._active_tasks:
            return None
        
        task = self._active_tasks[strategy_id]
        return {
            "strategy_id": strategy_id,
            "status": task.strategy.status.value,
            "priority": task.priority.name,
            "created_at": task.created_at,
            "started_at": task.started_at,
            "retry_count": task.retry_count,
            "max_retries": task.max_retries
        }

    def get_metrics(self) -> ExecutionMetrics:
        """获取执行指标"""
        return self._metrics

    def set_completion_callback(
        self, 
        callback: Callable[[str, StrategyExecutionResult], Awaitable[None]]
    ) -> None:
        """设置策略完成回调"""
        self._on_strategy_complete = callback

    def set_error_callback(
        self, 
        callback: Callable[[str, Exception], Awaitable[None]]
    ) -> None:
        """设置错误回调"""
        self._on_strategy_error = callback

    async def _process_priority_queue(self, priority: ExecutionPriority) -> None:
        """处理优先级队列"""
        queue = self._task_queues[priority]
        semaphore = self._semaphores[priority]
        
        while self._running:
            try:
                # 等待任务或关闭信号
                task = await asyncio.wait_for(queue.get(), timeout=1.0)
                
                # 获取信号量 (控制并发)
                await semaphore.acquire()
                
                # 创建执行协程
                execution_task = asyncio.create_task(
                    self._execute_strategy(task, semaphore),
                    name=f"execute_{task.strategy_id}"
                )
                
                # 不等待执行完成，立即处理下一个任务
                
            except asyncio.TimeoutError:
                # 超时是正常的，继续循环
                continue
            except Exception as e:
                self.logger.error(f"优先级队列 {priority.name} 处理异常: {e}")
                await asyncio.sleep(1)

    async def _execute_strategy(
        self, 
        task: ExecutionTask, 
        semaphore: asyncio.Semaphore
    ) -> None:
        """执行单个策略"""
        strategy_id = task.strategy_id
        
        try:
            # 记录任务开始
            task.started_at = time.time()
            self._active_tasks[strategy_id] = task
            self._metrics.current_concurrent += 1
            self._metrics.peak_concurrent = max(
                self._metrics.peak_concurrent, 
                self._metrics.current_concurrent
            )
            
            self.logger.debug(f"开始执行策略 {strategy_id}")
            
            # 设置策略状态
            task.strategy.status = StrategyStatus.RUNNING
            
            # 执行策略逻辑 (使用线程池避免阻塞)
            loop = asyncio.get_event_loop()
            result = await asyncio.wait_for(
                loop.run_in_executor(
                    self._thread_pool,
                    task.strategy.execute,
                    task.market_data
                ),
                timeout=task.timeout_seconds
            )
            
            # 记录完成
            task.completed_at = time.time()
            execution_time = (task.completed_at - task.started_at) * 1000
            
            # 更新指标
            self._metrics.total_executed += 1
            self._metrics.successful_executed += 1
            self._update_average_latency(execution_time)
            
            # 设置策略状态
            task.strategy.status = StrategyStatus.COMPLETED
            
            self.logger.debug(f"策略 {strategy_id} 执行完成，用时 {execution_time:.2f}ms")
            
            # 调用完成回调
            if self._on_strategy_complete:
                await self._on_strategy_complete(strategy_id, result)
                
        except asyncio.TimeoutError:
            self.logger.error(f"策略 {strategy_id} 执行超时")
            task.strategy.status = StrategyStatus.ERROR
            self._metrics.total_executed += 1
            self._metrics.failed_executed += 1
            
            error = ExecutionEngineError(f"策略执行超时 ({task.timeout_seconds}s)")
            if self._on_strategy_error:
                await self._on_strategy_error(strategy_id, error)
                
        except Exception as e:
            self.logger.error(f"策略 {strategy_id} 执行异常: {e}")
            task.strategy.status = StrategyStatus.ERROR
            self._metrics.total_executed += 1
            self._metrics.failed_executed += 1
            
            if self._on_strategy_error:
                await self._on_strategy_error(strategy_id, e)
                
            # 重试逻辑
            if task.retry_count < task.max_retries:
                task.retry_count += 1
                await asyncio.sleep(2 ** task.retry_count)  # 指数退避
                await self._task_queues[task.priority].put(task)
                self.logger.info(f"策略 {strategy_id} 将进行第 {task.retry_count} 次重试")
                
        finally:
            # 清理任务
            if strategy_id in self._active_tasks:
                del self._active_tasks[strategy_id]
            
            self._metrics.current_concurrent -= 1
            semaphore.release()

    def _update_average_latency(self, execution_time_ms: float) -> None:
        """更新平均延迟"""
        if self._metrics.total_executed == 1:
            self._metrics.average_latency_ms = execution_time_ms
        else:
            # 使用指数移动平均
            alpha = 0.1
            self._metrics.average_latency_ms = (
                alpha * execution_time_ms + 
                (1 - alpha) * self._metrics.average_latency_ms
            )

    async def _monitor_performance(self) -> None:
        """性能监控任务"""
        while self._running:
            try:
                # 更新系统资源使用情况
                self._metrics.memory_usage_mb = self._performance_monitor.get_memory_usage_mb()
                self._metrics.cpu_usage_percent = self._performance_monitor.get_cpu_usage_percent()
                
                # 检查资源警告
                if self._metrics.memory_usage_mb > self.resource_pool.max_memory_mb * 0.9:
                    self.logger.warning(f"内存使用过高: {self._metrics.memory_usage_mb:.1f}MB")
                
                if self._metrics.cpu_usage_percent > self.resource_pool.max_cpu_percent * 0.9:
                    self.logger.warning(f"CPU使用过高: {self._metrics.cpu_usage_percent:.1f}%")
                
                # 记录性能指标
                if self._metrics.total_executed > 0:
                    success_rate = self._metrics.successful_executed / self._metrics.total_executed * 100
                    self.logger.debug(
                        f"执行引擎性能 - 总执行: {self._metrics.total_executed}, "
                        f"成功率: {success_rate:.1f}%, 平均延迟: {self._metrics.average_latency_ms:.2f}ms, "
                        f"当前并发: {self._metrics.current_concurrent}"
                    )
                
                await asyncio.sleep(10)  # 每10秒监控一次
                
            except Exception as e:
                self.logger.error(f"性能监控异常: {e}")
                await asyncio.sleep(10)

    @asynccontextmanager
    async def execution_context(self):
        """执行上下文管理器"""
        await self.start()
        try:
            yield self
        finally:
            await self.stop()


# 全局执行引擎实例
_global_execution_engine: Optional[AsyncExecutionEngine] = None


def get_execution_engine() -> AsyncExecutionEngine:
    """获取全局执行引擎实例"""
    global _global_execution_engine
    if _global_execution_engine is None:
        _global_execution_engine = AsyncExecutionEngine()
    return _global_execution_engine


async def initialize_execution_engine(resource_pool: Optional[ResourcePool] = None) -> AsyncExecutionEngine:
    """初始化执行引擎"""
    global _global_execution_engine
    if _global_execution_engine is not None:
        await _global_execution_engine.stop()
    
    _global_execution_engine = AsyncExecutionEngine(resource_pool)
    await _global_execution_engine.start()
    return _global_execution_engine


async def shutdown_execution_engine() -> None:
    """关闭执行引擎"""
    global _global_execution_engine
    if _global_execution_engine is not None:
        await _global_execution_engine.stop()
        _global_execution_engine = None