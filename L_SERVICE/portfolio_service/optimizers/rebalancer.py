"""
Portfolio Rebalancer Implementation

Version: 1.0.0
Last Update: 2025-08-28
Author: Portfolio Service Team
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any
from decimal import Decimal
import asyncio
import logging
from datetime import datetime, timedelta

from L_SERVICE.portfolio_service.interfaces.portfolio_interfaces import IRebalancer
from L_SERVICE.portfolio_service.models.portfolio_models import (
    Portfolio, Position, Trade, Rebalancing,
    RebalancingTrigger, TradeType, TradeStatus
)
from L_SERVICE.base.decorators.service_decorators import (
    track_performance, handle_service_errors,
    with_caching, validate_inputs, with_rate_limiting
)


class Rebalancer(IRebalancer):
    """组合再平衡器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._rebalancing_cache = {}
        
        # 再平衡阈值配置
        self.threshold_config = {
            RebalancingTrigger.THRESHOLD: {
                'weight_deviation': 0.05,      # 权重偏离5%触发
                'drift_threshold': 0.03        # 漂移阈值3%
            },
            RebalancingTrigger.TIME_BASED: {
                'monthly': 30,
                'quarterly': 90,
                'semi_annual': 180,
                'annual': 365
            },
            RebalancingTrigger.VOLATILITY: {
                'vol_spike': 1.5,              # 波动率激增1.5倍
                'vol_threshold': 0.20          # 波动率超过20%
            },
            RebalancingTrigger.PERFORMANCE: {
                'drawdown_threshold': -0.10,   # 回撤超过10%
                'outperform_threshold': 0.05   # 跑赢基准5%
            }
        }
    
    @track_performance
    @handle_service_errors
    @validate_inputs
    async def should_rebalance(self,
                             portfolio: Portfolio,
                             current_allocation: Dict[str, Decimal],
                             target_allocation: Dict[str, Decimal],
                             trigger: RebalancingTrigger) -> bool:
        """判断是否需要再平衡"""
        
        try:
            if trigger == RebalancingTrigger.THRESHOLD:
                return await self._check_threshold_trigger(current_allocation, target_allocation)
            elif trigger == RebalancingTrigger.TIME_BASED:
                return await self._check_time_trigger(portfolio)
            elif trigger == RebalancingTrigger.VOLATILITY:
                return await self._check_volatility_trigger(portfolio)
            elif trigger == RebalancingTrigger.PERFORMANCE:
                return await self._check_performance_trigger(portfolio)
            else:
                return False
                
        except Exception as e:
            self.logger.error(f"再平衡触发判断失败: {str(e)}")
            return False
    
    async def _check_threshold_trigger(self,
                                     current_allocation: Dict[str, Decimal],
                                     target_allocation: Dict[str, Decimal]) -> bool:
        """检查阈值触发条件"""
        
        threshold = self.threshold_config[RebalancingTrigger.THRESHOLD]['weight_deviation']
        
        for asset in target_allocation:
            current_weight = float(current_allocation.get(asset, Decimal('0')))
            target_weight = float(target_allocation[asset])
            
            deviation = abs(current_weight - target_weight)
            if deviation > threshold:
                self.logger.info(f"阈值触发 - 资产: {asset}, 偏离: {deviation:.4f} > {threshold}")
                return True
        
        return False
    
    async def _check_time_trigger(self, portfolio: Portfolio) -> bool:
        """检查时间触发条件"""
        
        last_rebalance = portfolio.last_rebalance_date or portfolio.creation_date
        days_since_rebalance = (datetime.now() - last_rebalance).days
        
        frequency_map = {
            'weekly': 7,
            'monthly': 30,
            'quarterly': 90,
            'semi_annual': 180,
            'annual': 365
        }
        
        frequency = portfolio.rebalance_frequency
        threshold_days = frequency_map.get(frequency, 90)
        
        should_rebalance = days_since_rebalance >= threshold_days
        
        if should_rebalance:
            self.logger.info(f"时间触发 - 距离上次再平衡: {days_since_rebalance}天 >= {threshold_days}天")
        
        return should_rebalance
    
    async def _check_volatility_trigger(self, portfolio: Portfolio) -> bool:
        """检查波动率触发条件"""
        
        # 简化实现：这里需要从风险服务获取实时波动率数据
        # 实际实现中需要调用 risk_service.get_portfolio_volatility()
        current_volatility = 0.15  # 模拟当前波动率
        historical_volatility = 0.12  # 模拟历史平均波动率
        
        vol_spike = current_volatility / historical_volatility
        vol_threshold = self.threshold_config[RebalancingTrigger.VOLATILITY]['vol_spike']
        
        should_rebalance = vol_spike > vol_threshold
        
        if should_rebalance:
            self.logger.info(f"波动率触发 - 当前波动率激增: {vol_spike:.2f}倍 > {vol_threshold}倍")
        
        return should_rebalance
    
    async def _check_performance_trigger(self, portfolio: Portfolio) -> bool:
        """检查绩效触发条件"""
        
        # 简化实现：这里需要从绩效分析服务获取实时绩效数据
        # 实际实现中需要调用 performance_analyzer.get_current_performance()
        current_drawdown = -0.08  # 模拟当前回撤
        drawdown_threshold = self.threshold_config[RebalancingTrigger.PERFORMANCE]['drawdown_threshold']
        
        should_rebalance = current_drawdown < drawdown_threshold
        
        if should_rebalance:
            self.logger.info(f"绩效触发 - 当前回撤: {current_drawdown:.2%} < {drawdown_threshold:.2%}")
        
        return should_rebalance
    
    @track_performance
    @handle_service_errors
    @validate_inputs
    async def calculate_rebalancing_trades(self,
                                         portfolio_id: str,
                                         current_positions: List[Position],
                                         target_allocation: Dict[str, Decimal]) -> List[Trade]:
        """计算再平衡交易"""
        
        try:
            trades = []
            current_total_value = sum(pos.market_value for pos in current_positions)
            
            # 当前权重
            current_weights = {
                pos.symbol: pos.market_value / current_total_value 
                for pos in current_positions if current_total_value > 0
            }
            
            # 计算需要的交易
            for asset, target_weight in target_allocation.items():
                current_weight = current_weights.get(asset, Decimal('0'))
                weight_diff = target_weight - current_weight
                
                if abs(weight_diff) > Decimal('0.001'):  # 最小交易阈值0.1%
                    target_value = target_weight * current_total_value
                    current_value = current_weight * current_total_value
                    value_diff = target_value - current_value
                    
                    # 确定交易类型和数量
                    if weight_diff > 0:  # 需要买入
                        trade_type = TradeType.BUY
                        trade_quantity = value_diff  # 简化：假设价格为1
                    else:  # 需要卖出
                        trade_type = TradeType.SELL
                        trade_quantity = abs(value_diff)
                    
                    trade = Trade(
                        portfolio_id=portfolio_id,
                        symbol=asset,
                        trade_type=trade_type,
                        quantity=trade_quantity,
                        price=Decimal('0'),  # 将在执行时确定
                        trade_date=datetime.now(),
                        trade_status=TradeStatus.PENDING,
                        commission=Decimal('0'),
                        metadata={
                            'rebalancing_trade': True,
                            'target_weight': float(target_weight),
                            'current_weight': float(current_weight),
                            'weight_diff': float(weight_diff),
                            'value_diff': float(value_diff)
                        }
                    )
                    
                    trades.append(trade)
            
            # 按交易金额排序（大额交易优先）
            trades.sort(key=lambda t: float(t.quantity), reverse=True)
            
            self.logger.info(f"再平衡交易计算完成 - 组合: {portfolio_id}, 交易数量: {len(trades)}")
            
            return trades
            
        except Exception as e:
            self.logger.error(f"再平衡交易计算失败: {str(e)}")
            raise
    
    @track_performance
    @handle_service_errors
    @with_rate_limiting(max_calls=10, window_seconds=60)
    async def execute_rebalancing(self,
                                portfolio_id: str,
                                trades: List[Trade],
                                execution_settings: Dict[str, Any]) -> Rebalancing:
        """执行再平衡"""
        
        try:
            rebalancing_id = f"rebal_{portfolio_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # 执行设置
            batch_size = execution_settings.get('batch_size', 5)
            delay_between_batches = execution_settings.get('delay_seconds', 1)
            max_retries = execution_settings.get('max_retries', 3)
            
            executed_trades = []
            failed_trades = []
            total_cost = Decimal('0')
            
            # 分批执行交易
            for i in range(0, len(trades), batch_size):
                batch = trades[i:i + batch_size]
                
                # 并行执行批次内的交易
                batch_tasks = []
                for trade in batch:
                    task = asyncio.create_task(self._execute_single_trade(trade, max_retries))
                    batch_tasks.append(task)
                
                batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
                
                for trade, result in zip(batch, batch_results):
                    if isinstance(result, Exception):
                        trade.trade_status = TradeStatus.FAILED
                        trade.metadata['error'] = str(result)
                        failed_trades.append(trade)
                        self.logger.error(f"交易执行失败: {trade.symbol}, 错误: {result}")
                    else:
                        executed_trade = result
                        executed_trades.append(executed_trade)
                        total_cost += executed_trade.commission
                
                # 批次间延迟
                if i + batch_size < len(trades):
                    await asyncio.sleep(delay_between_batches)
            
            # 创建再平衡记录
            success_rate = len(executed_trades) / len(trades) if trades else 0
            
            rebalancing = Rebalancing(
                id=rebalancing_id,
                portfolio_id=portfolio_id,
                rebalance_date=datetime.now(),
                trigger_reason=execution_settings.get('trigger_reason', 'manual'),
                trades=executed_trades + failed_trades,
                execution_cost=total_cost,
                execution_time=datetime.now(),
                success_rate=Decimal(str(success_rate)),
                metadata={
                    'total_trades': len(trades),
                    'successful_trades': len(executed_trades),
                    'failed_trades': len(failed_trades),
                    'batch_size': batch_size,
                    'execution_duration': (datetime.now() - datetime.now()).total_seconds(),
                    'average_commission': float(total_cost / len(executed_trades)) if executed_trades else 0
                }
            )
            
            self.logger.info(f"再平衡执行完成 - 组合: {portfolio_id}, 成功率: {success_rate:.2%}, "
                           f"总成本: {total_cost}")
            
            return rebalancing
            
        except Exception as e:
            self.logger.error(f"再平衡执行失败: {str(e)}")
            raise
    
    async def _execute_single_trade(self, trade: Trade, max_retries: int = 3) -> Trade:
        """执行单笔交易"""
        
        for attempt in range(max_retries):
            try:
                # 模拟交易执行
                # 实际实现中需要调用交易服务
                await asyncio.sleep(0.1)  # 模拟执行延迟
                
                # 模拟成功执行
                executed_price = Decimal('10.50')  # 模拟执行价格
                commission = trade.quantity * Decimal('0.001')  # 0.1%手续费
                
                trade.price = executed_price
                trade.commission = commission
                trade.trade_status = TradeStatus.FILLED
                trade.execution_time = datetime.now()
                trade.metadata.update({
                    'execution_attempts': attempt + 1,
                    'execution_method': 'market_order',
                    'slippage': 0.001  # 模拟滑点
                })
                
                return trade
                
            except Exception as e:
                if attempt == max_retries - 1:
                    raise e
                
                # 指数退避重试
                await asyncio.sleep(2 ** attempt)
    
    @track_performance
    @handle_service_errors
    async def optimize_rebalancing_timing(self,
                                        portfolio_id: str,
                                        market_conditions: Dict[str, Any]) -> datetime:
        """优化再平衡时机"""
        
        try:
            current_time = datetime.now()
            
            # 市场条件分析
            volatility = float(market_conditions.get('volatility', 0.15))
            liquidity = float(market_conditions.get('liquidity', 0.8))
            spread = float(market_conditions.get('bid_ask_spread', 0.001))
            
            # 时间因素
            hour = current_time.hour
            minute = current_time.minute
            weekday = current_time.weekday()
            
            # 计算最优时机评分
            timing_score = 1.0
            
            # 交易时段评分
            if 9 <= hour <= 11 or 13 <= hour <= 14:  # 开盘和收盘前
                timing_score *= 0.8  # 波动性较高
            elif 10 <= hour <= 11 or 14 <= hour <= 15:  # 相对稳定时段
                timing_score *= 1.2
            
            # 流动性评分
            timing_score *= liquidity
            
            # 波动率评分（低波动率更好）
            timing_score *= (1 - min(volatility, 0.5))
            
            # 价差评分（小价差更好）
            timing_score *= (1 - min(spread, 0.01) * 100)
            
            # 避开周五收盘
            if weekday == 4 and hour >= 14:  # 周五下午
                timing_score *= 0.6
            
            # 如果当前时机评分较低，建议延迟
            if timing_score < 0.7:
                # 寻找下一个较好的时机
                if hour < 10:  # 上午早期，建议10:30
                    optimal_time = current_time.replace(hour=10, minute=30, second=0, microsecond=0)
                elif hour < 14:  # 中午，建议14:30
                    optimal_time = current_time.replace(hour=14, minute=30, second=0, microsecond=0)
                else:  # 下午晚期，建议次日10:30
                    next_day = current_time + timedelta(days=1)
                    optimal_time = next_day.replace(hour=10, minute=30, second=0, microsecond=0)
                    
                    # 如果次日是周末，推到下周一
                    if optimal_time.weekday() >= 5:
                        days_to_monday = 7 - optimal_time.weekday()
                        optimal_time += timedelta(days=days_to_monday)
            else:
                # 当前时机较好，建议立即执行
                optimal_time = current_time + timedelta(minutes=5)  # 5分钟后执行
            
            self.logger.info(f"再平衡时机优化 - 当前评分: {timing_score:.3f}, "
                           f"建议时间: {optimal_time.strftime('%Y-%m-%d %H:%M')}")
            
            return optimal_time
            
        except Exception as e:
            self.logger.error(f"再平衡时机优化失败: {str(e)}")
            return datetime.now() + timedelta(hours=1)  # 默认1小时后
    
    async def calculate_rebalancing_cost(self,
                                       trades: List[Trade],
                                       market_data: Dict[str, Any]) -> Dict[str, Decimal]:
        """计算再平衡成本"""
        
        try:
            total_commission = Decimal('0')
            total_spread_cost = Decimal('0')
            total_market_impact = Decimal('0')
            
            for trade in trades:
                symbol = trade.symbol
                quantity = trade.quantity
                
                # 手续费成本
                commission_rate = Decimal('0.001')  # 0.1%
                commission = quantity * commission_rate
                total_commission += commission
                
                # 买卖价差成本
                spread = Decimal(str(market_data.get(f'{symbol}_spread', 0.001)))
                spread_cost = quantity * spread * Decimal('0.5')
                total_spread_cost += spread_cost
                
                # 市场冲击成本（简化模型）
                daily_volume = Decimal(str(market_data.get(f'{symbol}_volume', 1000000)))
                participation_rate = quantity / daily_volume if daily_volume > 0 else Decimal('0')
                market_impact = quantity * participation_rate * Decimal('0.01')  # 简化冲击函数
                total_market_impact += market_impact
            
            total_cost = total_commission + total_spread_cost + total_market_impact
            
            return {
                'total_cost': total_cost,
                'commission_cost': total_commission,
                'spread_cost': total_spread_cost,
                'market_impact_cost': total_market_impact,
                'cost_ratio': total_cost / sum(trade.quantity for trade in trades) if trades else Decimal('0')
            }
            
        except Exception as e:
            self.logger.error(f"再平衡成本计算失败: {str(e)}")
            return {'total_cost': Decimal('0')}
    
    async def optimize_trade_execution(self,
                                     trades: List[Trade],
                                     execution_constraints: Dict[str, Any]) -> List[Trade]:
        """优化交易执行顺序和方式"""
        
        try:
            # 交易优先级评分
            def calculate_priority(trade: Trade) -> float:
                score = 0.0
                
                # 交易金额权重
                amount = float(trade.quantity)
                score += min(amount / 100000, 1.0) * 0.3  # 大额交易优先
                
                # 流动性权重
                liquidity = execution_constraints.get(f'{trade.symbol}_liquidity', 0.8)
                score += liquidity * 0.3
                
                # 紧急程度
                urgency = execution_constraints.get('urgency', 0.5)
                score += urgency * 0.2
                
                # 价格敏感性
                price_sensitivity = execution_constraints.get(f'{trade.symbol}_price_sensitivity', 0.5)
                score += (1 - price_sensitivity) * 0.2  # 价格不敏感的优先
                
                return score
            
            # 按优先级排序
            optimized_trades = sorted(trades, key=calculate_priority, reverse=True)
            
            # 添加执行建议
            for i, trade in enumerate(optimized_trades):
                trade.metadata.update({
                    'execution_order': i + 1,
                    'priority_score': calculate_priority(trade),
                    'recommended_execution_type': self._get_execution_type(trade, execution_constraints)
                })
            
            self.logger.info(f"交易执行优化完成 - 交易数量: {len(optimized_trades)}")
            
            return optimized_trades
            
        except Exception as e:
            self.logger.error(f"交易执行优化失败: {str(e)}")
            return trades
    
    def _get_execution_type(self, trade: Trade, constraints: Dict[str, Any]) -> str:
        """确定最优执行方式"""
        
        amount = float(trade.quantity)
        liquidity = constraints.get(f'{trade.symbol}_liquidity', 0.8)
        
        if amount > 100000 and liquidity < 0.5:
            return "TWAP"  # 时间加权平均价格
        elif amount > 50000:
            return "VWAP"  # 成交量加权平均价格
        else:
            return "MARKET"  # 市价单