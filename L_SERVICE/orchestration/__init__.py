"""
服务编排模块统一导出接口
企业级服务编排与协调系统集成模块

本模块提供了完整的服务编排系统，包括：
- 工作流引擎 (WorkflowEngine) - 复杂业务流程自动化执行
- 任务调度器 (TaskScheduler) - 定时任务调度与管理
- 作业管理器 (JobManager) - 作业生命周期管理
- 编排服务 (OrchestrationService) - 微服务协调和通信

使用示例:
```python
from orchestration import (
    OrchestrationService, 
    create_orchestration,
    create_service_endpoint,
    WorkflowEngine,
    TaskScheduler,
    JobManager
)

# 创建编排服务
orchestration_service = OrchestrationService()
await orchestration_service.start()

# 创建工作流引擎
workflow_engine = WorkflowEngine()

# 创建任务调度器
task_scheduler = TaskScheduler()
await task_scheduler.start()
```

Author: Claude-06-OPT
Date: 2025-08-29
Version: 1.0.0
"""

# 工作流引擎
from L_SERVICE.orchestration.workflow_engine import (
    WorkflowEngine,
    WorkflowExecutionError,
    StepExecutionError
)

# 任务调度器
from L_SERVICE.orchestration.task_scheduler import (
    TaskScheduler,
    Task,
    TaskInstance,
    TaskPriority,
    TaskStatus,
    ScheduleType,
    TaskScheduleConfig,
    create_task,
    create_interval_schedule,
    create_cron_schedule
)

# 作业管理器
from L_SERVICE.orchestration.job_manager import (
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

# 编排服务
from L_SERVICE.orchestration.orchestration_service import (
    OrchestrationService,
    OrchestrationPattern,
    ServiceState,
    ServiceEndpoint,
    OrchestrationStep,
    OrchestrationDefinition,
    OrchestrationExecution,
    CircuitBreaker,
    create_service_endpoint,
    create_orchestration_step,
    create_orchestration
)

# 增强统一数据下载器 (基于多专家系统决策)
from L_SERVICE.orchestration.enhanced_unified_downloader import (
    EnhancedUnifiedDownloader,
    DownloadTask,
    DownloadResult,
    DataSourceType,
    DownloadPriority,
    get_enhanced_downloader
)

__all__ = [
    # 工作流引擎
    "WorkflowEngine",
    "WorkflowExecutionError",
    "StepExecutionError",
    
    # 任务调度器
    "TaskScheduler",
    "Task",
    "TaskInstance",
    "TaskPriority",
    "TaskStatus",
    "ScheduleType",
    "TaskScheduleConfig",
    "create_task",
    "create_interval_schedule",
    "create_cron_schedule",
    
    # 作业管理器
    "JobManager",
    "Job",
    "JobTemplate",
    "JobType",
    "JobStatus",
    "ResourceType",
    "ResourceRequirement",
    "ResourcePool",
    "create_job_template",
    "create_resource_requirement",
    
    # 编排服务
    "OrchestrationService",
    "OrchestrationPattern",
    "ServiceState",
    "ServiceEndpoint",
    "OrchestrationStep",
    "OrchestrationDefinition",
    "OrchestrationExecution",
    "CircuitBreaker",
    "create_service_endpoint",
    "create_orchestration_step",
    "create_orchestration",
    
    # 增强统一数据下载器
    "EnhancedUnifiedDownloader",
    "DownloadTask",
    "DownloadResult",
    "DataSourceType",
    "DownloadPriority",
    "get_enhanced_downloader"
]

# 版本信息
__version__ = "1.0.0"
__author__ = "Claude-06-OPT"
__email__ = "support@lianghua-trading.com"
__status__ = "Production"

# 模块初始化提示信息
import logging
logger = logging.getLogger(__name__)
logger.info("服务编排模块已加载 - 支持工作流引擎、任务调度、作业管理和服务编排")

# 便利函数用于快速设置编排系统
async def setup_orchestration_system(config: dict = None) -> dict:
    """
    一键设置完整的编排系统
    
    返回包含所有组件实例的字典
    """
    config = config or {}
    
    # 创建所有组件
    components = {
        "workflow_engine": WorkflowEngine(config.get("workflow", {})),
        "task_scheduler": TaskScheduler(
            max_workers=config.get("max_workers", 10),
            max_concurrent_tasks=config.get("max_concurrent_tasks", 100)
        ),
        "job_manager": JobManager(
            max_concurrent_jobs=config.get("max_concurrent_jobs", 10)
        ),
        "orchestration_service": OrchestrationService(config.get("orchestration", {}))
    }
    
    # 启动所有组件
    await components["task_scheduler"].start()
    await components["job_manager"].start() 
    await components["orchestration_service"].start()
    
    logger.info("编排系统完整启动完成")
    return components


async def shutdown_orchestration_system(components: dict):
    """
    关闭编排系统
    """
    await components["orchestration_service"].stop()
    await components["job_manager"].stop()
    await components["task_scheduler"].stop()
    
    logger.info("编排系统完整关闭完成")