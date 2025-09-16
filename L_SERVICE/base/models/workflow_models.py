"""
工作流数据模型

定义工作流编排使用的标准数据模型，基于Pydantic v2实现：
1. 工作流定义和实例模型  
2. 工作流步骤和执行模型
3. 工作流结果和监控模型
4. 工作流模板和配置模型
"""

from pydantic import BaseModel, Field, ConfigDict, validator
from typing import Dict, Any, List, Optional, Union, Callable
from datetime import datetime, timedelta
from enum import Enum
import uuid


class WorkflowType(str, Enum):
    """工作流类型"""
    SEQUENTIAL = "sequential"    # 顺序执行
    PARALLEL = "parallel"       # 并行执行
    CONDITIONAL = "conditional" # 条件执行
    LOOP = "loop"              # 循环执行
    STATE_MACHINE = "state_machine" # 状态机


class StepType(str, Enum):
    """步骤类型"""
    SERVICE_CALL = "service_call"    # 服务调用
    CONDITION = "condition"          # 条件判断
    PARALLEL = "parallel"            # 并行执行
    LOOP = "loop"                   # 循环执行
    WAIT = "wait"                   # 等待
    NOTIFICATION = "notification"    # 通知
    SCRIPT = "script"               # 脚本执行


class ExecutionStatus(str, Enum):
    """执行状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"
    RETRYING = "retrying"


class WorkflowDefinition(BaseModel):
    """工作流定义模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        extra="forbid"
    )
    
    # 基础信息
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="工作流ID")
    name: str = Field(description="工作流名称", min_length=1)
    description: str = Field(description="工作流描述", default="")
    version: str = Field(description="版本号", default="1.0.0")
    
    # 工作流配置
    workflow_type: WorkflowType = Field(description="工作流类型", default=WorkflowType.SEQUENTIAL)
    timeout_minutes: int = Field(description="超时时间(分钟)", default=60, ge=1)
    max_retries: int = Field(description="最大重试次数", default=3, ge=0)
    retry_delay_seconds: int = Field(description="重试延迟(秒)", default=5, ge=0)
    
    # 步骤定义
    steps: List['StepDefinition'] = Field(description="工作流步骤", min_items=1)
    
    # 元数据
    created_by: str = Field(description="创建者")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: Optional[datetime] = Field(description="更新时间", default=None)
    
    # 标签和分类
    tags: List[str] = Field(description="标签", default_factory=list)
    business_domain: Optional[str] = Field(description="业务域", default=None)
    
    @property
    def total_steps(self) -> int:
        """总步骤数"""
        return len(self.steps)


class StepDefinition(BaseModel):
    """工作流步骤定义"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    # 步骤标识
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="步骤ID")
    name: str = Field(description="步骤名称", min_length=1)
    step_type: StepType = Field(description="步骤类型")
    order: int = Field(description="执行顺序", ge=0)
    
    # 执行配置
    service_name: Optional[str] = Field(description="目标服务名", default=None)
    method_name: Optional[str] = Field(description="调用方法", default=None)
    parameters: Dict[str, Any] = Field(default_factory=dict, description="调用参数")
    
    # 条件配置
    conditions: Dict[str, Any] = Field(default_factory=dict, description="执行条件")
    skip_conditions: Dict[str, Any] = Field(default_factory=dict, description="跳过条件")
    
    # 控制配置
    timeout_seconds: int = Field(description="步骤超时(秒)", default=120, ge=1)
    retry_on_failure: bool = Field(description="失败时重试", default=True)
    continue_on_error: bool = Field(description="错误时继续", default=False)
    
    # 依赖关系
    depends_on: List[str] = Field(description="依赖步骤ID", default_factory=list)
    parallel_group: Optional[str] = Field(description="并行组", default=None)
    
    # 输出配置
    output_mapping: Dict[str, str] = Field(description="输出映射", default_factory=dict)
    save_output: bool = Field(description="保存输出", default=True)


class WorkflowInstance(BaseModel):
    """工作流实例模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    # 实例标识
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="实例ID")
    workflow_id: str = Field(description="工作流定义ID")
    workflow_name: str = Field(description="工作流名称")
    
    # 执行状态
    status: ExecutionStatus = Field(description="执行状态", default=ExecutionStatus.PENDING)
    current_step: Optional[str] = Field(description="当前步骤ID", default=None)
    
    # 执行参数
    input_parameters: Dict[str, Any] = Field(description="输入参数", default_factory=dict)
    context_variables: Dict[str, Any] = Field(description="上下文变量", default_factory=dict)
    
    # 时间信息
    started_at: Optional[datetime] = Field(description="开始时间", default=None)
    completed_at: Optional[datetime] = Field(description="完成时间", default=None)
    
    # 执行统计
    total_steps: int = Field(description="总步骤数", ge=0)
    completed_steps: int = Field(description="已完成步骤", default=0, ge=0)
    failed_steps: int = Field(description="失败步骤", default=0, ge=0)
    
    # 错误信息
    error_message: Optional[str] = Field(description="错误消息", default=None)
    error_step_id: Optional[str] = Field(description="错误步骤ID", default=None)
    
    # 元数据
    triggered_by: str = Field(description="触发者")
    correlation_id: Optional[str] = Field(description="关联ID", default=None)
    
    @property
    def progress_percentage(self) -> float:
        """计算进度百分比"""
        if self.total_steps == 0:
            return 0.0
        return (self.completed_steps / self.total_steps) * 100
    
    @property
    def execution_time(self) -> Optional[timedelta]:
        """计算执行时间"""
        if self.started_at is None:
            return None
        end_time = self.completed_at or datetime.now()
        return end_time - self.started_at
    
    @property
    def is_finished(self) -> bool:
        """检查是否已结束"""
        return self.status in [
            ExecutionStatus.COMPLETED,
            ExecutionStatus.FAILED,
            ExecutionStatus.CANCELLED,
            ExecutionStatus.TIMEOUT
        ]


class StepExecution(BaseModel):
    """步骤执行记录"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    # 执行标识
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="执行ID")
    step_id: str = Field(description="步骤定义ID")
    workflow_instance_id: str = Field(description="工作流实例ID")
    
    # 执行状态
    status: ExecutionStatus = Field(description="执行状态", default=ExecutionStatus.PENDING)
    attempt: int = Field(description="尝试次数", default=1, ge=1)
    
    # 时间信息
    started_at: Optional[datetime] = Field(description="开始时间", default=None)
    completed_at: Optional[datetime] = Field(description="完成时间", default=None)
    
    # 执行数据
    input_data: Dict[str, Any] = Field(description="输入数据", default_factory=dict)
    output_data: Optional[Dict[str, Any]] = Field(description="输出数据", default=None)
    
    # 错误信息
    error_message: Optional[str] = Field(description="错误消息", default=None)
    error_code: Optional[str] = Field(description="错误代码", default=None)
    stack_trace: Optional[str] = Field(description="堆栈信息", default=None)
    
    # 性能信息
    execution_time_ms: Optional[float] = Field(description="执行时间(毫秒)", ge=0, default=None)
    memory_usage_mb: Optional[float] = Field(description="内存使用(MB)", ge=0, default=None)


class WorkflowResult(BaseModel):
    """工作流执行结果"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    # 结果标识
    workflow_instance_id: str = Field(description="工作流实例ID")
    workflow_name: str = Field(description="工作流名称")
    
    # 执行结果
    success: bool = Field(description="是否成功")
    status: ExecutionStatus = Field(description="最终状态")
    
    # 结果数据
    output_data: Dict[str, Any] = Field(description="输出数据", default_factory=dict)
    step_results: List[StepExecution] = Field(description="步骤执行结果", default_factory=list)
    
    # 统计信息
    total_execution_time_ms: float = Field(description="总执行时间(毫秒)", ge=0)
    successful_steps: int = Field(description="成功步骤数", ge=0)
    failed_steps: int = Field(description="失败步骤数", ge=0)
    
    # 元数据
    completed_at: datetime = Field(default_factory=datetime.now, description="完成时间")
    triggered_by: str = Field(description="触发者")
    
    @property
    def step_success_rate(self) -> float:
        """步骤成功率"""
        total_steps = self.successful_steps + self.failed_steps
        if total_steps == 0:
            return 0.0
        return self.successful_steps / total_steps


class WorkflowTemplate(BaseModel):
    """工作流模板"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    # 模板标识
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="模板ID")
    name: str = Field(description="模板名称", min_length=1)
    category: str = Field(description="模板分类")
    description: str = Field(description="模板描述", default="")
    
    # 模板定义
    template_definition: Dict[str, Any] = Field(description="模板定义", default_factory=dict)
    parameter_schema: Dict[str, Any] = Field(description="参数结构", default_factory=dict)
    
    # 模板元数据
    created_by: str = Field(description="创建者")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    version: str = Field(description="模板版本", default="1.0.0")
    
    # 使用统计
    usage_count: int = Field(description="使用次数", default=0, ge=0)
    last_used_at: Optional[datetime] = Field(description="最后使用时间", default=None)
    
    @property
    def is_popular(self) -> bool:
        """判断是否为热门模板"""
        return self.usage_count > 10