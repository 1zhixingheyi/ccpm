#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: __init__.py
Author: Claude-08 (Gateway Layer Developer)  
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    网关中间件统一导出模块
    
    核心功能:
    - 认证授权中间件
    - 限流保护中间件  
    - 熔断保护中间件
    - CORS跨域中间件
    - 日志记录中间件
"""

from L_GATEWAY.api_gateway.src.middleware.auth import AuthMiddleware, get_current_user
from L_GATEWAY.api_gateway.src.middleware.rate_limiter import RateLimitingMiddleware, get_rate_limiter
from L_GATEWAY.api_gateway.src.middleware.circuit_breaker import CircuitBreakerMiddleware, get_circuit_breaker
from L_GATEWAY.api_gateway.src.middleware.cors import CustomCORSMiddleware
from L_GATEWAY.api_gateway.src.middleware.logging import LoggingMiddleware, RequestLogger

__all__ = [
    # 认证中间件
    "AuthMiddleware",
    "get_current_user",
    
    # 限流中间件
    "RateLimitingMiddleware", 
    "get_rate_limiter",
    
    # 熔断中间件
    "CircuitBreakerMiddleware",
    "get_circuit_breaker",
    
    # CORS中间件
    "CustomCORSMiddleware",
    
    # 日志中间件
    "LoggingMiddleware",
    "RequestLogger"
]