"""
服务层基础接口包

提供服务层统一接口定义，包括：
- IQuantService: 量化服务统一接口
- IEventBus: 事件总线接口  
- IServiceRegistry: 服务注册接口
"""

from L_SERVICE.base.interfaces.service_interface import IQuantService, HealthStatus, ServiceMetrics
from L_SERVICE.base.interfaces.event_interface import IEventBus, Event, EventHandler
from L_SERVICE.base.interfaces.workflow_interface import IWorkflow, WorkflowStep, WorkflowContext

__all__ = [
    # 服务接口
    'IQuantService',
    'HealthStatus', 
    'ServiceMetrics',
    
    # 事件接口
    'IEventBus',
    'Event',
    'EventHandler',
    
    # 工作流接口
    'IWorkflow',
    'WorkflowStep',
    'WorkflowContext'
]