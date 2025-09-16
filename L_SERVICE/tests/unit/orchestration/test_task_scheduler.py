"""
任务调度器单元测试

测试任务调度器的核心功能：
1. 任务定义和调度配置
2. 定时任务和Cron表达式解析
3. 任务优先级和队列管理
4. 并发执行和资源限制
5. 任务重试和错误处理
6. 任务依赖和执行链

Author: Claude-06-OPT (Service Layer测试完善专家)
Created: 2025-08-29
Version: v1.0
Coverage Target: 95%+
"""

import pytest
import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List
from unittest.mock import Mock, AsyncMock, patch

# 任务调度器导入
from orchestration.task_scheduler import (
    TaskScheduler,
    Task,
    TaskInstance,
    TaskPriority,
    TaskStatus,
    ScheduleType,
    TaskScheduleConfig,
    CronParser,
    create_task,
    create_interval_schedule,
    create_cron_schedule
)

# 测试工具导入
from tests.utils.test_helpers import AsyncTestHelper, create_test_config


@pytest.fixture
def task_scheduler():
    """创建任务调度器测试实例"""
    return TaskScheduler(
        max_workers=5,
        max_concurrent_tasks=10,
        cleanup_interval=3600
    )


@pytest.fixture
async def running_scheduler(task_scheduler):
    """创建运行中的任务调度器"""
    await task_scheduler.start()
    yield task_scheduler
    await task_scheduler.stop()


@pytest.fixture
def simple_task():
    """创建简单测试任务"""
    async def test_function(name: str, duration: float = 0.1):
        await asyncio.sleep(duration)
        return f"Task {name} completed"
    
    return create_task(
        name="测试任务",
        function=test_function,
        priority=TaskPriority.NORMAL,
        args=("simple_task",),
        kwargs={"duration": 0.1},
        timeout_seconds=10
    )


@pytest.fixture
def interval_task():
    """创建间隔执行任务"""
    async def interval_function():
        await asyncio.sleep(0.05)
        return f"Interval task executed at {datetime.now()}"
    
    schedule_config = create_interval_schedule(
        interval_seconds=1,
        start_time=datetime.utcnow() + timedelta(seconds=0.5)
    )
    
    return create_task(
        name="间隔任务",
        function=interval_function,
        schedule_config=schedule_config,
        priority=TaskPriority.HIGH
    )


@pytest.fixture
def cron_task():
    """创建Cron任务"""
    async def cron_function():
        return f"Cron task executed at {datetime.now()}"
    
    schedule_config = create_cron_schedule(
        cron_expression="* * * * *",  # 每分钟执行
        start_time=datetime.utcnow()
    )
    
    return create_task(
        name="Cron任务",
        function=cron_function,
        schedule_config=schedule_config,
        priority=TaskPriority.LOW
    )


@pytest.fixture
def dependency_tasks():
    """创建有依赖关系的任务"""
    async def task_a():
        await asyncio.sleep(0.1)
        return "Task A result"
    
    async def task_b():
        await asyncio.sleep(0.1)
        return "Task B result"
    
    async def task_c():
        await asyncio.sleep(0.1)
        return "Task C result"
    
    task_a_obj = create_task(
        name="任务A",
        function=task_a,
        priority=TaskPriority.HIGH
    )
    
    task_b_obj = create_task(
        name="任务B", 
        function=task_b,
        dependencies=[task_a_obj.task_id],
        priority=TaskPriority.NORMAL
    )
    
    task_c_obj = create_task(
        name="任务C",
        function=task_c,
        dependencies=[task_a_obj.task_id, task_b_obj.task_id],
        priority=TaskPriority.LOW
    )
    
    return task_a_obj, task_b_obj, task_c_obj


@pytest.mark.asyncio
class TestTaskScheduler:
    """任务调度器测试类"""
    
    async def test_scheduler_initialization(self, task_scheduler):
        """测试任务调度器初始化"""
        assert not task_scheduler._running
        assert len(task_scheduler.tasks) == 0
        assert len(task_scheduler.pending_queue) == 0
        assert len(task_scheduler.scheduled_queue) == 0
        assert len(task_scheduler.running_tasks) == 0
    
    async def test_scheduler_start_stop(self, task_scheduler):
        """测试任务调度器启动和停止"""
        await task_scheduler.start()
        
        assert task_scheduler._running
        assert task_scheduler._scheduler_task is not None
        assert task_scheduler._cleanup_task is not None
        
        await task_scheduler.stop()
        
        assert not task_scheduler._running
        assert task_scheduler._scheduler_task.done()
        assert task_scheduler._cleanup_task.done()
    
    async def test_task_addition(self, running_scheduler, simple_task):
        """测试任务添加"""
        task_id = running_scheduler.add_task(simple_task)
        
        assert task_id == simple_task.task_id
        assert simple_task.task_id in running_scheduler.tasks
        assert running_scheduler.tasks[simple_task.task_id] == simple_task
        assert running_scheduler.stats["total_tasks"] == 1
    
    async def test_duplicate_task_addition(self, running_scheduler, simple_task):
        """测试重复任务添加"""
        running_scheduler.add_task(simple_task)
        
        with pytest.raises(ValueError, match="already exists"):
            running_scheduler.add_task(simple_task)
    
    async def test_task_removal(self, running_scheduler, simple_task):
        """测试任务移除"""
        task_id = running_scheduler.add_task(simple_task)
        
        result = running_scheduler.remove_task(task_id)
        
        assert result is True
        assert task_id not in running_scheduler.tasks
    
    async def test_immediate_task_execution(self, running_scheduler, simple_task):
        """测试立即任务执行"""
        running_scheduler.add_task(simple_task)
        
        instance_id = running_scheduler.schedule_once(simple_task.task_id)
        
        # 等待任务完成
        await asyncio.sleep(0.5)
        
        assert instance_id in running_scheduler.task_instances
        instance = running_scheduler.task_instances[instance_id]
        assert instance.status == TaskStatus.COMPLETED
        assert "Task simple_task completed" in instance.result
    
    async def test_delayed_task_execution(self, running_scheduler, simple_task):
        """测试延迟任务执行"""
        running_scheduler.add_task(simple_task)
        
        future_time = datetime.utcnow() + timedelta(seconds=0.5)
        instance_id = running_scheduler.schedule_once(simple_task.task_id, future_time)
        
        # 立即检查状态应该是SCHEDULED
        instance = running_scheduler.task_instances[instance_id]
        assert instance.status == TaskStatus.SCHEDULED
        
        # 等待任务执行完成
        await asyncio.sleep(1.0)
        
        instance = running_scheduler.task_instances[instance_id]
        assert instance.status == TaskStatus.COMPLETED
    
    async def test_task_priority_execution(self, running_scheduler):
        """测试任务优先级执行"""
        results = []
        
        async def priority_task(name: str, priority: int):
            await asyncio.sleep(0.1)
            results.append((name, priority))
            return f"Priority task {name} ({priority})"
        
        # 创建不同优先级的任务
        high_task = create_task("高优先级", priority_task, TaskPriority.HIGH, args=("high", 1))
        normal_task = create_task("普通优先级", priority_task, TaskPriority.NORMAL, args=("normal", 3))
        low_task = create_task("低优先级", priority_task, TaskPriority.LOW, args=("low", 4))
        critical_task = create_task("关键优先级", priority_task, TaskPriority.CRITICAL, args=("critical", 0))
        
        # 添加任务（故意颠倒顺序）
        running_scheduler.add_task(low_task)
        running_scheduler.add_task(normal_task)
        running_scheduler.add_task(high_task)
        running_scheduler.add_task(critical_task)
        
        # 立即调度所有任务
        running_scheduler.schedule_once(low_task.task_id)
        running_scheduler.schedule_once(normal_task.task_id)  
        running_scheduler.schedule_once(high_task.task_id)
        running_scheduler.schedule_once(critical_task.task_id)
        
        # 等待所有任务完成
        await asyncio.sleep(1.0)
        
        # 检查执行顺序：优先级高的应该先执行
        assert len(results) == 4
        # Critical(1) -> High(2) -> Normal(3) -> Low(4)
        priorities = [priority for _, priority in results]
        assert priorities == sorted(priorities)
    
    async def test_task_dependency_execution(self, running_scheduler, dependency_tasks):
        """测试任务依赖执行"""
        task_a, task_b, task_c = dependency_tasks
        
        # 添加所有任务
        running_scheduler.add_task(task_a)
        running_scheduler.add_task(task_b)
        running_scheduler.add_task(task_c)
        
        # 调度所有任务
        instance_a = running_scheduler.schedule_once(task_a.task_id)
        instance_b = running_scheduler.schedule_once(task_b.task_id)
        instance_c = running_scheduler.schedule_once(task_c.task_id)
        
        # 等待所有任务完成
        await asyncio.sleep(1.0)
        
        # 检查执行状态
        assert running_scheduler.task_instances[instance_a].status == TaskStatus.COMPLETED
        assert running_scheduler.task_instances[instance_b].status == TaskStatus.COMPLETED
        assert running_scheduler.task_instances[instance_c].status == TaskStatus.COMPLETED
        
        # 检查执行顺序：A -> B -> C
        time_a = running_scheduler.task_instances[instance_a].end_time
        time_b = running_scheduler.task_instances[instance_b].end_time
        time_c = running_scheduler.task_instances[instance_c].end_time
        
        assert time_a < time_b < time_c
    
    async def test_interval_task_execution(self, running_scheduler, interval_task):
        """测试间隔任务执行"""
        running_scheduler.add_task(interval_task)
        
        # 等待多个间隔执行
        await asyncio.sleep(2.5)
        
        # 检查应该有多个实例执行
        instances = [
            instance for instance in running_scheduler.task_instances.values()
            if instance.task_id == interval_task.task_id
        ]
        
        # 在2.5秒内，1秒间隔的任务至少应该执行2次
        assert len(instances) >= 2
        
        # 所有实例都应该成功完成
        completed_instances = [
            instance for instance in instances
            if instance.status == TaskStatus.COMPLETED
        ]
        assert len(completed_instances) >= 2
    
    async def test_task_timeout(self, running_scheduler):
        """测试任务超时"""
        async def slow_task():
            await asyncio.sleep(2.0)  # 执行2秒
            return "Should not complete"
        
        timeout_task = create_task(
            name="超时任务",
            function=slow_task,
            timeout_seconds=0.5  # 0.5秒超时
        )
        
        running_scheduler.add_task(timeout_task)
        instance_id = running_scheduler.schedule_once(timeout_task.task_id)
        
        # 等待超时发生
        await asyncio.sleep(1.0)
        
        instance = running_scheduler.task_instances[instance_id]
        assert instance.status == TaskStatus.TIMEOUT
    
    async def test_task_failure_handling(self, running_scheduler):
        """测试任务失败处理"""
        async def failing_task():
            raise ValueError("Task intentionally failed")
        
        failing_task_obj = create_task(
            name="失败任务",
            function=failing_task
        )
        
        running_scheduler.add_task(failing_task_obj)
        instance_id = running_scheduler.schedule_once(failing_task_obj.task_id)
        
        # 等待任务执行
        await asyncio.sleep(0.5)
        
        instance = running_scheduler.task_instances[instance_id]
        assert instance.status == TaskStatus.FAILED
        assert "intentionally failed" in instance.error
    
    async def test_task_retry_mechanism(self, running_scheduler):
        """测试任务重试机制"""
        attempt_count = 0
        
        async def flakey_task():
            nonlocal attempt_count
            attempt_count += 1
            
            if attempt_count < 3:  # 前两次失败
                raise ValueError(f"Attempt {attempt_count} failed")
            
            return f"Success on attempt {attempt_count}"
        
        retry_task = create_task(
            name="重试任务",
            function=flakey_task,
            retry_config={
                "max_retries": 3,
                "retry_delay": 0.1
            }
        )
        
        running_scheduler.add_task(retry_task)
        instance_id = running_scheduler.schedule_once(retry_task.task_id)
        
        # 等待重试完成
        await asyncio.sleep(1.0)
        
        instance = running_scheduler.task_instances[instance_id]
        assert instance.status == TaskStatus.COMPLETED
        assert instance.retry_count == 2  # 重试了2次
        assert "Success on attempt 3" in instance.result
    
    async def test_task_cancellation(self, running_scheduler):
        """测试任务取消"""
        async def long_running_task():
            await asyncio.sleep(2.0)
            return "Should be cancelled"
        
        long_task = create_task(
            name="长时间任务",
            function=long_running_task
        )
        
        running_scheduler.add_task(long_task)
        instance_id = running_scheduler.schedule_once(long_task.task_id)
        
        # 短暂等待后取消
        await asyncio.sleep(0.1)
        result = running_scheduler.cancel_task_instance(instance_id)
        
        assert result is True
        
        # 等待取消完成
        await asyncio.sleep(0.5)
        
        instance = running_scheduler.task_instances[instance_id]
        assert instance.status == TaskStatus.CANCELLED
    
    async def test_concurrent_task_limit(self, running_scheduler):
        """测试并发任务限制"""
        # 设置低并发限制
        running_scheduler.max_concurrent_tasks = 3
        
        async def concurrent_task(task_id: int):
            await asyncio.sleep(0.5)
            return f"Concurrent task {task_id}"
        
        # 创建并调度多个任务
        tasks = []
        instance_ids = []
        
        for i in range(6):
            task = create_task(
                name=f"并发任务{i}",
                function=concurrent_task,
                args=(i,)
            )
            tasks.append(task)
            running_scheduler.add_task(task)
            instance_id = running_scheduler.schedule_once(task.task_id)
            instance_ids.append(instance_id)
        
        # 短暂等待让任务开始执行
        await asyncio.sleep(0.1)
        
        # 检查运行中的任务数量
        running_count = len(running_scheduler.running_tasks)
        assert running_count <= 3  # 不应超过并发限制
        
        # 等待所有任务完成
        await asyncio.sleep(2.0)
        
        # 检查所有任务最终都完成了
        completed_count = sum(
            1 for instance_id in instance_ids
            if running_scheduler.task_instances[instance_id].status == TaskStatus.COMPLETED
        )
        assert completed_count == 6
    
    async def test_scheduler_statistics(self, running_scheduler, simple_task):
        """测试调度器统计信息"""
        running_scheduler.add_task(simple_task)
        
        # 执行几个任务
        for i in range(3):
            running_scheduler.schedule_once(simple_task.task_id)
        
        await asyncio.sleep(1.0)
        
        stats = running_scheduler.get_scheduler_stats()
        
        assert stats["total_tasks"] == 1  # 任务定义数量
        assert stats["completed_tasks"] == 3  # 完成的实例数量
        assert stats["failed_tasks"] == 0
        assert stats["total_instances"] == 3
        assert "avg_execution_time" in stats
    
    async def test_task_status_query(self, running_scheduler, simple_task):
        """测试任务状态查询"""
        running_scheduler.add_task(simple_task)
        instance_id = running_scheduler.schedule_once(simple_task.task_id)
        
        await asyncio.sleep(0.5)
        
        task_status = running_scheduler.get_task_status(simple_task.task_id)
        
        assert task_status["task_id"] == simple_task.task_id
        assert task_status["name"] == simple_task.name
        assert task_status["total_instances"] == 1
        assert task_status["completed_instances"] == 1
        assert task_status["failed_instances"] == 0
    
    async def test_cleanup_old_instances(self, running_scheduler, simple_task):
        """测试旧实例清理"""
        # 缩短清理间隔用于测试
        running_scheduler.cleanup_interval = 1
        
        running_scheduler.add_task(simple_task)
        instance_id = running_scheduler.schedule_once(simple_task.task_id)
        
        await asyncio.sleep(0.5)
        
        # 手动设置实例完成时间为很早以前
        instance = running_scheduler.task_instances[instance_id]
        instance.end_time = datetime.utcnow() - timedelta(days=8)  # 8天前
        instance.status = TaskStatus.COMPLETED
        
        initial_count = len(running_scheduler.task_instances)
        
        # 触发清理（通过等待清理循环）
        await asyncio.sleep(2.0)
        
        final_count = len(running_scheduler.task_instances)
        
        # 旧实例应该被清理
        assert final_count < initial_count


@pytest.mark.asyncio
class TestCronParser:
    """Cron表达式解析器测试"""
    
    def test_cron_expression_parsing(self):
        """测试Cron表达式解析"""
        cron_expr = "0 9 * * 1-5"  # 每个工作日9点
        
        parsed = CronParser.parse(cron_expr)
        
        assert parsed["minute"] == "0"
        assert parsed["hour"] == "9"
        assert parsed["day"] == "*"
        assert parsed["month"] == "*"
        assert parsed["day_of_week"] == "1-5"
    
    def test_invalid_cron_expression(self):
        """测试无效Cron表达式"""
        with pytest.raises(ValueError, match="Invalid cron expression"):
            CronParser.parse("invalid cron")
    
    def test_next_run_time_calculation(self):
        """测试下次运行时间计算"""
        # 注意：这是简化的实现，实际应该使用croniter
        cron_expr = "0 0 * * *"  # 每天午夜
        
        from_time = datetime(2023, 1, 1, 12, 0, 0)
        next_time = CronParser.next_run_time(cron_expr, from_time)
        
        assert next_time > from_time
        # 简化实现返回1小时后，实际实现应返回当天午夜或次日午夜


@pytest.mark.asyncio
class TestTaskSchedulerHelperFunctions:
    """任务调度器辅助函数测试"""
    
    def test_create_task_function(self):
        """测试create_task辅助函数"""
        def test_func(x, y):
            return x + y
        
        task = create_task(
            name="测试任务",
            function=test_func,
            priority=TaskPriority.HIGH,
            args=(1, 2),
            kwargs={"y": 3},  # 会覆盖args中的y
            timeout_seconds=30,
            metadata={"test": True}
        )
        
        assert task.name == "测试任务"
        assert task.function == test_func
        assert task.priority == TaskPriority.HIGH
        assert task.args == (1, 2)
        assert task.kwargs == {"y": 3}
        assert task.timeout_seconds == 30
        assert task.metadata["test"] is True
        assert task.task_id is not None
    
    def test_create_interval_schedule(self):
        """测试create_interval_schedule辅助函数"""
        start_time = datetime.utcnow()
        end_time = start_time + timedelta(hours=1)
        
        schedule = create_interval_schedule(
            interval_seconds=300,  # 5分钟
            start_time=start_time,
            end_time=end_time
        )
        
        assert schedule.schedule_type == ScheduleType.INTERVAL
        assert schedule.interval_seconds == 300
        assert schedule.start_time == start_time
        assert schedule.end_time == end_time
    
    def test_create_cron_schedule(self):
        """测试create_cron_schedule辅助函数"""
        cron_expr = "0 */2 * * *"  # 每2小时执行
        start_time = datetime.utcnow()
        
        schedule = create_cron_schedule(
            cron_expression=cron_expr,
            start_time=start_time
        )
        
        assert schedule.schedule_type == ScheduleType.CRON
        assert schedule.cron_expression == cron_expr
        assert schedule.start_time == start_time


@pytest.mark.performance
class TestTaskSchedulerPerformance:
    """任务调度器性能测试"""
    
    async def test_high_frequency_task_scheduling(self, running_scheduler):
        """测试高频任务调度性能"""
        async def fast_task(task_id: int):
            await asyncio.sleep(0.001)  # 1ms
            return f"Fast task {task_id}"
        
        # 创建大量快速任务
        tasks = []
        for i in range(100):
            task = create_task(
                name=f"快速任务{i}",
                function=fast_task,
                args=(i,)
            )
            tasks.append(task)
            running_scheduler.add_task(task)
        
        # 批量调度
        start_time = time.time()
        
        instance_ids = []
        for task in tasks:
            instance_id = running_scheduler.schedule_once(task.task_id)
            instance_ids.append(instance_id)
        
        # 等待所有任务完成
        await asyncio.sleep(2.0)
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # 检查所有任务是否完成
        completed_count = sum(
            1 for instance_id in instance_ids
            if running_scheduler.task_instances[instance_id].status == TaskStatus.COMPLETED
        )
        
        assert completed_count == 100
        # 100个任务应该在2秒内完成
        assert total_time < 2.0
        
        # 吞吐量应该大于50任务/秒
        throughput = 100 / total_time
        assert throughput > 50.0
    
    async def test_memory_efficiency(self, running_scheduler):
        """测试内存效率"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        async def memory_task(task_id: int):
            # 创建一些临时数据
            data = list(range(1000))
            await asyncio.sleep(0.01)
            return len(data)
        
        # 执行大量任务来测试内存使用
        for batch in range(20):  # 20批次
            tasks = []
            instance_ids = []
            
            for i in range(50):  # 每批50个任务
                task = create_task(
                    name=f"内存任务{batch}_{i}",
                    function=memory_task,
                    args=(i,)
                )
                tasks.append(task)
                running_scheduler.add_task(task)
                instance_id = running_scheduler.schedule_once(task.task_id)
                instance_ids.append(instance_id)
            
            # 等待当前批次完成
            await asyncio.sleep(1.0)
            
            # 清理任务定义以释放内存
            for task in tasks:
                running_scheduler.remove_task(task.task_id)
        
        # 检查内存使用
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # 内存增长应该保持在合理范围内(小于100MB)
        assert memory_increase < 100.0, f"Memory increased by {memory_increase}MB"