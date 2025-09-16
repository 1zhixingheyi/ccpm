#!/usr/bin/env python3
"""
期货主力合约网关API实现
L2_GATEWAY_LAYER - API路由和控制
"""

from fastapi import APIRouter, Query, HTTPException, Depends
from pydantic import BaseModel, Field
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging

from L_SERVICE.financial_data_service.services.fut_basic_service import Fut_BasicService
from L_GATEWAY.api_gateway.src.middleware.auth import verify_token
from L_GATEWAY.api_gateway.src.middleware.rate_limiter import rate_limit

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/fut-basic", tags=["期货主力合约"])

class Fut_BasicQueryRequest(BaseModel):
    """"期货主力合约查询请求模型"""
    start_date: Optional[str] = Field(None, description="开始日期")
    end_date: Optional[str] = Field(None, description="结束日期")
    ts_code: Optional[str] = Field(None, description="证券代码")
    limit: int = Field(100, description="返回数据条数", ge=1, le=1000)

@router.get("/data", summary="获取期货主力合约")
async def get_fut_basic_data(
    start_date: Optional[str] = Query(None, description="开始日期"),
    end_date: Optional[str] = Query(None, description="结束日期"),
    ts_code: Optional[str] = Query(None, description="证券代码"),
    limit: int = Query(100, ge=1, le=1000),
    token: str = Depends(verify_token)
):
    try:
        service = Fut_BasicService()
        result = await service.get_fut_basic_data(
            start_date=start_date, end_date=end_date, ts_code=ts_code, limit=limit
        )
        
        if result['success']:
            return {
                "code": 200,
                "message": "success",
                "data": result['data'],
                "count": result['count'],
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=400, detail=result['message'])
    except Exception as e:
        logger.error(f"❌ 期货主力合约API异常: {e}")
        raise HTTPException(status_code=500, detail=f"期货主力合约服务异常")

@router.get("/analytics", summary="期货主力合约分析")
async def get_fut_basic_analytics(
    limit: int = Query(200, ge=1, le=1000),
    token: str = Depends(verify_token),
    _: str = Depends(rate_limit)
):
    try:
        service = Fut_BasicService()
        result = await service.get_analytics_fut_basic_data(limit=limit)
        
        if result['success']:
            return {
                "code": 200,
                "message": "success",
                "data": result['data'],
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=400, detail=result['message'])
    except Exception as e:
        logger.error(f"❌ 期货主力合约分析API异常: {e}")
        raise HTTPException(status_code=500, detail=f"期货主力合约分析服务异常")

def register_fut_basic_routes(app):
    """注册期货主力合约路由"""
    app.include_router(router)
