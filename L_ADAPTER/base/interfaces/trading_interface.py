"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 交易接口适配器统一接口定义
Dependencies: abc、typing、datetime、pydantic、decimal
Status: Development

Description:
    定义交易接口适配器的统一接口标准，
    所有交易适配器(ZVT/QTeasy/EasyTrader等)必须实现此接口。

Change History:
- v1.0 (2025-08-28): 初始版本，定义交易接口统一接口
"""

from abc import ABC, abstractmethod
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Union
from decimal import Decimal
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict

from L_ADAPTER.base.models.response_models import HealthResponse
from L_ADAPTER.base.models.adapter_models import AdapterInfo


class OrderType(str, Enum):
    """订单类型"""
    MARKET = "market"        # 市价单
    LIMIT = "limit"          # 限价单
    STOP = "stop"            # 止损单
    STOP_LIMIT = "stop_limit"  # 止损限价单


class OrderSide(str, Enum):
    """订单方向"""
    BUY = "buy"              # 买入
    SELL = "sell"            # 卖出


class OrderStatus(str, Enum):
    """订单状态"""
    PENDING = "pending"      # 待提交
    SUBMITTED = "submitted"  # 已提交
    PARTIAL_FILLED = "partial_filled"  # 部分成交
    FILLED = "filled"        # 完全成交
    CANCELLED = "cancelled"  # 已撤销
    REJECTED = "rejected"    # 已拒绝
    FAILED = "failed"        # 失败


class TradingOrder(BaseModel):
    """交易订单模型"""
    model_config = ConfigDict(validate_assignment=True)
    
    # 订单基本信息
    order_id: str = Field(description="订单ID")
    symbol: str = Field(description="交易标的")
    side: OrderSide = Field(description="订单方向")
    order_type: OrderType = Field(description="订单类型")
    
    # 订单数量和价格
    quantity: int = Field(gt=0, description="订单数量")
    price: Optional[Decimal] = Field(None, description="订单价格(限价单必需)")
    stop_price: Optional[Decimal] = Field(None, description="止损价格")
    
    # 订单状态
    status: OrderStatus = Field(default=OrderStatus.PENDING, description="订单状态")
    filled_quantity: int = Field(default=0, ge=0, description="已成交数量")
    avg_fill_price: Optional[Decimal] = Field(None, description="平均成交价")
    
    # 时间信息
    created_time: datetime = Field(description="创建时间")
    submitted_time: Optional[datetime] = Field(None, description="提交时间")
    filled_time: Optional[datetime] = Field(None, description="成交时间")
    
    # 附加信息
    metadata: Dict[str, Any] = Field(default_factory=dict, description="附加信息")


class Position(BaseModel):
    """持仓信息模型"""
    model_config = ConfigDict(validate_assignment=True)
    
    # 持仓基本信息
    symbol: str = Field(description="持仓标的")
    quantity: int = Field(description="持仓数量")
    avg_cost: Decimal = Field(description="平均成本")
    
    # 市值信息
    current_price: Decimal = Field(description="当前价格")
    market_value: Decimal = Field(description="市场价值")
    
    # 盈亏信息
    unrealized_pnl: Decimal = Field(description="未实现盈亏")
    unrealized_pnl_pct: Decimal = Field(description="未实现盈亏百分比")
    
    # 时间信息
    last_updated: datetime = Field(description="最后更新时间")
    
    # 附加信息
    metadata: Dict[str, Any] = Field(default_factory=dict, description="附加信息")


class AccountInfo(BaseModel):
    """账户信息模型"""
    model_config = ConfigDict(validate_assignment=True)
    
    # 账户基本信息
    account_id: str = Field(description="账户ID")
    broker_name: str = Field(description="券商名称")
    
    # 资金信息
    total_asset: Decimal = Field(description="总资产")
    available_cash: Decimal = Field(description="可用现金")
    frozen_cash: Decimal = Field(description="冻结资金")
    market_value: Decimal = Field(description="持仓市值")
    
    # 盈亏信息
    today_pnl: Decimal = Field(description="当日盈亏")
    total_pnl: Decimal = Field(description="总盈亏")
    
    # 风险指标
    buying_power: Decimal = Field(description="购买力")
    margin_ratio: Optional[Decimal] = Field(None, description="保证金比例")
    
    # 时间信息
    last_updated: datetime = Field(description="最后更新时间")
    
    # 附加信息
    metadata: Dict[str, Any] = Field(default_factory=dict, description="附加信息")


class TradingConfig(BaseModel):
    """交易配置模型"""
    model_config = ConfigDict(validate_assignment=True)
    
    # 账户配置
    account_id: str = Field(description="账户ID")
    broker_type: str = Field(description="券商类型")
    
    # 交易参数
    max_orders_per_second: int = Field(
        default=10,
        gt=0,
        description="每秒最大订单数"
    )
    order_timeout: int = Field(
        default=30,
        gt=0,
        description="订单超时时间(秒)"
    )
    
    # 风险控制
    max_position_per_stock: Decimal = Field(
        default=Decimal("0.1"),
        ge=0, le=1,
        description="单股最大仓位"
    )
    max_total_position: Decimal = Field(
        default=Decimal("0.9"),
        ge=0, le=1,
        description="最大总仓位"
    )
    
    # 交易成本
    commission_rate: Decimal = Field(
        default=Decimal("0.0003"),
        ge=0, le=1,
        description="手续费率"
    )
    
    # 其他参数
    parameters: Dict[str, Any] = Field(default_factory=dict, description="交易接口特定参数")


class ITradingAdapter(ABC):
    """交易接口适配器统一接口
    
    所有交易适配器(ZVT、QTeasy、EasyTrader等)必须实现此接口，
    提供统一的交易执行和账户管理能力。
    """
    
    # ============ 生命周期管理 ============
    
    @abstractmethod
    async def initialize(self, config: TradingConfig) -> None:
        """初始化交易适配器
        
        Args:
            config: 交易配置
            
        Raises:
            AdapterError: 初始化失败时抛出
        """
        pass
    
    @abstractmethod
    async def shutdown(self) -> None:
        """关闭交易适配器"""
        pass
    
    @abstractmethod
    async def health_check(self) -> HealthResponse:
        """健康检查
        
        Returns:
            HealthResponse: 交易接口健康状态
        """
        pass
    
    @abstractmethod
    async def get_adapter_info(self) -> AdapterInfo:
        """获取适配器信息
        
        Returns:
            AdapterInfo: 适配器详细信息
        """
        pass
    
    # ============ 连接管理 ============
    
    @abstractmethod
    async def connect(self) -> bool:
        """连接到交易接口
        
        Returns:
            bool: 是否连接成功
        """
        pass
    
    @abstractmethod
    async def disconnect(self) -> bool:
        """断开交易接口连接
        
        Returns:
            bool: 是否断开成功
        """
        pass
    
    @abstractmethod
    async def is_connected(self) -> bool:
        """检查连接状态
        
        Returns:
            bool: 是否已连接
        """
        pass
    
    # ============ 订单管理 ============
    
    @abstractmethod
    async def submit_order(self, order: TradingOrder) -> str:
        """提交订单
        
        Args:
            order: 交易订单
            
        Returns:
            str: 交易所订单ID
        """
        pass
    
    @abstractmethod
    async def cancel_order(self, order_id: str) -> bool:
        """取消订单
        
        Args:
            order_id: 订单ID
            
        Returns:
            bool: 是否成功取消
        """
        pass
    
    @abstractmethod
    async def get_order_status(self, order_id: str) -> TradingOrder:
        """获取订单状态
        
        Args:
            order_id: 订单ID
            
        Returns:
            TradingOrder: 订单详情
        """
        pass
    
    @abstractmethod
    async def get_orders(self, 
                        symbol: Optional[str] = None,
                        status: Optional[OrderStatus] = None) -> List[TradingOrder]:
        """获取订单列表
        
        Args:
            symbol: 股票代码(可选)
            status: 订单状态(可选)
            
        Returns:
            List[TradingOrder]: 订单列表
        """
        pass
    
    # ============ 持仓管理 ============
    
    @abstractmethod
    async def get_positions(self, symbol: Optional[str] = None) -> List[Position]:
        """获取持仓信息
        
        Args:
            symbol: 股票代码(可选)
            
        Returns:
            List[Position]: 持仓列表
        """
        pass
    
    @abstractmethod
    async def get_account_info(self) -> AccountInfo:
        """获取账户信息
        
        Returns:
            AccountInfo: 账户详情
        """
        pass
    
    # ============ 市场数据 ============
    
    async def get_current_price(self, symbol: str) -> Optional[Decimal]:
        """获取当前价格(可选实现)
        
        Args:
            symbol: 股票代码
            
        Returns:
            Optional[Decimal]: 当前价格
        """
        # 默认实现：不支持
        raise UnsupportedOperationError(f"{self.__class__.__name__} does not support real-time price")
    
    async def get_market_status(self) -> Dict[str, Any]:
        """获取市场状态(可选实现)
        
        Returns:
            Dict[str, Any]: 市场状态信息
        """
        return {
            "market_open": False,
            "trading_session": "unknown",
            "supported": False,
            "message": f"{self.__class__.__name__} does not support market status"
        }
    
    # ============ 风险控制 ============
    
    async def validate_order(self, order: TradingOrder) -> Dict[str, Any]:
        """验证订单(可选实现)
        
        Args:
            order: 交易订单
            
        Returns:
            Dict[str, Any]: 验证结果
        """
        return {
            "valid": True,
            "warnings": [],
            "errors": [],
            "risk_assessment": "not_implemented"
        }
    
    async def check_risk_limits(self, order: TradingOrder) -> Dict[str, Any]:
        """检查风险限制(可选实现)
        
        Args:
            order: 交易订单
            
        Returns:
            Dict[str, Any]: 风险检查结果
        """
        return {
            "within_limits": True,
            "risk_level": "unknown",
            "warnings": [],
            "max_position_check": False,
            "buying_power_check": False
        }
    
    # ============ 工具方法 ============
    
    async def get_trading_capabilities(self) -> Dict[str, Any]:
        """获取交易能力描述
        
        Returns:
            Dict[str, Any]: 交易能力信息
        """
        return {
            "supports_market_orders": True,
            "supports_limit_orders": True,
            "supports_stop_orders": False,
            "supports_real_time": True,
            "supports_portfolio_trading": False,
            "max_orders_per_second": 10,
            "latency_ms": "unknown"
        }
    
    @abstractmethod
    async def get_supported_symbols(self) -> List[str]:
        """获取支持的交易标的列表
        
        Returns:
            List[str]: 支持的股票代码列表
        """
        pass
    
    async def get_trading_calendar(self, 
                                 start_date: date,
                                 end_date: date) -> List[date]:
        """获取交易日历(可选实现)
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            List[date]: 交易日列表
        """
        # 默认实现：不支持
        raise UnsupportedOperationError(f"{self.__class__.__name__} does not support trading calendar")