#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: cors.py  
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    自定义CORS中间件实现，提供灵活的跨域配置。
    
    核心功能:
    - 动态CORS策略
    - 预检请求处理
    - 安全头设置
    - 白名单管理
    
Architecture:
    增强原生CORS中间件，支持更细粒度的控制
    
Performance:
    - CORS检查: <1ms
"""

from fastapi import Request, Response
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any, Optional, Set
import re
import logging

logger = logging.getLogger(__name__)


class CustomCORSMiddleware:
    """自定义CORS中间件"""
    
    def __init__(
        self,
        allow_origins: List[str] = None,
        allow_methods: List[str] = None,
        allow_headers: List[str] = None,
        allow_credentials: bool = False,
        expose_headers: List[str] = None,
        max_age: int = 600
    ):
        self.allow_origins = allow_origins or ["*"]
        self.allow_methods = allow_methods or ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
        self.allow_headers = allow_headers or ["*"]
        self.allow_credentials = allow_credentials
        self.expose_headers = expose_headers or []
        self.max_age = max_age
        
        # 编译正则表达式以提高性能
        self.origin_patterns = [
            re.compile(origin.replace("*", ".*")) if "*" in origin else None
            for origin in self.allow_origins
        ]
    
    async def __call__(self, request: Request, call_next):
        """CORS中间件处理"""
        origin = request.headers.get("origin")
        
        # 检查预检请求
        if request.method == "OPTIONS":
            return self._handle_preflight(request, origin)
        
        # 处理实际请求
        response = await call_next(request)
        
        # 添加CORS头
        self._add_cors_headers(response, origin)
        
        return response
    
    def _handle_preflight(self, request: Request, origin: Optional[str]) -> Response:
        """处理预检请求"""
        # 检查Origin
        if origin and not self._is_origin_allowed(origin):
            return Response(status_code=400, content="CORS policy violation")
        
        # 检查请求方法
        requested_method = request.headers.get("access-control-request-method")
        if requested_method and requested_method not in self.allow_methods:
            return Response(status_code=400, content="Method not allowed")
        
        # 检查请求头
        requested_headers = request.headers.get("access-control-request-headers")
        if requested_headers and not self._are_headers_allowed(requested_headers):
            return Response(status_code=400, content="Headers not allowed")
        
        # 创建预检响应
        response = Response(status_code=200)
        self._add_cors_headers(response, origin, is_preflight=True)
        
        return response
    
    def _add_cors_headers(self, response: Response, origin: Optional[str], is_preflight: bool = False):
        """添加CORS响应头"""
        
        # Access-Control-Allow-Origin
        if origin and self._is_origin_allowed(origin):
            response.headers["Access-Control-Allow-Origin"] = origin
        elif "*" in self.allow_origins:
            response.headers["Access-Control-Allow-Origin"] = "*"
        
        # Access-Control-Allow-Credentials
        if self.allow_credentials and origin:
            response.headers["Access-Control-Allow-Credentials"] = "true"
        
        if is_preflight:
            # 预检请求特有的头
            response.headers["Access-Control-Allow-Methods"] = ", ".join(self.allow_methods)
            response.headers["Access-Control-Allow-Headers"] = ", ".join(self.allow_headers)
            response.headers["Access-Control-Max-Age"] = str(self.max_age)
        else:
            # 实际请求的头
            if self.expose_headers:
                response.headers["Access-Control-Expose-Headers"] = ", ".join(self.expose_headers)
    
    def _is_origin_allowed(self, origin: str) -> bool:
        """检查Origin是否被允许"""
        if "*" in self.allow_origins:
            return True
        
        if origin in self.allow_origins:
            return True
        
        # 检查通配符模式
        for i, allowed_origin in enumerate(self.allow_origins):
            if "*" in allowed_origin and self.origin_patterns[i]:
                if self.origin_patterns[i].match(origin):
                    return True
        
        return False
    
    def _are_headers_allowed(self, requested_headers: str) -> bool:
        """检查请求头是否被允许"""
        if "*" in self.allow_headers:
            return True
        
        headers = [h.strip().lower() for h in requested_headers.split(",")]
        allowed_headers_lower = [h.lower() for h in self.allow_headers]
        
        return all(header in allowed_headers_lower for header in headers)


class DynamicCORSManager:
    """动态CORS管理器"""
    
    def __init__(self):
        self.trusted_domains: Set[str] = {
            "localhost",
            "127.0.0.1", 
            "lianghua.local",
            "*.lianghua.com"
        }
        self.blocked_domains: Set[str] = set()
        
    async def add_trusted_domain(self, domain: str):
        """添加信任域名"""
        self.trusted_domains.add(domain)
        logger.info(f"添加信任域名: {domain}")
    
    async def remove_trusted_domain(self, domain: str):
        """移除信任域名"""
        self.trusted_domains.discard(domain)
        logger.info(f"移除信任域名: {domain}")
    
    async def block_domain(self, domain: str):
        """阻止域名"""
        self.blocked_domains.add(domain)
        logger.warning(f"阻止域名: {domain}")
    
    async def is_domain_allowed(self, origin: str) -> bool:
        """检查域名是否被允许"""
        if not origin:
            return False
        
        # 提取域名
        domain = origin.replace("https://", "").replace("http://", "").split(":")[0]
        
        # 检查是否被阻止
        if domain in self.blocked_domains:
            return False
        
        # 检查是否在信任列表
        if domain in self.trusted_domains:
            return True
        
        # 检查通配符匹配
        for trusted in self.trusted_domains:
            if trusted.startswith("*."):
                pattern = trusted[2:]  # 移除 "*."
                if domain.endswith(pattern):
                    return True
        
        return False


# 全局CORS管理器
cors_manager = DynamicCORSManager()