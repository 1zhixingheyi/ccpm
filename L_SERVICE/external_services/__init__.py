#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
外部服务集成模块
================

用于集成外部服务的客户端和接口。

包含服务:
- MetaGPT量化交易系统客户端
- 其他外部量化服务接口

Author: lianghuakaifa_v2 team
Created: 2025-09-02
Version: 1.0.0
"""

from L_SERVICE.external_services.metagpt_client import (
    MetaGPTClient,
    StrategyRequest, 
    StrategyResponse,
    get_metagpt_client,
    quick_develop_strategy
)

__all__ = [
    'MetaGPTClient',
    'StrategyRequest', 
    'StrategyResponse',
    'get_metagpt_client',
    'quick_develop_strategy'
]