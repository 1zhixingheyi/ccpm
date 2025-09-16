"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: AKShare适配器统一导出
Dependencies: akshare、pandas、asyncio
Status: Development

Description:
    AKShare数据源适配器的统一导出接口，
    提供AKShare免费股票数据的标准化访问能力。

Change History:
- v1.0 (2025-08-28): 初始版本，定义AKShare适配器导出接口
"""

from L_ADAPTER.data_adapters.akshare_adapter.services.akshare_client import AKShareClient

__all__ = [
    # 核心客户端
    "AKShareClient",
    # "AKShareDataFetcher", 
    # "AKShareCacheManager",
    
    # 数据模型
    # "AKShareStockData",
    # "AKShareConfig",
    # "AKShareFieldMapping",
    
    # 配置
    # "AKShareSettings"
]