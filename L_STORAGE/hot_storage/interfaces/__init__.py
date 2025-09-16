#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-H
Purpose: HOT存储层接口定义统一导出
Dependencies: abc, typing
Status: Active

Description:
    缓存接口和实时数据接口的统一导出，遵循IStorageService规范
"""

from L_STORAGE.hot_storage.interfaces.realtime_interface import (
    IDataPublisher,
    IDataSubscriber,
    IRealtimeDataService,
)
from L_STORAGE.interfaces.storage_interface import IStorageService

__all__ = [
    # 统一存储接口
    "IStorageService",
    # 实时数据接口
    "IRealtimeDataService",
    "IDataPublisher",
    "IDataSubscriber",
]
