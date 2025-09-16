#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: __init__.py
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    网关工具类模块导出接口
    
    核心工具:
    - 装饰器: 性能监控、错误处理、缓存
    - 自定义异常: 网关专用异常类
    - 辅助函数: 常用工具函数
"""

from L_GATEWAY.api_gateway.src.utils.decorators import (
    monitor_performance,
    rate_limit,
    cache_response,
    retry_on_failure,
    log_execution_time
)

from L_GATEWAY.api_gateway.src.utils.exceptions import (
    GatewayError,
    AuthenticationError,
    AuthorizationError,
    RateLimitError,
    ServiceUnavailableError,
    CircuitBreakerError,
    ProxyError
)

from L_GATEWAY.api_gateway.src.utils.helpers import (
    generate_request_id,
    validate_request_data,
    format_error_response,
    extract_client_info,
    calculate_response_time,
    sanitize_headers,
    parse_bearer_token
)

__all__ = [
    # 装饰器
    "monitor_performance",
    "rate_limit",
    "cache_response",
    "retry_on_failure",
    "log_execution_time",
    
    # 异常类
    "GatewayError",
    "AuthenticationError",
    "AuthorizationError",
    "RateLimitError",
    "ServiceUnavailableError",
    "CircuitBreakerError",
    "ProxyError",
    
    # 辅助函数
    "generate_request_id",
    "validate_request_data",
    "format_error_response",
    "extract_client_info",
    "calculate_response_time",
    "sanitize_headers",
    "parse_bearer_token"
]