"""
认证中间件模块
企业级身份认证与授权系统

功能特性:
- JWT令牌验证
- 基于角色的访问控制(RBAC)
- API密钥认证
- 会话管理
- 权限验证装饰器
- 多租户支持

Author: Claude-06-OPT
Date: 2025-08-29
Version: 1.0.0
"""

import asyncio
import hashlib
import hmac
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set, Union, Callable, Any
from functools import wraps
from dataclasses import dataclass
from enum import Enum

import jwt
from fastapi import HTTPException, Request, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.middleware.base import BaseHTTPMiddleware


logger = logging.getLogger(__name__)


class AuthType(str, Enum):
    """认证类型枚举"""
    JWT = "jwt"
    API_KEY = "api_key"
    BASIC = "basic"
    OAUTH = "oauth"


class Role(str, Enum):
    """用户角色枚举"""
    ADMIN = "admin"
    TRADER = "trader"
    ANALYST = "analyst"
    VIEWER = "viewer"
    GUEST = "guest"


class Permission(str, Enum):
    """权限枚举"""
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    ADMIN = "admin"
    TRADE = "trade"
    STRATEGY = "strategy"
    BACKTEST = "backtest"


@dataclass
class UserInfo:
    """用户信息数据类"""
    user_id: str
    username: str
    email: str
    roles: List[Role]
    permissions: List[Permission]
    tenant_id: Optional[str] = None
    is_active: bool = True
    created_at: datetime = None
    last_login: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()
        if self.last_login is None:
            self.last_login = datetime.utcnow()
    
    def has_role(self, role: Union[Role, str]) -> bool:
        """检查用户是否拥有指定角色"""
        if isinstance(role, str):
            role = Role(role)
        return role in self.roles
    
    def has_permission(self, permission: Union[Permission, str]) -> bool:
        """检查用户是否拥有指定权限"""
        if isinstance(permission, str):
            permission = Permission(permission)
        return permission in self.permissions
    
    def has_any_role(self, roles: List[Union[Role, str]]) -> bool:
        """检查用户是否拥有任意一个指定角色"""
        return any(self.has_role(role) for role in roles)
    
    def has_any_permission(self, permissions: List[Union[Permission, str]]) -> bool:
        """检查用户是否拥有任意一个指定权限"""
        return any(self.has_permission(perm) for perm in permissions)


class JWTManager:
    """JWT令牌管理器"""
    
    def __init__(self, secret_key: str, algorithm: str = "HS256", 
                 access_token_expire_minutes: int = 30,
                 refresh_token_expire_days: int = 7):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.access_token_expire_minutes = access_token_expire_minutes
        self.refresh_token_expire_days = refresh_token_expire_days
        
        # 黑名单令牌集合
        self._blacklisted_tokens: Set[str] = set()
    
    def create_access_token(self, user_info: UserInfo, 
                           expires_delta: Optional[timedelta] = None) -> str:
        """创建访问令牌"""
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        
        to_encode = {
            "sub": user_info.user_id,
            "username": user_info.username,
            "email": user_info.email,
            "roles": [role.value for role in user_info.roles],
            "permissions": [perm.value for perm in user_info.permissions],
            "tenant_id": user_info.tenant_id,
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "access"
        }
        
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    def create_refresh_token(self, user_info: UserInfo) -> str:
        """创建刷新令牌"""
        expire = datetime.utcnow() + timedelta(days=self.refresh_token_expire_days)
        
        to_encode = {
            "sub": user_info.user_id,
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "refresh"
        }
        
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    def verify_token(self, token: str) -> Dict[str, Any]:
        """验证令牌"""
        try:
            if token in self._blacklisted_tokens:
                raise jwt.InvalidTokenError("Token is blacklisted")
            
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid token")
    
    def blacklist_token(self, token: str):
        """将令牌加入黑名单"""
        self._blacklisted_tokens.add(token)
    
    def refresh_access_token(self, refresh_token: str) -> str:
        """使用刷新令牌生成新的访问令牌"""
        payload = self.verify_token(refresh_token)
        
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid refresh token")
        
        # 这里应该从数据库获取最新用户信息
        # 简化处理，实际应用中需要完善
        user_id = payload["sub"]
        # user_info = get_user_by_id(user_id)
        # return self.create_access_token(user_info)
        raise NotImplementedError("需要集成用户数据库")


class APIKeyManager:
    """API密钥管理器"""
    
    def __init__(self):
        # 实际应用中应该从数据库加载
        self._api_keys: Dict[str, UserInfo] = {}
    
    def generate_api_key(self, user_info: UserInfo) -> str:
        """生成API密钥"""
        # 生成基于用户信息的唯一密钥
        data = f"{user_info.user_id}:{user_info.username}:{time.time()}"
        api_key = hashlib.sha256(data.encode()).hexdigest()
        
        self._api_keys[api_key] = user_info
        return api_key
    
    def verify_api_key(self, api_key: str) -> Optional[UserInfo]:
        """验证API密钥"""
        return self._api_keys.get(api_key)
    
    def revoke_api_key(self, api_key: str) -> bool:
        """撤销API密钥"""
        if api_key in self._api_keys:
            del self._api_keys[api_key]
            return True
        return False


class AuthMiddleware(BaseHTTPMiddleware):
    """认证中间件"""
    
    def __init__(self, app, jwt_manager: JWTManager, 
                 api_key_manager: APIKeyManager,
                 excluded_paths: Optional[List[str]] = None):
        super().__init__(app)
        self.jwt_manager = jwt_manager
        self.api_key_manager = api_key_manager
        self.excluded_paths = excluded_paths or ["/docs", "/redoc", "/openapi.json", "/health"]
        self.security = HTTPBearer()
        
        logger.info("认证中间件初始化完成")
    
    async def dispatch(self, request: Request, call_next: Callable):
        """请求分发处理"""
        # 检查是否为排除路径
        if self._is_excluded_path(request.url.path):
            response = await call_next(request)
            return response
        
        try:
            # 认证处理
            user_info = await self._authenticate(request)
            request.state.user = user_info
            
            logger.debug(f"用户认证成功: {user_info.username} ({user_info.user_id})")
            
            response = await call_next(request)
            return response
            
        except HTTPException as e:
            logger.warning(f"认证失败: {e.detail}")
            raise e
        except Exception as e:
            logger.error(f"认证中间件错误: {str(e)}")
            raise HTTPException(status_code=500, detail="Internal server error")
    
    def _is_excluded_path(self, path: str) -> bool:
        """检查是否为排除路径"""
        return any(path.startswith(excluded) for excluded in self.excluded_paths)
    
    async def _authenticate(self, request: Request) -> UserInfo:
        """执行认证"""
        # 尝试JWT认证
        authorization = request.headers.get("Authorization")
        if authorization:
            return await self._authenticate_jwt(authorization)
        
        # 尝试API Key认证
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return await self._authenticate_api_key(api_key)
        
        raise HTTPException(status_code=401, detail="Authentication required")
    
    async def _authenticate_jwt(self, authorization: str) -> UserInfo:
        """JWT认证"""
        try:
            scheme, token = authorization.split(" ")
            if scheme.lower() != "bearer":
                raise HTTPException(status_code=401, detail="Invalid authentication scheme")
            
            payload = self.jwt_manager.verify_token(token)
            
            user_info = UserInfo(
                user_id=payload["sub"],
                username=payload["username"],
                email=payload["email"],
                roles=[Role(role) for role in payload["roles"]],
                permissions=[Permission(perm) for perm in payload["permissions"]],
                tenant_id=payload.get("tenant_id")
            )
            
            return user_info
            
        except ValueError:
            raise HTTPException(status_code=401, detail="Invalid authorization header format")
    
    async def _authenticate_api_key(self, api_key: str) -> UserInfo:
        """API Key认证"""
        user_info = self.api_key_manager.verify_api_key(api_key)
        if not user_info:
            raise HTTPException(status_code=401, detail="Invalid API key")
        
        if not user_info.is_active:
            raise HTTPException(status_code=401, detail="User account is inactive")
        
        return user_info


# 权限验证装饰器
def require_roles(*roles: Union[Role, str]):
    """要求特定角色的装饰器"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            request = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break
            
            if not request:
                raise HTTPException(status_code=500, detail="Request not found")
            
            user: UserInfo = getattr(request.state, "user", None)
            if not user:
                raise HTTPException(status_code=401, detail="Authentication required")
            
            if not user.has_any_role(list(roles)):
                raise HTTPException(
                    status_code=403, 
                    detail=f"Required roles: {[r.value if isinstance(r, Role) else r for r in roles]}"
                )
            
            return await func(*args, **kwargs)
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # 同步函数版本
            request = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break
            
            if not request:
                raise HTTPException(status_code=500, detail="Request not found")
            
            user: UserInfo = getattr(request.state, "user", None)
            if not user:
                raise HTTPException(status_code=401, detail="Authentication required")
            
            if not user.has_any_role(list(roles)):
                raise HTTPException(
                    status_code=403,
                    detail=f"Required roles: {[r.value if isinstance(r, Role) else r for r in roles]}"
                )
            
            return func(*args, **kwargs)
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    
    return decorator


def require_permissions(*permissions: Union[Permission, str]):
    """要求特定权限的装饰器"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            request = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break
            
            if not request:
                raise HTTPException(status_code=500, detail="Request not found")
            
            user: UserInfo = getattr(request.state, "user", None)
            if not user:
                raise HTTPException(status_code=401, detail="Authentication required")
            
            if not user.has_any_permission(list(permissions)):
                raise HTTPException(
                    status_code=403,
                    detail=f"Required permissions: {[p.value if isinstance(p, Permission) else p for p in permissions]}"
                )
            
            return await func(*args, **kwargs)
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            request = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break
            
            if not request:
                raise HTTPException(status_code=500, detail="Request not found")
            
            user: UserInfo = getattr(request.state, "user", None)
            if not user:
                raise HTTPException(status_code=401, detail="Authentication required")
            
            if not user.has_any_permission(list(permissions)):
                raise HTTPException(
                    status_code=403,
                    detail=f"Required permissions: {[p.value if isinstance(p, Permission) else p for p in permissions]}"
                )
            
            return func(*args, **kwargs)
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    
    return decorator


# 便利函数
def get_current_user(request: Request) -> UserInfo:
    """获取当前用户信息"""
    user = getattr(request.state, "user", None)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user


def create_auth_middleware(secret_key: str, 
                          access_token_expire_minutes: int = 30,
                          refresh_token_expire_days: int = 7,
                          excluded_paths: Optional[List[str]] = None) -> AuthMiddleware:
    """创建认证中间件实例"""
    jwt_manager = JWTManager(
        secret_key=secret_key,
        access_token_expire_minutes=access_token_expire_minutes,
        refresh_token_expire_days=refresh_token_expire_days
    )
    
    api_key_manager = APIKeyManager()
    
    return AuthMiddleware(
        app=None,  # 将在添加到应用时设置
        jwt_manager=jwt_manager,
        api_key_manager=api_key_manager,
        excluded_paths=excluded_paths
    )


if __name__ == "__main__":
    # 测试代码
    import uvicorn
    from fastapi import FastAPI
    
    app = FastAPI()
    
    # 创建认证中间件
    auth_middleware = create_auth_middleware(
        secret_key="your-secret-key-here",
        access_token_expire_minutes=30,
        excluded_paths=["/docs", "/redoc", "/openapi.json", "/health", "/login"]
    )
    
    app.add_middleware(AuthMiddleware, **auth_middleware.__dict__)
    
    @app.get("/")
    @require_roles(Role.ADMIN, Role.TRADER)
    async def protected_endpoint(request: Request):
        user = get_current_user(request)
        return {"message": f"Hello {user.username}!", "user_id": user.user_id}
    
    @app.get("/health")
    async def health_check():
        return {"status": "healthy"}
    
    logger.info("认证中间件测试服务启动")
    uvicorn.run(app, host="0.0.0.0", port=8000)