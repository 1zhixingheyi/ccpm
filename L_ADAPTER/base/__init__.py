"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 适配器基础组件统一导出
Dependencies: abc、asyncio、typing
Status: Development

Description:
    适配器层基础组件的统一导出接口，
    包含适配器基类、统一接口、数据转换器等核心组件。

Change History:
- v1.0 (2025-08-28): 初始版本，定义适配器基础组件导出
"""

# 导出所有基础组件
from L_ADAPTER.base.services.base_adapter import BaseAdapter
from L_ADAPTER.base.services.adapter_registry import AdapterRegistry
from L_ADAPTER.base.services.health_monitor import HealthMonitor

from L_ADAPTER.base.models.adapter_models import AdapterInfo, HealthStatus, AdapterConfig
from L_ADAPTER.base.models.data_schemas import StandardDataModel, StandardStockData, StandardSignal
from L_ADAPTER.base.models.response_models import AdapterResponse, ErrorResponse, HealthResponse

from L_ADAPTER.base.interfaces.data_source_interface import IDataSourceAdapter
from L_ADAPTER.base.interfaces.strategy_interface import IStrategyAdapter  
from L_ADAPTER.base.interfaces.broker_interface import IBrokerAdapter

from L_ADAPTER.base.utils.data_converter import DataConverter

from L_ADAPTER.base.exceptions.adapter_exceptions import AdapterError, AdapterTimeoutError
from L_ADAPTER.base.exceptions.conversion_exceptions import ConversionError, ValidationError

__all__ = [
    # 核心基类
    "BaseAdapter",
    "AdapterRegistry",
    "HealthMonitor",
    
    # 数据模型
    "AdapterInfo", 
    "HealthStatus",
    "AdapterConfig",
    "StandardDataModel",
    "StandardStockData", 
    "StandardSignal",
    "AdapterResponse",
    "ErrorResponse",
    "HealthResponse",
    
    # 统一接口
    "IDataSourceAdapter",
    "IStrategyAdapter",
    "IBrokerAdapter",
    
    # 工具组件
    "DataConverter",
    # "DataValidator",
    # "RateLimiter",
    
    # 异常定义
    "AdapterError",
    "AdapterTimeoutError", 
    "ConversionError",
    "ValidationError"
]