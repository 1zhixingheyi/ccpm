#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: __init__.py
Author: Claude-03 (COOL Storage Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    COOL Storage测试套件统一导出模块。

    核心功能:
    - MySQL服务测试
    - 事务管理器测试
    - 性能基准测试
    - 集成测试支持

Architecture:
    基于pytest + pytest-asyncio的现代异步测试框架

Test Coverage:
    - 目标覆盖率: >90%
    - 单元测试: 核心功能覆盖
    - 集成测试: 数据库交互
    - 性能测试: 响应时间和吞吐量
"""

# 测试工具导出
from L_STORAGE.cool_storage.tests.test_mysql_service import MySQLServiceTestSuite
from L_STORAGE.cool_storage.tests.test_transaction import TransactionManagerTestSuite

__all__ = [
    "MySQLServiceTestSuite",
    "TransactionManagerTestSuite",
]
