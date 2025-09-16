#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: __init__.py
Author: Claude-03 (COOL Storage Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    COOL Storage服务层统一导出模块。

    核心功能:
    - MySQL异步服务实现
    - 事务管理服务
    - 数据迁移服务

Architecture:
    基于IStorageService统一接口，提供企业级MySQL服务
"""

from L_STORAGE.cool_storage.services.migration_service import DatabaseMigrationService

# 核心服务导出
from L_STORAGE.cool_storage.services.mysql_service import MySQLService
from L_STORAGE.cool_storage.services.transaction_manager import AsyncTransactionManager

__all__ = [
    "MySQLService",
    "AsyncTransactionManager",
    "DatabaseMigrationService",
]
