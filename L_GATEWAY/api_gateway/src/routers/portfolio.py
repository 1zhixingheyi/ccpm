#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from datetime import datetime
from decimal import Decimal
import logging

from L_GATEWAY.api_gateway.middleware.auth import get_current_user

# 导入服务层接口
try:
    from ....L_SERVICE.portfolio_service.services.portfolio_service import PortfolioService
    from ....L_SERVICE.portfolio_service.models.portfolio_models import (
        Portfolio, Position, AssetAllocation, PortfolioPerformance,
        OptimizationType
    )
except ImportError as e:
    logging.warning(f"Portfolio service not available: {e}")
    PortfolioService = None

logger = logging.getLogger(__name__)
router = APIRouter()

# ==================== 响应模型定义 ====================

class PortfolioResponse(BaseModel):
    portfolio_id: str = Field(..., description="组合ID")
    name: str = Field(..., description="组合名称")
    total_value: Decimal = Field(..., description="组合总值")
    total_return: Decimal = Field(..., description="总收益率")
    status: str = Field(..., description="组合状态")
    create_time: str = Field(..., description="创建时间")

class CreatePortfolioRequest(BaseModel):
    name: str = Field(..., description="组合名称")
    description: Optional[str] = Field(None, description="组合描述")
    initial_capital: Decimal = Field(..., description="初始资金")
    portfolio_type: str = Field(default="equity", description="组合类型")
    benchmark: Optional[str] = Field(None, description="基准指数")

class PositionResponse(BaseModel):
    symbol: str = Field(..., description="股票代码")
    quantity: int = Field(..., description="持仓数量")
    avg_cost: Decimal = Field(..., description="平均成本")
    current_price: Decimal = Field(..., description="当前价格")
    market_value: Decimal = Field(..., description="市值")
    unrealized_pnl: Decimal = Field(..., description="浮动盈亏")
    unrealized_pnl_pct: Decimal = Field(..., description="浮动盈亏比例")

class OptimizationRequest(BaseModel):
    portfolio_id: str = Field(..., description="组合ID")
    optimization_type: str = Field(..., description="优化类型")
    symbols: List[str] = Field(..., description="股票列表")
    target_weights: Optional[Dict[str, float]] = Field(None, description="目标权重")

class PerformanceResponse(BaseModel):
    portfolio_id: str = Field(..., description="组合ID")
    total_return: Decimal = Field(..., description="总收益率")
    annualized_return: Decimal = Field(..., description="年化收益率")
    volatility: Decimal = Field(..., description="波动率")
    sharpe_ratio: Decimal = Field(..., description="夏普比率")
    max_drawdown: Decimal = Field(..., description="最大回撤")

# ==================== 全局服务实例 ====================

# 全局服务实例
_portfolio_service = None

async def get_portfolio_service() -> PortfolioService:
    """获取组合服务实例"""
    global _portfolio_service
    if _portfolio_service is None:
        if PortfolioService is None:
            raise HTTPException(status_code=503, detail="Portfolio service not available")
        _portfolio_service = PortfolioService({})
        await _portfolio_service.initialize()
    return _portfolio_service

# ==================== API端点实现 ====================

@router.get("/portfolios", response_model=List[PortfolioResponse])
async def get_portfolios(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[PortfolioResponse]:
    """获取用户所有组合列表"""
    try:
        service = await get_portfolio_service()
        portfolios = await service.get_all_portfolios()
        
        return [
            PortfolioResponse(
                portfolio_id=portfolio.id,
                name=portfolio.name,
                total_value=portfolio.total_value,
                total_return=portfolio.total_return,
                status=portfolio.status.value,
                create_time=portfolio.created_at.isoformat()
            )
            for portfolio in portfolios
        ]
    except Exception as e:
        logger.error(f"Failed to get portfolios: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/portfolios", response_model=PortfolioResponse)
async def create_portfolio(
    request: CreatePortfolioRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> PortfolioResponse:
    """创建新的投资组合"""
    try:
        service = await get_portfolio_service()
        
        # 创建组合数据
        portfolio_data = {
            'name': request.name,
            'description': request.description or '',
            'initial_capital': float(request.initial_capital),
            'portfolio_type': request.portfolio_type,
            'benchmark': request.benchmark,
            'user_id': current_user.get('user_id', 'default_user')
        }
        
        portfolio = await service.create_portfolio(portfolio_data)
        
        return PortfolioResponse(
            portfolio_id=portfolio.id,
            name=portfolio.name,
            total_value=portfolio.total_value,
            total_return=portfolio.total_return,
            status=portfolio.status.value,
            create_time=portfolio.created_at.isoformat()
        )
    except Exception as e:
        logger.error(f"Failed to create portfolio: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/portfolios/{portfolio_id}", response_model=PortfolioResponse)
async def get_portfolio_detail(
    portfolio_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> PortfolioResponse:
    """获取组合详情"""
    try:
        service = await get_portfolio_service()
        portfolio = await service.get_portfolio(portfolio_id)
        
        if not portfolio:
            raise HTTPException(status_code=404, detail="Portfolio not found")
        
        return PortfolioResponse(
            portfolio_id=portfolio.id,
            name=portfolio.name,
            total_value=portfolio.total_value,
            total_return=portfolio.total_return,
            status=portfolio.status.value,
            create_time=portfolio.created_at.isoformat()
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get portfolio detail: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/portfolios/{portfolio_id}/positions", response_model=List[PositionResponse])
async def get_portfolio_positions(
    portfolio_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[PositionResponse]:
    """获取组合持仓列表"""
    try:
        service = await get_portfolio_service()
        positions = await service.get_portfolio_positions(portfolio_id)
        
        return [
            PositionResponse(
                symbol=pos.symbol,
                quantity=pos.quantity,
                avg_cost=pos.avg_cost,
                current_price=pos.current_price,
                market_value=pos.market_value,
                unrealized_pnl=pos.unrealized_pnl,
                unrealized_pnl_pct=pos.unrealized_pnl_pct
            )
            for pos in positions
        ]
    except Exception as e:
        logger.error(f"Failed to get portfolio positions: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/portfolios/{portfolio_id}/optimize", response_model=Dict[str, Any])
async def optimize_portfolio(
    portfolio_id: str,
    request: OptimizationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """执行组合优化"""
    try:
        service = await get_portfolio_service()
        
        # 构建优化参数
        optimization_data = {
            'portfolio_id': portfolio_id,
            'optimization_type': OptimizationType(request.optimization_type),
            'symbols': request.symbols,
            'target_weights': request.target_weights or {}
        }
        
        allocation = await service.optimize_portfolio(optimization_data)
        
        return {
            'portfolio_id': allocation.portfolio_id,
            'optimization_type': allocation.optimization_type.value,
            'target_weights': {k: float(v) for k, v in allocation.target_weights.items()},
            'expected_return': float(allocation.expected_return) if allocation.expected_return else None,
            'expected_risk': float(allocation.expected_risk) if allocation.expected_risk else None,
            'allocation_date': allocation.allocation_date.isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to optimize portfolio: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/portfolios/{portfolio_id}/performance", response_model=PerformanceResponse)
async def get_portfolio_performance(
    portfolio_id: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> PerformanceResponse:
    """获取组合绩效分析"""
    try:
        service = await get_portfolio_service()
        
        # 构建绩效分析参数
        performance_data = {
            'portfolio_id': portfolio_id,
            'start_date': start_date,
            'end_date': end_date
        }
        
        performance = await service.analyze_performance(performance_data)
        
        return PerformanceResponse(
            portfolio_id=performance.portfolio_id,
            total_return=performance.total_return,
            annualized_return=performance.annualized_return,
            volatility=performance.volatility,
            sharpe_ratio=performance.sharpe_ratio,
            max_drawdown=performance.max_drawdown
        )
    except Exception as e:
        logger.error(f"Failed to get portfolio performance: {e}")
        raise HTTPException(status_code=500, detail=str(e))