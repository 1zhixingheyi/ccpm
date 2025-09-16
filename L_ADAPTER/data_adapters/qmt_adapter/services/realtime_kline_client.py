"""
File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: 多专家决策系统 - QMT实时数据专家
Purpose: QMT实时K线数据客户端
Dependencies: xtquant、pandas、asyncio、base_adapter
Status: Implementation

Description:
    QMT实时K线数据专用客户端，专注于高频K线数据获取，
    支持1分钟、5分钟K线实时流式处理，优化券商级数据获取性能。

Change History:
- v1.0 (2025-08-31): 初始版本，专用实时K线数据客户端
"""

import asyncio
import logging
import time
from datetime import datetime, date, timedelta
from typing import Any, Dict, List, Optional, Union, AsyncIterator
from decimal import Decimal
import pandas as pd
from collections import defaultdict, deque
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
    StandardKlineData,
    DataSource
)
from L_ADAPTER.base.models.response_models import DataResponse
from L_ADAPTER.base.models.adapter_models import AdapterConfig
from L_ADAPTER.base.exceptions.adapter_exceptions import (
    AdapterError,
    ConnectionError,
    UnsupportedOperationError
)

logger = logging.getLogger(__name__)


class QMTRealtimeKlineClient(BaseAdapter):
    """QMT实时K线数据专用客户端
    
    专注于高频K线数据获取和实时流式处理：
    - 1分钟、5分钟K线实时订阅
    - 券商级数据质量(<10秒延迟)
    - 智能缓存和数据聚合
    - 高性能异步处理
    
    优势特点：
    - 实时性: <10秒延迟 vs AKShare 2-3分钟
    - 数据质量: 券商级OHLCV数据
    - 高频支持: 支持毫秒级数据更新
    - 智能聚合: 自动聚合低频到高频周期
    """
    
    def __init__(self, config: AdapterConfig):
        """初始化QMT实时K线客户端
        
        Args:
            config: 适配器配置，包含QMT连接参数
        """
        super().__init__(config)
        
        # QMT连接配置
        self.session_id = config.custom_params.get('session_id', 0)
        self.data_dir = config.custom_params.get('data_dir', '')
        self.account_id = config.custom_params.get('account_id', '')
        
        # 连接状态
        self._is_connected = False
        self._connection_time: Optional[datetime] = None
        
        # 实时K线订阅管理
        self._kline_subscriptions: Dict[str, Dict[str, bool]] = defaultdict(dict)
        self._subscription_lock = threading.Lock()
        
        # 实时K线数据缓存 (按周期分组)
        self._kline_cache: Dict[str, Dict[str, deque]] = {
            '1min': defaultdict(lambda: deque(maxlen=1440)),  # 1天1分钟数据
            '5min': defaultdict(lambda: deque(maxlen=288)),   # 1天5分钟数据
            '15min': defaultdict(lambda: deque(maxlen=96)),   # 1天15分钟数据
            '30min': defaultdict(lambda: deque(maxlen=48)),   # 1天30分钟数据
            '1h': defaultdict(lambda: deque(maxlen=24))       # 1天1小时数据
        }
        self._cache_lock = threading.Lock()
        
        # K线聚合器 (从1分钟聚合到其他周期)
        self._aggregators: Dict[str, 'KlineAggregator'] = {}
        
        # 支持的实时K线周期
        self._realtime_periods = ['1min', '5min', '15min', '30min', '1h']
        
        # 性能统计
        self._performance_stats = {
            'total_updates': 0,
            'avg_latency': 0.0,
            'max_latency': 0.0,
            'last_update_time': None
        }
        
        self.logger.info("QMT实时K线客户端初始化完成")
    
    # ============ 生命周期管理 ============
    
    async def _do_initialize(self) -> None:
        """QMT实时K线客户端初始化"""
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
                    endpoint="QMT实时数据服务",
                    adapter_name=self.config.name,
                    details=f"连接失败，错误代码: {connect_result}"
                )
            
            self._is_connected = True
            self._connection_time = datetime.now()
            
            # 初始化K线聚合器
            self._init_aggregators()
            
            # 测试实时数据获取
            test_result = await self._test_realtime_capability()
            if not test_result:
                raise AdapterError("QMT实时数据功能不可用")
            
            self.logger.info("QMT实时K线客户端连接成功")
            
        except Exception as e:
            self._is_connected = False
            raise AdapterError(f"QMT实时K线客户端初始化失败: {e}") from e
    
    def _init_aggregators(self) -> None:
        """初始化K线聚合器"""
        for period in ['5min', '15min', '30min', '1h']:
            self._aggregators[period] = KlineAggregator(
                source_period='1min',
                target_period=period,
                callback=self._on_aggregated_kline
            )
    
    async def _test_realtime_capability(self) -> bool:
        """测试实时数据获取能力"""
        try:
            test_data = await self._run_sync_in_executor(
                xtdata.get_market_data,
                ['000001.SZ'],
                period='1m',
                count=1
            )
            return test_data is not None and '000001.SZ' in test_data
        except Exception as e:
            self.logger.error(f"实时数据测试失败: {e}")
            return False
    
    # ============ 实时K线数据接口 ============
    
    async def get_realtime_kline(self,
                               symbol: str, 
                               period: str = "1min",
                               count: int = 100) -> DataResponse[StandardKlineData]:
        """获取实时K线数据
        
        Args:
            symbol: 股票代码
            period: K线周期 (1min, 5min, 15min, 30min, 1h)
            count: 获取数量
            
        Returns:
            DataResponse[StandardKlineData]: 实时K线数据
        """
        self._check_initialized()
        
        if period not in self._realtime_periods:
            raise UnsupportedOperationError(f"不支持的实时K线周期: {period}")
        
        try:
            start_time = time.time()
            self.logger.info(f"获取QMT实时K线: {symbol}, 周期={period}, 数量={count}")
            
            # QMT周期映射
            qmt_period = self._get_qmt_period(period)
            
            # 获取实时K线数据
            kline_data = await self._run_sync_in_executor(
                xtdata.get_market_data,
                [symbol],
                period=qmt_period,
                count=count,
                dividend_type='none'  # 实时数据不复权
            )
            
            if not kline_data or symbol not in kline_data:
                return DataResponse[StandardKlineData](
                    status="success",
                    success=True,
                    data=[],
                    count=0,
                    request_id=f"qmt_realtime_kline_{symbol}_{period}_{datetime.now().isoformat()}",
                    adapter_name=self.config.name,
                    timestamp=datetime.now(),
                    processing_time=(time.time() - start_time) * 1000
                )
            
            # 转换数据格式
            converted_data = self._convert_kline_data(kline_data[symbol], symbol, period)
            
            # 更新性能统计
            processing_time = (time.time() - start_time) * 1000
            self._update_performance_stats(processing_time)
            
            return DataResponse[StandardKlineData](
                status="success",
                success=True,
                data=converted_data,
                count=len(converted_data),
                request_id=f"qmt_realtime_kline_{symbol}_{period}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=processing_time
            )
            
        except Exception as e:
            await self._handle_error(e, "get_realtime_kline", 
                                   {"symbol": symbol, "period": period})
            raise
    
    async def subscribe_realtime_kline(self,
                                     symbols: List[str],
                                     period: str = "1min") -> AsyncIterator[StandardKlineData]:
        """订阅实时K线数据流
        
        Args:
            symbols: 股票代码列表
            period: K线周期
            
        Yields:
            StandardKlineData: 实时K线数据
        """
        self._check_initialized()
        
        if period not in self._realtime_periods:
            raise UnsupportedOperationError(f"不支持的实时K线周期: {period}")
        
        try:
            # 订阅实时数据
            await self._subscribe_symbols(symbols, period)
            
            # 实时数据流推送
            async for kline_data in self._stream_realtime_kline(symbols, period):
                yield kline_data
                
        except Exception as e:
            await self._handle_error(e, "subscribe_realtime_kline", 
                                   {"symbols": symbols, "period": period})
            raise
    
    async def _subscribe_symbols(self, symbols: List[str], period: str) -> None:
        """订阅股票实时数据"""
        with self._subscription_lock:
            for symbol in symbols:
                if not self._kline_subscriptions[period].get(symbol, False):
                    # 注册实时数据回调
                    await self._run_sync_in_executor(
                        xtdata.subscribe_quote,
                        [symbol],
                        callback=lambda data: self._on_realtime_kline_callback(data, period)
                    )
                    
                    self._kline_subscriptions[period][symbol] = True
                    self.logger.info(f"订阅实时K线: {symbol}, 周期={period}")
    
    async def _stream_realtime_kline(self, 
                                   symbols: List[str], 
                                   period: str) -> AsyncIterator[StandardKlineData]:
        """实时K线数据流处理"""
        last_push_time = defaultdict(lambda: datetime.min)
        
        while True:
            try:
                current_time = datetime.now()
                
                with self._cache_lock:
                    for symbol in symbols:
                        if symbol in self._kline_cache[period]:
                            cache_deque = self._kline_cache[period][symbol]
                            
                            # 检查是否有新数据
                            if cache_deque and cache_deque[-1].timestamp > last_push_time[symbol]:
                                latest_kline = cache_deque[-1]
                                last_push_time[symbol] = latest_kline.timestamp
                                yield latest_kline
                
                # 控制推送频率，避免CPU占用过高
                await asyncio.sleep(0.5 if period == '1min' else 2.0)
                
            except Exception as e:
                self.logger.error(f"实时K线流处理错误: {e}")
                await asyncio.sleep(1.0)
    
    def _on_realtime_kline_callback(self, data: Dict[str, Any], period: str) -> None:
        """实时K线数据回调处理"""
        try:
            symbol = data.get('symbol', '')
            if not symbol:
                return
            
            # 转换为标准K线数据
            kline_data = StandardKlineData(
                source=DataSource.QMT,
                timestamp=datetime.fromtimestamp(data.get('time', time.time())),
                symbol=symbol,
                period=period,
                open=Decimal(str(data.get('open', 0))),
                high=Decimal(str(data.get('high', 0))),
                low=Decimal(str(data.get('low', 0))),
                close=Decimal(str(data.get('lastPrice', 0))),
                volume=int(data.get('volume', 0)),
                amount=Decimal(str(data.get('amount', 0)))
            )
            
            # 更新缓存
            with self._cache_lock:
                self._kline_cache[period][symbol].append(kline_data)
            
            # 如果是1分钟数据，触发聚合器
            if period == '1min':
                for target_period in ['5min', '15min', '30min', '1h']:
                    if target_period in self._aggregators:
                        self._aggregators[target_period].add_minute_data(kline_data)
            
        except Exception as e:
            self.logger.error(f"实时K线回调处理失败: {e}")
    
    def _on_aggregated_kline(self, kline_data: StandardKlineData, period: str) -> None:
        """聚合K线数据回调"""
        try:
            with self._cache_lock:
                self._kline_cache[period][kline_data.symbol].append(kline_data)
            
            self.logger.debug(f"K线聚合完成: {kline_data.symbol}, 周期={period}")
            
        except Exception as e:
            self.logger.error(f"聚合K线处理失败: {e}")
    
    # ============ 历史K线数据接口 ============
    
    async def get_historical_kline(self,
                                 symbol: str,
                                 period: str = "1min",
                                 start_date: Optional[date] = None,
                                 end_date: Optional[date] = None,
                                 count: Optional[int] = None) -> DataResponse[StandardKlineData]:
        """获取历史K线数据
        
        Args:
            symbol: 股票代码
            period: K线周期
            start_date: 开始日期
            end_date: 结束日期
            count: 数据条数 (优先级高于日期范围)
            
        Returns:
            DataResponse[StandardKlineData]: 历史K线数据
        """
        self._check_initialized()
        
        try:
            start_time = time.time()
            self.logger.info(f"获取QMT历史K线: {symbol}, 周期={period}")
            
            # QMT周期映射
            qmt_period = self._get_qmt_period(period)
            
            # 构建请求参数
            request_params = {
                'stock_list': [symbol],
                'period': qmt_period,
                'dividend_type': 'front'  # 前复权
            }
            
            # 优先使用count参数
            if count:
                request_params['count'] = min(count, 10000)  # 限制最大条数
            elif start_date and end_date:
                request_params['start_time'] = start_date.strftime('%Y%m%d')
                request_params['end_time'] = end_date.strftime('%Y%m%d')
            else:
                request_params['count'] = 1000  # 默认1000条
            
            # 获取历史K线数据
            kline_data = await self._run_sync_in_executor(
                xtdata.get_market_data_ex,
                **request_params
            )
            
            if not kline_data or symbol not in kline_data:
                return DataResponse[StandardKlineData](
                    status="success",
                    success=True,
                    data=[],
                    count=0,
                    request_id=f"qmt_historical_kline_{symbol}_{period}_{datetime.now().isoformat()}",
                    adapter_name=self.config.name,
                    timestamp=datetime.now(),
                    processing_time=(time.time() - start_time) * 1000
                )
            
            # 转换数据格式
            converted_data = self._convert_kline_data(kline_data[symbol], symbol, period)
            
            processing_time = (time.time() - start_time) * 1000
            
            return DataResponse[StandardKlineData](
                status="success",
                success=True,
                data=converted_data,
                count=len(converted_data),
                request_id=f"qmt_historical_kline_{symbol}_{period}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=processing_time
            )
            
        except Exception as e:
            await self._handle_error(e, "get_historical_kline", 
                                   {"symbol": symbol, "period": period})
            raise
    
    # ============ 批量K线数据处理 ============
    
    async def get_batch_realtime_kline(self,
                                     symbols: List[str],
                                     period: str = "1min",
                                     count: int = 100) -> DataResponse[Dict[str, List[StandardKlineData]]]:
        """批量获取实时K线数据
        
        Args:
            symbols: 股票代码列表
            period: K线周期
            count: 每只股票获取数量
            
        Returns:
            DataResponse: 批量K线数据，按股票代码分组
        """
        self._check_initialized()
        
        try:
            start_time = time.time()
            self.logger.info(f"批量获取QMT实时K线: {len(symbols)}只股票, 周期={period}")
            
            # QMT支持批量获取
            qmt_period = self._get_qmt_period(period)
            
            # 批量获取K线数据
            batch_data = await self._run_sync_in_executor(
                xtdata.get_market_data,
                symbols,
                period=qmt_period,
                count=count,
                dividend_type='none'
            )
            
            result_data = {}
            
            for symbol in symbols:
                if symbol in batch_data:
                    converted_data = self._convert_kline_data(
                        batch_data[symbol], symbol, period
                    )
                    result_data[symbol] = converted_data
                else:
                    result_data[symbol] = []
                    self.logger.warning(f"未获取到股票数据: {symbol}")
            
            processing_time = (time.time() - start_time) * 1000
            
            return DataResponse[Dict[str, List[StandardKlineData]]](
                status="success",
                success=True,
                data=result_data,
                count=sum(len(data) for data in result_data.values()),
                request_id=f"qmt_batch_kline_{len(symbols)}stocks_{period}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=processing_time
            )
            
        except Exception as e:
            await self._handle_error(e, "get_batch_realtime_kline", 
                                   {"symbols": symbols, "period": period})
            raise
    
    # ============ 工具方法 ============
    
    def _get_qmt_period(self, period: str) -> str:
        """转换为QMT周期格式"""
        period_map = {
            '1min': '1m',
            '5min': '5m',
            '15min': '15m',
            '30min': '30m',
            '1h': '1h',
            '1d': '1d'
        }
        return period_map.get(period, '1m')
    
    def _convert_kline_data(self, 
                           raw_data: Dict[str, List], 
                           symbol: str, 
                           period: str) -> List[StandardKlineData]:
        """转换QMT K线数据为标准格式"""
        converted_data = []
        
        try:
            data_length = len(raw_data.get('time', []))
            
            for i in range(data_length):
                try:
                    kline = StandardKlineData(
                        source=DataSource.QMT,
                        timestamp=datetime.fromtimestamp(raw_data['time'][i]),
                        symbol=symbol,
                        period=period,
                        open=Decimal(str(raw_data['open'][i])),
                        high=Decimal(str(raw_data['high'][i])),
                        low=Decimal(str(raw_data['low'][i])),
                        close=Decimal(str(raw_data['close'][i])),
                        volume=int(raw_data['volume'][i]),
                        amount=Decimal(str(raw_data.get('amount', [0] * data_length)[i]))
                    )
                    converted_data.append(kline)
                    
                except Exception as e:
                    self.logger.warning(f"跳过无效K线数据点 {i}: {e}")
                    continue
                    
        except Exception as e:
            self.logger.error(f"K线数据转换失败: {e}")
            
        return converted_data
    
    def _update_performance_stats(self, processing_time: float) -> None:
        """更新性能统计"""
        self._performance_stats['total_updates'] += 1
        self._performance_stats['last_update_time'] = datetime.now()
        
        # 更新平均延迟
        if self._performance_stats['avg_latency'] == 0:
            self._performance_stats['avg_latency'] = processing_time
        else:
            total = self._performance_stats['total_updates']
            self._performance_stats['avg_latency'] = (
                (self._performance_stats['avg_latency'] * (total - 1) + processing_time) / total
            )
        
        # 更新最大延迟
        if processing_time > self._performance_stats['max_latency']:
            self._performance_stats['max_latency'] = processing_time
    
    # ============ 订阅管理 ============
    
    async def unsubscribe_realtime_kline(self, 
                                       symbols: List[str], 
                                       period: str) -> bool:
        """取消订阅实时K线"""
        try:
            with self._subscription_lock:
                for symbol in symbols:
                    if self._kline_subscriptions[period].get(symbol, False):
                        await self._run_sync_in_executor(
                            xtdata.unsubscribe_quote,
                            [symbol]
                        )
                        del self._kline_subscriptions[period][symbol]
                        self.logger.info(f"取消订阅实时K线: {symbol}, 周期={period}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"取消订阅失败: {e}")
            return False
    
    # ============ 状态查询接口 ============
    
    def get_subscription_status(self) -> Dict[str, Dict[str, bool]]:
        """获取订阅状态"""
        with self._subscription_lock:
            return {
                period: dict(symbols) 
                for period, symbols in self._kline_subscriptions.items()
            }
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """获取性能统计"""
        return {
            **self._performance_stats,
            'cache_status': {
                period: {symbol: len(cache) for symbol, cache in caches.items()}
                for period, caches in self._kline_cache.items()
            },
            'connection_uptime': (
                (datetime.now() - self._connection_time).total_seconds()
                if self._connection_time else 0
            )
        }
    
    @property
    def is_realtime_ready(self) -> bool:
        """检查实时数据是否就绪"""
        return self._is_connected and QMT_AVAILABLE


class KlineAggregator:
    """K线数据聚合器
    
    将1分钟K线数据聚合为更长周期的K线：
    - 5分钟: 5个1分钟聚合
    - 15分钟: 15个1分钟聚合
    - 30分钟: 30个1分钟聚合
    - 1小时: 60个1分钟聚合
    """
    
    def __init__(self, source_period: str, target_period: str, callback):
        self.source_period = source_period
        self.target_period = target_period
        self.callback = callback
        
        # 聚合参数
        self.aggregation_minutes = self._get_aggregation_minutes(target_period)
        
        # 聚合缓存
        self._minute_buffer: Dict[str, List[StandardKlineData]] = defaultdict(list)
        self._last_aggregation_time: Dict[str, datetime] = {}
        
        logger.info(f"K线聚合器初始化: {source_period} -> {target_period}")
    
    def _get_aggregation_minutes(self, period: str) -> int:
        """获取聚合分钟数"""
        period_map = {
            '5min': 5,
            '15min': 15,
            '30min': 30,
            '1h': 60
        }
        return period_map.get(period, 5)
    
    def add_minute_data(self, kline_data: StandardKlineData) -> None:
        """添加1分钟数据用于聚合"""
        symbol = kline_data.symbol
        
        # 检查是否需要聚合
        current_minute = kline_data.timestamp.minute
        if current_minute % self.aggregation_minutes == 0:
            # 开始新的聚合周期
            if symbol in self._minute_buffer and self._minute_buffer[symbol]:
                # 聚合前一个周期的数据
                aggregated = self._aggregate_klines(self._minute_buffer[symbol])
                if aggregated:
                    self.callback(aggregated, self.target_period)
                
                # 清空缓存，开始新周期
                self._minute_buffer[symbol] = []
        
        # 添加到缓存
        self._minute_buffer[symbol].append(kline_data)
    
    def _aggregate_klines(self, minute_klines: List[StandardKlineData]) -> Optional[StandardKlineData]:
        """聚合K线数据"""
        if not minute_klines:
            return None
        
        try:
            # 按时间排序
            sorted_klines = sorted(minute_klines, key=lambda x: x.timestamp)
            
            # 聚合OHLCV
            first_kline = sorted_klines[0]
            last_kline = sorted_klines[-1]
            
            aggregated = StandardKlineData(
                source=DataSource.QMT,
                timestamp=first_kline.timestamp,  # 使用周期开始时间
                symbol=first_kline.symbol,
                period=self.target_period,
                open=first_kline.open,
                high=max(k.high for k in sorted_klines),
                low=min(k.low for k in sorted_klines),
                close=last_kline.close,
                volume=sum(k.volume for k in sorted_klines),
                amount=sum(k.amount or Decimal('0') for k in sorted_klines)
            )
            
            return aggregated
            
        except Exception as e:
            logger.error(f"K线聚合失败: {e}")
            return None


# ============ 配置和工厂类 ============

def create_qmt_realtime_kline_client(
    session_id: int = 0,
    data_dir: str = "",
    account_id: str = ""
) -> QMTRealtimeKlineClient:
    """创建QMT实时K线客户端
    
    Args:
        session_id: QMT会话ID
        data_dir: QMT数据目录
        account_id: 券商账户ID
        
    Returns:
        QMTRealtimeKlineClient: 实时K线客户端实例
    """
    config = AdapterConfig(
        name="qmt_realtime_kline",
        enabled=True,
        custom_params={
            'session_id': session_id,
            'data_dir': data_dir,
            'account_id': account_id
        }
    )
    
    return QMTRealtimeKlineClient(config)