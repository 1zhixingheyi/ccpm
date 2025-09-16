"""
服务层API模块初始化
====================================

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-Sonnet4 (P1级功能开发)
Purpose: 服务层API模块入口，提供统一的API接口
Dependencies: fastapi、pydantic、typing
Status: Development

Description:
    服务层API模块的统一入口，提供：
    1. API路由器注册和管理
    2. 服务层接口暴露
    3. 请求/响应模型定义
    4. API文档和验证

Change History:
- v1.0 (2025-08-30): 初始版本，实现API模块基础架构
"""

from L_SERVICE.api.controllers.risk_controller import risk_router
from L_SERVICE.api.controllers.market_data_controller import market_data_router
from L_SERVICE.api.controllers.portfolio_controller import portfolio_router
from L_SERVICE.api.controllers.strategy_controller import strategy_router
from L_SERVICE.api.controllers.trading_controller import trading_router
from L_SERVICE.api.controllers.backtest_controller import backtest_router
from L_SERVICE.api.controllers.notification_controller import notification_router

from L_SERVICE.api.models.api_models import (
    APIResponse,
    APIRequest,
    ErrorResponse,
    PaginationRequest,
    PaginationResponse
)

# 导出所有路由器
__all__ = [
    # 路由器
    "risk_router",
    "market_data_router", 
    "portfolio_router",
    "strategy_router",
    "trading_router",
    "backtest_router",
    "notification_router",
    
    # API模型
    "APIResponse",
    "APIRequest", 
    "ErrorResponse",
    "PaginationRequest",
    "PaginationResponse"
]

# API模块版本和状态
__version__ = "1.0.0"
__status__ = "Development"