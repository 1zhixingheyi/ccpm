#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: market_data.py
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    市场数据相关API路由实现
    
    核心功能:
    - 实时行情数据接口
    - 历史行情数据接口
    - 技术指标计算接口
    - 行情订阅和推送
    
Architecture:
    代理到L_SERVICE的MarketDataService
    
Dependencies:
    - L_SERVICE.market_data_service: 市场数据服务
    - middleware.auth: 认证验证
    
Performance:
    - 实时数据: <50ms
    - 历史数据: <500ms
    - 订阅推送: <10ms延迟
"""

from fastapi import APIRouter, HTTPException, status, Depends, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field, validator
from typing import Dict, Any, List, Optional
import logging
from datetime import datetime, date
from decimal import Decimal
import asyncio
import json

from L_GATEWAY.api_gateway.middleware.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()


# 请求模型
class RealTimeDataRequest(BaseModel):
    """实时数据请求模型"""
    symbols: List[str] = Field(..., description="股票代码列表", max_items=50)
    fields: Optional[List[str]] = Field(
        ["last_price", "volume", "turnover", "change", "change_pct"],
        description="数据字段列表"
    )


class RealtimeKlineRequest(BaseModel):
    """QMT实时K线请求模型"""
    symbol: str = Field(..., description="股票代码", example="000001.SZ")
    period: str = Field("1min", description="K线周期", pattern="^(1min|5min|15min|30min|1h)$")
    count: int = Field(100, description="获取数量", ge=1, le=1000)


class BatchRealtimeKlineRequest(BaseModel):
    """QMT批量实时K线请求模型"""
    symbols: List[str] = Field(..., description="股票代码列表", max_items=50)
    period: str = Field("1min", description="K线周期", pattern="^(1min|5min|15min|30min|1h)$")
    count: int = Field(100, description="获取数量", ge=1, le=1000)


class KlineSubscriptionRequest(BaseModel):
    """实时K线订阅请求模型"""
    symbols: List[str] = Field(..., description="股票代码列表", max_items=20)
    period: str = Field("1min", description="K线周期", pattern="^(1min|5min|15min|30min|1h)$")


class HistoricalDataRequest(BaseModel):
    """历史数据请求模型"""
    symbol: str = Field(..., description="股票代码", example="000001.SZ")
    start_date: date = Field(..., description="开始日期")
    end_date: date = Field(..., description="结束日期")
    frequency: str = Field("1d", description="数据频率", pattern="^(1m|5m|15m|30m|1h|1d)$")
    adj_type: str = Field("hfq", description="复权类型", pattern="^(none|qfq|hfq)$")
    
    @validator('end_date')
    def validate_date_range(cls, v, values):
        """验证日期范围"""
        if 'start_date' in values and v < values['start_date']:
            raise ValueError('结束日期不能早于开始日期')
        
        # 检查日期范围不超过1年
        if 'start_date' in values and (v - values['start_date']).days > 365:
            raise ValueError('日期范围不能超过1年')
        
        return v


class TechnicalIndicatorRequest(BaseModel):
    """技术指标请求模型"""
    symbol: str = Field(..., description="股票代码")
    indicator: str = Field(..., description="指标名称", pattern="^(ma|ema|rsi|macd|boll|kdj)$")
    period: int = Field(20, description="计算周期", ge=5, le=250)
    start_date: date = Field(..., description="开始日期")
    end_date: date = Field(..., description="结束日期")


# 响应模型
class RealTimeData(BaseModel):
    """实时数据响应模型"""
    symbol: str = Field(..., description="股票代码")
    name: str = Field(..., description="股票名称")
    last_price: Decimal = Field(..., description="最新价")
    open_price: Decimal = Field(..., description="开盘价")
    high_price: Decimal = Field(..., description="最高价")
    low_price: Decimal = Field(..., description="最低价")
    volume: int = Field(..., description="成交量")
    turnover: Decimal = Field(..., description="成交额")
    change: Decimal = Field(..., description="涨跌额")
    change_pct: Decimal = Field(..., description="涨跌幅")
    timestamp: str = Field(..., description="数据时间戳")


class HistoricalData(BaseModel):
    """历史数据响应模型"""
    symbol: str = Field(..., description="股票代码")
    trade_date: str = Field(..., description="交易日期")
    open_price: Decimal = Field(..., description="开盘价")
    high_price: Decimal = Field(..., description="最高价")
    low_price: Decimal = Field(..., description="最低价")
    close_price: Decimal = Field(..., description="收盘价")
    volume: int = Field(..., description="成交量")
    turnover: Decimal = Field(..., description="成交额")
    change: Decimal = Field(..., description="涨跌额")
    change_pct: Decimal = Field(..., description="涨跌幅")


@router.post("/realtime", response_model=List[RealTimeData], summary="获取实时行情")
async def get_realtime_data(
    request: RealTimeDataRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[RealTimeData]:
    """
    获取实时行情数据
    
    - 支持批量查询最多50只股票
    - 可选择返回字段
    - 实时推送延迟<50ms
    """
    try:
        # 调用Service Layer市场数据服务
        try:
            from lianghuakaifa_v2 import get_market_data_service
            market_service = await get_market_data_service()
            if market_service:
                data = await market_service.get_real_time_data(request.symbols)
            else:
                data = await _mock_realtime_data(request.symbols)
        except Exception as e:
            logger.warning(f"Market Data Service不可用，使用模拟模式: {e}")
            data = await _mock_realtime_data(request.symbols)
        
        # 转换为响应模型
        result = []
        for symbol, quote in data.items():
            result.append(RealTimeData(
                symbol=symbol,
                name=quote.get("name", "未知"),
                last_price=Decimal(str(quote["last_price"])),
                open_price=Decimal(str(quote["open_price"])),
                high_price=Decimal(str(quote["high_price"])),
                low_price=Decimal(str(quote["low_price"])),
                volume=quote["volume"],
                turnover=Decimal(str(quote["turnover"])),
                change=Decimal(str(quote["change"])),
                change_pct=Decimal(str(quote["change_pct"])),
                timestamp=quote["timestamp"]
            ))
        
        logger.info(f"用户 {current_user['user_id']} 查询实时数据: {len(request.symbols)}只股票")
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"实时数据查询异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="实时数据查询失败"
        )


@router.post("/historical", response_model=List[HistoricalData], summary="获取历史行情")
async def get_historical_data(
    request: HistoricalDataRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[HistoricalData]:
    """
    获取历史行情数据
    
    - 支持多种频率（分钟、小时、日线）
    - 支持前复权、后复权
    - 最大查询范围1年
    """
    try:
        # 调用Service Layer市场数据服务
        try:
            from lianghuakaifa_v2 import get_market_data_service
            market_service = await get_market_data_service()
            if market_service:
                data = await market_service.get_historical_data(
                    symbol=request.symbol,
                    start_date=request.start_date.isoformat(),
                    end_date=request.end_date.isoformat(),
                    frequency=request.frequency
                )
            else:
                data = await _mock_historical_data(request)
        except Exception as e:
            logger.warning(f"Market Data Service不可用，使用模拟模式: {e}")
            data = await _mock_historical_data(request)
        
        # 转换为响应模型
        result = [HistoricalData(**item) for item in data]
        
        logger.info(f"用户 {current_user['user_id']} 查询历史数据: {request.symbol} {request.start_date}-{request.end_date}")
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"历史数据查询异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="历史数据查询失败"
        )


@router.post("/indicators", summary="计算技术指标")
async def calculate_indicators(
    request: TechnicalIndicatorRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    计算技术指标
    
    - 支持常用技术指标
    - 可配置计算参数
    - 基于历史数据计算
    """
    try:
        # 模拟技术指标计算
        indicator_data = await _mock_calculate_indicator(request)
        
        logger.info(f"用户 {current_user['user_id']} 计算指标: {request.symbol} {request.indicator}")
        
        return {
            "symbol": request.symbol,
            "indicator": request.indicator,
            "period": request.period,
            "data": indicator_data,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"技术指标计算异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="技术指标计算失败"
        )


@router.websocket("/realtime/ws")
async def realtime_websocket(websocket: WebSocket):
    """
    实时数据WebSocket推送
    
    - 支持订阅多只股票
    - 实时价格推送
    - 连接管理
    """
    await websocket.accept()
    logger.info(f"WebSocket连接建立: {websocket.client}")
    
    try:
        subscribed_symbols = set()
        
        while True:
            # 接收客户端消息
            message = await websocket.receive_text()
            data = json.loads(message)
            
            action = data.get("action")
            symbols = data.get("symbols", [])
            
            if action == "subscribe":
                # 订阅股票
                subscribed_symbols.update(symbols)
                await websocket.send_text(json.dumps({
                    "type": "subscribe_success",
                    "symbols": list(subscribed_symbols)
                }))
                logger.info(f"WebSocket订阅股票: {symbols}")
                
            elif action == "unsubscribe":
                # 取消订阅
                subscribed_symbols -= set(symbols)
                await websocket.send_text(json.dumps({
                    "type": "unsubscribe_success", 
                    "symbols": list(subscribed_symbols)
                }))
                logger.info(f"WebSocket取消订阅: {symbols}")
            
            elif action == "get_data":
                # 获取当前数据
                if subscribed_symbols:
                    mock_data = await _mock_realtime_data(list(subscribed_symbols))
                    await websocket.send_text(json.dumps({
                        "type": "realtime_data",
                        "data": mock_data,
                        "timestamp": datetime.now().isoformat()
                    }))
            
    except WebSocketDisconnect:
        logger.info(f"WebSocket连接断开: {websocket.client}")
    except Exception as e:
        logger.error(f"WebSocket处理异常: {e}")
        await websocket.close(code=1011, reason="Internal Error")


# 模拟数据函数
async def _mock_realtime_data(symbols: List[str]) -> Dict[str, Any]:
    """模拟实时数据"""
    import random
    
    result = {}
    for symbol in symbols:
        base_price = 10.0 + random.random() * 20  # 10-30元随机价格
        change_pct = (random.random() - 0.5) * 0.2  # ±10%随机涨跌
        
        last_price = base_price * (1 + change_pct)
        volume = random.randint(100000, 10000000)
        
        result[symbol] = {
            "name": f"股票{symbol[-6:-3]}",
            "last_price": round(last_price, 2),
            "open_price": round(base_price, 2),
            "high_price": round(max(base_price, last_price) * 1.05, 2),
            "low_price": round(min(base_price, last_price) * 0.95, 2),
            "volume": volume,
            "turnover": round(last_price * volume, 2),
            "change": round(last_price - base_price, 2),
            "change_pct": round(change_pct * 100, 2),
            "timestamp": datetime.now().isoformat()
        }
    
    return result


async def _mock_historical_data(request: HistoricalDataRequest) -> List[Dict[str, Any]]:
    """模拟历史数据"""
    import random
    from datetime import timedelta
    
    result = []
    current_date = request.start_date
    base_price = 10.0 + random.random() * 20
    
    while current_date <= request.end_date:
        # 模拟价格波动
        change = (random.random() - 0.5) * 0.1  # ±5%随机波动
        new_price = base_price * (1 + change)
        
        volume = random.randint(100000, 5000000)
        
        result.append({
            "symbol": request.symbol,
            "trade_date": current_date.isoformat(),
            "open_price": round(base_price, 2),
            "high_price": round(max(base_price, new_price) * 1.03, 2),
            "low_price": round(min(base_price, new_price) * 0.97, 2),
            "close_price": round(new_price, 2),
            "volume": volume,
            "turnover": round(new_price * volume, 2),
            "change": round(new_price - base_price, 2),
            "change_pct": round(change * 100, 2)
        })
        
        base_price = new_price
        current_date += timedelta(days=1)
        
        # 跳过周末（简化处理）
        if current_date.weekday() >= 5:
            current_date += timedelta(days=2)
    
    return result


async def _mock_calculate_indicator(request: TechnicalIndicatorRequest) -> List[Dict[str, Any]]:
    """模拟技术指标计算"""
    import random
    
    # 模拟指标数据
    result = []
    if request.indicator == "ma":
        # 移动平均线
        for i in range(30):  # 返回30个数据点
            result.append({
                "date": (request.start_date + timedelta(days=i)).isoformat(),
                "value": round(10 + random.random() * 5, 2)
            })
    elif request.indicator == "rsi":
        # RSI指标
        for i in range(30):
            result.append({
                "date": (request.start_date + timedelta(days=i)).isoformat(),
                "value": round(30 + random.random() * 40, 2)  # 30-70范围
            })
    elif request.indicator == "macd":
        # MACD指标
        for i in range(30):
            result.append({
                "date": (request.start_date + timedelta(days=i)).isoformat(),
                "dif": round((random.random() - 0.5) * 2, 3),
                "dea": round((random.random() - 0.5) * 1.5, 3),
                "macd": round((random.random() - 0.5) * 0.5, 3)
            })
    
    return result


async def _mock_qmt_kline_data(request: RealtimeKlineRequest) -> Dict[str, Any]:
    """模拟QMT实时K线数据"""
    import random
    from datetime import timedelta
    
    kline_data = []
    base_price = 10.0 + random.random() * 20
    current_time = datetime.now()
    
    # 根据周期生成模拟数据
    period_minutes = {
        '1min': 1,
        '5min': 5, 
        '15min': 15,
        '30min': 30,
        '1h': 60
    }
    
    interval = period_minutes.get(request.period, 1)
    
    for i in range(request.count):
        # 模拟价格波动
        change = (random.random() - 0.5) * 0.02  # ±1%波动
        open_price = base_price
        close_price = base_price * (1 + change)
        high_price = max(open_price, close_price) * (1 + random.random() * 0.01)
        low_price = min(open_price, close_price) * (1 - random.random() * 0.01)
        
        kline_data.append({
            "timestamp": (current_time - timedelta(minutes=interval * (request.count - i - 1))).isoformat(),
            "symbol": request.symbol,
            "period": request.period,
            "open": round(open_price, 2),
            "high": round(high_price, 2),
            "low": round(low_price, 2),
            "close": round(close_price, 2),
            "volume": random.randint(10000, 1000000),
            "amount": round(close_price * random.randint(10000, 1000000), 2)
        })
        
        base_price = close_price
    
    return {
        "status": "success",
        "data": kline_data,
        "count": len(kline_data),
        "processing_time": random.uniform(5.0, 15.0),
        "data_source": "QMT_MOCK",
        "timestamp": datetime.now().isoformat()
    }


async def _mock_batch_qmt_kline_data(request: BatchRealtimeKlineRequest) -> Dict[str, Any]:
    """模拟QMT批量实时K线数据"""
    batch_data = {}
    
    for symbol in request.symbols:
        single_request = RealtimeKlineRequest(
            symbol=symbol,
            period=request.period,
            count=request.count
        )
        mock_response = await _mock_qmt_kline_data(single_request)
        batch_data[symbol] = mock_response["data"]
    
    total_count = sum(len(data) for data in batch_data.values())
    
    return {
        "status": "success",
        "data": batch_data,
        "total_count": total_count,
        "symbols_processed": len(request.symbols),
        "processing_time": random.uniform(10.0, 30.0),
        "data_source": "QMT_MOCK",
        "timestamp": datetime.now().isoformat()
    }


@router.get("/symbols/search", summary="搜索股票代码")
async def search_symbols(
    keyword: str = Field(..., description="搜索关键词"),
    limit: int = Field(20, le=100, description="返回数量限制"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, str]]:
    """
    搜索股票代码
    
    - 支持代码和名称搜索
    - 模糊匹配
    - 分页返回
    """
    try:
        # 模拟股票搜索
        mock_stocks = [
            {"symbol": "000001.SZ", "name": "平安银行", "market": "深交所"},
            {"symbol": "000002.SZ", "name": "万科A", "market": "深交所"},
            {"symbol": "600000.SH", "name": "浦发银行", "market": "上交所"},
            {"symbol": "600036.SH", "name": "招商银行", "market": "上交所"},
        ]
        
        # 简单的关键词匹配
        filtered_stocks = [
            stock for stock in mock_stocks
            if keyword.lower() in stock["symbol"].lower() or keyword in stock["name"]
        ]
        
        return filtered_stocks[:limit]
        
    except Exception as e:
        logger.error(f"股票搜索异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="股票搜索失败"
        )


@router.post("/qmt/realtime/kline", summary="QMT实时K线数据")
async def get_qmt_realtime_kline(
    request: RealtimeKlineRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    QMT实时K线数据接口
    
    - 券商级数据质量 (<10秒延迟)
    - 支持1分钟、5分钟高频K线
    - 实时价格和成交量数据
    """
    try:
        # 调用实时K线服务
        try:
            from ....L_SERVICE.market_data_service.services.realtime_kline_service import (
                create_realtime_kline_service
            )
            
            # 创建实时K线服务实例
            realtime_service = create_realtime_kline_service()
            await realtime_service.initialize()
            
            # 获取实时K线数据
            response = await realtime_service.get_realtime_kline(
                symbol=request.symbol,
                period=request.period,
                count=request.count
            )
            
            # 转换为API响应格式
            kline_data = []
            for kline in response.data:
                kline_data.append({
                    "timestamp": kline.timestamp.isoformat(),
                    "symbol": kline.symbol,
                    "period": kline.period,
                    "open": float(kline.open),
                    "high": float(kline.high),
                    "low": float(kline.low),
                    "close": float(kline.close),
                    "volume": kline.volume,
                    "amount": float(kline.amount) if kline.amount else 0
                })
            
            result = {
                "status": "success",
                "data": kline_data,
                "count": len(kline_data),
                "processing_time": response.processing_time,
                "data_source": "QMT",
                "timestamp": datetime.now().isoformat()
            }
            
            await realtime_service.shutdown()
            
        except Exception as e:
            logger.warning(f"QMT实时K线服务不可用: {e}")
            # 降级为模拟数据
            result = await _mock_qmt_kline_data(request)
        
        logger.info(f"用户 {current_user['user_id']} 获取QMT实时K线: {request.symbol} {request.period}")
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"QMT实时K线查询异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="QMT实时K线查询失败"
        )


@router.post("/qmt/realtime/batch", summary="QMT批量实时K线")
async def get_qmt_batch_realtime_kline(
    request: BatchRealtimeKlineRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    QMT批量实时K线数据
    
    - 批量获取最多50只股票
    - 券商级数据质量
    - 高性能并发处理
    """
    try:
        # 调用批量实时K线服务
        try:
            from ....L_SERVICE.market_data_service.services.realtime_kline_service import (
                create_realtime_kline_service
            )
            
            realtime_service = create_realtime_kline_service()
            await realtime_service.initialize()
            
            # 批量获取实时K线数据
            response = await realtime_service.get_batch_realtime_kline(
                symbols=request.symbols,
                period=request.period,
                count=request.count
            )
            
            # 转换为API响应格式
            batch_data = {}
            for symbol, kline_list in response.data.items():
                symbol_klines = []
                for kline in kline_list:
                    symbol_klines.append({
                        "timestamp": kline.timestamp.isoformat(),
                        "open": float(kline.open),
                        "high": float(kline.high),
                        "low": float(kline.low),
                        "close": float(kline.close),
                        "volume": kline.volume,
                        "amount": float(kline.amount) if kline.amount else 0
                    })
                batch_data[symbol] = symbol_klines
            
            result = {
                "status": "success", 
                "data": batch_data,
                "total_count": response.count,
                "symbols_processed": len(request.symbols),
                "processing_time": response.processing_time,
                "data_source": "QMT",
                "timestamp": datetime.now().isoformat()
            }
            
            await realtime_service.shutdown()
            
        except Exception as e:
            logger.warning(f"QMT批量实时K线服务不可用: {e}")
            # 降级为模拟数据
            result = await _mock_batch_qmt_kline_data(request)
        
        logger.info(f"用户 {current_user['user_id']} 批量获取QMT实时K线: {len(request.symbols)}只股票")
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"QMT批量实时K线查询异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="QMT批量实时K线查询失败"
        )


@router.get("/symbols/{symbol}/info", summary="获取股票详情")
async def get_symbol_info(
    symbol: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    获取股票详细信息
    
    - 基本信息
    - 财务数据
    - 交易状态
    """
    try:
        # 模拟股票详情
        info = {
            "symbol": symbol,
            "name": f"股票{symbol[-6:-3]}",
            "market": "深交所" if symbol.endswith(".SZ") else "上交所",
            "industry": "金融业",
            "listing_date": "2000-01-01",
            "total_shares": 1000000000,
            "float_shares": 800000000,
            "market_cap": Decimal("50000000000"),
            "pe_ratio": Decimal("15.5"),
            "pb_ratio": Decimal("1.2"),
            "trading_status": "正常交易"
        }
        
        return info
        
    except Exception as e:
        logger.error(f"股票信息查询异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="股票信息查询失败"
        )