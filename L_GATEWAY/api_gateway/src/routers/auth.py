#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: auth.py
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    认证相关API路由实现
    
    核心功能:
    - 用户登录接口
    - 令牌刷新接口
    - 用户信息查询接口
    - 退出登录接口
    
Architecture:
    作为网关层认证入口，代理到auth_service或直接处理
    
Dependencies:
    - FastAPI: API框架
    - Pydantic: 数据验证
    - middleware.auth: 认证组件
    
Performance:
    - 登录接口: <100ms
    - 令牌验证: <10ms
"""

from fastapi import APIRouter, HTTPException, status, Depends, Request
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
import logging
from datetime import datetime

from L_GATEWAY.api_gateway.middleware.auth import (
    jwt_manager,
    security_manager,
    get_current_user,
    token_blacklist
)

logger = logging.getLogger(__name__)

router = APIRouter()


# 请求模型
class LoginRequest(BaseModel):
    """登录请求模型"""
    username: str = Field(..., description="用户名", min_length=3, max_length=50)
    password: str = Field(..., description="密码", min_length=6, max_length=100)
    remember_me: bool = Field(False, description="记住登录状态")


class TokenRefreshRequest(BaseModel):
    """令牌刷新请求模型"""
    refresh_token: str = Field(..., description="刷新令牌")


class LogoutRequest(BaseModel):
    """退出登录请求模型"""
    refresh_token: Optional[str] = Field(None, description="刷新令牌（可选）")


# 响应模型
class LoginResponse(BaseModel):
    """登录响应模型"""
    access_token: str = Field(..., description="访问令牌")
    refresh_token: str = Field(..., description="刷新令牌")
    token_type: str = Field("bearer", description="令牌类型")
    expires_in: int = Field(..., description="令牌过期时间（秒）")
    user_info: Dict[str, Any] = Field(..., description="用户信息")


class UserInfoResponse(BaseModel):
    """用户信息响应模型"""
    user_id: str = Field(..., description="用户ID")
    username: str = Field(..., description="用户名")
    roles: list = Field(..., description="用户角色")
    permissions: list = Field(..., description="用户权限")
    last_login: Optional[str] = Field(None, description="最后登录时间")


@router.post("/login", response_model=LoginResponse, summary="用户登录")
async def login(login_data: LoginRequest, request: Request) -> LoginResponse:
    """
    用户登录接口
    
    - 验证用户名密码
    - 检查登录尝试次数
    - 生成JWT令牌
    - 返回用户信息
    """
    try:
        client_ip = request.client.host
        identifier = f"{login_data.username}:{client_ip}"
        
        # 检查登录尝试次数
        if not await security_manager.check_login_attempts(identifier):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="登录尝试次数过多，账户已被临时锁定"
            )
        
        # 验证用户凭据（这里是模拟实现，实际需要查询数据库）
        user_info = await _authenticate_user(login_data.username, login_data.password)
        if not user_info:
            await security_manager.record_failed_attempt(identifier)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户名或密码错误"
            )
        
        # 清除失败尝试记录
        await security_manager.clear_failed_attempts(identifier)
        
        # 生成令牌
        token_data = {
            "sub": user_info["user_id"],
            "username": user_info["username"],
            "roles": user_info["roles"],
            "permissions": user_info["permissions"]
        }
        
        access_token = jwt_manager.create_access_token(token_data)
        refresh_token = jwt_manager.create_refresh_token(user_info["user_id"])
        
        # 记录登录日志
        logger.info(f"用户登录成功: {login_data.username} from {client_ip}")
        
        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=jwt_manager.access_token_expire_minutes * 60,
            user_info=user_info
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"登录处理异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="登录处理失败"
        )


@router.post("/refresh", response_model=Dict[str, Any], summary="刷新访问令牌")
async def refresh_token(refresh_data: TokenRefreshRequest) -> Dict[str, Any]:
    """
    刷新访问令牌
    
    - 验证刷新令牌
    - 生成新的访问令牌
    - 可选择生成新的刷新令牌
    """
    try:
        # 验证刷新令牌
        payload = await _verify_refresh_token(refresh_data.refresh_token)
        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="无效的刷新令牌"
            )
        
        user_id = payload.get("sub")
        
        # 获取用户信息（这里是模拟实现）
        user_info = await _get_user_by_id(user_id)
        if not user_info:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户不存在"
            )
        
        # 生成新的访问令牌
        token_data = {
            "sub": user_info["user_id"],
            "username": user_info["username"],
            "roles": user_info["roles"],
            "permissions": user_info["permissions"]
        }
        
        new_access_token = jwt_manager.create_access_token(token_data)
        
        return {
            "access_token": new_access_token,
            "token_type": "bearer",
            "expires_in": jwt_manager.access_token_expire_minutes * 60
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"令牌刷新异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="令牌刷新失败"
        )


@router.post("/logout", summary="用户退出登录")
async def logout(
    logout_data: LogoutRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, str]:
    """
    用户退出登录
    
    - 将当前访问令牌加入黑名单
    - 可选将刷新令牌加入黑名单
    """
    try:
        user_id = current_user["user_id"]
        jti = current_user["jti"]
        exp = current_user["exp"]
        
        # 将访问令牌加入黑名单
        if token_blacklist:
            await token_blacklist.add_token(jti, exp)
        
        # 如果提供了刷新令牌，也将其加入黑名单
        if logout_data.refresh_token:
            refresh_payload = await _verify_refresh_token(logout_data.refresh_token)
            if refresh_payload:
                await token_blacklist.add_token(
                    refresh_payload.get("jti"), 
                    refresh_payload.get("exp")
                )
        
        logger.info(f"用户退出登录: {user_id}")
        
        return {"message": "退出登录成功"}
        
    except Exception as e:
        logger.error(f"退出登录异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="退出登录失败"
        )


@router.get("/me", response_model=UserInfoResponse, summary="获取当前用户信息")
async def get_current_user_info(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> UserInfoResponse:
    """
    获取当前认证用户的详细信息
    
    - 用户基本信息
    - 角色和权限
    - 登录历史
    """
    try:
        # 获取完整用户信息（从数据库或缓存）
        full_user_info = await _get_user_by_id(current_user["user_id"])
        if not full_user_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户信息不存在"
            )
        
        return UserInfoResponse(
            user_id=full_user_info["user_id"],
            username=full_user_info["username"],
            roles=full_user_info["roles"],
            permissions=full_user_info["permissions"],
            last_login=full_user_info.get("last_login")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取用户信息异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取用户信息失败"
        )


@router.get("/permissions", summary="获取当前用户权限列表")
async def get_user_permissions(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """获取当前用户的详细权限信息"""
    return {
        "user_id": current_user["user_id"],
        "roles": current_user["roles"],
        "permissions": current_user["permissions"],
        "timestamp": datetime.now().isoformat()
    }


# 辅助函数（模拟实现，实际需要集成Service Layer）
async def _authenticate_user(username: str, password: str) -> Optional[Dict[str, Any]]:
    """认证用户 - 集成Service Layer认证服务"""
    try:
        # 尝试集成Service Layer的认证服务
        from ...services.auth_service import authenticate_user_service
        return await authenticate_user_service(username, password)
    except ImportError:
        logger.warning("Service Layer认证服务不可用，使用内置认证")
    
    # 模拟用户数据
    mock_users = {
        "admin": {
            "user_id": "admin_001",
            "username": "admin",
            "password_hash": "hashed_admin_password",
            "roles": ["admin"],
            "permissions": [
                "system:admin", "system:config", "system:monitor",
                "trading:view", "trading:buy", "trading:sell", "trading:cancel",
                "strategy:view", "strategy:create", "strategy:edit", "strategy:delete", "strategy:execute",
                "portfolio:view", "portfolio:edit", "portfolio:delete"
            ]
        },
        "trader": {
            "user_id": "trader_001", 
            "username": "trader",
            "password_hash": "hashed_trader_password",
            "roles": ["trader"],
            "permissions": [
                "trading:view", "trading:buy", "trading:sell", "trading:cancel",
                "strategy:view", "strategy:execute",
                "portfolio:view", "portfolio:edit"
            ]
        }
    }
    
    user = mock_users.get(username)
    if user and password == "demo123":  # 简化的密码验证
        return {
            "user_id": user["user_id"],
            "username": user["username"],
            "roles": user["roles"],
            "permissions": user["permissions"],
            "last_login": datetime.now().isoformat()
        }
    
    return None


async def _verify_refresh_token(token: str) -> Optional[Dict[str, Any]]:
    """验证刷新令牌"""
    try:
        from jose import jwt
        payload = jwt.decode(token, jwt_manager.secret_key, algorithms=[jwt_manager.algorithm])
        
        if payload.get("type") != "refresh":
            return None
            
        return payload
        
    except Exception as e:
        logger.warning(f"刷新令牌验证失败: {e}")
        return None


async def _get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    """根据用户ID获取用户信息 - 集成Service Layer用户服务"""
    try:
        # 尝试集成Service Layer的用户服务
        from ...services.user_service import get_user_by_id_service
        return await get_user_by_id_service(user_id)
    except ImportError:
        logger.warning("Service Layer用户服务不可用，使用内置用户数据")
    
    # 模拟用户信息
    mock_user_data = {
        "admin_001": {
            "user_id": "admin_001",
            "username": "admin",
            "roles": ["admin"],
            "permissions": [
                "system:admin", "system:config", "system:monitor",
                "trading:view", "trading:buy", "trading:sell", "trading:cancel",
                "strategy:view", "strategy:create", "strategy:edit", "strategy:delete", "strategy:execute",
                "portfolio:view", "portfolio:edit", "portfolio:delete"
            ],
            "last_login": datetime.now().isoformat()
        },
        "trader_001": {
            "user_id": "trader_001",
            "username": "trader", 
            "roles": ["trader"],
            "permissions": [
                "trading:view", "trading:buy", "trading:sell", "trading:cancel",
                "strategy:view", "strategy:execute",
                "portfolio:view", "portfolio:edit"
            ],
            "last_login": datetime.now().isoformat()
        }
    }
    
    return mock_user_data.get(user_id)