"""
Position Manager Implementation

Version: 1.0.0
Last Update: 2025-08-28
Author: Portfolio Service Team
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any
from decimal import Decimal, ROUND_HALF_UP
import asyncio
import logging
from datetime import datetime
import uuid

from L_SERVICE.portfolio_service.interfaces.portfolio_interfaces import IPositionManager
from L_SERVICE.portfolio_service.models.portfolio_models import Position, PositionType
from L_SERVICE.base.decorators.service_decorators import (
    track_performance, handle_service_errors,
    with_caching, validate_inputs, with_rate_limiting
)


class PositionManager(IPositionManager):
    """持仓管理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._position_cache = {}
        self._price_cache = {}
        
        # 持仓管理配置
        self.config = {
            'min_position_value': Decimal('1000'),      # 最小持仓价值
            'position_precision': 2,                    # 持仓数量精度
            'commission_rate': Decimal('0.001'),        # 默认手续费率
            'max_position_concentration': Decimal('0.1') # 单一持仓最大占比
        }
    
    @track_performance
    @handle_service_errors
    @validate_inputs
    @with_rate_limiting(max_calls=200, window_seconds=60)
    async def add_position(self,
                         portfolio_id: str,
                         symbol: str,
                         quantity: Decimal,
                         avg_price: Decimal,
                         position_type: str = "long") -> Position:
        """添加持仓"""
        
        try:
            # 验证输入
            if quantity <= 0:
                raise ValueError("持仓数量必须大于0")
            if avg_price <= 0:
                raise ValueError("持仓价格必须大于0")
            
            # 精确化持仓数量
            precision = self.config['position_precision']
            quantity = quantity.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            
            # 计算持仓价值
            market_value = quantity * avg_price
            
            # 验证最小持仓价值
            if market_value < self.config['min_position_value']:
                raise ValueError(f"持仓价值 {market_value} 小于最小要求 {self.config['min_position_value']}")
            
            # 创建持仓对象
            position = Position(
                id=str(uuid.uuid4()),
                portfolio_id=portfolio_id,
                symbol=symbol,
                quantity=quantity,
                avg_price=avg_price,
                current_price=avg_price,  # 初始时等于买入价
                market_value=market_value,
                unrealized_pnl=Decimal('0'),
                realized_pnl=Decimal('0'),
                position_type=PositionType.LONG if position_type.lower() == "long" else PositionType.SHORT,
                open_date=datetime.now(),
                last_update=datetime.now(),
                metadata={
                    'creation_method': 'manual_add',
                    'initial_cost': float(market_value),
                    'commission_paid': float(market_value * self.config['commission_rate']),
                    'position_version': 1
                }
            )
            
            # 缓存持仓
            cache_key = f"{portfolio_id}_{symbol}"
            self._position_cache[cache_key] = position
            
            self.logger.info(f"持仓添加成功 - 组合: {portfolio_id}, 股票: {symbol}, "
                           f"数量: {quantity}, 价值: {market_value}")
            
            return position
            
        except Exception as e:
            self.logger.error(f"添加持仓失败: {str(e)}")
            raise
    
    @track_performance
    @handle_service_errors
    @validate_inputs
    async def update_position(self,
                            portfolio_id: str,
                            symbol: str,
                            quantity_change: Decimal,
                            price: Decimal,
                            transaction_type: str) -> Position:
        """更新持仓"""
        
        try:
            cache_key = f"{portfolio_id}_{symbol}"
            
            # 获取现有持仓
            if cache_key not in self._position_cache:
                raise ValueError(f"未找到持仓: {portfolio_id}_{symbol}")
            
            position = self._position_cache[cache_key]
            
            # 记录交易前状态
            old_quantity = position.quantity
            old_avg_price = position.avg_price
            old_market_value = position.market_value
            
            if transaction_type.lower() == "buy":
                # 买入操作
                total_cost = old_quantity * old_avg_price + quantity_change * price
                new_quantity = old_quantity + quantity_change
                new_avg_price = total_cost / new_quantity if new_quantity > 0 else Decimal('0')
                
            elif transaction_type.lower() == "sell":
                # 卖出操作
                if quantity_change > old_quantity:
                    raise ValueError(f"卖出数量 {quantity_change} 超过持仓数量 {old_quantity}")
                
                # 计算实现盈亏
                realized_pnl = (price - old_avg_price) * quantity_change
                position.realized_pnl += realized_pnl
                
                new_quantity = old_quantity - quantity_change
                new_avg_price = old_avg_price  # 卖出不改变平均成本
                
            else:
                raise ValueError(f"不支持的交易类型: {transaction_type}")
            
            # 更新持仓
            position.quantity = new_quantity.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            position.avg_price = new_avg_price.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            position.current_price = price
            position.market_value = position.quantity * price
            position.last_update = datetime.now()
            
            # 计算未实现盈亏
            if position.quantity > 0:
                position.unrealized_pnl = (price - position.avg_price) * position.quantity
            else:
                position.unrealized_pnl = Decimal('0')
            
            # 更新元数据
            position.metadata.update({
                'last_transaction_type': transaction_type,
                'last_transaction_quantity': float(quantity_change),
                'last_transaction_price': float(price),
                'last_transaction_date': datetime.now().isoformat(),
                'position_version': position.metadata.get('position_version', 1) + 1,
                'price_change_pct': float((price - old_avg_price) / old_avg_price) if old_avg_price > 0 else 0
            })
            
            # 如果持仓清零，标记为已平仓
            if position.quantity == 0:
                position.close_date = datetime.now()
                position.close_price = price
                # 从缓存中移除
                del self._position_cache[cache_key]
            
            self.logger.info(f"持仓更新成功 - {transaction_type}: {symbol}, "
                           f"数量变化: {quantity_change}, 新数量: {position.quantity}")
            
            return position
            
        except Exception as e:
            self.logger.error(f"更新持仓失败: {str(e)}")
            raise
    
    @track_performance
    @handle_service_errors
    @validate_inputs
    async def close_position(self,
                           portfolio_id: str,
                           symbol: str,
                           close_price: Decimal,
                           close_reason: str) -> Position:
        """平仓"""
        
        try:
            cache_key = f"{portfolio_id}_{symbol}"
            
            if cache_key not in self._position_cache:
                raise ValueError(f"未找到持仓: {portfolio_id}_{symbol}")
            
            position = self._position_cache[cache_key]
            
            if position.quantity <= 0:
                raise ValueError(f"持仓已平仓或数量为0")
            
            # 计算实现盈亏
            realized_pnl = (close_price - position.avg_price) * position.quantity
            position.realized_pnl += realized_pnl
            
            # 记录平仓信息
            position.close_date = datetime.now()
            position.close_price = close_price
            position.current_price = close_price
            position.market_value = Decimal('0')
            position.unrealized_pnl = Decimal('0')
            position.last_update = datetime.now()
            
            # 更新元数据
            position.metadata.update({
                'close_reason': close_reason,
                'close_method': 'manual',
                'holding_period_days': (datetime.now() - position.open_date).days,
                'total_return': float(realized_pnl),
                'total_return_pct': float(realized_pnl / (position.avg_price * position.quantity)) if position.avg_price > 0 else 0,
                'final_position_version': position.metadata.get('position_version', 1)
            })
            
            # 平仓后数量置零
            old_quantity = position.quantity
            position.quantity = Decimal('0')
            
            # 从活跃缓存中移除
            del self._position_cache[cache_key]
            
            self.logger.info(f"持仓平仓成功 - 组合: {portfolio_id}, 股票: {symbol}, "
                           f"数量: {old_quantity}, 实现盈亏: {realized_pnl}, 原因: {close_reason}")
            
            return position
            
        except Exception as e:
            self.logger.error(f"平仓失败: {str(e)}")
            raise
    
    @track_performance
    @handle_service_errors
    @with_caching(ttl_seconds=30)
    async def calculate_position_pnl(self,
                                   position: Position,
                                   current_price: Decimal) -> Dict[str, Decimal]:
        """计算持仓盈亏"""
        
        try:
            if position.quantity <= 0:
                return {
                    'unrealized_pnl': Decimal('0'),
                    'unrealized_pnl_pct': Decimal('0'),
                    'total_pnl': position.realized_pnl,
                    'current_value': Decimal('0'),
                    'cost_basis': Decimal('0')
                }
            
            # 成本基础
            cost_basis = position.avg_price * position.quantity
            
            # 当前市值
            current_value = current_price * position.quantity
            
            # 未实现盈亏
            unrealized_pnl = current_value - cost_basis
            unrealized_pnl_pct = unrealized_pnl / cost_basis if cost_basis > 0 else Decimal('0')
            
            # 总盈亏
            total_pnl = position.realized_pnl + unrealized_pnl
            
            # 更新持仓的当前价格和市值
            position.current_price = current_price
            position.market_value = current_value
            position.unrealized_pnl = unrealized_pnl
            position.last_update = datetime.now()
            
            return {
                'unrealized_pnl': unrealized_pnl,
                'unrealized_pnl_pct': unrealized_pnl_pct,
                'total_pnl': total_pnl,
                'current_value': current_value,
                'cost_basis': cost_basis,
                'price_change': current_price - position.avg_price,
                'price_change_pct': (current_price - position.avg_price) / position.avg_price if position.avg_price > 0 else Decimal('0')
            }
            
        except Exception as e:
            self.logger.error(f"盈亏计算失败: {str(e)}")
            return {'unrealized_pnl': Decimal('0'), 'total_pnl': Decimal('0')}
    
    @track_performance
    @handle_service_errors
    async def get_position_risk_metrics(self,
                                      position: Position,
                                      market_data: Dict[str, Any]) -> Dict[str, Any]:
        """获取持仓风险指标"""
        
        try:
            symbol = position.symbol
            
            # 基础风险指标
            position_value = float(position.market_value)
            
            # 波动率风险
            volatility = float(market_data.get(f'{symbol}_volatility', 0.25))
            var_1day = position_value * volatility / np.sqrt(252)  # 1日VaR
            var_10day = position_value * volatility / np.sqrt(252) * np.sqrt(10)  # 10日VaR
            
            # 流动性风险
            daily_volume = float(market_data.get(f'{symbol}_avg_volume', 1000000))
            position_volume = float(position.quantity)
            liquidity_ratio = position_volume / daily_volume if daily_volume > 0 else 0
            
            # 流动性风险评级
            if liquidity_ratio < 0.01:
                liquidity_risk = "低"
            elif liquidity_ratio < 0.05:
                liquidity_risk = "中"
            else:
                liquidity_risk = "高"
            
            # 集中度风险
            portfolio_total_value = float(market_data.get('portfolio_total_value', position_value))
            concentration = position_value / portfolio_total_value if portfolio_total_value > 0 else 0
            
            # Beta风险
            beta = float(market_data.get(f'{symbol}_beta', 1.0))
            systematic_risk = abs(beta - 1.0)  # 系统性风险偏离程度
            
            # 价格风险指标
            current_price = float(position.current_price)
            avg_price = float(position.avg_price)
            
            # 支撑位和阻力位分析
            support_level = float(market_data.get(f'{symbol}_support', current_price * 0.9))
            resistance_level = float(market_data.get(f'{symbol}_resistance', current_price * 1.1))
            
            # 距离支撑位的风险
            support_distance = (current_price - support_level) / current_price if current_price > 0 else 0
            resistance_distance = (resistance_level - current_price) / current_price if current_price > 0 else 0
            
            # 持仓时间风险
            holding_days = (datetime.now() - position.open_date).days
            time_risk_factor = min(holding_days / 365, 1.0)  # 持有时间风险因子
            
            risk_metrics = {
                # 价格风险
                'price_volatility': volatility,
                'var_1day': Decimal(str(var_1day)),
                'var_10day': Decimal(str(var_10day)),
                'beta': Decimal(str(beta)),
                'systematic_risk': Decimal(str(systematic_risk)),
                
                # 流动性风险
                'liquidity_ratio': Decimal(str(liquidity_ratio)),
                'liquidity_risk_level': liquidity_risk,
                'estimated_liquidation_days': max(1, int(liquidity_ratio * 10)),
                
                # 集中度风险
                'portfolio_concentration': Decimal(str(concentration)),
                'concentration_risk_level': "高" if concentration > 0.1 else "中" if concentration > 0.05 else "低",
                
                # 技术风险
                'support_distance': Decimal(str(support_distance)),
                'resistance_distance': Decimal(str(resistance_distance)),
                'support_level': Decimal(str(support_level)),
                'resistance_level': Decimal(str(resistance_level)),
                
                # 时间风险
                'holding_period_days': holding_days,
                'time_risk_factor': Decimal(str(time_risk_factor)),
                
                # 综合风险评分 (0-100)
                'risk_score': await self._calculate_composite_risk_score(
                    volatility, liquidity_ratio, concentration, systematic_risk, support_distance
                )
            }
            
            return risk_metrics
            
        except Exception as e:
            self.logger.error(f"持仓风险指标计算失败: {str(e)}")
            return {}
    
    async def _calculate_composite_risk_score(self,
                                            volatility: float,
                                            liquidity_ratio: float,
                                            concentration: float,
                                            systematic_risk: float,
                                            support_distance: float) -> Decimal:
        """计算综合风险评分"""
        
        try:
            # 各维度风险评分 (0-100，越高越危险)
            volatility_score = min(volatility * 250, 100)  # 波动率评分
            liquidity_score = min(liquidity_ratio * 200, 100)  # 流动性评分
            concentration_score = min(concentration * 500, 100)  # 集中度评分
            beta_score = min(systematic_risk * 100, 100)  # Beta偏离评分
            technical_score = max(0, (0.1 - support_distance) * 1000)  # 技术位置评分
            
            # 加权综合评分
            weights = {
                'volatility': 0.25,
                'liquidity': 0.20,
                'concentration': 0.25,
                'beta': 0.15,
                'technical': 0.15
            }
            
            composite_score = (
                volatility_score * weights['volatility'] +
                liquidity_score * weights['liquidity'] + 
                concentration_score * weights['concentration'] +
                beta_score * weights['beta'] +
                technical_score * weights['technical']
            )
            
            return Decimal(str(min(composite_score, 100)))
            
        except Exception as e:
            self.logger.error(f"综合风险评分计算失败: {str(e)}")
            return Decimal('50')  # 默认中等风险
    
    async def batch_update_positions(self,
                                   portfolio_id: str,
                                   price_updates: Dict[str, Decimal]) -> List[Position]:
        """批量更新持仓价格"""
        
        try:
            updated_positions = []
            
            for symbol, current_price in price_updates.items():
                cache_key = f"{portfolio_id}_{symbol}"
                
                if cache_key in self._position_cache:
                    position = self._position_cache[cache_key]
                    
                    # 更新价格和市值
                    position.current_price = current_price
                    position.market_value = position.quantity * current_price
                    
                    # 重新计算未实现盈亏
                    if position.quantity > 0:
                        position.unrealized_pnl = (current_price - position.avg_price) * position.quantity
                    
                    position.last_update = datetime.now()
                    updated_positions.append(position)
            
            self.logger.info(f"批量更新持仓价格 - 组合: {portfolio_id}, 更新数量: {len(updated_positions)}")
            
            return updated_positions
            
        except Exception as e:
            self.logger.error(f"批量更新持仓失败: {str(e)}")
            return []
    
    async def get_portfolio_positions_summary(self,
                                            portfolio_id: str) -> Dict[str, Any]:
        """获取组合持仓汇总"""
        
        try:
            portfolio_positions = [
                pos for key, pos in self._position_cache.items() 
                if key.startswith(f"{portfolio_id}_") and pos.quantity > 0
            ]
            
            if not portfolio_positions:
                return {
                    'total_positions': 0,
                    'total_market_value': Decimal('0'),
                    'total_unrealized_pnl': Decimal('0'),
                    'total_realized_pnl': Decimal('0')
                }
            
            # 汇总统计
            total_market_value = sum(pos.market_value for pos in portfolio_positions)
            total_unrealized_pnl = sum(pos.unrealized_pnl for pos in portfolio_positions)
            total_realized_pnl = sum(pos.realized_pnl for pos in portfolio_positions)
            
            # 按行业分类统计
            sector_allocation = {}
            # 按市值分类统计
            large_cap_value = Decimal('0')
            mid_cap_value = Decimal('0') 
            small_cap_value = Decimal('0')
            
            top_positions = sorted(portfolio_positions, 
                                 key=lambda x: x.market_value, reverse=True)[:10]
            
            summary = {
                'total_positions': len(portfolio_positions),
                'total_market_value': total_market_value,
                'total_unrealized_pnl': total_unrealized_pnl,
                'total_realized_pnl': total_realized_pnl,
                'total_pnl': total_realized_pnl + total_unrealized_pnl,
                'top_positions': [
                    {
                        'symbol': pos.symbol,
                        'market_value': pos.market_value,
                        'weight': pos.market_value / total_market_value if total_market_value > 0 else Decimal('0'),
                        'unrealized_pnl': pos.unrealized_pnl,
                        'unrealized_pnl_pct': pos.unrealized_pnl / (pos.avg_price * pos.quantity) if pos.avg_price * pos.quantity > 0 else Decimal('0')
                    }
                    for pos in top_positions
                ],
                'sector_allocation': sector_allocation,
                'avg_holding_days': np.mean([(datetime.now() - pos.open_date).days for pos in portfolio_positions]) if portfolio_positions else 0,
                'positions_in_profit': len([pos for pos in portfolio_positions if pos.unrealized_pnl > 0]),
                'positions_in_loss': len([pos for pos in portfolio_positions if pos.unrealized_pnl < 0])
            }
            
            return summary
            
        except Exception as e:
            self.logger.error(f"持仓汇总计算失败: {str(e)}")
            return {}