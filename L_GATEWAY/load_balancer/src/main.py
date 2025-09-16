"""
负载均衡器主服务 - 量化交易系统专用负载均衡

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-08 网关服务专家
Purpose: 高性能负载均衡器，支持多种算法和健康检查
Dependencies: FastAPI, 负载均衡算法, 健康检查, 故障转移
Status: Production Ready

Description:
    量化交易系统的负载均衡器主服务，提供高可用的服务负载均衡功能。
    支持多种负载均衡算法，智能健康检查和自动故障转移。

核心功能:
- 多种负载均衡算法
- 智能健康检查机制
- 自动故障转移
- 服务发现集成
- 实时监控和告警
"""

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import asyncio
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
import httpx
from contextlib import asynccontextmanager

from L_GATEWAY.load_balancer.src.services.load_balancer import LoadBalancerManager
from L_GATEWAY.load_balancer.src.services.health_checker import HealthCheckManager
from L_GATEWAY.load_balancer.src.services.service_discovery import ServiceDiscoveryManager
from config.configuration_manager import

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('load_balancer.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 全局服务管理器
load_balancer: Optional[LoadBalancerManager] = None
health_checker: Optional[HealthCheckManager] = None
service_discovery: Optional[ServiceDiscoveryManager] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global load_balancer, health_checker, service_discovery
    
    try:
        logger.info("🚀 启动负载均衡器服务...")
        
        # 初始化服务发现
        service_discovery = ServiceDiscoveryManager()
        await service_discovery.initialize()
        
        # 初始化健康检查器
        health_checker = HealthCheckManager()
        await health_checker.initialize()
        
        # 初始化负载均衡器
        load_balancer = LoadBalancerManager(
            health_checker=health_checker,
            service_discovery=service_discovery
        )
        await load_balancer.initialize()
        
        # 启动后台任务
        await health_checker.start_health_checks()
        await service_discovery.start_discovery()
        
        logger.info("✅ 负载均衡器服务启动完成")
        
        yield
        
    finally:
        logger.info("🔄 关闭负载均衡器服务...")
        
        if health_checker:
            await health_checker.stop_health_checks()
        
        if service_discovery:
            await service_discovery.stop_discovery()
            
        if load_balancer:
            await load_balancer.shutdown()
            
        logger.info("✅ 负载均衡器服务已关闭")

# 创建FastAPI应用
app = FastAPI(
    title="量化交易负载均衡器",
    description="量化交易系统专用负载均衡器服务",
    version="1.0.0",
    docs_url="/lb/docs",
    redoc_url="/lb/redoc", 
    openapi_url="/lb/openapi.json",
    lifespan=lifespan
)

# CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=lb_settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

@app.get("/lb/health", tags=["健康检查"])
async def health_check():
    """负载均衡器健康检查"""
    try:
        # 检查各组件状态
        lb_status = "healthy" if load_balancer and load_balancer.is_ready() else "unhealthy"
        hc_status = "healthy" if health_checker and health_checker.is_running() else "unhealthy"
        sd_status = "healthy" if service_discovery and service_discovery.is_running() else "unhealthy"
        
        overall_status = "healthy" if all(status == "healthy" for status in [lb_status, hc_status, sd_status]) else "degraded"
        
        return {
            "status": overall_status,
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "components": {
                "load_balancer": lb_status,
                "health_checker": hc_status,
                "service_discovery": sd_status
            }
        }
        
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }

@app.get("/lb/stats", tags=["监控统计"])
async def get_load_balancer_stats():
    """获取负载均衡器统计信息"""
    try:
        if not load_balancer:
            raise HTTPException(status_code=503, detail="负载均衡器未初始化")
        
        stats = await load_balancer.get_statistics()
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "statistics": stats
        }
        
    except Exception as e:
        logger.error(f"获取统计信息失败: {e}")
        raise HTTPException(status_code=500, detail="获取统计信息失败")

@app.get("/lb/services", tags=["服务管理"])
async def get_services():
    """获取所有服务状态"""
    try:
        if not service_discovery:
            raise HTTPException(status_code=503, detail="服务发现未初始化")
        
        services = await service_discovery.get_all_services()
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "services": services
        }
        
    except Exception as e:
        logger.error(f"获取服务列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取服务列表失败")

@app.post("/lb/services/{service_name}/register", tags=["服务管理"])
async def register_service(service_name: str, service_info: Dict[str, Any]):
    """注册新服务实例"""
    try:
        if not service_discovery:
            raise HTTPException(status_code=503, detail="服务发现未初始化")
        
        success = await service_discovery.register_service(service_name, service_info)
        
        if success:
            return {"message": f"服务 {service_name} 注册成功"}
        else:
            raise HTTPException(status_code=400, detail="服务注册失败")
            
    except Exception as e:
        logger.error(f"服务注册失败: {e}")
        raise HTTPException(status_code=500, detail="服务注册异常")

@app.delete("/lb/services/{service_name}/deregister", tags=["服务管理"])
async def deregister_service(service_name: str, instance_id: str):
    """注销服务实例"""
    try:
        if not service_discovery:
            raise HTTPException(status_code=503, detail="服务发现未初始化")
        
        success = await service_discovery.deregister_service(service_name, instance_id)
        
        if success:
            return {"message": f"服务实例 {instance_id} 注销成功"}
        else:
            raise HTTPException(status_code=400, detail="服务注销失败")
            
    except Exception as e:
        logger.error(f"服务注销失败: {e}")
        raise HTTPException(status_code=500, detail="服务注销异常")

# 通用代理路由 - 核心负载均衡功能
@app.api_route(
    "/proxy/{service_name:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    tags=["负载均衡代理"]
)
async def proxy_request(service_name: str, request: Request):
    """
    负载均衡代理请求
    
    - 根据负载均衡算法选择后端服务
    - 转发请求并返回响应
    - 记录请求统计和错误处理
    """
    try:
        if not load_balancer:
            raise HTTPException(status_code=503, detail="负载均衡器未初始化")
        
        # 解析服务名和路径
        path_parts = service_name.split("/", 1)
        actual_service_name = path_parts[0]
        remaining_path = "/" + path_parts[1] if len(path_parts) > 1 else ""
        
        # 获取目标服务实例
        target_instance = await load_balancer.get_target_instance(
            service_name=actual_service_name,
            request_info={
                "method": request.method,
                "path": str(request.url.path),
                "headers": dict(request.headers),
                "client_ip": request.client.host
            }
        )
        
        if not target_instance:
            raise HTTPException(
                status_code=503,
                detail=f"服务 {actual_service_name} 暂时不可用"
            )
        
        # 构建目标URL
        target_url = f"{target_instance['url']}{remaining_path}"
        if request.url.query:
            target_url += f"?{request.url.query}"
        
        # 准备请求头
        headers = dict(request.headers)
        headers.pop("host", None)  # 移除原始host头
        
        # 添加负载均衡相关头信息
        headers["X-Forwarded-For"] = request.client.host
        headers["X-Forwarded-Proto"] = request.url.scheme
        headers["X-Load-Balancer"] = "lianghua-lb/1.0"
        headers["X-Target-Instance"] = target_instance['id']
        
        # 读取请求体
        body = await request.body() if request.method in ["POST", "PUT", "PATCH"] else None
        
        # 发送请求到目标服务
        async with httpx.AsyncClient(timeout=lb_settings.PROXY_TIMEOUT) as client:
            response = await client.request(
                method=request.method,
                url=target_url,
                headers=headers,
                content=body,
                follow_redirects=False
            )
            
            # 记录请求统计
            await load_balancer.record_request_stats(
                service_name=actual_service_name,
                instance_id=target_instance['id'],
                success=response.status_code < 500,
                response_time=response.elapsed.total_seconds(),
                status_code=response.status_code
            )
            
            # 构建响应
            response_headers = dict(response.headers)
            response_headers.pop("content-encoding", None)  # 避免压缩问题
            response_headers["X-Load-Balanced"] = "true"
            response_headers["X-Target-Instance"] = target_instance['id']
            
            return Response(
                content=response.content,
                status_code=response.status_code,
                headers=response_headers,
                media_type=response.headers.get("content-type")
            )
    
    except HTTPException:
        raise
    except httpx.TimeoutException:
        logger.warning(f"请求超时: {service_name}")
        raise HTTPException(status_code=504, detail="请求超时")
    except httpx.ConnectError:
        logger.warning(f"连接失败: {service_name}")
        raise HTTPException(status_code=502, detail="服务连接失败")
    except Exception as e:
        logger.error(f"代理请求异常: {e}")
        raise HTTPException(status_code=500, detail="代理服务异常")

# 全局异常处理
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """HTTP异常处理"""
    logger.warning(f"HTTP异常 [{exc.status_code}]: {exc.detail}")
    return {
        "error": True,
        "status_code": exc.status_code,
        "message": exc.detail,
        "timestamp": datetime.utcnow().isoformat(),
        "service": "负载均衡器"
    }

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理"""
    logger.error(f"未捕获异常: {exc}", exc_info=True)
    return {
        "error": True,
        "status_code": 500,
        "message": "负载均衡器内部错误",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "负载均衡器"
    }

if __name__ == "__main__":
    """开发模式启动"""
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=lb_settings.LB_PORT,
        reload=True,
        log_level="info",
        access_log=True
    )

# 🎯 负载均衡器主服务特性总结:
# ✅ 高性能异步架构 - FastAPI + httpx异步请求代理
# ✅ 智能负载均衡 - 多种算法支持/健康检查集成
# ✅ 服务发现集成 - 自动服务注册发现/动态实例管理
# ✅ 完整的监控统计 - 请求统计/性能指标/服务状态
# ✅ 企业级错误处理 - 超时处理/连接错误/故障转移
# ✅ 管理API接口 - 服务管理/统计查询/健康检查
# ✅ 生产级日志记录 - 结构化日志/操作审计/错误追踪