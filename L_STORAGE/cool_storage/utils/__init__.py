#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: __init__.py
Author: Claude-03 (COOL Storage Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    COOL Storage工具函数统一导出模块。

    核心功能:
    - MySQL连接池管理
    - 查询构建器工具
    - 批量操作工具
    - 性能优化工具

Architecture:
    提供MySQL操作的高性能工具函数集合
"""

# 工具函数导出
from L_STORAGE.cool_storage.utils.mysql_utils import (
    BulkOperations,
    IndexOptimizer,
    MySQLConnectionPool,
    PerformanceAnalyzer,
    QueryBuilder,
)
from L_STORAGE.cool_storage.utils.query_builder import (
    DeleteBuilder,
    InsertBuilder,
    JoinBuilder,
    SelectBuilder,
    UpdateBuilder,
)

__all__ = [
    # 连接和性能工具
    "MySQLConnectionPool",
    "QueryBuilder",
    "IndexOptimizer",
    "BulkOperations",
    "PerformanceAnalyzer",
    # 查询构建器
    "SelectBuilder",
    "InsertBuilder",
    "UpdateBuilder",
    "DeleteBuilder",
    "JoinBuilder",
]
