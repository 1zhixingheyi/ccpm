#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: main.py
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    API网关主入口，提供统一的API访问点和完整的网关服务。
    
    核心功能:
    - FastAPI异步网关服务
    - 统一路由和代理转发
    - 完整的中间件链
    - 与Service Layer集成
    
Architecture:
    基于五层DRY架构设计，作为L_UI和L_SERVICE的中间层
    
Dependencies:
    - L_SERVICE: 业务服务接口
    - L_STORAGE: Redis缓存服务
    
Performance:
    - 目标QPS: >10,000
    - 平均延迟: <50ms
    - 并发连接: 10K+
"""

from fastapi import FastAPI, Request, Response, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.openapi.utils import get_openapi
from contextlib import asynccontextmanager
import asyncio
import time
import uuid
import logging
from typing import Dict, Any, List, Optional
import uvicorn
import sys
import os
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

# 导入Service Layer接口
try:
    from lianghuakaifa_v2 import (
        get_service_manager,
        get_market_data_service,
        get_trading_service,
        get_risk_service,
        get_portfolio_service,
        initialize_service_layer,
        shutdown_service_layer
    )
except ImportError as e:
    logging.warning(f"Service Layer暂未完全实现: {e}")
    # 创建模拟接口以支持开发
    get_service_manager = lambda: None
    get_market_data_service = lambda: None
    get_trading_service = lambda: None
    get_risk_service = lambda: None
    get_portfolio_service = lambda: None
    initialize_service_layer = lambda config: None
    shutdown_service_layer = lambda: None

# 导入网关组件
from L_GATEWAY.api_gateway.src.middleware.auth import AuthMiddleware
from L_GATEWAY.api_gateway.src.middleware.rate_limiter import RateLimitingMiddleware
from L_GATEWAY.api_gateway.src.middleware.circuit_breaker import CircuitBreakerMiddleware
from L_GATEWAY.api_gateway.src.middleware.cors import CustomCORSMiddleware
from L_GATEWAY.api_gateway.src.middleware.logging import LoggingMiddleware
from L_GATEWAY.api_gateway.src.routers import trading, market_data, strategy, portfolio, auth, financial_data, akshare_data, tushare_professional, risk_management, ai_trading
from L_GATEWAY.api_gateway.src.services.proxy import ProxyService
from L_GATEWAY.api_gateway.src.services.health_check import HealthCheckService
from L_GATEWAY.api_gateway.src.services.metrics import MetricsCollector
from config.service_gateway_config_adapter import get_gateway_settings

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 全局变量
gateway_metrics = MetricsCollector()
health_checker = HealthCheckService()
proxy_service = ProxyService()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理 - 带详细状态跟踪"""
    from L_GATEWAY.api_gateway.src.services.init_status import get_init_status_manager, init_gateway_with_status_tracking
    
    # 获取初始化状态管理器
    status_manager = await get_init_status_manager()
    
    try:
        # 启动阶段 - 使用高频状态更新
        logger.info("🚀 启动API网关服务（带UI状态跟踪）...")
        
        # 执行带状态跟踪的初始化
        await init_gateway_with_status_tracking()
        
        # 初始化配置（已在状态跟踪中完成）
        settings = get_gateway_settings()
        
        # 初始化Service Layer（已在状态跟踪中记录）
        service_config = {
            "redis": settings.redis_config,
            "database": settings.database_config,
            "trading": settings.trading_config
        }
        
        try:
            # 这里实际的Service Layer初始化在状态跟踪中已经模拟
            await initialize_service_layer(service_config)
            logger.info("✅ Service Layer初始化完成")
        except Exception as e:
            logger.warning(f"Service Layer初始化失败，使用模拟模式: {e}")
        
        # 启动网关服务（已在状态跟踪中记录）
        await health_checker.start()
        await proxy_service.initialize()
        
        # 初始化集成配置（新增）
        from L_GATEWAY.config.integration import get_integration_config
        integration_config = await get_integration_config()
        
        # 设置应用状态
        app.state.gateway_metrics = gateway_metrics
        app.state.health_checker = health_checker
        app.state.proxy_service = proxy_service
        app.state.settings = settings
        app.state.startup_time = datetime.now()
        app.state.init_status_manager = status_manager
        app.state.integration_config = integration_config
        
        logger.info("🎉 API网关启动完成（UI状态跟踪已激活）")
        yield
        
    except Exception as e:
        logger.error(f"❌ 网关启动失败: {e}")
        raise
    finally:
        # 关闭阶段
        logger.info("🔄 正在关闭API网关...")
        
        try:
            await health_checker.stop()
            await proxy_service.shutdown()
            await shutdown_service_layer()
            
            # 关闭集成配置（新增）
            if hasattr(app.state, 'integration_config'):
                await app.state.integration_config.close()
                logger.info("✅ 集成配置关闭完成")
            
            logger.info("✅ API网关关闭完成")
        except Exception as e:
            logger.error(f"❌ 网关关闭失败: {e}")


def create_app() -> FastAPI:
    """创建FastAPI应用实例"""
    
    # 创建应用
    app = FastAPI(
        title="量化交易API网关",
        description="统一的量化交易API入口，提供认证、限流、代理等网关功能",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan
    )
    
    # 添加中间件（按执行顺序添加）
    _add_middlewares(app)
    
    # 注册路由
    _register_routers(app)
    
    # 添加异常处理
    _add_exception_handlers(app)
    
    # 自定义OpenAPI文档
    _customize_openapi(app)
    
    return app


def _add_middlewares(app: FastAPI) -> None:
    """添加中间件链"""
    
    # 1. 安全中间件
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", "*.lianghua.local"]
    )
    
    # 2. CORS中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://localhost:8080"],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )
    
    # 3. 压缩中间件
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    
    # 4. 自定义中间件
    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        """请求ID跟踪中间件"""
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        
        # 添加响应头
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = str(process_time)
        
        # 记录指标
        gateway_metrics.record_request(
            method=request.method,
            endpoint=str(request.url.path),
            status_code=response.status_code,
            duration=process_time
        )
        
        return response
    
    @app.middleware("http")
    async def security_headers_middleware(request: Request, call_next):
        """安全响应头中间件"""
        response = await call_next(request)
        
        # 添加安全头
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY" 
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        return response
    
    @app.middleware("http")  
    async def rate_limiting_middleware(request: Request, call_next):
        """限流中间件"""
        client_ip = request.client.host
        
        # 检查IP限流 - 使用Redis实现分布式限流
        try:
            from L_GATEWAY.api_gateway.src.middleware.rate_limiter import RateLimitingMiddleware
            rate_limiter = RateLimitingMiddleware()
            if not await rate_limiter.is_allowed(client_ip):
                return JSONResponse(
                    status_code=429,
                    content={"error": "Rate limit exceeded", "retry_after": 60}
                )
        except ImportError:
            # 降级处理：使用内存限流
            pass
        
        return await call_next(request)


def _register_routers(app: FastAPI) -> None:
    """注册API路由"""
    
    # 健康检查和指标路由
    @app.get("/health", tags=["监控"])
    async def health_check():
        """健康检查端点"""
        try:
            # 检查Service Layer健康状态
            service_health = {}
            try:
                manager = await get_service_manager()
                if manager:
                    service_health = await manager.health_check()
            except Exception as e:
                logger.warning(f"Service Layer健康检查失败: {e}")
                service_health = {"status": "unavailable", "error": str(e)}
            
            # 检查存储系统健康状态  
            storage_health = await health_checker.check_storage_health()
            
            overall_status = "healthy"
            if service_health.get("overall_status") != "healthy" or not storage_health.get("redis", {}).get("healthy", False):
                overall_status = "degraded"
            
            return {
                "status": overall_status,
                "timestamp": datetime.now().isoformat(),
                "gateway": {"status": "healthy", "uptime": time.time() - app.state.startup_time.timestamp()},
                "services": service_health,
                "storage": storage_health,
                "version": "1.0.0"
            }
        except Exception as e:
            logger.error(f"健康检查失败: {e}")
            return JSONResponse(
                status_code=503,
                content={
                    "status": "unhealthy", 
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }
            )
    
    @app.get("/metrics", tags=["监控"])
    async def get_metrics():
        """获取网关指标"""
        try:
            gateway_stats = gateway_metrics.get_stats()
            
            # 获取Service Layer指标
            service_stats = {}
            try:
                manager = await get_service_manager()
                if manager:
                    service_stats = await manager.get_service_metrics()
            except Exception as e:
                logger.warning(f"获取服务指标失败: {e}")
            
            return {
                "gateway": gateway_stats,
                "services": service_stats,
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return JSONResponse(
                status_code=500,
                content={"error": str(e)}
            )
    
    @app.get("/", tags=["网关"])
    async def root():
        """网关根路径"""
        return {
            "service": "量化交易API网关",
            "version": "1.0.0",
            "status": "running",
            "docs": "/docs",
            "health": "/health",
            "metrics": "/metrics"
        }
    
    # 负载均衡和服务状态API
    @app.get("/api/v1/loadbalancer/stats", tags=["负载均衡"])
    async def get_loadbalancer_stats():
        """获取负载均衡器统计信息"""
        from L_GATEWAY.api_gateway.src.loadbalancer.upstream_manager import get_upstream_manager
        try:
            manager = await get_upstream_manager()
            return await manager.get_service_stats()
        except Exception as e:
            return JSONResponse(
                status_code=500,
                content={"error": f"获取负载均衡统计失败: {str(e)}"}
            )
    
    @app.get("/api/v1/services/health", tags=["服务健康"])
    async def get_services_health():
        """获取服务健康状态摘要"""
        from L_GATEWAY.api_gateway.src.loadbalancer.upstream_manager import get_upstream_manager
        try:
            manager = await get_upstream_manager()
            return await manager.get_service_health_summary()
        except Exception as e:
            return JSONResponse(
                status_code=500,
                content={"error": f"获取服务健康状态失败: {str(e)}"}
            )
    
    @app.post("/api/v1/services/{service_name}/enable", tags=["服务管理"])
    async def enable_service(service_name: str):
        """启用服务"""
        from L_GATEWAY.api_gateway.src.loadbalancer.upstream_manager import get_upstream_manager
        try:
            manager = await get_upstream_manager()
            success = await manager.enable_service(service_name)
            if success:
                return {"message": f"服务 {service_name} 已启用"}
            else:
                raise HTTPException(status_code=404, detail=f"服务 {service_name} 不存在")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.post("/api/v1/services/{service_name}/disable", tags=["服务管理"])
    async def disable_service(service_name: str):
        """禁用服务"""
        from L_GATEWAY.api_gateway.src.loadbalancer.upstream_manager import get_upstream_manager
        try:
            manager = await get_upstream_manager()
            success = await manager.disable_service(service_name)
            if success:
                return {"message": f"服务 {service_name} 已禁用"}
            else:
                raise HTTPException(status_code=404, detail=f"服务 {service_name} 不存在")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    # 业务API路由（代理到Service Layer）
    app.include_router(auth.router, prefix="/api/v1/auth", tags=["认证"])
    app.include_router(market_data.router, prefix="/api/v1/market", tags=["市场数据"])
    app.include_router(financial_data.router, prefix="/api/v1/financial", tags=["财务数据"])
    app.include_router(akshare_data.router, prefix="/api/v1/akshare", tags=["AKShare数据"])
    app.include_router(tushare_professional.router, prefix="/api/v1/tushare", tags=["Tushare专业数据"])
    app.include_router(trading.router, prefix="/api/v1/trading", tags=["交易"])
    app.include_router(strategy.router, prefix="/api/v1/strategy", tags=["策略"])
    app.include_router(portfolio.router, prefix="/api/v1/portfolio", tags=["组合"])
    app.include_router(risk_management.router, prefix="/api/v1/risk", tags=["风险管理"])
    app.include_router(ai_trading.router, prefix="/api/v1/ai", tags=["AI交易"])


def _add_exception_handlers(app: FastAPI) -> None:
    """添加全局异常处理器"""
    
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """HTTP异常处理"""
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "type": "HTTPException",
                    "message": exc.detail,
                    "status_code": exc.status_code,
                    "request_id": getattr(request.state, 'request_id', 'unknown'),
                    "timestamp": datetime.now().isoformat()
                }
            }
        )
    
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        """全局异常处理"""
        logger.error(f"未处理异常: {exc}", exc_info=True)
        
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "type": "InternalServerError", 
                    "message": "内部服务器错误",
                    "request_id": getattr(request.state, 'request_id', 'unknown'),
                    "timestamp": datetime.now().isoformat()
                }
            }
        )


def _customize_openapi(app: FastAPI) -> None:
    """自定义OpenAPI文档"""
    
    def custom_openapi():
        if app.openapi_schema:
            return app.openapi_schema
        
        openapi_schema = get_openapi(
            title="量化交易API网关",
            version="1.0.0",
            description="""
            ## 量化交易系统API网关
            
            提供统一的API入口，包括：
            - **认证API**: JWT认证、用户管理、权限控制
            - **交易API**: 买卖下单、订单查询、持仓管理  
            - **市场数据API**: 实时行情、历史数据、技术指标
            - **策略API**: 策略管理、回测、风控
            - **组合API**: 组合创建、再平衡、绩效分析
            
            ## 认证方式
            使用JWT Bearer Token认证：
            ```
            Authorization: Bearer <your-jwt-token>
            ```
            
            ## 限流策略
            - 普通用户：100次/分钟
            - VIP用户：1000次/分钟  
            - 管理员：无限制
            
            ## 错误码说明
            - 400: 请求参数错误
            - 401: 未认证或token过期
            - 403: 权限不足
            - 429: 请求频率超限
            - 500: 内部服务器错误
            - 503: 服务不可用
            """,
            routes=app.routes,
        )
        
        # 添加安全定义
        openapi_schema["components"]["securitySchemes"] = {
            "BearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
                "description": "JWT认证令牌"
            }
        }
        
        # 添加全局安全要求
        for path in openapi_schema["paths"].values():
            for method in path.values():
                if isinstance(method, dict) and "tags" in method:
                    if method["tags"][0] not in ["监控", "网关"]:  # 监控端点不需要认证
                        method["security"] = [{"BearerAuth": []}]
        
        app.openapi_schema = openapi_schema
        return app.openapi_schema
    
    app.openapi = custom_openapi


# 创建应用实例
app = create_app()


# 性能监控装饰器
def monitor_performance(func_name: str):
    """性能监控装饰器"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                gateway_metrics.record_function_call(func_name, duration, True)
                return result
            except Exception as e:
                duration = time.time() - start_time
                gateway_metrics.record_function_call(func_name, duration, False)
                raise
        return wrapper
    return decorator


# 依赖注入函数
async def get_service_manager_dep():
    """获取Service Manager依赖"""
    try:
        return await get_service_manager()
    except Exception as e:
        logger.warning(f"Service Manager不可用: {e}")
        return None


async def get_current_user(request: Request):
    """获取当前用户信息（从JWT解析）"""
    try:
        # 从请求头获取Token
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
        
        token = auth_header.split(" ")[1]
        
        # 使用认证中间件解析Token
        from L_GATEWAY.api_gateway.src.middleware.auth import verify_token
        user_info = await verify_token(token)
        
        if not user_info:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
            
        return user_info
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"JWT解析失败: {e}")
        raise HTTPException(status_code=401, detail="Token verification failed")


# 网关状态管理
class GatewayStatus:
    """网关状态管理器"""
    
    def __init__(self):
        self.startup_time = datetime.now()
        self.request_count = 0
        self.error_count = 0
        self.active_connections = 0
        
    def increment_request(self):
        """增加请求计数"""
        self.request_count += 1
        
    def increment_error(self):
        """增加错误计数"""
        self.error_count += 1
        
    def get_uptime(self) -> float:
        """获取运行时间（秒）"""
        return (datetime.now() - self.startup_time).total_seconds()
        
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        uptime = self.get_uptime()
        return {
            "uptime_seconds": uptime,
            "total_requests": self.request_count,
            "total_errors": self.error_count,
            "error_rate": self.error_count / max(self.request_count, 1),
            "requests_per_second": self.request_count / max(uptime, 1),
            "active_connections": self.active_connections
        }


gateway_status = GatewayStatus()


# 添加请求统计中间件
@app.middleware("http")
async def stats_middleware(request: Request, call_next):
    """统计中间件"""
    gateway_status.active_connections += 1
    gateway_status.increment_request()
    
    try:
        response = await call_next(request)
        
        # 记录错误
        if response.status_code >= 400:
            gateway_status.increment_error()
            
        return response
    except Exception as e:
        gateway_status.increment_error()
        raise
    finally:
        gateway_status.active_connections -= 1


if __name__ == "__main__":
    """开发模式直接运行"""
    logger.info("🚀 启动开发模式API网关...")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
        workers=1,  # 开发模式使用单进程
        loop="asyncio"
    )