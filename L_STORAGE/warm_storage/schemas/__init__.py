#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (WARM存储层专用开发者)
Purpose: ClickHouse表结构定义统一导出
Dependencies: None
Status: Development

Description:
    ClickHouse数据库表结构SQL文件统一管理，包含市场数据表、
    交易数据表、分析数据表等的建表语句。

Change History:
- v1.0 (2025-08-28): 初始版本，表结构导出管理
"""

from L_STORAGE.warm_storage.schemas.analytics_data import ANALYTICS_DATA_SCHEMA

# 表结构SQL文件导出
from L_STORAGE.warm_storage.schemas.market_data import MARKET_DATA_SCHEMA
from L_STORAGE.warm_storage.schemas.trade_data import TRADE_DATA_SCHEMA

__all__ = [
    "MARKET_DATA_SCHEMA",
    "TRADE_DATA_SCHEMA",
    "ANALYTICS_DATA_SCHEMA",
]
