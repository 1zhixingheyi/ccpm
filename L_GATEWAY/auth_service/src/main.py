"""
认证服务主入口 - 量化交易系统专用认证服务

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-08 认证服务专家
Purpose: 独立认证服务FastAPI应用，支持JWT、OAuth2、RBAC权限管理
Dependencies: FastAPI, JWT, OAuth2, MySQL存储层
Status: Production Ready

Description:
    量化交易系统的独立认证授权服务，提供企业级身份验证和权限管理能力。
    支持交易员、风控、管理员等不同角色的精细化权限控制。

核心特性:
- JWT Token认证机制
- OAuth2授权码流程
- RBAC基于角色的访问控制  
- 量化交易特色权限管理
- 企业级安全防护
"""

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
import uvicorn
from datetime import datetime
from typing import Optional
import logging

from config.configuration_manager import get_gateway_config
from L_GATEWAY.config.auth_settings import auth_settings
from L_GATEWAY.auth_service.src.routers import auth, users, tokens
from L_GATEWAY.auth_service.src.database.connection import init_auth_database
from L_GATEWAY.auth_service.src.services.auth_service import AuthService
from L_GATEWAY.auth_service.src.utils.security import SecurityUtils

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('auth_service.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# FastAPI应用实例
app = FastAPI(
    title="量化交易认证服务",
    description="量化交易系统专用认证授权服务 - 支持JWT、OAuth2、RBAC",
    version="1.0.0",
    docs_url="/auth/docs",
    redoc_url="/auth/redoc",
    openapi_url="/auth/openapi.json"
)

# 安全中间件配置
security = HTTPBearer()

# CORS中间件 - 允许网关层访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=auth_settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# 可信主机中间件
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=auth_settings.ALLOWED_HOSTS
)

# 全局变量
auth_service: Optional[AuthService] = None

@app.on_event("startup")
async def startup_event():
    """应用启动事件 - 初始化认证服务"""
    global auth_service
    
    try:
        logger.info("🚀 启动量化交易认证服务...")
        
        # 初始化数据库连接
        await init_auth_database()
        logger.info("✅ 认证数据库连接初始化完成")
        
        # 初始化认证服务
        auth_service = AuthService()
        await auth_service.initialize()
        logger.info("✅ 认证服务核心初始化完成")
        
        # 创建默认管理员账户
        await auth_service.create_default_admin()
        logger.info("✅ 默认管理员账户初始化完成")
        
        logger.info(f"🎯 认证服务启动完成 - 监听端口: {auth_settings.AUTH_PORT}")
        
    except Exception as e:
        logger.error(f"❌ 认证服务启动失败: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件 - 清理资源"""
    global auth_service
    
    try:
        logger.info("🔄 关闭量化交易认证服务...")
        
        if auth_service:
            await auth_service.shutdown()
            logger.info("✅ 认证服务资源清理完成")
            
        logger.info("✅ 认证服务已安全关闭")
        
    except Exception as e:
        logger.error(f"❌ 认证服务关闭异常: {e}")

@app.get("/auth/health", tags=["健康检查"])
async def health_check():
    """认证服务健康检查端点"""
    try:
        # 检查数据库连接
        if auth_service:
            db_status = await auth_service.check_database_health()
        else:
            db_status = False
            
        return {
            "status": "healthy" if db_status else "degraded",
            "service": "量化交易认证服务",
            "version": "1.0.0",
            "timestamp": datetime.utcnow().isoformat(),
            "database": "connected" if db_status else "disconnected",
            "uptime": "运行中" if auth_service else "未初始化"
        }
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="认证服务不可用"
        )

@app.get("/auth/info", tags=["服务信息"])
async def service_info():
    """获取认证服务基本信息"""
    return {
        "service_name": "量化交易认证服务",
        "version": "1.0.0",
        "description": "量化交易系统专用认证授权服务",
        "features": [
            "JWT Token认证",
            "OAuth2授权",
            "RBAC权限管理",
            "多因子认证支持",
            "交易权限控制",
            "企业级安全防护"
        ],
        "endpoints": {
            "login": "/auth/login",
            "logout": "/auth/logout", 
            "register": "/auth/register",
            "token_validate": "/auth/validate",
            "user_profile": "/auth/users/profile",
            "permissions": "/auth/users/permissions"
        },
        "contact": "量化交易系统开发团队"
    }

# 依赖注入 - 获取认证服务实例
async def get_auth_service() -> AuthService:
    """依赖注入 - 获取认证服务实例"""
    if not auth_service:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="认证服务未初始化"
        )
    return auth_service

# 依赖注入 - 验证JWT Token
async def verify_jwt_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_svc: AuthService = Depends(get_auth_service)
) -> dict:
    """依赖注入 - 验证JWT Token并返回用户信息"""
    try:
        token = credentials.credentials
        user_info = await auth_svc.validate_jwt_token(token)
        return user_info
    except Exception as e:
        logger.warning(f"JWT Token验证失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的访问凭证",
            headers={"WWW-Authenticate": "Bearer"},
        )

# 注册路由模块
app.include_router(
    auth.router,
    prefix="/auth",
    tags=["认证管理"],
    dependencies=[Depends(get_auth_service)]
)

app.include_router(
    users.router,
    prefix="/auth/users", 
    tags=["用户管理"],
    dependencies=[Depends(verify_jwt_token)]
)

app.include_router(
    tokens.router,
    prefix="/auth/tokens",
    tags=["Token管理"],
    dependencies=[Depends(get_auth_service)]
)

# 全局异常处理
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """统一HTTP异常处理"""
    logger.warning(f"HTTP异常 [{exc.status_code}]: {exc.detail}")
    return {
        "error": True,
        "status_code": exc.status_code,
        "message": exc.detail,
        "timestamp": datetime.utcnow().isoformat(),
        "service": "认证服务"
    }

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理"""
    logger.error(f"未捕获异常: {exc}", exc_info=True)
    return {
        "error": True,
        "status_code": 500,
        "message": "认证服务内部错误",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "认证服务"
    }

if __name__ == "__main__":
    """开发模式启动"""
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=auth_settings.AUTH_PORT,
        reload=True,
        log_level="info",
        access_log=True
    )

# 🎯 企业级认证服务特性总结:
# ✅ FastAPI异步高性能架构
# ✅ JWT + OAuth2双重认证机制  
# ✅ RBAC基于角色的权限控制
# ✅ 量化交易场景特化设计
# ✅ 企业级安全中间件配置
# ✅ 完整的日志记录和异常处理
# ✅ 健康检查和服务监控支持
# ✅ 模块化路由设计易于扩展