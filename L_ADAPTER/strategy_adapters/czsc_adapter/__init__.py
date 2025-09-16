"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: CZSC适配器统一导出
Dependencies: czsc、pandas、asyncio
Status: Development

Description:
    CZSC(缠中说禅)策略引擎适配器的统一导出接口，
    提供CZSC技术分析能力的标准化访问。

Change History:
- v1.0 (2025-08-28): 初始版本，定义CZSC适配器导出接口
"""

from L_ADAPTER.strategy_adapters.czsc_adapter.services.czsc_engine import CZSCStrategyEngine

__all__ = [
    "CZSCStrategyEngine"
]