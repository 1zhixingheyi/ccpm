"""
File Version: v1.0  
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: QMT数据客户端实现
Dependencies: xtquant、pandas、asyncio、base_adapter
Status: Development

Description:
    QMT数据源客户端实现，提供券商级实时数据获取能力。
    支持高频实时行情、历史数据、Level2深度数据，
    与券商交易系统深度集成。

Change History:
- v1.0 (2025-08-28): 初始版本，实现QMT客户端核心功能
"""

import asyncio
import logging
import time
from datetime import datetime, date, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union, AsyncIterator
import pandas as pd
from collections import defaultdict
import threading

try:
    from xtquant import xtdata
    QMT_AVAILABLE = True
except ImportError:
    QMT_AVAILABLE = False
    xtdata = None

from L_ADAPTER.base.services.base_adapter import BaseAdapter
from L_ADAPTER.base.interfaces.data_source_interface import IDataSourceAdapter
from L_ADAPTER.base.models.data_schemas import (
    StandardStockData,
    StandardKlineData,
    StandardTick,
    DataSource
)
from L_ADAPTER.base.models.response_models import DataResponse, HealthResponse
from L_ADAPTER.base.models.adapter_models import (
    AdapterConfig,
    HealthStatus,
    HealthLevel
)
from L_ADAPTER.base.exceptions.adapter_exceptions import (
    AdapterError,
    ConnectionError,
    ServiceUnavailableError
)

logger = logging.getLogger(__name__)


class QMTDataClient(BaseAdapter, IDataSourceAdapter):
    """QMT数据源客户端
    
    提供QMT券商级数据的标准化访问能力：
    - 高频实时行情数据
    - Level2深度行情数据  
    - 历史K线和逐笔数据
    - 与券商交易系统集成
    
    特点：
    - 券商级数据质量和时效性
    - 支持高频数据获取(毫秒级)
    - 提供Level2深度数据
    - 需要券商账户和QMT客户端
    """
    
    def __init__(self, config: AdapterConfig):
        """初始化QMT客户端
        
        Args:
            config: 适配器配置
        """
        super().__init__(config)
        
        # QMT连接配置
        self.session_id = config.custom_params.get('session_id', 0)
        self.data_dir = config.custom_params.get('data_dir', '')
        self.account_id = config.custom_params.get('account_id', '')
        
        # 连接状态
        self._is_connected = False
        self._connection_time: Optional[datetime] = None
        
        # 订阅管理
        self._subscriptions: Dict[str, bool] = {}
        self._subscription_lock = threading.Lock()
        
        # 实时数据缓存
        self._realtime_cache: Dict[str, Dict[str, Any]] = defaultdict(dict)
        self._cache_lock = threading.Lock()
        
        # 支持的数据类型
        self._supported_data_types = [
            'realtime',        # 实时行情
            'kline',          # K线数据
            'tick',           # 逐笔数据
            'level2',         # Level2深度
            'index',          # 指数数据
            'sector'          # 板块数据
        ]
        
        self.logger.info("QMT适配器初始化完成")
    
    # ============ 生命周期管理 ============
    
    async def _do_initialize(self) -> None:
        """QMT适配器初始化"""
        if not QMT_AVAILABLE:
            raise AdapterError("xtquant库未安装，请安装QMT客户端")
        
        try:
            # 连接QMT
            connect_result = await self._run_sync_in_executor(
                xtdata.connect,
                self.data_dir,
                self.session_id
            )
            
            if connect_result != 0:
                raise ConnectionError(
                    endpoint="QMT数据服务",
                    adapter_name=self.config.name,
                    details=f"连接失败，错误代码: {connect_result}"
                )
            
            self._is_connected = True
            self._connection_time = datetime.now()
            
            # 测试数据获取
            test_symbols = ['000001.SZ']
            test_data = await self._run_sync_in_executor(
                xtdata.get_market_data,
                test_symbols,
                period='1d',
                count=1
            )
            
            if not test_data:
                raise ServiceUnavailableError("QMT数据服务")
            
            self.logger.info("QMT连接建立成功")
            
        except Exception as e:
            self._is_connected = False
            raise AdapterError(f"QMT初始化失败: {e}") from e
    
    async def _do_shutdown(self) -> None:
        """QMT适配器关闭"""
        try:
            if self._is_connected:
                # 取消所有订阅
                await self._unsubscribe_all()
                
                # 断开连接
                await self._run_sync_in_executor(xtdata.disconnect)
                
                self._is_connected = False
                self.logger.info("QMT连接已断开")
                
        except Exception as e:
            self.logger.error(f"QMT关闭失败: {e}")
    
    async def _do_health_check(self) -> Dict[str, Any]:
        """QMT健康检查"""
        try:
            if not self._is_connected:
                return {
                    'is_healthy': False,
                    'level': HealthLevel.CRITICAL,
                    'message': 'QMT未连接',
                    'details': {'connected': False}
                }
            
            # 测试数据获取
            start_time = time.time()
            test_data = await self._run_sync_in_executor(
                xtdata.get_market_data,
                ['000001.SZ'],
                period='1d',
                count=1
            )
            response_time = (time.time() - start_time) * 1000
            
            if test_data:
                return {
                    'is_healthy': True,
                    'level': HealthLevel.HEALTHY,
                    'message': 'QMT数据服务正常',
                    'details': {
                        'connected': True,
                        'response_time': response_time,
                        'connection_time': self._connection_time.isoformat() if self._connection_time else None,
                        'active_subscriptions': len(self._subscriptions)
                    }
                }
            else:
                return {
                    'is_healthy': False,
                    'level': HealthLevel.WARNING,
                    'message': 'QMT数据获取异常',
                    'details': {
                        'connected': True,
                        'response_time': response_time,
                        'data_available': False
                    }
                }
            
        except Exception as e:
            return {
                'is_healthy': False,
                'level': HealthLevel.CRITICAL,
                'message': f'QMT健康检查失败: {e}',
                'details': {'error': str(e)}
            }
    
    # ============ 数据获取接口实现 ============
    
    async def get_stock_kline(self, 
                            symbol: str,
                            period: str = "1d",
                            start_date: Optional[date] = None,
                            end_date: Optional[date] = None,
                            adjust: str = "qfq") -> DataResponse[StandardKlineData]:
        """获取K线数据"""
        self._check_initialized()
        
        try:
            self.logger.info(f"获取QMT K线数据: {symbol}, 周期={period}")
            
            # QMT周期映射
            period_map = {
                '1min': '1m',
                '5min': '5m', 
                '15min': '15m',
                '30min': '30m',
                '1h': '1h',
                '1d': '1d',
                '1w': '1w',
                '1M': '1M'
            }
            
            qmt_period = period_map.get(period)
            if not qmt_period:
                raise UnsupportedOperationError(f"QMT不支持周期: {period}")
            
            # 计算数据条数 (如果有日期范围)
            if start_date and end_date:
                days = (end_date - start_date).days
                count = min(days * 240 if 'm' in qmt_period else days, 10000)  # 限制最大条数
            else:
                count = 1000  # 默认1000条
            
            # 获取K线数据
            kline_data = await self._run_sync_in_executor(
                xtdata.get_market_data,
                [symbol],
                period=qmt_period,
                count=count,
                dividend_type=adjust
            )
            
            if not kline_data or symbol not in kline_data:
                return DataResponse[StandardKlineData](
                    status="success",
                    success=True,
                    data=[],
                    count=0,
                    request_id=f"qmt_kline_{symbol}_{datetime.now().isoformat()}",
                    adapter_name=self.config.name,
                    timestamp=datetime.now(),
                    processing_time=0.0
                )
            
            # 转换数据格式
            symbol_data = kline_data[symbol]
            converted_data = []
            
            for i in range(len(symbol_data['time'])):
                try:
                    kline = StandardKlineData(
                        source=DataSource.QMT,
                        timestamp=datetime.fromtimestamp(symbol_data['time'][i]),
                        symbol=symbol,
                        period=period,
                        open=Decimal(str(symbol_data['open'][i])),
                        high=Decimal(str(symbol_data['high'][i])),
                        low=Decimal(str(symbol_data['low'][i])),
                        close=Decimal(str(symbol_data['close'][i])),
                        volume=int(symbol_data['volume'][i]),
                        amount=Decimal(str(symbol_data['amount'][i])) if 'amount' in symbol_data else None
                    )
                    converted_data.append(kline)
                except Exception as e:
                    self.logger.warning(f"跳过无效K线数据点 {i}: {e}")
                    continue
            
            return DataResponse[StandardKlineData](
                status="success",
                success=True,
                data=converted_data,
                count=len(converted_data),
                request_id=f"qmt_kline_{symbol}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_error(e, "get_stock_kline", {"symbol": symbol})
            raise
    
    async def get_realtime_data(self, symbols: List[str]) -> DataResponse[StandardStockData]:
        """获取实时行情数据"""
        self._check_initialized()
        
        try:
            self.logger.info(f"获取QMT实时数据: {len(symbols)}只股票")
            
            # 获取实时tick数据
            tick_data = await self._run_sync_in_executor(
                xtdata.get_full_tick,
                symbols
            )
            
            converted_data = []
            for symbol in symbols:
                if symbol in tick_data:
                    symbol_tick = tick_data[symbol]
                    
                    try:
                        stock_data = StandardStockData(
                            source=DataSource.QMT,
                            timestamp=datetime.fromtimestamp(symbol_tick['time']),
                            symbol=symbol,
                            name='',  # QMT tick数据不包含名称
                            market_type='stock',
                            open=Decimal(str(symbol_tick.get('open', 0))),
                            high=Decimal(str(symbol_tick.get('high', 0))),
                            low=Decimal(str(symbol_tick.get('low', 0))),
                            close=Decimal(str(symbol_tick.get('lastPrice', 0))),
                            volume=int(symbol_tick.get('volume', 0)),
                            amount=Decimal(str(symbol_tick.get('amount', 0))),
                            pre_close=Decimal(str(symbol_tick.get('preClose', 0))) if symbol_tick.get('preClose') else None
                        )
                        converted_data.append(stock_data)
                    except Exception as e:
                        self.logger.warning(f"跳过无效实时数据: {symbol}, 错误: {e}")
                        continue
            
            return DataResponse[StandardStockData](
                status="success",
                success=True,
                data=converted_data,
                count=len(converted_data),
                request_id=f"qmt_realtime_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_error(e, "get_realtime_data", {"symbols": symbols})
            raise
    
    # ============ 实时数据订阅 ============
    
    async def subscribe_realtime_data(self, symbols: List[str]) -> AsyncIterator[StandardStockData]:
        """订阅实时数据流"""
        self._check_initialized()
        
        try:
            # 订阅实时数据
            with self._subscription_lock:
                for symbol in symbols:
                    if symbol not in self._subscriptions:
                        await self._run_sync_in_executor(
                            xtdata.subscribe_quote,
                            [symbol],
                            callback=self._on_quote_callback
                        )
                        self._subscriptions[symbol] = True
                        self.logger.info(f"订阅实时数据: {symbol}")
            
            # 持续推送数据
            while True:
                # 从缓存中获取最新数据
                with self._cache_lock:
                    for symbol in symbols:
                        if symbol in self._realtime_cache:
                            cache_data = self._realtime_cache[symbol]
                            
                            if cache_data.get('updated', False):
                                try:
                                    stock_data = StandardStockData(
                                        source=DataSource.QMT,
                                        timestamp=datetime.fromtimestamp(cache_data['time']),
                                        symbol=symbol,
                                        name='',
                                        market_type='stock',
                                        open=Decimal(str(cache_data.get('open', 0))),
                                        high=Decimal(str(cache_data.get('high', 0))),
                                        low=Decimal(str(cache_data.get('low', 0))),
                                        close=Decimal(str(cache_data.get('lastPrice', 0))),
                                        volume=int(cache_data.get('volume', 0)),
                                        amount=Decimal(str(cache_data.get('amount', 0)))
                                    )
                                    
                                    # 重置更新标记
                                    cache_data['updated'] = False
                                    
                                    yield stock_data
                                    
                                except Exception as e:
                                    self.logger.error(f"实时数据转换失败: {symbol}, {e}")
                
                # 短暂等待，避免CPU占用过高
                await asyncio.sleep(0.1)
                
        except Exception as e:
            await self._handle_error(e, "subscribe_realtime_data", {"symbols": symbols})
            raise
    
    async def unsubscribe_realtime_data(self, symbols: List[str]) -> bool:
        """取消订阅实时数据"""
        try:
            with self._subscription_lock:
                for symbol in symbols:
                    if symbol in self._subscriptions:
                        await self._run_sync_in_executor(
                            xtdata.unsubscribe_quote,
                            [symbol]
                        )
                        del self._subscriptions[symbol]
                        self.logger.info(f"取消订阅: {symbol}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"取消订阅失败: {e}")
            return False
    
    def _on_quote_callback(self, data: Dict[str, Any]) -> None:
        """实时行情回调函数"""
        try:
            symbol = data.get('symbol', '')
            if symbol:
                with self._cache_lock:
                    self._realtime_cache[symbol] = {
                        **data,
                        'updated': True,
                        'received_at': time.time()
                    }
        except Exception as e:
            self.logger.error(f"处理实时行情回调失败: {e}")
    
    async def _unsubscribe_all(self) -> None:
        """取消所有订阅"""
        if self._subscriptions:
            symbols = list(self._subscriptions.keys())
            await self.unsubscribe_realtime_data(symbols)
    
    # ============ 接口能力查询 ============
    
    async def get_supported_markets(self) -> List[str]:
        """获取支持的市场列表"""
        return ['SH', 'SZ', 'BJ']  # 沪深北交所
    
    async def get_supported_data_types(self) -> List[str]:
        """获取支持的数据类型"""
        return self._supported_data_types.copy()
    
    # ============ QMT特有功能 ============
    
    async def get_tick_data(self, symbol: str, date: date) -> DataResponse[StandardTick]:
        """获取逐笔数据"""
        self._check_initialized()
        
        try:
            # 获取逐笔数据
            date_str = date.strftime('%Y%m%d')
            tick_data = await self._run_sync_in_executor(
                xtdata.get_full_tick,
                [symbol],
                start_time=date_str + '093000000',
                end_time=date_str + '150000000'
            )
            
            if not tick_data or symbol not in tick_data:
                return DataResponse[StandardTick](
                    status="success",
                    success=True,
                    data=[],
                    count=0,
                    request_id=f"qmt_tick_{symbol}_{date_str}",
                    adapter_name=self.config.name,
                    timestamp=datetime.now(),
                    processing_time=0.0
                )
            
            # 转换数据格式
            symbol_ticks = tick_data[symbol]
            tick_list = []
            
            for i in range(len(symbol_ticks['time'])):
                try:
                    tick = StandardTick(
                        source=DataSource.QMT,
                        timestamp=datetime.fromtimestamp(symbol_ticks['time'][i]),
                        symbol=symbol,
                        price=Decimal(str(symbol_ticks['lastPrice'][i])),
                        volume=int(symbol_ticks['volume'][i]),
                        amount=Decimal(str(symbol_ticks['amount'][i])),
                        bid_price=Decimal(str(symbol_ticks.get('bidPrice1', [0])[i])) if 'bidPrice1' in symbol_ticks else None,
                        ask_price=Decimal(str(symbol_ticks.get('askPrice1', [0])[i])) if 'askPrice1' in symbol_ticks else None,
                        seq_num=i
                    )
                    tick_list.append(tick)
                except Exception as e:
                    self.logger.warning(f"跳过无效tick数据: {i}, 错误: {e}")
                    continue
            
            return DataResponse[StandardTick](
                status="success",
                success=True,
                data=tick_list,
                count=len(tick_list),
                request_id=f"qmt_tick_{symbol}_{date_str}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_error(e, "get_tick_data", {"symbol": symbol, "date": date})
            raise
    
    async def get_level2_data(self, symbol: str) -> Dict[str, Any]:
        """获取Level2深度数据"""
        self._check_initialized()
        
        try:
            # 获取Level2数据 
            level2_data = await self._run_sync_in_executor(
                xtdata.get_full_tick,
                [symbol]
            )
            
            if not level2_data or symbol not in level2_data:
                return {}
            
            symbol_l2 = level2_data[symbol]
            
            # 构建深度数据
            depth_data = {
                'symbol': symbol,
                'timestamp': datetime.fromtimestamp(symbol_l2.get('time', time.time())),
                'bids': [],
                'asks': []
            }
            
            # 买盘深度
            for i in range(1, 6):  # 5档买盘
                bid_price_key = f'bidPrice{i}'
                bid_vol_key = f'bidVol{i}'
                
                if bid_price_key in symbol_l2 and bid_vol_key in symbol_l2:
                    depth_data['bids'].append({
                        'price': float(symbol_l2[bid_price_key]),
                        'volume': int(symbol_l2[bid_vol_key])
                    })
            
            # 卖盘深度
            for i in range(1, 6):  # 5档卖盘
                ask_price_key = f'askPrice{i}'
                ask_vol_key = f'askVol{i}'
                
                if ask_price_key in symbol_l2 and ask_vol_key in symbol_l2:
                    depth_data['asks'].append({
                        'price': float(symbol_l2[ask_price_key]),
                        'volume': int(symbol_l2[ask_vol_key])
                    })
            
            return depth_data
            
        except Exception as e:
            await self._handle_error(e, "get_level2_data", {"symbol": symbol})
            raise
    
    # ============ 连接管理 ============
    
    @property
    def is_connected(self) -> bool:
        """检查是否已连接"""
        return self._is_connected
    
    async def reconnect(self) -> bool:
        """重新连接QMT"""
        try:
            if self._is_connected:
                await self._do_shutdown()
            
            await self._do_initialize()
            return self._is_connected
            
        except Exception as e:
            self.logger.error(f"QMT重连失败: {e}")
            return False
    
    async def _verify_data_connection(self) -> bool:
        """验证数据连接状态"""
        try:
            # 测试获取简单数据验证连接
            test_data = await self._run_sync_in_executor(
                xtdata.get_market_data,
                ['000001.SZ'],
                period='1d',
                count=1
            )
            
            return test_data is not None and '000001.SZ' in test_data
            
        except Exception as e:
            logger.error(f"Data connection verification failed: {e}")
            return False
    
    async def start_connection_monitoring(self):
        """启动连接监控"""
        if not hasattr(self, '_monitor_task') or self._monitor_task is None or self._monitor_task.done():
            self._monitor_task = asyncio.create_task(self._connection_monitor_loop())
            logger.info("QMT data connection monitoring started")
    
    async def stop_connection_monitoring(self):
        """停止连接监控"""
        if hasattr(self, '_monitor_task') and self._monitor_task and not self._monitor_task.done():
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
            self._monitor_task = None
            logger.info("QMT data connection monitoring stopped")
    
    async def _connection_monitor_loop(self):
        """连接监控循环"""
        monitor_interval = 60.0  # 1分钟检查一次
        
        while True:
            try:
                await asyncio.sleep(monitor_interval)
                
                if not await self._verify_data_connection():
                    logger.warning("QMT data connection health check failed, attempting reconnection")
                    
                    # 尝试重连
                    if await self.reconnect():
                        logger.info("QMT data connection restored")
                    else:
                        logger.error("QMT data connection restoration failed")
                        
            except asyncio.CancelledError:
                logger.info("Connection monitoring cancelled")
                break
            except Exception as e:
                logger.error(f"Connection monitoring error: {e}")
                await asyncio.sleep(30)  # 错误后等待30秒