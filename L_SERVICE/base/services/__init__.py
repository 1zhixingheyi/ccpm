"""
服务层基础服务包

提供服务层统一的基础服务实现，包括：
- BaseService: 服务基类
- EventBus: 事件总线实现
- ServiceRegistry: 服务注册中心
- WorkflowEngine: 工作流引擎
"""

from L_SERVICE.base.services.base_service import BaseService, ServiceError
from L_SERVICE.base.services.event_bus import EventBus, EventProcessor
from L_SERVICE.base.services.service_registry import ServiceRegistry, ServiceInfo
# workflow_engine moved to orchestration module
# from L_SERVICE.base.services.workflow_engine import WorkflowEngine, WorkflowExecutor

__all__ = [
    # 基础服务
    'BaseService',
    'ServiceError',
    
    # 事件总线
    'EventBus',
    'EventProcessor',
    
    # 服务注册
    'ServiceRegistry',
    'ServiceInfo',
    
    # 工作流引擎 moved to orchestration
    # 'WorkflowEngine',
    # 'WorkflowExecutor'
]