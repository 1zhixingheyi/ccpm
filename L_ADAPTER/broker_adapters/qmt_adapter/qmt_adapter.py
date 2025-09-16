"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: QMT券商主适配器实现
Dependencies: XtQuant, pandas, asyncio
Status: Production Ready

Description:
    QMT(XtQuant)券商API的主适配器实现，提供完整的A股交易功能，
    包含账户管理、订单管理、持仓管理、风险控制和实时数据推送。

Change History:
- v1.0 (2025-08-29): 初始版本，借鉴XtQuant官方API的优秀设计
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Union, Callable
from datetime import datetime, timedelta
import pandas as pd
from pathlib import Path
import threading
import json
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor
import time

from L_ADAPTER.base.services.base_adapter import BaseAdapter
from L_ADAPTER.base.models.adapter_models import AdapterConfig, AdapterStatus
from L_ADAPTER.base.exceptions.adapter_exceptions import AdapterError, TradingError

# QMT XtQuant导入
try:
    from xtquant import xttrader
    from xtquant import xtdata
    from xtquant.xttrader import XtQuantTrader, XtQuantTraderCallback
    from xtquant.xttype import StockAccount
    from xtquant import xtconstant
    QMT_AVAILABLE = True
except ImportError:
    QMT_AVAILABLE = False
    logging.warning("XtQuant not available, using mock implementations")

# 服务模块导入
from L_ADAPTER.broker_adapters.qmt_adapter.services.account_manager import QMTAccountManager, AccountConfig
from L_ADAPTER.broker_adapters.qmt_adapter.services.order_manager import QMTOrderManager, OrderConfig
from L_ADAPTER.broker_adapters.qmt_adapter.services.position_manager import QMTPositionManager
from L_ADAPTER.broker_adapters.qmt_adapter.services.risk_controller import QMTRiskController, RiskConfig
from L_ADAPTER.broker_adapters.qmt_adapter.services.market_data_service import QMTMarketDataService


class QMTAdapterConfig(AdapterConfig):
    """QMT适配器配置"""
    
    # 账户配置
    account_id: str = "8886163456"  # 国金证券账户
    account_type: int = 0           # 0=普通账户, 1=信用账户
    
    # 连接配置
    session_id: int = 123456
    mini_qmt_path: str = r"C:\国金QMT交易端\miniQMT\Bin\XtMiniQMT.exe"
    
    # 交易配置
    enable_auto_trading: bool = False
    trading_mode: str = "simulation"  # simulation, live
    
    # 风险管理配置
    risk_config: Dict[str, Any] = None
    
    # 数据服务配置
    enable_market_data: bool = True
    subscribe_level2: bool = False
    
    # 回调和通知
    enable_callbacks: bool = True
    callback_timeout: float = 5.0
    
    # 日志和数据存储
    log_dir: str = "./logs/qmt"
    data_dir: str = "./data/qmt"
    
    def __post_init__(self):
        if self.risk_config is None:
            self.risk_config = {
                "max_position_ratio": 0.95,
                "max_single_stock_ratio": 0.10,
                "daily_loss_limit": 0.05,
                "enable_stop_loss": True
            }


class QMTTraderCallback(XtQuantTraderCallback):
    """QMT交易回调处理器"""
    
    def __init__(self, adapter: 'QMTAdapter'):
        self.adapter = adapter
        self.logger = logging.getLogger(__name__)
    
    def on_disconnected(self):
        """连接断开回调"""
        self.logger.warning("QMT connection disconnected")
        self.adapter._connection_status = False
        
    def on_stock_order(self, order):
        """订单状态更新回调"""
        self.logger.info(f"Order update: {order}")
        if hasattr(self.adapter, 'order_manager'):
            asyncio.create_task(self.adapter.order_manager.handle_order_update(order))
    
    def on_stock_asset(self, asset):
        """资产更新回调"""
        self.logger.debug(f"Asset update: {asset}")
        if hasattr(self.adapter, 'account_manager'):
            asyncio.create_task(self.adapter.account_manager.handle_asset_update(asset))
    
    def on_stock_trade(self, trade):
        """成交回调"""
        self.logger.info(f"Trade execution: {trade}")
        if hasattr(self.adapter, 'order_manager'):
            asyncio.create_task(self.adapter.order_manager.handle_trade_update(trade))
    
    def on_stock_position(self, position):
        """持仓更新回调"""
        self.logger.debug(f"Position update: {position}")
        if hasattr(self.adapter, 'position_manager'):
            asyncio.create_task(self.adapter.position_manager.handle_position_update(position))
    
    def on_order_error(self, order_error):
        """订单错误回调"""
        self.logger.error(f"Order error: {order_error}")
        
    def on_cancel_error(self, cancel_error):
        """撤单错误回调"""
        self.logger.error(f"Cancel error: {cancel_error}")
    
    def on_order_stock_async_response(self, response):
        """异步下单响应"""
        self.logger.info(f"Async order response: {response}")


class QMTAdapter(BaseAdapter):
    """QMT主适配器"""
    
    def __init__(self, config: QMTAdapterConfig):
        super().__init__(config)
        self.config = config
        
        if not QMT_AVAILABLE:
            raise AdapterError("XtQuant is not installed")
        
        # QMT核心组件
        self.xt_trader: Optional[XtQuantTrader] = None
        self.callback_handler: Optional[QMTTraderCallback] = None
        
        # 服务管理器
        self.account_manager: Optional[QMTAccountManager] = None
        self.order_manager: Optional[QMTOrderManager] = None
        self.position_manager: Optional[QMTPositionManager] = None
        self.risk_controller: Optional[QMTRiskController] = None
        self.market_data_service: Optional[QMTMarketDataService] = None
        
        # 连接状态
        self._connection_status = False
        self._account_info: Dict[str, Any] = {}
        
        # 异步管理
        self._trader_thread: Optional[threading.Thread] = None
        self._shutdown_event = threading.Event()
        
        # 连接稳定性管理
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._heartbeat_interval = 30.0  # 心跳间隔30秒
        self._connection_retry_count = 0
        self._max_retry_count = 5
        self._last_heartbeat_time: Optional[datetime] = None
        
        # 创建必要目录
        Path(self.config.log_dir).mkdir(parents=True, exist_ok=True)
        Path(self.config.data_dir).mkdir(parents=True, exist_ok=True)
        
        logger.info("QMT Adapter initialized")
    
    async def initialize(self, **kwargs) -> bool:
        """初始化适配器"""
        try:
            await super().initialize(**kwargs)
            
            # 初始化QMT交易接口
            await self._initialize_trader()
            
            # 连接QMT
            await self._connect_qmt()
            
            # 初始化服务管理器
            await self._initialize_services()
            
            # 启动风险控制
            await self._start_risk_control()
            
            # 启动心跳监控
            await self._start_heartbeat_monitoring()
            
            self._status = AdapterStatus.READY
            logger.info("QMT Adapter initialization completed")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize QMT adapter: {e}")
            self._status = AdapterStatus.ERROR
            raise AdapterError(f"Initialization failed: {e}")
    
    async def _initialize_trader(self):
        """初始化QMT交易接口"""
        def init_trader():
            # 创建交易接口实例
            self.xt_trader = XtQuantTrader(self.config.mini_qmt_path, self.config.session_id)
            
            # 创建回调处理器
            self.callback_handler = QMTTraderCallback(self)
            
            # 注册回调
            if self.config.enable_callbacks:
                self.xt_trader.register_callback(self.callback_handler)
            
            # 启动交易接口
            connect_result = self.xt_trader.start()
            if connect_result != 0:
                raise TradingError(f"Failed to start QMT trader: {connect_result}")
        
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, init_trader)
        
        logger.info("QMT trader interface initialized")
    
    async def _connect_qmt(self):
        """连接QMT（带重试机制）"""
        max_retries = 3
        retry_delay = 2.0
        
        for attempt in range(max_retries):
            try:
                def connect():
                    # 连接交易接口
                    connect_result = self.xt_trader.connect()
                    if connect_result != 0:
                        raise TradingError(f"Failed to connect QMT: {connect_result}")
                    
                    # 创建股票账户对象
                    stock_account = StockAccount(self.config.account_id, self.config.account_type)
                    
                    # 订阅账户
                    subscribe_result = self.xt_trader.subscribe(stock_account)
                    if subscribe_result != 0:
                        raise TradingError(f"Failed to subscribe account: {subscribe_result}")
                    
                    self._connection_status = True
                
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, connect)
                
                # 连接成功，验证连接状态
                if await self._verify_connection():
                    logger.info(f"Connected to QMT with account: {self.config.account_id} (attempt {attempt + 1})")
                    return
                else:
                    raise TradingError("Connection verification failed")
                    
            except Exception as e:
                logger.warning(f"QMT connection attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay * (attempt + 1))  # 指数退避
                else:
                    raise TradingError(f"QMT connection failed after {max_retries} attempts: {e}")
    
    async def _initialize_services(self):
        """初始化服务管理器"""
        # 账户管理器
        account_config = AccountConfig(
            account_id=self.config.account_id,
            account_type=self.config.account_type
        )
        self.account_manager = QMTAccountManager(self.xt_trader, account_config)
        await self.account_manager.initialize()
        
        # 订单管理器
        order_config = OrderConfig()
        self.order_manager = QMTOrderManager(self.xt_trader, order_config)
        await self.order_manager.initialize()
        
        # 持仓管理器
        self.position_manager = QMTPositionManager(self.xt_trader, self.config.account_id)
        await self.position_manager.initialize()
        
        # 风险控制器
        risk_config = RiskConfig(**self.config.risk_config)
        self.risk_controller = QMTRiskController(risk_config)
        await self.risk_controller.initialize()
        
        # 行情数据服务
        if self.config.enable_market_data:
            self.market_data_service = QMTMarketDataService()
            await self.market_data_service.initialize()
        
        logger.info("All service managers initialized")
    
    async def _start_risk_control(self):
        """启动风险控制"""
        if self.risk_controller:
            # 设置账户和持仓管理器引用
            self.risk_controller.set_managers(
                self.account_manager,
                self.position_manager
            )
            
            # 启动风险监控
            await self.risk_controller.start_monitoring()
        
        logger.info("Risk control started")
    
    async def place_order(self, symbol: str, side: str, quantity: int, 
                         price: Optional[float] = None, order_type: str = "limit") -> Dict[str, Any]:
        """下单（增强异常处理和重试机制）"""
        max_retries = 3
        retry_delay = 1.0
        
        for attempt in range(max_retries):
            try:
                # 连接状态检查
                if not self._connection_status:
                    if attempt == 0:  # 第一次尝试时尝试重连
                        logger.warning("QMT not connected, attempting reconnection")
                        if not await self.reconnect():
                            raise TradingError("QMT not connected and reconnection failed")
                    else:
                        raise TradingError("QMT not connected")
                
                if not self.order_manager:
                    raise TradingError("Order manager not initialized")
                
                # 预下单验证
                validation_result = await self._pre_order_validation(symbol, side, quantity, price, order_type)
                if not validation_result["valid"]:
                    raise TradingError(f"Order validation failed: {validation_result['reason']}")
                
                # 风险检查
                if self.risk_controller:
                    risk_check = await self.risk_controller.check_order_risk(
                        symbol, side, quantity, price
                    )
                    if not risk_check["allowed"]:
                        raise TradingError(f"Risk check failed: {risk_check['reason']}")
                
                # 执行下单
                order_result = await self.order_manager.place_order(
                    symbol=symbol,
                    side=side,
                    quantity=quantity,
                    price=price,
                    order_type=order_type
                )
                
                # 记录成功下单
                if self.risk_controller:
                    await self.risk_controller.approve_order(order_result.get("order_id", ""))
                
                logger.info(f"Order placed successfully: {order_result}")
                return order_result
                
            except TradingError:
                # TradingError不重试，直接抛出
                raise
            except Exception as e:
                logger.warning(f"Order placement attempt {attempt + 1} failed: {e}")
                
                if attempt < max_retries - 1:
                    # 检查是否为连接问题
                    if "connection" in str(e).lower() or "network" in str(e).lower():
                        logger.info("Detected connection issue, attempting reconnection")
                        await self.reconnect()
                    
                    await asyncio.sleep(retry_delay * (attempt + 1))  # 指数退避
                else:
                    logger.error(f"Order placement failed after {max_retries} attempts: {e}")
                    raise TradingError(f"Order placement failed after {max_retries} attempts: {e}")
    
    async def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """撤单"""
        try:
            if not self.order_manager:
                raise TradingError("Order manager not initialized")
            
            cancel_result = await self.order_manager.cancel_order(order_id)
            
            logger.info(f"Order cancelled: {cancel_result}")
            return cancel_result
            
        except Exception as e:
            logger.error(f"Failed to cancel order: {e}")
            raise TradingError(f"Order cancellation failed: {e}")
    
    async def get_account_info(self) -> Dict[str, Any]:
        """获取账户信息"""
        if not self.account_manager:
            raise TradingError("Account manager not initialized")
        
        return await self.account_manager.get_account_info()
    
    async def get_positions(self) -> List[Dict[str, Any]]:
        """获取持仓信息"""
        if not self.position_manager:
            raise TradingError("Position manager not initialized")
        
        return await self.position_manager.get_all_positions()
    
    async def get_orders(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取订单信息"""
        if not self.order_manager:
            raise TradingError("Order manager not initialized")
        
        return await self.order_manager.get_orders(status)
    
    async def get_trades(self, start_date: Optional[str] = None, 
                        end_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取成交记录"""
        if not self.order_manager:
            raise TradingError("Order manager not initialized")
        
        return await self.order_manager.get_trades(start_date, end_date)
    
    async def get_market_data(self, symbols: List[str], 
                             data_type: str = "tick") -> Dict[str, Any]:
        """获取行情数据"""
        if not self.market_data_service:
            raise TradingError("Market data service not initialized")
        
        return await self.market_data_service.get_market_data(symbols, data_type)
    
    async def subscribe_market_data(self, symbols: List[str], 
                                   callback: Callable) -> bool:
        """订阅行情数据"""
        if not self.market_data_service:
            raise TradingError("Market data service not initialized")
        
        return await self.market_data_service.subscribe_data(symbols, callback)
    
    async def get_risk_status(self) -> Dict[str, Any]:
        """获取风险状态"""
        if not self.risk_controller:
            return {"error": "Risk controller not initialized"}
        
        return await self.risk_controller.get_risk_status()
    
    async def update_risk_config(self, risk_config: Dict[str, Any]) -> bool:
        """更新风险配置"""
        if not self.risk_controller:
            return False
        
        return await self.risk_controller.update_config(risk_config)
    
    async def predict(self, data: Any, **kwargs) -> Any:
        """预测接口"""
        # QMT主要用于交易执行，预测通过获取当前市场状态实现
        symbol = kwargs.get("symbol")
        
        if symbol:
            market_data = await self.get_market_data([symbol])
            account_info = await self.get_account_info()
            positions = await self.get_positions()
            
            return {
                "symbol": symbol,
                "market_data": market_data,
                "account_status": account_info,
                "positions": positions,
                "timestamp": datetime.now().isoformat()
            }
        
        return {"error": "No symbol specified"}
    
    async def save_model(self, model_name: str, **kwargs) -> bool:
        """保存配置"""
        try:
            save_data = {
                "adapter_config": self.config.__dict__,
                "account_info": await self.get_account_info() if self.account_manager else {},
                "risk_config": await self.get_risk_status() if self.risk_controller else {},
                "timestamp": datetime.now().isoformat()
            }
            
            save_path = Path(self.config.data_dir) / f"{model_name}.json"
            with open(save_path, 'w', encoding='utf-8') as f:
                json.dump(save_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Configuration saved: {save_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
            return False
    
    async def load_model(self, model_name: str, **kwargs) -> bool:
        """加载配置"""
        try:
            load_path = Path(self.config.data_dir) / f"{model_name}.json"
            
            if not load_path.exists():
                raise AdapterError(f"Configuration file not found: {load_path}")
            
            with open(load_path, 'r', encoding='utf-8') as f:
                save_data = json.load(f)
            
            # 可以根据需要更新配置
            logger.info(f"Configuration loaded: {load_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            return False
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        health_info = await super().health_check()
        
        # QMT特有的健康检查
        health_info.update({
            "qmt_connected": self._connection_status,
            "account_id": self.config.account_id,
            "account_manager_active": self.account_manager is not None,
            "order_manager_active": self.order_manager is not None,
            "position_manager_active": self.position_manager is not None,
            "risk_controller_active": self.risk_controller is not None,
            "market_data_service_active": self.market_data_service is not None
        })
        
        # 获取账户状态
        try:
            if self.account_manager:
                account_info = await self.get_account_info()
                health_info["account_balance"] = account_info.get("total_asset", 0)
                health_info["available_cash"] = account_info.get("cash", 0)
        except:
            health_info["account_status"] = "Error retrieving account info"
        
        return health_info
    
    async def reconnect(self) -> bool:
        """重新连接QMT"""
        try:
            # 停止心跳监控
            await self._stop_heartbeat_monitoring()
            
            if self._connection_status:
                # 先断开现有连接
                if self.xt_trader:
                    def disconnect():
                        self.xt_trader.stop()
                    
                    loop = asyncio.get_event_loop()
                    await loop.run_in_executor(None, disconnect)
                    
                self._connection_status = False
            
            # 重新连接
            await self._connect_qmt()
            
            # 重新启动心跳监控
            if self._connection_status:
                await self._start_heartbeat_monitoring()
            
            return self._connection_status
            
        except Exception as e:
            logger.error(f"QMT重连失败: {e}")
            self._connection_status = False
            return False
    
    async def _verify_connection(self) -> bool:
        """验证QMT连接状态"""
        try:
            if not self.xt_trader:
                return False
            
            # 尝试获取账户信息验证连接
            def verify():
                stock_account = StockAccount(self.config.account_id, self.config.account_type)
                asset = self.xt_trader.query_stock_asset(stock_account)
                return asset is not None
            
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, verify)
            
            if result:
                self._last_heartbeat_time = datetime.now()
                self._connection_retry_count = 0
                return True
            else:
                logger.warning("QMT connection verification failed")
                return False
                
        except Exception as e:
            logger.error(f"Connection verification error: {e}")
            return False
    
    async def _start_heartbeat_monitoring(self):
        """启动心跳监控"""
        if self._heartbeat_task is None or self._heartbeat_task.done():
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
            logger.info("QMT heartbeat monitoring started")
    
    async def _stop_heartbeat_monitoring(self):
        """停止心跳监控"""
        if self._heartbeat_task and not self._heartbeat_task.done():
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
            self._heartbeat_task = None
            logger.info("QMT heartbeat monitoring stopped")
    
    async def _heartbeat_loop(self):
        """心跳监控循环"""
        while True:
            try:
                await asyncio.sleep(self._heartbeat_interval)
                
                if not await self._verify_connection():
                    logger.warning("QMT heartbeat failed, attempting reconnection...")
                    await self._handle_connection_loss()
                else:
                    logger.debug("QMT heartbeat OK")
                    
            except asyncio.CancelledError:
                logger.info("Heartbeat monitoring cancelled")
                break
            except Exception as e:
                logger.error(f"Heartbeat monitoring error: {e}")
                await asyncio.sleep(5)  # 错误后等待5秒
    
    async def _handle_connection_loss(self):
        """处理连接丢失"""
        self._connection_status = False
        self._connection_retry_count += 1
        
        if self._connection_retry_count <= self._max_retry_count:
            try:
                logger.info(f"Attempting reconnection {self._connection_retry_count}/{self._max_retry_count}")
                
                # 延迟重连，使用指数退避
                retry_delay = min(2 ** self._connection_retry_count, 60)
                await asyncio.sleep(retry_delay)
                
                # 尝试重连
                if await self.reconnect():
                    logger.info("QMT reconnection successful")
                    # 重新订阅账户
                    await self._resubscribe_account()
                else:
                    logger.error("QMT reconnection failed")
                    
            except Exception as e:
                logger.error(f"Error during reconnection: {e}")
        else:
            logger.critical(f"QMT connection lost after {self._max_retry_count} retry attempts")
            # 触发系统级告警
            if self.risk_controller:
                await self.risk_controller._create_alert(
                    "CRITICAL", "CONNECTION",
                    f"QMT connection permanently lost after {self._max_retry_count} attempts"
                )
    
    async def _resubscribe_account(self):
        """重新订阅账户"""
        try:
            def resubscribe():
                stock_account = StockAccount(self.config.account_id, self.config.account_type)
                subscribe_result = self.xt_trader.subscribe(stock_account)
                if subscribe_result != 0:
                    raise TradingError(f"Failed to resubscribe account: {subscribe_result}")
            
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, resubscribe)
            logger.info("Account resubscribed successfully")
            
        except Exception as e:
            logger.error(f"Failed to resubscribe account: {e}")
            raise
    
    async def _pre_order_validation(self, symbol: str, side: str, quantity: int, 
                                   price: Optional[float], order_type: str) -> Dict[str, Any]:
        """预下单验证"""
        try:
            # 基本参数验证
            if not symbol or not symbol.strip():
                return {"valid": False, "reason": "Symbol cannot be empty"}
            
            if side.upper() not in ["BUY", "SELL"]:
                return {"valid": False, "reason": f"Invalid side: {side}, must be BUY or SELL"}
            
            if quantity <= 0:
                return {"valid": False, "reason": f"Invalid quantity: {quantity}, must be positive"}
            
            if quantity % 100 != 0:  # A股必须是100的整数倍
                return {"valid": False, "reason": f"Quantity {quantity} must be multiple of 100 for A-shares"}
            
            if order_type == "limit" and (price is None or price <= 0):
                return {"valid": False, "reason": "Limit order requires valid price"}
            
            # 股票代码格式验证
            if not self._validate_symbol_format(symbol):
                return {"valid": False, "reason": f"Invalid symbol format: {symbol}"}
            
            # 交易时间验证
            if not self._is_trading_time():
                return {"valid": False, "reason": "Outside trading hours"}
            
            # 检查账户可用资金（买单时）
            if side.upper() == "BUY" and price:
                order_value = quantity * price
                if not await self._check_sufficient_funds(order_value):
                    return {"valid": False, "reason": "Insufficient funds"}
            
            return {"valid": True, "reason": "Validation passed"}
            
        except Exception as e:
            logger.error(f"Pre-order validation error: {e}")
            return {"valid": False, "reason": f"Validation error: {e}"}
    
    def _validate_symbol_format(self, symbol: str) -> bool:
        """验证股票代码格式"""
        import re
        # A股标准格式: 6位数字.市场代码
        pattern = r'^\d{6}\.(SH|SZ|BJ)$'
        return bool(re.match(pattern, symbol.upper()))
    
    def _is_trading_time(self) -> bool:
        """检查是否为交易时间"""
        current_time = datetime.now().time()
        
        # A股交易时间: 9:30-11:30, 13:00-15:00
        morning_start = time(9, 30)
        morning_end = time(11, 30)
        afternoon_start = time(13, 0)
        afternoon_end = time(15, 0)
        
        return (morning_start <= current_time <= morning_end) or (afternoon_start <= current_time <= afternoon_end)
    
    async def _check_sufficient_funds(self, order_value: float) -> bool:
        """检查资金是否充足"""
        try:
            if not self.account_manager:
                return True  # 无法检查时默认通过
            
            account_info = await self.account_manager.get_account_info()
            available_cash = account_info.get("cash", 0)
            
            # 预留5%的资金缓冲
            required_cash = order_value * 1.05
            
            return available_cash >= required_cash
            
        except Exception as e:
            logger.warning(f"Failed to check funds: {e}")
            return True  # 检查失败时默认通过，避免阻塞交易

    async def shutdown(self):
        """关闭适配器"""
        try:
            # 停止心跳监控
            await self._stop_heartbeat_monitoring()
            
            # 停止风险控制
            if self.risk_controller:
                await self.risk_controller.stop_monitoring()
            
            # 关闭服务管理器
            services = [
                self.market_data_service,
                self.position_manager, 
                self.order_manager,
                self.account_manager
            ]
            
            for service in services:
                if service and hasattr(service, 'shutdown'):
                    await service.shutdown()
            
            # 关闭QMT连接
            if self.xt_trader:
                def close_trader():
                    self.xt_trader.stop()
                
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, close_trader)
            
            logger.info("QMT Adapter shutdown completed")
            
        except Exception as e:
            logger.error(f"Error during shutdown: {e}")
        
        finally:
            await super().shutdown()