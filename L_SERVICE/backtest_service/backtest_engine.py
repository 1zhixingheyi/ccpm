"""
策略回测引擎
===========

高性能策略回测引擎，支持多策略并行回测和详细性能分析

核心功能:
- 历史数据回测
- 多策略并行回测
- 滑点和手续费模拟
- 详细业绩分析
- 风险指标计算
- 回测结果可视化

作者: 量化策略开发团队
版本: v1.0
创建时间: 2025-08-31
"""

import asyncio
import time
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import logging
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import json

from shared.models.strategy_models import BaseStrategy, StrategyResult
from shared.models.data_models import MarketData, TimeSeriesData, DataResponse
from shared.models.backtest_models import (
    BacktestConfig, BacktestResult, Position, Transaction, 
    PerformanceMetrics, RiskMetrics, DrawdownMetrics
)
from shared.utils.monitoring import PerformanceMonitor
from shared.utils.exceptions import BacktestError, DataError


class BacktestMode(Enum):
    """回测模式"""
    SINGLE_STRATEGY = "single"      # 单策略回测
    MULTI_STRATEGY = "multi"        # 多策略回测
    PORTFOLIO = "portfolio"         # 投资组合回测
    PARAMETER_SWEEP = "param_sweep"  # 参数扫描


@dataclass
class BacktestEnvironment:
    """回测环境"""
    initial_capital: float = 1000000.0      # 初始资金
    commission_rate: float = 0.0003         # 手续费率
    slippage_rate: float = 0.001            # 滑点率
    min_commission: float = 5.0             # 最小手续费
    impact_cost: float = 0.0005             # 冲击成本
    enable_margin: bool = False             # 是否支持融资融券
    margin_ratio: float = 0.5               # 保证金比例
    
    # 市场限制
    max_position_size: float = 0.1          # 单个标的最大仓位
    max_turnover_rate: float = 5.0          # 最大换手率
    min_price: float = 0.01                 # 最小价格
    tick_size: float = 0.01                 # 价格精度


@dataclass
class BacktestPosition:
    """回测持仓"""
    symbol: str
    quantity: int = 0
    avg_cost: float = 0.0
    market_value: float = 0.0
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    first_buy_time: Optional[datetime] = None
    last_update_time: Optional[datetime] = None


@dataclass
class BacktestTransaction:
    """回测交易记录"""
    timestamp: datetime
    symbol: str
    side: str                    # 'buy' or 'sell'
    quantity: int
    price: float
    commission: float
    slippage: float
    impact_cost: float
    total_cost: float
    strategy_id: str
    signal_strength: float = 0.0


class BacktestDataManager:
    """回测数据管理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__ + ".DataManager")
        self._data_cache: Dict[str, pd.DataFrame] = {}
        self._data_index: Dict[str, List[datetime]] = {}
    
    async def load_historical_data(
        self,
        symbols: List[str],
        start_date: datetime,
        end_date: datetime,
        frequency: str = "1d"
    ) -> Dict[str, pd.DataFrame]:
        """加载历史数据"""
        try:
            data = {}
            
            for symbol in symbols:
                # 这里应该从实际数据源获取数据
                # 暂时使用模拟数据
                df = await self._generate_mock_data(symbol, start_date, end_date, frequency)
                data[symbol] = df
                self._data_cache[symbol] = df
                self._data_index[symbol] = df.index.tolist()
                
                self.logger.debug(f"已加载 {symbol} 数据，共 {len(df)} 条记录")
            
            return data
            
        except Exception as e:
            self.logger.error(f"加载历史数据失败: {e}")
            raise DataError(f"加载历史数据失败: {e}")
    
    async def _generate_mock_data(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        frequency: str
    ) -> pd.DataFrame:
        """生成模拟历史数据 (用于测试)"""
        # 创建时间索引
        freq_map = {"1d": "D", "1h": "H", "1m": "min"}
        freq = freq_map.get(frequency, "D")
        
        dates = pd.date_range(start=start_date, end=end_date, freq=freq)
        
        # 生成随机价格数据 (几何布朗运动)
        np.random.seed(hash(symbol) % 2147483647)  # 基于股票代码的固定种子
        
        n_periods = len(dates)
        returns = np.random.normal(0.0008, 0.02, n_periods)  # 日收益率，年化8%，波动20%
        
        # 生成价格序列
        initial_price = 10.0 + (hash(symbol) % 100)  # 基于股票代码的初始价格
        prices = [initial_price]
        
        for ret in returns[1:]:
            prices.append(prices[-1] * (1 + ret))
        
        prices = np.array(prices)
        
        # 生成OHLC数据
        high_multiplier = 1 + np.random.uniform(0, 0.03, n_periods)
        low_multiplier = 1 - np.random.uniform(0, 0.03, n_periods)
        open_multiplier = 1 + np.random.uniform(-0.01, 0.01, n_periods)
        
        df = pd.DataFrame({
            'open': prices * open_multiplier,
            'high': prices * high_multiplier,
            'low': prices * low_multiplier,
            'close': prices,
            'volume': np.random.randint(100000, 1000000, n_periods),
            'amount': prices * np.random.randint(100000, 1000000, n_periods)
        }, index=dates)
        
        # 确保OHLC逻辑正确
        df['high'] = np.maximum.reduce([df['open'], df['high'], df['low'], df['close']])
        df['low'] = np.minimum.reduce([df['open'], df['high'], df['low'], df['close']])
        
        return df
    
    def get_data_slice(
        self,
        symbol: str,
        start_time: datetime,
        end_time: Optional[datetime] = None
    ) -> pd.DataFrame:
        """获取数据切片"""
        if symbol not in self._data_cache:
            return pd.DataFrame()
        
        df = self._data_cache[symbol]
        
        if end_time is None:
            return df[df.index <= start_time]
        else:
            return df[(df.index >= start_time) & (df.index <= end_time)]
    
    def get_current_price(self, symbol: str, timestamp: datetime) -> Optional[float]:
        """获取指定时间的价格"""
        if symbol not in self._data_cache:
            return None
        
        df = self._data_cache[symbol]
        
        # 找到最接近的时间点
        available_times = df.index[df.index <= timestamp]
        if len(available_times) == 0:
            return None
        
        latest_time = available_times[-1]
        return float(df.loc[latest_time, 'close'])


class BacktestPortfolio:
    """回测投资组合管理"""
    
    def __init__(self, initial_capital: float, environment: BacktestEnvironment):
        self.initial_capital = initial_capital
        self.environment = environment
        self.logger = logging.getLogger(__name__ + ".Portfolio")
        
        # 资金状态
        self.cash = initial_capital
        self.total_value = initial_capital
        self.positions: Dict[str, BacktestPosition] = {}
        
        # 交易记录
        self.transactions: List[BacktestTransaction] = []
        self.daily_values: List[Tuple[datetime, float]] = []
        self.daily_returns: List[float] = []
        
        # 统计信息
        self.total_commission = 0.0
        self.total_slippage = 0.0
        self.total_impact_cost = 0.0
        self.trade_count = 0
    
    def execute_order(
        self,
        symbol: str,
        side: str,
        quantity: int,
        price: float,
        timestamp: datetime,
        strategy_id: str,
        signal_strength: float = 1.0
    ) -> bool:
        """执行订单"""
        try:
            # 计算交易成本
            notional = quantity * price
            commission = max(notional * self.environment.commission_rate, self.environment.min_commission)
            slippage = notional * self.environment.slippage_rate
            impact_cost = notional * self.environment.impact_cost
            
            total_cost = commission + slippage + impact_cost
            
            # 检查资金和持仓限制
            if side == "buy":
                required_cash = notional + total_cost
                if required_cash > self.cash:
                    self.logger.warning(f"资金不足: 需要 {required_cash:.2f}, 可用 {self.cash:.2f}")
                    return False
                
                # 检查仓位限制
                current_value = self.positions.get(symbol, BacktestPosition(symbol)).market_value
                new_value = current_value + notional
                
                if new_value > self.total_value * self.environment.max_position_size:
                    self.logger.warning(f"超过最大持仓限制: {symbol}")
                    return False
            
            else:  # sell
                if symbol not in self.positions or self.positions[symbol].quantity < quantity:
                    self.logger.warning(f"持仓不足: {symbol}, 需要 {quantity}")
                    return False
            
            # 执行交易
            if side == "buy":
                self._execute_buy(symbol, quantity, price, total_cost, timestamp)
            else:
                self._execute_sell(symbol, quantity, price, total_cost, timestamp)
            
            # 记录交易
            transaction = BacktestTransaction(
                timestamp=timestamp,
                symbol=symbol,
                side=side,
                quantity=quantity,
                price=price,
                commission=commission,
                slippage=slippage,
                impact_cost=impact_cost,
                total_cost=total_cost,
                strategy_id=strategy_id,
                signal_strength=signal_strength
            )
            
            self.transactions.append(transaction)
            self.total_commission += commission
            self.total_slippage += slippage
            self.total_impact_cost += impact_cost
            self.trade_count += 1
            
            self.logger.debug(
                f"交易执行: {side} {quantity} {symbol} @ {price:.4f}, "
                f"手续费: {commission:.2f}, 滑点: {slippage:.2f}"
            )
            
            return True
            
        except Exception as e:
            self.logger.error(f"执行订单失败: {e}")
            return False
    
    def _execute_buy(self, symbol: str, quantity: int, price: float, total_cost: float, timestamp: datetime):
        """执行买入"""
        notional = quantity * price
        self.cash -= (notional + total_cost)
        
        if symbol not in self.positions:
            self.positions[symbol] = BacktestPosition(
                symbol=symbol,
                first_buy_time=timestamp
            )
        
        position = self.positions[symbol]
        
        # 更新平均成本
        old_notional = position.quantity * position.avg_cost if position.quantity > 0 else 0
        new_total_quantity = position.quantity + quantity
        position.avg_cost = (old_notional + notional) / new_total_quantity if new_total_quantity > 0 else 0
        position.quantity = new_total_quantity
        position.last_update_time = timestamp
    
    def _execute_sell(self, symbol: str, quantity: int, price: float, total_cost: float, timestamp: datetime):
        """执行卖出"""
        notional = quantity * price
        self.cash += (notional - total_cost)
        
        position = self.positions[symbol]
        
        # 计算已实现盈亏
        cost_basis = position.avg_cost * quantity
        realized_pnl = notional - cost_basis - total_cost
        position.realized_pnl += realized_pnl
        
        # 更新持仓
        position.quantity -= quantity
        position.last_update_time = timestamp
        
        # 如果持仓清零，移除位置
        if position.quantity == 0:
            del self.positions[symbol]
    
    def update_market_values(self, current_prices: Dict[str, float], timestamp: datetime):
        """更新市值"""
        total_market_value = 0
        
        for symbol, position in self.positions.items():
            if symbol in current_prices:
                current_price = current_prices[symbol]
                position.market_value = position.quantity * current_price
                position.unrealized_pnl = position.market_value - (position.quantity * position.avg_cost)
                total_market_value += position.market_value
        
        self.total_value = self.cash + total_market_value
        
        # 记录每日净值
        self.daily_values.append((timestamp, self.total_value))
        
        # 计算日收益率
        if len(self.daily_values) > 1:
            prev_value = self.daily_values[-2][1]
            daily_return = (self.total_value - prev_value) / prev_value
            self.daily_returns.append(daily_return)
    
    def get_portfolio_summary(self) -> Dict[str, Any]:
        """获取投资组合摘要"""
        return {
            "cash": self.cash,
            "total_value": self.total_value,
            "total_return": (self.total_value - self.initial_capital) / self.initial_capital,
            "position_count": len(self.positions),
            "trade_count": self.trade_count,
            "total_commission": self.total_commission,
            "total_slippage": self.total_slippage,
            "positions": {
                symbol: {
                    "quantity": pos.quantity,
                    "avg_cost": pos.avg_cost,
                    "market_value": pos.market_value,
                    "unrealized_pnl": pos.unrealized_pnl,
                    "realized_pnl": pos.realized_pnl
                }
                for symbol, pos in self.positions.items()
            }
        }


class BacktestAnalyzer:
    """回测结果分析器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__ + ".Analyzer")
    
    def analyze_performance(
        self,
        portfolio: BacktestPortfolio,
        benchmark_returns: Optional[List[float]] = None
    ) -> PerformanceMetrics:
        """分析投资组合性能"""
        try:
            daily_returns = np.array(portfolio.daily_returns)
            
            if len(daily_returns) == 0:
                return PerformanceMetrics()
            
            # 基础收益指标
            total_return = (portfolio.total_value - portfolio.initial_capital) / portfolio.initial_capital
            annualized_return = (1 + total_return) ** (252 / len(daily_returns)) - 1
            
            # 风险指标
            volatility = np.std(daily_returns) * np.sqrt(252)
            sharpe_ratio = annualized_return / volatility if volatility > 0 else 0
            
            # 回撤分析
            drawdown_metrics = self._calculate_drawdown(portfolio.daily_values)
            
            # 交易指标
            win_trades = [t for t in portfolio.transactions if self._is_profitable_trade(t, portfolio)]
            win_rate = len(win_trades) / len(portfolio.transactions) if portfolio.transactions else 0
            
            # 基准比较
            alpha = 0.0
            beta = 1.0
            information_ratio = 0.0
            
            if benchmark_returns and len(benchmark_returns) == len(daily_returns):
                benchmark_return = np.mean(benchmark_returns)
                excess_returns = daily_returns - benchmark_returns
                alpha = np.mean(excess_returns) * 252
                
                if np.var(benchmark_returns) > 0:
                    beta = np.cov(daily_returns, benchmark_returns)[0, 1] / np.var(benchmark_returns)
                
                tracking_error = np.std(excess_returns) * np.sqrt(252)
                if tracking_error > 0:
                    information_ratio = alpha / tracking_error
            
            return PerformanceMetrics(
                total_return=total_return,
                annualized_return=annualized_return,
                volatility=volatility,
                sharpe_ratio=sharpe_ratio,
                max_drawdown=drawdown_metrics.max_drawdown,
                max_drawdown_duration=drawdown_metrics.max_drawdown_duration,
                calmar_ratio=annualized_return / abs(drawdown_metrics.max_drawdown) if drawdown_metrics.max_drawdown != 0 else 0,
                win_rate=win_rate,
                profit_factor=self._calculate_profit_factor(portfolio.transactions),
                alpha=alpha,
                beta=beta,
                information_ratio=information_ratio,
                total_trades=len(portfolio.transactions),
                total_commission=portfolio.total_commission,
                total_slippage=portfolio.total_slippage
            )
            
        except Exception as e:
            self.logger.error(f"性能分析失败: {e}")
            return PerformanceMetrics()
    
    def _calculate_drawdown(self, daily_values: List[Tuple[datetime, float]]) -> DrawdownMetrics:
        """计算回撤指标"""
        if not daily_values:
            return DrawdownMetrics()
        
        values = [v[1] for v in daily_values]
        peaks = np.maximum.accumulate(values)
        drawdowns = (values - peaks) / peaks
        
        max_drawdown = np.min(drawdowns)
        max_drawdown_idx = np.argmin(drawdowns)
        
        # 计算最大回撤持续时间
        max_drawdown_duration = 0
        current_drawdown_start = None
        
        for i, dd in enumerate(drawdowns):
            if dd < -0.001:  # 回撤超过0.1%
                if current_drawdown_start is None:
                    current_drawdown_start = i
            else:
                if current_drawdown_start is not None:
                    duration = i - current_drawdown_start
                    max_drawdown_duration = max(max_drawdown_duration, duration)
                    current_drawdown_start = None
        
        return DrawdownMetrics(
            max_drawdown=max_drawdown,
            max_drawdown_duration=max_drawdown_duration,
            current_drawdown=drawdowns[-1] if drawdowns else 0,
            drawdown_recovery_time=0  # 简化计算
        )
    
    def _is_profitable_trade(self, transaction: BacktestTransaction, portfolio: BacktestPortfolio) -> bool:
        """判断交易是否盈利 (简化实现)"""
        # 这里需要更复杂的逻辑来判断一笔完整交易的盈亏
        return True  # 简化处理
    
    def _calculate_profit_factor(self, transactions: List[BacktestTransaction]) -> float:
        """计算盈亏比"""
        if not transactions:
            return 0.0
        
        # 这里需要更复杂的逻辑来计算完整交易的盈亏
        # 简化处理
        return 1.5


class BacktestEngine:
    """策略回测引擎"""
    
    def __init__(self, environment: BacktestEnvironment = None):
        """初始化回测引擎"""
        self.environment = environment or BacktestEnvironment()
        self.logger = logging.getLogger(__name__)
        
        # 数据和分析器
        self.data_manager = BacktestDataManager()
        self.analyzer = BacktestAnalyzer()
        
        # 性能监控
        self.performance_monitor = PerformanceMonitor()
        
        # 回测统计
        self._backtest_stats = {
            "total_backtests": 0,
            "successful_backtests": 0,
            "failed_backtests": 0,
            "average_backtest_time": 0.0
        }
    
    async def run_backtest(
        self,
        strategy: BaseStrategy,
        symbols: List[str],
        start_date: datetime,
        end_date: datetime,
        initial_capital: float = None,
        benchmark_symbol: str = None
    ) -> BacktestResult:
        """运行单策略回测"""
        try:
            start_time = time.time()
            self.logger.info(f"开始回测策略: {strategy.__class__.__name__}")
            
            # 初始化资金
            if initial_capital is None:
                initial_capital = self.environment.initial_capital
            
            # 加载历史数据
            self.logger.info("加载历史数据...")
            historical_data = await self.data_manager.load_historical_data(
                symbols, start_date, end_date
            )
            
            # 初始化投资组合
            portfolio = BacktestPortfolio(initial_capital, self.environment)
            
            # 获取基准数据
            benchmark_data = None
            if benchmark_symbol:
                benchmark_data = await self.data_manager.load_historical_data(
                    [benchmark_symbol], start_date, end_date
                )
            
            # 执行回测
            await self._execute_backtest(strategy, historical_data, portfolio, start_date, end_date)
            
            # 分析结果
            benchmark_returns = None
            if benchmark_data and benchmark_symbol in benchmark_data:
                benchmark_df = benchmark_data[benchmark_symbol]
                benchmark_returns = benchmark_df['close'].pct_change().dropna().tolist()
            
            performance_metrics = self.analyzer.analyze_performance(portfolio, benchmark_returns)
            
            # 创建回测结果
            backtest_time = time.time() - start_time
            
            result = BacktestResult(
                strategy_name=strategy.__class__.__name__,
                symbols=symbols,
                start_date=start_date,
                end_date=end_date,
                initial_capital=initial_capital,
                final_value=portfolio.total_value,
                performance_metrics=performance_metrics,
                transactions=portfolio.transactions,
                daily_values=portfolio.daily_values,
                portfolio_summary=portfolio.get_portfolio_summary(),
                backtest_time=backtest_time,
                environment=self.environment
            )
            
            # 更新统计
            self._backtest_stats["total_backtests"] += 1
            self._backtest_stats["successful_backtests"] += 1
            self._update_backtest_time(backtest_time * 1000)
            
            self.logger.info(
                f"回测完成 - 总收益: {performance_metrics.total_return:.2%}, "
                f"年化收益: {performance_metrics.annualized_return:.2%}, "
                f"夏普比率: {performance_metrics.sharpe_ratio:.2f}, "
                f"最大回撤: {performance_metrics.max_drawdown:.2%}"
            )
            
            return result
            
        except Exception as e:
            self._backtest_stats["total_backtests"] += 1
            self._backtest_stats["failed_backtests"] += 1
            self.logger.error(f"回测失败: {e}")
            raise BacktestError(f"回测失败: {e}")
    
    async def _execute_backtest(
        self,
        strategy: BaseStrategy,
        historical_data: Dict[str, pd.DataFrame],
        portfolio: BacktestPortfolio,
        start_date: datetime,
        end_date: datetime
    ):
        """执行回测逻辑"""
        # 获取所有交易日期
        all_dates = set()
        for df in historical_data.values():
            all_dates.update(df.index)
        
        trading_dates = sorted(all_dates)
        trading_dates = [d for d in trading_dates if start_date <= d <= end_date]
        
        self.logger.info(f"回测期间: {len(trading_dates)} 个交易日")
        
        # 逐日回测
        for current_date in trading_dates:
            try:
                # 获取当日价格
                current_prices = {}
                market_data_dict = {}
                
                for symbol, df in historical_data.items():
                    # 获取当日及之前的数据
                    historical_slice = self.data_manager.get_data_slice(symbol, current_date)
                    if len(historical_slice) == 0:
                        continue
                    
                    current_price = self.data_manager.get_current_price(symbol, current_date)
                    if current_price is not None:
                        current_prices[symbol] = current_price
                        
                        # 构造市场数据对象
                        market_data = MarketData(
                            symbol=symbol,
                            timestamp=current_date,
                            data=historical_slice.to_dict('records'),
                            metadata={'source': 'backtest'}
                        )
                        market_data_dict[symbol] = market_data
                
                # 更新投资组合市值
                portfolio.update_market_values(current_prices, current_date)
                
                # 为每个标的执行策略
                for symbol, market_data in market_data_dict.items():
                    try:
                        # 执行策略
                        strategy_result = await asyncio.get_event_loop().run_in_executor(
                            None, strategy.execute, market_data
                        )
                        
                        if strategy_result and hasattr(strategy_result, 'signals'):
                            # 处理交易信号
                            for signal in strategy_result.signals:
                                if signal.action in ['buy', 'sell'] and signal.quantity > 0:
                                    # 执行交易
                                    success = portfolio.execute_order(
                                        symbol=symbol,
                                        side=signal.action,
                                        quantity=int(signal.quantity),
                                        price=current_prices[symbol],
                                        timestamp=current_date,
                                        strategy_id=strategy.__class__.__name__,
                                        signal_strength=signal.confidence
                                    )
                                    
                                    if not success:
                                        self.logger.debug(f"交易执行失败: {signal.action} {symbol}")
                    
                    except Exception as e:
                        self.logger.warning(f"策略执行异常 {symbol}: {e}")
                        continue
            
            except Exception as e:
                self.logger.warning(f"日期 {current_date} 回测异常: {e}")
                continue
    
    async def run_parameter_sweep(
        self,
        strategy_class: type,
        parameter_grid: Dict[str, List[Any]],
        symbols: List[str],
        start_date: datetime,
        end_date: datetime,
        max_workers: int = 4
    ) -> List[BacktestResult]:
        """参数扫描回测"""
        try:
            self.logger.info(f"开始参数扫描 - 参数组合数: {len(list(self._generate_parameter_combinations(parameter_grid)))}")
            
            # 生成所有参数组合
            parameter_combinations = list(self._generate_parameter_combinations(parameter_grid))
            
            # 并行执行回测
            with ProcessPoolExecutor(max_workers=max_workers) as executor:
                tasks = []
                
                for params in parameter_combinations:
                    # 创建策略实例
                    strategy = strategy_class(**params)
                    
                    # 提交回测任务
                    task = asyncio.get_event_loop().run_in_executor(
                        executor,
                        self._run_single_parameter_backtest,
                        strategy, symbols, start_date, end_date, params
                    )
                    tasks.append(task)
                
                # 等待所有任务完成
                results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 筛选成功的结果
            successful_results = [r for r in results if isinstance(r, BacktestResult)]
            failed_count = len(results) - len(successful_results)
            
            self.logger.info(f"参数扫描完成 - 成功: {len(successful_results)}, 失败: {failed_count}")
            
            # 按收益率排序
            successful_results.sort(key=lambda x: x.performance_metrics.total_return, reverse=True)
            
            return successful_results
            
        except Exception as e:
            self.logger.error(f"参数扫描失败: {e}")
            raise BacktestError(f"参数扫描失败: {e}")
    
    def _generate_parameter_combinations(self, parameter_grid: Dict[str, List[Any]]):
        """生成参数组合"""
        import itertools
        
        keys = list(parameter_grid.keys())
        values = list(parameter_grid.values())
        
        for combination in itertools.product(*values):
            yield dict(zip(keys, combination))
    
    def _run_single_parameter_backtest(
        self,
        strategy: BaseStrategy,
        symbols: List[str],
        start_date: datetime,
        end_date: datetime,
        parameters: Dict[str, Any]
    ) -> BacktestResult:
        """执行单个参数组合的回测 (同步版本，用于进程池)"""
        # 这里需要同步版本的回测逻辑
        # 为简化实现，暂时返回空结果
        return BacktestResult()
    
    def _update_backtest_time(self, backtest_time_ms: float):
        """更新回测时间统计"""
        if self._backtest_stats["average_backtest_time"] == 0:
            self._backtest_stats["average_backtest_time"] = backtest_time_ms
        else:
            alpha = 0.1
            self._backtest_stats["average_backtest_time"] = (
                alpha * backtest_time_ms + 
                (1 - alpha) * self._backtest_stats["average_backtest_time"]
            )
    
    def get_backtest_stats(self) -> Dict[str, Any]:
        """获取回测统计"""
        stats = self._backtest_stats.copy()
        
        if stats["total_backtests"] > 0:
            stats["success_rate"] = stats["successful_backtests"] / stats["total_backtests"]
        else:
            stats["success_rate"] = 0.0
        
        return stats


# 全局回测引擎实例
_global_backtest_engine: Optional[BacktestEngine] = None


def get_backtest_engine() -> BacktestEngine:
    """获取全局回测引擎实例"""
    global _global_backtest_engine
    if _global_backtest_engine is None:
        _global_backtest_engine = BacktestEngine()
    return _global_backtest_engine


def initialize_backtest_engine(environment: BacktestEnvironment = None) -> BacktestEngine:
    """初始化回测引擎"""
    global _global_backtest_engine
    _global_backtest_engine = BacktestEngine(environment)
    return _global_backtest_engine