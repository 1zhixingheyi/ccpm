#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (WARM存储层专用开发者)
Purpose: WARM存储层接口统一导出
Dependencies: abc, typing
Status: Development

Description:
    ClickHouse分析接口定义集合，包含分析接口、批处理接口等，
    为WARM存储层提供标准化的接口规范。

Change History:
- v1.0 (2025-08-28): 初始版本，接口导出管理
"""

# 分析接口
from L_STORAGE.warm_storage.interfaces.analytics_interface import IAnalyticsService
from L_STORAGE.warm_storage.interfaces.batch_interface import IBatchProcessor

__all__ = [
    "IAnalyticsService",
    "IBatchProcessor",
]
