"""
策略服务核心实现

提供策略全生命周期管理功能：
1. 策略注册、配置和管理
2. 策略执行和信号生成
3. 策略性能监控和优化
4. 策略参数调优和回测
"""

import asyncio
import logging
import uuid
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from decimal import Decimal

from L_SERVICE.strategy_service.models.strategy_models import (
    Strategy, StrategyParameter, TradingSignal, 
    StrategyExecutionResult, StrategyPerformance,
    StrategyType, StrategyStatus, SignalType
)
from L_SERVICE.strategy_service.interfaces.strategy_interface import IStrategyService, IStrategyEngine, ISignalProcessor
from L_SERVICE.base.services.base_service import BaseService
from L_SERVICE.base.models.event_models import Event, EventType
from L_SERVICE.base.models.service_models import ServiceMetrics, HealthStatus, HealthCheckLevel


class StrategyService(BaseService, IStrategyService):
    """策略服务核心实现"""
    
    def __init__(self, config: Dict[str, Any], event_bus=None):
        super().__init__(config, event_bus)
        
        # 策略管理
        self._strategies: Dict[str, Strategy] = {}
        self._strategy_engines: Dict[str, IStrategyEngine] = {}
        self._running_strategies: Dict[str, bool] = {}
        
        # 信号处理
        self._signal_processors: List[ISignalProcessor] = []
        self._signal_history: List[TradingSignal] = []
        
        # 执行统计
        self._execution_stats: Dict[str, Dict] = {}
        
        # 配置参数
        self.max_concurrent_strategies = config.get('max_concurrent_strategies', 10)
        self.signal_buffer_size = config.get('signal_buffer_size', 1000)
        self.performance_window_days = config.get('performance_window_days', 30)
        
    async def initialize(self) -> None:
        """初始化策略服务"""
        await super().initialize()
        
        # 加载已保存的策略
        await self._load_saved_strategies()
        
        # 初始化信号处理器
        await self._initialize_signal_processors()
        
        # 启动策略健康监控
        asyncio.create_task(self._strategy_health_monitor())
        
        self.logger.info(f"Strategy service initialized with {len(self._strategies)} strategies")
    
    async def create_strategy(self, strategy_data: Dict[str, Any]) -> Strategy:
        """创建新策略"""
        async with self._track_request("create_strategy"):
            try:
                # 验证策略数据
                strategy = Strategy(**strategy_data)
                
                # 检查策略名称唯一性
                if any(s.name == strategy.name for s in self._strategies.values()):
                    raise ValueError(f"策略名称已存在: {strategy.name}")
                
                # 验证策略参数
                await self._validate_strategy_parameters(strategy)
                
                # 保存策略
                self._strategies[strategy.id] = strategy
                
                # 初始化执行统计
                self._execution_stats[strategy.id] = {
                    'executions': 0,
                    'signals_generated': 0,
                    'last_execution': None,
                    'total_runtime_ms': 0,
                    'success_rate': 1.0
                }
                
                # 发布策略创建事件
                await self._publish_event(Event(
                    type=EventType.STRATEGY_CREATED,
                    data={'strategy_id': strategy.id, 'strategy_name': strategy.name},
                    metadata={'service': self.service_name}
                ))
                
                self.logger.info(f"Strategy created: {strategy.name} ({strategy.id})")
                return strategy
                
            except Exception as e:
                self.logger.error(f"Failed to create strategy: {e}")
                raise
    
    async def update_strategy(self, strategy_id: str, updates: Dict[str, Any]) -> Strategy:
        """更新策略配置"""
        async with self._track_request("update_strategy"):
            try:
                if strategy_id not in self._strategies:
                    raise ValueError(f"策略不存在: {strategy_id}")
                
                strategy = self._strategies[strategy_id]
                
                # 检查策略是否正在运行
                if self._running_strategies.get(strategy_id, False):
                    raise ValueError(f"策略正在运行，无法更新: {strategy.name}")
                
                # 应用更新
                for field, value in updates.items():
                    if hasattr(strategy, field):
                        setattr(strategy, field, value)
                
                strategy.updated_at = datetime.now()
                
                # 发布更新事件
                await self._publish_event(Event(
                    type=EventType.STRATEGY_UPDATED,
                    data={'strategy_id': strategy_id, 'updates': updates},
                    metadata={'service': self.service_name}
                ))
                
                self.logger.info(f"Strategy updated: {strategy.name}")
                return strategy
                
            except Exception as e:
                self.logger.error(f"Failed to update strategy {strategy_id}: {e}")
                raise
    
    async def delete_strategy(self, strategy_id: str) -> bool:
        """删除策略"""
        async with self._track_request("delete_strategy"):
            try:
                if strategy_id not in self._strategies:
                    return False
                
                strategy = self._strategies[strategy_id]
                
                # 确保策略未在运行
                if self._running_strategies.get(strategy_id, False):
                    await self.stop_strategy(strategy_id)
                
                # 删除策略
                del self._strategies[strategy_id]
                if strategy_id in self._strategy_engines:
                    del self._strategy_engines[strategy_id]
                if strategy_id in self._execution_stats:
                    del self._execution_stats[strategy_id]
                if strategy_id in self._running_strategies:
                    del self._running_strategies[strategy_id]
                
                # 发布删除事件
                await self._publish_event(Event(
                    type=EventType.STRATEGY_DELETED,
                    data={'strategy_id': strategy_id, 'strategy_name': strategy.name},
                    metadata={'service': self.service_name}
                ))
                
                self.logger.info(f"Strategy deleted: {strategy.name}")
                return True
                
            except Exception as e:
                self.logger.error(f"Failed to delete strategy {strategy_id}: {e}")
                raise
    
    async def get_strategy(self, strategy_id: str) -> Optional[Strategy]:
        """获取策略信息"""
        return self._strategies.get(strategy_id)
    
    async def list_strategies(self, filters: Optional[Dict[str, Any]] = None) -> List[Strategy]:
        """列出策略"""
        strategies = list(self._strategies.values())
        
        if filters:
            # 应用过滤器
            if 'status' in filters:
                strategies = [s for s in strategies if s.status == filters['status']]
            if 'strategy_type' in filters:
                strategies = [s for s in strategies if s.strategy_type == filters['strategy_type']]
            if 'created_by' in filters:
                strategies = [s for s in strategies if s.created_by == filters['created_by']]
        
        return strategies
    
    async def start_strategy(self, strategy_id: str) -> bool:
        """启动策略"""
        async with self._track_request("start_strategy"):
            try:
                if strategy_id not in self._strategies:
                    raise ValueError(f"策略不存在: {strategy_id}")
                
                strategy = self._strategies[strategy_id]
                
                # 检查策略状态
                if strategy.status == StrategyStatus.ERROR:
                    raise ValueError(f"策略处于错误状态: {strategy.name}")
                
                # 检查并发限制
                running_count = sum(self._running_strategies.values())
                if running_count >= self.max_concurrent_strategies:
                    raise ValueError(f"已达到最大并发策略数量: {self.max_concurrent_strategies}")
                
                # 获取或创建策略引擎
                engine = await self._get_or_create_strategy_engine(strategy)
                
                # 启动策略
                self._running_strategies[strategy_id] = True
                strategy.status = StrategyStatus.ACTIVE
                
                # 启动策略执行任务
                asyncio.create_task(self._run_strategy_loop(strategy_id))
                
                # 发布启动事件
                await self._publish_event(Event(
                    type=EventType.STRATEGY_STARTED,
                    data={'strategy_id': strategy_id, 'strategy_name': strategy.name},
                    metadata={'service': self.service_name}
                ))
                
                self.logger.info(f"Strategy started: {strategy.name}")
                return True
                
            except Exception as e:
                self.logger.error(f"Failed to start strategy {strategy_id}: {e}")
                # 确保清理状态
                self._running_strategies[strategy_id] = False
                if strategy_id in self._strategies:
                    self._strategies[strategy_id].status = StrategyStatus.ERROR
                raise
    
    async def stop_strategy(self, strategy_id: str) -> bool:
        """停止策略"""
        async with self._track_request("stop_strategy"):
            try:
                if strategy_id not in self._strategies:
                    return False
                
                strategy = self._strategies[strategy_id]
                
                # 停止策略执行
                self._running_strategies[strategy_id] = False
                strategy.status = StrategyStatus.STOPPED
                
                # 发布停止事件
                await self._publish_event(Event(
                    type=EventType.STRATEGY_STOPPED,
                    data={'strategy_id': strategy_id, 'strategy_name': strategy.name},
                    metadata={'service': self.service_name}
                ))
                
                self.logger.info(f"Strategy stopped: {strategy.name}")
                return True
                
            except Exception as e:
                self.logger.error(f"Failed to stop strategy {strategy_id}: {e}")
                return False
    
    async def execute_strategy(self, strategy_id: str, 
                             market_data: Dict[str, Any]) -> StrategyExecutionResult:
        """执行策略"""
        async with self._track_request("execute_strategy"):
            start_time = datetime.now()
            
            try:
                if strategy_id not in self._strategies:
                    raise ValueError(f"策略不存在: {strategy_id}")
                
                strategy = self._strategies[strategy_id]
                engine = await self._get_or_create_strategy_engine(strategy)
                
                # 执行策略
                signals = await engine.generate_signals(market_data)
                
                # 处理信号
                processed_signals = []
                for signal in signals:
                    processed_signal = await self._process_signal(signal, strategy)
                    processed_signals.append(processed_signal)
                    
                    # 添加到历史记录
                    self._signal_history.append(processed_signal)
                    
                    # 限制历史记录大小
                    if len(self._signal_history) > self.signal_buffer_size:
                        self._signal_history = self._signal_history[-self.signal_buffer_size:]
                
                # 计算执行时长
                execution_duration = (datetime.now() - start_time).total_seconds() * 1000
                
                # 更新执行统计
                stats = self._execution_stats.get(strategy_id, {})
                stats['executions'] = stats.get('executions', 0) + 1
                stats['signals_generated'] = stats.get('signals_generated', 0) + len(processed_signals)
                stats['last_execution'] = datetime.now()
                stats['total_runtime_ms'] = stats.get('total_runtime_ms', 0) + execution_duration
                
                # 创建执行结果
                result = StrategyExecutionResult(
                    strategy_id=strategy_id,
                    success=True,
                    signals_generated=processed_signals,
                    execution_duration_ms=execution_duration,
                    symbols_processed=list(market_data.keys()),
                    data_points_used=sum(len(v) if isinstance(v, list) else 1 
                                       for v in market_data.values())
                )
                
                # 发布执行完成事件
                await self._publish_event(Event(
                    type=EventType.STRATEGY_EXECUTED,
                    data={
                        'strategy_id': strategy_id,
                        'signals_count': len(processed_signals),
                        'execution_time_ms': execution_duration
                    },
                    metadata={'service': self.service_name}
                ))
                
                return result
                
            except Exception as e:
                execution_duration = (datetime.now() - start_time).total_seconds() * 1000
                
                # 更新错误统计
                stats = self._execution_stats.get(strategy_id, {})
                stats['executions'] = stats.get('executions', 0) + 1
                stats['errors'] = stats.get('errors', 0) + 1
                stats['success_rate'] = 1 - (stats['errors'] / stats['executions'])
                
                # 创建错误结果
                result = StrategyExecutionResult(
                    strategy_id=strategy_id,
                    success=False,
                    signals_generated=[],
                    execution_duration_ms=execution_duration,
                    symbols_processed=[],
                    data_points_used=0,
                    error_message=str(e)
                )
                
                self.logger.error(f"Strategy execution failed {strategy_id}: {e}")
                return result
    
    async def get_strategy_signals(self, strategy_id: str, 
                                 start_time: Optional[datetime] = None,
                                 end_time: Optional[datetime] = None) -> List[TradingSignal]:
        """获取策略信号历史"""
        async with self._track_request("get_strategy_signals"):
            if strategy_id not in self._strategies:
                return []
            
            # 过滤信号
            signals = [s for s in self._signal_history if s.strategy_id == strategy_id]
            
            if start_time:
                signals = [s for s in signals if s.signal_time >= start_time]
            
            if end_time:
                signals = [s for s in signals if s.signal_time <= end_time]
            
            return sorted(signals, key=lambda x: x.signal_time, reverse=True)
    
    async def calculate_strategy_performance(self, strategy_id: str,
                                           evaluation_period_days: int = 30) -> StrategyPerformance:
        """计算策略绩效"""
        async with self._track_request("calculate_strategy_performance"):
            try:
                if strategy_id not in self._strategies:
                    raise ValueError(f"策略不存在: {strategy_id}")
                
                strategy = self._strategies[strategy_id]
                
                # 计算评估期间
                end_date = datetime.now().date()
                start_date = end_date - timedelta(days=evaluation_period_days)
                
                # 获取期间信号
                signals = await self.get_strategy_signals(
                    strategy_id, 
                    datetime.combine(start_date, datetime.min.time()),
                    datetime.combine(end_date, datetime.max.time())
                )
                
                # 计算绩效指标 (简化实现，实际需要价格数据)
                total_trades = len([s for s in signals if s.signal_type in [SignalType.BUY, SignalType.SELL]])
                buy_signals = len([s for s in signals if s.signal_type == SignalType.BUY])
                sell_signals = len([s for s in signals if s.signal_type == SignalType.SELL])
                
                # 模拟绩效计算 (实际需要与交易数据和市场数据结合)
                performance = StrategyPerformance(
                    strategy_id=strategy_id,
                    evaluation_period_start=start_date,
                    evaluation_period_end=end_date,
                    total_return=Decimal('0.05'),  # 示例数据
                    annualized_return=Decimal('0.15'),
                    benchmark_return=Decimal('0.03'),
                    alpha=Decimal('0.02'),
                    volatility=Decimal('0.18'),
                    max_drawdown=Decimal('0.08'),
                    var_95=Decimal('-0.025'),
                    beta=Decimal('1.2'),
                    sharpe_ratio=Decimal('0.83'),
                    sortino_ratio=Decimal('1.15'),
                    calmar_ratio=Decimal('1.88'),
                    total_trades=total_trades,
                    winning_trades=max(0, buy_signals - sell_signals),
                    losing_trades=max(0, sell_signals - buy_signals),
                    win_rate=Decimal('0.6'),
                    profit_factor=Decimal('1.5'),
                    avg_trade_return=Decimal('0.02'),
                    turnover_rate=Decimal('2.5')
                )
                
                return performance
                
            except Exception as e:
                self.logger.error(f"Failed to calculate performance for {strategy_id}: {e}")
                raise
    
    async def optimize_strategy_parameters(self, strategy_id: str,
                                         optimization_config: Dict[str, Any]) -> Dict[str, Any]:
        """优化策略参数"""
        async with self._track_request("optimize_strategy_parameters"):
            try:
                if strategy_id not in self._strategies:
                    raise ValueError(f"策略不存在: {strategy_id}")
                
                strategy = self._strategies[strategy_id]
                
                # 获取可优化参数
                optimizable_params = [
                    name for name, value in strategy.parameters.items()
                    # 实际需要检查参数配置中的is_optimizable标志
                ]
                
                if not optimizable_params:
                    raise ValueError("策略没有可优化的参数")
                
                # 模拟优化过程 (实际需要实现具体优化算法)
                optimization_results = {
                    'original_parameters': strategy.parameters.copy(),
                    'optimized_parameters': strategy.parameters.copy(),  # 示例
                    'optimization_history': [],
                    'improvement_ratio': 0.15,
                    'iterations': 100,
                    'best_score': 0.85
                }
                
                # 记录优化历史
                self.logger.info(f"Parameter optimization completed for {strategy.name}")
                return optimization_results
                
            except Exception as e:
                self.logger.error(f"Failed to optimize parameters for {strategy_id}: {e}")
                raise
    
    async def validate_strategy_config(self, strategy_config: Dict[str, Any]) -> Dict[str, Any]:
        """验证策略配置"""
        async with self._track_request("validate_strategy_config"):
            try:
                # 使用Pydantic进行基础验证
                strategy = Strategy(**strategy_config)
                
                # 业务逻辑验证
                validation_results = {
                    'is_valid': True,
                    'warnings': [],
                    'errors': [],
                    'suggestions': []
                }
                
                # 检查股票池
                if not strategy.universe:
                    validation_results['warnings'].append("策略未设置股票池")
                
                # 检查风险参数
                if strategy.max_position_ratio > Decimal('0.3'):
                    validation_results['warnings'].append("最大持仓比例过高，建议不超过30%")
                
                # 检查参数合理性
                if strategy.parameters:
                    for param_name, param_value in strategy.parameters.items():
                        if isinstance(param_value, (int, float)) and param_value < 0:
                            validation_results['warnings'].append(f"参数 {param_name} 为负值，请检查")
                
                return validation_results
                
            except Exception as e:
                return {
                    'is_valid': False,
                    'warnings': [],
                    'errors': [str(e)],
                    'suggestions': ['请检查策略配置格式和必填字段']
                }
    
    async def get_service_metrics(self) -> ServiceMetrics:
        """获取服务指标"""
        return ServiceMetrics(
            service_name=self.service_name,
            total_requests=self.request_count,
            active_requests=len(self.active_requests),
            error_rate=self.error_rate,
            avg_response_time_ms=self.avg_response_time_ms,
            custom_metrics={
                'strategies_count': len(self._strategies),
                'running_strategies_count': sum(self._running_strategies.values()),
                'signals_in_buffer': len(self._signal_history),
                'total_executions': sum(stats.get('executions', 0) for stats in self._execution_stats.values())
            }
        )
    
    async def health_check(self, level: HealthCheckLevel = HealthCheckLevel.BASIC) -> HealthStatus:
        """健康检查"""
        try:
            checks = {'basic': True}
            
            if level in [HealthCheckLevel.DETAILED, HealthCheckLevel.DEEP]:
                # 检查策略引擎状态
                checks['strategy_engines'] = len(self._strategy_engines) > 0
                
                # 检查运行策略状态
                checks['running_strategies'] = any(self._running_strategies.values())
                
                # 检查错误率
                total_executions = sum(stats.get('executions', 0) for stats in self._execution_stats.values())
                total_errors = sum(stats.get('errors', 0) for stats in self._execution_stats.values())
                error_rate = total_errors / total_executions if total_executions > 0 else 0
                checks['error_rate_ok'] = error_rate < 0.1
            
            if level == HealthCheckLevel.DEEP:
                # 深度检查信号处理器
                checks['signal_processors'] = len(self._signal_processors) > 0
                
                # 检查内存使用
                checks['memory_usage_ok'] = len(self._signal_history) < self.signal_buffer_size * 0.9
            
            is_healthy = all(checks.values())
            
            return HealthStatus(
                is_healthy=is_healthy,
                details=checks,
                timestamp=datetime.now()
            )
            
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return HealthStatus(
                is_healthy=False,
                details={'error': str(e)},
                timestamp=datetime.now()
            )
    
    # 私有辅助方法
    
    async def _load_saved_strategies(self) -> None:
        """加载已保存的策略"""
        # 实际实现需要从持久化存储加载策略
        pass
    
    async def _initialize_signal_processors(self) -> None:
        """初始化信号处理器"""
        # 实际实现需要初始化各种信号处理器
        pass
    
    async def _validate_strategy_parameters(self, strategy: Strategy) -> None:
        """验证策略参数"""
        # 检查参数类型和范围
        for param_name, param_value in strategy.parameters.items():
            if param_name.startswith('period') and isinstance(param_value, int):
                if param_value <= 0:
                    raise ValueError(f"周期参数必须为正数: {param_name}={param_value}")
    
    async def _get_or_create_strategy_engine(self, strategy: Strategy) -> IStrategyEngine:
        """获取或创建策略引擎"""
        if strategy.id not in self._strategy_engines:
            # 根据策略类型创建对应引擎
            engine = await self._create_strategy_engine(strategy)
            self._strategy_engines[strategy.id] = engine
        
        return self._strategy_engines[strategy.id]
    
    async def _create_strategy_engine(self, strategy: Strategy) -> IStrategyEngine:
        """创建策略引擎"""
        # 根据策略类型创建对应的引擎实现
        # 实际实现需要工厂模式创建不同类型的策略引擎
        from L_SERVICE.strategy_service.engines.base_strategy_engine import BaseStrategyEngine
        return BaseStrategyEngine(strategy)
    
    async def _process_signal(self, signal: TradingSignal, strategy: Strategy) -> TradingSignal:
        """处理交易信号"""
        # 添加策略信息
        signal.strategy_name = strategy.name
        
        # 应用信号处理器
        for processor in self._signal_processors:
            signal = await processor.process_signal(signal)
        
        return signal
    
    async def _run_strategy_loop(self, strategy_id: str) -> None:
        """策略执行循环"""
        strategy = self._strategies[strategy_id]
        
        try:
            while self._running_strategies.get(strategy_id, False):
                # 获取市场数据 (实际需要调用市场数据服务)
                market_data = await self._get_market_data_for_strategy(strategy)
                
                # 执行策略
                if market_data:
                    await self.execute_strategy(strategy_id, market_data)
                
                # 根据策略频率等待
                await asyncio.sleep(self._get_strategy_interval(strategy))
                
        except Exception as e:
            self.logger.error(f"Strategy loop error for {strategy_id}: {e}")
            self._running_strategies[strategy_id] = False
            strategy.status = StrategyStatus.ERROR
    
    async def _get_market_data_for_strategy(self, strategy: Strategy) -> Dict[str, Any]:
        """获取策略所需的市场数据"""
        # 实际需要调用市场数据服务
        return {}
    
    def _get_strategy_interval(self, strategy: Strategy) -> float:
        """获取策略执行间隔"""
        frequency = strategy.frequency
        if frequency == '1d':
            return 86400  # 1天
        elif frequency == '1h':
            return 3600   # 1小时
        elif frequency == '5m':
            return 300    # 5分钟
        else:
            return 60     # 默认1分钟
    
    async def _strategy_health_monitor(self) -> None:
        """策略健康监控"""
        while True:
            try:
                current_time = datetime.now()
                
                # 检查每个运行中的策略
                for strategy_id, is_running in self._running_strategies.items():
                    if is_running:
                        strategy = self._strategies.get(strategy_id)
                        if strategy:
                            stats = self._execution_stats.get(strategy_id, {})
                            last_execution = stats.get('last_execution')
                            
                            # 检查是否长时间未执行
                            if last_execution:
                                time_since_last = (current_time - last_execution).total_seconds()
                                expected_interval = self._get_strategy_interval(strategy)
                                
                                if time_since_last > expected_interval * 2:
                                    self.logger.warning(
                                        f"Strategy {strategy.name} not executing as expected"
                                    )
                
                # 每分钟检查一次
                await asyncio.sleep(60)
                
            except Exception as e:
                self.logger.error(f"Strategy health monitor error: {e}")
                await asyncio.sleep(60)
    
    async def _publish_event(self, event: Event) -> None:
        """发布事件"""
        if self.event_bus:
            await self.event_bus.publish(event)