"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: FinRL单资产交易环境实现
Dependencies: gym, numpy, pandas, base_env
Status: Production Ready

Description:
    单资产交易环境实现，支持单只股票的买卖交易。实现完整的交易逻辑、
    仓位管理、风险控制和奖励计算，适用于单股票强化学习训练。

Change History:
- v1.0 (2025-08-29): 初始版本，实现单资产交易环境
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Union
import logging
from datetime import datetime
import math

from L_ADAPTER.strategy_adapters.finrl_adapter.environments.base_env import TradingEnvironment, TradingConfig, PortfolioState
from L_ADAPTER.base.exceptions.adapter_exceptions import EnvironmentError

logger = logging.getLogger(__name__)


class SingleAssetTradingEnv(TradingEnvironment):
    """单资产交易环境"""
    
    def __init__(self, config: TradingConfig, data: pd.DataFrame, symbol: str = "STOCK"):
        super().__init__(config, data, symbol)
        
        # 单资产特有状态
        self.current_position = 0.0  # 当前持仓数量
        self.position_cost_basis = 0.0  # 持仓成本基准
        self.last_trade_price = 0.0  # 上次交易价格
        
        # 交易统计
        self.buy_trades = 0
        self.sell_trades = 0
        self.hold_periods = 0
        
        logger.info(f"Single asset trading environment initialized for {symbol}")
    
    def reset(self) -> np.ndarray:
        """重置环境"""
        # 调用父类重置
        observation = super().reset()
        
        # 重置单资产特有状态
        self.current_position = 0.0
        self.position_cost_basis = 0.0
        self.last_trade_price = 0.0
        
        # 重置交易统计
        self.buy_trades = 0
        self.sell_trades = 0
        self.hold_periods = 0
        
        return observation
    
    def _execute_trade(self, action: float) -> Dict[str, Any]:
        """执行交易"""
        current_price = self.data.iloc[self.current_step]['close']
        trade_info = {
            'traded': False,
            'action': action,
            'price': current_price,
            'quantity': 0.0,
            'cost': 0.0,
            'position_before': self.current_position,
            'position_after': self.current_position,
            'trade_type': 'HOLD'
        }
        
        # 计算目标仓位
        if self.config.action_type == "discrete":
            target_position_ratio = action
        else:
            # 连续动作：action表示目标仓位比例
            target_position_ratio = action
        
        # 计算目标仓位价值
        target_position_value = target_position_ratio * self.portfolio.total_value
        current_position_value = self.current_position * current_price
        
        # 计算需要交易的数量
        trade_value = target_position_value - current_position_value
        
        # 检查是否需要交易（设置最小交易阈值避免频繁小额交易）
        min_trade_value = self.portfolio.total_value * 0.01  # 最小交易1%
        if abs(trade_value) < min_trade_value:
            self.hold_periods += 1
            return trade_info
        
        # 计算交易数量
        if trade_value > 0:
            # 买入
            available_cash = self.portfolio.cash
            max_trade_value = available_cash / (1 + self.config.transaction_cost)
            actual_trade_value = min(trade_value, max_trade_value)
            
            if actual_trade_value > min_trade_value:
                quantity = actual_trade_value / current_price
                cost = quantity * current_price * (1 + self.config.transaction_cost)
                
                # 检查资金是否足够
                if cost <= self.portfolio.cash:
                    self.current_position += quantity
                    self.portfolio.cash -= cost
                    
                    # 更新成本基准
                    if self.current_position > 0:
                        total_cost = (self.position_cost_basis * (self.current_position - quantity) + 
                                     current_price * quantity)
                        self.position_cost_basis = total_cost / self.current_position
                    
                    self.buy_trades += 1
                    self.total_trades += 1
                    
                    trade_info.update({
                        'traded': True,
                        'quantity': quantity,
                        'cost': cost,
                        'position_after': self.current_position,
                        'trade_type': 'BUY'
                    })
                    
                    logger.debug(f"BUY: {quantity:.2f} shares at {current_price:.2f}, cost: {cost:.2f}")
        
        else:
            # 卖出
            sell_quantity = min(abs(trade_value) / current_price, self.current_position)
            
            if sell_quantity > 0:
                proceeds = sell_quantity * current_price * (1 - self.config.transaction_cost)
                
                self.current_position -= sell_quantity
                self.portfolio.cash += proceeds
                
                # 计算已实现损益
                if self.position_cost_basis > 0:
                    realized_pnl = sell_quantity * (current_price - self.position_cost_basis)
                    self.portfolio.realized_pnl += realized_pnl
                    
                    # 检查是否盈利交易
                    if realized_pnl > 0:
                        self.winning_trades += 1
                
                self.sell_trades += 1
                self.total_trades += 1
                
                trade_info.update({
                    'traded': True,
                    'quantity': -sell_quantity,  # 负数表示卖出
                    'cost': -proceeds,           # 负数表示获得资金
                    'position_after': self.current_position,
                    'trade_type': 'SELL'
                })
                
                logger.debug(f"SELL: {sell_quantity:.2f} shares at {current_price:.2f}, proceeds: {proceeds:.2f}")
        
        self.last_trade_price = current_price
        return trade_info
    
    def _update_portfolio(self):
        """更新投资组合"""
        current_price = self.data.iloc[self.current_step]['close']
        
        # 更新持仓价值
        position_value = self.current_position * current_price
        self.portfolio.positions[self.symbol] = position_value
        
        # 计算未实现损益
        if self.current_position > 0 and self.position_cost_basis > 0:
            self.portfolio.unrealized_pnl = self.current_position * (current_price - self.position_cost_basis)
        else:
            self.portfolio.unrealized_pnl = 0.0
        
        # 更新总价值
        self.portfolio.total_value = self.portfolio.cash + position_value
    
    def _calculate_reward(self, action: float, trade_info: Dict[str, Any]) -> float:
        """计算奖励"""
        current_price = self.data.iloc[self.current_step]['close']
        
        # 基础收益奖励
        portfolio_return = 0.0
        if len(self.balance_history) >= 2:
            portfolio_return = (self.portfolio.total_value - self.balance_history[-1]) / self.balance_history[-1]
        
        # 市场收益（基准）
        market_return = 0.0
        if self.current_step > self.start_step:
            prev_price = self.data.iloc[self.current_step - 1]['close']
            market_return = (current_price - prev_price) / prev_price
        
        # 超额收益奖励
        excess_return = portfolio_return - market_return
        reward = excess_return * self.config.reward_scaling
        
        # 风险调整奖励
        if len(self.balance_history) >= 10:
            returns = np.diff(self.balance_history[-10:]) / self.balance_history[-10:-1]
            volatility = np.std(returns) + 1e-8
            sharpe_component = portfolio_return / volatility
            reward += sharpe_component * 0.1
        
        # 交易成本惩罚
        if trade_info['traded']:
            transaction_penalty = abs(trade_info['cost']) / self.portfolio.total_value * 0.1
            reward -= transaction_penalty
        
        # 持仓奖励/惩罚
        position_ratio = (self.current_position * current_price) / self.portfolio.total_value if self.portfolio.total_value > 0 else 0
        
        # 趋势跟随奖励
        if self.current_step >= self.start_step + 5:
            # 计算短期趋势
            recent_prices = self.data['close'].iloc[self.current_step-4:self.current_step+1]
            price_trend = (recent_prices.iloc[-1] - recent_prices.iloc[0]) / recent_prices.iloc[0]
            
            # 如果持仓方向与趋势一致，给予奖励
            if (position_ratio > 0.1 and price_trend > 0) or (position_ratio < 0.1 and price_trend < 0):
                reward += abs(price_trend) * position_ratio * 0.05
        
        # 回撤惩罚
        if self.max_drawdown > 0.1:  # 回撤超过10%时惩罚
            drawdown_penalty = (self.max_drawdown - 0.1) * 2.0
            reward -= drawdown_penalty
        
        # 长期持有奖励（减少过度交易）
        if not trade_info['traded']:
            reward += 0.001  # 小额持有奖励
        
        # 盈利交易奖励
        if trade_info['trade_type'] == 'SELL' and 'realized_pnl' in trade_info:
            if trade_info.get('realized_pnl', 0) > 0:
                reward += 0.01
        
        # 确保奖励在合理范围内
        reward = np.clip(reward, -1.0, 1.0)
        
        return reward
    
    def _get_position_info(self) -> Dict[str, Any]:
        """获取持仓信息"""
        current_price = self.data.iloc[self.current_step]['close']
        position_value = self.current_position * current_price
        position_ratio = position_value / self.portfolio.total_value if self.portfolio.total_value > 0 else 0
        
        return {
            'position_shares': self.current_position,
            'position_value': position_value,
            'position_ratio': position_ratio,
            'cost_basis': self.position_cost_basis,
            'unrealized_pnl': self.portfolio.unrealized_pnl,
            'unrealized_return': (current_price - self.position_cost_basis) / self.position_cost_basis if self.position_cost_basis > 0 else 0
        }
    
    def _get_info(self, trade_info: Dict[str, Any]) -> Dict[str, Any]:
        """获取环境信息"""
        info = super()._get_info(trade_info)
        
        # 添加单资产特有信息
        position_info = self._get_position_info()
        info.update(position_info)
        
        # 添加交易统计
        info.update({
            'buy_trades': self.buy_trades,
            'sell_trades': self.sell_trades,
            'hold_periods': self.hold_periods,
            'trade_frequency': self.total_trades / max(self.current_step - self.start_step + 1, 1)
        })
        
        return info
    
    def get_detailed_stats(self) -> Dict[str, Any]:
        """获取详细统计信息"""
        stats = self.get_portfolio_stats()
        
        # 添加交易统计
        total_periods = self.current_step - self.start_step + 1 if self.current_step > self.start_step else 1
        
        stats.update({
            'buy_trades': self.buy_trades,
            'sell_trades': self.sell_trades,
            'hold_periods': self.hold_periods,
            'trade_frequency': self.total_trades / total_periods,
            'avg_hold_period': self.hold_periods / max(self.total_trades, 1),
            'final_position': self.current_position,
            'final_position_value': self.current_position * self.data.iloc[self.current_step]['close'] if self.current_step < len(self.data) else 0,
            'unrealized_pnl': self.portfolio.unrealized_pnl,
            'realized_pnl': self.portfolio.realized_pnl,
            'total_pnl': self.portfolio.unrealized_pnl + self.portfolio.realized_pnl
        })
        
        # 计算交易效率指标
        if self.total_trades > 0:
            avg_trade_size = (self.portfolio.total_value - self.initial_balance) / self.total_trades
            stats['avg_trade_impact'] = avg_trade_size / self.initial_balance
        
        return stats
    
    def render(self, mode: str = 'human'):
        """渲染环境状态"""
        super().render(mode)
        
        if mode == 'human':
            position_info = self._get_position_info()
            print(f"Position: {position_info['position_shares']:.2f} shares ({position_info['position_ratio']:.1%})")
            print(f"Unrealized PnL: {position_info['unrealized_pnl']:.2f} ({position_info['unrealized_return']:.1%})")
            print(f"Trades: {self.buy_trades} buys, {self.sell_trades} sells, {self.hold_periods} holds")


class EnhancedSingleAssetTradingEnv(SingleAssetTradingEnv):
    """增强版单资产交易环境"""
    
    def __init__(self, config: TradingConfig, data: pd.DataFrame, symbol: str = "STOCK",
                 include_market_timing: bool = True, include_risk_management: bool = True):
        super().__init__(config, data, symbol)
        
        self.include_market_timing = include_market_timing
        self.include_risk_management = include_risk_management
        
        # 市场时机相关
        if include_market_timing:
            self._calculate_market_regime()
        
        # 风险管理相关
        if include_risk_management:
            self.stop_loss_ratio = 0.05  # 5% 止损
            self.take_profit_ratio = 0.15  # 15% 止盈
            self.position_size_limits = {
                'max_position_ratio': 0.95,  # 最大95%仓位
                'min_cash_ratio': 0.05       # 最少保持5%现金
            }
    
    def _calculate_market_regime(self):
        """计算市场状态"""
        # 使用移动平均线判断市场趋势
        self.data['ma_short'] = self.data['close'].rolling(window=10).mean()
        self.data['ma_long'] = self.data['close'].rolling(window=30).mean()
        
        # 市场状态：1=上升，0=震荡，-1=下降
        conditions = [
            (self.data['ma_short'] > self.data['ma_long'] * 1.02),  # 明显上升
            (self.data['ma_short'] < self.data['ma_long'] * 0.98),  # 明显下降
        ]
        choices = [1, -1]
        
        self.data['market_regime'] = np.select(conditions, choices, default=0)
        
        # 波动率状态
        self.data['volatility_regime'] = (
            self.data['close'].rolling(window=20).std() / 
            self.data['close'].rolling(window=20).mean()
        )
    
    def _calculate_reward(self, action: float, trade_info: Dict[str, Any]) -> float:
        """增强版奖励计算"""
        base_reward = super()._calculate_reward(action, trade_info)
        
        current_price = self.data.iloc[self.current_step]['close']
        
        # 市场时机奖励
        if self.include_market_timing and 'market_regime' in self.data.columns:
            market_regime = self.data.iloc[self.current_step]['market_regime']
            position_ratio = (self.current_position * current_price) / self.portfolio.total_value if self.portfolio.total_value > 0 else 0
            
            # 根据市场状态调整奖励
            if market_regime == 1 and position_ratio > 0.5:  # 牛市中高仓位
                base_reward += 0.02
            elif market_regime == -1 and position_ratio < 0.3:  # 熊市中低仓位
                base_reward += 0.02
            elif market_regime == 0 and 0.3 <= position_ratio <= 0.7:  # 震荡市中等仓位
                base_reward += 0.01
        
        # 风险管理奖励
        if self.include_risk_management:
            # 止损止盈奖励
            if trade_info['trade_type'] == 'SELL' and self.position_cost_basis > 0:
                price_change = (current_price - self.position_cost_basis) / self.position_cost_basis
                
                # 成功止损奖励
                if -self.stop_loss_ratio <= price_change <= -0.02:
                    base_reward += 0.05
                
                # 成功止盈奖励
                if self.take_profit_ratio >= price_change >= 0.1:
                    base_reward += 0.1
            
            # 仓位管理奖励
            position_ratio = (self.current_position * current_price) / self.portfolio.total_value if self.portfolio.total_value > 0 else 0
            cash_ratio = self.portfolio.cash / self.portfolio.total_value if self.portfolio.total_value > 0 else 0
            
            if (self.position_size_limits['min_cash_ratio'] <= cash_ratio <= 
                1 - self.position_size_limits['max_position_ratio'] + 0.1):
                base_reward += 0.01
        
        return base_reward
    
    def _check_risk_management(self) -> Dict[str, bool]:
        """检查风险管理规则"""
        if not self.include_risk_management:
            return {'stop_loss': False, 'take_profit': False, 'position_limit': False}
        
        current_price = self.data.iloc[self.current_step]['close']
        checks = {
            'stop_loss': False,
            'take_profit': False,
            'position_limit': False
        }
        
        if self.current_position > 0 and self.position_cost_basis > 0:
            price_change = (current_price - self.position_cost_basis) / self.position_cost_basis
            
            # 止损检查
            if price_change <= -self.stop_loss_ratio:
                checks['stop_loss'] = True
                logger.warning(f"Stop loss triggered: {price_change:.1%} loss")
            
            # 止盈检查
            if price_change >= self.take_profit_ratio:
                checks['take_profit'] = True
                logger.info(f"Take profit triggered: {price_change:.1%} gain")
        
        # 仓位限制检查
        position_ratio = (self.current_position * current_price) / self.portfolio.total_value if self.portfolio.total_value > 0 else 0
        if position_ratio > self.position_size_limits['max_position_ratio']:
            checks['position_limit'] = True
            logger.warning(f"Position limit exceeded: {position_ratio:.1%}")
        
        return checks