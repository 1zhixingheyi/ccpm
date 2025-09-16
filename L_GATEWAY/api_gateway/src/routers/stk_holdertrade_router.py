#!/usr/bin/env python3
"""
股东增减持网关API实现
L2_GATEWAY_LAYER - API路由和控制
"""

from fastapi import APIRouter, Query, HTTPException, Depends
from pydantic import BaseModel, Field
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
from pathlib import Path
import sys

# 添加项目根目录
project_root = Path(__file__).parent.parent.parent.parent
sys.path.append(str(project_root))

from L_SERVICE.financial_data_service.services.stk_holdertrade_service import Stk_HoldertradeService
from L_GATEWAY.api_gateway.src.middleware.auth import verify_token
from L_GATEWAY.api_gateway.src.middleware.rate_limiter import rate_limit

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/stk-holdertrade", tags=["股东增减持"])

class Stk_HoldertradeQueryRequest(BaseModel):
    """" 股东增减持查询请求模型"""
    start_date: Optional[str] = Field(None, description="开始日期 (YYYYMMDD格式)")
    end_date: Optional[str] = Field(None, description="结束日期 (YYYYMMDD格式)")
    ts_code: Optional[str] = Field(None, description="TS股票代码")
    limit: int = Field(100, description="返回数据条数", ge=1, le=1000)

@router.get("/data",
           summary="获取股东增减持",
           description="获取股东增减持数据，支持日期范围和股票代码筛选")
async def get_stk_holdertrade_data(
    start_date: Optional[str] = Query(None, description="开始日期 (YYYYMMDD格式)"),
    end_date: Optional[str] = Query(None, description="结束日期 (YYYYMMDD格式)"),
    ts_code: Optional[str] = Query(None, description="TS股票代码"),
    limit: int = Query(100, description="返回数据条数", ge=1, le=1000),
    token: str = Depends(verify_token)
):
    """获取股东增减持数据接口"""
    try:
        service = Stk_HoldertradeService()
        
        result = await service.get_stk_holdertrade_data(
            start_date=start_date,
            end_date=end_date, 
            ts_code=ts_code,
            limit=limit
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
        logger.error(f"❌ 股东增减持API异常: {e}")
        raise HTTPException(status_code=500, detail=f"股东增减持服务异常")

@router.get("/latest",
           summary="获取最新股东增减持",
           description="获取最新的股东增减持数据")
async def get_latest_stk_holdertrade_data(
    limit: int = Query(100, description="返回数据条数", ge=1, le=500),
    token: str = Depends(verify_token)
):
    """获取最新股东增减持数据接口"""
    try:
        service = Stk_HoldertradeService()
        
        result = await service.get_latest_stk_holdertrade_data(limit=limit)
        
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
        logger.error(f"❌ 获取最新股东增减持API异常: {e}")
        raise HTTPException(status_code=500, detail=f"获取最新股东增减持服务异常")

@router.post("/query",
            summary="高级股东增减持查询",
            description="通过POST请求进行复杂股东增减持查询")
async def query_stk_holdertrade_data(
    request: Stk_HoldertradeQueryRequest,
    token: str = Depends(verify_token),
    _: str = Depends(rate_limit)
):
    """高级股东增减持查询接口"""
    try:
        service = Stk_HoldertradeService()
        
        result = await service.get_stk_holdertrade_data(
            start_date=request.start_date,
            end_date=request.end_date,
            ts_code=request.ts_code,
            limit=request.limit
        )
        
        if result['success']:
            return {
                "code": 200,
                "message": "success",
                "data": result['data'],
                "count": result['count'],
                "query_params": request.dict(),
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=400, detail=result['message'])
            
    except Exception as e:
        logger.error(f"❌ 高级股东增减持查询API异常: {e}")
        raise HTTPException(status_code=500, detail=f"高级股东增减持查询服务异常")

# 将路由添加到主API网关
def register_stk_holdertrade_routes(app):
    """注册股东增减持路由"""
    app.include_router(router)
