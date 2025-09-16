"""
Core Backtest Service Implementation

Version: 1.0.0
Last Update: 2025-08-28
Author: Backtest Service Team
"""

import asyncio
import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any
from decimal import Decimal
from datetime import datetime, date, timedelta
import uuid

from L_SERVICE.backtest_service.models.backtest_models import (
    BacktestConfig, BacktestResult, BacktestMetrics,
    BacktestStatus, TradeSimulation, SimulationEngine,
    MarketSimulator, BacktestReport, PerformanceMetrics,
    RiskMetrics, DrawdownAnalysis, BacktestValidation
)

from L_SERVICE.base.interfaces.service_interface import IQuantService, HealthStatus, HealthCheckLevel
from L_SERVICE.base.decorators.service_decorators import (
    track_performance, handle_service_errors,
    with_caching, validate_inputs, with_rate_limiting
)
from L_SERVICE.base.event_bus import EventBus, ServiceEvent


class BacktestService(IQuantService):
    """回测服务核心实现"""
    
    def __init__(self, event_bus: EventBus):
        self.service_name = "BacktestService"
        self.version = "1.0.0"
        self.event_bus = event_bus
        self.logger = logging.getLogger(__name__)
        
        # 服务状态
        self._is_running = False
        self._active_backtests = {}  # backtest_id -> BacktestResult
        self._completed_backtests = {}  # backtest_id -> BacktestResult
        self._simulation_engines = {}  # engine_id -> SimulationEngine
        
        # 性能指标
        self._metrics = {
            'backtests_completed': 0,
            'backtests_failed': 0,
            'avg_execution_time': 0.0,
            'total_trades_simulated': 0,
            'memory_usage_mb': 0
        }
        
        # 配置
        self.config = {
            'max_concurrent_backtests': 3,
            'max_backtest_duration_days': 3650,  # 10年
            'default_commission': Decimal('0.001'),
            'default_slippage': Decimal('0.0005'),
            'memory_limit_per_backtest': 2048,  # MB
            'result_retention_days': 90
        }
    
    async def start_service(self) -> bool:
        """启动回测服务"""
        
        try:
            self.logger.info("启动回测服务...")
            
            # 初始化仿真引擎
            await self._initialize_simulation_engines()
            
            # 启动后台任务
            asyncio.create_task(self._cleanup_expired_results())
            asyncio.create_task(self._monitoring_loop())
            
            self._is_running = True
            
            await self.event_bus.publish(ServiceEvent(
                service_name=self.service_name,
                event_type="service_started",
                data={"version": self.version}
            ))
            
            self.logger.info("回测服务启动成功")
            return True
            
        except Exception as e:
            self.logger.error(f"回测服务启动失败: {str(e)}")
            return False
    
    async def stop_service(self) -> bool:
        """停止回测服务"""
        
        try:
            self.logger.info("停止回测服务...")
            
            # 取消所有活跃回测
            for backtest_id in list(self._active_backtests.keys()):
                await self.cancel_backtest(backtest_id)
            
            self._is_running = False
            
            await self.event_bus.publish(ServiceEvent(
                service_name=self.service_name,
                event_type="service_stopped",
                data={"cancelled_backtests": len(self._active_backtests)}
            ))
            
            self.logger.info("回测服务已停止")
            return True
            
        except Exception as e:
            self.logger.error(f"回测服务停止失败: {str(e)}")
            return False
    
    async def health_check(self, level: HealthCheckLevel) -> HealthStatus:
        """健康检查"""
        
        try:
            status = "healthy"
            details = {}
            
            if not self._is_running:
                status = "unhealthy"
                details['service_status'] = "stopped"
            
            if level in [HealthCheckLevel.DETAILED, HealthCheckLevel.FULL]:
                details['active_backtests'] = len(self._active_backtests)
                details['completed_backtests'] = len(self._completed_backtests)
                details['simulation_engines'] = len(self._simulation_engines)
                
                # 检查资源使用
                if len(self._active_backtests) >= self.config['max_concurrent_backtests']:
                    status = "degraded"
                    details['warning'] = "回测队列已满"
            
            if level == HealthCheckLevel.FULL:
                details['metrics'] = self._metrics.copy()
                details['config'] = self.config.copy()
            
            return HealthStatus(
                service_name=self.service_name,
                status=status,
                timestamp=datetime.now(),
                details=details
            )
            
        except Exception as e:
            self.logger.error(f"健康检查失败: {str(e)}")
            return HealthStatus(
                service_name=self.service_name,
                status="error",
                timestamp=datetime.now(),
                details={"error": str(e)}
            )
    
    @track_performance
    @handle_service_errors
    @validate_inputs
    @with_rate_limiting(max_calls=10, window_seconds=60)
    async def run_backtest(self, config: BacktestConfig) -> str:
        """运行回测"""
        
        try:
            # 检查并发限制
            if len(self._active_backtests) >= self.config['max_concurrent_backtests']:
                raise ValueError("回测队列已满，请稍后再试")
            
            # 验证配置
            await self._validate_backtest_config(config)
            
            # 创建回测结果对象
            backtest_id = str(uuid.uuid4())
            
            result = BacktestResult(
                id=backtest_id,
                config_id=config.id,
                backtest_name=config.name,
                status=BacktestStatus.PENDING,
                start_time=datetime.now(),
                performance_metrics=PerformanceMetrics(
                    cumulative_return=Decimal('0'),
                    annualized_return=Decimal('0'),
                    monthly_returns=[],
                    sharpe_ratio=Decimal('0'),
                    sortino_ratio=Decimal('0'),
                    omega_ratio=Decimal('0'),
                    tracking_error=Decimal('0'),
                    information_ratio=Decimal('0'),
                    upside_capture=Decimal('0'),
                    downside_capture=Decimal('0'),
                    skewness=Decimal('0'),
                    kurtosis=Decimal('0'),
                    var_ratio=Decimal('0')
                ),
                risk_metrics=RiskMetrics(
                    var_1d_95=Decimal('0'),
                    var_1d_99=Decimal('0'),
                    var_10d_95=Decimal('0'),
                    cvar_95=Decimal('0'),
                    cvar_99=Decimal('0'),
                    maximum_loss=Decimal('0'),
                    tail_ratio=Decimal('0'),
                    liquidity_risk_score=Decimal('0'),
                    concentration_risk={},
                    herfindahl_index=Decimal('0')
                ),
                drawdown_analysis=DrawdownAnalysis(
                    max_drawdown=Decimal('0'),
                    max_drawdown_start=datetime.now(),
                    max_drawdown_end=datetime.now(),
                    max_drawdown_duration=0,
                    avg_drawdown=Decimal('0'),
                    drawdown_frequency=Decimal('0'),
                    recovery_time_avg=Decimal('0'),
                    recovery_time_max=0,
                    drawdown_periods=[],
                    drawdown_percentiles={}
                ),
                trade_simulations=[],
                equity_curve={},
                returns_series={},
                positions_over_time={},
                total_commission=Decimal('0'),
                total_slippage=Decimal('0'),
                turnover_rate=Decimal('0')
            )
            
            self._active_backtests[backtest_id] = result
            
            # 异步执行回测
            asyncio.create_task(self._execute_backtest_async(config, result))
            
            # 发送开始事件
            await self.event_bus.publish(ServiceEvent(
                service_name=self.service_name,
                event_type="backtest_started",
                data={
                    "backtest_id": backtest_id,
                    "config_name": config.name,
                    "start_date": config.start_date.isoformat(),
                    "end_date": config.end_date.isoformat()
                }
            ))
            
            self.logger.info(f"回测启动 - ID: {backtest_id}, 名称: {config.name}")
            
            return backtest_id
            
        except Exception as e:
            self.logger.error(f"回测启动失败: {str(e)}")
            raise
    
    async def _execute_backtest_async(self, config: BacktestConfig, result: BacktestResult):
        """异步执行回测"""
        
        try:
            result.status = BacktestStatus.RUNNING
            
            # 1. 准备历史数据
            historical_data = await self._prepare_historical_data(config)
            
            # 2. 初始化投资组合
            portfolio = await self._initialize_portfolio(config)
            
            # 3. 执行回测循环
            await self._run_backtest_simulation(config, result, historical_data, portfolio)
            
            # 4. 计算最终指标
            await self._calculate_final_metrics(result, config)
            
            # 5. 生成报告
            await self._generate_backtest_report(result)
            
            # 6. 完成回测
            result.status = BacktestStatus.COMPLETED
            result.end_time = datetime.now()
            
            # 移动到已完成列表
            self._completed_backtests[result.id] = result
            if result.id in self._active_backtests:
                del self._active_backtests[result.id]
            
            self._metrics['backtests_completed'] += 1
            
            # 发送完成事件
            await self.event_bus.publish(ServiceEvent(
                service_name=self.service_name,
                event_type="backtest_completed",
                data={
                    "backtest_id": result.id,
                    "total_return": float(result.performance_metrics.cumulative_return),
                    "sharpe_ratio": float(result.performance_metrics.sharpe_ratio),
                    "max_drawdown": float(result.risk_metrics.var_1d_95)
                }
            ))
            
            self.logger.info(f"回测完成 - ID: {result.id}")
            
        except Exception as e:
            self.logger.error(f"回测执行失败: {result.id}, 错误: {str(e)}")
            
            result.status = BacktestStatus.FAILED
            result.end_time = datetime.now()
            result.metadata['error'] = str(e)
            
            self._metrics['backtests_failed'] += 1
            
            # 移动到已完成列表
            self._completed_backtests[result.id] = result
            if result.id in self._active_backtests:
                del self._active_backtests[result.id]
    
    async def _prepare_historical_data(self, config: BacktestConfig) -> pd.DataFrame:
        """准备历史数据"""
        
        try:
            # 模拟获取历史数据
            # 实际实现中需要从数据服务获取
            
            date_range = pd.date_range(config.start_date, config.end_date, freq='D')
            symbols = ['000001.SZ', '000002.SZ', '600000.SH']  # 示例股票
            
            # 生成模拟价格数据
            np.random.seed(42)  # 可重复结果
            
            data = []
            for symbol in symbols:
                prices = [100.0]  # 起始价格
                
                for _ in range(len(date_range) - 1):
                    # 几何布朗运动
                    dt = 1/252  # 日时间步长
                    drift = 0.1  # 年化漂移
                    volatility = 0.2  # 年化波动率
                    
                    random_shock = np.random.normal(0, 1)
                    price_change = prices[-1] * (drift * dt + volatility * np.sqrt(dt) * random_shock)
                    new_price = prices[-1] + price_change
                    
                    prices.append(max(new_price, 1.0))  # 价格不能为负
                
                # 构建数据框
                for i, (date_val, price) in enumerate(zip(date_range, prices)):
                    data.append({
                        'date': date_val,
                        'symbol': symbol,
                        'open': price * (1 + np.random.normal(0, 0.01)),
                        'high': price * (1 + abs(np.random.normal(0, 0.02))),
                        'low': price * (1 - abs(np.random.normal(0, 0.02))),
                        'close': price,
                        'volume': int(np.random.lognormal(12, 0.5)),
                        'turnover': price * int(np.random.lognormal(12, 0.5))
                    })
            
            df = pd.DataFrame(data)
            df['date'] = pd.to_datetime(df['date'])
            df = df.set_index(['date', 'symbol']).sort_index()
            
            self.logger.info(f"历史数据准备完成 - 期间: {config.start_date} 到 {config.end_date}, "
                           f"标的数: {len(symbols)}, 数据点: {len(df)}")
            
            return df
            
        except Exception as e:
            self.logger.error(f"历史数据准备失败: {str(e)}")
            raise
    
    async def _initialize_portfolio(self, config: BacktestConfig) -> Dict[str, Any]:
        """初始化投资组合"""
        
        return {
            'cash': config.initial_capital,
            'positions': {},  # symbol -> {quantity, avg_price}
            'equity_history': [],
            'trade_history': []
        }
    
    async def _run_backtest_simulation(self,
                                     config: BacktestConfig,
                                     result: BacktestResult,
                                     historical_data: pd.DataFrame,
                                     portfolio: Dict[str, Any]):
        """运行回测仿真"""
        
        try:
            dates = historical_data.index.get_level_values('date').unique().sort_values()
            
            equity_curve = {}
            returns_series = {}
            daily_trades = []
            
            for i, current_date in enumerate(dates[config.warmup_period:], config.warmup_period):
                
                # 获取当日数据
                try:
                    daily_data = historical_data.loc[current_date]
                    if isinstance(daily_data, pd.Series):
                        daily_data = daily_data.to_frame().T
                except KeyError:
                    continue
                
                # 更新持仓市值
                portfolio_value = await self._update_portfolio_value(portfolio, daily_data)
                
                # 记录资金曲线
                equity_curve[current_date.strftime('%Y-%m-%d')] = Decimal(str(portfolio_value))
                
                # 计算日收益率
                if i > config.warmup_period:
                    prev_date = dates[i-1]
                    prev_value = equity_curve.get(prev_date.strftime('%Y-%m-%d'), config.initial_capital)
                    daily_return = (Decimal(str(portfolio_value)) - prev_value) / prev_value if prev_value > 0 else Decimal('0')
                    returns_series[current_date.strftime('%Y-%m-%d')] = daily_return
                
                # 生成交易信号（模拟策略逻辑）
                signals = await self._generate_trading_signals(config, daily_data, portfolio, current_date)
                
                # 执行交易
                for signal in signals:
                    trade = await self._execute_simulated_trade(
                        signal, daily_data, portfolio, config, current_date
                    )
                    if trade:
                        daily_trades.append(trade)
                        result.trade_simulations.append(trade)
                
                # 更新进度（每100天）
                if i % 100 == 0:
                    progress = (i - config.warmup_period) / (len(dates) - config.warmup_period)
                    result.metadata['progress'] = f"{progress:.1%}"
                    
                    await self.event_bus.publish(ServiceEvent(
                        service_name=self.service_name,
                        event_type="backtest_progress",
                        data={
                            "backtest_id": result.id,
                            "progress": progress,
                            "current_date": current_date.isoformat(),
                            "portfolio_value": float(portfolio_value)
                        }
                    ))
            
            # 保存结果
            result.equity_curve = equity_curve
            result.returns_series = returns_series
            
            self.logger.info(f"回测仿真完成 - ID: {result.id}, 交易数: {len(result.trade_simulations)}")
            
        except Exception as e:
            self.logger.error(f"回测仿真失败: {str(e)}")
            raise
    
    async def _generate_trading_signals(self,
                                      config: BacktestConfig,
                                      daily_data: pd.DataFrame,
                                      portfolio: Dict[str, Any],
                                      current_date: datetime) -> List[Dict[str, Any]]:
        """生成交易信号"""
        
        try:
            signals = []
            
            # 简化的信号生成逻辑
            for symbol in daily_data.index:
                if isinstance(symbol, tuple):
                    symbol = symbol[1] if len(symbol) > 1 else symbol[0]
                
                row = daily_data.loc[symbol] if symbol in daily_data.index else daily_data.iloc[0]
                
                # 模拟均值回归策略信号
                close_price = float(row['close'])
                
                # 简单移动平均信号
                if np.random.random() < 0.1:  # 10%概率产生信号
                    signal_type = "buy" if np.random.random() < 0.6 else "sell"
                    
                    # 计算目标权重
                    if signal_type == "buy" and symbol not in portfolio['positions']:
                        target_weight = min(0.05, config.max_position_size)  # 5%权重
                    elif signal_type == "sell" and symbol in portfolio['positions']:
                        target_weight = 0.0  # 清仓
                    else:
                        continue
                    
                    signals.append({
                        'symbol': symbol,
                        'signal_type': signal_type,
                        'target_weight': target_weight,
                        'signal_strength': np.random.uniform(0.5, 1.0),
                        'price': close_price,
                        'timestamp': current_date
                    })
            
            return signals
            
        except Exception as e:
            self.logger.error(f"交易信号生成失败: {str(e)}")
            return []
    
    async def _execute_simulated_trade(self,
                                     signal: Dict[str, Any],
                                     daily_data: pd.DataFrame,
                                     portfolio: Dict[str, Any],
                                     config: BacktestConfig,
                                     current_date: datetime) -> Optional[TradeSimulation]:
        """执行模拟交易"""
        
        try:
            symbol = signal['symbol']
            signal_type = signal['signal_type']
            target_weight = signal['target_weight']
            signal_price = Decimal(str(signal['price']))
            
            # 计算交易数量
            current_portfolio_value = portfolio['cash'] + sum(
                pos['quantity'] * pos['avg_price'] for pos in portfolio['positions'].values()
            )
            
            target_value = Decimal(str(current_portfolio_value)) * Decimal(str(target_weight))
            
            if signal_type == "buy":
                # 买入交易
                if portfolio['cash'] < target_value:
                    return None  # 资金不足
                
                # 计算滑点和手续费
                slippage = signal_price * config.commission_rate  # 简化滑点模型
                execution_price = signal_price + slippage
                
                quantity = target_value / execution_price
                commission = target_value * config.commission_rate
                
                # 更新组合
                portfolio['cash'] -= target_value + commission
                
                if symbol in portfolio['positions']:
                    # 增加持仓
                    old_pos = portfolio['positions'][symbol]
                    total_cost = old_pos['quantity'] * old_pos['avg_price'] + target_value
                    total_quantity = old_pos['quantity'] + quantity
                    new_avg_price = total_cost / total_quantity
                    
                    portfolio['positions'][symbol] = {
                        'quantity': total_quantity,
                        'avg_price': new_avg_price
                    }
                else:
                    # 新建仓位
                    portfolio['positions'][symbol] = {
                        'quantity': quantity,
                        'avg_price': execution_price
                    }
                
                # 创建交易记录
                trade = TradeSimulation(
                    backtest_id=result.id,
                    strategy_id=config.strategy_ids[0],  # 简化：使用第一个策略
                    symbol=symbol,
                    trade_type=signal_type,
                    signal_time=current_date,
                    execution_time=current_date,
                    signal_price=signal_price,
                    execution_price=execution_price,
                    quantity=quantity,
                    commission=commission,
                    slippage=slippage,
                    metadata={'signal_strength': signal['signal_strength']}
                )
                
                return trade
                
            elif signal_type == "sell" and symbol in portfolio['positions']:
                # 卖出交易
                position = portfolio['positions'][symbol]
                sell_value = position['quantity'] * signal_price
                
                # 计算滑点和手续费
                slippage = signal_price * config.commission_rate
                execution_price = signal_price - slippage
                commission = sell_value * config.commission_rate
                
                # 计算盈亏
                cost_basis = position['quantity'] * position['avg_price']
                pnl = sell_value - cost_basis - commission
                
                # 更新组合
                portfolio['cash'] += sell_value - commission
                del portfolio['positions'][symbol]
                
                # 创建交易记录
                trade = TradeSimulation(
                    backtest_id=result.id,
                    strategy_id=config.strategy_ids[0],
                    symbol=symbol,
                    trade_type=signal_type,
                    signal_time=current_date,
                    execution_time=current_date,
                    signal_price=signal_price,
                    execution_price=execution_price,
                    quantity=position['quantity'],
                    commission=commission,
                    slippage=slippage,
                    pnl=pnl,
                    metadata={
                        'signal_strength': signal['signal_strength'],
                        'holding_period': (current_date - datetime.now()).days  # 简化
                    }
                )
                
                return trade
            
            return None
            
        except Exception as e:
            self.logger.error(f"模拟交易执行失败: {str(e)}")
            return None
    
    async def _update_portfolio_value(self, portfolio: Dict[str, Any], daily_data: pd.DataFrame) -> float:
        """更新组合价值"""
        
        try:
            cash = float(portfolio['cash'])
            positions_value = 0.0
            
            for symbol, position in portfolio['positions'].items():
                if symbol in daily_data.index:
                    current_price = float(daily_data.loc[symbol, 'close'])
                    position_value = float(position['quantity']) * current_price
                    positions_value += position_value
            
            return cash + positions_value
            
        except Exception as e:
            self.logger.error(f"组合价值更新失败: {str(e)}")
            return float(portfolio['cash'])
    
    async def _calculate_final_metrics(self, result: BacktestResult, config: BacktestConfig):
        """计算最终指标"""
        
        try:
            if not result.returns_series:
                return
            
            returns_array = np.array([float(r) for r in result.returns_series.values()])
            
            if len(returns_array) == 0:
                return
            
            # 基础指标
            total_return = np.prod(1 + returns_array) - 1
            annualized_return = (1 + total_return) ** (252 / len(returns_array)) - 1
            volatility = np.std(returns_array) * np.sqrt(252)
            
            # 夏普比率
            excess_returns = returns_array - 0.03/252  # 假设3%无风险利率
            sharpe_ratio = np.mean(excess_returns) / np.std(excess_returns) * np.sqrt(252) if np.std(excess_returns) > 0 else 0
            
            # 最大回撤
            cumulative = np.cumprod(1 + returns_array)
            running_max = np.maximum.accumulate(cumulative)
            drawdowns = (cumulative - running_max) / running_max
            max_drawdown = abs(np.min(drawdowns))
            
            # 更新绩效指标
            result.performance_metrics.cumulative_return = Decimal(str(total_return))
            result.performance_metrics.annualized_return = Decimal(str(annualized_return))
            result.performance_metrics.sharpe_ratio = Decimal(str(sharpe_ratio))
            
            # 更新风险指标
            var_95 = abs(np.percentile(returns_array, 5))
            result.risk_metrics.var_1d_95 = Decimal(str(var_95))
            result.risk_metrics.maximum_loss = Decimal(str(abs(np.min(returns_array))))
            
            # 更新回撤分析
            result.drawdown_analysis.max_drawdown = Decimal(str(max_drawdown))
            result.drawdown_analysis.avg_drawdown = Decimal(str(np.mean(abs(drawdowns))))
            
            # 交易统计
            profitable_trades = [t for t in result.trade_simulations if t.pnl > 0]
            win_rate = len(profitable_trades) / len(result.trade_simulations) if result.trade_simulations else 0
            
            total_commission = sum(t.commission for t in result.trade_simulations)
            total_slippage = sum(t.slippage for t in result.trade_simulations)
            
            result.total_commission = total_commission
            result.total_slippage = total_slippage
            
            self.logger.info(f"最终指标计算完成 - 总收益: {total_return:.4f}, "
                           f"夏普比率: {sharpe_ratio:.4f}, 最大回撤: {max_drawdown:.4f}")
            
        except Exception as e:
            self.logger.error(f"最终指标计算失败: {str(e)}")
    
    async def get_backtest_result(self, backtest_id: str) -> Optional[BacktestResult]:
        """获取回测结果"""
        
        try:
            # 先检查活跃回测
            if backtest_id in self._active_backtests:
                return self._active_backtests[backtest_id]
            
            # 再检查已完成回测
            if backtest_id in self._completed_backtests:
                return self._completed_backtests[backtest_id]
            
            return None
            
        except Exception as e:
            self.logger.error(f"获取回测结果失败: {str(e)}")
            return None
    
    async def cancel_backtest(self, backtest_id: str) -> bool:
        """取消回测"""
        
        try:
            if backtest_id not in self._active_backtests:
                return False
            
            result = self._active_backtests[backtest_id]
            result.status = BacktestStatus.CANCELLED
            result.end_time = datetime.now()
            
            # 移动到已完成列表
            self._completed_backtests[backtest_id] = result
            del self._active_backtests[backtest_id]
            
            self.logger.info(f"回测已取消 - ID: {backtest_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"取消回测失败: {str(e)}")
            return False
    
    async def _validate_backtest_config(self, config: BacktestConfig):
        """验证回测配置"""
        
        # 验证日期范围
        if (config.end_date - config.start_date).days > self.config['max_backtest_duration_days']:
            raise ValueError(f"回测期间超过最大限制{self.config['max_backtest_duration_days']}天")
        
        # 验证策略
        if not config.strategy_ids:
            raise ValueError("必须指定至少一个策略")
        
        # 验证资金
        if config.initial_capital <= 0:
            raise ValueError("初始资金必须大于0")
        
        # 验证权重
        if config.strategy_weights:
            total_weight = sum(config.strategy_weights.values())
            if abs(float(total_weight) - 1.0) > 0.01:
                raise ValueError("策略权重总和必须为1")
    
    async def _initialize_simulation_engines(self):
        """初始化仿真引擎"""
        
        try:
            # 事件驱动引擎
            event_engine = SimulationEngine(
                name="EventDrivenEngine",
                engine_type=SimulationEngineType.EVENT_DRIVEN,
                parameters={
                    'tick_processing': True,
                    'order_book_simulation': True,
                    'latency_simulation': False
                }
            )
            self._simulation_engines[event_engine.id] = event_engine
            
            # 向量化引擎
            vectorized_engine = SimulationEngine(
                name="VectorizedEngine", 
                engine_type=SimulationEngineType.VECTORIZED,
                parameters={
                    'batch_processing': True,
                    'numpy_acceleration': True,
                    'memory_optimization': True
                }
            )
            self._simulation_engines[vectorized_engine.id] = vectorized_engine
            
            self.logger.info(f"仿真引擎初始化完成 - 引擎数: {len(self._simulation_engines)}")
            
        except Exception as e:
            self.logger.error(f"仿真引擎初始化失败: {str(e)}")
    
    async def _generate_backtest_report(self, result: BacktestResult):
        """生成回测报告"""
        
        try:
            # 执行摘要
            executive_summary = {
                'total_return': float(result.performance_metrics.cumulative_return),
                'annualized_return': float(result.performance_metrics.annualized_return),
                'sharpe_ratio': float(result.performance_metrics.sharpe_ratio),
                'max_drawdown': float(result.drawdown_analysis.max_drawdown),
                'win_rate': len([t for t in result.trade_simulations if t.pnl > 0]) / len(result.trade_simulations) if result.trade_simulations else 0,
                'total_trades': len(result.trade_simulations)
            }
            
            # 风险分析
            risk_analysis = {
                'var_analysis': {
                    '1d_95': float(result.risk_metrics.var_1d_95),
                    '1d_99': float(result.risk_metrics.var_1d_99)
                },
                'tail_risk': {
                    'maximum_loss': float(result.risk_metrics.maximum_loss),
                    'tail_ratio': float(result.risk_metrics.tail_ratio)
                }
            }
            
            # 创建报告
            report = BacktestReport(
                backtest_result_id=result.id,
                report_type="comprehensive",
                executive_summary=executive_summary,
                performance_analysis={'metrics': executive_summary},
                risk_analysis=risk_analysis,
                trade_analysis={
                    'trade_count': len(result.trade_simulations),
                    'avg_trade_size': float(np.mean([float(t.quantity) for t in result.trade_simulations])) if result.trade_simulations else 0
                },
                strategy_attribution={},
                factor_exposure={}
            )
            
            # 添加到结果中
            result.metadata['report'] = report.model_dump()
            
        except Exception as e:
            self.logger.error(f"回测报告生成失败: {str(e)}")
    
    async def _monitoring_loop(self):
        """监控循环"""
        
        while self._is_running:
            try:
                await asyncio.sleep(30)  # 每30秒监控一次
                
                # 更新内存使用
                # 实际实现中需要计算真实内存使用
                self._metrics['memory_usage_mb'] = len(self._active_backtests) * 100
                
                # 检查长时间运行的回测
                for backtest_id, result in list(self._active_backtests.items()):
                    running_hours = (datetime.now() - result.start_time).total_seconds() / 3600
                    
                    if running_hours > 24:  # 超过24小时
                        self.logger.warning(f"回测运行时间过长: {backtest_id}, {running_hours:.1f}小时")
                
            except Exception as e:
                self.logger.error(f"监控循环异常: {str(e)}")
                await asyncio.sleep(10)
    
    async def _cleanup_expired_results(self):
        """清理过期结果"""
        
        while self._is_running:
            try:
                await asyncio.sleep(3600)  # 每小时清理一次
                
                cutoff_time = datetime.now() - timedelta(days=self.config['result_retention_days'])
                
                expired_ids = []
                for backtest_id, result in self._completed_backtests.items():
                    if result.end_time and result.end_time < cutoff_time:
                        expired_ids.append(backtest_id)
                
                for backtest_id in expired_ids:
                    del self._completed_backtests[backtest_id]
                    self.logger.info(f"清理过期回测结果: {backtest_id}")
                
            except Exception as e:
                self.logger.error(f"结果清理异常: {str(e)}")
                await asyncio.sleep(1800)  # 出错后等待30分钟