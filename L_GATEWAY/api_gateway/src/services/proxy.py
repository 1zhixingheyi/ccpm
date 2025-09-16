#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: proxy.py
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    代理服务实现，负责请求转发和负载均衡。
    
    核心功能:
    - HTTP请求代理
    - 负载均衡集成
    - 请求/响应转换
    - 错误处理和重试
"""

import asyncio
import time
import json
from typing import Dict, Any, Optional, List
from urllib.parse import urljoin, urlencode
import aiohttp
import httpx
import logging
from fastapi import Request, Response, HTTPException
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class ServiceEndpoint:
    """服务端点配置"""
    
    def __init__(self, 
                 base_url: str,
                 health_path: str = "/health",
                 timeout: float = 30.0,
                 max_retries: int = 3):
        self.base_url = base_url.rstrip("/")
        self.health_path = health_path
        self.timeout = timeout
        self.max_retries = max_retries
        
        # 健康状态跟踪
        self.is_healthy = True
        self.last_health_check = 0.0
        self.consecutive_failures = 0
        
        # 统计信息
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.total_response_time = 0.0
    
    @property
    def success_rate(self) -> float:
        """成功率"""
        if self.total_requests == 0:
            return 1.0
        return self.successful_requests / self.total_requests
    
    def record_request(self, success: bool, response_time: float):
        """记录请求结果"""
        self.total_requests += 1
        if success:
            self.successful_requests += 1
            self.total_response_time += response_time
            self.consecutive_failures = 0
        else:
            self.failed_requests += 1
            self.consecutive_failures += 1
            
            # 连续失败超过阈值时标记为不健康
            if self.consecutive_failures >= 5:
                self.is_healthy = False


class ServiceProxyManager:
    """服务代理管理器"""
    
    def __init__(self, service_configs: Dict[str, Dict[str, Any]]):
        """初始化服务代理管理器"""
        self.endpoints: Dict[str, ServiceEndpoint] = {}
        self.client: Optional[httpx.AsyncClient] = None
        
        # 初始化服务端点
        for service_name, config in service_configs.items():
            self.endpoints[service_name] = ServiceEndpoint(
                base_url=config["base_url"],
                health_path=config.get("health_path", "/health"),
                timeout=config.get("timeout", 30.0),
                max_retries=config.get("max_retries", 3)
            )
        
        logger.info(f"服务代理管理器初始化完成，管理 {len(self.endpoints)} 个服务")
    
    async def initialize(self):
        """初始化HTTP客户端"""
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            limits=httpx.Limits(
                max_keepalive_connections=20,
                max_connections=100
            )
        )
        logger.info("服务代理管理器HTTP客户端初始化完成")
    
    async def cleanup(self):
        """清理资源"""
        if self.client:
            await self.client.aclose()
        logger.info("服务代理管理器清理完成")
    
    async def proxy_request(self,
                          service_name: str,
                          method: str,
                          path: str,
                          body: Optional[bytes] = None,
                          headers: Optional[Dict[str, str]] = None,
                          query_params: Optional[Dict[str, Any]] = None,
                          timeout: Optional[float] = None) -> Dict[str, Any]:
        """代理请求到指定服务"""
        if not self.client:
            await self.initialize()
        
        if service_name not in self.endpoints:
            raise HTTPException(
                status_code=404,
                detail=f"服务 {service_name} 不存在"
            )
        
        endpoint = self.endpoints[service_name]
        
        if not endpoint.is_healthy:
            raise HTTPException(
                status_code=503,
                detail=f"服务 {service_name} 当前不可用"
            )
        
        # 构造完整URL
        url = urljoin(endpoint.base_url, path.lstrip("/"))
        
        # 添加查询参数
        if query_params:
            filtered_params = {k: v for k, v in query_params.items() if v is not None}
            if filtered_params:
                query_string = urlencode(filtered_params)
                url = f"{url}?{query_string}"
        
        # 设置超时和请求头
        request_timeout = timeout or endpoint.timeout
        request_headers = headers.copy() if headers else {}
        request_headers.setdefault("Content-Type", "application/json")
        request_headers.setdefault("X-Gateway-Request", "true")
        
        start_time = time.time()
        
        try:
            response = await self.client.request(
                method=method,
                url=url,
                content=body,
                headers=request_headers,
                timeout=request_timeout
            )
            
            response_time = time.time() - start_time
            endpoint.record_request(True, response_time)
            
            # 解析响应
            if response.headers.get("content-type", "").startswith("application/json"):
                try:
                    response_data = response.json()
                except Exception:
                    response_data = {"content": response.text, "status_code": response.status_code}
            else:
                response_data = {"content": response.text, "status_code": response.status_code}
            
            if response.status_code >= 400:
                endpoint.record_request(False, response_time)
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"服务 {service_name} 返回错误: {response.status_code}"
                )
            
            return response_data
            
        except httpx.TimeoutException:
            response_time = time.time() - start_time
            endpoint.record_request(False, response_time)
            raise HTTPException(
                status_code=504,
                detail=f"服务 {service_name} 响应超时"
            )
        except Exception as e:
            response_time = time.time() - start_time
            endpoint.record_request(False, response_time)
            raise HTTPException(
                status_code=500,
                detail=f"代理请求失败: {str(e)}"
            )
    
    async def get_proxy_stats(self) -> Dict[str, Any]:
        """获取代理统计信息"""
        stats = {
            "total_services": len(self.endpoints),
            "healthy_services": sum(1 for ep in self.endpoints.values() if ep.is_healthy),
            "services": {}
        }
        
        for service_name, endpoint in self.endpoints.items():
            stats["services"][service_name] = {
                "base_url": endpoint.base_url,
                "is_healthy": endpoint.is_healthy,
                "total_requests": endpoint.total_requests,
                "successful_requests": endpoint.successful_requests,
                "failed_requests": endpoint.failed_requests,
                "success_rate": endpoint.success_rate,
                "consecutive_failures": endpoint.consecutive_failures
            }
        
        return stats


# 保持原有的ProxyService类以保持兼容性
class ProxyService:
    """代理服务"""
    
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.timeout = aiohttp.ClientTimeout(total=30.0)
        
    async def initialize(self):
        """初始化代理服务"""
        self.session = aiohttp.ClientSession(timeout=self.timeout)
        logger.info("✅ 代理服务初始化完成")
    
    async def shutdown(self):
        """关闭代理服务"""
        if self.session:
            await self.session.close()
        logger.info("代理服务已关闭")
    
    async def proxy_request(
        self,
        target_url: str,
        method: str,
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        form_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """代理HTTP请求"""
        try:
            if not self.session:
                await self.initialize()
            
            # 准备请求参数
            request_kwargs = {
                "method": method.upper(),
                "url": target_url,
                "headers": headers or {},
                "params": params
            }
            
            if json_data:
                request_kwargs["json"] = json_data
            elif form_data:
                request_kwargs["data"] = form_data
            
            start_time = time.time()
            
            async with self.session.request(**request_kwargs) as response:
                duration = time.time() - start_time
                
                # 获取响应内容
                try:
                    response_data = await response.json()
                except:
                    response_data = await response.text()
                
                result = {
                    "status_code": response.status,
                    "headers": dict(response.headers),
                    "data": response_data,
                    "duration": duration,
                    "url": target_url
                }
                
                logger.debug(f"代理请求: {method} {target_url} -> {response.status} (耗时: {duration:.2f}s)")
                return result
                
        except asyncio.TimeoutError:
            logger.error(f"代理请求超时: {target_url}")
            raise HTTPException(status_code=504, detail="代理请求超时")
        except Exception as e:
            logger.error(f"代理请求失败: {e}")
            raise HTTPException(status_code=502, detail=f"代理请求失败: {str(e)}")
    
    async def proxy_to_service(
        self,
        service_name: str,
        path: str,
        request: Request,
        upstream_manager=None
    ) -> Response:
        """代理到上游服务"""
        try:
            # 获取上游服务实例
            if upstream_manager:
                upstream_server = await upstream_manager.route_request(
                    service_name,
                    {"client_ip": request.client.host}
                )
                
                if not upstream_server:
                    raise HTTPException(
                        status_code=503,
                        detail=f"服务不可用: {service_name}"
                    )
                
                target_url = f"{upstream_server.url}{path}"
            else:
                # 默认服务地址
                default_ports = {
                    "trading-service": 8001,
                    "market-data-service": 8003,
                    "strategy-service": 8005,
                    "portfolio-service": 8006
                }
                port = default_ports.get(service_name, 8001)
                target_url = f"http://localhost:{port}{path}"
            
            # 准备请求数据
            headers = dict(request.headers)
            headers.pop("host", None)  # 移除host头
            
            # 获取请求体
            body = await request.body()
            json_data = None
            form_data = None
            
            content_type = headers.get("content-type", "")
            if "application/json" in content_type and body:
                try:
                    json_data = json.loads(body.decode())
                except:
                    pass
            elif "application/x-www-form-urlencoded" in content_type and body:
                try:
                    form_data = dict(request.form())
                except:
                    pass
            
            # 执行代理请求
            result = await self.proxy_request(
                target_url=target_url,
                method=request.method,
                headers=headers,
                params=dict(request.query_params),
                json_data=json_data,
                form_data=form_data
            )
            
            # 更新上游服务状态
            if upstream_manager and upstream_server:
                await upstream_manager.release_connection(
                    upstream_server,
                    result["duration"]
                )
                
                success = result["status_code"] < 400
                await upstream_manager.record_request_result(success)
            
            # 返回响应
            response_headers = result["headers"]
            response_headers.pop("content-encoding", None)  # 移除编码头
            
            if isinstance(result["data"], dict):
                return JSONResponse(
                    content=result["data"],
                    status_code=result["status_code"],
                    headers=response_headers
                )
            else:
                return Response(
                    content=result["data"],
                    status_code=result["status_code"],
                    headers=response_headers
                )
                
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"代理到服务失败 {service_name}: {e}")
            raise HTTPException(
                status_code=502,
                detail=f"代理到服务失败: {str(e)}"
            )