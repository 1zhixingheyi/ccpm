"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 交易适配器统一导出
Dependencies: zvt_adapter、qteasy_adapter、easytrader_adapter
Status: Development

Description:
    交易接口适配器的统一导出接口。

Change History:
- v1.0 (2025-08-28): 初始版本，定义交易适配器统一导出
"""

from L_ADAPTER.trading_adapters.zvt_adapter import ZVTTradingClient
from L_ADAPTER.trading_adapters.qteasy_adapter import QTeasyTradingClient
from L_ADAPTER.trading_adapters.easytrader_adapter import EasyTraderClient

__all__ = [
    "ZVTTradingClient",
    "QTeasyTradingClient", 
    "EasyTraderClient"
]