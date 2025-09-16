"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 适配器接口统一导出
Dependencies: abc、typing
Status: Development

Description:
    适配器层统一接口的导出模块，
    定义数据源、策略、券商等不同类型适配器的标准接口。

Change History:
- v1.0 (2025-08-28): 初始版本，定义适配器统一接口
"""

from L_ADAPTER.base.interfaces.data_source_interface import IDataSourceAdapter
from L_ADAPTER.base.interfaces.strategy_interface import IStrategyAdapter
from L_ADAPTER.base.interfaces.broker_interface import IBrokerAdapter

__all__ = [
    "IDataSourceAdapter",
    "IStrategyAdapter", 
    "IBrokerAdapter"
]