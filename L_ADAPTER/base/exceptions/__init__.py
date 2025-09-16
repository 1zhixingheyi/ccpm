"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 适配器异常统一导出
Dependencies: typing
Status: Development

Description:
    适配器层异常定义的统一导出模块，
    包含适配器异常、转换异常等各类异常定义。

Change History:
- v1.0 (2025-08-28): 初始版本，定义适配器异常导出
"""

from L_ADAPTER.base.exceptions.adapter_exceptions import (
    AdapterError,
    AdapterTimeoutError,
    AdapterNotInitializedError,
    AdapterNotFoundError,
    UnsupportedOperationError,
    RateLimitExceededError,
    QuotaExceededError,
    AuthenticationError
)

from L_ADAPTER.base.exceptions.conversion_exceptions import (
    ConversionError,
    ValidationError,
    DataFormatError,
    MappingError
)

__all__ = [
    # 适配器异常
    "AdapterError",
    "AdapterTimeoutError", 
    "AdapterNotInitializedError",
    "AdapterNotFoundError",
    "UnsupportedOperationError",
    "RateLimitExceededError", 
    "QuotaExceededError",
    "AuthenticationError",
    
    # 转换异常
    "ConversionError",
    "ValidationError",
    "DataFormatError", 
    "MappingError"
]