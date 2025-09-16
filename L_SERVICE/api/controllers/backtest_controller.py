"""
回测服务API控制器
====================================

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-Sonnet4 (P1级功能开发)
Purpose: 回测服务API端点控制器
Dependencies: fastapi、pydantic、typing
Status: Development
"""

from fastapi import APIRouter

backtest_router = APIRouter(
    prefix="/api/v1/backtest",
    tags=["回测服务"],
    responses={404: {"description": "Not found"}}
)

@backtest_router.get("/health")
async def health():
    """健康检查占位符"""
    return {"service": "backtest", "status": "healthy"}