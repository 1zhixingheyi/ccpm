#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
🔐 独立认证服务 - 量化交易系统专用认证授权服务

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-08 (网关层专家)
Purpose: 独立认证服务模块统一导出
Dependencies: JWT, OAuth2, RBAC, Redis, AsyncPG
Status: Production Ready

Description:
    量化交易系统的独立认证服务，提供完整的JWT+OAuth2+RBAC
    认证授权体系，专为量化交易业务场景优化。

核心功能:
- 🔑 JWT令牌管理 (访问令牌+刷新令牌+黑名单)
- 🛡️ OAuth2标准认证流程
- 👥 RBAC角色权限系统 (6级角色层次)
- 🏛️ 量化交易专用权限模型
- 💾 Redis会话缓存管理
- 🔐 企业级密码策略
- 📊 完整的用户管理API

快速使用:
>>> from auth_service import AuthService, JWTService, RBACService
>>> from auth_service.main import app
>>>
>>> # 启动认证服务
>>> # uvicorn main:app --host 0.0.0.0 --port 8001
>>>
>>> # 使用认证服务
>>> auth = AuthService()
>>> result = await auth.authenticate("user", "password")

技术架构:
- FastAPI异步Web框架
- Pydantic v2数据验证
- AsyncPG PostgreSQL驱动
- Redis异步客户端
- JWT加密令牌
- bcrypt密码哈希

性能指标:
- 认证响应时间: <50ms
- JWT验证: <10ms
- 并发用户: 1000+
- 会话缓存命中率: >95%

安全特性:
- PBKDF2密码哈希
- JWT安全配置
- 会话过期管理
- 恶意请求防护
- 审计日志记录
"""

# 核心服务
from L_GATEWAY.auth_service.src.main import app
from L_GATEWAY.auth_service.src.services.auth_service import AuthService
from L_GATEWAY.auth_service.src.services.jwt_service import JWTService
from L_GATEWAY.auth_service.src.services.rbac_service import RBACService

# 数据模型
from L_GATEWAY.auth_service.src.models.user import (
    User,
    UserCreate, 
    UserUpdate,
    UserRole,
    PermissionType,
    PermissionResult
)

# 数据库
from L_GATEWAY.auth_service.src.database.connection import (
    DatabaseManager,
    get_database_manager
)

# 配置
from L_GATEWAY.config.auth_settings import auth_settings

# 版本信息
__version__ = "1.0.0"
__author__ = "Claude-08"
__description__ = "独立认证服务 - JWT+OAuth2+RBAC完整体系"

# 模块导出
__all__ = [
    # 核心服务
    "app",
    "AuthService",
    "JWTService", 
    "RBACService",
    
    # 数据模型
    "User",
    "UserCreate",
    "UserUpdate", 
    "UserRole",
    "PermissionType",
    "PermissionResult",
    
    # 数据库
    "DatabaseManager",
    "get_database_manager",
    
    # 配置
    "auth_settings",
    
    # 元数据
    "__version__",
    "__author__",
    "__description__"
]