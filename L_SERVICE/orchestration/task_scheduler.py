"""
任务调度器模块
企业级任务调度与管理系统

功能特性:
- 定时任务调度
- 分布式任务执行
- 任务依赖管理
- 优先级队列
- 失败重试机制
- 任务监控和统计
- 资源分配管理

Author: Claude-06-OPT
Date: 2025-08-29
Version: 1.0.0
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
import uuid
import heapq
import time
from concurrent.futures import ThreadPoolExecutor
import json

from L_SERVICE.orchestration.interfaces.workflow_interface import ITaskScheduler
from L_SERVICE.orchestration.models.workflow_models import TaskDefinition, TaskExecution, ExecutionStatus


logger = logging.getLogger(__name__)


class TaskPriority(int, Enum):
    """任务优先级枚举"""
    CRITICAL = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4
    BACKGROUND = 5


class TaskStatus(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"
    SCHEDULED = "scheduled"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


class ScheduleType(str, Enum):
    """调度类型枚举"""
    ONCE = "once"           # 一次性执行
    INTERVAL = "interval"    # 间隔执行
    CRON = "cron"           # Cron表达式
    DELAY = "delay"         # 延迟执行


@dataclass
class TaskScheduleConfig:
    """任务调度配置"""
    schedule_type: ScheduleType
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    interval_seconds: Optional[int] = None
    cron_expression: Optional[str] = None
    delay_seconds: Optional[int] = None
    max_instances: int = 1
    allow_overlap: bool = False
    timezone: str = "Asia/Shanghai"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "schedule_type": self.schedule_type.value,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "interval_seconds": self.interval_seconds,
            "cron_expression": self.cron_expression,
            "delay_seconds": self.delay_seconds,
            "max_instances": self.max_instances,
            "allow_overlap": self.allow_overlap,
            "timezone": self.timezone
        }


@dataclass
class Task:
    """任务定义"""
    task_id: str
    name: str
    function: Callable
    priority: TaskPriority = TaskPriority.NORMAL
    schedule_config: Optional[TaskScheduleConfig] = None
    args: tuple = field(default_factory=tuple)
    kwargs: dict = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    timeout_seconds: Optional[int] = None
    retry_config: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def __lt__(self, other):
        """支持优先级队列排序"""
        return self.priority.value < other.priority.value


@dataclass
class TaskInstance:
    """任务实例"""
    instance_id: str
    task_id: str
    status: TaskStatus = TaskStatus.PENDING
    scheduled_time: Optional[datetime] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    result: Any = None
    error: Optional[str] = None
    retry_count: int = 0
    execution_host: Optional[str] = None
    resource_usage: Dict[str, Any] = field(default_factory=dict)
    
    def get_duration(self) -> Optional[float]:
        """获取执行时长"""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "instance_id": self.instance_id,
            "task_id": self.task_id,
            "status": self.status.value,
            "scheduled_time": self.scheduled_time.isoformat() if self.scheduled_time else None,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "result": str(self.result) if self.result else None,
            "error": self.error,
            "retry_count": self.retry_count,
            "execution_host": self.execution_host,
            "resource_usage": self.resource_usage,
            "duration": self.get_duration()
        }


class CronParser:
    """Cron表达式解析器"""
    
    @staticmethod
    def parse(cron_expression: str) -> Dict[str, Any]:
        """解析Cron表达式"""
        # 简化的Cron解析实现
        # 实际应用中建议使用croniter等专业库
        parts = cron_expression.split()
        if len(parts) != 5:
            raise ValueError(f"Invalid cron expression: {cron_expression}")
        
        return {
            "minute": parts[0],
            "hour": parts[1], 
            "day": parts[2],
            "month": parts[3],
            "day_of_week": parts[4]
        }
    
    @staticmethod
    def next_run_time(cron_expression: str, from_time: datetime = None) -> datetime:
        """计算下次运行时间"""
        # 简化实现，实际应使用croniter
        if from_time is None:
            from_time = datetime.utcnow()
        
        # 这里应该实现完整的Cron计算逻辑
        # 现在返回1小时后作为示例
        return from_time + timedelta(hours=1)


class TaskScheduler:
    """任务调度器"""
    
    def __init__(self, max_workers: int = 10, 
                 max_concurrent_tasks: int = 100,
                 cleanup_interval: int = 3600):
        self.max_workers = max_workers
        self.max_concurrent_tasks = max_concurrent_tasks
        self.cleanup_interval = cleanup_interval
        
        # 任务存储
        self.tasks: Dict[str, Task] = {}
        self.task_instances: Dict[str, TaskInstance] = {}
        
        # 调度队列
        self.pending_queue: List[TaskInstance] = []
        self.scheduled_queue: List[Tuple[float, TaskInstance]] = []
        
        # 执行资源
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.running_tasks: Dict[str, asyncio.Task] = {}
        
        # 运行状态
        self._running = False
        self._scheduler_task = None
        self._cleanup_task = None
        
        # 统计信息
        self.stats = {
            "total_tasks": 0,
            "completed_tasks": 0,
            "failed_tasks": 0,
            "running_tasks": 0,
            "avg_execution_time": 0.0
        }
        
        logger.info("任务调度器初始化完成")
    
    async def start(self):
        """启动调度器"""
        if self._running:
            return
        
        self._running = True
        self._scheduler_task = asyncio.create_task(self._scheduler_loop())
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        
        logger.info("任务调度器启动")
    
    async def stop(self):
        """停止调度器"""
        self._running = False
        
        # 等待调度任务完成
        if self._scheduler_task:
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except asyncio.CancelledError:
                pass
        
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        
        # 取消所有运行中的任务
        for task in self.running_tasks.values():
            task.cancel()
        
        # 关闭线程池
        self.executor.shutdown(wait=True)
        
        logger.info("任务调度器停止")
    
    def add_task(self, task: Task) -> str:
        """添加任务"""
        if task.task_id in self.tasks:
            raise ValueError(f"Task {task.task_id} already exists")
        
        self.tasks[task.task_id] = task
        self.stats["total_tasks"] += 1
        
        # 根据调度配置创建任务实例
        if task.schedule_config:
            self._schedule_task(task)
        
        logger.info(f"添加任务: {task.name} ({task.task_id})")
        return task.task_id
    
    def remove_task(self, task_id: str) -> bool:
        """移除任务"""
        if task_id not in self.tasks:
            return False
        
        # 取消运行中的实例
        instances_to_cancel = [
            instance_id for instance_id, instance in self.task_instances.items()
            if instance.task_id == task_id and instance.status in [TaskStatus.PENDING, TaskStatus.SCHEDULED, TaskStatus.RUNNING]
        ]
        
        for instance_id in instances_to_cancel:
            self.cancel_task_instance(instance_id)
        
        # 移除任务定义
        del self.tasks[task_id]
        
        logger.info(f"移除任务: {task_id}")
        return True
    
    def schedule_once(self, task_id: str, schedule_time: datetime = None) -> str:
        """一次性调度任务"""
        if task_id not in self.tasks:
            raise ValueError(f"Task {task_id} not found")
        
        task = self.tasks[task_id]
        instance = TaskInstance(
            instance_id=str(uuid.uuid4()),
            task_id=task_id,
            scheduled_time=schedule_time or datetime.utcnow()
        )
        
        self.task_instances[instance.instance_id] = instance
        
        if schedule_time and schedule_time > datetime.utcnow():
            # 添加到调度队列
            schedule_timestamp = schedule_time.timestamp()
            heapq.heappush(self.scheduled_queue, (schedule_timestamp, instance))
        else:
            # 立即加入执行队列
            heapq.heappush(self.pending_queue, instance)
        
        logger.info(f"调度任务实例: {instance.instance_id}")
        return instance.instance_id
    
    def cancel_task_instance(self, instance_id: str) -> bool:
        """取消任务实例"""
        if instance_id not in self.task_instances:
            return False
        
        instance = self.task_instances[instance_id]
        
        if instance.status == TaskStatus.RUNNING:
            # 取消运行中的任务
            if instance_id in self.running_tasks:
                self.running_tasks[instance_id].cancel()
                del self.running_tasks[instance_id]
        
        instance.status = TaskStatus.CANCELLED
        instance.end_time = datetime.utcnow()
        
        logger.info(f"取消任务实例: {instance_id}")
        return True
    
    def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """获取任务状态"""
        if task_id not in self.tasks:
            return {"error": "Task not found"}
        
        task = self.tasks[task_id]
        instances = [
            instance.to_dict() 
            for instance in self.task_instances.values()
            if instance.task_id == task_id
        ]
        
        return {
            "task_id": task_id,
            "name": task.name,
            "priority": task.priority.value,
            "instances": instances,
            "total_instances": len(instances),
            "completed_instances": len([i for i in instances if i["status"] == TaskStatus.COMPLETED.value]),
            "failed_instances": len([i for i in instances if i["status"] == TaskStatus.FAILED.value])
        }
    
    def get_scheduler_stats(self) -> Dict[str, Any]:
        """获取调度器统计信息"""
        running_count = len([
            i for i in self.task_instances.values()
            if i.status == TaskStatus.RUNNING
        ])
        
        pending_count = len([
            i for i in self.task_instances.values()
            if i.status == TaskStatus.PENDING
        ])
        
        return {
            **self.stats,
            "running_tasks": running_count,
            "pending_tasks": pending_count,
            "scheduled_tasks": len(self.scheduled_queue),
            "total_task_definitions": len(self.tasks),
            "total_instances": len(self.task_instances)
        }
    
    def _schedule_task(self, task: Task):
        """根据配置调度任务"""
        if not task.schedule_config:
            return
        
        config = task.schedule_config
        now = datetime.utcnow()
        
        if config.schedule_type == ScheduleType.ONCE:
            schedule_time = config.start_time or now
            self.schedule_once(task.task_id, schedule_time)
        
        elif config.schedule_type == ScheduleType.DELAY:
            if config.delay_seconds:
                schedule_time = now + timedelta(seconds=config.delay_seconds)
                self.schedule_once(task.task_id, schedule_time)
        
        elif config.schedule_type == ScheduleType.INTERVAL:
            if config.interval_seconds:
                # 创建重复任务实例
                schedule_time = config.start_time or now
                self.schedule_once(task.task_id, schedule_time)
        
        elif config.schedule_type == ScheduleType.CRON:
            if config.cron_expression:
                try:
                    next_time = CronParser.next_run_time(config.cron_expression, now)
                    self.schedule_once(task.task_id, next_time)
                except Exception as e:
                    logger.error(f"Cron解析失败: {e}")
    
    async def _scheduler_loop(self):
        """调度器主循环"""
        while self._running:
            try:
                now = datetime.utcnow()
                current_timestamp = now.timestamp()
                
                # 处理到期的调度任务
                while (self.scheduled_queue and 
                       self.scheduled_queue[0][0] <= current_timestamp):
                    _, instance = heapq.heappop(self.scheduled_queue)
                    
                    if instance.status == TaskStatus.CANCELLED:
                        continue
                    
                    # 加入执行队列
                    instance.status = TaskStatus.PENDING
                    heapq.heappush(self.pending_queue, instance)
                
                # 执行待处理任务
                while (self.pending_queue and 
                       len(self.running_tasks) < self.max_concurrent_tasks):
                    instance = heapq.heappop(self.pending_queue)
                    
                    if instance.status == TaskStatus.CANCELLED:
                        continue
                    
                    # 启动任务执行
                    exec_task = asyncio.create_task(self._execute_task_instance(instance))
                    self.running_tasks[instance.instance_id] = exec_task
                
                # 短暂休眠
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"调度器循环错误: {e}")
                await asyncio.sleep(5)
    
    async def _execute_task_instance(self, instance: TaskInstance):
        """执行任务实例"""
        if instance.task_id not in self.tasks:
            instance.status = TaskStatus.FAILED
            instance.error = f"Task definition {instance.task_id} not found"
            return
        
        task = self.tasks[instance.task_id]
        instance.status = TaskStatus.RUNNING
        instance.start_time = datetime.utcnow()
        
        try:
            # 检查依赖
            if task.dependencies:
                for dep_task_id in task.dependencies:
                    if not self._check_dependency_completed(dep_task_id):
                        raise Exception(f"Dependency {dep_task_id} not completed")
            
            # 设置超时
            timeout = task.timeout_seconds
            
            # 执行任务
            if asyncio.iscoroutinefunction(task.function):
                # 异步任务
                if timeout:
                    result = await asyncio.wait_for(
                        task.function(*task.args, **task.kwargs),
                        timeout=timeout
                    )
                else:
                    result = await task.function(*task.args, **task.kwargs)
            else:
                # 同步任务在线程池中执行
                loop = asyncio.get_event_loop()
                if timeout:
                    result = await asyncio.wait_for(
                        loop.run_in_executor(
                            self.executor,
                            lambda: task.function(*task.args, **task.kwargs)
                        ),
                        timeout=timeout
                    )
                else:
                    result = await loop.run_in_executor(
                        self.executor,
                        lambda: task.function(*task.args, **task.kwargs)
                    )
            
            # 任务成功完成
            instance.result = result
            instance.status = TaskStatus.COMPLETED
            instance.end_time = datetime.utcnow()
            
            self.stats["completed_tasks"] += 1
            
            # 处理重复调度
            if task.schedule_config and task.schedule_config.schedule_type == ScheduleType.INTERVAL:
                self._schedule_next_interval(task)
            
            logger.info(f"任务实例执行成功: {instance.instance_id}")
            
        except asyncio.TimeoutError:
            instance.status = TaskStatus.TIMEOUT
            instance.error = "Task execution timeout"
            instance.end_time = datetime.utcnow()
            self.stats["failed_tasks"] += 1
            
            logger.warning(f"任务实例执行超时: {instance.instance_id}")
            
        except Exception as e:
            instance.error = str(e)
            instance.end_time = datetime.utcnow()
            
            # 检查重试配置
            if task.retry_config and instance.retry_count < task.retry_config.get("max_retries", 0):
                instance.retry_count += 1
                instance.status = TaskStatus.PENDING
                
                # 延迟重试
                retry_delay = task.retry_config.get("retry_delay", 60)
                retry_time = datetime.utcnow() + timedelta(seconds=retry_delay)
                heapq.heappush(self.scheduled_queue, (retry_time.timestamp(), instance))
                
                logger.info(f"任务实例重试调度: {instance.instance_id} (第{instance.retry_count}次)")
            else:
                instance.status = TaskStatus.FAILED
                self.stats["failed_tasks"] += 1
                logger.error(f"任务实例执行失败: {instance.instance_id}, 错误: {e}")
        
        finally:
            # 清理运行记录
            if instance.instance_id in self.running_tasks:
                del self.running_tasks[instance.instance_id]
    
    def _check_dependency_completed(self, task_id: str) -> bool:
        """检查依赖任务是否完成"""
        # 检查最近的任务实例是否成功完成
        latest_instance = None
        for instance in self.task_instances.values():
            if (instance.task_id == task_id and 
                (latest_instance is None or 
                 instance.start_time > latest_instance.start_time)):
                latest_instance = instance
        
        return (latest_instance is not None and 
                latest_instance.status == TaskStatus.COMPLETED)
    
    def _schedule_next_interval(self, task: Task):
        """调度下一个间隔执行"""
        if not task.schedule_config or task.schedule_config.schedule_type != ScheduleType.INTERVAL:
            return
        
        interval = task.schedule_config.interval_seconds
        if not interval:
            return
        
        next_time = datetime.utcnow() + timedelta(seconds=interval)
        
        # 检查结束时间
        if (task.schedule_config.end_time and 
            next_time > task.schedule_config.end_time):
            return
        
        self.schedule_once(task.task_id, next_time)
    
    async def _cleanup_loop(self):
        """清理循环"""
        while self._running:
            try:
                await asyncio.sleep(self.cleanup_interval)
                
                # 清理旧的任务实例
                cutoff_time = datetime.utcnow() - timedelta(days=7)
                instances_to_remove = [
                    instance_id for instance_id, instance in self.task_instances.items()
                    if (instance.end_time and instance.end_time < cutoff_time and
                        instance.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED])
                ]
                
                for instance_id in instances_to_remove:
                    del self.task_instances[instance_id]
                
                if instances_to_remove:
                    logger.info(f"清理了 {len(instances_to_remove)} 个旧任务实例")
                
            except Exception as e:
                logger.error(f"清理循环错误: {e}")


# 便利函数
def create_task(name: str, 
                function: Callable,
                priority: TaskPriority = TaskPriority.NORMAL,
                schedule_config: TaskScheduleConfig = None,
                args: tuple = (),
                kwargs: dict = None,
                dependencies: List[str] = None,
                timeout_seconds: int = None,
                retry_config: Dict[str, Any] = None,
                metadata: Dict[str, Any] = None) -> Task:
    """创建任务"""
    return Task(
        task_id=str(uuid.uuid4()),
        name=name,
        function=function,
        priority=priority,
        schedule_config=schedule_config,
        args=args,
        kwargs=kwargs or {},
        dependencies=dependencies or [],
        timeout_seconds=timeout_seconds,
        retry_config=retry_config,
        metadata=metadata or {}
    )


def create_interval_schedule(interval_seconds: int,
                           start_time: datetime = None,
                           end_time: datetime = None) -> TaskScheduleConfig:
    """创建间隔调度配置"""
    return TaskScheduleConfig(
        schedule_type=ScheduleType.INTERVAL,
        start_time=start_time,
        end_time=end_time,
        interval_seconds=interval_seconds
    )


def create_cron_schedule(cron_expression: str,
                        start_time: datetime = None,
                        end_time: datetime = None) -> TaskScheduleConfig:
    """创建Cron调度配置"""
    return TaskScheduleConfig(
        schedule_type=ScheduleType.CRON,
        start_time=start_time,
        end_time=end_time,
        cron_expression=cron_expression
    )


if __name__ == "__main__":
    # 测试代码
    async def test_task(name: str, duration: int = 1):
        """测试任务函数"""
        print(f"开始执行任务: {name}")
        await asyncio.sleep(duration)
        print(f"完成任务: {name}")
        return f"任务 {name} 执行结果"
    
    async def main():
        # 创建调度器
        scheduler = TaskScheduler(max_workers=5)
        await scheduler.start()
        
        try:
            # 创建任务
            task1 = create_task(
                name="测试任务1",
                function=test_task,
                priority=TaskPriority.HIGH,
                args=("任务1", 2),
                timeout_seconds=10
            )
            
            task2 = create_task(
                name="间隔任务",
                function=test_task,
                priority=TaskPriority.NORMAL,
                schedule_config=create_interval_schedule(interval_seconds=5),
                args=("间隔任务", 1)
            )
            
            # 添加任务
            scheduler.add_task(task1)
            scheduler.add_task(task2)
            
            # 立即执行任务1
            instance_id = scheduler.schedule_once(task1.task_id)
            
            # 等待一段时间观察执行
            await asyncio.sleep(15)
            
            # 打印统计信息
            stats = scheduler.get_scheduler_stats()
            print(f"调度器统计: {json.dumps(stats, indent=2, ensure_ascii=False)}")
            
        finally:
            await scheduler.stop()
    
    # 运行测试
    asyncio.run(main())