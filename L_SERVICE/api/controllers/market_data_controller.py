"""
市场数据服务API控制器
====================================

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-Sonnet4 (P1级功能开发)
Purpose: 市场数据服务API端点控制器
Dependencies: fastapi、pydantic、typing
Status: Development

Description:
    提供市场数据服务的REST API接口：
    1. 股票行情查询API
    2. K线数据获取API
    3. 实时数据订阅API
    4. 市场数据健康检查API

Change History:
- v1.0 (2025-08-30): 初始版本，实现市场数据API控制器
"""

from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Any, Union
import logging

from fastapi import APIRouter, HTTPException, Depends, Query, Path
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ConfigDict

from L_SERVICE.api.models.api_models import (
    APIRequest,
    APIResponse,
    APIStatus,
    ErrorCode,
    PaginationRequest,
    PaginationResponse,
    create_success_response,
    create_error_response,
    create_pagination_response
)
from L_SERVICE.market_data_service.services.market_data_service import MarketDataService
from L_SERVICE.market_data_service.models.market_models import (
    StockQuote,
    KlineData,
    MarketDepth,
    TickData
)
from L_SERVICE.base.services.service_registry import ServiceRegistry


# 路由器实例
market_data_router = APIRouter(
    prefix="/api/v1/market-data",
    tags=["市场数据服务"],
    responses={404: {"description": "Not found"}}
)

logger = logging.getLogger(__name__)


# ============ 请求模型 ============

class StockQuoteRequest(APIRequest):
    """股票行情请求"""
    symbols: List[str] = Field(
        description="股票代码列表",
        example=["000001.SZ", "600000.SH"]
    )
    fields: Optional[List[str]] = Field(
        default=None,
        description="需要的字段列表",
        example=["symbol", "name", "price", "change"]
    )


class KlineRequest(APIRequest):
    """K线数据请求"""
    symbol: str = Field(description="股票代码", example="000001.SZ")
    period: str = Field(
        default="1d",
        description="K线周期",
        example="1d"
    )
    start_date: Optional[date] = Field(
        default=None,
        description="开始日期"
    )
    end_date: Optional[date] = Field(
        default=None,
        description="结束日期"
    )
    limit: Optional[int] = Field(
        default=None,
        ge=1,
        le=10000,
        description="返回条数限制"
    )
    adjust: Optional[str] = Field(
        default="qfq",
        description="复权类型",
        example="qfq"
    )


class RealtimeSubscriptionRequest(APIRequest):
    """实时数据订阅请求"""
    symbols: List[str] = Field(description="订阅股票代码列表")
    data_types: List[str] = Field(
        default=["quote", "tick"],
        description="订阅数据类型"
    )
    callback_url: Optional[str] = Field(
        default=None,
        description="回调URL"
    )


class MarketScanRequest(APIRequest):
    """市场扫描请求"""
    market: Optional[str] = Field(default=None, description="市场代码")
    industry: Optional[str] = Field(default=None, description="行业代码")
    min_price: Optional[float] = Field(default=None, ge=0, description="最低价格")
    max_price: Optional[float] = Field(default=None, ge=0, description="最高价格")
    min_volume: Optional[int] = Field(default=None, ge=0, description="最小成交量")
    sort_by: Optional[str] = Field(default="change_pct", description="排序字段")
    limit: Optional[int] = Field(default=50, ge=1, le=1000, description="返回数量")


# ============ 响应模型 ============

class StockQuoteResponse(BaseModel):
    """股票行情响应"""
    symbol: str = Field(description="股票代码")
    name: str = Field(description="股票名称")
    price: float = Field(description="当前价格")
    change: float = Field(description="涨跌额")
    change_pct: float = Field(description="涨跌幅")
    open: float = Field(description="开盘价")
    high: float = Field(description="最高价")
    low: float = Field(description="最低价")
    volume: int = Field(description="成交量")
    amount: float = Field(description="成交额")
    timestamp: datetime = Field(description="数据时间戳")


class KlineResponse(BaseModel):
    """K线数据响应"""
    symbol: str = Field(description="股票代码")
    period: str = Field(description="K线周期")
    timestamp: datetime = Field(description="时间戳")
    open: float = Field(description="开盘价")
    high: float = Field(description="最高价")
    low: float = Field(description="最低价")
    close: float = Field(description="收盘价")
    volume: int = Field(description="成交量")
    amount: Optional[float] = Field(default=None, description="成交额")


class MarketDataHealthResponse(BaseModel):
    """市场数据健康检查响应"""
    service_name: str = Field(description="服务名称")
    status: str = Field(description="服务状态")
    data_sources: Dict[str, str] = Field(description="数据源状态")
    cache_status: Dict[str, Any] = Field(description="缓存状态")
    subscription_count: int = Field(description="订阅数量")
    last_update: datetime = Field(description="最后更新时间")


class SubscriptionResponse(BaseModel):
    """订阅响应"""
    subscription_id: str = Field(description="订阅ID")
    symbols: List[str] = Field(description="订阅标的")
    data_types: List[str] = Field(description="数据类型")
    status: str = Field(description="订阅状态")
    created_at: datetime = Field(description="创建时间")


# ============ 依赖注入 ============

async def get_market_data_service() -> MarketDataService:
    """获取市场数据服务实例"""
    try:
        # 从服务注册中心获取服务
        service_registry = ServiceRegistry()
        market_service = await service_registry.get_service("market_data")
        
        if market_service is None:
            # 如果服务未注册，创建默认实例
            config = {
                "data_sources": ["akshare", "tushare"],
                "cache_enabled": True,
                "cache_ttl": 60,
                "realtime_enabled": True
            }
            market_service = MarketDataService(config)
            await market_service.initialize()
        
        return market_service
    except Exception as e:
        logger.error(f"获取市场数据服务失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"市场数据服务不可用: {e}"
        )


# ============ API端点 ============

@market_data_router.post("/quotes", response_model=APIResponse[List[StockQuoteResponse]])
async def get_stock_quotes(
    request: StockQuoteRequest,
    market_service: MarketDataService = Depends(get_market_data_service)
) -> APIResponse[List[StockQuoteResponse]]:
    """
    获取股票行情数据
    
    获取指定股票的实时行情信息，包括价格、涨跌幅、成交量等。
    
    Args:
        request: 股票行情请求参数
        
    Returns:
        APIResponse[List[StockQuoteResponse]]: 股票行情数据列表
    """
    start_time = datetime.now()
    
    try:
        logger.info(f"获取股票行情: {request.symbols}")
        
        # 调用市场数据服务获取行情
        quotes_data = []
        for symbol in request.symbols:
            try:
                quote = await market_service.get_realtime_quote(symbol)
                
                quote_response = StockQuoteResponse(
                    symbol=quote.symbol,
                    name=quote.name,
                    price=float(quote.price),
                    change=float(quote.change),
                    change_pct=float(quote.change_pct),
                    open=float(quote.open),
                    high=float(quote.high),
                    low=float(quote.low),
                    volume=quote.volume,
                    amount=float(quote.amount),
                    timestamp=quote.timestamp
                )
                quotes_data.append(quote_response)
                
            except Exception as e:
                logger.warning(f"获取股票 {symbol} 行情失败: {e}")
                continue
        
        processing_time = (datetime.now() - start_time).total_seconds() * 1000
        
        return create_success_response(
            data=quotes_data,
            message=f"成功获取 {len(quotes_data)} 只股票行情",
            request_id=request.request_id,
            processing_time_ms=processing_time
        )
        
    except Exception as e:
        logger.error(f"获取股票行情失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取股票行情失败: {str(e)}"
        )


@market_data_router.post("/kline", response_model=APIResponse[List[KlineResponse]])
async def get_kline_data(
    request: KlineRequest,
    market_service: MarketDataService = Depends(get_market_data_service)
) -> APIResponse[List[KlineResponse]]:
    """
    获取K线数据
    
    获取指定股票的历史K线数据，支持不同周期和复权方式。
    
    Args:
        request: K线数据请求参数
        
    Returns:
        APIResponse[List[KlineResponse]]: K线数据列表
    """
    start_time = datetime.now()
    
    try:
        logger.info(f"获取K线数据: {request.symbol}, 周期: {request.period}")
        
        # 调用市场数据服务获取K线数据
        kline_data = await market_service.get_kline_data(
            symbol=request.symbol,
            period=request.period,
            start_date=request.start_date,
            end_date=request.end_date,
            limit=request.limit,
            adjust=request.adjust
        )
        
        # 转换为响应格式
        kline_responses = []
        for kline in kline_data:
            kline_response = KlineResponse(
                symbol=kline.symbol,
                period=kline.period,
                timestamp=kline.timestamp,
                open=float(kline.open),
                high=float(kline.high),
                low=float(kline.low),
                close=float(kline.close),
                volume=kline.volume,
                amount=float(kline.amount) if kline.amount else None
            )
            kline_responses.append(kline_response)
        
        processing_time = (datetime.now() - start_time).total_seconds() * 1000
        
        return create_success_response(
            data=kline_responses,
            message=f"成功获取 {len(kline_responses)} 条K线数据",
            request_id=request.request_id,
            processing_time_ms=processing_time
        )
        
    except Exception as e:
        logger.error(f"获取K线数据失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取K线数据失败: {str(e)}"
        )


@market_data_router.post("/subscribe", response_model=APIResponse[SubscriptionResponse])
async def subscribe_realtime_data(
    request: RealtimeSubscriptionRequest,
    market_service: MarketDataService = Depends(get_market_data_service)
) -> APIResponse[SubscriptionResponse]:
    """
    订阅实时数据
    
    创建实时数据订阅，支持行情、tick等数据类型的实时推送。
    
    Args:
        request: 实时数据订阅请求
        
    Returns:
        APIResponse[SubscriptionResponse]: 订阅结果
    """
    start_time = datetime.now()
    
    try:
        logger.info(f"创建实时数据订阅: {request.symbols}")
        
        # 调用市场数据服务创建订阅
        subscription_id = await market_service.subscribe_realtime_data(
            symbols=request.symbols,
            data_types=request.data_types,
            callback_url=request.callback_url
        )
        
        subscription_response = SubscriptionResponse(
            subscription_id=subscription_id,
            symbols=request.symbols,
            data_types=request.data_types,
            status="active",
            created_at=datetime.now()
        )
        
        processing_time = (datetime.now() - start_time).total_seconds() * 1000
        
        return create_success_response(
            data=subscription_response,
            message="实时数据订阅创建成功",
            request_id=request.request_id,
            processing_time_ms=processing_time
        )
        
    except Exception as e:
        logger.error(f"创建实时数据订阅失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"创建实时数据订阅失败: {str(e)}"
        )


@market_data_router.get("/scan", response_model=APIResponse[List[StockQuoteResponse]])
async def scan_market(
    market: Optional[str] = Query(default=None, description="市场代码"),
    industry: Optional[str] = Query(default=None, description="行业代码"),
    min_price: Optional[float] = Query(default=None, ge=0, description="最低价格"),
    max_price: Optional[float] = Query(default=None, ge=0, description="最高价格"),
    min_volume: Optional[int] = Query(default=None, ge=0, description="最小成交量"),
    sort_by: str = Query(default="change_pct", description="排序字段"),
    limit: int = Query(default=50, ge=1, le=1000, description="返回数量"),
    market_service: MarketDataService = Depends(get_market_data_service)
) -> APIResponse[List[StockQuoteResponse]]:
    """
    市场扫描
    
    根据指定条件扫描市场，返回符合条件的股票列表。
    
    Args:
        market: 市场代码
        industry: 行业代码
        min_price: 最低价格
        max_price: 最高价格
        min_volume: 最小成交量
        sort_by: 排序字段
        limit: 返回数量
        
    Returns:
        APIResponse[List[StockQuoteResponse]]: 扫描结果
    """
    start_time = datetime.now()
    
    try:
        logger.info(f"市场扫描: 市场={market}, 行业={industry}")
        
        # 构造扫描条件
        scan_filters = {
            "market": market,
            "industry": industry,
            "min_price": min_price,
            "max_price": max_price,
            "min_volume": min_volume
        }
        
        # 调用市场数据服务进行扫描
        scan_results = await market_service.scan_market(
            filters={k: v for k, v in scan_filters.items() if v is not None},
            sort_by=sort_by,
            limit=limit
        )
        
        # 转换为响应格式
        stock_responses = []
        for stock in scan_results:
            stock_response = StockQuoteResponse(
                symbol=stock.symbol,
                name=stock.name,
                price=float(stock.price),
                change=float(stock.change),
                change_pct=float(stock.change_pct),
                open=float(stock.open),
                high=float(stock.high),
                low=float(stock.low),
                volume=stock.volume,
                amount=float(stock.amount),
                timestamp=stock.timestamp
            )
            stock_responses.append(stock_response)
        
        processing_time = (datetime.now() - start_time).total_seconds() * 1000
        
        return create_success_response(
            data=stock_responses,
            message=f"市场扫描完成，找到 {len(stock_responses)} 只股票",
            processing_time_ms=processing_time
        )
        
    except Exception as e:
        logger.error(f"市场扫描失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"市场扫描失败: {str(e)}"
        )


@market_data_router.get("/health", response_model=APIResponse[MarketDataHealthResponse])
async def check_market_data_health(
    market_service: MarketDataService = Depends(get_market_data_service)
) -> APIResponse[MarketDataHealthResponse]:
    """
    市场数据服务健康检查
    
    检查市场数据服务各组件的运行状态。
    
    Returns:
        APIResponse[MarketDataHealthResponse]: 健康检查结果
    """
    try:
        # 获取市场数据服务健康状态
        health_status = await market_service.health_check()
        
        health_data = MarketDataHealthResponse(
            service_name="market_data_service",
            status=health_status.get("status", "unknown"),
            data_sources=health_status.get("data_sources", {}),
            cache_status=health_status.get("cache_status", {}),
            subscription_count=health_status.get("subscription_count", 0),
            last_update=datetime.fromisoformat(
                health_status.get("last_update", datetime.now().isoformat())
            )
        )
        
        return create_success_response(
            data=health_data,
            message="市场数据服务运行正常"
        )
        
    except Exception as e:
        logger.error(f"市场数据服务健康检查失败: {e}")
        health_data = MarketDataHealthResponse(
            service_name="market_data_service",
            status="unhealthy",
            data_sources={"error": str(e)},
            cache_status={"error": "无法检查缓存"},
            subscription_count=0,
            last_update=datetime.now()
        )
        
        return APIResponse[MarketDataHealthResponse](
            status=APIStatus.ERROR,
            message=f"市场数据服务异常: {str(e)}",
            data=health_data
        )


@market_data_router.delete("/subscribe/{subscription_id}")
async def unsubscribe_realtime_data(
    subscription_id: str = Path(description="订阅ID"),
    market_service: MarketDataService = Depends(get_market_data_service)
) -> APIResponse[Dict[str, str]]:
    """
    取消实时数据订阅
    
    Args:
        subscription_id: 订阅ID
        
    Returns:
        APIResponse[Dict[str, str]]: 取消订阅结果
    """
    try:
        await market_service.unsubscribe_realtime_data(subscription_id)
        
        return create_success_response(
            data={"subscription_id": subscription_id, "status": "cancelled"},
            message="实时数据订阅已取消"
        )
        
    except Exception as e:
        logger.error(f"取消订阅失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"取消订阅失败: {str(e)}"
        )