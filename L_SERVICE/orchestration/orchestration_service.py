"""
编排服务模块
企业级服务编排与协调系统

功能特性:
- 服务编排和协调
- 工作流和作业统一管理
- 微服务协调和通信
- 服务依赖管理
- 分布式事务协调
- 服务监控和健康检查
- 容错和恢复机制

Author: Claude-06-OPT
Date: 2025-08-29
Version: 1.0.0
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
import uuid
import json
from contextlib import asynccontextmanager

from L_SERVICE.orchestration.base.services.base_service import BaseService
from L_SERVICE.orchestration.interfaces.service_interface import IService
from L_SERVICE.orchestration.workflow_engine import WorkflowEngine
from L_SERVICE.orchestration.task_scheduler import TaskScheduler
from L_SERVICE.orchestration.job_manager import JobManager
from L_SERVICE.orchestration.monitoring.service_discovery import ServiceDiscovery


logger = logging.getLogger(__name__)


class OrchestrationPattern(str, Enum):
    """编排模式枚举"""
    CHOREOGRAPHY = "choreography"   # 舞蹈编排(去中心化)
    ORCHESTRATION = "orchestration" # 管弦乐编排(中心化)
    SAGA = "saga"                  # Saga事务模式
    PIPELINE = "pipeline"          # 管道模式
    EVENT_DRIVEN = "event_driven"  # 事件驱动模式


class ServiceState(str, Enum):
    """服务状态枚举"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class ServiceEndpoint:
    """服务端点定义"""
    service_id: str
    name: str
    url: str
    method: str = "POST"
    timeout: int = 30
    retry_count: int = 3
    circuit_breaker_enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "service_id": self.service_id,
            "name": self.name,
            "url": self.url,
            "method": self.method,
            "timeout": self.timeout,
            "retry_count": self.retry_count,
            "circuit_breaker_enabled": self.circuit_breaker_enabled,
            "metadata": self.metadata
        }


@dataclass
class OrchestrationStep:
    """编排步骤定义"""
    step_id: str
    name: str
    service_endpoint: ServiceEndpoint
    input_mapping: Dict[str, str] = field(default_factory=dict)
    output_mapping: Dict[str, str] = field(default_factory=dict)
    condition: Optional[str] = None  # 执行条件
    parallel_group: Optional[str] = None  # 并行组ID
    compensation: Optional['OrchestrationStep'] = None  # 补偿步骤
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "name": self.name,
            "service_endpoint": self.service_endpoint.to_dict(),
            "input_mapping": self.input_mapping,
            "output_mapping": self.output_mapping,
            "condition": self.condition,
            "parallel_group": self.parallel_group,
            "compensation": self.compensation.to_dict() if self.compensation else None
        }


@dataclass
class OrchestrationDefinition:
    """编排定义"""
    orchestration_id: str
    name: str
    description: str
    pattern: OrchestrationPattern
    steps: List[OrchestrationStep] = field(default_factory=list)
    timeout: int = 300  # 总超时时间(秒)
    retry_policy: Dict[str, Any] = field(default_factory=dict)
    compensation_enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "orchestration_id": self.orchestration_id,
            "name": self.name,
            "description": self.description,
            "pattern": self.pattern.value,
            "steps": [step.to_dict() for step in self.steps],
            "timeout": self.timeout,
            "retry_policy": self.retry_policy,
            "compensation_enabled": self.compensation_enabled,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat()
        }


@dataclass
class OrchestrationExecution:
    """编排执行实例"""
    execution_id: str
    orchestration_id: str
    status: str = "pending"
    input_data: Dict[str, Any] = field(default_factory=dict)
    output_data: Dict[str, Any] = field(default_factory=dict)
    context: Dict[str, Any] = field(default_factory=dict)
    step_executions: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    error_info: Optional[Dict[str, Any]] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    compensation_executed: bool = False
    
    def get_duration(self) -> Optional[timedelta]:
        """获取执行时长"""
        if self.started_at and self.completed_at:
            return self.completed_at - self.started_at
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "execution_id": self.execution_id,
            "orchestration_id": self.orchestration_id,
            "status": self.status,
            "input_data": self.input_data,
            "output_data": self.output_data,
            "context": self.context,
            "step_executions": self.step_executions,
            "error_info": self.error_info,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "compensation_executed": self.compensation_executed,
            "duration": str(self.get_duration()) if self.get_duration() else None
        }


class CircuitBreaker:
    """熔断器实现"""
    
    def __init__(self, failure_threshold: int = 5,
                 timeout: int = 60,
                 expected_exception: type = Exception):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.expected_exception = expected_exception
        
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half-open
    
    async def call(self, func: Callable, *args, **kwargs):
        """执行受保护的调用"""
        if self.state == "open":
            if self._should_attempt_reset():
                self.state = "half-open"
            else:
                raise Exception("Circuit breaker is open")
        
        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except self.expected_exception as e:
            self._on_failure()
            raise e
    
    def _should_attempt_reset(self) -> bool:
        """检查是否应该尝试重置"""
        if self.last_failure_time is None:
            return True
        
        return datetime.utcnow() - self.last_failure_time > timedelta(seconds=self.timeout)
    
    def _on_success(self):
        """成功时的处理"""
        self.failure_count = 0
        self.state = "closed"
    
    def _on_failure(self):
        """失败时的处理"""
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "open"


class OrchestrationService(BaseService):
    """编排服务实现"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        
        # 核心组件
        self.workflow_engine = WorkflowEngine(config)
        self.task_scheduler = TaskScheduler()
        self.job_manager = JobManager()
        self.service_discovery = ServiceDiscovery(config)
        
        # 编排存储
        self.orchestrations: Dict[str, OrchestrationDefinition] = {}
        self.executions: Dict[str, OrchestrationExecution] = {}
        
        # 服务状态管理
        self.service_states: Dict[str, ServiceState] = {}
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        
        # HTTP客户端会话
        self._session = None
        
        # 统计信息
        self.stats = {
            "total_orchestrations": 0,
            "total_executions": 0,
            "successful_executions": 0,
            "failed_executions": 0,
            "avg_execution_time": 0.0
        }
        
        logger.info("编排服务初始化完成")
    
    async def start(self):
        """启动服务"""
        await super().start()
        
        # 启动核心组件
        await self.task_scheduler.start()
        await self.job_manager.start()
        
        # 初始化HTTP会话
        import aiohttp
        self._session = aiohttp.ClientSession()
        
        logger.info("编排服务启动")
    
    async def stop(self):
        """停止服务"""
        # 停止核心组件
        await self.task_scheduler.stop()
        await self.job_manager.stop()
        
        # 关闭HTTP会话
        if self._session:
            await self._session.close()
        
        await super().stop()
        logger.info("编排服务停止")
    
    def register_orchestration(self, orchestration: OrchestrationDefinition) -> str:
        """注册编排定义"""
        self.orchestrations[orchestration.orchestration_id] = orchestration
        self.stats["total_orchestrations"] += 1
        
        logger.info(f"注册编排定义: {orchestration.name} ({orchestration.orchestration_id})")
        return orchestration.orchestration_id
    
    def get_orchestration(self, orchestration_id: str) -> Optional[OrchestrationDefinition]:
        """获取编排定义"""
        return self.orchestrations.get(orchestration_id)
    
    def list_orchestrations(self) -> List[OrchestrationDefinition]:
        """列出所有编排定义"""
        return list(self.orchestrations.values())
    
    async def execute_orchestration(self, orchestration_id: str,
                                  input_data: Dict[str, Any] = None,
                                  context: Dict[str, Any] = None) -> str:
        """执行编排"""
        orchestration = self.get_orchestration(orchestration_id)
        if not orchestration:
            raise ValueError(f"Orchestration {orchestration_id} not found")
        
        # 创建执行实例
        execution = OrchestrationExecution(
            execution_id=str(uuid.uuid4()),
            orchestration_id=orchestration_id,
            input_data=input_data or {},
            context=context or {},
            started_at=datetime.utcnow()
        )
        
        self.executions[execution.execution_id] = execution
        self.stats["total_executions"] += 1
        
        # 异步执行编排
        asyncio.create_task(self._execute_orchestration_async(orchestration, execution))
        
        logger.info(f"开始执行编排: {execution.execution_id}")
        return execution.execution_id
    
    async def cancel_execution(self, execution_id: str) -> bool:
        """取消编排执行"""
        if execution_id not in self.executions:
            return False
        
        execution = self.executions[execution_id]
        execution.status = "cancelled"
        execution.completed_at = datetime.utcnow()
        
        logger.info(f"取消编排执行: {execution_id}")
        return True
    
    def get_execution_status(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """获取执行状态"""
        if execution_id not in self.executions:
            return None
        
        execution = self.executions[execution_id]
        return execution.to_dict()
    
    def get_service_stats(self) -> Dict[str, Any]:
        """获取服务统计"""
        return {
            **self.stats,
            "active_executions": len([e for e in self.executions.values() if e.status == "running"]),
            "service_states": {k: v.value for k, v in self.service_states.items()},
            "circuit_breaker_states": {k: v.state for k, v in self.circuit_breakers.items()}
        }
    
    async def _execute_orchestration_async(self, orchestration: OrchestrationDefinition,
                                         execution: OrchestrationExecution):
        """异步执行编排"""
        try:
            execution.status = "running"
            
            if orchestration.pattern == OrchestrationPattern.ORCHESTRATION:
                await self._execute_orchestration_pattern(orchestration, execution)
            elif orchestration.pattern == OrchestrationPattern.PIPELINE:
                await self._execute_pipeline_pattern(orchestration, execution)
            elif orchestration.pattern == OrchestrationPattern.SAGA:
                await self._execute_saga_pattern(orchestration, execution)
            elif orchestration.pattern == OrchestrationPattern.EVENT_DRIVEN:
                await self._execute_event_driven_pattern(orchestration, execution)
            else:
                await self._execute_choreography_pattern(orchestration, execution)
            
            # 执行成功
            execution.status = "completed"
            execution.completed_at = datetime.utcnow()
            self.stats["successful_executions"] += 1
            
            logger.info(f"编排执行成功: {execution.execution_id}")
            
        except Exception as e:
            # 执行失败
            execution.status = "failed"
            execution.completed_at = datetime.utcnow()
            execution.error_info = {
                "error_type": type(e).__name__,
                "error_message": str(e)
            }
            
            self.stats["failed_executions"] += 1
            
            # 执行补偿逻辑
            if orchestration.compensation_enabled:
                await self._execute_compensation(orchestration, execution)
            
            logger.error(f"编排执行失败: {execution.execution_id}, 错误: {e}")
    
    async def _execute_orchestration_pattern(self, orchestration: OrchestrationDefinition,
                                           execution: OrchestrationExecution):
        """执行中心化编排模式"""
        for step in orchestration.steps:
            if execution.status == "cancelled":
                break
            
            # 检查执行条件
            if step.condition and not self._evaluate_condition(step.condition, execution.context):
                continue
            
            # 执行步骤
            await self._execute_step(step, execution)
    
    async def _execute_pipeline_pattern(self, orchestration: OrchestrationDefinition,
                                      execution: OrchestrationExecution):
        """执行管道模式"""
        # 管道模式按顺序执行，每个步骤的输出作为下个步骤的输入
        pipeline_data = execution.input_data.copy()
        
        for step in orchestration.steps:
            if execution.status == "cancelled":
                break
            
            # 使用管道数据作为输入
            step_input = self._map_input_data(step.input_mapping, pipeline_data, execution.context)
            step_result = await self._execute_step_with_data(step, step_input, execution)
            
            # 输出映射到管道数据
            pipeline_data.update(self._map_output_data(step.output_mapping, step_result))
        
        execution.output_data = pipeline_data
    
    async def _execute_saga_pattern(self, orchestration: OrchestrationDefinition,
                                  execution: OrchestrationExecution):
        """执行Saga事务模式"""
        executed_steps = []
        
        try:
            for step in orchestration.steps:
                if execution.status == "cancelled":
                    break
                
                await self._execute_step(step, execution)
                executed_steps.append(step)
                
        except Exception as e:
            # 执行补偿事务
            logger.warning(f"Saga事务失败，开始执行补偿: {e}")
            
            for step in reversed(executed_steps):
                if step.compensation:
                    try:
                        await self._execute_step(step.compensation, execution)
                    except Exception as comp_error:
                        logger.error(f"补偿步骤执行失败: {comp_error}")
            
            execution.compensation_executed = True
            raise e
    
    async def _execute_event_driven_pattern(self, orchestration: OrchestrationDefinition,
                                          execution: OrchestrationExecution):
        """执行事件驱动模式"""
        # 事件驱动模式通过事件总线协调服务
        # 这里简化实现为并行执行
        tasks = []
        
        for step in orchestration.steps:
            task = asyncio.create_task(self._execute_step(step, execution))
            tasks.append(task)
        
        # 等待所有任务完成
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _execute_choreography_pattern(self, orchestration: OrchestrationDefinition,
                                          execution: OrchestrationExecution):
        """执行舞蹈编排模式(去中心化)"""
        # 舞蹈编排模式让服务自己协调
        # 这里简化为并行组执行
        
        # 按并行组分组步骤
        parallel_groups = {}
        sequential_steps = []
        
        for step in orchestration.steps:
            if step.parallel_group:
                if step.parallel_group not in parallel_groups:
                    parallel_groups[step.parallel_group] = []
                parallel_groups[step.parallel_group].append(step)
            else:
                sequential_steps.append(step)
        
        # 先执行顺序步骤
        for step in sequential_steps:
            await self._execute_step(step, execution)
        
        # 并行执行各组
        group_tasks = []
        for group_name, group_steps in parallel_groups.items():
            group_task = asyncio.create_task(self._execute_parallel_steps(group_steps, execution))
            group_tasks.append(group_task)
        
        await asyncio.gather(*group_tasks, return_exceptions=True)
    
    async def _execute_parallel_steps(self, steps: List[OrchestrationStep],
                                    execution: OrchestrationExecution):
        """并行执行步骤组"""
        tasks = []
        
        for step in steps:
            task = asyncio.create_task(self._execute_step(step, execution))
            tasks.append(task)
        
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _execute_step(self, step: OrchestrationStep,
                          execution: OrchestrationExecution):
        """执行单个步骤"""
        step_input = self._map_input_data(step.input_mapping, execution.input_data, execution.context)
        result = await self._execute_step_with_data(step, step_input, execution)
        
        # 输出映射到执行上下文
        output_data = self._map_output_data(step.output_mapping, result)
        execution.context.update(output_data)
        
        return result
    
    async def _execute_step_with_data(self, step: OrchestrationStep,
                                    input_data: Dict[str, Any],
                                    execution: OrchestrationExecution) -> Dict[str, Any]:
        """使用指定数据执行步骤"""
        service_endpoint = step.service_endpoint
        step_execution = {
            "started_at": datetime.utcnow().isoformat(),
            "input_data": input_data,
            "status": "running"
        }
        
        try:
            # 获取或创建熔断器
            if service_endpoint.circuit_breaker_enabled:
                circuit_breaker = self._get_circuit_breaker(service_endpoint.service_id)
                result = await circuit_breaker.call(
                    self._call_service_endpoint,
                    service_endpoint, input_data
                )
            else:
                result = await self._call_service_endpoint(service_endpoint, input_data)
            
            step_execution.update({
                "completed_at": datetime.utcnow().isoformat(),
                "status": "completed",
                "output_data": result
            })
            
            execution.step_executions[step.step_id] = step_execution
            return result
            
        except Exception as e:
            step_execution.update({
                "completed_at": datetime.utcnow().isoformat(),
                "status": "failed",
                "error": str(e)
            })
            
            execution.step_executions[step.step_id] = step_execution
            raise e
    
    async def _call_service_endpoint(self, endpoint: ServiceEndpoint,
                                   data: Dict[str, Any]) -> Dict[str, Any]:
        """调用服务端点"""
        if not self._session:
            raise RuntimeError("HTTP session not initialized")
        
        timeout = aiohttp.ClientTimeout(total=endpoint.timeout)
        
        async with self._session.request(
            endpoint.method,
            endpoint.url,
            json=data,
            timeout=timeout
        ) as response:
            if response.status >= 400:
                error_text = await response.text()
                raise Exception(f"Service call failed: {response.status} - {error_text}")
            
            return await response.json()
    
    def _get_circuit_breaker(self, service_id: str) -> CircuitBreaker:
        """获取或创建熔断器"""
        if service_id not in self.circuit_breakers:
            self.circuit_breakers[service_id] = CircuitBreaker()
        
        return self.circuit_breakers[service_id]
    
    def _map_input_data(self, mapping: Dict[str, str],
                       input_data: Dict[str, Any],
                       context: Dict[str, Any]) -> Dict[str, Any]:
        """映射输入数据"""
        if not mapping:
            return input_data
        
        mapped_data = {}
        all_data = {**input_data, **context}
        
        for target_key, source_path in mapping.items():
            # 简化的路径解析，实际应支持复杂路径如 "data.user.name"
            if source_path in all_data:
                mapped_data[target_key] = all_data[source_path]
        
        return mapped_data
    
    def _map_output_data(self, mapping: Dict[str, str],
                        output_data: Dict[str, Any]) -> Dict[str, Any]:
        """映射输出数据"""
        if not mapping:
            return output_data
        
        mapped_data = {}
        
        for target_key, source_path in mapping.items():
            if source_path in output_data:
                mapped_data[target_key] = output_data[source_path]
        
        return mapped_data
    
    def _evaluate_condition(self, condition: str, context: Dict[str, Any]) -> bool:
        """评估执行条件"""
        # 简化的条件评估，实际应该支持更复杂的表达式
        try:
            # 使用eval进行简单条件评估(生产环境应使用更安全的方式)
            return eval(condition, {"__builtins__": {}}, context)
        except:
            return True  # 条件评估失败时默认执行
    
    async def _execute_compensation(self, orchestration: OrchestrationDefinition,
                                  execution: OrchestrationExecution):
        """执行补偿逻辑"""
        logger.info(f"开始执行补偿逻辑: {execution.execution_id}")
        
        # 获取已执行的步骤
        executed_steps = [
            step for step in orchestration.steps
            if step.step_id in execution.step_executions and
               execution.step_executions[step.step_id].get("status") == "completed"
        ]
        
        # 反向执行补偿步骤
        for step in reversed(executed_steps):
            if step.compensation:
                try:
                    await self._execute_step(step.compensation, execution)
                except Exception as e:
                    logger.error(f"补偿步骤执行失败: {step.step_id}, 错误: {e}")
        
        execution.compensation_executed = True


# 便利函数
def create_service_endpoint(service_id: str, name: str, url: str,
                          method: str = "POST", timeout: int = 30,
                          retry_count: int = 3) -> ServiceEndpoint:
    """创建服务端点"""
    return ServiceEndpoint(
        service_id=service_id,
        name=name,
        url=url,
        method=method,
        timeout=timeout,
        retry_count=retry_count
    )


def create_orchestration_step(name: str, service_endpoint: ServiceEndpoint,
                            input_mapping: Dict[str, str] = None,
                            output_mapping: Dict[str, str] = None,
                            condition: str = None,
                            parallel_group: str = None) -> OrchestrationStep:
    """创建编排步骤"""
    return OrchestrationStep(
        step_id=str(uuid.uuid4()),
        name=name,
        service_endpoint=service_endpoint,
        input_mapping=input_mapping or {},
        output_mapping=output_mapping or {},
        condition=condition,
        parallel_group=parallel_group
    )


def create_orchestration(name: str, description: str,
                        pattern: OrchestrationPattern,
                        steps: List[OrchestrationStep] = None,
                        timeout: int = 300) -> OrchestrationDefinition:
    """创建编排定义"""
    return OrchestrationDefinition(
        orchestration_id=str(uuid.uuid4()),
        name=name,
        description=description,
        pattern=pattern,
        steps=steps or [],
        timeout=timeout
    )


if __name__ == "__main__":
    # 测试代码
    async def main():
        service = OrchestrationService()
        await service.start()
        
        try:
            # 创建服务端点
            user_service = create_service_endpoint(
                "user-service",
                "用户服务",
                "http://localhost:8001/api/users"
            )
            
            order_service = create_service_endpoint(
                "order-service", 
                "订单服务",
                "http://localhost:8002/api/orders"
            )
            
            # 创建编排步骤
            step1 = create_orchestration_step(
                "验证用户",
                user_service,
                input_mapping={"user_id": "user_id"},
                output_mapping={"validated_user": "user"}
            )
            
            step2 = create_orchestration_step(
                "创建订单",
                order_service,
                input_mapping={"user": "validated_user", "items": "order_items"},
                output_mapping={"order": "order"}
            )
            
            # 创建编排定义
            orchestration = create_orchestration(
                "用户下单流程",
                "用户下单的完整业务流程",
                OrchestrationPattern.PIPELINE,
                [step1, step2]
            )
            
            # 注册编排
            service.register_orchestration(orchestration)
            
            # 执行编排(模拟)
            input_data = {
                "user_id": "12345",
                "order_items": [{"product_id": "abc", "quantity": 2}]
            }
            
            print(f"编排定义: {json.dumps(orchestration.to_dict(), indent=2, ensure_ascii=False)}")
            
            # execution_id = await service.execute_orchestration(
            #     orchestration.orchestration_id, 
            #     input_data
            # )
            
            # print(f"开始执行编排: {execution_id}")
            
        finally:
            await service.stop()
    
    # 运行测试
    asyncio.run(main())