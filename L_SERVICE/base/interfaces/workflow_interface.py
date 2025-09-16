"""
工作流接口定义

定义业务工作流编排的统一接口，支持：
1. 复杂业务流程的标准化定义
2. 工作流步骤的异步执行和监控
3. 工作流失败时的回滚和重试机制
4. 工作流模板和可视化管理
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime
from enum import Enum
from dataclasses import dataclass
import uuid


class WorkflowStatus(str, Enum):
    """工作流状态枚举"""
    PENDING = "pending"        # 等待执行
    RUNNING = "running"        # 执行中
    PAUSED = "paused"          # 暂停
    COMPLETED = "completed"    # 完成
    FAILED = "failed"          # 失败
    CANCELLED = "cancelled"    # 取消
    TIMEOUT = "timeout"        # 超时


class StepStatus(str, Enum):
    """工作流步骤状态"""
    PENDING = "pending"
    RUNNING = "running"  
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    RETRYING = "retrying"


@dataclass
class WorkflowContext:
    """工作流执行上下文"""
    workflow_id: str
    workflow_name: str
    parameters: Dict[str, Any] = None
    variables: Dict[str, Any] = None  # 步骤间共享变量
    metadata: Dict[str, Any] = None
    created_at: datetime = None
    
    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}
        if self.variables is None:
            self.variables = {}
        if self.metadata is None:
            self.metadata = {}
        if self.created_at is None:
            self.created_at = datetime.now()
    
    def set_variable(self, key: str, value: Any) -> None:
        """设置共享变量"""
        self.variables[key] = value
    
    def get_variable(self, key: str, default: Any = None) -> Any:
        """获取共享变量"""
        return self.variables.get(key, default)


@dataclass
class WorkflowStep:
    """工作流步骤定义"""
    id: str
    name: str
    step_type: str  # service_call, condition, parallel, loop等
    service_name: Optional[str] = None
    method_name: Optional[str] = None
    parameters: Dict[str, Any] = None
    conditions: Dict[str, Any] = None  # 执行条件
    retry_config: Dict[str, Any] = None
    timeout_seconds: int = 300
    on_success: Optional[str] = None  # 成功后跳转步骤
    on_failure: Optional[str] = None  # 失败后跳转步骤
    
    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}
        if self.conditions is None:
            self.conditions = {}
        if self.retry_config is None:
            self.retry_config = {"max_retries": 3, "delay": 1.0}


@dataclass
class WorkflowExecution:
    """工作流执行记录"""
    id: str
    workflow_id: str
    status: WorkflowStatus
    context: WorkflowContext
    current_step: Optional[str] = None
    step_executions: List[Dict[str, Any]] = None
    started_at: datetime = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    
    def __post_init__(self):
        if self.step_executions is None:
            self.step_executions = []
        if self.started_at is None:
            self.started_at = datetime.now()


class IWorkflow(ABC):
    """工作流接口"""
    
    @property
    @abstractmethod
    def workflow_id(self) -> str:
        """工作流ID"""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """工作流名称"""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """工作流描述"""
        pass
    
    @abstractmethod
    async def execute(self, context: WorkflowContext) -> WorkflowExecution:
        """
        执行工作流
        
        Args:
            context: 执行上下文
            
        Returns:
            WorkflowExecution: 执行结果
        """
        pass
    
    @abstractmethod
    async def pause(self, execution_id: str) -> bool:
        """暂停工作流执行"""
        pass
    
    @abstractmethod
    async def resume(self, execution_id: str) -> bool:
        """恢复工作流执行"""
        pass
    
    @abstractmethod
    async def cancel(self, execution_id: str) -> bool:
        """取消工作流执行"""
        pass
    
    @abstractmethod
    async def get_execution_status(self, execution_id: str) -> WorkflowExecution:
        """获取执行状态"""
        pass


class IWorkflowEngine(ABC):
    """工作流引擎接口"""
    
    @abstractmethod
    async def register_workflow(self, workflow: IWorkflow) -> bool:
        """注册工作流"""
        pass
    
    @abstractmethod
    async def unregister_workflow(self, workflow_id: str) -> bool:
        """注销工作流"""
        pass
    
    @abstractmethod
    async def start_workflow(self, workflow_id: str, 
                           parameters: Dict[str, Any]) -> str:
        """启动工作流执行"""
        pass
    
    @abstractmethod
    async def get_workflow_history(self, workflow_id: str,
                                 start_time: datetime,
                                 end_time: datetime,
                                 limit: int = 100) -> List[WorkflowExecution]:
        """获取工作流执行历史"""
        pass


class IStepExecutor(ABC):
    """工作流步骤执行器接口"""
    
    @abstractmethod
    async def execute_step(self, step: WorkflowStep,
                          context: WorkflowContext) -> Dict[str, Any]:
        """执行工作流步骤"""
        pass
    
    @abstractmethod
    async def validate_step(self, step: WorkflowStep) -> bool:
        """验证步骤配置"""
        pass


class IWorkflowTemplate(ABC):
    """工作流模板接口"""
    
    @abstractmethod
    def get_template_definition(self) -> Dict[str, Any]:
        """获取模板定义"""
        pass
    
    @abstractmethod
    def create_workflow_from_template(self, parameters: Dict[str, Any]) -> IWorkflow:
        """从模板创建工作流实例"""
        pass


# 预定义工作流模板类型
class WorkflowTemplateType(str, Enum):
    """工作流模板类型"""
    DATA_INGESTION = "data_ingestion"           # 数据摄取工作流
    STRATEGY_EXECUTION = "strategy_execution"   # 策略执行工作流
    RISK_MONITORING = "risk_monitoring"         # 风险监控工作流
    PORTFOLIO_REBALANCE = "portfolio_rebalance" # 组合再平衡工作流
    BACKTEST_ANALYSIS = "backtest_analysis"     # 回测分析工作流
    ALERT_HANDLING = "alert_handling"           # 告警处理工作流


@dataclass
class WorkflowMetrics:
    """工作流执行指标"""
    total_executions: int = 0
    successful_executions: int = 0
    failed_executions: int = 0
    avg_execution_time: float = 0.0
    active_executions: int = 0
    timeout_count: int = 0
    retry_count: int = 0
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()
    
    @property
    def success_rate(self) -> float:
        """成功率计算"""
        if self.total_executions == 0:
            return 0.0
        return self.successful_executions / self.total_executions