"""
作业管理器单元测试

测试作业管理器的核心功能：
1. 作业模板定义和管理
2. 作业生命周期管理
3. 资源分配和限制
4. 作业队列和优先级
5. 作业依赖和调度
6. 错误处理和重试机制

Author: Claude-06-OPT (Service Layer测试完善专家)
Created: 2025-08-29
Version: v1.0
Coverage Target: 95%+
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List
from unittest.mock import Mock, AsyncMock, patch, MagicMock

# 作业管理器导入
from orchestration.job_manager import (
    JobManager,
    Job,
    JobTemplate,
    JobType,
    JobStatus,
    ResourceType,
    ResourceRequirement,
    ResourcePool,
    create_job_template,
    create_resource_requirement
)

# 测试工具导入
from tests.utils.test_helpers import AsyncTestHelper, create_test_config


@pytest.fixture
def resource_requirement():
    """创建资源需求测试实例"""
    return create_resource_requirement(
        cpu_cores=2.0,
        memory_mb=4096,
        gpu_count=1,
        disk_mb=10240
    )


@pytest.fixture
def large_resource_requirement():
    """创建大资源需求测试实例"""
    return create_resource_requirement(
        cpu_cores=8.0,
        memory_mb=16384,
        gpu_count=2,
        disk_mb=51200
    )


@pytest.fixture
def resource_pool():
    """创建资源池测试实例"""
    total_resources = create_resource_requirement(
        cpu_cores=16.0,
        memory_mb=32768,
        gpu_count=4,
        disk_mb=102400
    )
    return ResourcePool(total_resources)


@pytest.fixture
def job_template():
    """创建作业模板测试实例"""
    return create_job_template(
        name="数据处理模板",
        description="用于数据处理的标准模板",
        job_type=JobType.BATCH,
        command="python process_data.py --input {input_file} --output {output_file}",
        resource_requirements=create_resource_requirement(
            cpu_cores=2.0,
            memory_mb=4096
        ),
        timeout_minutes=30,
        parameters={"input_file": "", "output_file": ""},
        environment={"PYTHONPATH": "/app"}
    )


@pytest.fixture
def job_manager():
    """创建作业管理器测试实例"""
    total_resources = create_resource_requirement(
        cpu_cores=16.0,
        memory_mb=32768,
        gpu_count=4,
        disk_mb=102400
    )
    return JobManager(
        max_concurrent_jobs=5,
        total_resources=total_resources
    )


@pytest.fixture
async def running_job_manager(job_manager):
    """创建运行中的作业管理器"""
    await job_manager.start()
    yield job_manager
    await job_manager.stop()


@pytest.fixture
def simple_job():
    """创建简单作业实例"""
    return Job(
        job_id="job_001",
        name="简单测试作业",
        job_type=JobType.BATCH,
        command="echo 'Hello World'",
        resource_requirements=create_resource_requirement(
            cpu_cores=1.0,
            memory_mb=1024
        ),
        timeout_minutes=10
    )


@pytest.fixture
def script_job():
    """创建脚本作业实例"""
    return Job(
        job_id="script_job_001",
        name="脚本测试作业", 
        job_type=JobType.BATCH,
        script_path="/tmp/test_script.py",
        resource_requirements=create_resource_requirement(
            cpu_cores=2.0,
            memory_mb=2048
        ),
        timeout_minutes=15
    )


@pytest.fixture 
def dependency_jobs():
    """创建有依赖关系的作业"""
    job_a = Job(
        job_id="dep_job_a",
        name="依赖作业A",
        command="echo 'Job A'",
        priority=1
    )
    
    job_b = Job(
        job_id="dep_job_b", 
        name="依赖作业B",
        command="echo 'Job B'",
        dependencies=["dep_job_a"],
        priority=2
    )
    
    job_c = Job(
        job_id="dep_job_c",
        name="依赖作业C",
        command="echo 'Job C'",
        dependencies=["dep_job_a", "dep_job_b"], 
        priority=3
    )
    
    return job_a, job_b, job_c


@pytest.mark.asyncio
class TestResourceRequirement:
    """资源需求测试类"""
    
    def test_resource_requirement_creation(self, resource_requirement):
        """测试资源需求创建"""
        assert resource_requirement.cpu_cores == 2.0
        assert resource_requirement.memory_mb == 4096
        assert resource_requirement.gpu_count == 1
        assert resource_requirement.disk_mb == 10240
    
    def test_resource_requirement_to_dict(self, resource_requirement):
        """测试资源需求字典转换"""
        data = resource_requirement.to_dict()
        
        assert data["cpu_cores"] == 2.0
        assert data["memory_mb"] == 4096
        assert data["gpu_count"] == 1
        assert data["disk_mb"] == 10240
    
    def test_resource_satisfaction_check(self, resource_requirement, large_resource_requirement):
        """测试资源满足检查"""
        large_available = create_resource_requirement(
            cpu_cores=10.0,
            memory_mb=20480,
            gpu_count=3,
            disk_mb=51200
        )
        
        small_available = create_resource_requirement(
            cpu_cores=1.0,
            memory_mb=2048,
            gpu_count=0,
            disk_mb=5120
        )
        
        # 小需求应该被大可用资源满足
        assert resource_requirement.is_satisfied_by(large_available)
        
        # 大需求不应该被小可用资源满足
        assert not large_resource_requirement.is_satisfied_by(small_available)
        
        # 相等资源应该满足
        equal_available = create_resource_requirement(
            cpu_cores=2.0,
            memory_mb=4096,
            gpu_count=1,
            disk_mb=10240
        )
        assert resource_requirement.is_satisfied_by(equal_available)


@pytest.mark.asyncio
class TestResourcePool:
    """资源池测试类"""
    
    def test_resource_pool_initialization(self, resource_pool):
        """测试资源池初始化"""
        assert resource_pool.total_resources.cpu_cores == 16.0
        assert resource_pool.allocated_resources.cpu_cores is None
        assert len(resource_pool.reservations) == 0
    
    def test_get_available_resources(self, resource_pool, resource_requirement):
        """测试获取可用资源"""
        # 初始状态：所有资源可用
        available = resource_pool.get_available_resources()
        assert available.cpu_cores == 16.0
        assert available.memory_mb == 32768
        
        # 分配部分资源
        resource_pool.allocate("job_1", resource_requirement)
        
        # 检查剩余可用资源
        available = resource_pool.get_available_resources()
        assert available.cpu_cores == 14.0  # 16 - 2
        assert available.memory_mb == 28672  # 32768 - 4096
    
    def test_resource_allocation(self, resource_pool, resource_requirement):
        """测试资源分配"""
        # 应该能够分配资源
        result = resource_pool.allocate("job_1", resource_requirement)
        assert result is True
        
        # 资源应该被记录
        assert "job_1" in resource_pool.reservations
        assert resource_pool.reservations["job_1"] == resource_requirement
        
        # 已分配资源应该更新
        assert resource_pool.allocated_resources.cpu_cores == 2.0
        assert resource_pool.allocated_resources.memory_mb == 4096
    
    def test_resource_over_allocation(self, resource_pool, large_resource_requirement):
        """测试资源过度分配"""
        # 先分配大部分资源
        first_req = create_resource_requirement(
            cpu_cores=15.0,
            memory_mb=30720
        )
        resource_pool.allocate("job_1", first_req)
        
        # 尝试分配超过剩余资源的需求
        result = resource_pool.allocate("job_2", large_resource_requirement)
        assert result is False
        
        # 作业2不应该被记录
        assert "job_2" not in resource_pool.reservations
    
    def test_resource_deallocation(self, resource_pool, resource_requirement):
        """测试资源释放"""
        # 分配资源
        resource_pool.allocate("job_1", resource_requirement)
        
        # 释放资源
        resource_pool.deallocate("job_1")
        
        # 资源应该被释放
        assert "job_1" not in resource_pool.reservations
        available = resource_pool.get_available_resources()
        assert available.cpu_cores == 16.0
        assert available.memory_mb == 32768


@pytest.mark.asyncio
class TestJobTemplate:
    """作业模板测试类"""
    
    def test_job_template_creation(self, job_template):
        """测试作业模板创建"""
        assert job_template.name == "数据处理模板"
        assert job_template.job_type == JobType.BATCH
        assert "python process_data.py" in job_template.command
        assert job_template.timeout_minutes == 30
        assert "input_file" in job_template.parameters
    
    def test_job_template_to_dict(self, job_template):
        """测试作业模板字典转换"""
        data = job_template.to_dict()
        
        assert data["name"] == "数据处理模板"
        assert data["job_type"] == JobType.BATCH.value
        assert data["timeout_minutes"] == 30
        assert "resource_requirements" in data
    
    def test_create_job_template_helper(self):
        """测试create_job_template辅助函数"""
        template = create_job_template(
            name="测试模板",
            description="测试描述",
            job_type=JobType.STREAMING,
            script_path="/path/to/script.py",
            timeout_minutes=60
        )
        
        assert template.name == "测试模板"
        assert template.job_type == JobType.STREAMING
        assert template.script_path == "/path/to/script.py"
        assert template.timeout_minutes == 60
        assert template.template_id is not None


@pytest.mark.asyncio
class TestJob:
    """作业测试类"""
    
    def test_job_creation(self, simple_job):
        """测试作业创建"""
        assert simple_job.job_id == "job_001"
        assert simple_job.name == "简单测试作业"
        assert simple_job.status == JobStatus.DRAFT
        assert simple_job.job_type == JobType.BATCH
        assert simple_job.command == "echo 'Hello World'"
    
    def test_job_duration_calculation(self, simple_job):
        """测试作业时长计算"""
        # 初始状态没有时长
        assert simple_job.get_duration() is None
        
        # 设置开始和结束时间
        start_time = datetime.utcnow()
        end_time = start_time + timedelta(minutes=5)
        
        simple_job.started_at = start_time
        simple_job.completed_at = end_time
        
        duration = simple_job.get_duration()
        assert duration == timedelta(minutes=5)
    
    def test_job_to_dict(self, simple_job):
        """测试作业字典转换"""
        data = simple_job.to_dict()
        
        assert data["job_id"] == "job_001"
        assert data["name"] == "简单测试作业"
        assert data["status"] == JobStatus.DRAFT.value
        assert data["job_type"] == JobType.BATCH.value
        assert data["command"] == "echo 'Hello World'"


@pytest.mark.asyncio
class TestJobManager:
    """作业管理器测试类"""
    
    async def test_job_manager_initialization(self, job_manager):
        """测试作业管理器初始化"""
        assert job_manager.max_concurrent_jobs == 5
        assert len(job_manager.jobs) == 0
        assert len(job_manager.templates) == 0
        assert len(job_manager.job_queue) == 0
        assert not job_manager._running
    
    async def test_job_manager_start_stop(self, job_manager):
        """测试作业管理器启动停止"""
        await job_manager.start()
        
        assert job_manager._running
        assert job_manager._manager_task is not None
        assert job_manager.task_scheduler._running
        
        await job_manager.stop()
        
        assert not job_manager._running
        assert job_manager._manager_task.done()
    
    async def test_template_management(self, running_job_manager, job_template):
        """测试模板管理"""
        # 创建模板
        template_id = running_job_manager.create_template(job_template)
        
        assert template_id == job_template.template_id
        assert template_id in running_job_manager.templates
        
        # 获取模板
        retrieved_template = running_job_manager.get_template(template_id)
        assert retrieved_template == job_template
        
        # 列出模板
        templates = running_job_manager.list_templates()
        assert job_template in templates
    
    async def test_job_creation_from_template(self, running_job_manager, job_template):
        """测试从模板创建作业"""
        running_job_manager.create_template(job_template)
        
        job = running_job_manager.create_job_from_template(
            job_template.template_id,
            "测试数据处理作业",
            parameters={
                "input_file": "test_input.csv",
                "output_file": "test_output.csv"
            },
            owner="test_user"
        )
        
        assert job.name == "测试数据处理作业"
        assert job.template_id == job_template.template_id
        assert job.owner == "test_user"
        assert job.parameters["input_file"] == "test_input.csv"
        assert job.parameters["output_file"] == "test_output.csv"
        # 模板参数应该被合并
        assert "python process_data.py" in job.command
    
    async def test_job_submission(self, running_job_manager, simple_job):
        """测试作业提交"""
        job_id = running_job_manager.submit_job(simple_job)
        
        assert job_id == simple_job.job_id
        assert simple_job.job_id in running_job_manager.jobs
        assert simple_job.status == JobStatus.SUBMITTED
        assert simple_job.submitted_at is not None
        assert running_job_manager.stats["total_jobs"] == 1
    
    async def test_duplicate_job_submission(self, running_job_manager, simple_job):
        """测试重复作业提交"""
        running_job_manager.submit_job(simple_job)
        
        with pytest.raises(ValueError, match="already exists"):
            running_job_manager.submit_job(simple_job)
    
    async def test_job_cancellation(self, running_job_manager, simple_job):
        """测试作业取消"""
        running_job_manager.submit_job(simple_job)
        
        result = running_job_manager.cancel_job(simple_job.job_id)
        
        assert result is True
        assert simple_job.status == JobStatus.CANCELLED
        assert simple_job.completed_at is not None
    
    async def test_job_pause_resume(self, running_job_manager):
        """测试作业暂停和恢复"""
        # 创建长时间运行的作业进行测试
        long_job = Job(
            job_id="long_job",
            name="长时间作业",
            command="sleep 10"  # 睡眠10秒
        )
        
        running_job_manager.submit_job(long_job)
        
        # 等待作业开始运行
        await asyncio.sleep(0.5)
        
        # 暂停作业
        result = running_job_manager.pause_job(long_job.job_id)
        assert result is True
        assert long_job.status == JobStatus.PAUSED
        
        # 恢复作业
        result = running_job_manager.resume_job(long_job.job_id) 
        assert result is True
        assert long_job.status == JobStatus.RUNNING
    
    async def test_job_status_query(self, running_job_manager, simple_job):
        """测试作业状态查询"""
        running_job_manager.submit_job(simple_job)
        
        status = running_job_manager.get_job_status(simple_job.job_id)
        
        assert status is not None
        assert status["job_id"] == simple_job.job_id
        assert status["name"] == simple_job.name
        assert status["status"] == simple_job.status.value
    
    async def test_job_listing(self, running_job_manager):
        """测试作业列表"""
        # 创建多个不同状态的作业
        job1 = Job(job_id="job1", name="作业1", owner="user1")
        job2 = Job(job_id="job2", name="作业2", owner="user2") 
        job3 = Job(job_id="job3", name="作业3", owner="user1")
        
        running_job_manager.submit_job(job1)
        running_job_manager.submit_job(job2)
        running_job_manager.submit_job(job3)
        
        # 列出所有作业
        all_jobs = running_job_manager.list_jobs()
        assert len(all_jobs) == 3
        
        # 按状态过滤
        submitted_jobs = running_job_manager.list_jobs(status_filter=JobStatus.SUBMITTED)
        assert len(submitted_jobs) == 3
        
        # 按用户过滤
        user1_jobs = running_job_manager.list_jobs(owner_filter="user1")
        assert len(user1_jobs) == 2
        
        user2_jobs = running_job_manager.list_jobs(owner_filter="user2")
        assert len(user2_jobs) == 1
    
    async def test_job_dependency_execution(self, running_job_manager, dependency_jobs):
        """测试作业依赖执行"""
        job_a, job_b, job_c = dependency_jobs
        
        # 提交所有作业
        running_job_manager.submit_job(job_a)
        running_job_manager.submit_job(job_b)
        running_job_manager.submit_job(job_c)
        
        # 等待执行完成
        await asyncio.sleep(2.0)
        
        # 检查执行顺序：A应该先完成，然后B，最后C
        assert job_a.status == JobStatus.COMPLETED
        assert job_b.status == JobStatus.COMPLETED
        assert job_c.status == JobStatus.COMPLETED
        
        # 检查完成时间顺序
        assert job_a.completed_at < job_b.completed_at < job_c.completed_at
    
    async def test_resource_allocation_blocking(self, running_job_manager):
        """测试资源分配阻塞"""
        # 创建需要大量资源的作业
        big_job = Job(
            job_id="big_job",
            name="大资源作业",
            command="echo 'big job'",
            resource_requirements=create_resource_requirement(
                cpu_cores=15.0,  # 几乎用完所有CPU
                memory_mb=30720
            )
        )
        
        small_job = Job(
            job_id="small_job", 
            name="小资源作业",
            command="echo 'small job'",
            resource_requirements=create_resource_requirement(
                cpu_cores=2.0,
                memory_mb=2048
            )
        )
        
        # 先提交大作业
        running_job_manager.submit_job(big_job)
        # 再提交小作业
        running_job_manager.submit_job(small_job)
        
        # 短暂等待
        await asyncio.sleep(0.5)
        
        # 大作业应该在运行，小作业应该在队列中等待
        assert big_job.status == JobStatus.RUNNING
        assert small_job.status == JobStatus.QUEUED
        
        # 等待大作业完成
        await asyncio.sleep(2.0)
        
        # 现在小作业应该能够执行
        assert big_job.status == JobStatus.COMPLETED
        assert small_job.status == JobStatus.COMPLETED
    
    async def test_job_timeout_handling(self, running_job_manager):
        """测试作业超时处理"""
        timeout_job = Job(
            job_id="timeout_job",
            name="超时作业", 
            command="sleep 5",  # 睡眠5秒
            timeout_minutes=0.05  # 3秒超时
        )
        
        running_job_manager.submit_job(timeout_job)
        
        # 等待超时发生
        await asyncio.sleep(4.0)
        
        assert timeout_job.status == JobStatus.TIMEOUT
    
    async def test_job_retry_mechanism(self, running_job_manager):
        """测试作业重试机制"""
        # 使用会失败的命令
        retry_job = Job(
            job_id="retry_job",
            name="重试作业",
            command="exit 1",  # 总是失败
            max_retries=2
        )
        
        running_job_manager.submit_job(retry_job)
        
        # 等待重试完成
        await asyncio.sleep(3.0)
        
        # 应该重试了2次然后最终失败
        assert retry_job.status == JobStatus.FAILED
        assert retry_job.retry_count == 2
    
    async def test_concurrent_job_limit(self, running_job_manager):
        """测试并发作业限制"""
        # 设置低并发限制
        running_job_manager.max_concurrent_jobs = 2
        
        # 创建多个长时间运行的作业
        jobs = []
        for i in range(5):
            job = Job(
                job_id=f"concurrent_job_{i}",
                name=f"并发作业{i}",
                command="sleep 1"  # 睡眠1秒
            )
            jobs.append(job)
            running_job_manager.submit_job(job)
        
        # 短暂等待让作业开始执行
        await asyncio.sleep(0.2)
        
        # 检查运行中的作业数量
        running_count = len(running_job_manager.running_jobs)
        assert running_count <= 2  # 不应超过并发限制
        
        # 等待所有作业完成
        await asyncio.sleep(3.0)
        
        # 所有作业最终都应该完成
        completed_count = sum(1 for job in jobs if job.status == JobStatus.COMPLETED)
        assert completed_count == 5
    
    async def test_job_manager_statistics(self, running_job_manager, simple_job):
        """测试作业管理器统计"""
        running_job_manager.submit_job(simple_job)
        
        await asyncio.sleep(1.0)
        
        stats = running_job_manager.get_manager_stats()
        
        assert stats["total_jobs"] == 1
        assert "total_templates" in stats
        assert "available_resources" in stats
        assert "running_jobs" in stats
        assert "queued_jobs" in stats


@pytest.mark.asyncio
class TestJobManagerEdgeCases:
    """作业管理器边界条件测试"""
    
    async def test_invalid_template_reference(self, running_job_manager):
        """测试无效模板引用"""
        with pytest.raises(ValueError, match="not found"):
            running_job_manager.create_job_from_template(
                "nonexistent_template",
                "测试作业"
            )
    
    async def test_job_with_missing_dependencies(self, running_job_manager):
        """测试缺失依赖的作业"""
        job_with_missing_dep = Job(
            job_id="missing_dep_job",
            name="缺失依赖作业",
            command="echo 'test'",
            dependencies=["nonexistent_job"]
        )
        
        running_job_manager.submit_job(job_with_missing_dep)
        
        # 作业应该保持在提交状态，不会被队列化
        await asyncio.sleep(1.0)
        
        assert job_with_missing_dep.status == JobStatus.SUBMITTED
    
    async def test_resource_pool_edge_cases(self):
        """测试资源池边界条件"""
        # 空资源池
        empty_resources = create_resource_requirement(
            cpu_cores=0.0,
            memory_mb=0
        )
        empty_pool = ResourcePool(empty_resources)
        
        # 任何资源分配都应该失败
        small_req = create_resource_requirement(cpu_cores=1.0, memory_mb=1024)
        result = empty_pool.allocate("job_1", small_req)
        assert result is False
        
        # 释放不存在的作业应该安全
        empty_pool.deallocate("nonexistent_job")  # 不应该报错


@pytest.mark.performance
class TestJobManagerPerformance:
    """作业管理器性能测试"""
    
    async def test_high_throughput_job_processing(self, running_job_manager):
        """测试高吞吐量作业处理"""
        # 创建大量快速作业
        jobs = []
        for i in range(50):
            job = Job(
                job_id=f"perf_job_{i}",
                name=f"性能测试作业{i}",
                command="echo 'fast job'",  # 快速命令
                resource_requirements=create_resource_requirement(
                    cpu_cores=0.5,
                    memory_mb=512
                )
            )
            jobs.append(job)
        
        # 批量提交作业
        start_time = datetime.utcnow()
        
        for job in jobs:
            running_job_manager.submit_job(job)
        
        # 等待所有作业完成
        await asyncio.sleep(10.0)
        
        end_time = datetime.utcnow()
        total_time = (end_time - start_time).total_seconds()
        
        # 检查完成率
        completed_count = sum(1 for job in jobs if job.status == JobStatus.COMPLETED)
        
        assert completed_count == 50
        # 50个作业应该在10秒内完成
        assert total_time < 10.0
        
        # 吞吐量应该大于5作业/秒
        throughput = 50 / total_time
        assert throughput > 5.0
    
    async def test_memory_usage_with_many_jobs(self, running_job_manager):
        """测试大量作业的内存使用"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # 创建大量作业
        jobs = []
        for i in range(100):
            job = Job(
                job_id=f"memory_job_{i}",
                name=f"内存测试作业{i}",
                command="echo 'memory test'",
                metadata={"large_data": list(range(100))}  # 一些元数据
            )
            jobs.append(job)
            running_job_manager.submit_job(job)
        
        # 等待处理完成
        await asyncio.sleep(5.0)
        
        # 检查内存使用
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # 内存增长应该保持在合理范围内(小于200MB)
        assert memory_increase < 200.0, f"Memory increased by {memory_increase}MB"