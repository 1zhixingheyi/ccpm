#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: __init__.py
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    API路由统一导出模块
    
    核心功能:
    - 认证路由 (登录、注册、令牌管理)
    - 交易路由 (下单、撤单、查询)
    - 市场数据路由 (实时行情、历史数据)
    - 策略路由 (策略管理、回测)
    - 组合路由 (组合管理、绩效分析)
    - 风险管理路由 (VaR计算、压力测试、风险监控)
    - AI交易路由 (智能信号、ML预测、策略优化)
"""

from L_GATEWAY.api_gateway.src.routers.auth import router as auth_router
from L_GATEWAY.api_gateway.src.routers.trading import router as trading_router
from L_GATEWAY.api_gateway.src.routers.market_data import router as market_data_router
from L_GATEWAY.api_gateway.src.routers.strategy import router as strategy_router
from L_GATEWAY.api_gateway.src.routers.portfolio import router as portfolio_router
from L_GATEWAY.api_gateway.src.routers.financial_data import router as financial_data_router
from L_GATEWAY.api_gateway.src.routers.akshare_data import router as akshare_data_router
from L_GATEWAY.api_gateway.src.routers.tushare_professional import router as tushare_professional_router
from L_GATEWAY.api_gateway.src.routers.risk_management import router as risk_management_router
from L_GATEWAY.api_gateway.src.routers.ai_trading import router as ai_trading_router

__all__ = [
    "auth_router",
    "trading_router", 
    "market_data_router",
    "strategy_router",
    "portfolio_router",
    "financial_data_router",
    "akshare_data_router",
    "tushare_professional_router",
    "risk_management_router",
    "ai_trading_router"
]