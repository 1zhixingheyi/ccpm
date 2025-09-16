#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: __init__.py
Author: Claude-03 (COOL Storage Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    COOL Storage数据模型统一导出模块。

    核心功能:
    - SQLAlchemy 2.0异步ORM模型
    - 业务数据模型定义
    - 模型基类和混入类

Architecture:
    基于SQLAlchemy 2.0现代ORM，支持异步操作和类型注解
"""

# 基础模型导出
from L_STORAGE.cool_storage.models.mysql_models import (
    AuditMixin,
    BaseModel,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDBehaviorMixin,
)

# 交易相关模型导出
from L_STORAGE.cool_storage.models.trade_models import (
    Account,
    Order,
    Portfolio,
    PortfolioPosition,
    Position,
    Trade,
    TradingSession,
)

# 用户相关模型导出 (暂时注释，等待实现)
# from L_STORAGE.cool_storage.models.user_models import (
#     User,
#     Role,
#     Permission,
#     UserRole,
#     UserSession,
#     AuditLog,
#     SystemSettings
# )

__all__ = [
    # 基础模型
    "BaseModel",
    "TimestampMixin",
    "SoftDeleteMixin",
    "UUIDBehaviorMixin",
    "AuditMixin",
    # 交易模型
    "Trade",
    "Order",
    "Position",
    "Account",
    "Portfolio",
    "PortfolioPosition",
    "TradingSession",
    # 用户模型 (暂时注释，等待实现)
    # "User", "Role", "Permission", "UserRole",
    # "UserSession", "AuditLog", "SystemSettings",
]
