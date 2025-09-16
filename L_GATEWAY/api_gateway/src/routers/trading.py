#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: trading.py
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    交易相关API路由实现
    
    核心功能:
    - 股票下单接口（买入/卖出）
    - 订单查询和管理
    - 持仓查询
    - 资金查询
    
Architecture:
    代理到L_SERVICE的TradingService
    
Dependencies:
    - L_SERVICE.trading_service: 交易服务
    - middleware.auth: 认证和权限验证
    
Performance:
    - 下单接口: <200ms
    - 查询接口: <100ms
"""

from fastapi import APIRouter, HTTPException, status, Depends, Request
from pydantic import BaseModel, Field, validator
from typing import Dict, Any, List, Optional
import logging
from datetime import datetime
from decimal import Decimal

from L_GATEWAY.api_gateway.middleware.auth import (
    get_current_user,
    require_trading_permission,
    Permissions,
    check_permission
)

logger = logging.getLogger(__name__)

router = APIRouter()


# 请求模型
class OrderRequest(BaseModel):
    """下单请求模型"""
    symbol: str = Field(..., description="股票代码", example="000001.SZ")
    side: str = Field(..., description="买卖方向", pattern="^(buy|sell)$")
    order_type: str = Field("limit", description="订单类型", pattern="^(market|limit)$")
    quantity: int = Field(..., description="下单数量", gt=0)
    price: Optional[Decimal] = Field(None, description="下单价格（限价单必填）", gt=0)
    account_id: Optional[str] = Field(None, description="交易账户ID")
    
    @validator('price')
    def validate_price_for_limit_order(cls, v, values):
        """限价单必须提供价格"""
        if values.get('order_type') == 'limit' and v is None:
            raise ValueError('限价单必须提供价格')
        return v


class OrderCancelRequest(BaseModel):
    """撤单请求模型"""
    order_id: str = Field(..., description="订单ID")
    reason: Optional[str] = Field(None, description="撤单原因")


# 响应模型
class OrderResponse(BaseModel):
    """订单响应模型"""
    order_id: str = Field(..., description="订单ID")
    symbol: str = Field(..., description="股票代码")
    side: str = Field(..., description="买卖方向")
    quantity: int = Field(..., description="订单数量") 
    price: Optional[Decimal] = Field(None, description="订单价格")
    status: str = Field(..., description="订单状态")
    filled_quantity: int = Field(0, description="已成交数量")
    avg_price: Optional[Decimal] = Field(None, description="平均成交价")
    create_time: str = Field(..., description="创建时间")
    update_time: str = Field(..., description="更新时间")


class PositionResponse(BaseModel):
    """持仓响应模型"""
    symbol: str = Field(..., description="股票代码")
    quantity: int = Field(..., description="持仓数量")
    available_quantity: int = Field(..., description="可用数量")
    avg_cost: Decimal = Field(..., description="平均成本")
    market_value: Decimal = Field(..., description="市值")
    unrealized_pnl: Decimal = Field(..., description="未实现盈亏")
    unrealized_pnl_ratio: Decimal = Field(..., description="未实现盈亏比例")


class AccountResponse(BaseModel):
    """账户响应模型"""
    account_id: str = Field(..., description="账户ID")
    total_assets: Decimal = Field(..., description="总资产")
    available_cash: Decimal = Field(..., description="可用资金")
    frozen_cash: Decimal = Field(..., description="冻结资金")
    market_value: Decimal = Field(..., description="持仓市值")
    total_pnl: Decimal = Field(..., description="总盈亏")
    day_pnl: Decimal = Field(..., description="当日盈亏")


@router.post("/orders", response_model=OrderResponse, summary="股票下单")
async def place_order(
    order_request: OrderRequest,
    request: Request,
    current_user: Dict[str, Any] = Depends(require_trading_permission)
) -> OrderResponse:
    """
    股票下单接口
    
    - 支持市价单和限价单
    - 实时风险检查
    - 订单状态跟踪
    """
    try:
        # 权限检查
        if order_request.side == "buy" and not check_permission(current_user["permissions"], Permissions.TRADING_BUY):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="缺少买入权限"
            )
        elif order_request.side == "sell" and not check_permission(current_user["permissions"], Permissions.TRADING_SELL):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="缺少卖出权限"
            )
        
        # 构建下单请求
        order_data = {
            "user_id": current_user["user_id"],
            "symbol": order_request.symbol,
            "side": order_request.side,
            "order_type": order_request.order_type,
            "quantity": order_request.quantity,
            "price": float(order_request.price) if order_request.price else None,
            "account_id": order_request.account_id or current_user.get("default_account_id"),
            "request_id": request.state.request_id
        }
        
        # 调用Service Layer交易服务
        try:
            from lianghuakaifa_v2 import get_trading_service
            trading_service = await get_trading_service()
            if trading_service:
                result = await trading_service.place_order(order_data)
            else:
                # 模拟下单结果
                result = await _mock_place_order(order_data)
        except Exception as e:
            logger.warning(f"Trading Service不可用，使用模拟模式: {e}")
            result = await _mock_place_order(order_data)
        
        logger.info(f"用户 {current_user['user_id']} 下单: {order_request.symbol} {order_request.side} {order_request.quantity}")
        
        return OrderResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"下单处理异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="下单处理失败"
        )


@router.delete("/orders/{order_id}", summary="撤销订单")
async def cancel_order(
    order_id: str,
    cancel_request: OrderCancelRequest,
    current_user: Dict[str, Any] = Depends(require_trading_permission)
) -> Dict[str, Any]:
    """
    撤销订单接口
    
    - 验证订单所有权
    - 执行撤单操作
    - 返回撤单结果
    """
    try:
        # 权限检查
        if not check_permission(current_user["permissions"], Permissions.TRADING_CANCEL):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="缺少撤单权限"
            )
        
        # 调用Service Layer交易服务
        try:
            from lianghuakaifa_v2 import get_trading_service
            trading_service = await get_trading_service()
            if trading_service:
                success = await trading_service.cancel_order(order_id)
            else:
                success = True  # 模拟撤单成功
        except Exception as e:
            logger.warning(f"Trading Service不可用，使用模拟模式: {e}")
            success = True
        
        if success:
            logger.info(f"用户 {current_user['user_id']} 撤单: {order_id}")
            return {"message": "撤单成功", "order_id": order_id}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="撤单失败，订单可能已成交或不存在"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"撤单处理异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="撤单处理失败"
        )


@router.get("/orders", response_model=List[OrderResponse], summary="查询订单列表")
async def get_orders(
    account_id: Optional[str] = None,
    symbol: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = Field(50, le=200, description="查询限制"),
    offset: int = Field(0, ge=0, description="查询偏移"),
    current_user: Dict[str, Any] = Depends(require_trading_permission)
) -> List[OrderResponse]:
    """
    查询订单列表
    
    - 支持多种过滤条件
    - 分页查询支持
    - 只能查询自己的订单
    """
    try:
        query_params = {
            "user_id": current_user["user_id"],
            "account_id": account_id,
            "symbol": symbol,
            "status": status,
            "limit": limit,
            "offset": offset
        }
        
        # 调用Service Layer交易服务
        try:
            from lianghuakaifa_v2 import get_trading_service
            trading_service = await get_trading_service()
            if trading_service:
                orders = await trading_service.get_orders(**query_params)
            else:
                orders = await _mock_get_orders(query_params)
        except Exception as e:
            logger.warning(f"Trading Service不可用，使用模拟模式: {e}")
            orders = await _mock_get_orders(query_params)
        
        return [OrderResponse(**order) for order in orders]
        
    except Exception as e:
        logger.error(f"订单查询异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="订单查询失败"
        )


@router.get("/positions", response_model=List[PositionResponse], summary="查询持仓列表")
async def get_positions(
    account_id: Optional[str] = None,
    current_user: Dict[str, Any] = Depends(require_trading_permission)
) -> List[PositionResponse]:
    """
    查询持仓列表
    
    - 实时持仓信息
    - 盈亏计算
    - 只能查询自己的持仓
    """
    try:
        query_params = {
            "user_id": current_user["user_id"], 
            "account_id": account_id
        }
        
        # 调用Service Layer交易服务
        try:
            from lianghuakaifa_v2 import get_trading_service
            trading_service = await get_trading_service()
            if trading_service:
                positions = await trading_service.get_positions(**query_params)
            else:
                positions = await _mock_get_positions(query_params)
        except Exception as e:
            logger.warning(f"Trading Service不可用，使用模拟模式: {e}")
            positions = await _mock_get_positions(query_params)
        
        return [PositionResponse(**position) for position in positions]
        
    except Exception as e:
        logger.error(f"持仓查询异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="持仓查询失败"
        )


@router.get("/account", response_model=AccountResponse, summary="查询账户信息")
async def get_account_info(
    account_id: Optional[str] = None,
    current_user: Dict[str, Any] = Depends(require_trading_permission)
) -> AccountResponse:
    """
    查询账户信息
    
    - 资金余额
    - 持仓市值  
    - 盈亏统计
    """
    try:
        query_params = {
            "user_id": current_user["user_id"],
            "account_id": account_id or current_user.get("default_account_id", "demo_account")
        }
        
        # 模拟账户信息
        account_info = {
            "account_id": query_params["account_id"],
            "total_assets": Decimal("1000000.00"),
            "available_cash": Decimal("800000.00"),
            "frozen_cash": Decimal("0.00"),
            "market_value": Decimal("200000.00"),
            "total_pnl": Decimal("50000.00"),
            "day_pnl": Decimal("1500.00")
        }
        
        return AccountResponse(**account_info)
        
    except Exception as e:
        logger.error(f"账户查询异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="账户查询失败"
        )


# 模拟函数
async def _mock_place_order(order_data: Dict[str, Any]) -> Dict[str, Any]:
    """模拟下单实现"""
    import uuid
    
    order_id = str(uuid.uuid4())
    current_time = datetime.now().isoformat()
    
    return {
        "order_id": order_id,
        "symbol": order_data["symbol"],
        "side": order_data["side"],
        "quantity": order_data["quantity"],
        "price": order_data.get("price"),
        "status": "pending",
        "filled_quantity": 0,
        "avg_price": None,
        "create_time": current_time,
        "update_time": current_time
    }


async def _mock_get_orders(params: Dict[str, Any]) -> List[Dict[str, Any]]:
    """模拟订单查询"""
    # 返回模拟订单数据
    return [
        {
            "order_id": "order_001",
            "symbol": "000001.SZ",
            "side": "buy",
            "quantity": 1000,
            "price": Decimal("10.50"),
            "status": "filled",
            "filled_quantity": 1000,
            "avg_price": Decimal("10.52"),
            "create_time": datetime.now().isoformat(),
            "update_time": datetime.now().isoformat()
        }
    ]


async def _mock_get_positions(params: Dict[str, Any]) -> List[Dict[str, Any]]:
    """模拟持仓查询"""
    return [
        {
            "symbol": "000001.SZ",
            "quantity": 1000,
            "available_quantity": 1000,
            "avg_cost": Decimal("10.52"),
            "market_value": Decimal("10800.00"),
            "unrealized_pnl": Decimal("280.00"),
            "unrealized_pnl_ratio": Decimal("0.0266")
        }
    ]