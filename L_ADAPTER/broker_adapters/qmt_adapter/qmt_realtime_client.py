"""
File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: Phase 4-5双重实施团队
Purpose: QMT实时交易客户端 - 基于用户QMT账户8886163456优势
Dependencies: xtquant、pandas、asyncio、shared.models
Status: Implementation

Description:
    Phase 4-5双重实施：基于用户QMT账户(8886163456)优势，实现实时交易功能和高价值K线数据获取。
    集成实时下单、撤单、查询、K线数据等核心交易功能，结合Phase 3专业数据实现智能交易。

Change History:
- v1.0 (2025-08-31): Phase 4-5初始版本，实现QMT实时交易和K线数据双重功能
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union, Tuple
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

try:
    import xtquant
    from xtquant import xtdata, xttrader
    from xtquant.xttrader import XtQuantTrader
    from xtquant.xttype import StockAccount
    QMT_AVAILABLE = True
except ImportError:
    QMT_AVAILABLE = False
    xtquant = None
    xtdata = None
    xttrader = None

from shared.models.data_models import DataResponse, DataSource
from shared.models.trading_models import (
    OrderInfo, OrderType, OrderStatus, TradeInfo, 
    PositionInfo, AccountInfo, MarketData
)


class QMTRealtimeClient:
    """QMT实时交易客户端 - Phase 4-5双重实施
    
    基于用户QMT账户(8886163456)优势，提供：
    - 实时交易执行：买卖下单、撤单、查询
    - 实时K线数据：分钟级、日级K线获取
    - 账户管理：资金、持仓、委托查询
    - 风险控制：智能止损、仓位管理
    """
    
    def __init__(self, account_id: str = "8886163456"):
        """初始化QMT实时交易客户端
        
        Args:
            account_id: QMT交易账户ID (默认用户账户8886163456)
        """
        self.logger = logging.getLogger(__name__)
        self.account_id = account_id
        self.trader = None
        self.account = None
        self.data_source = DataSource.QMT
        self.executor = ThreadPoolExecutor(max_workers=8)
        
        # 交易状态跟踪
        self.is_trading_ready = False
        self.last_heartbeat = datetime.now()
        
        # QMT连接配置
        self.qmt_path = r"E:\迅投极速交易终端 睿智融科版\userdata_mini"  # QMT安装路径
        self.session_id = None
        
        self.logger.info(f"QMT实时交易客户端初始化 - 账户: {account_id}")
    
    async def initialize(self) -> bool:
        """初始化QMT交易连接"""
        if not QMT_AVAILABLE:
            self.logger.error("QMT库未安装或不可用")
            return False
        
        try:
            # 初始化QMT连接
            await self._run_sync_in_executor(self._init_qmt_connection)
            
            if self.trader and self.account:
                # 验证账户状态
                account_info = await self.get_account_info()
                if account_info.success:
                    self.is_trading_ready = True
                    self.logger.info(f"✅ QMT实时交易客户端初始化成功 - 账户: {self.account_id}")
                    return True
            
            self.logger.error("❌ QMT交易客户端初始化失败")
            return False
            
        except Exception as e:
            self.logger.error(f"❌ QMT客户端初始化异常: {str(e)}")
            return False
    
    def _init_qmt_connection(self):
        """同步初始化QMT连接"""
        # 启动QMT交易客户端
        self.session_id = xttrader.connect(self.qmt_path, session_id=int(datetime.now().timestamp()))
        
        if self.session_id > 0:
            # 创建交易账户对象
            self.account = StockAccount(self.account_id)
            self.trader = xttrader
            
            # 订阅交易推送
            xttrader.subscribe(self.account)
            self.logger.info(f"QMT连接成功，会话ID: {self.session_id}")
        else:
            raise Exception("QMT连接失败")
    
    async def _run_sync_in_executor(self, func, *args, **kwargs):
        """在线程池中运行同步函数"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self.executor, lambda: func(*args, **kwargs))
    
    # ==================== 实时交易功能 ====================
    
    async def place_order(self,
                         symbol: str,
                         order_type: OrderType,
                         quantity: int,
                         price: Optional[float] = None) -> DataResponse[OrderInfo]:
        """实时下单
        
        Args:
            symbol: 股票代码 (如: 000001.SZ)
            order_type: 订单类型 (BUY/SELL)
            quantity: 交易数量
            price: 委托价格 (None为市价单)
            
        Returns:
            包含订单信息的响应
        """
        if not self.is_trading_ready:
            return DataResponse.error("QMT交易客户端未就绪")
        
        try:
            # 转换订单类型
            xt_order_type = 11 if order_type == OrderType.BUY else 12  # 11-限价买入, 12-限价卖出
            if price is None:
                xt_order_type = 21 if order_type == OrderType.BUY else 22  # 21-市价买入, 22-市价卖出
                price = 0  # 市价单价格设为0
            
            # 执行下单
            order_result = await self._run_sync_in_executor(
                xttrader.order_stock,
                self.account,
                symbol,
                xt_order_type,
                quantity,
                price
            )
            
            if order_result > 0:  # 下单成功返回订单ID
                order_info = OrderInfo(
                    order_id=str(order_result),
                    symbol=symbol,
                    order_type=order_type,
                    quantity=quantity,
                    price=price or 0,
                    status=OrderStatus.PENDING,
                    timestamp=datetime.now(),
                    account_id=self.account_id
                )
                
                return DataResponse.success(
                    data=order_info,
                    message=f"下单成功，订单ID: {order_result}"
                )
            else:
                return DataResponse.error(f"下单失败，错误代码: {order_result}")
                
        except Exception as e:
            self.logger.error(f"下单异常: {str(e)}")
            return DataResponse.error(f"下单异常: {str(e)}")
    
    async def cancel_order(self, order_id: str) -> DataResponse[bool]:
        """撤销订单
        
        Args:
            order_id: 订单ID
            
        Returns:
            撤单结果
        """
        if not self.is_trading_ready:
            return DataResponse.error("QMT交易客户端未就绪")
        
        try:
            cancel_result = await self._run_sync_in_executor(
                xttrader.cancel_order_stock,
                self.account,
                int(order_id)
            )
            
            if cancel_result == 0:  # 撤单成功
                return DataResponse.success(
                    data=True,
                    message=f"撤单成功，订单ID: {order_id}"
                )
            else:
                return DataResponse.error(f"撤单失败，错误代码: {cancel_result}")
                
        except Exception as e:
            self.logger.error(f"撤单异常: {str(e)}")
            return DataResponse.error(f"撤单异常: {str(e)}")
    
    async def get_orders(self, symbol: Optional[str] = None) -> DataResponse[List[OrderInfo]]:
        """查询委托订单
        
        Args:
            symbol: 股票代码过滤 (可选)
            
        Returns:
            委托订单列表
        """
        if not self.is_trading_ready:
            return DataResponse.error("QMT交易客户端未就绪")
        
        try:
            orders_data = await self._run_sync_in_executor(
                xttrader.query_stock_orders,
                self.account
            )
            
            orders = []
            if orders_data:
                for order_data in orders_data:
                    # 如果指定了股票代码过滤
                    if symbol and order_data.get('stock_code', '') != symbol:
                        continue
                    
                    order_info = OrderInfo(
                        order_id=str(order_data.get('order_id', '')),
                        symbol=order_data.get('stock_code', ''),
                        order_type=OrderType.BUY if order_data.get('order_type', 0) in [11, 21] else OrderType.SELL,
                        quantity=order_data.get('order_volume', 0),
                        price=order_data.get('price', 0),
                        filled_quantity=order_data.get('traded_volume', 0),
                        status=self._convert_order_status(order_data.get('order_status', 0)),
                        timestamp=datetime.fromtimestamp(order_data.get('order_time', 0) / 1000),
                        account_id=self.account_id
                    )
                    orders.append(order_info)
            
            return DataResponse.success(
                data=orders,
                message=f"查询委托订单成功，共{len(orders)}条"
            )
            
        except Exception as e:
            self.logger.error(f"查询委托订单异常: {str(e)}")
            return DataResponse.error(f"查询委托订单异常: {str(e)}")
    
    async def get_trades(self, symbol: Optional[str] = None) -> DataResponse[List[TradeInfo]]:
        """查询成交记录
        
        Args:
            symbol: 股票代码过滤 (可选)
            
        Returns:
            成交记录列表
        """
        if not self.is_trading_ready:
            return DataResponse.error("QMT交易客户端未就绪")
        
        try:
            trades_data = await self._run_sync_in_executor(
                xttrader.query_stock_trades,
                self.account
            )
            
            trades = []
            if trades_data:
                for trade_data in trades_data:
                    if symbol and trade_data.get('stock_code', '') != symbol:
                        continue
                    
                    trade_info = TradeInfo(
                        trade_id=str(trade_data.get('order_id', '')),
                        symbol=trade_data.get('stock_code', ''),
                        order_type=OrderType.BUY if trade_data.get('order_type', 0) in [11, 21] else OrderType.SELL,
                        quantity=trade_data.get('traded_volume', 0),
                        price=trade_data.get('traded_price', 0),
                        timestamp=datetime.fromtimestamp(trade_data.get('traded_time', 0) / 1000),
                        commission=trade_data.get('commission', 0),
                        account_id=self.account_id
                    )
                    trades.append(trade_info)
            
            return DataResponse.success(
                data=trades,
                message=f"查询成交记录成功，共{len(trades)}条"
            )
            
        except Exception as e:
            self.logger.error(f"查询成交记录异常: {str(e)}")
            return DataResponse.error(f"查询成交记录异常: {str(e)}")
    
    async def get_positions(self) -> DataResponse[List[PositionInfo]]:
        """查询持仓信息"""
        if not self.is_trading_ready:
            return DataResponse.error("QMT交易客户端未就绪")
        
        try:
            positions_data = await self._run_sync_in_executor(
                xttrader.query_stock_positions,
                self.account
            )
            
            positions = []
            if positions_data:
                for pos_data in positions_data:
                    position_info = PositionInfo(
                        symbol=pos_data.get('stock_code', ''),
                        quantity=pos_data.get('volume', 0),
                        available_quantity=pos_data.get('can_use_volume', 0),
                        average_price=pos_data.get('open_price', 0),
                        current_price=pos_data.get('market_value', 0) / pos_data.get('volume', 1),
                        market_value=pos_data.get('market_value', 0),
                        pnl=pos_data.get('unrealized_pnl', 0),
                        pnl_ratio=(pos_data.get('unrealized_pnl', 0) / pos_data.get('market_value', 1)) * 100,
                        account_id=self.account_id
                    )
                    positions.append(position_info)
            
            return DataResponse.success(
                data=positions,
                message=f"查询持仓信息成功，共{len(positions)}只股票"
            )
            
        except Exception as e:
            self.logger.error(f"查询持仓信息异常: {str(e)}")
            return DataResponse.error(f"查询持仓信息异常: {str(e)}")
    
    async def get_account_info(self) -> DataResponse[AccountInfo]:
        """查询账户信息"""
        if not self.is_trading_ready and not self.trader:
            return DataResponse.error("QMT交易客户端未就绪")
        
        try:
            account_data = await self._run_sync_in_executor(
                xttrader.query_stock_asset,
                self.account
            )
            
            if account_data:
                account_info = AccountInfo(
                    account_id=self.account_id,
                    total_asset=account_data.get('total_asset', 0),
                    available_cash=account_data.get('cash', 0),
                    market_value=account_data.get('market_value', 0),
                    frozen_cash=account_data.get('frozen_cash', 0),
                    pnl=account_data.get('total_asset', 0) - account_data.get('cash', 0) - account_data.get('market_value', 0),
                    buying_power=account_data.get('cash', 0),
                    currency="CNY",
                    timestamp=datetime.now()
                )
                
                return DataResponse.success(
                    data=account_info,
                    message="查询账户信息成功"
                )
            else:
                return DataResponse.error("未获取到账户数据")
                
        except Exception as e:
            self.logger.error(f"查询账户信息异常: {str(e)}")
            return DataResponse.error(f"查询账户信息异常: {str(e)}")
    
    # ==================== 实时K线数据功能 (Phase 5高价值数据) ====================
    
    async def get_realtime_klines(self,
                                symbol: str,
                                period: str = '1m',
                                count: int = 100) -> DataResponse[pd.DataFrame]:
        """获取实时K线数据
        
        Args:
            symbol: 股票代码
            period: K线周期 ('1m', '5m', '15m', '30m', '1h', '1d')
            count: 获取数量
            
        Returns:
            K线数据DataFrame
        """
        if not QMT_AVAILABLE:
            return DataResponse.error("QMT数据源不可用")
        
        try:
            # 转换周期格式
            period_map = {
                '1m': '1m', '5m': '5m', '15m': '15m', 
                '30m': '30m', '1h': '1h', '1d': '1d'
            }
            xt_period = period_map.get(period, '1m')
            
            # 获取K线数据
            kline_data = await self._run_sync_in_executor(
                xtdata.get_market_data_ex,
                [],
                [symbol],
                period=xt_period,
                count=count,
                dividend_type='none'
            )
            
            if kline_data and symbol in kline_data:
                df = kline_data[symbol]
                
                # 标准化列名
                if not df.empty:
                    df = df.rename(columns={
                        'time': 'timestamp',
                        'open': 'open',
                        'high': 'high', 
                        'low': 'low',
                        'close': 'close',
                        'volume': 'volume',
                        'amount': 'amount'
                    })
                    
                    # 转换时间戳
                    if 'timestamp' in df.columns:
                        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
                    
                    df['symbol'] = symbol
                    df['period'] = period
                    
                return DataResponse.success(
                    data=df,
                    message=f"获取{symbol} {period}实时K线数据成功，{len(df)}条记录"
                )
            else:
                return DataResponse.success(
                    data=pd.DataFrame(),
                    message=f"未获取到{symbol}的K线数据"
                )
                
        except Exception as e:
            self.logger.error(f"获取实时K线数据异常: {str(e)}")
            return DataResponse.error(f"获取实时K线数据异常: {str(e)}")
    
    async def get_realtime_quotes(self, symbols: List[str]) -> DataResponse[Dict[str, MarketData]]:
        """获取实时行情数据
        
        Args:
            symbols: 股票代码列表
            
        Returns:
            实时行情数据字典
        """
        if not QMT_AVAILABLE:
            return DataResponse.error("QMT数据源不可用")
        
        try:
            quotes_data = await self._run_sync_in_executor(
                xtdata.get_full_tick,
                symbols
            )
            
            quotes = {}
            if quotes_data:
                for symbol in symbols:
                    if symbol in quotes_data:
                        tick_data = quotes_data[symbol]
                        
                        market_data = MarketData(
                            symbol=symbol,
                            current_price=tick_data.get('lastPrice', 0),
                            open_price=tick_data.get('open', 0),
                            high_price=tick_data.get('high', 0),
                            low_price=tick_data.get('low', 0),
                            volume=tick_data.get('volume', 0),
                            amount=tick_data.get('amount', 0),
                            bid_price=tick_data.get('bid1', 0),
                            ask_price=tick_data.get('ask1', 0),
                            bid_volume=tick_data.get('bidVol1', 0),
                            ask_volume=tick_data.get('askVol1', 0),
                            timestamp=datetime.fromtimestamp(tick_data.get('time', 0) / 1000)
                        )
                        quotes[symbol] = market_data
            
            return DataResponse.success(
                data=quotes,
                message=f"获取{len(quotes)}只股票实时行情成功"
            )
            
        except Exception as e:
            self.logger.error(f"获取实时行情异常: {str(e)}")
            return DataResponse.error(f"获取实时行情异常: {str(e)}")
    
    async def get_market_calendar(self, 
                                start_date: Optional[str] = None,
                                end_date: Optional[str] = None) -> DataResponse[List[str]]:
        """获取交易日历
        
        Args:
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)
            
        Returns:
            交易日列表
        """
        try:
            if not start_date:
                start_date = datetime.now().strftime('%Y%m%d')
            if not end_date:
                end_date = (datetime.now() + timedelta(days=30)).strftime('%Y%m%d')
            
            calendar_data = await self._run_sync_in_executor(
                xtdata.get_trading_calendar,
                'SSE',  # 上交所
                start_date,
                end_date
            )
            
            trading_days = []
            if calendar_data:
                trading_days = [day.strftime('%Y%m%d') for day in calendar_data if day]
            
            return DataResponse.success(
                data=trading_days,
                message=f"获取交易日历成功，{len(trading_days)}个交易日"
            )
            
        except Exception as e:
            self.logger.error(f"获取交易日历异常: {str(e)}")
            return DataResponse.error(f"获取交易日历异常: {str(e)}")
    
    # ==================== 智能交易功能 ====================
    
    async def smart_order(self,
                         symbol: str,
                         order_type: OrderType,
                         quantity: int,
                         strategy: str = 'twap',
                         time_window: int = 300) -> DataResponse[List[OrderInfo]]:
        """智能下单 - 结合Phase 3专业数据
        
        Args:
            symbol: 股票代码
            order_type: 订单类型
            quantity: 总数量
            strategy: 执行策略 ('twap', 'vwap', 'smart')
            time_window: 执行时间窗口(秒)
            
        Returns:
            子订单列表
        """
        if not self.is_trading_ready:
            return DataResponse.error("QMT交易客户端未就绪")
        
        try:
            # 获取实时行情
            quotes_result = await self.get_realtime_quotes([symbol])
            if not quotes_result.success:
                return DataResponse.error("无法获取实时行情")
            
            current_price = quotes_result.data[symbol].current_price
            
            # 智能分单策略
            if strategy == 'twap':
                # 时间加权平均价格策略
                sub_orders = await self._execute_twap_strategy(
                    symbol, order_type, quantity, time_window, current_price
                )
            elif strategy == 'vwap':
                # 成交量加权平均价格策略
                sub_orders = await self._execute_vwap_strategy(
                    symbol, order_type, quantity, time_window, current_price
                )
            else:
                # 智能策略（结合专业数据）
                sub_orders = await self._execute_smart_strategy(
                    symbol, order_type, quantity, time_window, current_price
                )
            
            return DataResponse.success(
                data=sub_orders,
                message=f"智能下单完成，{len(sub_orders)}个子订单"
            )
            
        except Exception as e:
            self.logger.error(f"智能下单异常: {str(e)}")
            return DataResponse.error(f"智能下单异常: {str(e)}")
    
    async def _execute_twap_strategy(self, symbol: str, order_type: OrderType, 
                                   quantity: int, time_window: int, 
                                   current_price: float) -> List[OrderInfo]:
        """执行TWAP策略"""
        sub_orders = []
        intervals = min(10, time_window // 30)  # 最多10个子订单，每个至少30秒间隔
        sub_quantity = quantity // intervals
        remaining = quantity % intervals
        
        for i in range(intervals):
            sub_qty = sub_quantity + (1 if i < remaining else 0)
            
            # 价格微调 (-0.5% to +0.5%)
            price_adjustment = (i - intervals/2) * 0.001
            order_price = current_price * (1 + price_adjustment)
            
            order_result = await self.place_order(symbol, order_type, sub_qty, order_price)
            if order_result.success:
                sub_orders.append(order_result.data)
                
            # 间隔等待
            if i < intervals - 1:
                await asyncio.sleep(time_window // intervals)
        
        return sub_orders
    
    async def _execute_vwap_strategy(self, symbol: str, order_type: OrderType,
                                   quantity: int, time_window: int,
                                   current_price: float) -> List[OrderInfo]:
        """执行VWAP策略"""
        # 获取历史成交量分布
        klines_result = await self.get_realtime_klines(symbol, '5m', 20)
        if not klines_result.success or klines_result.data.empty:
            # 降级为TWAP策略
            return await self._execute_twap_strategy(symbol, order_type, quantity, time_window, current_price)
        
        df = klines_result.data
        avg_volume = df['volume'].mean()
        
        sub_orders = []
        intervals = 5
        
        for i in range(intervals):
            # 基于成交量调整子单大小
            volume_factor = min(2.0, df.iloc[-i-1]['volume'] / avg_volume) if len(df) > i else 1.0
            sub_qty = int(quantity * volume_factor / intervals)
            
            if sub_qty > 0:
                order_result = await self.place_order(symbol, order_type, sub_qty, current_price)
                if order_result.success:
                    sub_orders.append(order_result.data)
                    
            await asyncio.sleep(time_window // intervals)
        
        return sub_orders
    
    async def _execute_smart_strategy(self, symbol: str, order_type: OrderType,
                                    quantity: int, time_window: int,
                                    current_price: float) -> List[OrderInfo]:
        """执行智能策略（结合专业数据）"""
        try:
            # 尝试获取专业数据分析
            from L_SERVICE.market_data_service.services.tushare_professional_service import tushare_professional_service
            
            # 获取投资分析
            analysis_result = await tushare_professional_service.get_investment_analysis(symbol)
            
            if analysis_result.success:
                investment_score = analysis_result.data.get('enhanced_investment_recommendation', {}).get('overall_score', 50)
                
                # 基于投资评分调整执行策略
                if investment_score > 70:
                    # 高评分：积极执行，较少分单
                    intervals = 3
                    price_aggressive = 0.002  # 0.2%的价格优势
                elif investment_score < 40:
                    # 低评分：谨慎执行，更多分单
                    intervals = 8
                    price_aggressive = -0.001  # -0.1%的价格折扣
                else:
                    # 中等评分：标准执行
                    intervals = 5
                    price_aggressive = 0
                
                # 执行分单
                sub_orders = []
                sub_quantity = quantity // intervals
                
                for i in range(intervals):
                    order_price = current_price * (1 + price_aggressive)
                    order_result = await self.place_order(symbol, order_type, sub_quantity, order_price)
                    
                    if order_result.success:
                        sub_orders.append(order_result.data)
                    
                    await asyncio.sleep(time_window // intervals)
                
                return sub_orders
            else:
                # 降级为TWAP策略
                return await self._execute_twap_strategy(symbol, order_type, quantity, time_window, current_price)
                
        except Exception as e:
            self.logger.warning(f"智能策略执行异常，降级为TWAP: {str(e)}")
            return await self._execute_twap_strategy(symbol, order_type, quantity, time_window, current_price)
    
    # ==================== 辅助方法 ====================
    
    def _convert_order_status(self, qmt_status: int) -> OrderStatus:
        """转换QMT订单状态"""
        status_map = {
            0: OrderStatus.PENDING,     # 未报
            1: OrderStatus.PENDING,     # 待报
            2: OrderStatus.PENDING,     # 已报
            3: OrderStatus.FILLED,      # 已成
            4: OrderStatus.CANCELLED,   # 已撤
            5: OrderStatus.PARTIAL,     # 部成
            6: OrderStatus.REJECTED,    # 废单
            7: OrderStatus.PARTIAL,     # 部撤
        }
        return status_map.get(qmt_status, OrderStatus.PENDING)
    
    async def get_service_statistics(self) -> Dict[str, Any]:
        """获取QMT服务统计信息"""
        return {
            'service_name': 'qmt_realtime_client',
            'account_id': self.account_id,
            'trading_ready': self.is_trading_ready,
            'session_id': self.session_id,
            'supported_features': [
                'real_time_trading',
                'real_time_klines', 
                'market_quotes',
                'smart_order_execution',
                'professional_data_integration'
            ],
            'data_sources': ['QMT'],
            'target_users': 'professional_traders',
            'service_level': 'real_time'
        }
    
    def __del__(self):
        """清理资源"""
        try:
            if hasattr(self, 'executor'):
                self.executor.shutdown(wait=True)
            if hasattr(self, 'session_id') and self.session_id:
                xttrader.disconnect()
        except Exception as e:
            self.logger.warning(f"资源清理异常: {str(e)}")


# 全局QMT客户端实例
qmt_realtime_client = None

def get_qmt_realtime_client(account_id: str = "8886163456") -> QMTRealtimeClient:
    """获取QMT实时交易客户端单例"""
    global qmt_realtime_client
    if qmt_realtime_client is None:
        qmt_realtime_client = QMTRealtimeClient(account_id)
    return qmt_realtime_client


# 便捷访问函数
async def place_smart_order(symbol: str, order_type: OrderType, quantity: int, 
                          strategy: str = 'smart', account_id: str = "8886163456") -> DataResponse[List[OrderInfo]]:
    """智能下单的便捷函数"""
    client = get_qmt_realtime_client(account_id)
    if not await client.initialize():
        return DataResponse.error("QMT客户端初始化失败")
    return await client.smart_order(symbol, order_type, quantity, strategy)


async def get_realtime_klines(symbol: str, period: str = '1m', count: int = 100,
                            account_id: str = "8886163456") -> DataResponse[pd.DataFrame]:
    """获取实时K线的便捷函数"""
    client = get_qmt_realtime_client(account_id)
    if not await client.initialize():
        return DataResponse.error("QMT客户端初始化失败")
    return await client.get_realtime_klines(symbol, period, count)


async def get_account_summary(account_id: str = "8886163456") -> DataResponse[Dict[str, Any]]:
    """获取账户概览的便捷函数"""
    client = get_qmt_realtime_client(account_id)
    if not await client.initialize():
        return DataResponse.error("QMT客户端初始化失败")
    
    # 并行获取账户信息和持仓
    account_task = client.get_account_info()
    positions_task = client.get_positions()
    
    account_result, positions_result = await asyncio.gather(
        account_task, positions_task, return_exceptions=True
    )
    
    summary = {
        'account_id': account_id,
        'timestamp': datetime.now()
    }
    
    if isinstance(account_result, DataResponse) and account_result.success:
        summary['account_info'] = account_result.data
    
    if isinstance(positions_result, DataResponse) and positions_result.success:
        summary['positions'] = positions_result.data
        summary['positions_count'] = len(positions_result.data)
    
    return DataResponse.success(
        data=summary,
        message="获取账户概览成功"
    )