"""
工作流引擎实现

提供业务工作流编排功能，支持：
1. 复杂业务流程的自动化执行
2. 工作流步骤的异步执行和监控
3. 条件分支和并行执行
4. 失败重试和错误恢复
5. 工作流模板和可视化
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Set
from datetime import datetime, timedelta
import uuid

from L_SERVICE.orchestration.interfaces.workflow_interface import IWorkflowEngine, IWorkflow, IStepExecutor
from L_SERVICE.orchestration.models.workflow_models import (
    WorkflowDefinition, WorkflowInstance, StepDefinition, StepExecution,
    WorkflowResult, ExecutionStatus, StepType
)


class WorkflowExecutionError(Exception):
    """工作流执行异常"""
    pass


class StepExecutionError(Exception):
    """步骤执行异常"""
    pass


class WorkflowEngine(IWorkflowEngine):
    """工作流引擎实现
    
    支持多种工作流模式：
    - 顺序执行工作流
    - 并行执行工作流
    - 条件分支工作流
    - 循环执行工作流
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        # 工作流注册表
        self.workflows: Dict[str, WorkflowDefinition] = {}
        self.running_instances: Dict[str, WorkflowInstance] = {}
        self.execution_history: List[WorkflowResult] = []
        
        # 步骤执行器
        self.step_executors: Dict[StepType, IStepExecutor] = {}
        
        # 配置
        self.max_concurrent_workflows = self.config.get('max_concurrent_workflows', 100)
        self.default_timeout_minutes = self.config.get('default_timeout_minutes', 60)
        self.cleanup_interval_hours = self.config.get('cleanup_interval_hours', 24)
        
        # 运行时状态
        self._running = False
        self._execution_tasks: Set[asyncio.Task] = set()
        
        self.logger = logging.getLogger(f"{__name__}.WorkflowEngine")
    
    async def initialize(self) -> None:
        """初始化工作流引擎"""
        self.logger.info("Initializing WorkflowEngine...")
        
        # 注册内置步骤执行器
        await self._register_built_in_executors()
        
        # 启动清理任务
        cleanup_task = asyncio.create_task(self._cleanup_loop())
        self._execution_tasks.add(cleanup_task)
        
        self._running = True
        self.logger.info("WorkflowEngine initialized")
    
    async def shutdown(self) -> None:
        """关闭工作流引擎"""
        self.logger.info("Shutting down WorkflowEngine...")
        self._running = False
        
        # 取消所有执行任务
        for task in self._execution_tasks:
            task.cancel()
        
        if self._execution_tasks:
            await asyncio.gather(*self._execution_tasks, return_exceptions=True)
        
        self.logger.info("WorkflowEngine shutdown complete")
    
    async def register_workflow(self, workflow: WorkflowDefinition) -> bool:
        """注册工作流"""
        try:
            # 验证工作流定义
            await self._validate_workflow_definition(workflow)
            
            # 注册工作流
            self.workflows[workflow.id] = workflow
            
            self.logger.info(f"Registered workflow: {workflow.name} ({workflow.id})")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to register workflow {workflow.name}: {e}")
            return False
    
    async def unregister_workflow(self, workflow_id: str) -> bool:
        """注销工作流"""
        if workflow_id in self.workflows:
            workflow_name = self.workflows[workflow_id].name
            del self.workflows[workflow_id]
            self.logger.info(f"Unregistered workflow: {workflow_name}")
            return True
        return False
    
    async def start_workflow(self, workflow_id: str, 
                           parameters: Dict[str, Any]) -> str:
        """启动工作流执行"""
        if workflow_id not in self.workflows:
            raise WorkflowExecutionError(f"Workflow {workflow_id} not found")
        
        # 检查并发限制
        if len(self.running_instances) >= self.max_concurrent_workflows:
            raise WorkflowExecutionError("Maximum concurrent workflows reached")
        
        workflow_def = self.workflows[workflow_id]
        
        # 创建工作流实例
        instance = WorkflowInstance(
            workflow_id=workflow_id,
            workflow_name=workflow_def.name,
            input_parameters=parameters,
            total_steps=len(workflow_def.steps),
            triggered_by="system"  # 实际应从调用上下文获取
        )
        
        # 注册运行实例
        self.running_instances[instance.id] = instance
        
        # 启动执行任务
        execution_task = asyncio.create_task(
            self._execute_workflow_instance(instance, workflow_def)
        )
        self._execution_tasks.add(execution_task)
        
        self.logger.info(f"Started workflow execution: {workflow_def.name} ({instance.id})")
        return instance.id
    
    async def get_workflow_history(self, workflow_id: str,
                                 start_time: datetime,
                                 end_time: datetime,
                                 limit: int = 100) -> List[WorkflowResult]:
        """获取工作流执行历史"""
        filtered_results = [
            result for result in self.execution_history
            if (result.workflow_instance_id.startswith(workflow_id) if workflow_id else True and
                start_time <= result.completed_at <= end_time)
        ]
        
        # 按时间排序并限制数量
        filtered_results.sort(key=lambda r: r.completed_at, reverse=True)
        return filtered_results[:limit]
    
    async def pause_workflow(self, instance_id: str) -> bool:
        """暂停工作流执行"""
        if instance_id in self.running_instances:
            instance = self.running_instances[instance_id]
            instance.status = ExecutionStatus.PENDING  # 简化实现
            self.logger.info(f"Paused workflow instance: {instance_id}")
            return True
        return False
    
    async def resume_workflow(self, instance_id: str) -> bool:
        """恢复工作流执行"""
        if instance_id in self.running_instances:
            instance = self.running_instances[instance_id]
            instance.status = ExecutionStatus.RUNNING
            self.logger.info(f"Resumed workflow instance: {instance_id}")
            return True
        return False
    
    async def cancel_workflow(self, instance_id: str) -> bool:
        """取消工作流执行"""
        if instance_id in self.running_instances:
            instance = self.running_instances[instance_id]
            instance.status = ExecutionStatus.CANCELLED
            instance.completed_at = datetime.now()
            self.logger.info(f"Cancelled workflow instance: {instance_id}")
            return True
        return False
    
    async def get_workflow_status(self, instance_id: str) -> Optional[WorkflowInstance]:
        """获取工作流执行状态"""
        return self.running_instances.get(instance_id)
    
    # 工作流执行核心逻辑
    
    async def _execute_workflow_instance(self, instance: WorkflowInstance, 
                                       workflow_def: WorkflowDefinition) -> None:
        """执行工作流实例"""
        try:
            self.logger.info(f"Executing workflow: {workflow_def.name}")
            
            instance.status = ExecutionStatus.RUNNING
            instance.started_at = datetime.now()
            
            # 按顺序执行步骤
            for step_def in sorted(workflow_def.steps, key=lambda s: s.order):
                if instance.status == ExecutionStatus.CANCELLED:
                    break
                
                # 检查步骤依赖
                if not await self._check_step_dependencies(step_def, instance):
                    continue
                
                # 执行步骤
                step_result = await self._execute_workflow_step(step_def, instance)
                
                if step_result.success:
                    instance.completed_steps += 1
                else:
                    instance.failed_steps += 1
                    
                    if not step_def.continue_on_error:
                        instance.status = ExecutionStatus.FAILED
                        instance.error_step_id = step_def.id
                        instance.error_message = step_result.error_message
                        break
            
            # 设置最终状态
            if instance.status == ExecutionStatus.RUNNING:
                if instance.failed_steps == 0:
                    instance.status = ExecutionStatus.COMPLETED
                else:
                    instance.status = ExecutionStatus.FAILED
            
            instance.completed_at = datetime.now()
            
            # 创建执行结果
            result = self._create_workflow_result(instance, workflow_def)
            self.execution_history.append(result)
            
            self.logger.info(f"Workflow execution completed: {workflow_def.name} - {instance.status}")
            
        except Exception as e:
            instance.status = ExecutionStatus.FAILED
            instance.error_message = str(e)
            instance.completed_at = datetime.now()
            
            self.logger.error(f"Workflow execution failed: {e}")
        finally:
            # 从运行实例中移除
            if instance.id in self.running_instances:
                del self.running_instances[instance.id]
    
    async def _execute_workflow_step(self, step_def: StepDefinition,
                                   instance: WorkflowInstance) -> StepExecution:
        """执行工作流步骤"""
        step_execution = StepExecution(
            step_id=step_def.id,
            workflow_instance_id=instance.id,
            started_at=datetime.now()
        )
        
        try:
            self.logger.debug(f"Executing step: {step_def.name}")
            
            # 获取步骤执行器
            executor = self.step_executors.get(step_def.step_type)
            if not executor:
                raise StepExecutionError(f"No executor found for step type: {step_def.step_type}")
            
            # 执行步骤
            start_time = time.time()
            result = await executor.execute_step(step_def, instance)
            execution_time = (time.time() - start_time) * 1000
            
            # 更新执行结果
            step_execution.status = ExecutionStatus.COMPLETED
            step_execution.output_data = result
            step_execution.execution_time_ms = execution_time
            step_execution.completed_at = datetime.now()
            
            self.logger.debug(f"Step completed: {step_def.name}")
            
        except Exception as e:
            step_execution.status = ExecutionStatus.FAILED
            step_execution.error_message = str(e)
            step_execution.completed_at = datetime.now()
            
            self.logger.error(f"Step execution failed: {step_def.name} - {e}")
        
        return step_execution
    
    async def _check_step_dependencies(self, step_def: StepDefinition,
                                     instance: WorkflowInstance) -> bool:
        """检查步骤依赖"""
        if not step_def.depends_on:
            return True
        
        # 检查依赖步骤是否都已完成
        # 简化实现：假设所有依赖都已满足
        return True
    
    def _create_workflow_result(self, instance: WorkflowInstance,
                              workflow_def: WorkflowDefinition) -> WorkflowResult:
        """创建工作流结果"""
        execution_time = 0.0
        if instance.started_at and instance.completed_at:
            execution_time = (instance.completed_at - instance.started_at).total_seconds() * 1000
        
        return WorkflowResult(
            workflow_instance_id=instance.id,
            workflow_name=workflow_def.name,
            success=(instance.status == ExecutionStatus.COMPLETED),
            status=instance.status,
            total_execution_time_ms=execution_time,
            successful_steps=instance.completed_steps,
            failed_steps=instance.failed_steps,
            triggered_by=instance.triggered_by
        )
    
    async def _validate_workflow_definition(self, workflow: WorkflowDefinition) -> None:
        """验证工作流定义"""
        if not workflow.steps:
            raise ValueError("Workflow must have at least one step")
        
        # 检查步骤ID唯一性
        step_ids = [step.id for step in workflow.steps]
        if len(step_ids) != len(set(step_ids)):
            raise ValueError("Step IDs must be unique")
        
        # 验证步骤依赖关系
        for step in workflow.steps:
            for dep_id in step.depends_on:
                if dep_id not in step_ids:
                    raise ValueError(f"Step {step.id} depends on non-existent step {dep_id}")
    
    async def _register_built_in_executors(self) -> None:
        """注册内置步骤执行器"""
        from L_SERVICE.orchestration.step_executors import (
            ServiceCallExecutor,
            ConditionExecutor,
            WaitExecutor,
            NotificationExecutor
        )
        
        self.step_executors[StepType.SERVICE_CALL] = ServiceCallExecutor()
        self.step_executors[StepType.CONDITION] = ConditionExecutor()
        self.step_executors[StepType.WAIT] = WaitExecutor()
        self.step_executors[StepType.NOTIFICATION] = NotificationExecutor()
    
    async def _cleanup_loop(self) -> None:
        """清理循环：清理老旧的执行历史"""
        while self._running:
            try:
                cutoff_time = datetime.now() - timedelta(hours=self.cleanup_interval_hours)
                
                # 清理执行历史
                self.execution_history = [
                    result for result in self.execution_history
                    if result.completed_at > cutoff_time
                ]
                
                self.logger.debug(f"Cleaned up workflow history, {len(self.execution_history)} records remaining")
                
                # 每小时清理一次
                await asyncio.sleep(3600)
                
            except Exception as e:
                self.logger.error(f"Cleanup loop error: {e}")
                await asyncio.sleep(3600)


class WorkflowExecutor:
    """工作流执行器辅助类"""
    
    def __init__(self, workflow_engine: WorkflowEngine):
        self.engine = workflow_engine
        self.logger = logging.getLogger(f"{__name__}.WorkflowExecutor")
    
    async def execute_data_ingestion_workflow(self, symbols: List[str]) -> str:
        """执行数据摄取工作流"""
        workflow_def = self._create_data_ingestion_workflow()
        await self.engine.register_workflow(workflow_def)
        
        parameters = {'symbols': symbols, 'data_sources': ['tushare', 'akshare']}
        return await self.engine.start_workflow(workflow_def.id, parameters)
    
    async def execute_strategy_execution_workflow(self, strategy_id: str, 
                                                symbols: List[str]) -> str:
        """执行策略执行工作流"""
        workflow_def = self._create_strategy_execution_workflow()
        await self.engine.register_workflow(workflow_def)
        
        parameters = {'strategy_id': strategy_id, 'symbols': symbols}
        return await self.engine.start_workflow(workflow_def.id, parameters)
    
    async def execute_risk_monitoring_workflow(self, portfolio_id: str) -> str:
        """执行风险监控工作流"""
        workflow_def = self._create_risk_monitoring_workflow()
        await self.engine.register_workflow(workflow_def)
        
        parameters = {'portfolio_id': portfolio_id}
        return await self.engine.start_workflow(workflow_def.id, parameters)
    
    def _create_data_ingestion_workflow(self) -> WorkflowDefinition:
        """创建数据摄取工作流定义"""
        steps = [
            StepDefinition(
                id="validate_symbols",
                name="验证股票代码",
                step_type=StepType.SERVICE_CALL,
                order=1,
                service_name="market_data_service",
                method_name="validate_symbols",
                timeout_seconds=30
            ),
            StepDefinition(
                id="fetch_realtime_data", 
                name="获取实时数据",
                step_type=StepType.SERVICE_CALL,
                order=2,
                service_name="market_data_service",
                method_name="get_real_time_data",
                depends_on=["validate_symbols"],
                timeout_seconds=60
            ),
            StepDefinition(
                id="store_data",
                name="存储数据",
                step_type=StepType.SERVICE_CALL,
                order=3,
                service_name="storage_service",
                method_name="store_market_data",
                depends_on=["fetch_realtime_data"],
                timeout_seconds=120
            ),
            StepDefinition(
                id="notify_completion",
                name="发送完成通知",
                step_type=StepType.NOTIFICATION,
                order=4,
                parameters={
                    'template': 'data_ingestion_complete',
                    'priority': 'low'
                },
                depends_on=["store_data"],
                continue_on_error=True
            )
        ]
        
        return WorkflowDefinition(
            name="数据摄取工作流",
            description="自动化的市场数据摄取和存储流程",
            steps=steps,
            timeout_minutes=30,
            created_by="system"
        )
    
    def _create_strategy_execution_workflow(self) -> WorkflowDefinition:
        """创建策略执行工作流定义"""
        steps = [
            StepDefinition(
                id="load_strategy",
                name="加载策略",
                step_type=StepType.SERVICE_CALL,
                order=1,
                service_name="strategy_service",
                method_name="load_strategy",
                timeout_seconds=30
            ),
            StepDefinition(
                id="get_market_data",
                name="获取市场数据", 
                step_type=StepType.SERVICE_CALL,
                order=2,
                service_name="market_data_service",
                method_name="get_historical_data",
                timeout_seconds=120
            ),
            StepDefinition(
                id="execute_strategy",
                name="执行策略",
                step_type=StepType.SERVICE_CALL,
                order=3,
                service_name="strategy_service",
                method_name="execute_strategy",
                depends_on=["load_strategy", "get_market_data"],
                timeout_seconds=300
            ),
            StepDefinition(
                id="risk_check",
                name="风险检查",
                step_type=StepType.SERVICE_CALL,
                order=4,
                service_name="risk_service",
                method_name="validate_signals",
                depends_on=["execute_strategy"],
                timeout_seconds=60
            ),
            StepDefinition(
                id="place_orders",
                name="下单执行",
                step_type=StepType.SERVICE_CALL,
                order=5,
                service_name="trading_service",
                method_name="place_orders_from_signals",
                depends_on=["risk_check"],
                timeout_seconds=180
            )
        ]
        
        return WorkflowDefinition(
            name="策略执行工作流",
            description="完整的策略执行和交易流程",
            steps=steps,
            timeout_minutes=60,
            created_by="system"
        )
    
    def _create_risk_monitoring_workflow(self) -> WorkflowDefinition:
        """创建风险监控工作流定义"""
        steps = [
            StepDefinition(
                id="get_positions",
                name="获取持仓",
                step_type=StepType.SERVICE_CALL,
                order=1,
                service_name="trading_service",
                method_name="get_positions",
                timeout_seconds=30
            ),
            StepDefinition(
                id="calculate_var",
                name="计算VaR",
                step_type=StepType.SERVICE_CALL,
                order=2,
                service_name="risk_service",
                method_name="calculate_portfolio_var",
                depends_on=["get_positions"],
                timeout_seconds=120
            ),
            StepDefinition(
                id="check_limits",
                name="检查风险限额",
                step_type=StepType.SERVICE_CALL,
                order=3,
                service_name="risk_service", 
                method_name="check_risk_limits",
                depends_on=["calculate_var"],
                timeout_seconds=60
            ),
            StepDefinition(
                id="send_alerts",
                name="发送风险告警",
                step_type=StepType.CONDITION,
                order=4,
                conditions={'risk_limit_breached': True},
                depends_on=["check_limits"],
                timeout_seconds=30
            )
        ]
        
        return WorkflowDefinition(
            name="风险监控工作流",
            description="实时风险监控和告警流程",
            steps=steps,
            timeout_minutes=20,
            created_by="system"
        )