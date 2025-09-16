"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 券商适配器统一接口定义
Dependencies: abc、typing、datetime、decimal
Status: Development

Description:
    定义券商适配器的统一接口标准，
    所有券商适配器(QMT/VeighNa/EasyTrader等)必须实现此接口。

Change History:
- v1.0 (2025-08-28): 初始版本，定义券商适配器统一接口
"""

from abc import ABC, abstractmethod
from datetime import datetime, date
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, ConfigDict
from L_ADAPTER.base.models.data_schemas import StandardOrder, StandardPosition, StandardAccount
from L_ADAPTER.base.models.response_models import OrderResponse, HealthResponse
from L_ADAPTER.base.models.adapter_models import HealthStatus, AdapterInfo


class OrderRequest(BaseModel):
    """下单请求模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    # 基础信息
    symbol: str = Field(description="股票代码", pattern=r'^\d{6}\.(SH|SZ)$')
    side: str = Field(description="买卖方向", pattern="^(buy|sell)$")
    quantity: int = Field(description="下单数量", gt=0)
    
    # 价格信息
    order_type: str = Field(description="订单类型", pattern="^(market|limit|stop)$")
    price: Optional[Decimal] = Field(None, description="限价单价格", decimal_places=3, gt=0)
    stop_price: Optional[Decimal] = Field(None, description="止损价格", decimal_places=3, gt=0)
    
    # 订单选项
    client_order_id: Optional[str] = Field(None, description="客户端订单ID", max_length=50)
    time_in_force: str = Field(default="DAY", description="订单有效期", pattern="^(DAY|GTC|IOC|FOK)$")
    
    # 风控参数
    risk_check: bool = Field(default=True, description="是否进行风控检查")
    max_deviation: Optional[float] = Field(None, description="最大价格偏离(%)", ge=0, le=20)


class PositionRequest(BaseModel):
    """持仓查询请求模型"""
    model_config = ConfigDict(validate_assignment=True)
    
    # 查询条件
    symbol: Optional[str] = Field(None, description="股票代码")
    symbols: Optional[List[str]] = Field(None, description="股票代码列表")
    
    # 查询选项
    include_zero: bool = Field(default=False, description="是否包含零持仓")
    include_frozen: bool = Field(default=True, description="是否包含冻结持仓")


class IBrokerAdapter(ABC):
    """券商适配器统一接口
    
    所有券商适配器(QMT、VeighNa、EasyTrader等)必须实现此接口，
    提供统一的交易执行和账户管理能力。
    """
    
    # ============ 生命周期管理 ============
    
    @abstractmethod
    async def initialize(self, account_config: Dict[str, Any]) -> None:
        """初始化券商适配器
        
        Args:
            account_config: 账户配置信息
            
        Raises:
            AdapterError: 初始化失败时抛出
        """
        pass
    
    @abstractmethod
    async def shutdown(self) -> None:
        """关闭券商适配器"""
        pass
    
    @abstractmethod
    async def health_check(self) -> HealthResponse:
        """健康检查
        
        Returns:
            HealthResponse: 券商连接健康状态
        """
        pass
    
    @abstractmethod
    async def get_adapter_info(self) -> AdapterInfo:
        """获取适配器信息
        
        Returns:
            AdapterInfo: 适配器详细信息
        """
        pass
    
    # ============ 账户管理 ============
    
    @abstractmethod
    async def get_account_info(self, account_id: Optional[str] = None) -> StandardAccount:
        """获取账户信息
        
        Args:
            account_id: 账户ID，None为默认账户
            
        Returns:
            StandardAccount: 账户详细信息
        """
        pass
    
    @abstractmethod
    async def get_available_accounts(self) -> List[StandardAccount]:
        """获取可用账户列表
        
        Returns:
            List[StandardAccount]: 账户列表
        """
        pass
    
    # ============ 订单管理 ============
    
    @abstractmethod
    async def place_order(self, order_request: OrderRequest) -> OrderResponse:
        """下单
        
        Args:
            order_request: 下单请求
            
        Returns:
            OrderResponse: 下单响应
        """
        pass
    
    @abstractmethod
    async def cancel_order(self, order_id: str) -> OrderResponse:
        """撤单
        
        Args:
            order_id: 订单ID
            
        Returns:
            OrderResponse: 撤单响应
        """
        pass
    
    @abstractmethod
    async def modify_order(self, 
                         order_id: str,
                         new_quantity: Optional[int] = None,
                         new_price: Optional[Decimal] = None) -> OrderResponse:
        """改单
        
        Args:
            order_id: 订单ID
            new_quantity: 新数量
            new_price: 新价格
            
        Returns:
            OrderResponse: 改单响应
        """
        pass
    
    @abstractmethod
    async def get_order_status(self, order_id: str) -> StandardOrder:
        """查询订单状态
        
        Args:
            order_id: 订单ID
            
        Returns:
            StandardOrder: 订单详细信息
        """
        pass
    
    @abstractmethod
    async def get_orders(self, 
                       start_date: Optional[date] = None,
                       end_date: Optional[date] = None,
                       status: Optional[str] = None) -> List[StandardOrder]:
        """查询订单列表
        
        Args:
            start_date: 开始日期
            end_date: 结束日期  
            status: 订单状态过滤
            
        Returns:
            List[StandardOrder]: 订单列表
        """
        pass
    
    # ============ 持仓管理 ============
    
    @abstractmethod
    async def get_positions(self, request: PositionRequest) -> List[StandardPosition]:
        """查询持仓
        
        Args:
            request: 持仓查询请求
            
        Returns:
            List[StandardPosition]: 持仓列表
        """
        pass
    
    @abstractmethod
    async def get_position(self, symbol: str) -> StandardPosition:
        """查询单个股票持仓
        
        Args:
            symbol: 股票代码
            
        Returns:
            StandardPosition: 持仓信息
        """
        pass
    
    # ============ 资金管理 ============
    
    async def get_buying_power(self, symbol: str, price: Decimal) -> Dict[str, Any]:
        """计算购买力
        
        Args:
            symbol: 股票代码
            price: 购买价格
            
        Returns:
            Dict[str, Any]: 购买力信息
        """
        account = await self.get_account_info()
        
        # 基础计算 (子类可重写实现更精确计算)
        available_cash = account.available_cash
        commission_rate = Decimal('0.0003')  # 默认佣金率
        min_commission = Decimal('5')  # 最低佣金
        
        max_shares = int(available_cash / (price * (1 + commission_rate)))
        commission = max(max_shares * price * commission_rate, min_commission)
        
        return {
            "available_cash": float(available_cash),
            "max_shares": max_shares,
            "estimated_commission": float(commission),
            "buying_power": float(available_cash - commission)
        }
    
    # ============ 风控检查 ============
    
    async def pre_trade_risk_check(self, order_request: OrderRequest) -> Dict[str, Any]:
        """交易前风控检查
        
        Args:
            order_request: 下单请求
            
        Returns:
            Dict[str, Any]: 风控检查结果
        """
        # 默认实现：基础风控检查
        account = await self.get_account_info()
        position = await self.get_position(order_request.symbol)
        
        risk_result = {
            "passed": True,
            "warnings": [],
            "errors": [],
            "risk_score": 0.0
        }
        
        # 资金检查
        if order_request.side == "buy" and order_request.price:
            required_cash = order_request.quantity * order_request.price
            if required_cash > account.available_cash:
                risk_result["passed"] = False
                risk_result["errors"].append("可用资金不足")
        
        # 持仓检查
        if order_request.side == "sell":
            if position.available_quantity < order_request.quantity:
                risk_result["passed"] = False
                risk_result["errors"].append("可用持仓不足")
        
        return risk_result
    
    # ============ 交易记录 ============
    
    @abstractmethod
    async def get_trades(self, 
                       start_date: Optional[date] = None,
                       end_date: Optional[date] = None,
                       symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """查询成交记录
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            symbol: 股票代码过滤
            
        Returns:
            List[Dict]: 成交记录列表
        """
        pass
    
    async def get_day_trades(self, trade_date: Optional[date] = None) -> List[Dict[str, Any]]:
        """查询当日成交
        
        Args:
            trade_date: 交易日期，None为当日
            
        Returns:
            List[Dict]: 当日成交记录
        """
        if trade_date is None:
            trade_date = date.today()
        
        return await self.get_trades(
            start_date=trade_date,
            end_date=trade_date
        )
    
    # ============ 市场信息 ============
    
    async def get_trading_calendar(self, 
                                 year: Optional[int] = None) -> List[date]:
        """获取交易日历(可选实现)
        
        Args:
            year: 年份，None为当年
            
        Returns:
            List[date]: 交易日列表
        """
        # 默认实现：不支持
        from L_ADAPTER.base.exceptions.adapter_exceptions import UnsupportedOperationError
        raise UnsupportedOperationError(f"{self.__class__.__name__} does not support trading calendar")
    
    async def get_market_status(self) -> Dict[str, Any]:
        """获取市场状态(可选实现)
        
        Returns:
            Dict[str, Any]: 市场状态信息
        """
        return {
            "market_open": False,
            "trading_session": "unknown",
            "next_trading_day": None,
            "supported": False
        }
    
    # ============ 批量操作 ============
    
    async def batch_place_orders(self, order_requests: List[OrderRequest]) -> List[OrderResponse]:
        """批量下单
        
        Args:
            order_requests: 下单请求列表
            
        Returns:
            List[OrderResponse]: 下单响应列表
        """
        # 默认实现：并发处理
        import asyncio
        
        tasks = [self.place_order(req) for req in order_requests]
        return await asyncio.gather(*tasks, return_exceptions=True)
    
    async def batch_cancel_orders(self, order_ids: List[str]) -> List[OrderResponse]:
        """批量撤单
        
        Args:
            order_ids: 订单ID列表
            
        Returns:
            List[OrderResponse]: 撤单响应列表
        """
        # 默认实现：并发处理  
        import asyncio
        
        tasks = [self.cancel_order(order_id) for order_id in order_ids]
        return await asyncio.gather(*tasks, return_exceptions=True)
    
    # ============ 工具方法 ============
    
    async def calculate_commission(self, 
                                 symbol: str, 
                                 quantity: int, 
                                 price: Decimal) -> Decimal:
        """计算佣金(可重写)
        
        Args:
            symbol: 股票代码
            quantity: 数量
            price: 价格
            
        Returns:
            Decimal: 佣金金额
        """
        # 默认佣金计算 (万分之三，最低5元)
        amount = quantity * price
        commission = amount * Decimal('0.0003')
        return max(commission, Decimal('5'))
    
    async def get_supported_order_types(self) -> List[str]:
        """获取支持的订单类型
        
        Returns:
            List[str]: 支持的订单类型列表
        """
        # 默认支持的订单类型
        return ["market", "limit"]
    
    async def get_supported_markets(self) -> List[str]:
        """获取支持的市场
        
        Returns:
            List[str]: 支持的市场代码
        """
        # 默认支持A股市场
        return ["SH", "SZ"]