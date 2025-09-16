"""
Core Trading Service Implementation

Version: 1.0.0
Last Update: 2025-08-28
Author: Trading Service Team
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from decimal import Decimal
from datetime import datetime, timedelta
import uuid

from L_SERVICE.trading_service.interfaces.trading_interfaces import ITradingService
from L_SERVICE.trading_service.models.trading_models import (
    Order, OrderStatus, OrderType, OrderSide,
    ExecutionReport, TradingAccount, Position,
    RiskLimit, TradingSession, OrderValidation
)
from L_SERVICE.trading_service.services.order_manager import OrderManager
from L_SERVICE.trading_service.services.execution_engine import ExecutionEngine
from L_SERVICE.trading_service.services.risk_validator import RiskValidator
from L_SERVICE.trading_service.services.position_tracker import PositionTracker

from L_SERVICE.base.interfaces.service_interface import HealthStatus, HealthCheckLevel
from L_SERVICE.base.decorators.service_decorators import (
    track_performance, handle_service_errors,
    with_caching, validate_inputs, with_rate_limiting
)
from L_SERVICE.base.event_bus import EventBus, ServiceEvent


class TradingService(ITradingService):
    """交易服务核心实现"""
    
    def __init__(self, event_bus: EventBus):
        self.service_name = "TradingService"
        self.version = "1.0.0"
        self.event_bus = event_bus
        self.logger = logging.getLogger(__name__)
        
        # 核心组件
        self.order_manager = OrderManager()
        self.execution_engine = ExecutionEngine()
        self.risk_validator = RiskValidator()
        self.position_tracker = PositionTracker()
        
        # 服务状态
        self._is_running = False
        self._accounts = {}  # account_id -> TradingAccount
        self._active_sessions = {}  # session_id -> TradingSession
        self._order_cache = {}  # order_id -> Order
        
        # 性能指标
        self._metrics = {
            'orders_submitted': 0,
            'orders_filled': 0,
            'orders_cancelled': 0,
            'total_turnover': Decimal('0'),
            'avg_execution_time': 0.0,
            'risk_violations': 0
        }
        
        # 配置
        self.config = {
            'max_orders_per_second': 100,
            'max_order_value': Decimal('10000000'),  # 1000万
            'default_commission_rate': Decimal('0.001'),
            'order_timeout_seconds': 300,
            'risk_check_timeout': 5
        }
    
    async def start_service(self) -> bool:
        """启动交易服务"""
        try:
            self.logger.info("启动交易服务...")
            
            # 初始化核心组件
            await self.order_manager.initialize()
            await self.execution_engine.initialize()
            await self.risk_validator.initialize()
            await self.position_tracker.initialize()
            
            # 启动监控任务
            asyncio.create_task(self._monitoring_loop())
            asyncio.create_task(self._order_timeout_monitor())
            
            self._is_running = True
            
            # 发送服务启动事件
            await self.event_bus.publish(ServiceEvent(
                service_name=self.service_name,
                event_type="service_started",
                data={"version": self.version}
            ))
            
            self.logger.info("交易服务启动成功")
            return True
            
        except Exception as e:
            self.logger.error(f"交易服务启动失败: {str(e)}")
            return False
    
    async def stop_service(self) -> bool:
        """停止交易服务"""
        try:
            self.logger.info("停止交易服务...")
            
            # 取消所有活跃订单
            active_orders = [order for order in self._order_cache.values() if order.is_active]
            for order in active_orders:
                await self.cancel_order(order.id, "服务停止")
            
            self._is_running = False
            
            # 发送服务停止事件
            await self.event_bus.publish(ServiceEvent(
                service_name=self.service_name,
                event_type="service_stopped",
                data={"active_orders_cancelled": len(active_orders)}
            ))
            
            self.logger.info("交易服务已停止")
            return True
            
        except Exception as e:
            self.logger.error(f"交易服务停止失败: {str(e)}")
            return False
    
    async def health_check(self, level: HealthCheckLevel) -> HealthStatus:
        """健康检查"""
        try:
            status = "healthy"
            details = {}
            
            # 检查服务运行状态
            if not self._is_running:
                status = "unhealthy"
                details['service_status'] = "stopped"
            
            # 检查核心组件
            if level in [HealthCheckLevel.DETAILED, HealthCheckLevel.FULL]:
                component_health = {}
                
                try:
                    component_health['order_manager'] = await self.order_manager.health_check()
                    component_health['execution_engine'] = await self.execution_engine.health_check()
                    component_health['risk_validator'] = await self.risk_validator.health_check()
                    component_health['position_tracker'] = await self.position_tracker.health_check()
                except Exception as e:
                    status = "degraded"
                    details['component_error'] = str(e)
                
                details['components'] = component_health
            
            # 检查性能指标
            if level == HealthCheckLevel.FULL:
                details['metrics'] = self._metrics.copy()
                details['active_orders'] = len([o for o in self._order_cache.values() if o.is_active])
                details['active_sessions'] = len(self._active_sessions)
            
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
    @with_rate_limiting(max_calls=100, window_seconds=1)
    @validate_inputs
    async def submit_order(self, order: Order) -> Order:
        """提交订单"""
        
        async with self._track_request("submit_order"):
            try:
                # 1. 订单验证
                validation = await self.order_manager.validate_order(order)
                if not validation.is_valid:
                    order.order_status = OrderStatus.REJECTED
                    order.metadata['rejection_reason'] = validation.validation_errors
                    
                    self.logger.warning(f"订单验证失败 - 订单ID: {order.id}, 错误: {validation.validation_errors}")
                    return order
                
                # 2. 风险检查
                risk_passed = await self._comprehensive_risk_check(order)
                if not risk_passed:
                    order.order_status = OrderStatus.REJECTED
                    order.metadata['rejection_reason'] = "风险检查未通过"
                    self._metrics['risk_violations'] += 1
                    
                    self.logger.warning(f"风险检查失败 - 订单ID: {order.id}")
                    return order
                
                # 3. 路由和提交
                execution_venue = await self.order_manager.route_order(order)
                order.metadata['execution_venue'] = execution_venue
                
                # 4. 更新订单状态
                order.order_status = OrderStatus.SUBMITTED
                order.submission_time = datetime.now()
                
                # 5. 缓存订单
                self._order_cache[order.id] = order
                
                # 6. 异步执行
                asyncio.create_task(self._execute_order_async(order))
                
                # 7. 更新指标
                self._metrics['orders_submitted'] += 1
                
                # 8. 发送事件
                await self.event_bus.publish(ServiceEvent(
                    service_name=self.service_name,
                    event_type="order_submitted",
                    data={
                        "order_id": order.id,
                        "symbol": order.symbol,
                        "side": order.order_side,
                        "quantity": float(order.quantity),
                        "order_type": order.order_type
                    }
                ))
                
                self.logger.info(f"订单提交成功 - ID: {order.id}, 标的: {order.symbol}, "
                               f"方向: {order.order_side}, 数量: {order.quantity}")
                
                return order
                
            except Exception as e:
                self.logger.error(f"订单提交失败: {str(e)}")
                raise
    
    @track_performance
    @handle_service_errors
    async def cancel_order(self, order_id: str, reason: str = "") -> bool:
        """撤销订单"""
        
        try:
            if order_id not in self._order_cache:
                self.logger.warning(f"未找到订单: {order_id}")
                return False
            
            order = self._order_cache[order_id]
            
            if not order.is_active:
                self.logger.warning(f"订单不是活跃状态: {order_id}, 状态: {order.order_status}")
                return False
            
            # 执行取消
            success = await self.execution_engine.cancel_order(order_id)
            
            if success:
                order.order_status = OrderStatus.CANCELLED
                order.cancel_time = datetime.now()
                order.metadata['cancel_reason'] = reason
                
                self._metrics['orders_cancelled'] += 1
                
                # 发送取消事件
                await self.event_bus.publish(ServiceEvent(
                    service_name=self.service_name,
                    event_type="order_cancelled",
                    data={
                        "order_id": order_id,
                        "reason": reason,
                        "cancelled_quantity": float(order.remaining_quantity)
                    }
                ))
                
                self.logger.info(f"订单取消成功 - ID: {order_id}, 原因: {reason}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"订单取消失败: {str(e)}")
            return False
    
    async def modify_order(self, order_id: str, modifications: Dict[str, Any]) -> Order:
        """修改订单"""
        
        try:
            if order_id not in self._order_cache:
                raise ValueError(f"未找到订单: {order_id}")
            
            order = self._order_cache[order_id]
            
            if not order.is_active:
                raise ValueError(f"不能修改非活跃订单: {order_id}")
            
            # 创建修改后的订单
            modified_order = order.model_copy()
            
            # 应用修改
            for field, value in modifications.items():
                if hasattr(modified_order, field):
                    setattr(modified_order, field, value)
            
            # 重新验证
            validation = await self.order_manager.validate_order(modified_order)
            if not validation.is_valid:
                raise ValueError(f"修改后订单验证失败: {validation.validation_errors}")
            
            # 风险检查
            risk_passed = await self._comprehensive_risk_check(modified_order)
            if not risk_passed:
                raise ValueError("修改后订单风险检查失败")
            
            # 执行修改
            success = await self.execution_engine.modify_order(order_id, modifications)
            
            if success:
                # 更新缓存
                self._order_cache[order_id] = modified_order
                
                # 记录修改历史
                if 'modification_history' not in modified_order.metadata:
                    modified_order.metadata['modification_history'] = []
                
                modified_order.metadata['modification_history'].append({
                    'timestamp': datetime.now().isoformat(),
                    'modifications': modifications,
                    'reason': modifications.get('reason', '未指定')
                })
                
                self.logger.info(f"订单修改成功 - ID: {order_id}")
                return modified_order
            else:
                raise RuntimeError("订单修改执行失败")
                
        except Exception as e:
            self.logger.error(f"订单修改失败: {str(e)}")
            raise
    
    @with_caching(ttl_seconds=60)
    async def get_order(self, order_id: str) -> Optional[Order]:
        """获取订单详情"""
        
        try:
            return self._order_cache.get(order_id)
        except Exception as e:
            self.logger.error(f"获取订单失败: {str(e)}")
            return None
    
    async def get_orders(self,
                        account_id: Optional[str] = None,
                        symbol: Optional[str] = None,
                        status: Optional[OrderStatus] = None,
                        start_date: Optional[datetime] = None,
                        end_date: Optional[datetime] = None) -> List[Order]:
        """查询订单"""
        
        try:
            orders = list(self._order_cache.values())
            
            # 过滤条件
            if account_id:
                orders = [o for o in orders if o.metadata.get('account_id') == account_id]
            
            if symbol:
                orders = [o for o in orders if o.symbol == symbol]
            
            if status:
                orders = [o for o in orders if o.order_status == status]
            
            if start_date:
                orders = [o for o in orders if o.creation_time >= start_date]
            
            if end_date:
                orders = [o for o in orders if o.creation_time <= end_date]
            
            # 按时间排序
            orders.sort(key=lambda x: x.creation_time, reverse=True)
            
            return orders
            
        except Exception as e:
            self.logger.error(f"订单查询失败: {str(e)}")
            return []
    
    @with_caching(ttl_seconds=30)
    async def get_account_info(self, account_id: str) -> TradingAccount:
        """获取账户信息"""
        
        try:
            if account_id in self._accounts:
                account = self._accounts[account_id]
                
                # 更新实时数据
                await self._update_account_real_time_data(account)
                
                return account
            else:
                # 从外部系统获取账户信息
                account_data = await self._fetch_account_from_external(account_id)
                account = TradingAccount(**account_data)
                self._accounts[account_id] = account
                
                return account
                
        except Exception as e:
            self.logger.error(f"获取账户信息失败: {str(e)}")
            raise
    
    async def get_positions(self, account_id: str) -> List[Position]:
        """获取持仓信息"""
        
        try:
            positions = await self.position_tracker.get_all_positions(account_id)
            
            # 更新实时价格和盈亏
            await self._update_positions_real_time_data(positions)
            
            return positions
            
        except Exception as e:
            self.logger.error(f"获取持仓信息失败: {str(e)}")
            return []
    
    async def get_execution_reports(self, order_id: str) -> List[ExecutionReport]:
        """获取执行报告"""
        
        try:
            return await self.execution_engine.get_execution_reports(order_id)
        except Exception as e:
            self.logger.error(f"获取执行报告失败: {str(e)}")
            return []
    
    async def _execute_order_async(self, order: Order):
        """异步执行订单"""
        
        try:
            start_time = datetime.now()
            
            # 根据订单类型选择执行方式
            if order.order_type == OrderType.MARKET:
                execution_report = await self.execution_engine.execute_market_order(order)
                
                if execution_report:
                    await self._process_execution_report(order, execution_report)
                    
            elif order.order_type == OrderType.LIMIT:
                # 限价单可能部分成交或等待成交
                execution_report = await self.execution_engine.execute_limit_order(order)
                
                if execution_report:
                    await self._process_execution_report(order, execution_report)
                
            elif order.order_type in [OrderType.TWAP, OrderType.VWAP]:
                # 算法订单
                algorithm = await self._create_execution_algorithm(order)
                execution_reports = await self.execution_engine.execute_algorithm_order(order, algorithm)
                
                for report in execution_reports:
                    await self._process_execution_report(order, report)
            
            # 更新执行时间指标
            execution_time = (datetime.now() - start_time).total_seconds()
            self._update_execution_time_metric(execution_time)
            
        except Exception as e:
            self.logger.error(f"订单执行异常: {order.id}, 错误: {str(e)}")
            order.order_status = OrderStatus.REJECTED
            order.metadata['execution_error'] = str(e)
    
    async def _process_execution_report(self, order: Order, execution_report: ExecutionReport):
        """处理执行报告"""
        
        try:
            # 更新订单状态
            order.filled_quantity += execution_report.executed_quantity
            
            # 更新平均成交价格
            if order.filled_quantity > 0:
                total_cost = order.avg_fill_price * (order.filled_quantity - execution_report.executed_quantity)
                total_cost += execution_report.execution_price * execution_report.executed_quantity
                order.avg_fill_price = total_cost / order.filled_quantity
            
            # 更新订单状态
            if order.fill_ratio >= Decimal('0.999'):  # 99.9%认为完全成交
                order.order_status = OrderStatus.FILLED
                order.fill_time = execution_report.execution_time
                self._metrics['orders_filled'] += 1
            elif order.filled_quantity > 0:
                order.order_status = OrderStatus.PARTIALLY_FILLED
            
            # 更新持仓
            await self.position_tracker.update_position_from_fill(
                order.metadata.get('account_id'), execution_report
            )
            
            # 更新指标
            self._metrics['total_turnover'] += execution_report.executed_quantity * execution_report.execution_price
            
            # 发送执行事件
            await self.event_bus.publish(ServiceEvent(
                service_name=self.service_name,
                event_type="order_executed",
                data={
                    "order_id": order.id,
                    "executed_quantity": float(execution_report.executed_quantity),
                    "execution_price": float(execution_report.execution_price),
                    "fill_ratio": float(order.fill_ratio)
                }
            ))
            
        except Exception as e:
            self.logger.error(f"执行报告处理失败: {str(e)}")
    
    async def _comprehensive_risk_check(self, order: Order) -> bool:
        """综合风险检查"""
        
        try:
            account_id = order.metadata.get('account_id')
            if not account_id:
                return False
            
            # 并行执行各项风险检查
            checks = await asyncio.gather(
                self.risk_validator.validate_position_limit(account_id, order),
                self.risk_validator.validate_concentration_limit(account_id, order),
                self.risk_validator.validate_daily_loss_limit(account_id),
                self.risk_validator.validate_sector_limit(account_id, order),
                self.risk_validator.validate_margin_requirement(account_id, order),
                return_exceptions=True
            )
            
            # 检查结果
            risk_passed = all(result is True for result in checks if not isinstance(result, Exception))
            
            # 记录检查失败的原因
            if not risk_passed:
                failed_checks = []
                check_names = ['position_limit', 'concentration_limit', 'daily_loss_limit', 
                              'sector_limit', 'margin_requirement']
                
                for i, result in enumerate(checks):
                    if isinstance(result, Exception) or result is False:
                        failed_checks.append(check_names[i])
                
                order.metadata['failed_risk_checks'] = failed_checks
            
            return risk_passed
            
        except Exception as e:
            self.logger.error(f"综合风险检查失败: {str(e)}")
            return False
    
    async def _create_execution_algorithm(self, order: Order) -> ExecutionAlgorithm:
        """为订单创建执行算法"""
        
        try:
            if order.order_type == OrderType.TWAP:
                algorithm = ExecutionAlgorithm(
                    name=f"TWAP_{order.id}",
                    algorithm_type=ExecutionAlgorithmType.TWAP,
                    duration_minutes=order.metadata.get('twap_duration', 60),
                    participation_rate=Decimal('0.1'),  # 10%参与率
                    parameters={
                        'slice_count': order.metadata.get('slice_count', 12),
                        'randomize_timing': True,
                        'adaptive_participation': True
                    }
                )
            elif order.order_type == OrderType.VWAP:
                algorithm = ExecutionAlgorithm(
                    name=f"VWAP_{order.id}",
                    algorithm_type=ExecutionAlgorithmType.VWAP,
                    duration_minutes=order.metadata.get('vwap_duration', 30),
                    participation_rate=Decimal('0.15'),
                    parameters={
                        'volume_profile': 'historical',
                        'adaptive_rate': True,
                        'aggressiveness': 'medium'
                    }
                )
            else:
                # 默认实现缺口算法
                algorithm = ExecutionAlgorithm(
                    name=f"IS_{order.id}",
                    algorithm_type=ExecutionAlgorithmType.IMPLEMENTATION_SHORTFALL,
                    participation_rate=Decimal('0.2'),
                    parameters={
                        'urgency': 'medium',
                        'risk_aversion': 'medium'
                    }
                )
            
            return algorithm
            
        except Exception as e:
            self.logger.error(f"执行算法创建失败: {str(e)}")
            raise
    
    async def _monitoring_loop(self):
        """服务监控循环"""
        
        while self._is_running:
            try:
                await asyncio.sleep(10)  # 每10秒监控一次
                
                # 检查活跃订单状态
                active_orders = [o for o in self._order_cache.values() if o.is_active]
                
                for order in active_orders:
                    # 检查订单是否超时
                    age = (datetime.now() - order.submission_time).total_seconds() if order.submission_time else 0
                    
                    if age > self.config['order_timeout_seconds']:
                        await self.cancel_order(order.id, "订单超时")
                
                # 更新服务指标
                await self._update_service_metrics()
                
            except Exception as e:
                self.logger.error(f"监控循环异常: {str(e)}")
                await asyncio.sleep(5)
    
    async def _order_timeout_monitor(self):
        """订单超时监控"""
        
        while self._is_running:
            try:
                await asyncio.sleep(30)  # 每30秒检查超时
                
                timeout_threshold = datetime.now() - timedelta(seconds=self.config['order_timeout_seconds'])
                
                for order in self._order_cache.values():
                    if (order.is_active and order.submission_time and 
                        order.submission_time < timeout_threshold):
                        
                        await self.cancel_order(order.id, "系统超时取消")
                        
            except Exception as e:
                self.logger.error(f"超时监控异常: {str(e)}")
                await asyncio.sleep(10)
    
    async def _update_service_metrics(self):
        """更新服务指标"""
        
        try:
            # 计算实时指标
            active_orders = len([o for o in self._order_cache.values() if o.is_active])
            daily_orders = len([o for o in self._order_cache.values() 
                              if o.creation_time.date() == datetime.now().date()])
            
            # 发送指标事件
            await self.event_bus.publish(ServiceEvent(
                service_name=self.service_name,
                event_type="metrics_update",
                data={
                    'active_orders': active_orders,
                    'daily_orders': daily_orders,
                    'total_turnover': float(self._metrics['total_turnover']),
                    'fill_rate': self._metrics['orders_filled'] / self._metrics['orders_submitted'] if self._metrics['orders_submitted'] > 0 else 0
                }
            ))
            
        except Exception as e:
            self.logger.error(f"服务指标更新失败: {str(e)}")
    
    def _update_execution_time_metric(self, execution_time: float):
        """更新执行时间指标"""
        
        current_avg = self._metrics['avg_execution_time']
        total_executed = self._metrics['orders_filled']
        
        if total_executed > 0:
            self._metrics['avg_execution_time'] = (current_avg * (total_executed - 1) + execution_time) / total_executed
        else:
            self._metrics['avg_execution_time'] = execution_time
    
    async def _track_request(self, operation_name: str):
        """跟踪请求性能"""
        
        class RequestTracker:
            def __init__(self, service, operation):
                self.service = service
                self.operation = operation
                self.start_time = None
            
            async def __aenter__(self):
                self.start_time = datetime.now()
                return self
            
            async def __aexit__(self, exc_type, exc_val, exc_tb):
                if self.start_time:
                    duration = (datetime.now() - self.start_time).total_seconds()
                    self.service.logger.debug(f"{self.operation} 执行耗时: {duration:.3f}秒")
        
        return RequestTracker(self, operation_name)
    
    async def _fetch_account_from_external(self, account_id: str) -> Dict[str, Any]:
        """从外部系统获取账户信息"""
        
        # 模拟账户数据
        return {
            'id': account_id,
            'name': f'账户_{account_id}',
            'account_type': 'stock',
            'total_assets': Decimal('1000000'),
            'available_cash': Decimal('500000'),
            'frozen_cash': Decimal('0'),
            'total_market_value': Decimal('500000'),
            'buying_power': Decimal('500000'),
            'margin_available': Decimal('500000'),
            'currency': 'CNY'
        }
    
    async def _update_account_real_time_data(self, account: TradingAccount):
        """更新账户实时数据"""
        
        try:
            # 更新持仓市值
            positions = await self.position_tracker.get_all_positions(account.id)
            total_market_value = sum(pos.market_value for pos in positions)
            total_unrealized_pnl = sum(pos.unrealized_pnl for pos in positions)
            
            account.total_market_value = total_market_value
            account.unrealized_pnl = total_unrealized_pnl
            account.total_assets = account.available_cash + account.frozen_cash + total_market_value
            account.last_update = datetime.now()
            
        except Exception as e:
            self.logger.error(f"账户实时数据更新失败: {str(e)}")
    
    async def _update_positions_real_time_data(self, positions: List[Position]):
        """更新持仓实时数据"""
        
        try:
            # 批量获取当前价格
            symbols = [pos.symbol for pos in positions]
            current_prices = await self._get_current_prices(symbols)
            
            # 更新持仓数据
            for position in positions:
                if position.symbol in current_prices:
                    new_price = current_prices[position.symbol]
                    
                    # 更新价格和盈亏
                    position.current_price = new_price
                    
                    if position.long_quantity > 0:
                        position.unrealized_pnl = (new_price - position.long_avg_price) * position.long_quantity
                    elif position.short_quantity > 0:
                        position.unrealized_pnl = (position.short_avg_price - new_price) * position.short_quantity
                    
                    position.last_update = datetime.now()
            
        except Exception as e:
            self.logger.error(f"持仓实时数据更新失败: {str(e)}")
    
    async def _get_current_prices(self, symbols: List[str]) -> Dict[str, Decimal]:
        """获取当前价格"""
        
        # 模拟价格数据
        # 实际实现中需要调用市场数据服务
        return {symbol: Decimal('10.50') + Decimal(str(hash(symbol) % 100)) / 100 
                for symbol in symbols}