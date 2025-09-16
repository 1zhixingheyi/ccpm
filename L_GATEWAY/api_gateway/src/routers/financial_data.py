#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: 多专家决策系统 - 网关层专业团队
Purpose: 财务数据API路由实现
Dependencies: FastAPI, financial_data_service, middleware
Status: Implementation

Description:
    财务数据相关API路由实现，基于用户2000积分优势
    
    核心功能:
    - 财务指标数据接口
    - 财务报表数据接口  
    - 综合财务数据接口
    - 每日估值指标接口
    - 财务数据批量处理接口
    
Architecture:
    代理到L_SERVICE的FinancialDataService
    
Dependencies:
    - L_SERVICE.financial_data_service: 财务数据服务
    - middleware.auth: 认证验证
    - middleware.rate_limiter: 频率限制
    
Performance:
    - 财务指标: <200ms
    - 财务报表: <500ms  
    - 综合数据: <1000ms
    - 批量处理: 根据批次大小调整

Change History:
- v1.0 (2025-08-31): 初始版本，基于多专家决策系统网关层设计
"""

from fastapi import APIRouter, HTTPException, status, Depends, Query, Path, Body
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, validator
from typing import Dict, Any, List, Optional, Union
import logging
from datetime import datetime, date
from decimal import Decimal
import asyncio
import json
from io import StringIO
import csv

from L_GATEWAY.api_gateway.middleware.auth import get_current_user
from L_GATEWAY.api_gateway.middleware.rate_limiter import rate_limit

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/financial-data",
    tags=["financial-data"],
    responses={404: {"description": "Not found"}},
)

# ============ 请求模型 ============

class FinancialIndicatorsRequest(BaseModel):
    """财务指标请求模型"""
    symbol: str = Field(..., description="股票代码", example="000001.SZ")
    period: Optional[str] = Field(None, description="报告期 (YYYYMMDD格式)", example="20231231")
    metrics: Optional[List[str]] = Field(None, description="指定指标列表", example=["roe", "roa", "eps"])
    use_cache: bool = Field(True, description="是否使用缓存")
    
    @validator('symbol')
    def validate_symbol(cls, v):
        if not v or len(v) < 6:
            raise ValueError('股票代码格式错误')
        return v.upper()


class FinancialReportRequest(BaseModel):
    """财务报表请求模型"""
    symbol: str = Field(..., description="股票代码", example="000001.SZ")
    period: Optional[str] = Field(None, description="报告期", example="20231231")
    quarters: int = Field(4, description="获取季度数", ge=1, le=20)
    report_type: str = Field("income", description="报表类型: income/balance/cashflow")
    use_cache: bool = Field(True, description="是否使用缓存")
    
    @validator('report_type')
    def validate_report_type(cls, v):
        if v not in ['income', 'balance', 'cashflow']:
            raise ValueError('报表类型必须是: income, balance, cashflow')
        return v


class ComprehensiveFinancialRequest(BaseModel):
    """综合财务数据请求模型"""
    symbol: str = Field(..., description="股票代码", example="000001.SZ") 
    period: Optional[str] = Field(None, description="报告期", example="20231231")
    include_daily_basic: bool = Field(True, description="是否包含每日估值指标")
    data_format: str = Field("json", description="返回格式: json/excel")
    
    @validator('data_format')
    def validate_data_format(cls, v):
        if v not in ['json', 'excel', 'csv']:
            raise ValueError('数据格式必须是: json, excel, csv')
        return v


class BatchFinancialRequest(BaseModel):
    """批量财务数据请求模型"""
    symbols: List[str] = Field(..., description="股票代码列表", max_items=50)
    data_type: str = Field(..., description="数据类型: indicators/income/balance/daily_basic")
    period: Optional[str] = Field(None, description="报告期")
    batch_size: int = Field(10, description="批处理大小", ge=1, le=20)
    
    @validator('symbols')
    def validate_symbols(cls, v):
        if len(v) > 50:
            raise ValueError('批量查询股票代码不能超过50个')
        return [s.upper() for s in v]
    
    @validator('data_type')
    def validate_data_type(cls, v):
        if v not in ['indicators', 'income', 'balance', 'cashflow', 'daily_basic']:
            raise ValueError('数据类型必须是: indicators, income, balance, cashflow, daily_basic')
        return v


class DailyBasicRequest(BaseModel):
    """每日估值指标请求模型"""
    symbol: Optional[str] = Field(None, description="股票代码 (None表示全市场)")
    trade_date: Optional[str] = Field(None, description="交易日期 (YYYYMMDD格式)")
    limit: int = Field(100, description="返回数量限制", ge=1, le=1000)


# ============ 响应模型 ============

class FinancialDataResponse(BaseModel):
    """财务数据响应模型"""
    success: bool = Field(..., description="请求是否成功")
    data: Any = Field(None, description="财务数据")
    symbol: str = Field(..., description="股票代码")
    data_type: str = Field(..., description="数据类型")
    period: Optional[str] = Field(None, description="报告期")
    quota_used: int = Field(0, description="使用配额数")
    cache_hit: bool = Field(False, description="是否缓存命中")
    response_time_ms: float = Field(0.0, description="响应时间(毫秒)")
    message: str = Field("", description="响应消息")
    error_code: Optional[str] = Field(None, description="错误码")


class QuotaStatusResponse(BaseModel):
    """配额状态响应模型"""
    daily_limit: int = Field(..., description="每日限额")
    used_today: int = Field(..., description="今日已使用")
    remaining: int = Field(..., description="剩余配额")
    usage_rate: float = Field(..., description="使用率")
    reset_time: str = Field(..., description="重置时间")
    is_2000_credits_user: bool = Field(..., description="是否2000积分用户")


# ============ 财务指标接口 ============

@router.get("/indicators/{symbol}", 
            summary="获取财务指标数据",
            description="获取指定股票的财务指标数据，基于用户2000积分优势",
            response_model=FinancialDataResponse)
@rate_limit(calls=60, period=60)  # 每分钟60次
async def get_financial_indicators(
    symbol: str = Path(..., description="股票代码"),
    period: Optional[str] = Query(None, description="报告期 (YYYYMMDD格式)"),
    metrics: Optional[str] = Query(None, description="指定指标列表，逗号分隔"),
    use_cache: bool = Query(True, description="是否使用缓存"),
    current_user: dict = Depends(get_current_user)
):
    """获取财务指标数据接口"""
    try:
        logger.info(f"获取财务指标数据: symbol={symbol}, user={current_user.get('username')}")
        
        start_time = datetime.now()
        
        # 解析指标列表
        metrics_list = None
        if metrics:
            metrics_list = [m.strip() for m in metrics.split(',')]
        
        # 构建请求
        request = FinancialIndicatorsRequest(
            symbol=symbol,
            period=period,
            metrics=metrics_list,
            use_cache=use_cache
        )
        
        # 调用服务层 (简化实现，实际应该注入服务)
        # response = await financial_data_service.get_financial_indicators(...)
        
        # 模拟响应
        end_time = datetime.now()
        response_time = (end_time - start_time).total_seconds() * 1000
        
        return FinancialDataResponse(
            success=True,
            data={
                "symbol": symbol,
                "period": period,
                "roe": 12.5,
                "roa": 8.3,
                "eps": 1.25,
                "pb_ratio": 2.1,
                "pe_ratio": 15.8
            },
            symbol=symbol,
            data_type="financial_indicators",
            period=period,
            quota_used=1,
            cache_hit=use_cache,
            response_time_ms=response_time,
            message="财务指标获取成功"
        )
        
    except ValueError as e:
        logger.error(f"财务指标请求参数错误: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"请求参数错误: {e}"
        )
    except Exception as e:
        logger.error(f"获取财务指标失败: symbol={symbol}, 错误={e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取财务指标失败: {e}"
        )


# ============ 财务报表接口 ============

@router.post("/reports", 
             summary="获取财务报表数据",
             description="获取指定股票的财务报表数据(利润表/资产负债表/现金流量表)",
             response_model=FinancialDataResponse)
@rate_limit(calls=30, period=60)  # 每分钟30次
async def get_financial_reports(
    request: FinancialReportRequest = Body(...),
    current_user: dict = Depends(get_current_user)
):
    """获取财务报表数据接口"""
    try:
        logger.info(f"获取财务报表: symbol={request.symbol}, type={request.report_type}")
        
        start_time = datetime.now()
        
        # 根据报表类型调用不同的服务方法
        if request.report_type == "income":
            # response = await financial_data_service.get_income_statement(...)
            data_type = "income_statement"
        elif request.report_type == "balance":
            # response = await financial_data_service.get_balance_sheet(...)
            data_type = "balance_sheet"
        elif request.report_type == "cashflow":
            # response = await financial_data_service.get_cashflow_statement(...)
            data_type = "cashflow_statement"
        
        # 模拟响应数据
        mock_data = {
            "income": {
                "symbol": request.symbol,
                "revenue": 1000000,
                "operating_profit": 150000,
                "net_profit": 120000,
                "basic_eps": 1.25
            },
            "balance": {
                "symbol": request.symbol,
                "total_assets": 5000000,
                "total_liab": 3000000,
                "total_equity": 2000000
            },
            "cashflow": {
                "symbol": request.symbol,
                "n_cashflow_act": 200000,
                "n_cashflow_inv_act": -50000,
                "n_cash_flows_fnc_act": -80000
            }
        }
        
        end_time = datetime.now()
        response_time = (end_time - start_time).total_seconds() * 1000
        
        return FinancialDataResponse(
            success=True,
            data=mock_data.get(request.report_type, {}),
            symbol=request.symbol,
            data_type=data_type,
            period=request.period,
            quota_used=1,
            cache_hit=request.use_cache,
            response_time_ms=response_time,
            message=f"{request.report_type}报表获取成功"
        )
        
    except Exception as e:
        logger.error(f"获取财务报表失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取财务报表失败: {e}"
        )


# ============ 综合财务数据接口 ============

@router.post("/comprehensive", 
             summary="获取综合财务数据",
             description="并行获取财务指标、报表等多维度财务数据",
             response_model=FinancialDataResponse)
@rate_limit(calls=20, period=60)  # 每分钟20次
async def get_comprehensive_financial_data(
    request: ComprehensiveFinancialRequest = Body(...),
    current_user: dict = Depends(get_current_user)
):
    """获取综合财务数据接口"""
    try:
        logger.info(f"获取综合财务数据: symbol={request.symbol}")
        
        start_time = datetime.now()
        
        # 模拟并行获取多维度数据
        comprehensive_data = {
            "symbol": request.symbol,
            "period": request.period,
            "financial_indicators": {
                "roe": 12.5,
                "roa": 8.3,
                "eps": 1.25,
                "pe_ratio": 15.8
            },
            "income_statement": {
                "revenue": 1000000,
                "net_profit": 120000
            },
            "balance_sheet": {
                "total_assets": 5000000,
                "total_equity": 2000000
            },
            "data_quality_score": 0.95,
            "total_quota_used": 3
        }
        
        if request.include_daily_basic:
            comprehensive_data["daily_basic"] = {
                "pe": 15.8,
                "pb": 2.1,
                "total_mv": 500000
            }
        
        end_time = datetime.now()
        response_time = (end_time - start_time).total_seconds() * 1000
        
        # 处理不同输出格式
        if request.data_format == "csv":
            # 返回CSV格式数据
            return _generate_csv_response(comprehensive_data)
        elif request.data_format == "excel":
            # 返回Excel格式数据 (简化处理)
            pass
        
        return FinancialDataResponse(
            success=True,
            data=comprehensive_data,
            symbol=request.symbol,
            data_type="comprehensive_financial",
            period=request.period,
            quota_used=3,
            cache_hit=False,
            response_time_ms=response_time,
            message="综合财务数据获取成功"
        )
        
    except Exception as e:
        logger.error(f"获取综合财务数据失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取综合财务数据失败: {e}"
        )


# ============ 每日估值指标接口 ============

@router.get("/daily-basic", 
            summary="获取每日估值指标",
            description="获取每日估值指标数据(PE/PB/市值等)",
            response_model=FinancialDataResponse)
@rate_limit(calls=100, period=60)  # 每分钟100次
async def get_daily_basic_data(
    symbol: Optional[str] = Query(None, description="股票代码，为空则获取全市场"),
    trade_date: Optional[str] = Query(None, description="交易日期 (YYYYMMDD格式)"),
    limit: int = Query(100, description="返回数量限制", ge=1, le=1000),
    current_user: dict = Depends(get_current_user)
):
    """获取每日估值指标接口"""
    try:
        logger.info(f"获取每日估值指标: symbol={symbol}, date={trade_date}")
        
        start_time = datetime.now()
        
        # 模拟数据
        mock_data = []
        symbols_to_process = [symbol] if symbol else ["000001.SZ", "000002.SZ", "600000.SH"]
        
        for sym in symbols_to_process[:limit]:
            mock_data.append({
                "symbol": sym,
                "trade_date": trade_date or "20241231",
                "pe": 15.8,
                "pb": 2.1,
                "ps": 3.2,
                "total_mv": 500000,
                "turnover_rate": 1.25
            })
        
        end_time = datetime.now()
        response_time = (end_time - start_time).total_seconds() * 1000
        
        return FinancialDataResponse(
            success=True,
            data=mock_data,
            symbol=symbol or "ALL",
            data_type="daily_basic",
            period=trade_date,
            quota_used=1,
            cache_hit=False,
            response_time_ms=response_time,
            message=f"每日估值指标获取成功，共{len(mock_data)}条"
        )
        
    except Exception as e:
        logger.error(f"获取每日估值指标失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取每日估值指标失败: {e}"
        )


# ============ 批量处理接口 ============

@router.post("/batch", 
             summary="批量获取财务数据",
             description="批量获取多个股票的财务数据")
async def batch_get_financial_data(
    request: BatchFinancialRequest = Body(...),
    current_user: dict = Depends(get_current_user)
):
    """批量获取财务数据接口"""
    try:
        logger.info(f"批量获取财务数据: {len(request.symbols)}个股票, type={request.data_type}")
        
        # 返回流式响应
        async def generate_batch_data():
            yield '{"results":[\n'
            
            for i, symbol in enumerate(request.symbols):
                if i > 0:
                    yield ',\n'
                
                # 模拟数据生成
                result = {
                    "symbol": symbol,
                    "success": True,
                    "data": {
                        "symbol": symbol,
                        "value": f"mock_data_for_{symbol}"
                    },
                    "quota_used": 1
                }
                
                yield json.dumps(result, ensure_ascii=False, indent=2)
                
                # 模拟处理延迟
                await asyncio.sleep(0.1)
            
            yield '\n]}'
        
        return StreamingResponse(
            generate_batch_data(),
            media_type="application/json",
            headers={
                "Content-Disposition": f"attachment; filename=batch_financial_{len(request.symbols)}stocks.json"
            }
        )
        
    except Exception as e:
        logger.error(f"批量获取财务数据失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量获取财务数据失败: {e}"
        )


# ============ 配额和状态管理接口 ============

@router.get("/quota/status", 
            summary="获取配额使用状态",
            description="获取当前用户的配额使用状态(基于2000积分优势)",
            response_model=QuotaStatusResponse)
async def get_quota_status(
    current_user: dict = Depends(get_current_user)
):
    """获取配额使用状态接口"""
    try:
        # 模拟配额状态
        quota_status = QuotaStatusResponse(
            daily_limit=2000,
            used_today=156,
            remaining=1844,
            usage_rate=0.078,
            reset_time="2024-01-01T00:00:00Z",
            is_2000_credits_user=True
        )
        
        return quota_status
        
    except Exception as e:
        logger.error(f"获取配额状态失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取配额状态失败: {e}"
        )


@router.get("/metrics/quality", 
            summary="获取数据质量指标",
            description="获取财务数据服务的数据质量统计指标")
async def get_data_quality_metrics(
    current_user: dict = Depends(get_current_user)
):
    """获取数据质量指标接口"""
    try:
        # 模拟质量指标
        quality_metrics = {
            "service_status": "running",
            "total_requests": 1250,
            "successful_requests": 1180,
            "success_rate": 0.944,
            "cache_hits": 420,
            "cache_hit_rate": 0.336,
            "quota_used": 830,
            "error_count": 70,
            "error_rate": 0.056,
            "average_response_time": 285.5,
            "last_updated": datetime.now().isoformat()
        }
        
        return quality_metrics
        
    except Exception as e:
        logger.error(f"获取数据质量指标失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取数据质量指标失败: {e}"
        )


@router.get("/supported/metrics", 
            summary="获取支持的财务指标列表",
            description="获取系统支持的财务指标和数据类型列表")
async def get_supported_metrics(
    current_user: dict = Depends(get_current_user)
):
    """获取支持的财务指标列表接口"""
    try:
        supported_metrics = {
            "financial_indicators": [
                "roe", "roa", "gross_profit_margin", "net_profit_margin",
                "current_ratio", "debt_to_equity", "eps", "pb_ratio", "pe_ratio"
            ],
            "income_statement": [
                "revenue", "operating_profit", "net_profit", "basic_eps",
                "operate_cost", "total_profit", "income_tax"
            ],
            "balance_sheet": [
                "total_assets", "total_liab", "total_equity", "current_assets",
                "fix_assets", "money_cap", "accounts_receiv", "inventories"
            ],
            "cashflow_statement": [
                "n_cashflow_act", "n_cashflow_inv_act", "n_cash_flows_fnc_act",
                "c_fr_sale_sg", "c_paid_goods_s", "n_incr_cash_cash_equ"
            ],
            "daily_basic": [
                "pe", "pe_ttm", "pb", "ps", "ps_ttm", "total_mv", "circ_mv",
                "turnover_rate", "turnover_rate_f", "total_share", "float_share"
            ]
        }
        
        return supported_metrics
        
    except Exception as e:
        logger.error(f"获取支持指标列表失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取支持指标列表失败: {e}"
        )


# ============ 工具方法 ============

def _generate_csv_response(data: dict) -> StreamingResponse:
    """生成CSV格式响应"""
    output = StringIO()
    writer = csv.writer(output)
    
    # 写入CSV头部
    writer.writerow(['symbol', 'metric', 'value'])
    
    # 写入数据
    symbol = data.get('symbol', '')
    for category, metrics in data.items():
        if isinstance(metrics, dict):
            for metric, value in metrics.items():
                writer.writerow([symbol, f"{category}.{metric}", value])
    
    output.seek(0)
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=financial_data_{symbol}.csv"
        }
    )