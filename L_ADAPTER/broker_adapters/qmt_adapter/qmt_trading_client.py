"""
QMT实盘交易客户端
================

国金证券QMT API集成客户端，支持实盘交易功能

核心功能:
- 实盘下单和撤单
- 持仓查询和资产查询
- 交易状态监控
- 风险控制检查
- 交易记录管理

作者: 量化策略开发团队
版本: v1.0
创建时间: 2025-08-31
"""

import asyncio
import time
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import logging
from decimal import Decimal, ROUND_DOWN
import json
from datetime import datetime

from shared.models.trading_models import (
    Order, OrderStatus, OrderType, OrderSide, 
    Position, Account, TradeRecord, RiskLimit
)
from shared.models.data_models import DataResponse, MarketData
from shared.utils.exceptions import TradingError, RiskControlError
from shared.utils.monitoring import PerformanceMonitor


class QMTOrderType(Enum):
    """QMT订单类型"""
    LIMIT = 23          # 限价单
    MARKET = 24         # 市价单
    STOP_LOSS = 25      # 止损单
    STOP_PROFIT = 26    # 止盈单


class QMTOrderSide(Enum):
    """QMT订单方向"""
    BUY = 23           # 买入
    SELL = 24          # 卖出


@dataclass
class QMTConfig:
    """QMT配置"""
    account_id: str = "8886163456"  # 国金证券账户
    server_ip: str = "127.0.0.1"
    server_port: int = 58610
    username: str = ""
    password: str = ""
    client_path: str = r"C:\国金证券QMT交易端\userdata_mini"
    timeout_seconds: int = 30
    max_retry_times: int = 3
    enable_risk_control: bool = True


@dataclass
class RiskControlConfig:
    """风险控制配置"""
    max_single_position_ratio: float = 0.10      # 单一持仓最大比例10%
    max_daily_loss_ratio: float = 0.05           # 日内最大亏损比例5%
    max_daily_turnover_ratio: float = 2.0        # 日内最大换手率200%
    min_account_balance: float = 10000.0         # 最小账户余额
    max_order_amount: float = 1000000.0          # 单笔最大订单金额
    forbidden_stocks: List[str] = field(default_factory=list)  # 禁止交易股票


class QMTTradingClient:
    """QMT实盘交易客户端"""
    
    def __init__(self, config: QMTConfig = None, risk_config: RiskControlConfig = None):
        """初始化QMT客户端"""
        self.config = config or QMTConfig()
        self.risk_config = risk_config or RiskControlConfig()
        self.logger = logging.getLogger(__name__)
        
        # 连接状态
        self._connected = False
        self._session_id = None
        self._last_heartbeat = 0
        
        # QMT API客户端 (需要安装xtquant包)
        self._qmt_api = None
        
        # 缓存数据
        self._account_info: Optional[Account] = None
        self._positions: Dict[str, Position] = {}
        self._orders: Dict[str, Order] = {}
        
        # 风险控制状态
        self._daily_traded_amount = 0.0
        self._daily_loss = 0.0
        self._risk_alerts: List[Dict[str, Any]] = []
        
        # 性能监控
        self._performance_monitor = PerformanceMonitor()
        self._trading_stats = {
            "total_orders": 0,
            "successful_orders": 0,
            "failed_orders": 0,
            "total_traded_amount": 0.0,
            "average_execution_time": 0.0
        }
    
    async def connect(self) -> bool:
        """连接QMT服务器"""
        try:
            # 导入QMT API
            try:
                import xtquant.xttrader as xt
                self._qmt_api = xt
            except ImportError:
                self.logger.error("请先安装xtquant包: pip install xtquant")
                return False
            
            # 连接到QMT服务器
            connect_result = await asyncio.get_event_loop().run_in_executor(
                None,
                self._qmt_api.connect,
                self.config.server_ip,
                self.config.server_port,
                self.config.username,
                self.config.password
            )
            
            if connect_result != 0:
                self.logger.error(f"QMT连接失败，错误码: {connect_result}")
                return False
            
            # 订阅账户和交易推送
            await self._subscribe_account_data()
            
            self._connected = True
            self._last_heartbeat = time.time()
            
            self.logger.info(f"QMT客户端连接成功 - 账户: {self.config.account_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"QMT连接异常: {e}")
            return False
    
    async def disconnect(self) -> None:
        """断开QMT连接"""
        if self._connected and self._qmt_api:
            try:
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    self._qmt_api.disconnect
                )
                self._connected = False
                self.logger.info("QMT客户端已断开连接")
            except Exception as e:
                self.logger.error(f"QMT断开连接异常: {e}")
    
    async def place_order(
        self,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        quantity: int,
        price: Optional[float] = None,
        strategy_id: Optional[str] = None
    ) -> DataResponse[Order]:
        """下单"""
        try:
            # 风险控制检查
            risk_check = await self._pre_order_risk_check(
                symbol, side, quantity, price or 0.0
            )
            if not risk_check.success:
                return DataResponse.error(f"风险控制拒绝: {risk_check.message}")
            
            # 构建订单
            order = Order(
                order_id=f"QMT_{int(time.time() * 1000)}",
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                status=OrderStatus.PENDING,
                strategy_id=strategy_id,
                created_at=datetime.now()
            )
            
            # 转换为QMT格式
            qmt_order_type = self._convert_to_qmt_order_type(order_type)
            qmt_side = self._convert_to_qmt_side(side)
            
            start_time = time.time()
            
            # 调用QMT API下单
            if order_type == OrderType.MARKET:
                # 市价单
                result = await asyncio.get_event_loop().run_in_executor(
                    None,
                    self._qmt_api.order_stock,
                    self.config.account_id,
                    symbol,
                    qmt_side.value,
                    quantity,
                    qmt_order_type.value,
                    0,  # 市价单价格为0
                    strategy_id or "default"
                )
            else:
                # 限价单
                if price is None:
                    return DataResponse.error("限价单必须指定价格")
                
                result = await asyncio.get_event_loop().run_in_executor(
                    None,
                    self._qmt_api.order_stock,
                    self.config.account_id,
                    symbol,
                    qmt_side.value,
                    quantity,
                    qmt_order_type.value,
                    price,
                    strategy_id or "default"
                )
            
            execution_time = (time.time() - start_time) * 1000
            
            # 处理下单结果
            if result > 0:
                order.order_id = str(result)
                order.status = OrderStatus.SUBMITTED
                self._orders[order.order_id] = order
                
                # 更新统计
                self._trading_stats["total_orders"] += 1
                self._trading_stats["successful_orders"] += 1
                self._update_execution_time(execution_time)
                
                self.logger.info(
                    f"订单提交成功 - ID: {order.order_id}, "
                    f"股票: {symbol}, 方向: {side.value}, "
                    f"数量: {quantity}, 价格: {price}"
                )
                
                return DataResponse.success(order, "订单提交成功")
            else:
                error_msg = self._get_qmt_error_message(result)
                order.status = OrderStatus.REJECTED
                order.reject_reason = error_msg
                
                self._trading_stats["total_orders"] += 1
                self._trading_stats["failed_orders"] += 1
                
                self.logger.error(f"订单提交失败: {error_msg}")
                return DataResponse.error(f"订单提交失败: {error_msg}")
                
        except Exception as e:
            self.logger.error(f"下单异常: {e}")
            return DataResponse.error(f"下单异常: {e}")
    
    async def cancel_order(self, order_id: str) -> DataResponse[bool]:
        """撤单"""
        try:
            if order_id not in self._orders:
                return DataResponse.error("订单不存在")
            
            order = self._orders[order_id]
            if order.status not in [OrderStatus.SUBMITTED, OrderStatus.PARTIALLY_FILLED]:
                return DataResponse.error("订单状态不允许撤销")
            
            # 调用QMT API撤单
            result = await asyncio.get_event_loop().run_in_executor(
                None,
                self._qmt_api.cancel_order_stock,
                self.config.account_id,
                int(order_id)
            )
            
            if result == 0:
                order.status = OrderStatus.CANCELLED
                self.logger.info(f"订单撤销成功: {order_id}")
                return DataResponse.success(True, "订单撤销成功")
            else:
                error_msg = self._get_qmt_error_message(result)
                self.logger.error(f"订单撤销失败: {error_msg}")
                return DataResponse.error(f"订单撤销失败: {error_msg}")
                
        except Exception as e:
            self.logger.error(f"撤单异常: {e}")
            return DataResponse.error(f"撤单异常: {e}")
    
    async def get_account_info(self) -> DataResponse[Account]:
        """获取账户信息"""
        try:
            # 调用QMT API获取账户信息
            result = await asyncio.get_event_loop().run_in_executor(
                None,
                self._qmt_api.query_stock_asset,
                self.config.account_id
            )
            
            if result:
                account = Account(
                    account_id=self.config.account_id,
                    total_asset=result.get('总资产', 0.0),
                    available_cash=result.get('可用资金', 0.0),
                    market_value=result.get('证券市值', 0.0),
                    frozen_cash=result.get('冻结资金', 0.0),
                    profit_loss=result.get('浮动盈亏', 0.0),
                    profit_loss_ratio=result.get('盈亏比例', 0.0),
                    updated_at=datetime.now()
                )
                
                self._account_info = account
                return DataResponse.success(account)
            else:
                return DataResponse.error("获取账户信息失败")
                
        except Exception as e:
            self.logger.error(f"获取账户信息异常: {e}")
            return DataResponse.error(f"获取账户信息异常: {e}")
    
    async def get_positions(self) -> DataResponse[List[Position]]:
        """获取持仓信息"""
        try:
            # 调用QMT API获取持仓信息
            result = await asyncio.get_event_loop().run_in_executor(
                None,
                self._qmt_api.query_stock_positions,
                self.config.account_id
            )
            
            positions = []
            if result:
                for pos_data in result:
                    position = Position(
                        account_id=self.config.account_id,
                        symbol=pos_data.get('证券代码', ''),
                        symbol_name=pos_data.get('证券名称', ''),
                        quantity=int(pos_data.get('持仓数量', 0)),
                        available_quantity=int(pos_data.get('可用数量', 0)),
                        cost_price=pos_data.get('成本价', 0.0),
                        current_price=pos_data.get('现价', 0.0),
                        market_value=pos_data.get('市值', 0.0),
                        profit_loss=pos_data.get('浮动盈亏', 0.0),
                        profit_loss_ratio=pos_data.get('盈亏比例', 0.0),
                        updated_at=datetime.now()
                    )
                    positions.append(position)
                    self._positions[position.symbol] = position
            
            return DataResponse.success(positions)
            
        except Exception as e:
            self.logger.error(f"获取持仓信息异常: {e}")
            return DataResponse.error(f"获取持仓信息异常: {e}")
    
    async def get_orders(self, status: Optional[OrderStatus] = None) -> DataResponse[List[Order]]:
        """获取订单信息"""
        try:
            # 调用QMT API获取当日委托
            result = await asyncio.get_event_loop().run_in_executor(
                None,
                self._qmt_api.query_stock_orders,
                self.config.account_id
            )
            
            orders = []
            if result:
                for order_data in result:
                    order = Order(
                        order_id=str(order_data.get('合同编号', '')),
                        symbol=order_data.get('证券代码', ''),
                        side=self._convert_from_qmt_side(order_data.get('买卖', 0)),
                        order_type=self._convert_from_qmt_order_type(order_data.get('订单类型', 0)),
                        quantity=int(order_data.get('委托数量', 0)),
                        price=order_data.get('委托价格', 0.0),
                        filled_quantity=int(order_data.get('成交数量', 0)),
                        average_price=order_data.get('成交均价', 0.0),
                        status=self._convert_from_qmt_status(order_data.get('委托状态', '')),
                        created_at=self._parse_qmt_datetime(order_data.get('委托时间', '')),
                        updated_at=datetime.now()
                    )
                    
                    if status is None or order.status == status:
                        orders.append(order)
                    
                    self._orders[order.order_id] = order
            
            return DataResponse.success(orders)
            
        except Exception as e:
            self.logger.error(f"获取订单信息异常: {e}")
            return DataResponse.error(f"获取订单信息异常: {e}")
    
    async def get_trades(self, symbol: Optional[str] = None) -> DataResponse[List[TradeRecord]]:
        """获取成交记录"""
        try:
            # 调用QMT API获取当日成交
            result = await asyncio.get_event_loop().run_in_executor(
                None,
                self._qmt_api.query_stock_trades,
                self.config.account_id
            )
            
            trades = []
            if result:
                for trade_data in result:
                    trade_symbol = trade_data.get('证券代码', '')
                    
                    if symbol is None or trade_symbol == symbol:
                        trade = TradeRecord(
                            trade_id=str(trade_data.get('成交编号', '')),
                            order_id=str(trade_data.get('合同编号', '')),
                            symbol=trade_symbol,
                            side=self._convert_from_qmt_side(trade_data.get('买卖', 0)),
                            quantity=int(trade_data.get('成交数量', 0)),
                            price=trade_data.get('成交价格', 0.0),
                            amount=trade_data.get('成交金额', 0.0),
                            commission=trade_data.get('手续费', 0.0),
                            trade_time=self._parse_qmt_datetime(trade_data.get('成交时间', ''))
                        )
                        trades.append(trade)
            
            return DataResponse.success(trades)
            
        except Exception as e:
            self.logger.error(f"获取成交记录异常: {e}")
            return DataResponse.error(f"获取成交记录异常: {e}")
    
    async def _pre_order_risk_check(
        self,
        symbol: str,
        side: OrderSide,
        quantity: int,
        price: float
    ) -> DataResponse[bool]:
        """订单前风险检查"""
        if not self.config.enable_risk_control:
            return DataResponse.success(True)
        
        try:
            # 检查禁止交易股票
            if symbol in self.risk_config.forbidden_stocks:
                return DataResponse.error(f"股票 {symbol} 在禁止交易列表中")
            
            # 获取最新账户信息
            account_result = await self.get_account_info()
            if not account_result.success:
                return DataResponse.error("无法获取账户信息，拒绝交易")
            
            account = account_result.data
            
            # 检查账户余额
            if account.available_cash < self.risk_config.min_account_balance:
                return DataResponse.error(f"账户余额不足，低于最低要求 {self.risk_config.min_account_balance}")
            
            # 检查单笔订单金额
            order_amount = quantity * price
            if order_amount > self.risk_config.max_order_amount:
                return DataResponse.error(f"单笔订单金额 {order_amount:.2f} 超过最大限制 {self.risk_config.max_order_amount}")
            
            # 检查单一持仓比例
            if side == OrderSide.BUY:
                current_position_value = 0.0
                positions_result = await self.get_positions()
                if positions_result.success:
                    for position in positions_result.data:
                        if position.symbol == symbol:
                            current_position_value = position.market_value
                            break
                
                new_position_value = current_position_value + order_amount
                position_ratio = new_position_value / account.total_asset
                
                if position_ratio > self.risk_config.max_single_position_ratio:
                    return DataResponse.error(
                        f"单一持仓比例 {position_ratio:.2%} 超过最大限制 "
                        f"{self.risk_config.max_single_position_ratio:.2%}"
                    )
            
            # 检查日内亏损限制
            if self._daily_loss > account.total_asset * self.risk_config.max_daily_loss_ratio:
                return DataResponse.error("日内亏损已达到限制，暂停交易")
            
            # 检查日内换手率
            daily_turnover_ratio = self._daily_traded_amount / account.total_asset
            if daily_turnover_ratio > self.risk_config.max_daily_turnover_ratio:
                return DataResponse.error("日内换手率已达到限制，暂停交易")
            
            return DataResponse.success(True)
            
        except Exception as e:
            self.logger.error(f"风险检查异常: {e}")
            return DataResponse.error(f"风险检查异常: {e}")
    
    async def _subscribe_account_data(self) -> None:
        """订阅账户和交易数据推送"""
        if not self._qmt_api:
            return
        
        try:
            # 订阅账户推送
            self._qmt_api.subscribe_account(self.config.account_id)
            
            # 设置推送回调
            self._qmt_api.set_account_callback(self._on_account_data)
            self._qmt_api.set_order_callback(self._on_order_data)
            self._qmt_api.set_trade_callback(self._on_trade_data)
            
        except Exception as e:
            self.logger.error(f"订阅数据推送异常: {e}")
    
    def _on_account_data(self, data: Dict[str, Any]) -> None:
        """账户数据回调"""
        try:
            self.logger.debug(f"收到账户数据推送: {data}")
            # 更新缓存的账户信息
            # 这里可以实现账户数据的实时更新
        except Exception as e:
            self.logger.error(f"处理账户数据推送异常: {e}")
    
    def _on_order_data(self, data: Dict[str, Any]) -> None:
        """订单数据回调"""
        try:
            self.logger.debug(f"收到订单数据推送: {data}")
            # 更新订单状态
            order_id = str(data.get('合同编号', ''))
            if order_id in self._orders:
                order = self._orders[order_id]
                order.status = self._convert_from_qmt_status(data.get('委托状态', ''))
                order.filled_quantity = int(data.get('成交数量', 0))
                order.average_price = data.get('成交均价', 0.0)
                order.updated_at = datetime.now()
        except Exception as e:
            self.logger.error(f"处理订单数据推送异常: {e}")
    
    def _on_trade_data(self, data: Dict[str, Any]) -> None:
        """成交数据回调"""
        try:
            self.logger.debug(f"收到成交数据推送: {data}")
            # 更新成交统计
            trade_amount = data.get('成交金额', 0.0)
            self._daily_traded_amount += trade_amount
            self._trading_stats["total_traded_amount"] += trade_amount
        except Exception as e:
            self.logger.error(f"处理成交数据推送异常: {e}")
    
    def _convert_to_qmt_order_type(self, order_type: OrderType) -> QMTOrderType:
        """转换订单类型到QMT格式"""
        mapping = {
            OrderType.MARKET: QMTOrderType.MARKET,
            OrderType.LIMIT: QMTOrderType.LIMIT,
            OrderType.STOP_LOSS: QMTOrderType.STOP_LOSS,
            OrderType.STOP_PROFIT: QMTOrderType.STOP_PROFIT
        }
        return mapping.get(order_type, QMTOrderType.LIMIT)
    
    def _convert_to_qmt_side(self, side: OrderSide) -> QMTOrderSide:
        """转换订单方向到QMT格式"""
        mapping = {
            OrderSide.BUY: QMTOrderSide.BUY,
            OrderSide.SELL: QMTOrderSide.SELL
        }
        return mapping.get(side, QMTOrderSide.BUY)
    
    def _convert_from_qmt_side(self, qmt_side: int) -> OrderSide:
        """从QMT格式转换订单方向"""
        mapping = {
            23: OrderSide.BUY,
            24: OrderSide.SELL
        }
        return mapping.get(qmt_side, OrderSide.BUY)
    
    def _convert_from_qmt_order_type(self, qmt_type: int) -> OrderType:
        """从QMT格式转换订单类型"""
        mapping = {
            23: OrderType.LIMIT,
            24: OrderType.MARKET
        }
        return mapping.get(qmt_type, OrderType.LIMIT)
    
    def _convert_from_qmt_status(self, qmt_status: str) -> OrderStatus:
        """从QMT格式转换订单状态"""
        mapping = {
            '已报': OrderStatus.SUBMITTED,
            '部成': OrderStatus.PARTIALLY_FILLED,
            '已成': OrderStatus.FILLED,
            '已撤': OrderStatus.CANCELLED,
            '废单': OrderStatus.REJECTED
        }
        return mapping.get(qmt_status, OrderStatus.UNKNOWN)
    
    def _parse_qmt_datetime(self, time_str: str) -> datetime:
        """解析QMT时间格式"""
        try:
            # QMT时间格式通常为: "20231201 09:30:00"
            return datetime.strptime(time_str, "%Y%m%d %H:%M:%S")
        except:
            return datetime.now()
    
    def _get_qmt_error_message(self, error_code: int) -> str:
        """获取QMT错误信息"""
        error_messages = {
            0: "成功",
            -1: "一般错误",
            -2: "网络连接错误",
            -3: "权限不足",
            -4: "参数错误",
            -5: "账户不存在",
            -6: "资金不足",
            -7: "股票停牌",
            -8: "超出涨跌停限制",
            -9: "订单已存在",
            -10: "订单不存在"
        }
        return error_messages.get(error_code, f"未知错误 ({error_code})")
    
    def _update_execution_time(self, execution_time_ms: float) -> None:
        """更新执行时间统计"""
        if self._trading_stats["average_execution_time"] == 0:
            self._trading_stats["average_execution_time"] = execution_time_ms
        else:
            alpha = 0.1
            self._trading_stats["average_execution_time"] = (
                alpha * execution_time_ms + 
                (1 - alpha) * self._trading_stats["average_execution_time"]
            )
    
    def get_connection_status(self) -> Dict[str, Any]:
        """获取连接状态"""
        return {
            "connected": self._connected,
            "account_id": self.config.account_id,
            "last_heartbeat": self._last_heartbeat,
            "heartbeat_age": time.time() - self._last_heartbeat if self._last_heartbeat > 0 else 0
        }
    
    def get_trading_stats(self) -> Dict[str, Any]:
        """获取交易统计"""
        stats = self._trading_stats.copy()
        
        # 计算成功率
        if stats["total_orders"] > 0:
            stats["success_rate"] = stats["successful_orders"] / stats["total_orders"]
        else:
            stats["success_rate"] = 0.0
        
        # 添加风险控制状态
        stats["daily_traded_amount"] = self._daily_traded_amount
        stats["daily_loss"] = self._daily_loss
        stats["risk_alerts_count"] = len(self._risk_alerts)
        
        return stats
    
    def get_risk_status(self) -> Dict[str, Any]:
        """获取风险控制状态"""
        account_info = self._account_info
        if not account_info:
            return {"error": "账户信息不可用"}
        
        return {
            "max_single_position_ratio": self.risk_config.max_single_position_ratio,
            "max_daily_loss_ratio": self.risk_config.max_daily_loss_ratio,
            "max_daily_turnover_ratio": self.risk_config.max_daily_turnover_ratio,
            "current_daily_turnover": self._daily_traded_amount / account_info.total_asset if account_info.total_asset > 0 else 0,
            "current_daily_loss_ratio": self._daily_loss / account_info.total_asset if account_info.total_asset > 0 else 0,
            "risk_alerts": self._risk_alerts[-10:],  # 最近10个风险警报
            "account_balance": account_info.available_cash,
            "min_balance_requirement": self.risk_config.min_account_balance
        }


# 全局QMT客户端实例
_global_qmt_client: Optional[QMTTradingClient] = None


def get_qmt_client() -> QMTTradingClient:
    """获取全局QMT客户端实例"""
    global _global_qmt_client
    if _global_qmt_client is None:
        _global_qmt_client = QMTTradingClient()
    return _global_qmt_client


async def initialize_qmt_client(
    config: QMTConfig = None,
    risk_config: RiskControlConfig = None
) -> QMTTradingClient:
    """初始化QMT客户端"""
    global _global_qmt_client
    _global_qmt_client = QMTTradingClient(config, risk_config)
    
    # 自动连接
    connected = await _global_qmt_client.connect()
    if not connected:
        raise TradingError("QMT客户端连接失败")
    
    return _global_qmt_client


async def shutdown_qmt_client() -> None:
    """关闭QMT客户端"""
    global _global_qmt_client
    if _global_qmt_client is not None:
        await _global_qmt_client.disconnect()
        _global_qmt_client = None