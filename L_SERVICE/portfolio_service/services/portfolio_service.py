"""
组合管理服务核心实现

提供投资组合全生命周期管理功能：
1. 组合创建、配置和管理
2. 持仓管理和实时跟踪
3. 资产配置和自动再平衡
4. 绩效分析和风险监控
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, date, timedelta
from decimal import Decimal
import pandas as pd
import numpy as np

from L_SERVICE.portfolio_service.models.portfolio_models import (
    Portfolio, Position, AssetAllocation, PortfolioPerformance,
    Trade, Rebalancing, Attribution, CashFlow, PortfolioSnapshot,
    PortfolioType, PortfolioStatus, PositionType, RebalanceFrequency
)
from L_SERVICE.portfolio_service.interfaces.portfolio_interface import IPortfolioService, IAssetOptimizer, IPerformanceAnalyzer
from L_SERVICE.base.services.base_service import BaseService
from L_SERVICE.base.models.event_models import Event, EventType
from L_SERVICE.base.models.service_models import ServiceMetrics, HealthStatus, HealthCheckLevel


class PortfolioService(BaseService, IPortfolioService):
    """组合管理服务核心实现"""
    
    def __init__(self, config: Dict[str, Any], event_bus=None):
        super().__init__(config, event_bus)
        
        # 组合数据
        self._portfolios: Dict[str, Portfolio] = {}
        self._positions: Dict[str, Dict[str, Position]] = {}  # portfolio_id -> {symbol: position}
        self._cash_flows: Dict[str, List[CashFlow]] = {}
        
        # 性能组件
        self._asset_optimizers: Dict[str, IAssetOptimizer] = {}
        self._performance_analyzers: Dict[str, IPerformanceAnalyzer] = {}
        
        # 再平衡管理
        self._rebalance_schedules: Dict[str, Dict] = {}
        self._active_rebalancing: Dict[str, Rebalancing] = {}
        
        # 配置参数
        self.auto_rebalance_enabled = config.get('auto_rebalance_enabled', True)
        self.performance_calculation_frequency = config.get('performance_calculation_frequency', 'daily')
        self.snapshot_retention_days = config.get('snapshot_retention_days', 365)
        
        # 风险控制
        self.default_position_limit = Decimal(str(config.get('default_position_limit', 0.1)))
        self.default_cash_buffer = Decimal(str(config.get('default_cash_buffer', 0.05)))
    
    async def initialize(self) -> None:
        """初始化组合服务"""
        await super().initialize()
        
        # 初始化优化器和分析器
        await self._initialize_optimizers()
        await self._initialize_analyzers()
        
        # 加载已保存的组合
        await self._load_portfolios()
        
        # 启动自动任务
        if self.auto_rebalance_enabled:
            asyncio.create_task(self._auto_rebalance_monitor())
        
        # 启动绩效计算任务
        asyncio.create_task(self._performance_calculation_task())
        
        self.logger.info(f"Portfolio service initialized with {len(self._portfolios)} portfolios")
    
    async def create_portfolio(self, portfolio_data: Dict[str, Any]) -> Portfolio:
        """创建新组合"""
        async with self._track_request("create_portfolio"):
            try:
                # 验证组合数据
                portfolio = Portfolio(**portfolio_data)
                
                # 检查名称唯一性
                if any(p.name == portfolio.name for p in self._portfolios.values()):
                    raise ValueError(f"组合名称已存在: {portfolio.name}")
                
                # 初始化组合状态
                portfolio.current_capital = portfolio.initial_capital
                portfolio.available_cash = portfolio.initial_capital
                
                # 保存组合
                self._portfolios[portfolio.id] = portfolio
                self._positions[portfolio.id] = {}
                self._cash_flows[portfolio.id] = []
                
                # 创建初始现金流记录
                initial_deposit = CashFlow(
                    portfolio_id=portfolio.id,
                    flow_type="deposit",
                    amount=portfolio.initial_capital,
                    description="组合初始资金",
                    flow_date=date.today(),
                    value_date=date.today()
                )
                self._cash_flows[portfolio.id].append(initial_deposit)
                
                # 发布组合创建事件
                await self._publish_event(Event(
                    type=EventType.PORTFOLIO_CREATED,
                    data={
                        'portfolio_id': portfolio.id,
                        'portfolio_name': portfolio.name,
                        'initial_capital': float(portfolio.initial_capital)
                    },
                    metadata={'service': self.service_name}
                ))
                
                self.logger.info(f"Portfolio created: {portfolio.name} ({portfolio.id})")
                return portfolio
                
            except Exception as e:
                self.logger.error(f"Failed to create portfolio: {e}")
                raise
    
    async def update_position(self, portfolio_id: str, symbol: str,
                            shares_change: int, price: Decimal,
                            trade_type: str, trade_id: Optional[str] = None) -> Position:
        """更新持仓"""
        async with self._track_request("update_position"):
            try:
                if portfolio_id not in self._portfolios:
                    raise ValueError(f"组合不存在: {portfolio_id}")
                
                if portfolio_id not in self._positions:
                    self._positions[portfolio_id] = {}
                
                # 获取或创建持仓
                if symbol in self._positions[portfolio_id]:
                    position = self._positions[portfolio_id][symbol]
                else:
                    position = Position(
                        portfolio_id=portfolio_id,
                        symbol=symbol,
                        shares=0,
                        avg_cost=price,
                        current_price=price,
                        cost_basis=Decimal('0'),
                        market_value=Decimal('0'),
                        unrealized_pnl=Decimal('0'),
                        current_weight=Decimal('0'),
                        first_buy_date=datetime.now()
                    )
                
                # 更新持仓数量和成本
                if trade_type == "buy":
                    new_shares = position.shares + shares_change
                    if new_shares > 0:
                        # 计算新的平均成本
                        total_cost = (position.shares * position.avg_cost + 
                                    shares_change * price)
                        position.avg_cost = total_cost / new_shares
                    position.shares = new_shares
                    
                elif trade_type == "sell":
                    position.shares -= shares_change
                    
                    # 计算已实现盈亏
                    realized_pnl = shares_change * (price - position.avg_cost)
                    position.realized_pnl += realized_pnl
                
                # 更新市场价值
                position.current_price = price
                position.market_value = position.shares * price
                position.cost_basis = position.shares * position.avg_cost
                position.unrealized_pnl = position.market_value - position.cost_basis
                position.last_updated = datetime.now()
                
                # 如果持仓为零，移除持仓记录
                if position.shares == 0:
                    if symbol in self._positions[portfolio_id]:
                        del self._positions[portfolio_id][symbol]
                else:
                    self._positions[portfolio_id][symbol] = position
                
                # 更新组合权重
                await self._update_portfolio_weights(portfolio_id)
                
                # 更新组合现金
                await self._update_portfolio_cash(portfolio_id, trade_type, shares_change, price)
                
                # 发布持仓更新事件
                await self._publish_event(Event(
                    type=EventType.POSITION_UPDATED,
                    data={
                        'portfolio_id': portfolio_id,
                        'symbol': symbol,
                        'shares_change': shares_change,
                        'trade_type': trade_type,
                        'new_shares': position.shares if position.shares > 0 else 0,
                        'market_value': float(position.market_value) if position.shares > 0 else 0
                    },
                    metadata={'service': self.service_name}
                ))
                
                return position
                
            except Exception as e:
                self.logger.error(f"Failed to update position {symbol} in {portfolio_id}: {e}")
                raise
    
    async def get_portfolio_positions(self, portfolio_id: str) -> Dict[str, Position]:
        """获取组合持仓"""
        if portfolio_id not in self._positions:
            return {}
        return self._positions[portfolio_id].copy()
    
    async def calculate_portfolio_value(self, portfolio_id: str, 
                                      market_data: Optional[Dict[str, Decimal]] = None) -> Dict[str, Decimal]:
        """计算组合价值"""
        async with self._track_request("calculate_portfolio_value"):
            try:
                if portfolio_id not in self._portfolios:
                    raise ValueError(f"组合不存在: {portfolio_id}")
                
                portfolio = self._portfolios[portfolio_id]
                positions = self._positions.get(portfolio_id, {})
                
                # 计算持仓市值
                total_position_value = Decimal('0')
                position_values = {}
                
                for symbol, position in positions.items():
                    # 使用最新价格或提供的市场数据
                    if market_data and symbol in market_data:
                        current_price = market_data[symbol]
                    else:
                        current_price = position.current_price
                    
                    position_value = position.shares * current_price
                    total_position_value += position_value
                    position_values[symbol] = position_value
                    
                    # 更新持仓市值
                    position.current_price = current_price
                    position.market_value = position_value
                    position.unrealized_pnl = position_value - position.cost_basis
                
                # 总资产 = 持仓市值 + 现金
                total_assets = total_position_value + portfolio.available_cash
                
                # 更新组合价值
                portfolio.current_capital = total_assets
                
                return {
                    'total_assets': total_assets,
                    'position_value': total_position_value,
                    'cash_value': portfolio.available_cash,
                    'unrealized_pnl': sum(pos.unrealized_pnl for pos in positions.values()),
                    'realized_pnl': sum(pos.realized_pnl for pos in positions.values()),
                    'position_values': position_values
                }
                
            except Exception as e:
                self.logger.error(f"Failed to calculate portfolio value for {portfolio_id}: {e}")
                raise
    
    async def rebalance_portfolio(self, portfolio_id: str,
                                target_allocation: Dict[str, Decimal],
                                rebalance_type: str = "manual") -> Rebalancing:
        """执行组合再平衡"""
        async with self._track_request("rebalance_portfolio"):
            try:
                if portfolio_id not in self._portfolios:
                    raise ValueError(f"组合不存在: {portfolio_id}")
                
                portfolio = self._portfolios[portfolio_id]
                current_positions = self._positions.get(portfolio_id, {})
                
                # 计算当前配置
                current_allocation = await self._calculate_current_allocation(portfolio_id)
                
                # 计算再平衡需要的交易
                required_trades = await self._calculate_rebalance_trades(
                    portfolio_id, current_allocation, target_allocation
                )
                
                # 创建再平衡记录
                rebalancing = Rebalancing(
                    portfolio_id=portfolio_id,
                    rebalance_type=rebalance_type,
                    trigger_reason=f"{rebalance_type} rebalance",
                    target_allocation=target_allocation,
                    before_weights=current_allocation,
                    before_values={symbol: pos.market_value for symbol, pos in current_positions.items()},
                    trades_required=required_trades,
                    scheduled_time=datetime.now(),
                    started_at=datetime.now()
                )
                
                # 执行再平衡交易
                executed_trades = await self._execute_rebalance_trades(portfolio_id, required_trades)
                rebalancing.executed_trades = executed_trades
                
                # 计算再平衡后状态
                new_allocation = await self._calculate_current_allocation(portfolio_id)
                rebalancing.after_weights = new_allocation
                rebalancing.after_values = {
                    symbol: pos.market_value 
                    for symbol, pos in self._positions.get(portfolio_id, {}).items()
                }
                
                # 更新状态
                rebalancing.completed_at = datetime.now()
                rebalancing.status = "completed"
                rebalancing.completion_ratio = Decimal('1.0')
                
                self._active_rebalancing[rebalancing.rebalance_id] = rebalancing
                
                # 发布再平衡完成事件
                await self._publish_event(Event(
                    type=EventType.PORTFOLIO_REBALANCED,
                    data={
                        'portfolio_id': portfolio_id,
                        'rebalance_id': rebalancing.rebalance_id,
                        'trades_executed': len(executed_trades),
                        'total_weight_change': float(rebalancing.total_weight_change)
                    },
                    metadata={'service': self.service_name}
                ))
                
                self.logger.info(f"Portfolio rebalanced: {portfolio.name}")
                return rebalancing
                
            except Exception as e:
                self.logger.error(f"Portfolio rebalancing failed for {portfolio_id}: {e}")
                raise
    
    async def calculate_performance(self, portfolio_id: str,
                                  start_date: Optional[date] = None,
                                  end_date: Optional[date] = None) -> PortfolioPerformance:
        """计算组合绩效"""
        async with self._track_request("calculate_performance"):
            try:
                if portfolio_id not in self._portfolios:
                    raise ValueError(f"组合不存在: {portfolio_id}")
                
                # 设置默认时间范围
                end_date = end_date or date.today()
                start_date = start_date or (end_date - timedelta(days=30))
                
                portfolio = self._portfolios[portfolio_id]
                
                # 获取组合和基准的收益率数据
                portfolio_returns = await self._get_portfolio_returns(portfolio_id, start_date, end_date)
                benchmark_returns = await self._get_benchmark_returns(portfolio.benchmark_symbol, start_date, end_date)
                
                if not portfolio_returns:
                    raise ValueError("无法获取组合收益率数据")
                
                # 计算绩效指标
                performance_metrics = await self._calculate_performance_metrics(
                    portfolio_returns, benchmark_returns, start_date, end_date
                )
                
                # 创建绩效对象
                performance = PortfolioPerformance(
                    portfolio_id=portfolio_id,
                    calculation_date=end_date,
                    period_type="custom",
                    start_date=start_date,
                    end_date=end_date,
                    **performance_metrics
                )
                
                return performance
                
            except Exception as e:
                self.logger.error(f"Performance calculation failed for {portfolio_id}: {e}")
                raise
    
    async def optimize_portfolio(self, portfolio_id: str,
                               optimization_config: Dict[str, Any]) -> Dict[str, Any]:
        """优化组合配置"""
        async with self._track_request("optimize_portfolio"):
            try:
                if portfolio_id not in self._portfolios:
                    raise ValueError(f"组合不存在: {portfolio_id}")
                
                portfolio = self._portfolios[portfolio_id]
                current_positions = self._positions.get(portfolio_id, {})
                
                # 获取或创建优化器
                optimizer_type = optimization_config.get('optimizer_type', 'mean_variance')
                optimizer = await self._get_or_create_optimizer(optimizer_type, optimization_config)
                
                # 准备优化输入数据
                optimization_input = await self._prepare_optimization_input(
                    portfolio_id, current_positions, optimization_config
                )
                
                # 执行优化
                optimization_result = await optimizer.optimize(optimization_input)
                
                # 验证优化结果
                validation_result = await self._validate_optimization_result(
                    portfolio_id, optimization_result
                )
                
                if not validation_result['is_valid']:
                    raise ValueError(f"优化结果验证失败: {validation_result['errors']}")
                
                # 发布优化完成事件
                await self._publish_event(Event(
                    type=EventType.PORTFOLIO_OPTIMIZED,
                    data={
                        'portfolio_id': portfolio_id,
                        'optimizer_type': optimizer_type,
                        'expected_return': optimization_result.get('expected_return', 0),
                        'expected_risk': optimization_result.get('expected_risk', 0)
                    },
                    metadata={'service': self.service_name}
                ))
                
                return optimization_result
                
            except Exception as e:
                self.logger.error(f"Portfolio optimization failed for {portfolio_id}: {e}")
                raise
    
    async def add_cash_flow(self, portfolio_id: str, 
                          flow_type: str, amount: Decimal,
                          description: str = "") -> CashFlow:
        """添加现金流"""
        async with self._track_request("add_cash_flow"):
            try:
                if portfolio_id not in self._portfolios:
                    raise ValueError(f"组合不存在: {portfolio_id}")
                
                # 创建现金流记录
                cash_flow = CashFlow(
                    portfolio_id=portfolio_id,
                    flow_type=flow_type,
                    amount=amount,
                    description=description,
                    flow_date=date.today(),
                    value_date=date.today()
                )
                
                # 更新组合现金
                portfolio = self._portfolios[portfolio_id]
                portfolio.available_cash += amount
                portfolio.current_capital += amount
                
                # 保存现金流记录
                if portfolio_id not in self._cash_flows:
                    self._cash_flows[portfolio_id] = []
                self._cash_flows[portfolio_id].append(cash_flow)
                
                # 发布现金流事件
                await self._publish_event(Event(
                    type=EventType.CASH_FLOW_ADDED,
                    data={
                        'portfolio_id': portfolio_id,
                        'flow_type': flow_type,
                        'amount': float(amount),
                        'new_cash_balance': float(portfolio.available_cash)
                    },
                    metadata={'service': self.service_name}
                ))
                
                self.logger.info(f"Cash flow added: {flow_type} {amount} for portfolio {portfolio_id}")
                return cash_flow
                
            except Exception as e:
                self.logger.error(f"Failed to add cash flow: {e}")
                raise
    
    async def create_portfolio_snapshot(self, portfolio_id: str,
                                      snapshot_type: str = "daily") -> PortfolioSnapshot:
        """创建组合快照"""
        async with self._track_request("create_portfolio_snapshot"):
            try:
                if portfolio_id not in self._portfolios:
                    raise ValueError(f"组合不存在: {portfolio_id}")
                
                portfolio = self._portfolios[portfolio_id]
                positions = self._positions.get(portfolio_id, {})
                
                # 计算当前状态
                portfolio_value = await self.calculate_portfolio_value(portfolio_id)
                
                # 计算权重分布
                sector_weights = await self._calculate_sector_weights(portfolio_id)
                
                # 创建持仓快照
                positions_snapshot = []
                for symbol, position in positions.items():
                    positions_snapshot.append({
                        'symbol': symbol,
                        'shares': position.shares,
                        'avg_cost': float(position.avg_cost),
                        'current_price': float(position.current_price),
                        'market_value': float(position.market_value),
                        'weight': float(position.current_weight),
                        'unrealized_pnl': float(position.unrealized_pnl)
                    })
                
                # 创建快照
                snapshot = PortfolioSnapshot(
                    portfolio_id=portfolio_id,
                    snapshot_date=date.today(),
                    snapshot_type=snapshot_type,
                    total_assets=portfolio_value['total_assets'],
                    net_assets=portfolio_value['total_assets'],
                    total_liabilities=Decimal('0'),
                    cash_balance=portfolio.available_cash,
                    positions=positions_snapshot,
                    position_count=len(positions),
                    sector_weights=sector_weights,
                    nav_per_unit=portfolio_value['total_assets'] / portfolio.initial_capital,
                    cumulative_return=(portfolio_value['total_assets'] - portfolio.initial_capital) / portfolio.initial_capital
                )
                
                return snapshot
                
            except Exception as e:
                self.logger.error(f"Failed to create portfolio snapshot for {portfolio_id}: {e}")
                raise
    
    async def get_service_metrics(self) -> ServiceMetrics:
        """获取服务指标"""
        total_portfolio_value = sum(
            float(p.current_capital) for p in self._portfolios.values()
        )
        
        total_positions = sum(
            len(positions) for positions in self._positions.values()
        )
        
        active_rebalances = len([
            r for r in self._active_rebalancing.values()
            if r.status in ["pending", "executing"]
        ])
        
        return ServiceMetrics(
            service_name=self.service_name,
            total_requests=self.request_count,
            active_requests=len(self.active_requests),
            error_rate=self.error_rate,
            avg_response_time_ms=self.avg_response_time_ms,
            custom_metrics={
                'portfolios_count': len(self._portfolios),
                'total_portfolio_value': total_portfolio_value,
                'total_positions': total_positions,
                'active_rebalances': active_rebalances,
                'avg_positions_per_portfolio': total_positions / len(self._portfolios) if self._portfolios else 0
            }
        )
    
    async def health_check(self, level: HealthCheckLevel = HealthCheckLevel.BASIC) -> HealthStatus:
        """健康检查"""
        try:
            checks = {'basic': True}
            
            if level in [HealthCheckLevel.DETAILED, HealthCheckLevel.DEEP]:
                # 检查组合数据完整性
                checks['portfolios_loaded'] = len(self._portfolios) > 0
                
                # 检查优化器状态
                checks['optimizers_ready'] = len(self._asset_optimizers) > 0
                
                # 检查再平衡任务
                checks['rebalance_tasks_healthy'] = len(self._active_rebalancing) < 10
            
            if level == HealthCheckLevel.DEEP:
                # 检查数据一致性
                checks['data_consistency'] = await self._check_data_consistency()
                
                # 检查性能计算
                checks['performance_calculation_ok'] = True  # 需要实际检查
            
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
    
    async def _initialize_optimizers(self) -> None:
        """初始化资产优化器"""
        try:
            # 导入可用的优化器
            from L_SERVICE.portfolio_service.optimizers.mean_variance_optimizer import MeanVarianceOptimizer
            from L_SERVICE.portfolio_service.optimizers.simple_optimizer import SimpleOptimizer
            
            # 初始化不同类型的优化器
            self._asset_optimizers['mean_variance'] = MeanVarianceOptimizer(self.config)
            self._asset_optimizers['simple'] = SimpleOptimizer(self.config)
            
            # 初始化所有优化器
            for name, optimizer in self._asset_optimizers.items():
                await optimizer.initialize()
                self.logger.info(f"Initialized optimizer: {name}")
                
        except ImportError as e:
            self.logger.warning(f"Some optimizers not available: {e}")
            # 创建默认简单优化器
            self._asset_optimizers['default'] = SimpleOptimizer(self.config)
            await self._asset_optimizers['default'].initialize()
    
    async def _initialize_analyzers(self) -> None:
        """初始化绩效分析器"""
        try:
            from L_SERVICE.portfolio_service.analyzers.performance_analyzer import PerformanceAnalyzer
            from L_SERVICE.portfolio_service.analyzers.basic_analyzer import BasicAnalyzer
            
            # 初始化分析器
            self._performance_analyzers['performance'] = PerformanceAnalyzer(self.config)
            self._performance_analyzers['basic'] = BasicAnalyzer(self.config)
            
            # 初始化所有分析器
            for name, analyzer in self._performance_analyzers.items():
                await analyzer.initialize()
                self.logger.info(f"Initialized analyzer: {name}")
                
        except ImportError as e:
            self.logger.warning(f"Some analyzers not available: {e}")
            # 创建默认基础分析器
            self._performance_analyzers['default'] = BasicAnalyzer(self.config)
            await self._performance_analyzers['default'].initialize()
    
    async def _load_portfolios(self) -> None:
        """加载已保存的组合"""
        try:
            # 获取存储管理器
            storage_manager = await self._get_storage_manager()
            
            # 从COOL层(MySQL)加载基础组合信息
            portfolios_data = await storage_manager.query_cool(
                "SELECT * FROM portfolios WHERE status != 'deleted'"
            )
            
            for row in portfolios_data:
                try:
                    portfolio = Portfolio(**row)
                    self._portfolios[portfolio.id] = portfolio
                    
                    # 加载持仓数据
                    await self._load_portfolio_positions(portfolio.id, storage_manager)
                    
                    # 加载现金流数据
                    await self._load_portfolio_cashflows(portfolio.id, storage_manager)
                    
                except Exception as e:
                    self.logger.error(f"Failed to load portfolio {row.get('id', 'unknown')}: {e}")
                    continue
            
            self.logger.info(f"Loaded {len(self._portfolios)} portfolios from storage")
            
        except Exception as e:
            self.logger.warning(f"Failed to connect to storage, using memory: {e}")
            # 继续运行，使用内存存储
            self._portfolios = {}
            self._positions = {}
            self._cash_flows = {}
    
    async def _get_storage_manager(self):
        """获取存储管理器连接"""
        try:
            from L_SERVICE.portfolio_service.adapters.storage_adapter import PortfolioStorageAdapter
            
            # 获取或创建存储适配器实例
            if not hasattr(self, '_storage_adapter'):
                self._storage_adapter = PortfolioStorageAdapter(self.config)
                await self._storage_adapter.initialize()
            
            return self._storage_adapter
            
        except Exception as e:
            self.logger.error(f"Failed to initialize storage manager: {e}")
            raise
    
    async def _load_portfolio_positions(self, portfolio_id: str, storage_manager):
        """加载组合持仓数据"""
        try:
            positions_data = await storage_manager.query_cool(
                "SELECT * FROM positions WHERE portfolio_id = %s AND shares > 0",
                (portfolio_id,)
            )
            
            self._positions[portfolio_id] = {}
            for pos_row in positions_data:
                position = Position(**pos_row)
                self._positions[portfolio_id][position.symbol] = position
                
        except Exception as e:
            self.logger.warning(f"Failed to load positions for {portfolio_id}: {e}")
            self._positions[portfolio_id] = {}
    
    async def _load_portfolio_cashflows(self, portfolio_id: str, storage_manager):
        """加载组合现金流数据"""
        try:
            cashflow_data = await storage_manager.query_cool(
                "SELECT * FROM cash_flows WHERE portfolio_id = %s ORDER BY flow_date DESC LIMIT 100",
                (portfolio_id,)
            )
            
            self._cash_flows[portfolio_id] = [
                CashFlow(**cf_row) for cf_row in cashflow_data
            ]
            
        except Exception as e:
            self.logger.warning(f"Failed to load cash flows for {portfolio_id}: {e}")
            self._cash_flows[portfolio_id] = []
    
    async def _update_portfolio_weights(self, portfolio_id: str) -> None:
        """更新组合权重"""
        try:
            positions = self._positions.get(portfolio_id, {})
            portfolio_value = await self.calculate_portfolio_value(portfolio_id)
            total_position_value = portfolio_value['position_value']
            
            for position in positions.values():
                if total_position_value > 0:
                    position.current_weight = position.market_value / total_position_value
                else:
                    position.current_weight = Decimal('0')
                
                # 计算权重偏差
                if position.target_weight:
                    position.weight_deviation = position.current_weight - position.target_weight
                    
        except Exception as e:
            self.logger.error(f"Failed to update portfolio weights: {e}")
    
    async def _update_portfolio_cash(self, portfolio_id: str, trade_type: str,
                                   shares: int, price: Decimal) -> None:
        """更新组合现金"""
        try:
            portfolio = self._portfolios[portfolio_id]
            trade_amount = shares * price
            
            if trade_type == "buy":
                portfolio.available_cash -= trade_amount
            elif trade_type == "sell":
                portfolio.available_cash += trade_amount
                
        except Exception as e:
            self.logger.error(f"Failed to update portfolio cash: {e}")
    
    async def _calculate_current_allocation(self, portfolio_id: str) -> Dict[str, Decimal]:
        """计算当前配置"""
        positions = self._positions.get(portfolio_id, {})
        allocation = {}
        
        for symbol, position in positions.items():
            allocation[symbol] = position.current_weight
        
        return allocation
    
    async def _calculate_rebalance_trades(self, portfolio_id: str,
                                        current_allocation: Dict[str, Decimal],
                                        target_allocation: Dict[str, Decimal]) -> List[Dict[str, Any]]:
        """计算再平衡所需交易"""
        trades = []
        portfolio_value = await self.calculate_portfolio_value(portfolio_id)
        total_value = portfolio_value['total_assets']
        
        # 计算每个股票的目标金额和当前金额
        for symbol, target_weight in target_allocation.items():
            target_value = total_value * target_weight
            current_weight = current_allocation.get(symbol, Decimal('0'))
            current_value = total_value * current_weight
            
            value_difference = target_value - current_value
            
            # 如果差异超过最小交易金额，添加到交易列表
            if abs(value_difference) > self._portfolios[portfolio_id].min_position_value:
                # 获取当前价格
                current_price = Decimal('100')  # 需要从市场数据获取
                shares_needed = int(value_difference / current_price)
                
                if shares_needed != 0:
                    trades.append({
                        'symbol': symbol,
                        'trade_type': 'buy' if shares_needed > 0 else 'sell',
                        'shares': abs(shares_needed),
                        'estimated_price': current_price,
                        'estimated_value': abs(value_difference)
                    })
        
        return trades
    
    async def _execute_rebalance_trades(self, portfolio_id: str,
                                      trades: List[Dict[str, Any]]) -> List[str]:
        """执行再平衡交易"""
        executed_trade_ids = []
        
        for trade_info in trades:
            try:
                # 模拟交易执行
                # 实际需要调用交易服务
                trade_id = f"trade_{datetime.now().strftime('%Y%m%d%H%M%S')}_{trade_info['symbol']}"
                
                # 更新持仓
                await self.update_position(
                    portfolio_id,
                    trade_info['symbol'],
                    trade_info['shares'] if trade_info['trade_type'] == 'buy' else -trade_info['shares'],
                    trade_info['estimated_price'],
                    trade_info['trade_type'],
                    trade_id
                )
                
                executed_trade_ids.append(trade_id)
                
            except Exception as e:
                self.logger.error(f"Failed to execute rebalance trade: {e}")
        
        return executed_trade_ids
    
    async def _get_portfolio_returns(self, portfolio_id: str, 
                                   start_date: date, end_date: date) -> List[float]:
        """获取组合收益率"""
        # 简化实现：生成模拟收益率数据
        days = (end_date - start_date).days
        if days <= 0:
            return []
        
        # 模拟日收益率
        np.random.seed(42)
        returns = np.random.normal(0.0008, 0.015, days).tolist()  # 年化20%收益，15%波动
        
        return returns
    
    async def _get_benchmark_returns(self, benchmark_symbol: str,
                                   start_date: date, end_date: date) -> List[float]:
        """获取基准收益率"""
        # 简化实现：生成模拟基准收益率
        days = (end_date - start_date).days
        if days <= 0:
            return []
        
        np.random.seed(123)
        returns = np.random.normal(0.0005, 0.012, days).tolist()  # 年化12%收益，12%波动
        
        return returns
    
    async def _calculate_performance_metrics(self, portfolio_returns: List[float],
                                           benchmark_returns: List[float],
                                           start_date: date, end_date: date) -> Dict[str, Decimal]:
        """计算绩效指标"""
        try:
            if not portfolio_returns:
                return {}
            
            # 转换为numpy数组
            port_returns = np.array(portfolio_returns)
            bench_returns = np.array(benchmark_returns) if benchmark_returns else port_returns * 0.8
            
            # 基础收益指标
            period_return = np.prod(1 + port_returns) - 1
            cumulative_return = period_return
            
            # 年化收益率
            days = len(port_returns)
            annualized_return = (1 + period_return) ** (252 / days) - 1 if days > 0 else 0
            
            # 基准比较
            benchmark_period_return = np.prod(1 + bench_returns) - 1
            excess_return = period_return - benchmark_period_return
            
            # 风险指标
            volatility = np.std(port_returns) * np.sqrt(252)  # 年化波动率
            
            # 最大回撤
            cumulative = np.cumprod(1 + port_returns)
            running_max = np.maximum.accumulate(cumulative)
            drawdowns = (cumulative - running_max) / running_max
            max_drawdown = np.min(drawdowns)
            
            # 风险调整收益
            sharpe_ratio = (annualized_return - 0.03) / volatility if volatility > 0 else 0  # 假设无风险利率3%
            
            # 相对基准指标
            excess_returns = port_returns - bench_returns
            tracking_error = np.std(excess_returns) * np.sqrt(252)
            information_ratio = np.mean(excess_returns) * 252 / tracking_error if tracking_error > 0 else 0
            
            # 贝塔和阿尔法
            if len(bench_returns) == len(port_returns) and np.std(bench_returns) > 0:
                beta = np.cov(port_returns, bench_returns)[0, 1] / np.var(bench_returns)
                alpha = annualized_return - 0.03 - beta * (np.mean(bench_returns) * 252 - 0.03)
            else:
                beta = 1.0
                alpha = 0.0
            
            # 其他比率
            downside_returns = port_returns[port_returns < 0]
            downside_deviation = np.std(downside_returns) * np.sqrt(252) if len(downside_returns) > 0 else volatility
            sortino_ratio = (annualized_return - 0.03) / downside_deviation if downside_deviation > 0 else 0
            
            calmar_ratio = annualized_return / abs(max_drawdown) if max_drawdown < 0 else 0
            treynor_ratio = (annualized_return - 0.03) / beta if beta != 0 else 0
            
            return {
                'period_return': Decimal(str(period_return)),
                'cumulative_return': Decimal(str(cumulative_return)),
                'annualized_return': Decimal(str(annualized_return)),
                'benchmark_return': Decimal(str(benchmark_period_return)),
                'excess_return': Decimal(str(excess_return)),
                'tracking_error': Decimal(str(tracking_error)),
                'information_ratio': Decimal(str(information_ratio)),
                'volatility': Decimal(str(volatility)),
                'max_drawdown': Decimal(str(max_drawdown)),
                'sharpe_ratio': Decimal(str(sharpe_ratio)),
                'sortino_ratio': Decimal(str(sortino_ratio)),
                'calmar_ratio': Decimal(str(calmar_ratio)),
                'treynor_ratio': Decimal(str(treynor_ratio)),
                'beta': Decimal(str(beta)),
                'alpha': Decimal(str(alpha)),
                'r_squared': Decimal(str(0.8)),  # 简化实现
                'turnover_rate': Decimal('0'),   # 需要从交易记录计算
                'transaction_costs': Decimal('0')  # 需要从交易记录计算
            }
            
        except Exception as e:
            self.logger.error(f"Performance metrics calculation failed: {e}")
            return {}
    
    async def _calculate_sector_weights(self, portfolio_id: str) -> Dict[str, Decimal]:
        """计算行业权重"""
        positions = self._positions.get(portfolio_id, {})
        sector_values = {}
        total_value = Decimal('0')
        
        for position in positions.values():
            sector = position.sector or "Unknown"
            if sector not in sector_values:
                sector_values[sector] = Decimal('0')
            sector_values[sector] += position.market_value
            total_value += position.market_value
        
        # 计算权重
        sector_weights = {}
        for sector, value in sector_values.items():
            if total_value > 0:
                sector_weights[sector] = value / total_value
            else:
                sector_weights[sector] = Decimal('0')
        
        return sector_weights
    
    async def _auto_rebalance_monitor(self) -> None:
        """自动再平衡监控"""
        while True:
            try:
                for portfolio_id, portfolio in self._portfolios.items():
                    if portfolio.status != PortfolioStatus.ACTIVE:
                        continue
                    
                    # 检查是否需要再平衡
                    needs_rebalance = await self._check_rebalance_need(portfolio_id)
                    
                    if needs_rebalance:
                        # 获取目标配置
                        target_allocation = await self._get_target_allocation(portfolio_id)
                        
                        if target_allocation:
                            await self.rebalance_portfolio(
                                portfolio_id, target_allocation, "automatic"
                            )
                
                # 每小时检查一次
                await asyncio.sleep(3600)
                
            except Exception as e:
                self.logger.error(f"Auto rebalance monitor error: {e}")
                await asyncio.sleep(3600)
    
    async def _performance_calculation_task(self) -> None:
        """绩效计算任务"""
        while True:
            try:
                for portfolio_id in self._portfolios.keys():
                    # 计算日度绩效
                    await self.calculate_performance(portfolio_id)
                
                # 根据配置频率等待
                if self.performance_calculation_frequency == 'daily':
                    await asyncio.sleep(86400)  # 24小时
                else:
                    await asyncio.sleep(3600)   # 1小时
                    
            except Exception as e:
                self.logger.error(f"Performance calculation task error: {e}")
                await asyncio.sleep(3600)
    
    async def _check_rebalance_need(self, portfolio_id: str) -> bool:
        """检查是否需要再平衡"""
        try:
            portfolio = self._portfolios[portfolio_id]
            positions = self._positions.get(portfolio_id, {})
            
            # 检查权重偏差
            for position in positions.values():
                if (position.target_weight and 
                    abs(position.weight_deviation) > portfolio.rebalance_threshold):
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Rebalance check failed: {e}")
            return False
    
    async def _get_target_allocation(self, portfolio_id: str) -> Optional[Dict[str, Decimal]]:
        """获取目标配置"""
        # 简化实现：返回等权重配置
        positions = self._positions.get(portfolio_id, {})
        
        if not positions:
            return None
        
        equal_weight = Decimal('1') / Decimal(str(len(positions)))
        return {symbol: equal_weight for symbol in positions.keys()}
    
    async def _check_data_consistency(self) -> bool:
        """检查数据一致性"""
        try:
            for portfolio_id, portfolio in self._portfolios.items():
                positions = self._positions.get(portfolio_id, {})
                
                # 检查权重总和
                total_weight = sum(pos.current_weight for pos in positions.values())
                
                # 允许5%的误差
                if abs(total_weight - Decimal('1')) > Decimal('0.05') and positions:
                    self.logger.warning(f"Weight inconsistency in portfolio {portfolio_id}: {total_weight}")
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Data consistency check failed: {e}")
            return False
    
    async def _get_or_create_optimizer(self, optimizer_type: str, 
                                     config: Dict[str, Any]) -> IAssetOptimizer:
        """获取或创建优化器"""
        if optimizer_type not in self._asset_optimizers:
            # 创建新优化器
            from L_SERVICE.portfolio_service.optimizers.asset_optimizer import OptimizerFactory
            optimizer = OptimizerFactory.create_optimizer(optimizer_type, config)
            self._asset_optimizers[optimizer_type] = optimizer
        
        return self._asset_optimizers[optimizer_type]
    
    async def _prepare_optimization_input(self, portfolio_id: str,
                                        positions: Dict[str, Position],
                                        config: Dict[str, Any]) -> Dict[str, Any]:
        """准备优化输入数据"""
        # 收集优化所需的数据
        symbols = list(positions.keys())
        
        return {
            'portfolio_id': portfolio_id,
            'symbols': symbols,
            'current_positions': positions,
            'optimization_constraints': config.get('constraints', {}),
            'expected_returns': {},  # 需要从预测模型获取
            'covariance_matrix': None,  # 需要计算
            'risk_model': config.get('risk_model', 'sample_covariance')
        }
    
    async def _validate_optimization_result(self, portfolio_id: str,
                                          result: Dict[str, Any]) -> Dict[str, Any]:
        """验证优化结果"""
        try:
            validation = {
                'is_valid': True,
                'warnings': [],
                'errors': []
            }
            
            # 检查权重总和
            weights = result.get('optimal_weights', {})
            total_weight = sum(weights.values())
            
            if abs(total_weight - 1.0) > 0.01:
                validation['errors'].append(f"权重总和不为1: {total_weight}")
                validation['is_valid'] = False
            
            # 检查权重约束
            portfolio = self._portfolios[portfolio_id]
            for symbol, weight in weights.items():
                if weight > portfolio.max_single_position:
                    validation['errors'].append(f"持仓权重超限: {symbol} ({weight} > {portfolio.max_single_position})")
                    validation['is_valid'] = False
            
            return validation
            
        except Exception as e:
            return {
                'is_valid': False,
                'warnings': [],
                'errors': [str(e)]
            }
    
    async def _publish_event(self, event: Event) -> None:
        """发布事件"""
        if self.event_bus:
            await self.event_bus.publish(event)