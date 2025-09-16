"""
作业管理器模块
企业级作业生命周期管理系统

功能特性:
- 作业定义和模板管理
- 作业实例化和执行
- 作业状态监控和控制
- 作业依赖关系管理
- 作业资源分配
- 批量作业处理
- 作业历史记录

Author: Claude-06-OPT
Date: 2025-08-29
Version: 1.0.0
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Set
from dataclasses import dataclass, field
from enum import Enum
import uuid
import json
from pathlib import Path

from L_SERVICE.orchestration.models.workflow_models import JobDefinition, JobInstance, ExecutionStatus
from L_SERVICE.orchestration.task_scheduler import TaskScheduler, Task, TaskPriority, TaskStatus


logger = logging.getLogger(__name__)


class JobType(str, Enum):
    """作业类型枚举"""
    BATCH = "batch"           # 批处理作业
    STREAMING = "streaming"   # 流处理作业
    INTERACTIVE = "interactive" # 交互式作业
    SERVICE = "service"       # 服务型作业


class JobStatus(str, Enum):
    """作业状态枚举"""
    DRAFT = "draft"           # 草稿状态
    SUBMITTED = "submitted"   # 已提交
    QUEUED = "queued"         # 排队中
    RUNNING = "running"       # 运行中
    PAUSED = "paused"         # 暂停
    COMPLETED = "completed"   # 完成
    FAILED = "failed"         # 失败
    CANCELLED = "cancelled"   # 已取消
    TIMEOUT = "timeout"       # 超时


class ResourceType(str, Enum):
    """资源类型枚举"""
    CPU = "cpu"
    MEMORY = "memory"
    GPU = "gpu"
    DISK = "disk"
    NETWORK = "network"


@dataclass
class ResourceRequirement:
    """资源需求定义"""
    cpu_cores: Optional[float] = None
    memory_mb: Optional[int] = None
    gpu_count: Optional[int] = None
    disk_mb: Optional[int] = None
    network_bandwidth: Optional[int] = None  # Mbps
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "cpu_cores": self.cpu_cores,
            "memory_mb": self.memory_mb,
            "gpu_count": self.gpu_count,
            "disk_mb": self.disk_mb,
            "network_bandwidth": self.network_bandwidth
        }
    
    def is_satisfied_by(self, available: 'ResourceRequirement') -> bool:
        """检查资源需求是否能被可用资源满足"""
        if self.cpu_cores and (not available.cpu_cores or self.cpu_cores > available.cpu_cores):
            return False
        if self.memory_mb and (not available.memory_mb or self.memory_mb > available.memory_mb):
            return False
        if self.gpu_count and (not available.gpu_count or self.gpu_count > available.gpu_count):
            return False
        if self.disk_mb and (not available.disk_mb or self.disk_mb > available.disk_mb):
            return False
        if self.network_bandwidth and (not available.network_bandwidth or self.network_bandwidth > available.network_bandwidth):
            return False
        return True


@dataclass
class JobTemplate:
    """作业模板"""
    template_id: str
    name: str
    description: str
    job_type: JobType
    script_path: Optional[str] = None
    command: Optional[str] = None
    environment: Dict[str, str] = field(default_factory=dict)
    parameters: Dict[str, Any] = field(default_factory=dict)
    resource_requirements: Optional[ResourceRequirement] = None
    timeout_minutes: Optional[int] = None
    retry_count: int = 0
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "template_id": self.template_id,
            "name": self.name,
            "description": self.description,
            "job_type": self.job_type.value,
            "script_path": self.script_path,
            "command": self.command,
            "environment": self.environment,
            "parameters": self.parameters,
            "resource_requirements": self.resource_requirements.to_dict() if self.resource_requirements else None,
            "timeout_minutes": self.timeout_minutes,
            "retry_count": self.retry_count,
            "tags": self.tags,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }


@dataclass
class Job:
    """作业实例"""
    job_id: str
    name: str
    template_id: Optional[str] = None
    job_type: JobType = JobType.BATCH
    status: JobStatus = JobStatus.DRAFT
    priority: int = 5  # 1-10, 1最高
    owner: str = "system"
    
    # 执行配置
    command: Optional[str] = None
    script_path: Optional[str] = None
    working_directory: Optional[str] = None
    environment: Dict[str, str] = field(default_factory=dict)
    parameters: Dict[str, Any] = field(default_factory=dict)
    
    # 资源和约束
    resource_requirements: Optional[ResourceRequirement] = None
    timeout_minutes: Optional[int] = None
    retry_count: int = 0
    max_retries: int = 3
    
    # 依赖关系
    dependencies: List[str] = field(default_factory=list)
    dependents: List[str] = field(default_factory=list)
    
    # 时间信息
    created_at: datetime = field(default_factory=datetime.utcnow)
    submitted_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    # 执行信息
    execution_host: Optional[str] = None
    process_id: Optional[int] = None
    exit_code: Optional[int] = None
    output: Optional[str] = None
    error_message: Optional[str] = None
    
    # 元数据
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_duration(self) -> Optional[timedelta]:
        """获取作业执行时长"""
        if self.started_at and self.completed_at:
            return self.completed_at - self.started_at
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "name": self.name,
            "template_id": self.template_id,
            "job_type": self.job_type.value,
            "status": self.status.value,
            "priority": self.priority,
            "owner": self.owner,
            "command": self.command,
            "script_path": self.script_path,
            "working_directory": self.working_directory,
            "environment": self.environment,
            "parameters": self.parameters,
            "resource_requirements": self.resource_requirements.to_dict() if self.resource_requirements else None,
            "timeout_minutes": self.timeout_minutes,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
            "dependencies": self.dependencies,
            "dependents": self.dependents,
            "created_at": self.created_at.isoformat(),
            "submitted_at": self.submitted_at.isoformat() if self.submitted_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "execution_host": self.execution_host,
            "process_id": self.process_id,
            "exit_code": self.exit_code,
            "output": self.output,
            "error_message": self.error_message,
            "tags": self.tags,
            "metadata": self.metadata,
            "duration": str(self.get_duration()) if self.get_duration() else None
        }


class ResourcePool:
    """资源池管理"""
    
    def __init__(self, total_resources: ResourceRequirement):
        self.total_resources = total_resources
        self.allocated_resources = ResourceRequirement()
        self.reservations: Dict[str, ResourceRequirement] = {}
    
    def get_available_resources(self) -> ResourceRequirement:
        """获取可用资源"""
        return ResourceRequirement(
            cpu_cores=self.total_resources.cpu_cores - (self.allocated_resources.cpu_cores or 0),
            memory_mb=self.total_resources.memory_mb - (self.allocated_resources.memory_mb or 0),
            gpu_count=self.total_resources.gpu_count - (self.allocated_resources.gpu_count or 0),
            disk_mb=self.total_resources.disk_mb - (self.allocated_resources.disk_mb or 0),
            network_bandwidth=self.total_resources.network_bandwidth - (self.allocated_resources.network_bandwidth or 0)
        )
    
    def can_allocate(self, requirement: ResourceRequirement) -> bool:
        """检查是否可以分配资源"""
        available = self.get_available_resources()
        return requirement.is_satisfied_by(available)
    
    def allocate(self, job_id: str, requirement: ResourceRequirement) -> bool:
        """分配资源"""
        if not self.can_allocate(requirement):
            return False
        
        self.reservations[job_id] = requirement
        
        # 更新已分配资源
        if requirement.cpu_cores:
            self.allocated_resources.cpu_cores = (self.allocated_resources.cpu_cores or 0) + requirement.cpu_cores
        if requirement.memory_mb:
            self.allocated_resources.memory_mb = (self.allocated_resources.memory_mb or 0) + requirement.memory_mb
        if requirement.gpu_count:
            self.allocated_resources.gpu_count = (self.allocated_resources.gpu_count or 0) + requirement.gpu_count
        if requirement.disk_mb:
            self.allocated_resources.disk_mb = (self.allocated_resources.disk_mb or 0) + requirement.disk_mb
        if requirement.network_bandwidth:
            self.allocated_resources.network_bandwidth = (self.allocated_resources.network_bandwidth or 0) + requirement.network_bandwidth
        
        return True
    
    def deallocate(self, job_id: str):
        """释放资源"""
        if job_id not in self.reservations:
            return
        
        requirement = self.reservations[job_id]
        
        # 更新已分配资源
        if requirement.cpu_cores:
            self.allocated_resources.cpu_cores = (self.allocated_resources.cpu_cores or 0) - requirement.cpu_cores
        if requirement.memory_mb:
            self.allocated_resources.memory_mb = (self.allocated_resources.memory_mb or 0) - requirement.memory_mb
        if requirement.gpu_count:
            self.allocated_resources.gpu_count = (self.allocated_resources.gpu_count or 0) - requirement.gpu_count
        if requirement.disk_mb:
            self.allocated_resources.disk_mb = (self.allocated_resources.disk_mb or 0) - requirement.disk_mb
        if requirement.network_bandwidth:
            self.allocated_resources.network_bandwidth = (self.allocated_resources.network_bandwidth or 0) - requirement.network_bandwidth
        
        del self.reservations[job_id]


class JobManager:
    """作业管理器"""
    
    def __init__(self, max_concurrent_jobs: int = 10,
                 total_resources: ResourceRequirement = None):
        self.max_concurrent_jobs = max_concurrent_jobs
        
        # 资源管理
        default_resources = ResourceRequirement(
            cpu_cores=8.0,
            memory_mb=16384,
            gpu_count=1,
            disk_mb=102400,
            network_bandwidth=1000
        )
        self.resource_pool = ResourcePool(total_resources or default_resources)
        
        # 作业存储
        self.jobs: Dict[str, Job] = {}
        self.templates: Dict[str, JobTemplate] = {}
        
        # 作业队列
        self.job_queue: List[Job] = []
        self.running_jobs: Dict[str, Job] = {}
        
        # 任务调度器集成
        self.task_scheduler = TaskScheduler()
        
        # 依赖图
        self.dependency_graph: Dict[str, Set[str]] = {}
        
        # 运行状态
        self._running = False
        self._manager_task = None
        
        # 统计信息
        self.stats = {
            "total_jobs": 0,
            "completed_jobs": 0,
            "failed_jobs": 0,
            "running_jobs": 0,
            "queued_jobs": 0
        }
        
        logger.info("作业管理器初始化完成")
    
    async def start(self):
        """启动作业管理器"""
        if self._running:
            return
        
        self._running = True
        await self.task_scheduler.start()
        self._manager_task = asyncio.create_task(self._manager_loop())
        
        logger.info("作业管理器启动")
    
    async def stop(self):
        """停止作业管理器"""
        self._running = False
        
        if self._manager_task:
            self._manager_task.cancel()
            try:
                await self._manager_task
            except asyncio.CancelledError:
                pass
        
        await self.task_scheduler.stop()
        
        logger.info("作业管理器停止")
    
    def create_template(self, template: JobTemplate) -> str:
        """创建作业模板"""
        self.templates[template.template_id] = template
        logger.info(f"创建作业模板: {template.name} ({template.template_id})")
        return template.template_id
    
    def get_template(self, template_id: str) -> Optional[JobTemplate]:
        """获取作业模板"""
        return self.templates.get(template_id)
    
    def list_templates(self) -> List[JobTemplate]:
        """列出所有模板"""
        return list(self.templates.values())
    
    def create_job_from_template(self, template_id: str, 
                               job_name: str,
                               parameters: Dict[str, Any] = None,
                               owner: str = "system") -> Job:
        """从模板创建作业"""
        template = self.get_template(template_id)
        if not template:
            raise ValueError(f"Template {template_id} not found")
        
        job = Job(
            job_id=str(uuid.uuid4()),
            name=job_name,
            template_id=template_id,
            job_type=template.job_type,
            owner=owner,
            command=template.command,
            script_path=template.script_path,
            environment=template.environment.copy(),
            parameters={**template.parameters, **(parameters or {})},
            resource_requirements=template.resource_requirements,
            timeout_minutes=template.timeout_minutes,
            max_retries=template.retry_count,
            tags=template.tags.copy()
        )
        
        return job
    
    def submit_job(self, job: Job) -> str:
        """提交作业"""
        if job.job_id in self.jobs:
            raise ValueError(f"Job {job.job_id} already exists")
        
        job.status = JobStatus.SUBMITTED
        job.submitted_at = datetime.utcnow()
        
        self.jobs[job.job_id] = job
        self.stats["total_jobs"] += 1
        
        # 检查依赖并加入队列
        if self._check_dependencies_satisfied(job):
            self._queue_job(job)
        
        logger.info(f"提交作业: {job.name} ({job.job_id})")
        return job.job_id
    
    def cancel_job(self, job_id: str) -> bool:
        """取消作业"""
        if job_id not in self.jobs:
            return False
        
        job = self.jobs[job_id]
        
        if job.status == JobStatus.RUNNING:
            # 取消运行中的作业
            # 这里应该终止实际的进程或任务
            job.status = JobStatus.CANCELLED
            job.completed_at = datetime.utcnow()
            
            # 释放资源
            self.resource_pool.deallocate(job_id)
            
            # 从运行队列移除
            if job_id in self.running_jobs:
                del self.running_jobs[job_id]
        
        elif job.status in [JobStatus.QUEUED, JobStatus.SUBMITTED]:
            # 取消排队中的作业
            job.status = JobStatus.CANCELLED
            job.completed_at = datetime.utcnow()
            
            # 从队列移除
            self.job_queue = [j for j in self.job_queue if j.job_id != job_id]
        
        logger.info(f"取消作业: {job_id}")
        return True
    
    def pause_job(self, job_id: str) -> bool:
        """暂停作业"""
        if job_id not in self.jobs:
            return False
        
        job = self.jobs[job_id]
        
        if job.status == JobStatus.RUNNING:
            # 暂停运行中的作业
            job.status = JobStatus.PAUSED
            logger.info(f"暂停作业: {job_id}")
            return True
        
        return False
    
    def resume_job(self, job_id: str) -> bool:
        """恢复作业"""
        if job_id not in self.jobs:
            return False
        
        job = self.jobs[job_id]
        
        if job.status == JobStatus.PAUSED:
            job.status = JobStatus.RUNNING
            logger.info(f"恢复作业: {job_id}")
            return True
        
        return False
    
    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """获取作业状态"""
        if job_id not in self.jobs:
            return None
        
        job = self.jobs[job_id]
        return job.to_dict()
    
    def list_jobs(self, status_filter: Optional[JobStatus] = None,
                 owner_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """列出作业"""
        jobs = []
        
        for job in self.jobs.values():
            if status_filter and job.status != status_filter:
                continue
            if owner_filter and job.owner != owner_filter:
                continue
            
            jobs.append(job.to_dict())
        
        return jobs
    
    def get_manager_stats(self) -> Dict[str, Any]:
        """获取管理器统计信息"""
        running_count = len([j for j in self.jobs.values() if j.status == JobStatus.RUNNING])
        queued_count = len([j for j in self.jobs.values() if j.status == JobStatus.QUEUED])
        
        return {
            **self.stats,
            "running_jobs": running_count,
            "queued_jobs": queued_count,
            "total_templates": len(self.templates),
            "available_resources": self.resource_pool.get_available_resources().to_dict()
        }
    
    def _queue_job(self, job: Job):
        """将作业加入队列"""
        job.status = JobStatus.QUEUED
        
        # 按优先级插入队列
        inserted = False
        for i, queued_job in enumerate(self.job_queue):
            if job.priority < queued_job.priority:
                self.job_queue.insert(i, job)
                inserted = True
                break
        
        if not inserted:
            self.job_queue.append(job)
        
        self.stats["queued_jobs"] += 1
    
    def _check_dependencies_satisfied(self, job: Job) -> bool:
        """检查作业依赖是否满足"""
        for dep_job_id in job.dependencies:
            if dep_job_id not in self.jobs:
                return False
            
            dep_job = self.jobs[dep_job_id]
            if dep_job.status != JobStatus.COMPLETED:
                return False
        
        return True
    
    async def _manager_loop(self):
        """管理器主循环"""
        while self._running:
            try:
                # 检查并启动可运行的作业
                while (self.job_queue and 
                       len(self.running_jobs) < self.max_concurrent_jobs):
                    
                    job = self.job_queue[0]
                    
                    # 检查资源是否可用
                    if job.resource_requirements:
                        if not self.resource_pool.can_allocate(job.resource_requirements):
                            break  # 资源不足，等待
                        
                        # 分配资源
                        if not self.resource_pool.allocate(job.job_id, job.resource_requirements):
                            break
                    
                    # 从队列移除并开始执行
                    self.job_queue.pop(0)
                    await self._start_job(job)
                
                # 检查依赖关系，解锁等待的作业
                for job in self.jobs.values():
                    if (job.status == JobStatus.SUBMITTED and 
                        self._check_dependencies_satisfied(job)):
                        self._queue_job(job)
                
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"管理器循环错误: {e}")
                await asyncio.sleep(5)
    
    async def _start_job(self, job: Job):
        """启动作业执行"""
        job.status = JobStatus.RUNNING
        job.started_at = datetime.utcnow()
        
        self.running_jobs[job.job_id] = job
        self.stats["running_jobs"] += 1
        self.stats["queued_jobs"] -= 1
        
        # 创建执行任务
        exec_task = asyncio.create_task(self._execute_job(job))
        
        logger.info(f"开始执行作业: {job.name} ({job.job_id})")
    
    async def _execute_job(self, job: Job):
        """执行作业"""
        try:
            if job.script_path:
                # 执行脚本
                result = await self._execute_script(job)
            elif job.command:
                # 执行命令
                result = await self._execute_command(job)
            else:
                raise ValueError("No script or command specified")
            
            # 作业成功完成
            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.utcnow()
            job.exit_code = 0
            job.output = result
            
            self.stats["completed_jobs"] += 1
            
            logger.info(f"作业执行成功: {job.job_id}")
            
        except asyncio.TimeoutError:
            job.status = JobStatus.TIMEOUT
            job.completed_at = datetime.utcnow()
            job.error_message = "Job execution timeout"
            
            self.stats["failed_jobs"] += 1
            logger.warning(f"作业执行超时: {job.job_id}")
            
        except Exception as e:
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            
            # 检查重试
            if job.retry_count < job.max_retries:
                job.retry_count += 1
                job.status = JobStatus.QUEUED
                
                # 重新加入队列
                self._queue_job(job)
                logger.info(f"作业重试调度: {job.job_id} (第{job.retry_count}次)")
            else:
                job.status = JobStatus.FAILED
                job.exit_code = 1
                self.stats["failed_jobs"] += 1
                logger.error(f"作业执行失败: {job.job_id}, 错误: {e}")
        
        finally:
            # 清理
            if job.job_id in self.running_jobs:
                del self.running_jobs[job.job_id]
                self.stats["running_jobs"] -= 1
            
            # 释放资源
            if job.resource_requirements:
                self.resource_pool.deallocate(job.job_id)
    
    async def _execute_script(self, job: Job) -> str:
        """执行脚本文件"""
        if not job.script_path or not Path(job.script_path).exists():
            raise FileNotFoundError(f"Script not found: {job.script_path}")
        
        # 这里应该实现实际的脚本执行逻辑
        # 使用subprocess或其他方式执行脚本
        await asyncio.sleep(2)  # 模拟执行时间
        return f"Script {job.script_path} executed successfully"
    
    async def _execute_command(self, job: Job) -> str:
        """执行命令"""
        if not job.command:
            raise ValueError("No command specified")
        
        # 这里应该实现实际的命令执行逻辑
        await asyncio.sleep(1)  # 模拟执行时间
        return f"Command '{job.command}' executed successfully"


# 便利函数
def create_job_template(name: str,
                       description: str,
                       job_type: JobType,
                       script_path: str = None,
                       command: str = None,
                       resource_requirements: ResourceRequirement = None,
                       timeout_minutes: int = None,
                       parameters: Dict[str, Any] = None,
                       environment: Dict[str, str] = None,
                       tags: List[str] = None) -> JobTemplate:
    """创建作业模板"""
    return JobTemplate(
        template_id=str(uuid.uuid4()),
        name=name,
        description=description,
        job_type=job_type,
        script_path=script_path,
        command=command,
        resource_requirements=resource_requirements,
        timeout_minutes=timeout_minutes,
        parameters=parameters or {},
        environment=environment or {},
        tags=tags or []
    )


def create_resource_requirement(cpu_cores: float = None,
                              memory_mb: int = None,
                              gpu_count: int = None,
                              disk_mb: int = None,
                              network_bandwidth: int = None) -> ResourceRequirement:
    """创建资源需求"""
    return ResourceRequirement(
        cpu_cores=cpu_cores,
        memory_mb=memory_mb,
        gpu_count=gpu_count,
        disk_mb=disk_mb,
        network_bandwidth=network_bandwidth
    )


if __name__ == "__main__":
    # 测试代码
    async def main():
        # 创建作业管理器
        manager = JobManager(max_concurrent_jobs=3)
        await manager.start()
        
        try:
            # 创建模板
            template = create_job_template(
                name="数据处理模板",
                description="用于数据处理的标准模板",
                job_type=JobType.BATCH,
                command="python process_data.py",
                resource_requirements=create_resource_requirement(
                    cpu_cores=2.0,
                    memory_mb=4096
                ),
                timeout_minutes=30,
                parameters={"input_file": "", "output_file": ""}
            )
            
            manager.create_template(template)
            
            # 从模板创建作业
            job1 = manager.create_job_from_template(
                template.template_id,
                "数据处理作业1",
                parameters={"input_file": "data1.csv", "output_file": "result1.csv"}
            )
            
            job2 = manager.create_job_from_template(
                template.template_id,
                "数据处理作业2", 
                parameters={"input_file": "data2.csv", "output_file": "result2.csv"}
            )
            
            # 提交作业
            manager.submit_job(job1)
            manager.submit_job(job2)
            
            # 等待执行
            await asyncio.sleep(10)
            
            # 打印统计信息
            stats = manager.get_manager_stats()
            print(f"作业管理器统计: {json.dumps(stats, indent=2, ensure_ascii=False)}")
            
            # 打印作业状态
            for job_status in manager.list_jobs():
                print(f"作业状态: {json.dumps(job_status, indent=2, ensure_ascii=False)}")
            
        finally:
            await manager.stop()
    
    # 运行测试
    asyncio.run(main())