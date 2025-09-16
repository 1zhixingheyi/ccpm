"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: FinRL基础交易环境实现
Dependencies: gym, numpy, pandas, logging
Status: Production Ready

Description:
    强化学习交易环境的基础类，定义了标准的环境接口和通用功能。
    支持离散和连续动作空间，集成完整的状态管理、奖励计算和环境重置功能。

Change History:
- v1.0 (2025-08-29): 初始版本，实现基础交易环境框架
"""

import gym
from gym import spaces
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Union
import logging
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
import warnings
warnings.filterwarnings("ignore")

from L_ADAPTER.base.services.base_adapter import BaseAdapter
from L_ADAPTER.base.models.adapter_models import AdapterConfig
from L_ADAPTER.base.exceptions.adapter_exceptions import AdapterError, EnvironmentError

logger = logging.getLogger(__name__)


@dataclass
class TradingConfig:
    """交易配置参数"""
    initial_balance: float = 1000000.0  # 初始资金
    transaction_cost: float = 0.001     # 交易成本 (0.1%)
    min_position: float = 0.0           # 最小仓位
    max_position: float = 1.0           # 最大仓位
    lookback_window: int = 30           # 观察窗口
    reward_scaling: float = 1e-4        # 奖励缩放因子
    risk_free_rate: float = 0.03        # 无风险利率
    max_drawdown_limit: float = 0.2     # 最大回撤限制
    enable_short_selling: bool = False   # 是否允许卖空
    
    # 动作空间配置
    action_type: str = "continuous"     # "discrete" or "continuous"
    discrete_actions: List[float] = field(default_factory=lambda: [-1.0, 0.0, 1.0])
    
    # 状态空间配置
    include_technical_indicators: bool = True
    include_market_data: bool = True
    include_portfolio_data: bool = True
    normalize_observations: bool = True


@dataclass 
class MarketData:
    """市场数据结构"""
    timestamp: datetime
    open_price: float
    high_price: float
    low_price: float
    close_price: float
    volume: float
    amount: float = 0.0
    
    # 技术指标
    sma_5: Optional[float] = None
    sma_20: Optional[float] = None
    ema_12: Optional[float] = None
    ema_26: Optional[float] = None
    macd: Optional[float] = None
    macd_signal: Optional[float] = None
    rsi: Optional[float] = None
    bollinger_upper: Optional[float] = None
    bollinger_lower: Optional[float] = None
    bollinger_middle: Optional[float] = None
    
    def to_array(self, include_indicators: bool = True) -> np.ndarray:
        """转换为numpy数组"""
        basic_data = [
            self.open_price, self.high_price, self.low_price, 
            self.close_price, self.volume
        ]
        
        if include_indicators:
            indicator_data = [
                self.sma_5 or 0.0, self.sma_20 or 0.0,
                self.ema_12 or 0.0, self.ema_26 or 0.0,
                self.macd or 0.0, self.macd_signal or 0.0,
                self.rsi or 0.0,
                self.bollinger_upper or 0.0, self.bollinger_lower or 0.0,
                self.bollinger_middle or 0.0
            ]
            basic_data.extend(indicator_data)
        
        return np.array(basic_data, dtype=np.float32)


@dataclass
class PortfolioState:
    """投资组合状态"""
    cash: float
    total_value: float
    positions: Dict[str, float] = field(default_factory=dict)
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    transaction_costs: float = 0.0
    
    @property
    def total_assets(self) -> float:
        """总资产"""
        return self.cash + sum(self.positions.values())
    
    @property
    def position_value(self) -> float:
        """持仓价值"""
        return sum(self.positions.values())
    
    def to_array(self) -> np.ndarray:
        """转换为numpy数组"""
        return np.array([
            self.cash,
            self.total_value,
            self.position_value,
            self.unrealized_pnl,
            self.realized_pnl,
            self.transaction_costs
        ], dtype=np.float32)


class TradingEnvironment(gym.Env, ABC):
    """交易环境基类"""
    
    def __init__(self, config: TradingConfig, data: pd.DataFrame, symbol: str = "STOCK"):
        super(TradingEnvironment, self).__init__()
        
        self.config = config
        self.symbol = symbol
        self.raw_data = data.copy()
        
        # 数据预处理
        self.data = self._preprocess_data(data)
        self.data_length = len(self.data)
        
        # 环境状态
        self.current_step = 0
        self.start_step = config.lookback_window
        self.end_step = self.data_length - 1
        
        # 投资组合状态
        self.initial_balance = config.initial_balance
        self.portfolio = PortfolioState(
            cash=config.initial_balance,
            total_value=config.initial_balance
        )
        
        # 交易历史
        self.trade_history: List[Dict[str, Any]] = []
        self.balance_history: List[float] = [config.initial_balance]
        self.action_history: List[float] = []
        self.reward_history: List[float] = []
        
        # 性能指标
        self.max_value = config.initial_balance
        self.max_drawdown = 0.0
        self.total_trades = 0
        self.winning_trades = 0
        
        # 定义动作和观察空间
        self._setup_action_space()
        self._setup_observation_space()
        
        # 状态归一化器
        self._setup_normalizers()
        
        logger.info(f"Trading environment initialized for {symbol}")
        logger.info(f"Data period: {self.data.index[0]} to {self.data.index[-1]}")
        logger.info(f"Total steps: {self.data_length - config.lookback_window}")
    
    def _preprocess_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """数据预处理"""
        df = data.copy()
        
        # 确保必要的列存在
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        for col in required_columns:
            if col not in df.columns:
                raise ValueError(f"Required column '{col}' not found in data")
        
        # 计算技术指标
        if self.config.include_technical_indicators:
            df = self._calculate_technical_indicators(df)
        
        # 处理缺失值
        df = df.fillna(method='ffill').fillna(0)
        
        # 检查数据完整性
        if len(df) < self.config.lookback_window + 10:
            raise ValueError("Insufficient data for training")
        
        return df
    
    def _calculate_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算技术指标"""
        # 移动平均线
        df['sma_5'] = df['close'].rolling(window=5).mean()
        df['sma_20'] = df['close'].rolling(window=20).mean()
        df['ema_12'] = df['close'].ewm(span=12).mean()
        df['ema_26'] = df['close'].ewm(span=26).mean()
        
        # MACD
        df['macd'] = df['ema_12'] - df['ema_26']
        df['macd_signal'] = df['macd'].ewm(span=9).mean()
        
        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        # 布林带
        df['bollinger_middle'] = df['close'].rolling(window=20).mean()
        bollinger_std = df['close'].rolling(window=20).std()
        df['bollinger_upper'] = df['bollinger_middle'] + (bollinger_std * 2)
        df['bollinger_lower'] = df['bollinger_middle'] - (bollinger_std * 2)
        
        # 价格变化率
        df['price_change'] = df['close'].pct_change()
        df['volume_change'] = df['volume'].pct_change()
        
        return df
    
    def _setup_action_space(self):
        """设置动作空间"""
        if self.config.action_type == "discrete":
            # 离散动作空间：卖出(-1), 持有(0), 买入(1)
            self.action_space = spaces.Discrete(len(self.config.discrete_actions))
        else:
            # 连续动作空间：[-1, 1] 表示目标仓位比例
            self.action_space = spaces.Box(
                low=-1.0 if self.config.enable_short_selling else 0.0,
                high=1.0,
                shape=(1,),
                dtype=np.float32
            )
    
    def _setup_observation_space(self):
        """设置观察空间"""
        # 计算观察空间维度
        obs_dim = 0
        
        if self.config.include_market_data:
            # 基础市场数据 (OHLCV)
            obs_dim += 5
            
            if self.config.include_technical_indicators:
                # 技术指标
                obs_dim += 10
        
        if self.config.include_portfolio_data:
            # 投资组合数据
            obs_dim += 6
        
        # 添加lookback window维度
        obs_dim *= self.config.lookback_window
        
        # 添加额外的状态信息
        obs_dim += 5  # 当前价格、持仓比例、收益率、时间步等
        
        self.observation_space = spaces.Box(
            low=-np.inf,
            high=np.inf,
            shape=(obs_dim,),
            dtype=np.float32
        )
        
        logger.info(f"Observation space dimension: {obs_dim}")
    
    def _setup_normalizers(self):
        """设置状态归一化器"""
        if not self.config.normalize_observations:
            return
        
        # 计算数据统计信息用于归一化
        market_data = self.data[['open', 'high', 'low', 'close', 'volume']].values
        
        self.market_mean = np.mean(market_data, axis=0)
        self.market_std = np.std(market_data, axis=0) + 1e-8
        
        # 价格和成交量的归一化参数
        self.price_mean = np.mean([
            self.market_mean[0], self.market_mean[1], 
            self.market_mean[2], self.market_mean[3]
        ])
        self.price_std = np.std([
            self.market_mean[0], self.market_mean[1],
            self.market_mean[2], self.market_mean[3]
        ]) + 1e-8
        
        self.volume_mean = self.market_mean[4]
        self.volume_std = self.market_std[4]
    
    def reset(self) -> np.ndarray:
        """重置环境"""
        # 重置环境状态
        self.current_step = self.start_step
        
        # 重置投资组合
        self.portfolio = PortfolioState(
            cash=self.initial_balance,
            total_value=self.initial_balance
        )
        
        # 清空历史记录
        self.trade_history.clear()
        self.balance_history = [self.initial_balance]
        self.action_history.clear()
        self.reward_history.clear()
        
        # 重置性能指标
        self.max_value = self.initial_balance
        self.max_drawdown = 0.0
        self.total_trades = 0
        self.winning_trades = 0
        
        # 返回初始观察
        return self._get_observation()
    
    def step(self, action: Union[int, float, np.ndarray]) -> Tuple[np.ndarray, float, bool, Dict[str, Any]]:
        """执行一步交易"""
        # 处理动作
        processed_action = self._process_action(action)
        
        # 执行交易
        trade_info = self._execute_trade(processed_action)
        
        # 更新投资组合
        self._update_portfolio()
        
        # 计算奖励
        reward = self._calculate_reward(processed_action, trade_info)
        
        # 更新历史记录
        self._update_history(processed_action, reward, trade_info)
        
        # 检查是否结束
        done = self._is_done()
        
        # 移动到下一步
        self.current_step += 1
        
        # 构建信息字典
        info = self._get_info(trade_info)
        
        return self._get_observation(), reward, done, info
    
    def _process_action(self, action: Union[int, float, np.ndarray]) -> float:
        """处理动作输入"""
        if self.config.action_type == "discrete":
            # 离散动作
            if isinstance(action, (int, np.integer)):
                return self.config.discrete_actions[action]
            else:
                action_idx = int(action[0]) if isinstance(action, np.ndarray) else int(action)
                return self.config.discrete_actions[action_idx]
        else:
            # 连续动作
            if isinstance(action, np.ndarray):
                action_value = float(action[0])
            else:
                action_value = float(action)
            
            # 裁剪到有效范围
            min_action = -1.0 if self.config.enable_short_selling else 0.0
            return np.clip(action_value, min_action, 1.0)
    
    @abstractmethod
    def _execute_trade(self, action: float) -> Dict[str, Any]:
        """执行交易 - 子类实现"""
        pass
    
    @abstractmethod
    def _update_portfolio(self):
        """更新投资组合 - 子类实现"""
        pass
    
    @abstractmethod
    def _calculate_reward(self, action: float, trade_info: Dict[str, Any]) -> float:
        """计算奖励 - 子类实现"""
        pass
    
    def _update_history(self, action: float, reward: float, trade_info: Dict[str, Any]):
        """更新历史记录"""
        self.action_history.append(action)
        self.reward_history.append(reward)
        self.balance_history.append(self.portfolio.total_value)
        
        if trade_info.get('traded', False):
            self.trade_history.append({
                'step': self.current_step,
                'timestamp': self.data.index[self.current_step],
                'action': action,
                'price': self.data.loc[self.data.index[self.current_step], 'close'],
                'quantity': trade_info.get('quantity', 0),
                'cost': trade_info.get('cost', 0),
                'portfolio_value': self.portfolio.total_value
            })
    
    def _is_done(self) -> bool:
        """检查是否结束"""
        # 检查是否到达数据末尾
        if self.current_step >= self.end_step:
            return True
        
        # 检查是否超过最大回撤限制
        if self.max_drawdown > self.config.max_drawdown_limit:
            logger.warning(f"Maximum drawdown exceeded: {self.max_drawdown:.2%}")
            return True
        
        # 检查是否破产
        if self.portfolio.total_value <= 0:
            logger.warning("Portfolio value reached zero")
            return True
        
        return False
    
    def _get_observation(self) -> np.ndarray:
        """获取当前观察"""
        observations = []
        
        # 历史市场数据
        if self.config.include_market_data:
            start_idx = self.current_step - self.config.lookback_window + 1
            end_idx = self.current_step + 1
            
            market_data = self.data.iloc[start_idx:end_idx]
            
            # 基础OHLCV数据
            ohlcv_data = market_data[['open', 'high', 'low', 'close', 'volume']].values
            
            if self.config.normalize_observations:
                ohlcv_data = (ohlcv_data - self.market_mean) / self.market_std
            
            observations.append(ohlcv_data.flatten())
            
            # 技术指标
            if self.config.include_technical_indicators:
                indicator_cols = [
                    'sma_5', 'sma_20', 'ema_12', 'ema_26', 'macd', 'macd_signal',
                    'rsi', 'bollinger_upper', 'bollinger_lower', 'bollinger_middle'
                ]
                
                indicator_data = market_data[indicator_cols].fillna(0).values
                
                if self.config.normalize_observations:
                    # 简单的标准化
                    indicator_data = (indicator_data - np.mean(indicator_data, axis=0)) / (np.std(indicator_data, axis=0) + 1e-8)
                
                observations.append(indicator_data.flatten())
        
        # 投资组合数据
        if self.config.include_portfolio_data:
            portfolio_data = self.portfolio.to_array()
            
            if self.config.normalize_observations:
                # 归一化投资组合数据
                portfolio_data[0] /= self.initial_balance  # 现金比例
                portfolio_data[1] /= self.initial_balance  # 总价值比例
                portfolio_data[2] /= self.initial_balance  # 持仓价值比例
                # PnL和成本保持原值
            
            # 为每个历史步骤复制投资组合数据
            portfolio_history = np.tile(portfolio_data, (self.config.lookback_window, 1))
            observations.append(portfolio_history.flatten())
        
        # 额外状态信息
        current_price = self.data.iloc[self.current_step]['close']
        position_ratio = self.portfolio.position_value / self.portfolio.total_value if self.portfolio.total_value > 0 else 0
        return_rate = (self.portfolio.total_value - self.initial_balance) / self.initial_balance
        progress = self.current_step / self.data_length
        volatility = self.data['close'].rolling(window=20).std().iloc[self.current_step] / current_price
        
        extra_features = np.array([
            current_price / self.price_mean if self.config.normalize_observations else current_price,
            position_ratio,
            return_rate,
            progress,
            volatility or 0.0
        ], dtype=np.float32)
        
        observations.append(extra_features)
        
        # 合并所有观察
        return np.concatenate(observations).astype(np.float32)
    
    def _get_info(self, trade_info: Dict[str, Any]) -> Dict[str, Any]:
        """获取环境信息"""
        # 计算性能指标
        total_return = (self.portfolio.total_value - self.initial_balance) / self.initial_balance
        
        # 更新最大价值和回撤
        if self.portfolio.total_value > self.max_value:
            self.max_value = self.portfolio.total_value
        
        current_drawdown = (self.max_value - self.portfolio.total_value) / self.max_value
        if current_drawdown > self.max_drawdown:
            self.max_drawdown = current_drawdown
        
        # 计算夏普比率
        if len(self.balance_history) > 1:
            returns = np.diff(self.balance_history) / self.balance_history[:-1]
            excess_returns = returns - self.config.risk_free_rate / 252  # 日收益率
            sharpe_ratio = np.mean(excess_returns) / (np.std(excess_returns) + 1e-8) * np.sqrt(252)
        else:
            sharpe_ratio = 0.0
        
        return {
            'total_value': self.portfolio.total_value,
            'cash': self.portfolio.cash,
            'position_value': self.portfolio.position_value,
            'total_return': total_return,
            'max_drawdown': self.max_drawdown,
            'sharpe_ratio': sharpe_ratio,
            'total_trades': self.total_trades,
            'winning_rate': self.winning_trades / max(self.total_trades, 1),
            'current_price': self.data.iloc[self.current_step]['close'],
            'step': self.current_step,
            'timestamp': self.data.index[self.current_step],
            'trade_info': trade_info
        }
    
    def render(self, mode: str = 'human'):
        """渲染环境状态"""
        if mode == 'human':
            current_price = self.data.iloc[self.current_step]['close']
            total_return = (self.portfolio.total_value - self.initial_balance) / self.initial_balance
            
            print(f"\n=== Step {self.current_step} ===")
            print(f"Date: {self.data.index[self.current_step]}")
            print(f"Price: {current_price:.2f}")
            print(f"Portfolio Value: {self.portfolio.total_value:.2f}")
            print(f"Cash: {self.portfolio.cash:.2f}")
            print(f"Position Value: {self.portfolio.position_value:.2f}")
            print(f"Total Return: {total_return:.2%}")
            print(f"Max Drawdown: {self.max_drawdown:.2%}")
    
    def get_portfolio_stats(self) -> Dict[str, Any]:
        """获取投资组合统计信息"""
        if len(self.balance_history) < 2:
            return {}
        
        returns = np.diff(self.balance_history) / self.balance_history[:-1]
        total_return = (self.portfolio.total_value - self.initial_balance) / self.initial_balance
        
        # 年化收益率和波动率
        trading_days = len(returns)
        annual_return = (1 + total_return) ** (252 / trading_days) - 1
        annual_volatility = np.std(returns) * np.sqrt(252)
        
        # 夏普比率
        excess_returns = returns - self.config.risk_free_rate / 252
        sharpe_ratio = np.mean(excess_returns) / (np.std(excess_returns) + 1e-8) * np.sqrt(252)
        
        # Calmar比率
        calmar_ratio = annual_return / max(self.max_drawdown, 1e-8)
        
        return {
            'total_return': total_return,
            'annual_return': annual_return,
            'annual_volatility': annual_volatility,
            'sharpe_ratio': sharpe_ratio,
            'calmar_ratio': calmar_ratio,
            'max_drawdown': self.max_drawdown,
            'total_trades': self.total_trades,
            'winning_rate': self.winning_trades / max(self.total_trades, 1),
            'final_value': self.portfolio.total_value
        }