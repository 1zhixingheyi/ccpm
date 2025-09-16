"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: ZVT适配器统一导出
Dependencies: zvt、pandas、asyncio
Status: Development

Description:
    ZVT交易框架适配器的统一导出接口。

Change History:
- v1.0 (2025-08-28): 初始版本，定义ZVT适配器导出接口
"""

from L_ADAPTER.trading_adapters.zvt_adapter.services.zvt_client import ZVTTradingClient

__all__ = [
    "ZVTTradingClient"
]