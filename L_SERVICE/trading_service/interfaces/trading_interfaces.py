"""
Trading Service Interface Definitions

Version: 1.0.0
Last Update: 2025-08-28
Author: Trading Service Team
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from decimal import Decimal
from datetime import datetime

from L_SERVICE.trading_service.models.trading_models import (
    Order, OrderStatus, OrderType, OrderSide,
    ExecutionReport, TradingAccount, Position,
    RiskLimit, TradingSession, OrderBook,
    MarketDepth, ExecutionAlgorithm, SlippageModel,
    OrderValidation
)
from L_SERVICE.base.interfaces.service_interface import IQuantService


class ITradingService(IQuantService):
    """交易服务接口"""
    
    @abstractmethod
    async def submit_order(self, order: Order) -> Order:
        """提交订单"""
        pass
    
    @abstractmethod
    async def cancel_order(self, order_id: str, reason: str = "") -> bool:
        """撤销订单"""
        pass
    
    @abstractmethod
    async def modify_order(self, order_id: str, modifications: Dict[str, Any]) -> Order:
        """修改订单"""
        pass
    
    @abstractmethod
    async def get_order(self, order_id: str) -> Optional[Order]:
        """获取订单详情"""
        pass
    
    @abstractmethod
    async def get_orders(self, 
                        account_id: Optional[str] = None,
                        symbol: Optional[str] = None,
                        status: Optional[OrderStatus] = None,
                        start_date: Optional[datetime] = None,
                        end_date: Optional[datetime] = None) -> List[Order]:
        """查询订单"""
        pass
    
    @abstractmethod
    async def get_account_info(self, account_id: str) -> TradingAccount:
        """获取账户信息"""
        pass
    
    @abstractmethod
    async def get_positions(self, account_id: str) -> List[Position]:
        """获取持仓信息"""
        pass
    
    @abstractmethod
    async def get_execution_reports(self, order_id: str) -> List[ExecutionReport]:
        """获取执行报告"""
        pass


class IOrderManager(ABC):
    """订单管理接口"""
    
    @abstractmethod
    async def create_order(self, order_data: Dict[str, Any]) -> Order:
        """创建订单"""
        pass
    
    @abstractmethod
    async def validate_order(self, order: Order) -> OrderValidation:
        """验证订单"""
        pass
    
    @abstractmethod
    async def route_order(self, order: Order) -> str:
        """订单路由"""
        pass
    
    @abstractmethod
    async def track_order_lifecycle(self, order: Order) -> List[Dict[str, Any]]:
        """跟踪订单生命周期"""
        pass
    
    @abstractmethod
    async def calculate_order_cost(self, order: Order, market_data: Dict[str, Any]) -> Dict[str, Decimal]:
        """计算订单成本"""
        pass
    
    @abstractmethod
    async def split_large_order(self, order: Order, split_rules: Dict[str, Any]) -> List[Order]:
        """拆分大额订单"""
        pass


class IExecutionEngine(ABC):
    """执行引擎接口"""
    
    @abstractmethod
    async def execute_market_order(self, order: Order) -> ExecutionReport:
        """执行市价订单"""
        pass
    
    @abstractmethod
    async def execute_limit_order(self, order: Order) -> Optional[ExecutionReport]:
        """执行限价订单"""
        pass
    
    @abstractmethod
    async def execute_algorithm_order(self, order: Order, algorithm: ExecutionAlgorithm) -> List[ExecutionReport]:
        """执行算法订单"""
        pass
    
    @abstractmethod
    async def monitor_execution(self, order_id: str) -> Dict[str, Any]:
        """监控执行过程"""
        pass
    
    @abstractmethod
    async def calculate_execution_quality(self, execution_reports: List[ExecutionReport]) -> Dict[str, Decimal]:
        """计算执行质量"""
        pass
    
    @abstractmethod
    async def optimize_execution_strategy(self, order: Order, market_conditions: Dict[str, Any]) -> ExecutionAlgorithm:
        """优化执行策略"""
        pass


class IRiskValidator(ABC):
    """风险验证接口"""
    
    @abstractmethod
    async def validate_position_limit(self, account_id: str, order: Order) -> bool:
        """验证持仓限制"""
        pass
    
    @abstractmethod
    async def validate_concentration_limit(self, account_id: str, order: Order) -> bool:
        """验证集中度限制"""
        pass
    
    @abstractmethod
    async def validate_daily_loss_limit(self, account_id: str) -> bool:
        """验证日亏损限制"""
        pass
    
    @abstractmethod
    async def validate_sector_limit(self, account_id: str, order: Order) -> bool:
        """验证行业限制"""
        pass
    
    @abstractmethod
    async def validate_margin_requirement(self, account_id: str, order: Order) -> bool:
        """验证保证金要求"""
        pass
    
    @abstractmethod
    async def get_risk_limits(self, account_id: str) -> List[RiskLimit]:
        """获取风险限制"""
        pass
    
    @abstractmethod
    async def update_risk_limit(self, limit: RiskLimit) -> RiskLimit:
        """更新风险限制"""
        pass


class IPositionTracker(ABC):
    """持仓跟踪接口"""
    
    @abstractmethod
    async def update_position_from_fill(self, account_id: str, execution_report: ExecutionReport) -> Position:
        """根据成交更新持仓"""
        pass
    
    @abstractmethod
    async def calculate_unrealized_pnl(self, account_id: str, current_prices: Dict[str, Decimal]) -> Dict[str, Decimal]:
        """计算未实现盈亏"""
        pass
    
    @abstractmethod
    async def get_position_summary(self, account_id: str) -> Dict[str, Any]:
        """获取持仓汇总"""
        pass
    
    @abstractmethod
    async def check_position_risk(self, account_id: str, symbol: str) -> Dict[str, Any]:
        """检查持仓风险"""
        pass
    
    @abstractmethod
    async def close_position(self, account_id: str, symbol: str, close_reason: str) -> List[Order]:
        """平仓操作"""
        pass
    
    @abstractmethod
    async def calculate_position_attribution(self, account_id: str, symbol: str, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """计算持仓归因"""
        pass


class IMarketDataProvider(ABC):
    """市场数据提供者接口"""
    
    @abstractmethod
    async def get_current_price(self, symbol: str) -> Decimal:
        """获取当前价格"""
        pass
    
    @abstractmethod
    async def get_order_book(self, symbol: str, depth: int = 5) -> OrderBook:
        """获取订单簿"""
        pass
    
    @abstractmethod
    async def get_market_depth(self, symbol: str, levels: int = 10) -> MarketDepth:
        """获取市场深度"""
        pass
    
    @abstractmethod
    async def get_tick_data(self, symbol: str, count: int = 100) -> List[Dict[str, Any]]:
        """获取逐笔数据"""
        pass
    
    @abstractmethod
    async def subscribe_market_data(self, symbols: List[str], callback: callable) -> bool:
        """订阅市场数据"""
        pass
    
    @abstractmethod
    async def unsubscribe_market_data(self, symbols: List[str]) -> bool:
        """取消订阅市场数据"""
        pass