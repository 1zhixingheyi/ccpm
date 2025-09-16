"""
认证服务数据库模块初始化

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-08 认证服务专家
Purpose: 认证服务数据库模块的初始化文件
"""

from L_GATEWAY.auth_service.src.database.connection import (
    init_auth_database,
    shutdown_auth_database,
    get_db_session,
    check_database_health,
    db_manager,
    db_health_monitor
)

__all__ = [
    "init_auth_database",
    "shutdown_auth_database", 
    "get_db_session",
    "check_database_health",
    "db_manager",
    "db_health_monitor"
]