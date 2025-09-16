"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 数据源适配器统一导出
Dependencies: akshare_adapter、tushare_adapter、qmt_adapter
Status: Development

Description:
    数据源适配器的统一导出接口，
    包含AKShare、Tushare、QMT等第三方数据源的适配器实现。

Change History:
- v1.0 (2025-08-28): 初始版本，定义数据源适配器导出
"""

# 导入数据源适配器
from L_ADAPTER.data_adapters.akshare_adapter import AKShareClient

__all__ = [
    # AKShare适配器
    "AKShareClient",
    # "AKShareConfig",
    
    # Tushare适配器
    # "TushareClient", 
    # "TushareConfig",
    
    # QMT适配器
    # "QMTDataClient",
    # "QMTConfig"
]