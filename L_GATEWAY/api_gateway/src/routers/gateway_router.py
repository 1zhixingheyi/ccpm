"""
网关层主路由器
====================================

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-Sonnet4 (P1级功能开发)
Purpose: 网关层路由聚合器，统一暴露服务层API
Dependencies: fastapi、httpx、typing
Status: Development

Description:
    网关层的主路由器，提供：
    1. 服务层API代理
    2. 统一认证和授权
    3. 负载均衡和故障转移
    4. 请求/响应转换

Change History:
- v1.0 (2025-08-30): 初始版本，实现网关路由聚合
"""

from datetime import datetime
from typing import Dict, Any, Optional, List
import logging
import httpx
import json

from fastapi import APIRouter, HTTPException, Request, Response, Depends
from fastapi.responses import JSONResponse

from L_GATEWAY.api_gateway.middleware.auth import (
    get_current_user,
    require_trading_permission,
    require_admin_permission,
    require_strategy_permission,
    Permissions
)
from L_GATEWAY.api_gateway.services.proxy import ServiceProxyManager
from config.configuration_manager import


# 主路由器
gateway_router = APIRouter(
    prefix="/gateway/v1",
    tags=["API网关"],
    responses={404: {"description": "Not found"}}
)

logger = logging.getLogger(__name__)


# ============ 服务代理配置 ============

SERVICE_ENDPOINTS = {
    "risk_service": {
        "base_url": "http://localhost:8001",
        "health_path": "/health",
        "timeout": 30.0
    },
    "market_data_service": {
        "base_url": "http://localhost:8002", 
        "health_path": "/health",
        "timeout": 10.0
    },
    "portfolio_service": {
        "base_url": "http://localhost:8003",
        "health_path": "/health", 
        "timeout": 15.0
    },
    "strategy_service": {
        "base_url": "http://localhost:8004",
        "health_path": "/health",
        "timeout": 20.0
    },
    "trading_service": {
        "base_url": "http://localhost:8005",
        "health_path": "/health",
        "timeout": 30.0
    }
}


# ============ 服务代理依赖 ============

proxy_manager = ServiceProxyManager(SERVICE_ENDPOINTS)


async def get_proxy_manager() -> ServiceProxyManager:
    """获取服务代理管理器"""
    return proxy_manager


# ============ 风控服务代理路由 ============

@gateway_router.post("/risk/var/calculate")
async def calculate_var_proxy(
    request: Request,
    user: Dict[str, Any] = Depends(get_current_user),
    proxy: ServiceProxyManager = Depends(get_proxy_manager)
):
    """
    代理VaR计算请求到风控服务
    
    需要认证但不需要特殊权限，所有认证用户都可以查看风险指标。
    """
    try:
        # 获取请求体
        request_body = await request.body()
        
        # 添加用户信息到请求
        if request_body:
            body_data = json.loads(request_body.decode())
            body_data["user_id"] = user["user_id"]
            body_data["request_source"] = "gateway"
            request_body = json.dumps(body_data).encode()
        
        # 代理请求到风控服务
        response = await proxy.proxy_request(
            service_name="risk_service",
            method="POST",
            path="/api/v1/risk/var/calculate",
            body=request_body,
            headers=dict(request.headers),
            timeout=30.0
        )
        
        return response
        
    except Exception as e:
        logger.error(f"VaR计算代理失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"风控服务请求失败: {str(e)}"
        )


@gateway_router.post("/risk/cvar/calculate")
async def calculate_cvar_proxy(
    request: Request,
    user: Dict[str, Any] = Depends(get_current_user),
    proxy: ServiceProxyManager = Depends(get_proxy_manager)
):
    """代理CVaR计算请求到风控服务"""
    try:
        request_body = await request.body()
        
        if request_body:
            body_data = json.loads(request_body.decode())
            body_data["user_id"] = user["user_id"]
            request_body = json.dumps(body_data).encode()
        
        response = await proxy.proxy_request(
            service_name="risk_service",
            method="POST", 
            path="/api/v1/risk/cvar/calculate",
            body=request_body,
            headers=dict(request.headers),
            timeout=30.0
        )
        
        return response
        
    except Exception as e:
        logger.error(f"CVaR计算代理失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"风控服务请求失败: {str(e)}"
        )


@gateway_router.get("/risk/methods")
async def get_risk_methods_proxy(
    user: Dict[str, Any] = Depends(get_current_user),
    proxy: ServiceProxyManager = Depends(get_proxy_manager)
):
    """获取支持的风控方法"""
    try:
        response = await proxy.proxy_request(
            service_name="risk_service",
            method="GET",
            path="/api/v1/risk/methods",
            headers={"X-User-ID": user["user_id"]},
            timeout=10.0
        )
        
        return response
        
    except Exception as e:
        logger.error(f"获取风控方法失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"风控服务请求失败: {str(e)}"
        )


# ============ 市场数据服务代理路由 ============

@gateway_router.post("/market-data/quotes")
async def get_stock_quotes_proxy(
    request: Request,
    user: Dict[str, Any] = Depends(get_current_user),
    proxy: ServiceProxyManager = Depends(get_proxy_manager)
):
    """代理股票行情请求到市场数据服务"""
    try:
        request_body = await request.body()
        
        if request_body:
            body_data = json.loads(request_body.decode())
            body_data["user_id"] = user["user_id"]
            request_body = json.dumps(body_data).encode()
        
        response = await proxy.proxy_request(
            service_name="market_data_service",
            method="POST",
            path="/api/v1/market-data/quotes", 
            body=request_body,
            headers=dict(request.headers),
            timeout=10.0
        )
        
        return response
        
    except Exception as e:
        logger.error(f"股票行情代理失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"市场数据服务请求失败: {str(e)}"
        )


@gateway_router.post("/market-data/kline")
async def get_kline_data_proxy(
    request: Request,
    user: Dict[str, Any] = Depends(get_current_user),
    proxy: ServiceProxyManager = Depends(get_proxy_manager)
):
    """代理K线数据请求到市场数据服务"""
    try:
        request_body = await request.body()
        
        if request_body:
            body_data = json.loads(request_body.decode())
            body_data["user_id"] = user["user_id"] 
            request_body = json.dumps(body_data).encode()
        
        response = await proxy.proxy_request(
            service_name="market_data_service",
            method="POST",
            path="/api/v1/market-data/kline",
            body=request_body,
            headers=dict(request.headers),
            timeout=15.0
        )
        
        return response
        
    except Exception as e:
        logger.error(f"K线数据代理失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"市场数据服务请求失败: {str(e)}"
        )


# ============ 交易服务代理路由(需要交易权限) ============

@gateway_router.post("/trading/orders")
async def create_order_proxy(
    request: Request,
    user: Dict[str, Any] = Depends(require_trading_permission),
    proxy: ServiceProxyManager = Depends(get_proxy_manager)
):
    """
    代理订单创建请求到交易服务
    
    需要交易权限，确保只有授权用户可以下单。
    """
    try:
        request_body = await request.body()
        
        if request_body:
            body_data = json.loads(request_body.decode())
            body_data["user_id"] = user["user_id"]
            body_data["trader_id"] = user["username"]
            body_data["permissions"] = user["permissions"]
            request_body = json.dumps(body_data).encode()
        
        response = await proxy.proxy_request(
            service_name="trading_service",
            method="POST",
            path="/api/v1/trading/orders",
            body=request_body,
            headers=dict(request.headers),
            timeout=30.0
        )
        
        return response
        
    except Exception as e:
        logger.error(f"订单创建代理失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"交易服务请求失败: {str(e)}"
        )


@gateway_router.get("/trading/orders")
async def get_orders_proxy(
    request: Request,
    user: Dict[str, Any] = Depends(require_trading_permission),
    proxy: ServiceProxyManager = Depends(get_proxy_manager)
):
    """代理订单查询请求到交易服务"""
    try:
        # 添加用户过滤参数
        query_params = dict(request.query_params)
        query_params["user_id"] = user["user_id"]
        
        response = await proxy.proxy_request(
            service_name="trading_service",
            method="GET",
            path="/api/v1/trading/orders",
            query_params=query_params,
            headers={"X-User-ID": user["user_id"]},
            timeout=15.0
        )
        
        return response
        
    except Exception as e:
        logger.error(f"订单查询代理失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"交易服务请求失败: {str(e)}"
        )


# ============ 策略服务代理路由(需要策略权限) ============

@gateway_router.post("/strategy/execute")
async def execute_strategy_proxy(
    request: Request,
    user: Dict[str, Any] = Depends(require_strategy_permission),
    proxy: ServiceProxyManager = Depends(get_proxy_manager)
):
    """
    代理策略执行请求到策略服务
    
    需要策略权限，确保只有授权用户可以执行策略。
    """
    try:
        request_body = await request.body()
        
        if request_body:
            body_data = json.loads(request_body.decode())
            body_data["user_id"] = user["user_id"]
            body_data["executor_id"] = user["username"]
            request_body = json.dumps(body_data).encode()
        
        response = await proxy.proxy_request(
            service_name="strategy_service",
            method="POST",
            path="/api/v1/strategy/execute",
            body=request_body,
            headers=dict(request.headers),
            timeout=60.0  # 策略执行可能需要更长时间
        )
        
        return response
        
    except Exception as e:
        logger.error(f"策略执行代理失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"策略服务请求失败: {str(e)}"
        )


@gateway_router.get("/strategy/list")
async def get_strategies_proxy(
    request: Request,
    user: Dict[str, Any] = Depends(require_strategy_permission),
    proxy: ServiceProxyManager = Depends(get_proxy_manager)
):
    """代理策略列表请求到策略服务"""
    try:
        query_params = dict(request.query_params)
        query_params["user_id"] = user["user_id"]
        
        response = await proxy.proxy_request(
            service_name="strategy_service",
            method="GET",
            path="/api/v1/strategy/list",
            query_params=query_params,
            headers={"X-User-ID": user["user_id"]},
            timeout=10.0
        )
        
        return response
        
    except Exception as e:
        logger.error(f"策略列表代理失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"策略服务请求失败: {str(e)}"
        )


# ============ 组合管理服务代理路由 ============

@gateway_router.get("/portfolio/list")
async def get_portfolios_proxy(
    request: Request,
    user: Dict[str, Any] = Depends(get_current_user),
    proxy: ServiceProxyManager = Depends(get_proxy_manager)
):
    """代理组合列表请求到组合管理服务"""
    try:
        query_params = dict(request.query_params)
        query_params["user_id"] = user["user_id"]
        
        response = await proxy.proxy_request(
            service_name="portfolio_service",
            method="GET", 
            path="/api/v1/portfolio/list",
            query_params=query_params,
            headers={"X-User-ID": user["user_id"]},
            timeout=10.0
        )
        
        return response
        
    except Exception as e:
        logger.error(f"组合列表代理失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"组合管理服务请求失败: {str(e)}"
        )


# ============ 管理接口(需要管理员权限) ============

@gateway_router.get("/admin/services/health")
async def get_services_health_proxy(
    user: Dict[str, Any] = Depends(require_admin_permission),
    proxy: ServiceProxyManager = Depends(get_proxy_manager)
):
    """
    获取所有服务健康状态
    
    需要管理员权限，用于系统监控和运维。
    """
    try:
        health_results = {}
        
        for service_name in SERVICE_ENDPOINTS.keys():
            try:
                health_response = await proxy.proxy_request(
                    service_name=service_name,
                    method="GET",
                    path="/api/v1/health",  # 假设所有服务都有健康检查端点
                    headers={"X-Admin-User": user["username"]},
                    timeout=5.0
                )
                health_results[service_name] = {
                    "status": "healthy",
                    "response": health_response
                }
            except Exception as e:
                health_results[service_name] = {
                    "status": "unhealthy",
                    "error": str(e)
                }
        
        return {
            "status": "success",
            "message": "服务健康检查完成",
            "data": health_results,
            "timestamp": datetime.now().isoformat(),
            "checked_by": user["username"]
        }
        
    except Exception as e:
        logger.error(f"服务健康检查失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"健康检查失败: {str(e)}"
        )


# ============ 网关统计接口 ============

@gateway_router.get("/gateway/stats")
async def get_gateway_stats(
    user: Dict[str, Any] = Depends(require_admin_permission),
    proxy: ServiceProxyManager = Depends(get_proxy_manager)
):
    """获取网关统计信息"""
    try:
        stats = await proxy.get_proxy_stats()
        
        return {
            "status": "success",
            "message": "网关统计信息",
            "data": stats,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"获取网关统计失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取统计信息失败: {str(e)}"
        )


# ============ 错误处理器 ============

@gateway_router.exception_handler(httpx.TimeoutException)
async def handle_timeout_error(request: Request, exc: httpx.TimeoutException):
    """处理超时异常"""
    return JSONResponse(
        status_code=504,
        content={
            "status": "error",
            "error_code": "GATEWAY_TIMEOUT",
            "error_message": "后端服务响应超时",
            "timestamp": datetime.now().isoformat()
        }
    )


@gateway_router.exception_handler(httpx.ConnectError)
async def handle_connection_error(request: Request, exc: httpx.ConnectError):
    """处理连接异常"""
    return JSONResponse(
        status_code=503,
        content={
            "status": "error",
            "error_code": "SERVICE_UNAVAILABLE", 
            "error_message": "后端服务不可用",
            "timestamp": datetime.now().isoformat()
        }
    )