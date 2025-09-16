#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: __init__.py
Author: Claude-03 (COOL Storage Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    COOL Storage接口定义模块，提供统一的接口标准。

    核心功能:
    - IStorageService统一存储接口实现
    - CRUD接口和查询接口定义
    - 事务接口和迁移接口

Architecture:
    遵循MODULE_REFACTOR_GUIDE统一接口规范
"""

# 接口导出
# ICRUDService和AsyncCRUDMixin已迁移至统一接口
from L_STORAGE.cool_storage.interfaces.query_interface import (
    IQueryBuilder,
    IQueryExecutor,
)

__all__ = [
    "IQueryBuilder",
    "IQueryExecutor",
]
