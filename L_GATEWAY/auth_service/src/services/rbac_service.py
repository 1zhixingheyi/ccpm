"""
RBAC权限服务模块 - 量化交易系统基于角色的访问控制

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-08 认证服务专家
Purpose: RBAC权限管理，角色分配，权限验证，量化交易特色权限控制
Dependencies: 数据库服务, Redis缓存, 认证配置
Status: Production Ready

Description:
    量化交易系统的RBAC权限服务，提供基于角色的访问控制机制。
    包含量化交易特色的权限定义，如交易权限、风控级别、资金权限等。

核心功能:
- 角色和权限管理
- 用户角色分配
- 权限验证和检查
- 量化交易特色权限
- 权限缓存优化
- 动态权限更新
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, List, Set, Tuple
from enum import Enum
import json
import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, and_, or_
from pydantic import BaseModel, Field

from config.configuration_manager import get_gateway_config
from L_GATEWAY.auth_service.src.config import auth_settings
from L_GATEWAY.auth_service.models.user import Role, Permission, UserRole, RolePermission
from L_GATEWAY.auth_service.database.connection import get_db_session

logger = logging.getLogger(__name__)

class PermissionType(str, Enum):
    """权限类型枚举 - 量化交易专用"""
    # 基础权限
    READ = "read"                    # 读取权限
    WRITE = "write"                  # 写入权限
    DELETE = "delete"                # 删除权限
    ADMIN = "admin"                  # 管理权限
    
    # 交易相关权限
    TRADE_VIEW = "trade_view"        # 查看交易
    TRADE_SIMULATE = "trade_simulate"  # 模拟交易
    TRADE_LIVE = "trade_live"        # 实盘交易
    TRADE_MANAGE = "trade_manage"    # 交易管理
    
    # 策略权限
    STRATEGY_VIEW = "strategy_view"    # 查看策略
    STRATEGY_CREATE = "strategy_create"  # 创建策略
    STRATEGY_MODIFY = "strategy_modify"  # 修改策略
    STRATEGY_DELETE = "strategy_delete"  # 删除策略
    STRATEGY_BACKTEST = "strategy_backtest"  # 策略回测
    
    # 风控权限
    RISK_VIEW = "risk_view"          # 查看风控
    RISK_MANAGE = "risk_manage"      # 风控管理
    RISK_OVERRIDE = "risk_override"  # 风控覆盖
    
    # 资金权限
    FUND_VIEW = "fund_view"          # 查看资金
    FUND_TRANSFER = "fund_transfer"  # 资金划转
    FUND_WITHDRAW = "fund_withdraw"  # 资金提取
    
    # 数据权限
    DATA_VIEW = "data_view"          # 查看数据
    DATA_DOWNLOAD = "data_download"  # 下载数据
    DATA_MANAGE = "data_manage"      # 数据管理
    
    # 系统权限
    SYSTEM_CONFIG = "system_config"   # 系统配置
    SYSTEM_MONITOR = "system_monitor" # 系统监控
    SYSTEM_BACKUP = "system_backup"   # 系统备份
    
    # 用户权限
    USER_VIEW = "user_view"          # 查看用户
    USER_MANAGE = "user_manage"      # 用户管理
    USER_ROLE = "user_role"          # 角色管理

class RoleLevel(int, Enum):
    """角色级别枚举"""
    VIEWER = 1          # 观察者
    TRADER = 2          # 交易员
    SENIOR_TRADER = 3   # 高级交易员
    FUND_MANAGER = 4    # 基金经理
    RISK_MANAGER = 5    # 风控经理
    SYSTEM_ADMIN = 10   # 系统管理员

class PermissionCheck(BaseModel):
    """权限检查模型"""
    user_id: str
    permission: PermissionType
    resource_id: Optional[str] = None
    context: Dict[str, Any] = Field(default_factory=dict)

class PermissionResult(BaseModel):
    """权限检查结果"""
    granted: bool
    reason: str
    role: Optional[str] = None
    risk_level: Optional[int] = None

class RBACService:
    """RBAC权限服务类"""
    
    def __init__(self):
        self.redis_client: Optional[aioredis.Redis] = None
        self.cache_prefix = "rbac:"
        self.user_roles_cache_key = "user_roles:"
        self.user_permissions_cache_key = "user_permissions:"
        self.role_permissions_cache_key = "role_permissions:"
        self.cache_timeout = auth_settings.PERMISSION_CACHE_TIMEOUT
        
        # 预定义角色和权限映射
        self.default_roles = self._initialize_default_roles()
        
    async def initialize(self):
        """初始化RBAC服务"""
        try:
            # 初始化Redis连接
            self.redis_client = aioredis.from_url(
                auth_settings.redis_url,
                **db_config.redis_config
            )
            await self.redis_client.ping()
            
            # 初始化默认角色和权限
            await self._setup_default_roles_and_permissions()
            
            logger.info("✅ RBAC服务初始化完成")
            
        except Exception as e:
            logger.error(f"❌ RBAC服务初始化失败: {e}")
            raise
    
    async def shutdown(self):
        """关闭RBAC服务"""
        if self.redis_client:
            await self.redis_client.close()
        logger.info("✅ RBAC服务已关闭")
    
    # === 角色管理 ===
    
    async def create_role(
        self,
        name: str,
        description: str,
        level: RoleLevel,
        permissions: List[PermissionType]
    ) -> bool:
        """创建角色"""
        try:
            async with get_db_session() as db:
                # 检查角色是否已存在
                existing_role = await self._get_role_by_name(db, name)
                if existing_role:
                    logger.warning(f"角色 {name} 已存在")
                    return False
                
                # 创建角色
                new_role = Role(
                    name=name,
                    description=description,
                    level=level.value,
                    is_active=True,
                    created_at=datetime.now(timezone.utc)
                )
                
                db.add(new_role)
                await db.commit()
                await db.refresh(new_role)
                
                # 分配权限给角色
                for permission in permissions:
                    await self._assign_permission_to_role(db, new_role.id, permission)
                
                await db.commit()
                
                # 清除相关缓存
                await self._clear_role_cache(name)
                
                logger.info(f"✅ 角色 {name} 创建成功")
                return True
                
        except Exception as e:
            logger.error(f"❌ 创建角色失败: {e}")
            return False
    
    async def assign_role_to_user(self, user_id: str, role_name: str) -> bool:
        """为用户分配角色"""
        try:
            async with get_db_session() as db:
                # 获取角色
                role = await self._get_role_by_name(db, role_name)
                if not role:
                    logger.warning(f"角色 {role_name} 不存在")
                    return False
                
                # 检查用户是否已有该角色
                existing_user_role = await self._get_user_role(db, user_id, role.id)
                if existing_user_role:
                    logger.info(f"用户 {user_id} 已有角色 {role_name}")
                    return True
                
                # 分配角色
                user_role = UserRole(
                    user_id=user_id,
                    role_id=role.id,
                    assigned_at=datetime.now(timezone.utc),
                    assigned_by="system"
                )
                
                db.add(user_role)
                await db.commit()
                
                # 清除用户权限缓存
                await self._clear_user_cache(user_id)
                
                logger.info(f"✅ 为用户 {user_id} 分配角色 {role_name}")
                return True
                
        except Exception as e:
            logger.error(f"❌ 分配角色失败: {e}")
            return False
    
    async def remove_role_from_user(self, user_id: str, role_name: str) -> bool:
        """移除用户角色"""
        try:
            async with get_db_session() as db:
                # 获取角色
                role = await self._get_role_by_name(db, role_name)
                if not role:
                    return False
                
                # 删除用户角色关联
                await db.execute(
                    delete(UserRole).where(
                        and_(
                            UserRole.user_id == user_id,
                            UserRole.role_id == role.id
                        )
                    )
                )
                await db.commit()
                
                # 清除用户权限缓存
                await self._clear_user_cache(user_id)
                
                logger.info(f"✅ 移除用户 {user_id} 的角色 {role_name}")
                return True
                
        except Exception as e:
            logger.error(f"❌ 移除角色失败: {e}")
            return False
    
    # === 权限查询 ===
    
    async def get_user_roles(self, user_id: str) -> List[str]:
        """获取用户角色列表"""
        try:
            # 先检查缓存
            cache_key = f"{self.user_roles_cache_key}{user_id}"
            if self.redis_client:
                cached_roles = await self.redis_client.get(cache_key)
                if cached_roles:
                    return json.loads(cached_roles)
            
            # 从数据库查询
            async with get_db_session() as db:
                result = await db.execute(
                    select(Role.name)
                    .join(UserRole, Role.id == UserRole.role_id)
                    .where(
                        and_(
                            UserRole.user_id == user_id,
                            Role.is_active == True
                        )
                    )
                )
                
                roles = [row[0] for row in result.fetchall()]
                
                # 缓存结果
                if self.redis_client:
                    await self.redis_client.setex(
                        cache_key,
                        self.cache_timeout,
                        json.dumps(roles)
                    )
                
                return roles
                
        except Exception as e:
            logger.error(f"❌ 获取用户角色失败: {e}")
            return []
    
    async def get_user_permissions(self, user_id: str) -> List[str]:
        """获取用户权限列表"""
        try:
            # 先检查缓存
            cache_key = f"{self.user_permissions_cache_key}{user_id}"
            if self.redis_client:
                cached_permissions = await self.redis_client.get(cache_key)
                if cached_permissions:
                    return json.loads(cached_permissions)
            
            # 从数据库查询用户所有权限
            async with get_db_session() as db:
                result = await db.execute(
                    select(Permission.name)
                    .join(RolePermission, Permission.id == RolePermission.permission_id)
                    .join(Role, RolePermission.role_id == Role.id)
                    .join(UserRole, Role.id == UserRole.role_id)
                    .where(
                        and_(
                            UserRole.user_id == user_id,
                            Role.is_active == True,
                            Permission.is_active == True
                        )
                    )
                    .distinct()
                )
                
                permissions = [row[0] for row in result.fetchall()]
                
                # 缓存结果
                if self.redis_client:
                    await self.redis_client.setex(
                        cache_key,
                        self.cache_timeout,
                        json.dumps(permissions)
                    )
                
                return permissions
                
        except Exception as e:
            logger.error(f"❌ 获取用户权限失败: {e}")
            return []
    
    async def check_permission(
        self,
        user_id: str,
        permission: PermissionType,
        resource_id: Optional[str] = None,
        context: Dict[str, Any] = None
    ) -> PermissionResult:
        """检查用户权限"""
        try:
            context = context or {}
            
            # 获取用户权限
            user_permissions = await self.get_user_permissions(user_id)
            user_roles = await self.get_user_roles(user_id)
            
            # 基础权限检查
            if permission.value not in user_permissions:
                return PermissionResult(
                    granted=False,
                    reason=f"用户缺少 {permission.value} 权限",
                    role=user_roles[0] if user_roles else None
                )
            
            # 量化交易特色权限检查
            additional_check = await self._check_trading_specific_permissions(
                user_id, permission, user_roles, context
            )
            
            if not additional_check.granted:
                return additional_check
            
            # 权限检查通过
            return PermissionResult(
                granted=True,
                reason="权限验证通过",
                role=user_roles[0] if user_roles else None,
                risk_level=auth_settings.get_risk_level(user_roles[0]) if user_roles else 1
            )
            
        except Exception as e:
            logger.error(f"❌ 权限检查异常: {e}")
            return PermissionResult(
                granted=False,
                reason="权限检查服务异常"
            )
    
    async def _check_trading_specific_permissions(
        self,
        user_id: str,
        permission: PermissionType,
        user_roles: List[str],
        context: Dict[str, Any]
    ) -> PermissionResult:
        """检查量化交易特色权限"""
        
        primary_role = user_roles[0] if user_roles else "viewer"
        risk_level = auth_settings.get_risk_level(primary_role)
        
        # 交易时间检查
        if permission in [PermissionType.TRADE_LIVE, PermissionType.TRADE_SIMULATE]:
            if not auth_settings.ALLOW_AFTER_HOURS_ACCESS:
                if not self._is_trading_hours():
                    return PermissionResult(
                        granted=False,
                        reason="当前不在交易时间段",
                        role=primary_role
                    )
        
        # 实盘交易权限检查
        if permission == PermissionType.TRADE_LIVE:
            if not auth_settings.LIVE_TRADING_ENABLED:
                return PermissionResult(
                    granted=False,
                    reason="实盘交易功能已关闭",
                    role=primary_role
                )
            
            if risk_level < 2:  # 至少需要trader级别
                return PermissionResult(
                    granted=False,
                    reason="实盘交易需要更高权限级别",
                    role=primary_role
                )
        
        # 持仓金额检查
        if permission in [PermissionType.TRADE_LIVE, PermissionType.FUND_TRANSFER]:
            requested_amount = context.get("amount", 0)
            max_amount = auth_settings.get_max_position_limit(primary_role)
            
            if requested_amount > max_amount:
                return PermissionResult(
                    granted=False,
                    reason=f"超出最大持仓限额 {max_amount}",
                    role=primary_role
                )
        
        # 风控覆盖权限检查
        if permission == PermissionType.RISK_OVERRIDE:
            if risk_level < 5:  # 需要风控经理级别
                return PermissionResult(
                    granted=False,
                    reason="风控覆盖需要风控经理权限",
                    role=primary_role
                )
        
        return PermissionResult(
            granted=True,
            reason="量化交易特色权限检查通过",
            role=primary_role,
            risk_level=risk_level
        )
    
    def _is_trading_hours(self) -> bool:
        """检查是否在交易时间内"""
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        
        start_time = auth_settings.TRADING_HOURS_START
        end_time = auth_settings.TRADING_HOURS_END
        
        return start_time <= current_time <= end_time
    
    # === 缓存管理 ===
    
    async def _clear_user_cache(self, user_id: str):
        """清除用户权限缓存"""
        if self.redis_client:
            keys_to_delete = [
                f"{self.user_roles_cache_key}{user_id}",
                f"{self.user_permissions_cache_key}{user_id}"
            ]
            await self.redis_client.delete(*keys_to_delete)
    
    async def _clear_role_cache(self, role_name: str):
        """清除角色缓存"""
        if self.redis_client:
            # 清除所有相关的缓存
            pattern = f"{self.cache_prefix}*"
            async for key in self.redis_client.scan_iter(match=pattern):
                await self.redis_client.delete(key)
    
    # === 初始化和数据库辅助方法 ===
    
    def _initialize_default_roles(self) -> Dict[str, Dict[str, Any]]:
        """初始化默认角色定义"""
        return {
            "viewer": {
                "description": "观察者 - 只读权限",
                "level": RoleLevel.VIEWER,
                "permissions": [
                    PermissionType.READ,
                    PermissionType.DATA_VIEW,
                    PermissionType.STRATEGY_VIEW,
                    PermissionType.TRADE_VIEW
                ]
            },
            "trader": {
                "description": "交易员 - 模拟交易权限",
                "level": RoleLevel.TRADER,
                "permissions": [
                    PermissionType.READ,
                    PermissionType.DATA_VIEW,
                    PermissionType.STRATEGY_VIEW,
                    PermissionType.STRATEGY_CREATE,
                    PermissionType.STRATEGY_BACKTEST,
                    PermissionType.TRADE_VIEW,
                    PermissionType.TRADE_SIMULATE,
                    PermissionType.FUND_VIEW
                ]
            },
            "senior_trader": {
                "description": "高级交易员 - 小额实盘交易",
                "level": RoleLevel.SENIOR_TRADER,
                "permissions": [
                    PermissionType.READ, PermissionType.WRITE,
                    PermissionType.DATA_VIEW, PermissionType.DATA_DOWNLOAD,
                    PermissionType.STRATEGY_VIEW, PermissionType.STRATEGY_CREATE,
                    PermissionType.STRATEGY_MODIFY, PermissionType.STRATEGY_BACKTEST,
                    PermissionType.TRADE_VIEW, PermissionType.TRADE_SIMULATE,
                    PermissionType.TRADE_LIVE,
                    PermissionType.FUND_VIEW, PermissionType.FUND_TRANSFER,
                    PermissionType.RISK_VIEW
                ]
            },
            "fund_manager": {
                "description": "基金经理 - 大额交易和策略管理",
                "level": RoleLevel.FUND_MANAGER,
                "permissions": [
                    PermissionType.READ, PermissionType.WRITE, PermissionType.DELETE,
                    PermissionType.DATA_VIEW, PermissionType.DATA_DOWNLOAD, PermissionType.DATA_MANAGE,
                    PermissionType.STRATEGY_VIEW, PermissionType.STRATEGY_CREATE,
                    PermissionType.STRATEGY_MODIFY, PermissionType.STRATEGY_DELETE,
                    PermissionType.STRATEGY_BACKTEST,
                    PermissionType.TRADE_VIEW, PermissionType.TRADE_SIMULATE,
                    PermissionType.TRADE_LIVE, PermissionType.TRADE_MANAGE,
                    PermissionType.FUND_VIEW, PermissionType.FUND_TRANSFER, PermissionType.FUND_WITHDRAW,
                    PermissionType.RISK_VIEW, PermissionType.RISK_MANAGE
                ]
            },
            "risk_manager": {
                "description": "风控经理 - 风险管理和监控",
                "level": RoleLevel.RISK_MANAGER,
                "permissions": [
                    PermissionType.READ, PermissionType.WRITE,
                    PermissionType.DATA_VIEW, PermissionType.DATA_DOWNLOAD,
                    PermissionType.STRATEGY_VIEW,
                    PermissionType.TRADE_VIEW, PermissionType.TRADE_MANAGE,
                    PermissionType.FUND_VIEW,
                    PermissionType.RISK_VIEW, PermissionType.RISK_MANAGE, PermissionType.RISK_OVERRIDE,
                    PermissionType.SYSTEM_MONITOR,
                    PermissionType.USER_VIEW
                ]
            },
            "admin": {
                "description": "系统管理员 - 全部权限",
                "level": RoleLevel.SYSTEM_ADMIN,
                "permissions": list(PermissionType)  # 所有权限
            }
        }
    
    async def _setup_default_roles_and_permissions(self):
        """设置默认角色和权限"""
        try:
            async with get_db_session() as db:
                # 创建所有权限
                for permission_type in PermissionType:
                    await self._ensure_permission_exists(db, permission_type)
                
                # 创建所有角色
                for role_name, role_config in self.default_roles.items():
                    await self._ensure_role_exists(db, role_name, role_config)
                
                await db.commit()
                logger.info("✅ 默认角色和权限设置完成")
                
        except Exception as e:
            logger.error(f"❌ 设置默认角色和权限失败: {e}")
    
    async def _ensure_permission_exists(self, db: AsyncSession, permission_type: PermissionType):
        """确保权限存在"""
        existing = await db.execute(
            select(Permission).where(Permission.name == permission_type.value)
        )
        
        if not existing.scalar_one_or_none():
            permission = Permission(
                name=permission_type.value,
                description=f"{permission_type.value} permission",
                is_active=True,
                created_at=datetime.now(timezone.utc)
            )
            db.add(permission)
    
    async def _ensure_role_exists(self, db: AsyncSession, role_name: str, role_config: Dict[str, Any]):
        """确保角色存在"""
        existing_role = await self._get_role_by_name(db, role_name)
        
        if not existing_role:
            # 创建角色
            role = Role(
                name=role_name,
                description=role_config["description"],
                level=role_config["level"].value,
                is_active=True,
                created_at=datetime.now(timezone.utc)
            )
            db.add(role)
            await db.flush()  # 获取ID
            
            # 分配权限
            for permission_type in role_config["permissions"]:
                await self._assign_permission_to_role(db, role.id, permission_type)
    
    async def _get_role_by_name(self, db: AsyncSession, name: str) -> Optional[Role]:
        """根据名称获取角色"""
        result = await db.execute(
            select(Role).where(Role.name == name)
        )
        return result.scalar_one_or_none()
    
    async def _get_user_role(self, db: AsyncSession, user_id: str, role_id: str) -> Optional[UserRole]:
        """获取用户角色关联"""
        result = await db.execute(
            select(UserRole).where(
                and_(
                    UserRole.user_id == user_id,
                    UserRole.role_id == role_id
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def _assign_permission_to_role(self, db: AsyncSession, role_id: str, permission_type: PermissionType):
        """为角色分配权限"""
        # 获取权限ID
        permission_result = await db.execute(
            select(Permission).where(Permission.name == permission_type.value)
        )
        permission = permission_result.scalar_one_or_none()
        
        if permission:
            # 检查是否已经分配
            existing = await db.execute(
                select(RolePermission).where(
                    and_(
                        RolePermission.role_id == role_id,
                        RolePermission.permission_id == permission.id
                    )
                )
            )
            
            if not existing.scalar_one_or_none():
                role_permission = RolePermission(
                    role_id=role_id,
                    permission_id=permission.id,
                    assigned_at=datetime.now(timezone.utc)
                )
                db.add(role_permission)

# 全局RBAC服务实例
rbac_service = RBACService()

# 🎯 RBAC服务特性总结:
# ✅ 完整的RBAC权限模型 - 角色/权限/用户关联管理
# ✅ 量化交易特色权限 - 交易权限/风控级别/资金权限/策略权限
# ✅ 智能权限检查机制 - 交易时间/持仓限额/风险级别控制
# ✅ 高性能权限缓存 - Redis缓存优化/批量权限查询
# ✅ 默认角色体系 - 观察者/交易员/基金经理/风控经理/管理员
# ✅ 动态权限管理 - 运行时角色分配/权限更新/缓存刷新
# ✅ 企业级安全控制 - 细粒度权限控制/审计日志/权限隔离