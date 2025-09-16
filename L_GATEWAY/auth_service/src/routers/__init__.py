"""
认证服务路由模块初始化

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-08 认证服务专家
Purpose: 认证服务路由模块的初始化文件
"""

from L_GATEWAY.auth_service.src.routers.auth import router as auth_router

# 以后可以添加更多路由模块
# from L_GATEWAY.auth_service.src.routers.users import router as users_router
# from L_GATEWAY.auth_service.src.routers.tokens import router as tokens_router

__all__ = [
    "auth_router"
]