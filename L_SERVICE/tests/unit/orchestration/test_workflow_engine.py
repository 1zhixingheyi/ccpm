"""
工作流引擎单元测试

测试工作流引擎的核心功能：
1. 工作流定义和注册
2. 工作流实例创建和执行
3. 步骤执行和状态管理
4. 错误处理和重试机制
5. 并发执行和资源管理
6. 条件分支和循环执行

Author: Claude-06-OPT (Service Layer测试完善专家)
Created: 2025-08-29
Version: v1.0
Coverage Target: 95%+
"""

import pytest
import asyncio
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, List
from unittest.mock import Mock, AsyncMock, patch

# 工作流引擎导入
from orchestration.workflow_engine import (
    WorkflowEngine,
    WorkflowExecutionError,
    StepExecutionError
)

# 模型和接口导入 (假设路径)
from base.models.workflow_models import (
    WorkflowDefinition,
    WorkflowInstance, 
    StepDefinition,
    StepExecution,
    WorkflowResult,
    ExecutionStatus,
    StepType
)
from base.interfaces.workflow_interface import IStepExecutor

# 测试工具导入
from tests.utils.test_helpers import AsyncTestHelper, create_test_config


@pytest.fixture
def workflow_engine():
    """创建工作流引擎测试实例"""
    config = create_test_config()
    return WorkflowEngine(config)


@pytest.fixture
async def initialized_engine(workflow_engine):
    """创建已初始化的工作流引擎"""
    await workflow_engine.initialize()
    yield workflow_engine
    await workflow_engine.shutdown()


@pytest.fixture
def simple_workflow_definition():
    """创建简单工作流定义"""
    step1 = StepDefinition(
        step_id="step_1",
        name="数据获取",
        step_type=StepType.DATA_FETCH,
        parameters={"symbol": "000001.SZ"},
        timeout_seconds=30
    )
    
    step2 = StepDefinition(
        step_id="step_2", 
        name="数据处理",
        step_type=StepType.DATA_PROCESS,
        parameters={"process_type": "normalize"},
        dependencies=["step_1"]
    )
    
    return WorkflowDefinition(
        workflow_id="test_workflow_001",
        name="测试工作流",
        description="用于测试的简单工作流",
        steps=[step1, step2],
        version="1.0"
    )


@pytest.fixture
def parallel_workflow_definition():
    """创建并行执行工作流定义"""
    step1 = StepDefinition(
        step_id="parallel_1",
        name="并行任务1", 
        step_type=StepType.PARALLEL_TASK,
        parallel_group="group_1"
    )
    
    step2 = StepDefinition(
        step_id="parallel_2",
        name="并行任务2",
        step_type=StepType.PARALLEL_TASK, 
        parallel_group="group_1"
    )
    
    step3 = StepDefinition(
        step_id="final_step",
        name="汇总步骤",
        step_type=StepType.DATA_AGGREGATE,
        dependencies=["parallel_1", "parallel_2"]
    )
    
    return WorkflowDefinition(
        workflow_id="parallel_workflow_001",
        name="并行测试工作流",
        description="测试并行执行的工作流",
        steps=[step1, step2, step3],
        version="1.0"
    )


class MockStepExecutor(IStepExecutor):
    """Mock步骤执行器"""
    
    def __init__(self, execution_time: float = 0.1, should_fail: bool = False):
        self.execution_time = execution_time
        self.should_fail = should_fail
        self.execution_count = 0
    
    async def execute(self, step: StepDefinition, context: Dict[str, Any]) -> Dict[str, Any]:
        """执行步骤"""
        self.execution_count += 1
        await asyncio.sleep(self.execution_time)
        
        if self.should_fail:
            raise StepExecutionError(f"Mock execution failure for step: {step.step_id}")
        
        return {
            "result": f"Mock result for {step.step_id}",
            "execution_count": self.execution_count,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def get_step_type(self) -> StepType:
        return StepType.CUSTOM


@pytest.mark.asyncio
class TestWorkflowEngine:
    """工作流引擎测试类"""
    
    async def test_engine_initialization(self, workflow_engine):
        """测试工作流引擎初始化"""
        assert not workflow_engine._running
        assert len(workflow_engine.step_executors) == 0
        
        await workflow_engine.initialize()
        
        assert workflow_engine._running
        assert len(workflow_engine.step_executors) > 0  # 内置执行器已注册
    
    async def test_engine_shutdown(self, initialized_engine):
        """测试工作流引擎关闭"""
        assert initialized_engine._running
        
        await initialized_engine.shutdown()
        
        assert not initialized_engine._running
        assert len(initialized_engine._execution_tasks) == 0
    
    async def test_workflow_registration(self, initialized_engine, simple_workflow_definition):
        """测试工作流注册"""
        workflow_id = await initialized_engine.register_workflow(simple_workflow_definition)
        
        assert workflow_id == simple_workflow_definition.workflow_id
        assert workflow_id in initialized_engine.workflows
        assert initialized_engine.workflows[workflow_id] == simple_workflow_definition
    
    async def test_duplicate_workflow_registration(self, initialized_engine, simple_workflow_definition):
        """测试重复工作流注册"""
        await initialized_engine.register_workflow(simple_workflow_definition)
        
        with pytest.raises(ValueError, match="already registered"):
            await initialized_engine.register_workflow(simple_workflow_definition)
    
    async def test_workflow_unregistration(self, initialized_engine, simple_workflow_definition):
        """测试工作流注销"""
        workflow_id = await initialized_engine.register_workflow(simple_workflow_definition)
        
        result = await initialized_engine.unregister_workflow(workflow_id)
        
        assert result is True
        assert workflow_id not in initialized_engine.workflows
    
    async def test_step_executor_registration(self, initialized_engine):
        """测试步骤执行器注册"""
        mock_executor = MockStepExecutor()
        
        initialized_engine.register_step_executor(StepType.CUSTOM, mock_executor)
        
        assert StepType.CUSTOM in initialized_engine.step_executors
        assert initialized_engine.step_executors[StepType.CUSTOM] == mock_executor
    
    async def test_simple_workflow_execution(self, initialized_engine, simple_workflow_definition):
        """测试简单工作流执行"""
        # 注册Mock执行器
        mock_executor = MockStepExecutor()
        initialized_engine.register_step_executor(StepType.DATA_FETCH, mock_executor)
        initialized_engine.register_step_executor(StepType.DATA_PROCESS, mock_executor)
        
        # 注册工作流
        await initialized_engine.register_workflow(simple_workflow_definition)
        
        # 执行工作流
        execution_id = await initialized_engine.start_workflow_execution(
            simple_workflow_definition.workflow_id,
            input_data={"test_input": "test_value"}
        )
        
        # 等待执行完成
        result = await initialized_engine.wait_for_completion(execution_id, timeout=5)
        
        assert result is not None
        assert result.status == ExecutionStatus.COMPLETED
        assert mock_executor.execution_count == 2  # 两个步骤都执行了
    
    async def test_parallel_workflow_execution(self, initialized_engine, parallel_workflow_definition):
        """测试并行工作流执行"""
        # 注册Mock执行器
        mock_executor = MockStepExecutor(execution_time=0.2)
        initialized_engine.register_step_executor(StepType.PARALLEL_TASK, mock_executor)
        initialized_engine.register_step_executor(StepType.DATA_AGGREGATE, mock_executor)
        
        # 注册工作流
        await initialized_engine.register_workflow(parallel_workflow_definition)
        
        # 执行工作流
        start_time = datetime.utcnow()
        execution_id = await initialized_engine.start_workflow_execution(
            parallel_workflow_definition.workflow_id
        )
        
        # 等待执行完成
        result = await initialized_engine.wait_for_completion(execution_id, timeout=5)
        end_time = datetime.utcnow()
        
        execution_time = (end_time - start_time).total_seconds()
        
        assert result.status == ExecutionStatus.COMPLETED
        assert mock_executor.execution_count == 3  # 三个步骤都执行了
        # 并行执行应该比顺序执行快
        assert execution_time < 0.7  # 0.2 + 0.2 + 0.2，但前两个并行执行
    
    async def test_workflow_execution_with_failure(self, initialized_engine, simple_workflow_definition):
        """测试包含失败步骤的工作流执行"""
        # 注册会失败的Mock执行器
        failing_executor = MockStepExecutor(should_fail=True)
        success_executor = MockStepExecutor()
        
        initialized_engine.register_step_executor(StepType.DATA_FETCH, success_executor)
        initialized_engine.register_step_executor(StepType.DATA_PROCESS, failing_executor)
        
        # 注册工作流
        await initialized_engine.register_workflow(simple_workflow_definition)
        
        # 执行工作流
        execution_id = await initialized_engine.start_workflow_execution(
            simple_workflow_definition.workflow_id
        )
        
        # 等待执行完成
        result = await initialized_engine.wait_for_completion(execution_id, timeout=5)
        
        assert result.status == ExecutionStatus.FAILED
        assert "Mock execution failure" in result.error_message
        assert success_executor.execution_count == 1  # 第一个步骤成功执行
        assert failing_executor.execution_count == 1  # 第二个步骤执行但失败
    
    async def test_workflow_execution_timeout(self, initialized_engine, simple_workflow_definition):
        """测试工作流执行超时"""
        # 注册慢执行器
        slow_executor = MockStepExecutor(execution_time=2.0)  # 2秒执行时间
        initialized_engine.register_step_executor(StepType.DATA_FETCH, slow_executor)
        initialized_engine.register_step_executor(StepType.DATA_PROCESS, slow_executor)
        
        # 设置短超时的工作流定义
        simple_workflow_definition.timeout_minutes = 0.05  # 3秒超时
        
        # 注册工作流
        await initialized_engine.register_workflow(simple_workflow_definition)
        
        # 执行工作流
        execution_id = await initialized_engine.start_workflow_execution(
            simple_workflow_definition.workflow_id
        )
        
        # 等待执行完成
        result = await initialized_engine.wait_for_completion(execution_id, timeout=5)
        
        assert result.status == ExecutionStatus.TIMEOUT
    
    async def test_workflow_cancellation(self, initialized_engine, simple_workflow_definition):
        """测试工作流取消"""
        # 注册慢执行器
        slow_executor = MockStepExecutor(execution_time=2.0)
        initialized_engine.register_step_executor(StepType.DATA_FETCH, slow_executor)
        initialized_engine.register_step_executor(StepType.DATA_PROCESS, slow_executor)
        
        # 注册工作流
        await initialized_engine.register_workflow(simple_workflow_definition)
        
        # 执行工作流
        execution_id = await initialized_engine.start_workflow_execution(
            simple_workflow_definition.workflow_id
        )
        
        # 短暂等待后取消
        await asyncio.sleep(0.1)
        cancel_result = await initialized_engine.cancel_workflow_execution(execution_id)
        
        assert cancel_result is True
        
        # 等待取消完成
        result = await initialized_engine.wait_for_completion(execution_id, timeout=3)
        
        assert result.status == ExecutionStatus.CANCELLED
    
    async def test_get_execution_status(self, initialized_engine, simple_workflow_definition):
        """测试获取执行状态"""
        # 注册慢执行器以便有时间检查状态
        slow_executor = MockStepExecutor(execution_time=1.0)
        initialized_engine.register_step_executor(StepType.DATA_FETCH, slow_executor)
        initialized_engine.register_step_executor(StepType.DATA_PROCESS, slow_executor)
        
        # 注册工作流
        await initialized_engine.register_workflow(simple_workflow_definition)
        
        # 执行工作流
        execution_id = await initialized_engine.start_workflow_execution(
            simple_workflow_definition.workflow_id
        )
        
        # 检查初始状态
        status = await initialized_engine.get_execution_status(execution_id)
        assert status.execution_id == execution_id
        assert status.status in [ExecutionStatus.RUNNING, ExecutionStatus.PENDING]
        
        # 等待完成
        await initialized_engine.wait_for_completion(execution_id, timeout=5)
        
        # 检查最终状态
        final_status = await initialized_engine.get_execution_status(execution_id)
        assert final_status.status == ExecutionStatus.COMPLETED
    
    async def test_list_running_executions(self, initialized_engine, simple_workflow_definition):
        """测试列出运行中的执行"""
        # 注册慢执行器
        slow_executor = MockStepExecutor(execution_time=1.0)
        initialized_engine.register_step_executor(StepType.DATA_FETCH, slow_executor)
        initialized_engine.register_step_executor(StepType.DATA_PROCESS, slow_executor)
        
        # 注册工作流
        await initialized_engine.register_workflow(simple_workflow_definition)
        
        # 启动多个执行
        execution_id1 = await initialized_engine.start_workflow_execution(simple_workflow_definition.workflow_id)
        execution_id2 = await initialized_engine.start_workflow_execution(simple_workflow_definition.workflow_id)
        
        # 检查运行中的执行列表
        running_executions = await initialized_engine.list_running_executions()
        execution_ids = [exec_info.execution_id for exec_info in running_executions]
        
        assert execution_id1 in execution_ids
        assert execution_id2 in execution_ids
        assert len(running_executions) >= 2
        
        # 等待完成
        await initialized_engine.wait_for_completion(execution_id1, timeout=5)
        await initialized_engine.wait_for_completion(execution_id2, timeout=5)
    
    async def test_conditional_step_execution(self, initialized_engine):
        """测试条件步骤执行"""
        # 创建带条件的工作流定义
        step1 = StepDefinition(
            step_id="condition_check",
            name="条件检查",
            step_type=StepType.CONDITION,
            parameters={"condition": "input_value > 10"}
        )
        
        step2 = StepDefinition(
            step_id="conditional_step", 
            name="条件步骤",
            step_type=StepType.CONDITIONAL_TASK,
            dependencies=["condition_check"],
            condition="condition_check.result == True"
        )
        
        conditional_workflow = WorkflowDefinition(
            workflow_id="conditional_workflow_001",
            name="条件工作流",
            steps=[step1, step2]
        )
        
        # 注册Mock执行器
        condition_executor = MockStepExecutor()
        task_executor = MockStepExecutor()
        
        # 模拟条件执行器返回True
        async def mock_condition_execute(step, context):
            return {"result": context.get("input_value", 0) > 10}
        
        condition_executor.execute = mock_condition_execute
        
        initialized_engine.register_step_executor(StepType.CONDITION, condition_executor)
        initialized_engine.register_step_executor(StepType.CONDITIONAL_TASK, task_executor)
        
        # 注册工作流
        await initialized_engine.register_workflow(conditional_workflow)
        
        # 测试条件为真的情况
        execution_id = await initialized_engine.start_workflow_execution(
            conditional_workflow.workflow_id,
            input_data={"input_value": 15}
        )
        
        result = await initialized_engine.wait_for_completion(execution_id, timeout=3)
        
        assert result.status == ExecutionStatus.COMPLETED
        assert task_executor.execution_count == 1  # 条件步骤被执行
        
        # 重置执行器
        task_executor.execution_count = 0
        
        # 测试条件为假的情况  
        execution_id2 = await initialized_engine.start_workflow_execution(
            conditional_workflow.workflow_id,
            input_data={"input_value": 5}
        )
        
        result2 = await initialized_engine.wait_for_completion(execution_id2, timeout=3)
        
        assert result2.status == ExecutionStatus.COMPLETED
        assert task_executor.execution_count == 0  # 条件步骤未被执行
    
    async def test_workflow_retry_mechanism(self, initialized_engine, simple_workflow_definition):
        """测试工作流重试机制"""
        # 创建有时失败的执行器
        class FlakeyExecutor(MockStepExecutor):
            def __init__(self):
                super().__init__()
                self.attempt_count = 0
            
            async def execute(self, step, context):
                self.attempt_count += 1
                # 前两次尝试失败，第三次成功
                if self.attempt_count < 3:
                    raise StepExecutionError(f"Attempt {self.attempt_count} failed")
                return await super().execute(step, context)
        
        flakey_executor = FlakeyExecutor()
        success_executor = MockStepExecutor()
        
        initialized_engine.register_step_executor(StepType.DATA_FETCH, flakey_executor)
        initialized_engine.register_step_executor(StepType.DATA_PROCESS, success_executor)
        
        # 设置重试配置
        simple_workflow_definition.retry_policy = {
            "max_retries": 3,
            "retry_delay_seconds": 0.1
        }
        
        # 注册工作流
        await initialized_engine.register_workflow(simple_workflow_definition)
        
        # 执行工作流
        execution_id = await initialized_engine.start_workflow_execution(
            simple_workflow_definition.workflow_id
        )
        
        # 等待完成
        result = await initialized_engine.wait_for_completion(execution_id, timeout=5)
        
        assert result.status == ExecutionStatus.COMPLETED
        assert flakey_executor.attempt_count == 3  # 重试了3次
        assert success_executor.execution_count == 1  # 第二个步骤正常执行
    
    async def test_workflow_execution_metrics(self, initialized_engine, simple_workflow_definition):
        """测试工作流执行指标"""
        mock_executor = MockStepExecutor(execution_time=0.1)
        initialized_engine.register_step_executor(StepType.DATA_FETCH, mock_executor) 
        initialized_engine.register_step_executor(StepType.DATA_PROCESS, mock_executor)
        
        # 注册工作流
        await initialized_engine.register_workflow(simple_workflow_definition)
        
        # 执行工作流
        execution_id = await initialized_engine.start_workflow_execution(
            simple_workflow_definition.workflow_id
        )
        
        result = await initialized_engine.wait_for_completion(execution_id, timeout=3)
        
        # 检查执行指标
        assert result.start_time is not None
        assert result.end_time is not None
        assert result.duration > timedelta(seconds=0.1)  # 至少执行了0.2秒
        assert result.steps_executed == 2
        assert result.steps_successful == 2
        assert result.steps_failed == 0


@pytest.mark.asyncio
class TestWorkflowEngineEdgeCases:
    """工作流引擎边界条件测试"""
    
    async def test_empty_workflow_execution(self, initialized_engine):
        """测试空工作流执行"""
        empty_workflow = WorkflowDefinition(
            workflow_id="empty_workflow",
            name="空工作流",
            steps=[]
        )
        
        await initialized_engine.register_workflow(empty_workflow)
        
        execution_id = await initialized_engine.start_workflow_execution(empty_workflow.workflow_id)
        result = await initialized_engine.wait_for_completion(execution_id, timeout=1)
        
        assert result.status == ExecutionStatus.COMPLETED
        assert result.steps_executed == 0
    
    async def test_circular_dependency_detection(self, initialized_engine):
        """测试循环依赖检测"""
        step1 = StepDefinition(
            step_id="step_1",
            name="步骤1",
            step_type=StepType.CUSTOM,
            dependencies=["step_2"]  # 依赖step_2
        )
        
        step2 = StepDefinition(
            step_id="step_2", 
            name="步骤2",
            step_type=StepType.CUSTOM,
            dependencies=["step_1"]  # 依赖step_1，形成循环
        )
        
        circular_workflow = WorkflowDefinition(
            workflow_id="circular_workflow",
            name="循环依赖工作流",
            steps=[step1, step2]
        )
        
        # 注册工作流应该检测到循环依赖
        with pytest.raises(WorkflowExecutionError, match="circular dependency"):
            await initialized_engine.register_workflow(circular_workflow)
    
    async def test_missing_dependency_handling(self, initialized_engine):
        """测试缺失依赖处理"""
        step_with_missing_dep = StepDefinition(
            step_id="dependent_step",
            name="依赖步骤", 
            step_type=StepType.CUSTOM,
            dependencies=["nonexistent_step"]
        )
        
        invalid_workflow = WorkflowDefinition(
            workflow_id="invalid_workflow",
            name="无效工作流",
            steps=[step_with_missing_dep]
        )
        
        # 注册工作流应该检测到缺失依赖
        with pytest.raises(WorkflowExecutionError, match="dependency.*not found"):
            await initialized_engine.register_workflow(invalid_workflow)
    
    async def test_concurrent_execution_limit(self, initialized_engine, simple_workflow_definition):
        """测试并发执行限制"""
        # 设置低并发限制
        initialized_engine.max_concurrent_workflows = 2
        
        # 注册慢执行器
        slow_executor = MockStepExecutor(execution_time=1.0)
        initialized_engine.register_step_executor(StepType.DATA_FETCH, slow_executor)
        initialized_engine.register_step_executor(StepType.DATA_PROCESS, slow_executor)
        
        # 注册工作流
        await initialized_engine.register_workflow(simple_workflow_definition)
        
        # 启动多个执行
        execution_ids = []
        for i in range(4):
            execution_id = await initialized_engine.start_workflow_execution(
                simple_workflow_definition.workflow_id
            )
            execution_ids.append(execution_id)
        
        # 短暂等待让执行开始
        await asyncio.sleep(0.1)
        
        # 检查运行中的执行数量
        running_executions = await initialized_engine.list_running_executions()
        running_count = len([e for e in running_executions if e.status == ExecutionStatus.RUNNING])
        
        # 应该不超过并发限制
        assert running_count <= 2
        
        # 等待所有执行完成
        for execution_id in execution_ids:
            await initialized_engine.wait_for_completion(execution_id, timeout=10)


@pytest.mark.performance
class TestWorkflowEnginePerformance:
    """工作流引擎性能测试"""
    
    async def test_workflow_execution_throughput(self, initialized_engine):
        """测试工作流执行吞吐量"""
        fast_executor = MockStepExecutor(execution_time=0.01)  # 10ms执行时间
        initialized_engine.register_step_executor(StepType.CUSTOM, fast_executor)
        
        # 创建简单工作流
        simple_step = StepDefinition(
            step_id="fast_step",
            name="快速步骤",
            step_type=StepType.CUSTOM
        )
        
        simple_workflow = WorkflowDefinition(
            workflow_id="performance_workflow",
            name="性能测试工作流", 
            steps=[simple_step]
        )
        
        await initialized_engine.register_workflow(simple_workflow)
        
        # 批量执行工作流
        start_time = datetime.utcnow()
        execution_ids = []
        
        for i in range(50):  # 执行50个工作流
            execution_id = await initialized_engine.start_workflow_execution(
                simple_workflow.workflow_id
            )
            execution_ids.append(execution_id)
        
        # 等待所有执行完成
        for execution_id in execution_ids:
            await initialized_engine.wait_for_completion(execution_id, timeout=5)
        
        end_time = datetime.utcnow()
        total_time = (end_time - start_time).total_seconds()
        
        # 性能断言：50个工作流应该在5秒内完成
        assert total_time < 5.0
        # 吞吐量应该大于10个工作流/秒
        throughput = 50 / total_time
        assert throughput > 10.0
    
    async def test_memory_usage_stability(self, initialized_engine, simple_workflow_definition):
        """测试内存使用稳定性"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # 注册执行器
        mock_executor = MockStepExecutor(execution_time=0.01)
        initialized_engine.register_step_executor(StepType.DATA_FETCH, mock_executor)
        initialized_engine.register_step_executor(StepType.DATA_PROCESS, mock_executor)
        
        await initialized_engine.register_workflow(simple_workflow_definition)
        
        # 执行大量工作流
        for batch in range(10):  # 10批次
            execution_ids = []
            
            for i in range(20):  # 每批20个
                execution_id = await initialized_engine.start_workflow_execution(
                    simple_workflow_definition.workflow_id
                )
                execution_ids.append(execution_id)
            
            # 等待当前批次完成
            for execution_id in execution_ids:
                await initialized_engine.wait_for_completion(execution_id, timeout=3)
        
        # 检查内存使用
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # 内存增长应该保持在合理范围内(小于50MB)
        assert memory_increase < 50.0, f"Memory increased by {memory_increase}MB"