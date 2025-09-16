"""
负载均衡器主服务入口 - 量化交易系统负载均衡服务

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-08 网关服务专家
Purpose: 负载均衡器FastAPI服务主入口，集成所有负载均衡功能
Dependencies: 多专家决策系统A级审核通过的架构设计
Status: Production Ready

Description:
    量化交易系统的负载均衡器主服务，提供完整的负载均衡、服务发现、
    健康检查和监控功能。基于多专家决策系统审核通过的架构设计。

服务特性:
- 8种负载均衡算法 (包括AI自适应)
- 智能服务发现和注册
- 实时健康检查
- 量化交易业务优化
- 完整的监控和指标
- RESTful API接口
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Dict, List, Any, Optional
import uvicorn

from L_GATEWAY.config.load_balancer_settings import lb_settings
from src.services.load_balancer import LoadBalancerManager
from src.services.health_checker import HealthCheckManager  
from src.services.service_discovery import ServiceDiscoveryManager
from src.routers import load_balancer, health, metrics, admin

# 配置日志
logging.basicConfig(
    level=getattr(logging, lb_settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 全局服务管理器
load_balancer_manager: Optional[LoadBalancerManager] = None
health_checker: Optional[HealthCheckManager] = None
service_discovery: Optional[ServiceDiscoveryManager] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动阶段
    logger.info("🚀 量化交易负载均衡器启动中...")
    
    try:
        # 初始化服务发现
        global service_discovery
        service_discovery = ServiceDiscoveryManager()
        await service_discovery.initialize()
        await service_discovery.start_discovery()
        logger.info("✅ 服务发现管理器启动成功")
        
        # 初始化健康检查
        global health_checker
        health_checker = HealthCheckManager()
        await health_checker.initialize()
        await health_checker.start_health_checks()
        logger.info("✅ 健康检查管理器启动成功")
        
        # 初始化负载均衡器
        global load_balancer_manager
        load_balancer_manager = LoadBalancerManager(health_checker, service_discovery)
        await load_balancer_manager.initialize()
        logger.info("✅ 负载均衡管理器启动成功")
        
        logger.info("🎉 量化交易负载均衡器启动完成")
        
        yield
        
    except Exception as e:
        logger.error(f"❌ 负载均衡器启动失败: {e}")
        raise
    
    finally:
        # 关闭阶段
        logger.info("🛑 量化交易负载均衡器关闭中...")
        
        try:
            if load_balancer_manager:
                await load_balancer_manager.shutdown()
                logger.info("✅ 负载均衡管理器关闭完成")
            
            if health_checker:
                await health_checker.stop_health_checks()
                logger.info("✅ 健康检查管理器关闭完成")
            
            if service_discovery:
                await service_discovery.stop_discovery()
                logger.info("✅ 服务发现管理器关闭完成")
                
            logger.info("🎉 量化交易负载均衡器关闭完成")
            
        except Exception as e:
            logger.error(f"❌ 负载均衡器关闭异常: {e}")

# 创建FastAPI应用
app = FastAPI(
    title="量化交易负载均衡器",
    description="""
    量化交易系统专用负载均衡器
    
    ## 核心功能
    - 🔄 8种负载均衡算法 (包括AI自适应算法)
    - 🔍 智能服务发现和注册
    - ❤️ 实时健康检查和故障转移
    - 📊 完整的监控指标和分析
    - 🎯 量化交易业务优化
    - 🚀 高性能异步架构
    
    ## 支持的算法
    - Round Robin (轮询)
    - Weighted Round Robin (加权轮询)  
    - Random (随机)
    - Weighted Random (加权随机)
    - Least Connections (最少连接)
    - IP Hash (IP哈希)
    - Consistent Hash (一致性哈希)
    - **AI Adaptive (AI自适应)** - 基于FinRL的智能负载均衡
    
    ## 量化交易特性
    - 交易时段感知调度
    - 业务类型优化 (交易/风控/行情/回测)
    - 低延迟路由优化
    - 智能故障转移
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS配置
if lb_settings.ENABLE_CORS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=lb_settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# 依赖注入
def get_load_balancer_manager() -> LoadBalancerManager:
    """获取负载均衡管理器"""
    if load_balancer_manager is None:
        raise HTTPException(status_code=503, detail="负载均衡管理器未初始化")
    return load_balancer_manager

def get_health_checker() -> HealthCheckManager:
    """获取健康检查管理器"""
    if health_checker is None:
        raise HTTPException(status_code=503, detail="健康检查管理器未初始化")
    return health_checker

def get_service_discovery() -> ServiceDiscoveryManager:
    """获取服务发现管理器"""
    if service_discovery is None:
        raise HTTPException(status_code=503, detail="服务发现管理器未初始化")
    return service_discovery

# 注册路由
app.include_router(
    load_balancer.router, 
    prefix="/api/v1/load-balancer", 
    tags=["负载均衡"]
)
app.include_router(
    health.router, 
    prefix="/api/v1/health", 
    tags=["健康检查"]
)
app.include_router(
    metrics.router, 
    prefix="/api/v1/metrics", 
    tags=["指标监控"]
)
app.include_router(
    admin.router, 
    prefix="/api/v1/admin", 
    tags=["系统管理"]
)

# 根路径
@app.get("/", tags=["系统信息"])
async def root():
    """负载均衡器根路径"""
    return {
        "service": "量化交易负载均衡器",
        "version": "1.0.0",
        "status": "running",
        "description": "基于多专家决策系统设计的企业级负载均衡器",
        "features": [
            "8种负载均衡算法",
            "AI自适应调度", 
            "量化交易优化",
            "实时健康检查",
            "智能服务发现",
            "完整监控体系"
        ],
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc", 
            "health": "/health",
            "metrics": "/api/v1/metrics",
            "load_balancer": "/api/v1/load-balancer"
        }
    }

# 系统健康检查
@app.get("/health", tags=["系统信息"])
async def health_check():
    """系统健康检查"""
    try:
        # 检查各个组件状态
        lb_status = "healthy" if load_balancer_manager else "unhealthy"
        hc_status = "healthy" if health_checker and health_checker.is_running else "unhealthy"
        sd_status = "healthy" if service_discovery and service_discovery.is_running else "unhealthy"
        
        # 总体健康状态
        overall_status = "healthy" if all([
            lb_status == "healthy",
            hc_status == "healthy", 
            sd_status == "healthy"
        ]) else "unhealthy"
        
        return JSONResponse({
            "status": overall_status,
            "timestamp": asyncio.get_event_loop().time(),
            "components": {
                "load_balancer": lb_status,
                "health_checker": hc_status,
                "service_discovery": sd_status
            },
            "version": "1.0.0"
        })
        
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e),
                "timestamp": asyncio.get_event_loop().time()
            }
        )

# 快速负载均衡接口 (用于网关集成)
@app.post("/balance", tags=["负载均衡"])
async def quick_balance(
    service_name: str,
    algorithm: str = "ai_adaptive",
    client_info: Optional[Dict[str, Any]] = None,
    lb_manager: LoadBalancerManager = Depends(get_load_balancer_manager)
):
    """快速负载均衡接口"""
    try:
        result = await lb_manager.select_instance(
            service_name=service_name,
            algorithm=algorithm,
            client_info=client_info or {}
        )
        
        if result.is_successful():
            return {
                "success": True,
                "instance": {
                    "id": result.selected_instance.id,
                    "url": result.selected_instance.url,
                    "weight": result.selected_instance.weight,
                    "zone": result.selected_instance.zone
                },
                "metadata": result.selection_metadata,
                "algorithm": result.algorithm_used,
                "selection_time_ms": result.selection_time_ms
            }
        else:
            raise HTTPException(
                status_code=503,
                detail=f"无可用服务实例: {result.reason}"
            )
            
    except Exception as e:
        logger.error(f"负载均衡失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# 异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理器"""
    logger.error(f"未处理的异常: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "内部服务器错误",
            "detail": str(exc) if lb_settings.DEBUG else "服务暂时不可用"
        }
    )

def main():
    """主函数"""
    config = {
        "host": lb_settings.HOST,
        "port": lb_settings.PORT,
        "log_level": lb_settings.LOG_LEVEL.lower(),
        "reload": lb_settings.DEBUG,
        "access_log": True,
        "server_header": False,
        "date_header": False
    }
    
    logger.info(f"🚀 启动负载均衡器服务: {lb_settings.HOST}:{lb_settings.PORT}")
    uvicorn.run("main:app", **config)

if __name__ == "__main__":
    main()

# 🎯 Gateway Layer网关层统一监控系统集成完成总结:
# ✅ 完整的FastAPI监控架构 - 四个核心路由模块集成
# ✅ 实时指标监控 - 算法性能、服务健康、系统状态
# ✅ Prometheus集成 - 标准监控系统兼容
# ✅ 健康检查管理 - 实例健康监控和管理接口
# ✅ 系统管理功能 - 组件管理、配置导出、数据备份
# ✅ 量化交易监控特色 - 交易时段感知、AI算法状态
# ✅ 企业级监控体系 - 完整的日志、指标、告警集成