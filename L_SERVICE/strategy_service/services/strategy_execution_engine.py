"""
File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: Phase 4-5双重实施团队
Purpose: 策略执行引擎 - 智能交易策略执行
Dependencies: high_value_analysis_engine、qmt_realtime_client、风控系统
Status: Implementation

Description:
    Phase 4-5策略执行引擎，整合高价值分析和QMT实时交易，提供：
    - 智能策略执行和交易决策
    - 基于分析结果的自动交易
    - 实时风险控制和止损管理
    - 策略性能跟踪和优化

Change History:
- v1.0 (2025-08-31): Phase 4-5初始版本，智能策略执行引擎
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import json

from shared.models.data_models import DataResponse, DataSource
from shared.models.trading_models import OrderInfo, OrderType, OrderStatus, PositionInfo
from config.configuration_manager import get_service_config

# 导入高价值分析引擎
from L_SERVICE.market_data_service.services.high_value_analysis_engine import (
    high_value_analysis_engine, AnalysisLevel
)

# 导入QMT实时交易客户端
from L_ADAPTER.broker_adapters.qmt_adapter.qmt_realtime_client import (
    get_qmt_realtime_client
)

# 导入Tushare专业服务
from L_SERVICE.market_data_service.services.tushare_professional_service import (
    tushare_professional_service
)


class StrategyType(Enum):
    """策略类型枚举"""
    TREND_FOLLOWING = "trend_following"
    MEAN_REVERSION = "mean_reversion"
    MOMENTUM = "momentum"
    PROFESSIONAL_SIGNAL = "professional_signal"
    AI_ENHANCED = "ai_enhanced"


class ExecutionMode(Enum):
    """执行模式枚举"""
    MANUAL = "manual"           # 手动确认
    SEMI_AUTO = "semi_auto"     # 半自动
    FULLY_AUTO = "fully_auto"   # 全自动


class PositionSizing(Enum):
    """仓位大小策略枚举"""
    FIXED = "fixed"
    RISK_BASED = "risk_based"
    VOLATILITY_BASED = "volatility_based"
    KELLY = "kelly"


@dataclass
class TradingStrategy:
    """交易策略数据类"""
    strategy_id: str
    name: str
    strategy_type: StrategyType
    symbols: List[str]
    execution_mode: ExecutionMode
    position_sizing: PositionSizing
    risk_params: Dict[str, Any]
    is_active: bool
    created_at: datetime
    performance: Dict[str, float]


@dataclass
class TradingSignal:
    """交易信号数据类"""
    signal_id: str
    symbol: str
    signal_type: str  # buy, sell, hold
    strength: float  # 0-100
    confidence: float  # 0-100
    strategy_id: str
    analysis_data: Dict[str, Any]
    timestamp: datetime
    executed: bool = False


@dataclass
class ExecutionOrder:
    """执行订单数据类"""
    order_id: str
    signal_id: str
    symbol: str
    order_type: OrderType
    quantity: int
    price: Optional[float]
    status: OrderStatus
    strategy_id: str
    created_at: datetime
    executed_at: Optional[datetime] = None


class StrategyExecutionEngine:
    """策略执行引擎
    
    Phase 4-5核心策略执行引擎，提供：
    - 基于高价值分析的智能策略执行
    - QMT实时交易整合和风险控制
    - 多策略并行执行和性能跟踪
    - 专业数据驱动的交易决策优化
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.config = get_service_config('strategy_execution_engine')
        
        # 获取配置
        self.qmt_account_id = self.config.get('qmt_account_id', '8886163456')
        self.max_concurrent_strategies = self.config.get('max_concurrent_strategies', 10)
        self.default_risk_params = self.config.get('default_risk_params', {
            'max_position_size': 0.1,      # 最大单只股票仓位10%
            'stop_loss_pct': 0.05,         # 止损比例5%
            'take_profit_pct': 0.15,       # 止盈比例15%
            'max_daily_loss': 0.02,        # 每日最大亏损2%
            'position_timeout': 86400      # 持仓超时时间(秒)
        })
        
        # 初始化客户端
        self.qmt_client = get_qmt_realtime_client(self.qmt_account_id)
        
        # 策略管理
        self.active_strategies: Dict[str, TradingStrategy] = {}
        self.pending_signals: Dict[str, TradingSignal] = {}
        self.execution_orders: Dict[str, ExecutionOrder] = {}
        self.strategy_tasks: Dict[str, asyncio.Task] = {}
        
        # 风险控制
        self.daily_pnl = 0.0
        self.max_daily_loss_reached = False
        self.total_capital = 1000000.0  # 假设总资金100万
        
        # 性能统计
        self.performance_metrics = {
            'total_signals': 0,
            'executed_orders': 0,
            'successful_orders': 0,
            'failed_orders': 0,
            'total_pnl': 0.0,
            'win_rate': 0.0,
            'sharpe_ratio': 0.0
        }
        
        # 服务状态
        self.is_healthy = False
        self.last_health_check = datetime.now()
        
        self.logger.info("策略执行引擎初始化完成")
    
    async def initialize(self) -> bool:
        """初始化策略执行引擎"""
        try:
            # 初始化QMT客户端
            qmt_success = await self.qmt_client.initialize()
            
            # 初始化分析引擎
            analysis_success = await high_value_analysis_engine.initialize()
            
            # 初始化专业数据服务
            prof_success = await tushare_professional_service.initialize()
            
            self.is_healthy = qmt_success and analysis_success and prof_success
            
            if self.is_healthy:
                # 启动策略监控任务
                asyncio.create_task(self._strategy_monitoring_loop())
                
                # 启动风险监控任务
                asyncio.create_task(self._risk_monitoring_loop())
                
                self.logger.info("✅ 策略执行引擎初始化成功")
            else:
                self.logger.error("❌ 策略执行引擎初始化失败")
            
            return self.is_healthy
            
        except Exception as e:
            self.logger.error(f"策略执行引擎初始化异常: {str(e)}")
            self.is_healthy = False
            return False
    
    async def health_check(self) -> Dict[str, Any]:
        """服务健康检查"""
        try:
            health_status = {
                'service': 'strategy_execution_engine',
                'status': 'healthy' if self.is_healthy else 'unhealthy',
                'timestamp': datetime.now(),
                'qmt_client_status': 'available' if self.qmt_client else 'unavailable',
                'analysis_engine_status': 'available' if high_value_analysis_engine else 'unavailable',
                'active_strategies_count': len(self.active_strategies),
                'pending_signals_count': len(self.pending_signals),
                'execution_orders_count': len(self.execution_orders),
                'daily_pnl': self.daily_pnl,
                'max_loss_reached': self.max_daily_loss_reached,
                'last_check': self.last_health_check
            }
            
            # 测试关键组件
            if self.qmt_client and self.is_healthy:
                try:
                    account_result = await self.qmt_client.get_account_info()
                    health_status['account_test'] = 'passed' if account_result.success else 'failed'
                except Exception as e:
                    health_status['account_test'] = f'failed: {str(e)}'
            
            self.last_health_check = datetime.now()
            return health_status
            
        except Exception as e:
            self.logger.error(f"健康检查失败: {str(e)}")
            return {
                'service': 'strategy_execution_engine',
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now()
            }
    
    # ==================== 策略管理 ====================
    
    async def create_strategy(self,
                            name: str,
                            strategy_type: StrategyType,
                            symbols: List[str],
                            execution_mode: ExecutionMode = ExecutionMode.SEMI_AUTO,
                            position_sizing: PositionSizing = PositionSizing.RISK_BASED,
                            risk_params: Optional[Dict[str, Any]] = None) -> DataResponse[str]:
        """创建交易策略
        
        Args:
            name: 策略名称
            strategy_type: 策略类型
            symbols: 交易标的列表
            execution_mode: 执行模式
            position_sizing: 仓位大小策略
            risk_params: 风险参数
            
        Returns:
            策略ID
        """
        if not self.is_healthy:
            return DataResponse.error("策略执行引擎不可用")
        
        try:
            if len(self.active_strategies) >= self.max_concurrent_strategies:
                return DataResponse.error(f"超过最大并发策略数量限制({self.max_concurrent_strategies})")
            
            # 生成策略ID
            strategy_id = f"strategy_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{len(self.active_strategies)}"
            
            # 合并风险参数
            final_risk_params = self.default_risk_params.copy()
            if risk_params:
                final_risk_params.update(risk_params)
            
            # 创建策略对象
            strategy = TradingStrategy(
                strategy_id=strategy_id,
                name=name,
                strategy_type=strategy_type,
                symbols=symbols,
                execution_mode=execution_mode,
                position_sizing=position_sizing,
                risk_params=final_risk_params,
                is_active=True,
                created_at=datetime.now(),
                performance={'total_return': 0.0, 'win_rate': 0.0, 'max_drawdown': 0.0}
            )
            
            # 添加到活跃策略列表
            self.active_strategies[strategy_id] = strategy
            
            # 启动策略执行任务
            strategy_task = asyncio.create_task(self._strategy_execution_loop(strategy_id))
            self.strategy_tasks[strategy_id] = strategy_task
            
            self.logger.info(f"策略创建成功: {strategy_id} ({name})")
            
            return DataResponse.success(
                data=strategy_id,
                message=f"策略{name}创建成功"
            )
            
        except Exception as e:
            self.logger.error(f"策略创建失败: {str(e)}")
            return DataResponse.error(f"策略创建失败: {str(e)}")
    
    async def stop_strategy(self, strategy_id: str) -> DataResponse[bool]:
        """停止交易策略"""
        try:
            if strategy_id not in self.active_strategies:
                return DataResponse.error("策略不存在")
            
            # 标记策略为非活跃
            self.active_strategies[strategy_id].is_active = False
            
            # 取消策略任务
            if strategy_id in self.strategy_tasks:
                task = self.strategy_tasks[strategy_id]
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                del self.strategy_tasks[strategy_id]
            
            # 从活跃策略中移除
            strategy = self.active_strategies.pop(strategy_id)
            
            self.logger.info(f"策略停止成功: {strategy_id} ({strategy.name})")
            
            return DataResponse.success(
                data=True,
                message=f"策略{strategy.name}已停止"
            )
            
        except Exception as e:
            self.logger.error(f"策略停止失败: {str(e)}")
            return DataResponse.error(f"策略停止失败: {str(e)}")
    
    async def get_strategy_status(self, strategy_id: Optional[str] = None) -> DataResponse[Dict[str, Any]]:
        """获取策略状态"""
        try:
            if strategy_id:
                # 获取特定策略状态
                if strategy_id not in self.active_strategies:
                    return DataResponse.error("策略不存在")
                
                strategy = self.active_strategies[strategy_id]
                
                # 获取策略信号统计
                strategy_signals = [s for s in self.pending_signals.values() if s.strategy_id == strategy_id]
                strategy_orders = [o for o in self.execution_orders.values() if o.strategy_id == strategy_id]
                
                return DataResponse.success(
                    data={
                        'strategy_info': asdict(strategy),
                        'signals_count': len(strategy_signals),
                        'orders_count': len(strategy_orders),
                        'active_positions': await self._get_strategy_positions(strategy_id)
                    },
                    message=f"策略{strategy_id}状态获取成功"
                )
            else:
                # 获取所有策略状态概览
                strategies_overview = {}
                for sid, strategy in self.active_strategies.items():
                    strategies_overview[sid] = {
                        'name': strategy.name,
                        'type': strategy.strategy_type.value,
                        'symbols_count': len(strategy.symbols),
                        'execution_mode': strategy.execution_mode.value,
                        'is_active': strategy.is_active,
                        'performance': strategy.performance
                    }
                
                return DataResponse.success(
                    data={
                        'active_strategies_count': len(self.active_strategies),
                        'strategies_overview': strategies_overview,
                        'pending_signals_count': len(self.pending_signals),
                        'execution_orders_count': len(self.execution_orders),
                        'overall_performance': self.performance_metrics
                    },
                    message="策略状态概览获取成功"
                )
                
        except Exception as e:
            self.logger.error(f"获取策略状态失败: {str(e)}")
            return DataResponse.error(f"获取策略状态失败: {str(e)}")
    
    # ==================== 信号生成和执行 ====================
    
    async def _strategy_execution_loop(self, strategy_id: str):
        """策略执行循环"""
        strategy = self.active_strategies[strategy_id]
        self.logger.info(f"启动策略执行循环: {strategy_id} ({strategy.name})")
        
        try:
            while strategy.is_active:
                try:
                    # 检查风险控制
                    if self.max_daily_loss_reached:
                        self.logger.warning(f"触发每日最大亏损限制，暂停策略: {strategy_id}")
                        await asyncio.sleep(300)  # 暂停5分钟
                        continue
                    
                    # 为每个标的生成信号
                    for symbol in strategy.symbols:
                        try:
                            signal = await self._generate_trading_signal(strategy, symbol)
                            if signal and signal.strength > 60:  # 信号强度阈值
                                await self._process_trading_signal(signal)
                        except Exception as e:
                            self.logger.warning(f"处理{symbol}信号失败: {str(e)}")
                            continue
                    
                    # 策略执行间隔 (根据策略类型调整)
                    if strategy.strategy_type == StrategyType.AI_ENHANCED:
                        await asyncio.sleep(60)    # 1分钟
                    elif strategy.strategy_type == StrategyType.MOMENTUM:
                        await asyncio.sleep(300)   # 5分钟
                    else:
                        await asyncio.sleep(600)   # 10分钟
                    
                except Exception as e:
                    self.logger.error(f"策略执行循环异常: {str(e)}")
                    await asyncio.sleep(30)
            
        except Exception as e:
            self.logger.error(f"策略执行循环致命错误: {str(e)}")
            strategy.is_active = False
    
    async def _generate_trading_signal(self, strategy: TradingStrategy, symbol: str) -> Optional[TradingSignal]:
        """生成交易信号"""
        try:
            signal_data = None
            
            if strategy.strategy_type == StrategyType.PROFESSIONAL_SIGNAL:
                # 基于专业数据的信号
                signal_data = await self._generate_professional_signal(symbol)
            elif strategy.strategy_type == StrategyType.AI_ENHANCED:
                # AI增强信号
                signal_data = await self._generate_ai_enhanced_signal(symbol)
            elif strategy.strategy_type == StrategyType.MOMENTUM:
                # 动量信号
                signal_data = await self._generate_momentum_signal(symbol)
            elif strategy.strategy_type == StrategyType.TREND_FOLLOWING:
                # 趋势跟随信号
                signal_data = await self._generate_trend_signal(symbol)
            elif strategy.strategy_type == StrategyType.MEAN_REVERSION:
                # 均值回归信号
                signal_data = await self._generate_mean_reversion_signal(symbol)
            
            if signal_data and signal_data['strength'] > 50:
                signal_id = f"signal_{symbol}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                
                signal = TradingSignal(
                    signal_id=signal_id,
                    symbol=symbol,
                    signal_type=signal_data['type'],
                    strength=signal_data['strength'],
                    confidence=signal_data['confidence'],
                    strategy_id=strategy.strategy_id,
                    analysis_data=signal_data.get('analysis', {}),
                    timestamp=datetime.now()
                )
                
                return signal
            
            return None
            
        except Exception as e:
            self.logger.error(f"生成交易信号失败: {str(e)}")
            return None
    
    async def _generate_professional_signal(self, symbol: str) -> Optional[Dict[str, Any]]:
        """生成基于专业数据的信号"""
        try:
            # 获取综合专业分析
            analysis_result = await tushare_professional_service.get_comprehensive_professional_analysis(symbol, True)
            
            if analysis_result.success:
                data = analysis_result.data
                comprehensive_rating = data.get('comprehensive_rating', {})
                
                overall_score = comprehensive_rating.get('overall_score', 50)
                recommendation = comprehensive_rating.get('investment_recommendation', 'hold')
                
                # 根据专业分析结果生成信号
                if recommendation in ['strong_buy', 'buy'] and overall_score > 70:
                    return {
                        'type': 'buy',
                        'strength': min(95, overall_score + 10),
                        'confidence': 80,
                        'analysis': {
                            'professional_score': overall_score,
                            'recommendation': recommendation,
                            'data_completeness': data.get('report_completeness', 0)
                        }
                    }
                elif recommendation in ['sell', 'strong_sell'] and overall_score < 40:
                    return {
                        'type': 'sell',
                        'strength': min(95, 100 - overall_score + 10),
                        'confidence': 75,
                        'analysis': {
                            'professional_score': overall_score,
                            'recommendation': recommendation,
                            'data_completeness': data.get('report_completeness', 0)
                        }
                    }
            
            return None
            
        except Exception as e:
            self.logger.warning(f"专业信号生成失败: {str(e)}")
            return None
    
    async def _generate_ai_enhanced_signal(self, symbol: str) -> Optional[Dict[str, Any]]:
        """生成AI增强信号"""
        try:
            # 获取高价值综合分析
            analysis_result = await high_value_analysis_engine.get_comprehensive_investment_analysis(
                symbol, AnalysisLevel.EXPERT
            )
            
            if analysis_result.success:
                data = analysis_result.data
                assessment = data.get('comprehensive_assessment', {})
                
                overall_score = assessment.get('overall_score', 50)
                investment_signals = assessment.get('investment_signals', [])
                
                # 寻找强信号
                strong_signals = [s for s in investment_signals if s.get('strength', 0) > 70]
                
                if strong_signals:
                    primary_signal = strong_signals[0]
                    signal_type = primary_signal.get('signal_type', 'hold')
                    
                    if signal_type in ['strong_buy', 'buy']:
                        return {
                            'type': 'buy',
                            'strength': min(98, primary_signal.get('strength', 70) + 5),
                            'confidence': primary_signal.get('confidence', 70),
                            'analysis': {
                                'ai_score': overall_score,
                                'signal_reasoning': primary_signal.get('reasoning', []),
                                'expected_return': primary_signal.get('expected_return')
                            }
                        }
                    elif signal_type in ['sell', 'strong_sell']:
                        return {
                            'type': 'sell',
                            'strength': min(95, primary_signal.get('strength', 70)),
                            'confidence': primary_signal.get('confidence', 70),
                            'analysis': {
                                'ai_score': overall_score,
                                'signal_reasoning': primary_signal.get('reasoning', [])
                            }
                        }
            
            return None
            
        except Exception as e:
            self.logger.warning(f"AI增强信号生成失败: {str(e)}")
            return None
    
    async def _generate_momentum_signal(self, symbol: str) -> Optional[Dict[str, Any]]:
        """生成动量信号"""
        try:
            # 获取实时K线数据
            klines_result = await self.qmt_client.get_realtime_klines(symbol, '5m', 60)
            if not klines_result.success:
                return None
            
            df = klines_result.data
            
            # 计算动量指标
            recent_returns = df['close'].pct_change().iloc[-10:].mean()
            volume_trend = df['volume'].iloc[-5:].mean() / df['volume'].iloc[-10:-5].mean()
            
            # 生成动量信号
            momentum_strength = abs(recent_returns) * 1000  # 放大到合适范围
            
            if recent_returns > 0.01 and volume_trend > 1.2:  # 上涨动量
                return {
                    'type': 'buy',
                    'strength': min(90, momentum_strength * 50),
                    'confidence': 65,
                    'analysis': {
                        'price_momentum': recent_returns,
                        'volume_momentum': volume_trend,
                        'signal_source': 'momentum'
                    }
                }
            elif recent_returns < -0.01 and volume_trend > 1.2:  # 下跌动量
                return {
                    'type': 'sell',
                    'strength': min(85, momentum_strength * 50),
                    'confidence': 60,
                    'analysis': {
                        'price_momentum': recent_returns,
                        'volume_momentum': volume_trend,
                        'signal_source': 'momentum'
                    }
                }
            
            return None
            
        except Exception as e:
            self.logger.warning(f"动量信号生成失败: {str(e)}")
            return None
    
    async def _process_trading_signal(self, signal: TradingSignal):
        """处理交易信号"""
        try:
            # 添加到待处理信号队列
            self.pending_signals[signal.signal_id] = signal
            self.performance_metrics['total_signals'] += 1
            
            strategy = self.active_strategies[signal.strategy_id]
            
            # 根据执行模式处理信号
            if strategy.execution_mode == ExecutionMode.FULLY_AUTO:
                # 全自动执行
                await self._execute_signal_automatically(signal)
            elif strategy.execution_mode == ExecutionMode.SEMI_AUTO:
                # 半自动执行 (记录日志，等待确认)
                self.logger.info(f"半自动信号待确认: {signal.signal_id} - {signal.symbol} {signal.signal_type} (强度:{signal.strength})")
                # 在实际应用中，这里可以发送通知给用户
            else:
                # 手动模式，仅记录信号
                self.logger.info(f"手动信号记录: {signal.signal_id} - {signal.symbol} {signal.signal_type}")
            
        except Exception as e:
            self.logger.error(f"处理交易信号失败: {str(e)}")
    
    async def _execute_signal_automatically(self, signal: TradingSignal):
        """自动执行交易信号"""
        try:
            strategy = self.active_strategies[signal.strategy_id]
            
            # 计算仓位大小
            position_size = await self._calculate_position_size(signal, strategy)
            if position_size <= 0:
                self.logger.warning(f"仓位大小计算结果为0，跳过执行: {signal.signal_id}")
                return
            
            # 获取当前价格
            quotes_result = await self.qmt_client.get_realtime_quotes([signal.symbol])
            if not quotes_result.success:
                self.logger.error(f"获取{signal.symbol}实时价格失败")
                return
            
            current_price = quotes_result.data[signal.symbol].current_price
            
            # 执行交易
            if signal.signal_type == 'buy':
                order_result = await self.qmt_client.place_order(
                    signal.symbol, 
                    OrderType.BUY, 
                    position_size, 
                    current_price * 1.002  # 稍微高于市价以确保成交
                )
            elif signal.signal_type == 'sell':
                order_result = await self.qmt_client.place_order(
                    signal.symbol,
                    OrderType.SELL,
                    position_size,
                    current_price * 0.998  # 稍微低于市价以确保成交
                )
            else:
                return
            
            # 记录执行订单
            if order_result.success:
                order = ExecutionOrder(
                    order_id=order_result.data.order_id,
                    signal_id=signal.signal_id,
                    symbol=signal.symbol,
                    order_type=OrderType.BUY if signal.signal_type == 'buy' else OrderType.SELL,
                    quantity=position_size,
                    price=current_price,
                    status=OrderStatus.PENDING,
                    strategy_id=signal.strategy_id,
                    created_at=datetime.now()
                )
                
                self.execution_orders[order.order_id] = order
                signal.executed = True
                
                self.logger.info(f"信号自动执行成功: {signal.signal_id} -> 订单: {order.order_id}")
                
                # 更新性能统计
                self.performance_metrics['executed_orders'] += 1
            else:
                self.logger.error(f"信号执行失败: {signal.signal_id} - {order_result.message}")
                
        except Exception as e:
            self.logger.error(f"自动执行信号失败: {str(e)}")
    
    async def _calculate_position_size(self, signal: TradingSignal, strategy: TradingStrategy) -> int:
        """计算仓位大小"""
        try:
            # 获取账户信息
            account_result = await self.qmt_client.get_account_info()
            if not account_result.success:
                return 0
            
            available_cash = account_result.data.available_cash
            
            # 获取当前价格
            quotes_result = await self.qmt_client.get_realtime_quotes([signal.symbol])
            if not quotes_result.success:
                return 0
            
            current_price = quotes_result.data[signal.symbol].current_price
            
            # 根据仓位大小策略计算
            if strategy.position_sizing == PositionSizing.FIXED:
                # 固定金额
                fixed_amount = strategy.risk_params.get('fixed_amount', 10000)
                position_size = int(fixed_amount / current_price / 100) * 100  # 整手
                
            elif strategy.position_sizing == PositionSizing.RISK_BASED:
                # 基于风险的仓位
                max_position_pct = strategy.risk_params.get('max_position_size', 0.1)
                max_position_value = available_cash * max_position_pct
                position_size = int(max_position_value / current_price / 100) * 100
                
            elif strategy.position_sizing == PositionSizing.VOLATILITY_BASED:
                # 基于波动率的仓位 (简化实现)
                volatility_factor = 0.5  # 简化
                max_position_pct = strategy.risk_params.get('max_position_size', 0.1) * volatility_factor
                max_position_value = available_cash * max_position_pct
                position_size = int(max_position_value / current_price / 100) * 100
                
            else:  # Kelly策略
                # Kelly公式 (简化实现)
                win_prob = signal.confidence / 100
                avg_win = 0.1  # 假设平均盈利10%
                avg_loss = 0.05  # 假设平均亏损5%
                kelly_fraction = (win_prob * avg_win - (1 - win_prob) * avg_loss) / avg_win
                kelly_fraction = max(0, min(0.25, kelly_fraction))  # 限制在0-25%之间
                
                kelly_position_value = available_cash * kelly_fraction
                position_size = int(kelly_position_value / current_price / 100) * 100
            
            # 应用最大仓位限制
            max_position_pct = strategy.risk_params.get('max_position_size', 0.1)
            max_allowed_shares = int(available_cash * max_position_pct / current_price / 100) * 100
            position_size = min(position_size, max_allowed_shares)
            
            return max(0, position_size)
            
        except Exception as e:
            self.logger.error(f"仓位大小计算失败: {str(e)}")
            return 0
    
    # ==================== 风险控制 ====================
    
    async def _risk_monitoring_loop(self):
        """风险监控循环"""
        self.logger.info("启动风险监控循环")
        
        try:
            while True:
                try:
                    # 更新每日P&L
                    await self._update_daily_pnl()
                    
                    # 检查每日最大亏损
                    max_daily_loss = self.default_risk_params.get('max_daily_loss', 0.02)
                    if self.daily_pnl < -self.total_capital * max_daily_loss:
                        if not self.max_daily_loss_reached:
                            self.max_daily_loss_reached = True
                            self.logger.warning(f"触发每日最大亏损限制: {self.daily_pnl:.2f}")
                            # 可以在这里添加紧急止损逻辑
                    
                    # 重置每日限制 (在新的一天开始时)
                    current_time = datetime.now()
                    if current_time.hour == 0 and current_time.minute < 5:
                        self.max_daily_loss_reached = False
                        self.daily_pnl = 0.0
                    
                    # 检查持仓风险
                    await self._check_position_risks()
                    
                    # 风险监控间隔
                    await asyncio.sleep(60)  # 每分钟检查一次
                    
                except Exception as e:
                    self.logger.error(f"风险监控循环异常: {str(e)}")
                    await asyncio.sleep(30)
                    
        except Exception as e:
            self.logger.error(f"风险监控循环致命错误: {str(e)}")
    
    async def _update_daily_pnl(self):
        """更新每日损益"""
        try:
            # 获取当前持仓
            positions_result = await self.qmt_client.get_positions()
            if positions_result.success:
                total_pnl = sum([pos.pnl for pos in positions_result.data])
                self.daily_pnl = total_pnl
            
        except Exception as e:
            self.logger.warning(f"更新每日P&L失败: {str(e)}")
    
    async def _check_position_risks(self):
        """检查持仓风险"""
        try:
            positions_result = await self.qmt_client.get_positions()
            if not positions_result.success:
                return
            
            for position in positions_result.data:
                # 检查止损
                if position.pnl_ratio < -5:  # 亏损超过5%
                    self.logger.warning(f"{position.symbol}触发止损条件，亏损{position.pnl_ratio:.2f}%")
                    # 在实际应用中，这里可以自动执行止损
                
                # 检查持仓时间
                # 可以添加持仓时间过长的处理逻辑
                
        except Exception as e:
            self.logger.warning(f"持仓风险检查失败: {str(e)}")
    
    # ==================== 策略监控 ====================
    
    async def _strategy_monitoring_loop(self):
        """策略监控循环"""
        self.logger.info("启动策略监控循环")
        
        try:
            while True:
                try:
                    # 更新策略性能
                    await self._update_strategy_performance()
                    
                    # 清理过期信号
                    await self._cleanup_expired_signals()
                    
                    # 更新订单状态
                    await self._update_order_status()
                    
                    # 策略监控间隔
                    await asyncio.sleep(300)  # 每5分钟检查一次
                    
                except Exception as e:
                    self.logger.error(f"策略监控循环异常: {str(e)}")
                    await asyncio.sleep(60)
                    
        except Exception as e:
            self.logger.error(f"策略监控循环致命错误: {str(e)}")
    
    async def _update_strategy_performance(self):
        """更新策略性能"""
        try:
            for strategy_id, strategy in self.active_strategies.items():
                # 计算策略相关订单的表现
                strategy_orders = [o for o in self.execution_orders.values() if o.strategy_id == strategy_id]
                
                if strategy_orders:
                    # 简化的性能计算
                    successful_orders = len([o for o in strategy_orders if o.status == OrderStatus.FILLED])
                    total_orders = len(strategy_orders)
                    
                    strategy.performance['win_rate'] = (successful_orders / total_orders * 100) if total_orders > 0 else 0
                    
                    # 更新总体性能指标
                    self.performance_metrics['win_rate'] = (
                        sum([s.performance['win_rate'] for s in self.active_strategies.values()]) / 
                        len(self.active_strategies)
                    ) if self.active_strategies else 0
                    
        except Exception as e:
            self.logger.warning(f"策略性能更新失败: {str(e)}")
    
    async def _cleanup_expired_signals(self):
        """清理过期信号"""
        try:
            current_time = datetime.now()
            expired_signals = []
            
            for signal_id, signal in self.pending_signals.items():
                # 信号超过1小时未执行则过期
                if (current_time - signal.timestamp).seconds > 3600:
                    expired_signals.append(signal_id)
            
            for signal_id in expired_signals:
                del self.pending_signals[signal_id]
                self.logger.debug(f"清理过期信号: {signal_id}")
                
        except Exception as e:
            self.logger.warning(f"清理过期信号失败: {str(e)}")
    
    async def _update_order_status(self):
        """更新订单状态"""
        try:
            # 获取所有委托订单
            orders_result = await self.qmt_client.get_orders()
            if not orders_result.success:
                return
            
            qmt_orders = {order.order_id: order for order in orders_result.data}
            
            # 更新执行订单状态
            for execution_order in self.execution_orders.values():
                if execution_order.order_id in qmt_orders:
                    qmt_order = qmt_orders[execution_order.order_id]
                    execution_order.status = qmt_order.status
                    
                    if qmt_order.status == OrderStatus.FILLED:
                        execution_order.executed_at = datetime.now()
                        self.performance_metrics['successful_orders'] += 1
                    elif qmt_order.status in [OrderStatus.CANCELLED, OrderStatus.REJECTED]:
                        self.performance_metrics['failed_orders'] += 1
                        
        except Exception as e:
            self.logger.warning(f"订单状态更新失败: {str(e)}")
    
    async def get_service_statistics(self) -> Dict[str, Any]:
        """获取服务统计信息"""
        try:
            return {
                'service_name': 'strategy_execution_engine',
                'service_status': 'healthy' if self.is_healthy else 'unhealthy',
                'active_strategies': len(self.active_strategies),
                'pending_signals': len(self.pending_signals),
                'execution_orders': len(self.execution_orders),
                'daily_pnl': self.daily_pnl,
                'max_daily_loss_reached': self.max_daily_loss_reached,
                'performance_metrics': self.performance_metrics,
                'supported_strategy_types': [t.value for t in StrategyType],
                'supported_execution_modes': [m.value for m in ExecutionMode],
                'supported_position_sizing': [p.value for p in PositionSizing],
                'service_level': 'professional'
            }
        except Exception as e:
            return {'error': str(e)}


# 全局服务实例
strategy_execution_engine = StrategyExecutionEngine()


# 便捷访问函数
async def create_strategy(name: str, strategy_type: StrategyType, symbols: List[str],
                        execution_mode: ExecutionMode = ExecutionMode.SEMI_AUTO) -> DataResponse[str]:
    """创建策略的便捷函数"""
    if not strategy_execution_engine.is_healthy:
        await strategy_execution_engine.initialize()
    return await strategy_execution_engine.create_strategy(name, strategy_type, symbols, execution_mode)


async def get_all_strategies_status() -> DataResponse[Dict[str, Any]]:
    """获取所有策略状态的便捷函数"""
    if not strategy_execution_engine.is_healthy:
        await strategy_execution_engine.initialize()
    return await strategy_execution_engine.get_strategy_status()