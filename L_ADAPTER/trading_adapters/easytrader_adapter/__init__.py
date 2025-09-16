"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: EasyTrader适配器统一导出
Dependencies: easytrader、pandas、asyncio
Status: Development

Description:
    EasyTrader券商交易接口适配器的统一导出接口。

Change History:
- v1.0 (2025-08-28): 初始版本，定义EasyTrader适配器导出接口
"""

from L_ADAPTER.trading_adapters.easytrader_adapter.services.easytrader_client import EasyTraderClient

__all__ = [
    "EasyTraderClient"
]