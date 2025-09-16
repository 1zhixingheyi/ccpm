#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强数据接口路由
L_GATEWAY层 - 增强41个接口的API路由实现

Author: 量化交易系统开发团队
Date: 2025-09-02
Version: 1.0
Purpose: 提供41个数据接口的REST API路由
"""

from fastapi import APIRouter, HTTPException, Depends, Query, Path, Body
from fastapi.responses import JSONResponse
from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field
from datetime import datetime, date
import logging

# 导入服务层
from L_SERVICE.trading_service.enhanced_trading_service import EnhancedTradingService

logger = logging.getLogger(__name__)

# 创建路由器
enhanced_router = APIRouter(
    prefix="/api/v1/enhanced",
    tags=["增强数据接口"],
    responses={404: {"description": "接口未找到"}}
)

# Pydantic模型定义
class TradingOrderRequest(BaseModel):
    """交易下单请求模型"""
    account_id: str = Field(..., description="账户ID")
    stock_code: str = Field(..., description="股票代码，如000001.SZ")
    order_type: str = Field(..., description="订单类型：buy/sell")
    volume: int = Field(..., gt=0, description="交易数量")
    price: float = Field(0.0, ge=0, description="交易价格，0表示市价")
    order_mode: str = Field("limit", description="下单模式：limit/market")

class CancelOrderRequest(BaseModel):
    """撤单请求模型"""
    account_id: str = Field(..., description="账户ID")
    order_id: str = Field(..., description="订单ID")

class StandardResponse(BaseModel):
    """标准响应模型"""
    success: bool = Field(..., description="是否成功")
    message: str = Field("", description="响应消息")
    data: Optional[Any] = Field(None, description="响应数据")
    timestamp: datetime = Field(default_factory=datetime.now)

# 依赖注入
async def get_enhanced_trading_service() -> EnhancedTradingService:
    """获取增强交易服务实例"""
    import os
    config = {
        'tushare_token': os.getenv('TUSHARE_TOKEN'),
        'akshare_timeout': 30,
        'qmt_config': {}
    }
    return EnhancedTradingService(config)

# ================================
# P0级QMT实盘交易接口路由
# ================================

@enhanced_router.post(
    "/trading/order",
    summary="股票交易下单",
    description="QMT券商级实盘股票买卖下单接口",
    response_model=StandardResponse
)
async def place_trading_order(
    order_request: TradingOrderRequest,
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """股票交易下单API"""
    try:
        result = await service.place_stock_order(
            account_id=order_request.account_id,
            stock_code=order_request.stock_code,
            order_type=order_request.order_type,
            volume=order_request.volume,
            price=order_request.price,
            order_mode=order_request.order_mode
        )
        
        return JSONResponse(
            status_code=200 if result.get('success') else 400,
            content={
                "success": result.get('success', False),
                "message": "下单成功" if result.get('success') else f"下单失败: {result.get('error', '未知错误')}",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"股票下单API异常: {e}")
        raise HTTPException(status_code=500, detail=f"内部服务错误: {str(e)}")

@enhanced_router.get(
    "/trading/account/{account_id}",
    summary="查询账户资产",
    description="QMT实时账户资产查询接口",
    response_model=StandardResponse
)
async def get_account_assets(
    account_id: str = Path(..., description="账户ID"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """账户资产查询API"""
    try:
        result = await service.get_account_info(account_id)
        
        return JSONResponse(
            status_code=200 if result.get('success') else 404,
            content={
                "success": result.get('success', False),
                "message": "查询成功" if result.get('success') else "账户未找到",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"账户资产查询API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@enhanced_router.get(
    "/trading/positions/{account_id}",
    summary="查询股票持仓",
    description="QMT实时股票持仓查询接口",
    response_model=StandardResponse
)
async def get_stock_positions(
    account_id: str = Path(..., description="账户ID"),
    stock_code: Optional[str] = Query(None, description="股票代码，为空查询全部持仓"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """股票持仓查询API"""
    try:
        result = await service.get_stock_positions(account_id, stock_code)
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"查询到{result.get('data', {}).get('total_count', 0)}个持仓",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"持仓查询API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@enhanced_router.get(
    "/trading/orders/{account_id}",
    summary="查询委托订单",
    description="QMT委托订单状态查询接口",
    response_model=StandardResponse
)
async def get_order_status(
    account_id: str = Path(..., description="账户ID"),
    order_id: Optional[str] = Query(None, description="订单ID，为空查询全部委托"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """委托订单查询API"""
    try:
        result = await service.get_order_status(account_id, order_id)
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"查询到{result.get('data', {}).get('total_count', 0)}个委托",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"委托查询API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@enhanced_router.post(
    "/trading/cancel-order",
    summary="撤销委托订单",
    description="QMT实时撤单操作接口",
    response_model=StandardResponse
)
async def cancel_trading_order(
    cancel_request: CancelOrderRequest,
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """撤销委托API"""
    try:
        result = await service.cancel_order(
            account_id=cancel_request.account_id,
            order_id=cancel_request.order_id
        )
        
        return JSONResponse(
            status_code=200 if result.get('success') else 400,
            content={
                "success": result.get('success', False),
                "message": "撤单成功" if result.get('success') else "撤单失败",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"撤单API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ================================
# P1级Tushare财务数据接口路由
# ================================

@enhanced_router.get(
    "/financial/indicators/{ts_code}",
    summary="获取财务指标",
    description="Tushare关键财务比率指标接口（需要2000积分）",
    response_model=StandardResponse
)
async def get_financial_indicators(
    ts_code: str = Path(..., description="股票代码，如000001.SZ"),
    period: Optional[str] = Query(None, description="报告期，如20240331"),
    start_date: Optional[str] = Query(None, description="开始日期"),
    end_date: Optional[str] = Query(None, description="结束日期"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """财务指标查询API"""
    try:
        kwargs = {}
        if period:
            kwargs['period'] = period
        if start_date:
            kwargs['start_date'] = start_date
        if end_date:
            kwargs['end_date'] = end_date
        
        result = await service.get_financial_indicators(ts_code, **kwargs)
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"获取{result.get('data', {}).get('record_count', 0)}条财务指标数据",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"财务指标API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@enhanced_router.get(
    "/market/top-list",
    summary="获取龙虎榜数据",
    description="Tushare权威龙虎榜上榜数据接口",
    response_model=StandardResponse
)
async def get_top_list_data(
    trade_date: Optional[str] = Query(None, description="交易日期，如20240801"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """龙虎榜数据API"""
    try:
        result = await service.get_top_list_data(trade_date)
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"获取{result.get('data', {}).get('record_count', 0)}条龙虎榜数据",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"龙虎榜API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@enhanced_router.get(
    "/company/announcements/{ts_code}",
    summary="获取公司公告",
    description="Tushare上市公司公告数据接口",
    response_model=StandardResponse
)
async def get_company_announcements(
    ts_code: str = Path(..., description="股票代码，如000001.SZ"),
    start_date: Optional[str] = Query(None, description="开始日期"),
    end_date: Optional[str] = Query(None, description="结束日期"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """公司公告查询API"""
    try:
        kwargs = {}
        if start_date:
            kwargs['start_date'] = start_date
        if end_date:
            kwargs['end_date'] = end_date
        
        result = await service.get_company_announcements(ts_code, **kwargs)
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"获取{result.get('data', {}).get('record_count', 0)}条公司公告",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"公司公告API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@enhanced_router.get(
    "/market/trade-calendar",
    summary="获取交易日历",
    description="Tushare权威A股交易日历接口（免费）",
    response_model=StandardResponse
)
async def get_trade_calendar(
    exchange: str = Query("SSE", description="交易所代码：SSE/SZSE"),
    start_date: Optional[str] = Query(None, description="开始日期"),
    end_date: Optional[str] = Query(None, description="结束日期"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """交易日历查询API"""
    try:
        kwargs = {'exchange': exchange}
        if start_date:
            kwargs['start_date'] = start_date
        if end_date:
            kwargs['end_date'] = end_date
        
        result = await service.get_trade_calendar(**kwargs)
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"获取{result.get('data', {}).get('record_count', 0)}条交易日历",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"交易日历API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ================================
# P2级AKShare市场数据接口路由
# ================================

@enhanced_router.get(
    "/market/fund-flow/{stock_code}",
    summary="获取个股资金流向",
    description="AKShare个股资金流向分析接口（免费）",
    response_model=StandardResponse
)
async def get_stock_fund_flow(
    stock_code: str = Path(..., description="股票代码，如000001"),
    market: str = Query("sz", description="市场代码：sz/sh"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """个股资金流向API"""
    try:
        result = await service.get_stock_fund_flow(stock_code, market)
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"获取{result.get('data', {}).get('record_count', 0)}条资金流向数据",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"个股资金流向API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@enhanced_router.get(
    "/market/fund-flow-rank",
    summary="获取市场资金流向排名",
    description="AKShare全市场资金流向排名接口（免费）",
    response_model=StandardResponse
)
async def get_market_fund_flow_rank(
    indicator: str = Query("今日", description="时间周期：今日/3日/5日/10日"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """市场资金流向排名API"""
    try:
        result = await service.get_market_fund_flow_rank(indicator)
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"获取{indicator}资金流向排名{result.get('data', {}).get('record_count', 0)}条",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"市场资金流向API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@enhanced_router.get(
    "/market/commodity-prices",
    summary="获取商品现货价格",
    description="AKShare商品期现价格对比接口（免费）",
    response_model=StandardResponse
)
async def get_commodity_prices(
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """商品现货价格API"""
    try:
        result = await service.get_commodity_prices()
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"获取{result.get('data', {}).get('record_count', 0)}个商品价格数据",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"商品价格API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@enhanced_router.get(
    "/market/industry-boards",
    summary="获取行业板块数据",
    description="AKShare申万行业分类数据接口（免费）",
    response_model=StandardResponse
)
async def get_industry_board_data(
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """行业板块数据API"""
    try:
        result = await service.get_industry_board_data()
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"获取{result.get('data', {}).get('record_count', 0)}个行业板块数据",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"行业板块API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@enhanced_router.get(
    "/market/concept-boards",
    summary="获取概念板块数据",
    description="AKShare概念板块数据接口（免费）",
    response_model=StandardResponse
)
async def get_concept_board_data(
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """概念板块数据API"""
    try:
        result = await service.get_concept_board_data()
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"获取{result.get('data', {}).get('record_count', 0)}个概念板块数据",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"概念板块API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ================================
# 综合数据接口
# ================================

@enhanced_router.get(
    "/market/comprehensive",
    summary="获取综合市场数据",
    description="获取综合市场数据，包括资金流向、商品价格、板块数据等",
    response_model=StandardResponse
)
async def get_comprehensive_market_data(
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """综合市场数据API"""
    try:
        result = await service.get_comprehensive_market_data()
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": "综合市场数据获取完成",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"综合市场数据API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@enhanced_router.get(
    "/interfaces/supported",
    summary="获取支持的接口列表",
    description="获取系统支持的所有41个数据接口列表",
    response_model=StandardResponse
)
async def get_supported_interfaces(
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """支持的接口列表API"""
    try:
        interfaces = service.get_supported_interfaces()
        
        total_count = sum(len(interface_list) for interface_list in interfaces.values())
        
        return JSONResponse(
            status_code=200,
            content={
                "success": True,
                "message": f"系统支持{total_count}个数据接口",
                "data": {
                    "interfaces": interfaces,
                    "total_count": total_count,
                    "by_priority": {
                        "P0_count": len(interfaces.get('P0_QMT_Trading', [])),
                        "P1_count": len(interfaces.get('P1_Tushare_Financial', [])),
                        "P2_count": len(interfaces.get('P2_AKShare_Market', []))
                    }
                },
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"接口列表API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ================================
# 技术指标接口
# ================================

@enhanced_router.get(
    "/technical/ma-ema/{symbol}",
    summary="获取MA/EMA技术指标",
    description="计算股票的移动平均线(MA)和指数移动平均线(EMA)技术指标",
    response_model=StandardResponse
)
async def get_ma_ema_indicators(
    symbol: str = Path(..., description="股票代码，如000001.SZ"),
    period: int = Query(20, ge=5, le=250, description="计算周期，默认20"),
    ma_type: str = Query("both", description="指标类型：sma/ema/both"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """MA/EMA技术指标计算API"""
    try:
        result = await service.get_ma_ema_indicators(
            symbol=symbol,
            period=period,
            ma_type=ma_type
        )
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"获取{symbol}的{ma_type.upper()}技术指标成功",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"技术指标API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@enhanced_router.get(
    "/technical/batch-indicators",
    summary="批量计算技术指标",
    description="批量计算多个股票的技术指标",
    response_model=StandardResponse
)
async def get_batch_technical_indicators(
    symbols: str = Query(..., description="股票代码列表，逗号分隔，如000001.SZ,000002.SZ"),
    indicators: str = Query("sma,ema", description="指标类型列表，逗号分隔"),
    period: int = Query(20, ge=5, le=250, description="计算周期"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """批量技术指标计算API"""
    try:
        symbol_list = [s.strip() for s in symbols.split(',')]
        indicator_list = [i.strip() for i in indicators.split(',')]
        
        result = await service.get_batch_technical_indicators(
            symbols=symbol_list,
            indicators=indicator_list,
            period=period
        )
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"批量计算{len(symbol_list)}个股票的技术指标完成",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"批量技术指标API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ================================
# 宏观经济数据接口
# ================================

@enhanced_router.get(
    "/macro/gdp",
    summary="获取GDP数据",
    description="获取中国GDP季度数据",
    response_model=StandardResponse
)
async def get_gdp_data(
    start_date: Optional[str] = Query(None, description="开始日期，格式YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期，格式YYYY-MM-DD"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """GDP数据API"""
    try:
        result = await service.get_cn_gdp(
            start_date=start_date,
            end_date=end_date
        )
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"获取GDP数据成功，共{result.get('data', {}).get('record_count', 0)}条记录",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"GDP数据API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@enhanced_router.get(
    "/macro/cpi",
    summary="获取CPI数据",
    description="获取中国消费者价格指数(CPI)数据",
    response_model=StandardResponse
)
async def get_cpi_data(
    start_date: Optional[str] = Query(None, description="开始日期，格式YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期，格式YYYY-MM-DD"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """CPI数据API"""
    try:
        result = await service.get_cn_cpi(
            start_date=start_date,
            end_date=end_date
        )
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"获取CPI数据成功，共{result.get('data', {}).get('record_count', 0)}条记录",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"CPI数据API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@enhanced_router.get(
    "/macro/pmi",
    summary="获取PMI数据",
    description="获取中国采购经理指数(PMI)数据",
    response_model=StandardResponse
)
async def get_pmi_data(
    start_date: Optional[str] = Query(None, description="开始日期，格式YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期，格式YYYY-MM-DD"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """PMI数据API"""
    try:
        result = await service.get_cn_pmi(
            start_date=start_date,
            end_date=end_date
        )
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"获取PMI数据成功，共{result.get('data', {}).get('record_count', 0)}条记录",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"PMI数据API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@enhanced_router.get(
    "/macro/comprehensive",
    summary="获取综合宏观数据",
    description="获取GDP、CPI、PMI等综合宏观经济数据",
    response_model=StandardResponse
)
async def get_comprehensive_macro_data(
    indicators: str = Query("gdp,cpi,pmi", description="指标类型列表，逗号分隔"),
    start_date: Optional[str] = Query(None, description="开始日期，格式YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期，格式YYYY-MM-DD"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """综合宏观数据API"""
    try:
        indicator_list = [i.strip().lower() for i in indicators.split(',')]
        
        result = await service.get_comprehensive_macro_data(
            indicators=indicator_list,
            start_date=start_date,
            end_date=end_date
        )
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"获取{len(indicator_list)}个宏观指标数据完成",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"综合宏观数据API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ================================
# 期权数据接口
# ================================

@enhanced_router.get(
    "/derivatives/50etf-options",
    summary="获取50ETF期权数据",
    description="获取上证50ETF期权实时数据",
    response_model=StandardResponse
)
async def get_50etf_options(
    option_type: str = Query("all", description="期权类型：call/put/all"),
    service: EnhancedTradingService = Depends(get_enhanced_trading_service)
) -> JSONResponse:
    """50ETF期权数据API"""
    try:
        result = await service.get_option_50etf_spot_sina(
            option_type=option_type
        )
        
        return JSONResponse(
            status_code=200,
            content={
                "success": result.get('success', False),
                "message": f"获取50ETF期权数据成功，共{result.get('data', {}).get('record_count', 0)}条记录",
                "data": result.get('data'),
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"50ETF期权数据API异常: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# 健康检查接口
@enhanced_router.get(
    "/health",
    summary="健康检查",
    description="检查增强数据接口服务健康状态"
)
async def health_check():
    """健康检查API"""
    return JSONResponse(
        status_code=200,
        content={
            "status": "healthy",
            "service": "enhanced_data_interfaces",
            "version": "1.0.0",
            "timestamp": datetime.now().isoformat(),
            "supported_interfaces": 40,  # 更新接口数量
            "new_routes_added": [
                "technical indicators (ma/ema)",
                "macro data (gdp/cpi/pmi)",
                "derivatives (50etf options)"
            ]
        }
    )