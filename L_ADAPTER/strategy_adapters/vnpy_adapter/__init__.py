"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)  
Purpose: VeighNa适配器统一导出
Dependencies: vnpy、pandas、asyncio
Status: Development

Description:
    VeighNa(原vnpy)交易框架适配器的统一导出接口。

Change History:
- v1.0 (2025-08-28): 初始版本，定义VeighNa适配器导出接口
"""

from L_ADAPTER.strategy_adapters.vnpy_adapter.services.vnpy_engine import VeighNaStrategyEngine

__all__ = [
    "VeighNaStrategyEngine"
]