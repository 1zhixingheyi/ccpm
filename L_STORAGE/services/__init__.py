#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
存储层服务模块
======================

文件用途：
    存储层通用服务模块的初始化文件，提供数据库启动管理和存储服务统一接口

主要组件：
    - database_startup_manager: 数据库和QMT服务自启动管理器
    - storage_health_checker: 存储层健康检查服务
    - storage_connection_manager: 存储连接统一管理

版本: v1.0
创建日期: 2025-08-30
"""

from L_STORAGE.services.database_startup_manager import DatabaseStartupManager

__all__ = [
    "DatabaseStartupManager",
]
