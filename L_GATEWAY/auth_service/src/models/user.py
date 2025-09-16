"""
用户数据模型 - 量化交易系统认证相关模型

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-08 认证服务专家
Purpose: 用户、角色、权限等认证相关的数据模型定义
Dependencies: SQLAlchemy, Pydantic, UUID
Status: Production Ready

Description:
    量化交易系统认证服务的数据模型定义，包含用户、角色、权限、
    会话等核心数据结构。支持量化交易特色的用户类型和权限管理。

核心模型:
- User: 用户基础信息
- Role: 角色定义
- Permission: 权限定义
- UserRole: 用户角色关联
- RolePermission: 角色权限关联
- UserSession: 用户会话
- LoginAttempt: 登录尝试记录
"""

from sqlalchemy import Column, String, Boolean, Integer, DateTime, Text, Float, ForeignKey, Index
from sqlalchemy.dialects.mysql import CHAR
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime, timezone
import uuid
from typing import Optional, List

# 数据库基础类
Base = declarative_base()

def generate_uuid() -> str:
    """生成UUID字符串"""
    return str(uuid.uuid4())

class User(Base):
    """用户模型 - 量化交易系统用户信息"""
    
    __tablename__ = "auth_users"
    
    # 基础字段
    id = Column(CHAR(36), primary_key=True, default=generate_uuid, comment="用户ID")
    username = Column(String(50), unique=True, nullable=False, index=True, comment="用户名")
    email = Column(String(100), unique=True, nullable=False, index=True, comment="邮箱")
    password_hash = Column(String(255), nullable=False, comment="密码哈希")
    
    # 个人信息
    real_name = Column(String(50), nullable=False, comment="真实姓名")
    phone = Column(String(20), nullable=True, unique=True, comment="手机号码")
    avatar_url = Column(String(255), nullable=True, comment="头像URL")
    
    # 用户类型和状态
    user_type = Column(String(20), nullable=False, default="trader", comment="用户类型")
    is_active = Column(Boolean, default=True, nullable=False, comment="账户是否激活")
    is_verified = Column(Boolean, default=False, nullable=False, comment="是否已验证")
    is_locked = Column(Boolean, default=False, nullable=False, comment="账户是否锁定")
    
    # 安全相关
    mfa_enabled = Column(Boolean, default=False, nullable=False, comment="是否启用多因子认证")
    mfa_secret = Column(String(32), nullable=True, comment="MFA密钥")
    force_password_change = Column(Boolean, default=False, nullable=False, comment="是否强制修改密码")
    password_changed_at = Column(DateTime(timezone=True), nullable=True, comment="密码修改时间")
    last_login_at = Column(DateTime(timezone=True), nullable=True, comment="最后登录时间")
    last_login_ip = Column(String(45), nullable=True, comment="最后登录IP")
    
    # 量化交易特色字段
    trading_enabled = Column(Boolean, default=False, nullable=False, comment="是否允许交易")
    risk_level = Column(Integer, default=1, nullable=False, comment="风险级别")
    max_position_size = Column(Float, default=0.0, nullable=False, comment="最大持仓金额")
    allowed_instruments = Column(Text, nullable=True, comment="允许交易的品种(JSON)")
    trading_start_time = Column(String(5), default="09:00", comment="交易开始时间")
    trading_end_time = Column(String(5), default="15:30", comment="交易结束时间")
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), default=func.now(), nullable=False, comment="创建时间")
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False, comment="更新时间")
    deleted_at = Column(DateTime(timezone=True), nullable=True, comment="删除时间")
    
    # 创建信息
    created_by = Column(CHAR(36), nullable=True, comment="创建者ID")
    created_ip = Column(String(45), nullable=True, comment="创建时IP")
    
    # 关联关系
    user_roles = relationship("UserRole", back_populates="user", cascade="all, delete-orphan")
    user_sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")
    login_attempts = relationship("LoginAttempt", back_populates="user", cascade="all, delete-orphan")
    
    # 索引定义
    __table_args__ = (
        Index('idx_user_email', 'email'),
        Index('idx_user_username', 'username'),
        Index('idx_user_type', 'user_type'),
        Index('idx_user_active', 'is_active'),
        Index('idx_user_created', 'created_at'),
        {'comment': '用户基础信息表'}
    )
    
    def __repr__(self):
        return f"<User(id={self.id}, username={self.username}, user_type={self.user_type})>"

class Role(Base):
    """角色模型 - RBAC角色定义"""
    
    __tablename__ = "auth_roles"
    
    id = Column(CHAR(36), primary_key=True, default=generate_uuid, comment="角色ID")
    name = Column(String(50), unique=True, nullable=False, index=True, comment="角色名称")
    description = Column(String(255), nullable=True, comment="角色描述")
    level = Column(Integer, nullable=False, default=1, comment="角色级别")
    
    # 状态字段
    is_active = Column(Boolean, default=True, nullable=False, comment="是否激活")
    is_system = Column(Boolean, default=False, nullable=False, comment="是否系统角色")
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), default=func.now(), nullable=False, comment="创建时间")
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False, comment="更新时间")
    
    # 关联关系
    user_roles = relationship("UserRole", back_populates="role", cascade="all, delete-orphan")
    role_permissions = relationship("RolePermission", back_populates="role", cascade="all, delete-orphan")
    
    # 索引定义
    __table_args__ = (
        Index('idx_role_name', 'name'),
        Index('idx_role_level', 'level'),
        Index('idx_role_active', 'is_active'),
        {'comment': '角色定义表'}
    )
    
    def __repr__(self):
        return f"<Role(id={self.id}, name={self.name}, level={self.level})>"

class Permission(Base):
    """权限模型 - RBAC权限定义"""
    
    __tablename__ = "auth_permissions"
    
    id = Column(CHAR(36), primary_key=True, default=generate_uuid, comment="权限ID")
    name = Column(String(100), unique=True, nullable=False, index=True, comment="权限名称")
    description = Column(String(255), nullable=True, comment="权限描述")
    category = Column(String(50), nullable=True, comment="权限分类")
    
    # 状态字段
    is_active = Column(Boolean, default=True, nullable=False, comment="是否激活")
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), default=func.now(), nullable=False, comment="创建时间")
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False, comment="更新时间")
    
    # 关联关系
    role_permissions = relationship("RolePermission", back_populates="permission", cascade="all, delete-orphan")
    
    # 索引定义
    __table_args__ = (
        Index('idx_permission_name', 'name'),
        Index('idx_permission_category', 'category'),
        Index('idx_permission_active', 'is_active'),
        {'comment': '权限定义表'}
    )
    
    def __repr__(self):
        return f"<Permission(id={self.id}, name={self.name}, category={self.category})>"

class UserRole(Base):
    """用户角色关联模型"""
    
    __tablename__ = "auth_user_roles"
    
    id = Column(CHAR(36), primary_key=True, default=generate_uuid, comment="关联ID")
    user_id = Column(CHAR(36), ForeignKey('auth_users.id', ondelete='CASCADE'), nullable=False, comment="用户ID")
    role_id = Column(CHAR(36), ForeignKey('auth_roles.id', ondelete='CASCADE'), nullable=False, comment="角色ID")
    
    # 分配信息
    assigned_at = Column(DateTime(timezone=True), default=func.now(), nullable=False, comment="分配时间")
    assigned_by = Column(CHAR(36), nullable=True, comment="分配者ID")
    expires_at = Column(DateTime(timezone=True), nullable=True, comment="过期时间")
    
    # 关联关系
    user = relationship("User", back_populates="user_roles")
    role = relationship("Role", back_populates="user_roles")
    
    # 索引定义
    __table_args__ = (
        Index('idx_user_role_user', 'user_id'),
        Index('idx_user_role_role', 'role_id'),
        Index('idx_user_role_unique', 'user_id', 'role_id', unique=True),
        {'comment': '用户角色关联表'}
    )
    
    def __repr__(self):
        return f"<UserRole(user_id={self.user_id}, role_id={self.role_id})>"

class RolePermission(Base):
    """角色权限关联模型"""
    
    __tablename__ = "auth_role_permissions"
    
    id = Column(CHAR(36), primary_key=True, default=generate_uuid, comment="关联ID")
    role_id = Column(CHAR(36), ForeignKey('auth_roles.id', ondelete='CASCADE'), nullable=False, comment="角色ID")
    permission_id = Column(CHAR(36), ForeignKey('auth_permissions.id', ondelete='CASCADE'), nullable=False, comment="权限ID")
    
    # 分配信息
    assigned_at = Column(DateTime(timezone=True), default=func.now(), nullable=False, comment="分配时间")
    
    # 关联关系
    role = relationship("Role", back_populates="role_permissions")
    permission = relationship("Permission", back_populates="role_permissions")
    
    # 索引定义
    __table_args__ = (
        Index('idx_role_permission_role', 'role_id'),
        Index('idx_role_permission_permission', 'permission_id'),
        Index('idx_role_permission_unique', 'role_id', 'permission_id', unique=True),
        {'comment': '角色权限关联表'}
    )
    
    def __repr__(self):
        return f"<RolePermission(role_id={self.role_id}, permission_id={self.permission_id})>"

class UserSession(Base):
    """用户会话模型"""
    
    __tablename__ = "auth_user_sessions"
    
    id = Column(CHAR(36), primary_key=True, default=generate_uuid, comment="会话ID")
    user_id = Column(CHAR(36), ForeignKey('auth_users.id', ondelete='CASCADE'), nullable=False, comment="用户ID")
    session_token = Column(String(255), unique=True, nullable=False, comment="会话令牌")
    device_id = Column(String(64), nullable=True, comment="设备ID")
    device_type = Column(String(20), nullable=True, comment="设备类型")
    
    # 会话信息
    ip_address = Column(String(45), nullable=True, comment="IP地址")
    user_agent = Column(Text, nullable=True, comment="用户代理")
    location = Column(String(100), nullable=True, comment="登录地点")
    
    # 状态字段
    is_active = Column(Boolean, default=True, nullable=False, comment="会话是否活跃")
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), default=func.now(), nullable=False, comment="创建时间")
    last_activity_at = Column(DateTime(timezone=True), default=func.now(), nullable=False, comment="最后活动时间")
    expires_at = Column(DateTime(timezone=True), nullable=False, comment="过期时间")
    
    # 关联关系
    user = relationship("User", back_populates="user_sessions")
    
    # 索引定义
    __table_args__ = (
        Index('idx_session_user', 'user_id'),
        Index('idx_session_token', 'session_token'),
        Index('idx_session_device', 'device_id'),
        Index('idx_session_active', 'is_active'),
        Index('idx_session_expires', 'expires_at'),
        {'comment': '用户会话表'}
    )
    
    def __repr__(self):
        return f"<UserSession(id={self.id}, user_id={self.user_id}, device_id={self.device_id})>"

class LoginAttempt(Base):
    """登录尝试记录模型"""
    
    __tablename__ = "auth_login_attempts"
    
    id = Column(CHAR(36), primary_key=True, default=generate_uuid, comment="记录ID")
    user_id = Column(CHAR(36), ForeignKey('auth_users.id', ondelete='CASCADE'), nullable=True, comment="用户ID")
    username = Column(String(50), nullable=False, comment="尝试登录的用户名")
    
    # 登录信息
    ip_address = Column(String(45), nullable=False, comment="IP地址")
    user_agent = Column(Text, nullable=True, comment="用户代理")
    device_id = Column(String(64), nullable=True, comment="设备ID")
    
    # 结果信息
    success = Column(Boolean, nullable=False, comment="登录是否成功")
    failure_reason = Column(String(100), nullable=True, comment="失败原因")
    
    # 时间戳
    attempted_at = Column(DateTime(timezone=True), default=func.now(), nullable=False, comment="尝试时间")
    
    # 关联关系
    user = relationship("User", back_populates="login_attempts")
    
    # 索引定义
    __table_args__ = (
        Index('idx_login_attempt_user', 'user_id'),
        Index('idx_login_attempt_username', 'username'),
        Index('idx_login_attempt_ip', 'ip_address'),
        Index('idx_login_attempt_time', 'attempted_at'),
        Index('idx_login_attempt_success', 'success'),
        {'comment': '登录尝试记录表'}
    )
    
    def __repr__(self):
        return f"<LoginAttempt(username={self.username}, success={self.success}, attempted_at={self.attempted_at})>"

class OAuthClient(Base):
    """OAuth客户端模型"""
    
    __tablename__ = "auth_oauth_clients"
    
    id = Column(CHAR(36), primary_key=True, default=generate_uuid, comment="客户端ID")
    client_id = Column(String(100), unique=True, nullable=False, index=True, comment="客户端标识")
    client_secret = Column(String(255), nullable=False, comment="客户端密钥")
    client_name = Column(String(100), nullable=False, comment="客户端名称")
    
    # OAuth配置
    grant_types = Column(String(255), nullable=False, default="authorization_code", comment="授权类型")
    redirect_uris = Column(Text, nullable=True, comment="重定向URI列表")
    scope = Column(String(255), nullable=True, comment="权限范围")
    
    # 状态字段
    is_active = Column(Boolean, default=True, nullable=False, comment="是否激活")
    is_confidential = Column(Boolean, default=True, nullable=False, comment="是否保密客户端")
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), default=func.now(), nullable=False, comment="创建时间")
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False, comment="更新时间")
    
    # 索引定义
    __table_args__ = (
        Index('idx_oauth_client_id', 'client_id'),
        Index('idx_oauth_client_active', 'is_active'),
        {'comment': 'OAuth客户端表'}
    )
    
    def __repr__(self):
        return f"<OAuthClient(client_id={self.client_id}, client_name={self.client_name})>"

class OAuthToken(Base):
    """OAuth令牌模型"""
    
    __tablename__ = "auth_oauth_tokens"
    
    id = Column(CHAR(36), primary_key=True, default=generate_uuid, comment="令牌ID")
    user_id = Column(CHAR(36), ForeignKey('auth_users.id', ondelete='CASCADE'), nullable=False, comment="用户ID")
    client_id = Column(CHAR(36), ForeignKey('auth_oauth_clients.id', ondelete='CASCADE'), nullable=False, comment="客户端ID")
    
    # 令牌信息
    access_token = Column(String(255), unique=True, nullable=False, comment="访问令牌")
    refresh_token = Column(String(255), unique=True, nullable=True, comment="刷新令牌")
    token_type = Column(String(20), default="Bearer", nullable=False, comment="令牌类型")
    scope = Column(String(255), nullable=True, comment="权限范围")
    
    # 状态字段
    is_revoked = Column(Boolean, default=False, nullable=False, comment="是否已撤销")
    
    # 时间戳
    issued_at = Column(DateTime(timezone=True), default=func.now(), nullable=False, comment="签发时间")
    expires_at = Column(DateTime(timezone=True), nullable=False, comment="过期时间")
    
    # 索引定义
    __table_args__ = (
        Index('idx_oauth_token_user', 'user_id'),
        Index('idx_oauth_token_client', 'client_id'),
        Index('idx_oauth_token_access', 'access_token'),
        Index('idx_oauth_token_refresh', 'refresh_token'),
        Index('idx_oauth_token_expires', 'expires_at'),
        {'comment': 'OAuth令牌表'}
    )
    
    def __repr__(self):
        return f"<OAuthToken(user_id={self.user_id}, client_id={self.client_id})>"

# 🎯 用户模型特性总结:
# ✅ 完整的用户管理模型 - 用户基础信息/安全配置/状态管理
# ✅ 量化交易特色字段 - 交易权限/风险级别/持仓限额/交易时间
# ✅ 完整的RBAC模型 - 用户/角色/权限三层架构/多对多关联
# ✅ 会话和安全审计 - 用户会话/登录尝试/设备管理/IP追踪
# ✅ OAuth2支持 - 客户端管理/令牌管理/授权流程
# ✅ 数据库优化设计 - 索引优化/外键约束/级联删除/时间戳管理
# ✅ 企业级数据模型 - UUID主键/软删除/审计字段/关联关系