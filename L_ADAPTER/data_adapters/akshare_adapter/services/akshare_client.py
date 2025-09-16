"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: AKShare数据客户端实现
Dependencies: akshare、pandas、asyncio、base_adapter
Status: Development

Description:
    AKShare数据源客户端实现，提供A股市场数据获取能力。
    支持股票基础信息、历史行情、实时数据等功能，
    实现IDataSourceAdapter统一接口。

Change History:
- v1.0 (2025-08-28): 初始版本，实现AKShare客户端核心功能
"""

import asyncio
import logging
import time
from datetime import datetime, date, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union
import pandas as pd

try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False
    ak = None

from L_ADAPTER.base.services.base_adapter import BaseAdapter
from L_ADAPTER.base.interfaces.data_source_interface import IDataSourceAdapter
from L_ADAPTER.base.models.data_schemas import (
    StandardStockData,
    StandardKlineData,
    DataRequest,
    DataSource
)
from L_ADAPTER.base.models.response_models import DataResponse, HealthResponse
from L_ADAPTER.base.models.adapter_models import (
    AdapterConfig,
    AdapterType,
    HealthStatus,
    HealthLevel,
    AdapterInfo
)
from L_ADAPTER.base.utils.data_converter import DataConverter
from L_ADAPTER.base.exceptions.adapter_exceptions import (
    AdapterError,
    UnsupportedOperationError,
    ServiceUnavailableError
)

# 定义缺失的异常类
class DataNotFoundError(AdapterError):
    """数据未找到异常"""
    def __init__(self, data_type: str, params: dict):
        super().__init__(f"未找到 {data_type} 数据: {params}")

logger = logging.getLogger(__name__)


class AKShareClient(BaseAdapter, IDataSourceAdapter):
    """AKShare数据源客户端
    
    提供AKShare免费股票数据的标准化访问能力：
    - 股票基础信息查询
    - 历史K线数据获取
    - 实时行情数据获取
    - 财务数据和指标查询
    
    特点：
    - 免费数据源，无需API Key
    - 覆盖A股、港股、美股等多个市场
    - 数据更新及时，接口丰富
    - 支持异步调用包装
    """
    
    def __init__(self, config: AdapterConfig):
        """初始化AKShare客户端
        
        Args:
            config: 适配器配置
        """
        super().__init__(config)
        
        # AKShare特定配置
        self.data_converter = DataConverter()
        self.cache_enabled = config.cache_enabled
        self.cache_ttl = config.cache_ttl
        
        # 支持的数据类型
        self._supported_data_types = [
            'stock_info',      # 股票基本信息
            'stock_hist',      # 历史行情 
            'stock_realtime',  # 实时行情
            'stock_list',      # 股票列表
            'index_data',      # 指数数据
            'fund_data',       # 基金数据
        ]
        
        # 支持的市场
        self._supported_markets = ['SH', 'SZ', 'BJ']  # 沪深北交所
        
        self.logger.info("AKShare适配器初始化完成")
    
    # ============ 生命周期管理 ============
    
    async def _do_initialize(self) -> None:
        """AKShare适配器初始化"""
        if not AKSHARE_AVAILABLE:
            raise AdapterError("AKShare库未安装，请执行: pip install akshare")
        
        # 测试AKShare连接
        try:
            # 获取一个简单数据测试连接
            test_data = await self._run_sync_in_executor(
                ak.tool_trade_date_hist_sina
            )
            
            if test_data is None or test_data.empty:
                raise ServiceUnavailableError("AKShare", self.config.name)
            
            self.logger.info("AKShare连接测试成功")
            
        except Exception as e:
            raise AdapterError(f"AKShare初始化失败: {e}") from e
    
    async def _do_health_check(self) -> Dict[str, Any]:
        """AKShare健康检查"""
        try:
            # 快速健康检查 - 获取交易日历
            start_time = time.time()
            trade_dates = await self._run_sync_in_executor(
                ak.tool_trade_date_hist_sina
            )
            response_time = (time.time() - start_time) * 1000
            
            if trade_dates is None or trade_dates.empty:
                return {
                    'is_healthy': False,
                    'level': HealthLevel.CRITICAL,
                    'message': 'AKShare API无响应',
                    'details': {'response_time': response_time}
                }
            
            # 检查数据时效性
            latest_date = pd.to_datetime(trade_dates.iloc[-1]['trade_date']).date()
            days_behind = (date.today() - latest_date).days
            
            if days_behind <= 1:
                level = HealthLevel.HEALTHY
                message = "AKShare运行正常"
            elif days_behind <= 3:
                level = HealthLevel.WARNING  
                message = f"AKShare数据延迟{days_behind}天"
            else:
                level = HealthLevel.CRITICAL
                message = f"AKShare数据严重延迟{days_behind}天"
            
            return {
                'is_healthy': level in [HealthLevel.HEALTHY, HealthLevel.WARNING],
                'level': level,
                'message': message,
                'details': {
                    'response_time': response_time,
                    'latest_data_date': latest_date.isoformat(),
                    'days_behind': days_behind,
                    'trade_date_count': len(trade_dates)
                }
            }
            
        except Exception as e:
            return {
                'is_healthy': False,
                'level': HealthLevel.CRITICAL,
                'message': f'AKShare健康检查失败: {e}',
                'details': {'error': str(e)}
            }
    
    # ============ 数据获取接口实现 ============
    
    async def get_stock_list(self, market: Optional[str] = None) -> DataResponse:
        """获取股票列表"""
        try:
            self.logger.info(f"获取股票列表: 市场={market}")
            
            # 获取A股股票列表
            if market is None or market in ['SH', 'SZ']:
                stock_info = await self._run_sync_in_executor(
                    ak.stock_info_a_code_name
                )
            else:
                raise UnsupportedOperationError(f"不支持的市场: {market}")
            
            # 转换数据格式
            converted_data = []
            for _, row in stock_info.iterrows():
                try:
                    # 确定市场代码
                    code = row['code']
                    if code.startswith(('60', '68', '11', '13')):
                        symbol = f"{code}.SH" 
                    else:
                        symbol = f"{code}.SZ"
                    
                    # 如果指定了市场，进行过滤
                    if market and not symbol.endswith(f".{market}"):
                        continue
                    
                    stock_data = StandardStockData(
                        source=DataSource.AKSHARE,
                        timestamp=datetime.now(),
                        symbol=symbol,
                        name=row['name'],
                        industry=row.get('industry', ''),
                        market_type='stock',
                        # 价格数据需要通过其他接口获取
                        open=Decimal('0'), high=Decimal('0'), 
                        low=Decimal('0'), close=Decimal('0'),
                        volume=0
                    )
                    converted_data.append(stock_data)
                    
                except Exception as e:
                    self.logger.warning(f"跳过无效股票数据: {row}, 错误: {e}")
                    continue
            
            return DataResponse(
                status="success",
                success=True,
                data=converted_data,
                count=len(converted_data),
                request_id=f"akshare_stock_list_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_error(e, "get_stock_list", {"market": market})
            raise
    
    async def get_stock_info(self, symbol: str) -> DataResponse:
        """获取股票基本信息"""
        try:
            self.logger.info(f"获取股票信息: {symbol}")
            
            # 解析股票代码
            code = symbol.split('.')[0]
            
            # 获取股票基本信息
            stock_individual_info = await self._run_sync_in_executor(
                ak.stock_individual_info_em,
                symbol=code
            )
            
            if stock_individual_info.empty:
                raise DataNotFoundError("stock_info", {"symbol": symbol})
            
            # 获取实时价格数据
            realtime_data = await self._run_sync_in_executor(
                ak.stock_zh_a_spot_em
            )
            
            # 查找对应股票的实时数据
            stock_realtime = realtime_data[realtime_data['代码'] == code]
            
            if stock_realtime.empty:
                # 如果没有实时数据，使用基础信息
                stock_data = StandardStockData(
                    source=DataSource.AKSHARE,
                    timestamp=datetime.now(),
                    symbol=symbol,
                    name=stock_individual_info.iloc[0].get('股票简称', ''),
                    industry=stock_individual_info.iloc[0].get('所处行业', ''),
                    market_type='stock',
                    # 使用占位符价格，需要从历史数据获取
                    open=Decimal('0'), high=Decimal('0'),
                    low=Decimal('0'), close=Decimal('0'),
                    volume=0
                )
            else:
                # 使用实时数据
                rt_row = stock_realtime.iloc[0]
                stock_data = StandardStockData(
                    source=DataSource.AKSHARE,
                    timestamp=datetime.now(),
                    symbol=symbol,
                    name=rt_row['名称'],
                    market_type='stock',
                    open=Decimal(str(rt_row['今开'])),
                    high=Decimal(str(rt_row['最高'])),
                    low=Decimal(str(rt_row['最低'])), 
                    close=Decimal(str(rt_row['最新价'])),
                    volume=int(rt_row['成交量']),
                    amount=Decimal(str(rt_row['成交额'])) if '成交额' in rt_row else None,
                    pre_close=Decimal(str(rt_row['昨收'])) if '昨收' in rt_row else None
                )
            
            return DataResponse(
                status="success",
                success=True,
                data=stock_data,
                count=1,
                request_id=f"akshare_stock_info_{symbol}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_error(e, "get_stock_info", {"symbol": symbol})
            raise
    
    async def get_stock_kline(self, 
                            symbol: str,
                            period: str = "1d",
                            start_date: Optional[date] = None,
                            end_date: Optional[date] = None,
                            adjust: str = "qfq") -> DataResponse:
        """获取K线数据"""
        try:
            self.logger.info(f"获取K线数据: {symbol}, 周期={period}, 复权={adjust}")
            
            # 参数处理
            code = symbol.split('.')[0]
            start_str = start_date.strftime('%Y%m%d') if start_date else '20200101'
            end_str = end_date.strftime('%Y%m%d') if end_date else datetime.now().strftime('%Y%m%d')
            
            # 获取历史行情数据
            if period == '1d':
                hist_data = await self._run_sync_in_executor(
                    ak.stock_zh_a_hist,
                    symbol=code,
                    period='daily',
                    start_date=start_str,
                    end_date=end_str,
                    adjust=adjust
                )
            elif period in ['1min', '5min', '15min', '30min']:
                # 分钟级数据
                period_map = {'1min': '1', '5min': '5', '15min': '15', '30min': '30'}
                hist_data = await self._run_sync_in_executor(
                    ak.stock_zh_a_hist_min_em,
                    symbol=code,
                    period=period_map[period],
                    start_date=start_str + ' 09:00:00',
                    end_date=end_str + ' 15:00:00',
                    adjust=adjust
                )
            else:
                raise UnsupportedOperationError(f"不支持的K线周期: {period}")
            
            if hist_data.empty:
                return DataResponse(
                    status="success",
                    success=True,
                    data=[],
                    count=0,
                    request_id=f"akshare_kline_{symbol}_{datetime.now().isoformat()}",
                    adapter_name=self.config.name,
                    timestamp=datetime.now(),
                    processing_time=0.0
                )
            
            # 转换数据格式
            kline_data = []
            for _, row in hist_data.iterrows():
                try:
                    kline = StandardKlineData(
                        source=DataSource.AKSHARE,
                        timestamp=pd.to_datetime(row['日期']).to_pydatetime(),
                        symbol=symbol,
                        period=period,
                        open=Decimal(str(row['开盘'])),
                        high=Decimal(str(row['最高'])),
                        low=Decimal(str(row['最低'])),
                        close=Decimal(str(row['收盘'])), 
                        volume=int(row['成交量']),
                        amount=Decimal(str(row['成交额'])) if '成交额' in row else None
                    )
                    kline_data.append(kline)
                except Exception as e:
                    self.logger.warning(f"跳过无效K线数据: {row.name}, 错误: {e}")
                    continue
            
            return DataResponse(
                status="success",
                success=True,
                data=kline_data,
                count=len(kline_data),
                request_id=f"akshare_kline_{symbol}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_error(e, "get_stock_kline", {
                "symbol": symbol, "period": period, "adjust": adjust
            })
            raise
    
    async def get_realtime_data(self, symbols: List[str]) -> DataResponse:
        """获取实时行情数据"""
        try:
            self.logger.info(f"获取实时行情: {len(symbols)}只股票")
            
            # 获取实时行情数据
            realtime_data = await self._run_sync_in_executor(
                ak.stock_zh_a_spot_em
            )
            
            if realtime_data.empty:
                raise ServiceUnavailableError("AKShare实时数据服务")
            
            # 过滤指定股票
            stock_codes = [symbol.split('.')[0] for symbol in symbols]
            filtered_data = realtime_data[realtime_data['代码'].isin(stock_codes)]
            
            # 转换数据格式
            converted_data = []
            for _, row in filtered_data.iterrows():
                try:
                    code = row['代码']
                    # 恢复完整symbol
                    full_symbol = next((s for s in symbols if s.startswith(code)), f"{code}.SZ")
                    
                    stock_data = StandardStockData(
                        source=DataSource.AKSHARE,
                        timestamp=datetime.now(),
                        symbol=full_symbol,
                        name=row['名称'],
                        market_type='stock',
                        open=Decimal(str(row['今开'])),
                        high=Decimal(str(row['最高'])), 
                        low=Decimal(str(row['最低'])),
                        close=Decimal(str(row['最新价'])),
                        volume=int(row['成交量']),
                        amount=Decimal(str(row['成交额'])) if '成交额' in row else None,
                        pre_close=Decimal(str(row['昨收'])) if '昨收' in row else None
                    )
                    converted_data.append(stock_data)
                    
                except Exception as e:
                    self.logger.warning(f"跳过无效实时数据: {code}, 错误: {e}")
                    continue
            
            return DataResponse(
                status="success",
                success=True, 
                data=converted_data,
                count=len(converted_data),
                request_id=f"akshare_realtime_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_error(e, "get_realtime_data", {"symbols": symbols})
            raise
    
    # ============ 扩展数据接口 ============
    
    async def get_index_data(self, index_code: str) -> DataResponse:
        """获取指数数据
        
        Args:
            index_code: 指数代码 ('sh000001', 'sz399001')
            
        Returns:
            DataResponse: 指数数据
        """
        try:
            # 获取指数实时数据
            index_data = await self._run_sync_in_executor(
                ak.index_zh_a_spot_em
            )
            
            # 查找指定指数
            target_index = index_data[index_data['代码'] == index_code]
            
            if target_index.empty:
                raise DataNotFoundError("index_data", {"index_code": index_code})
            
            row = target_index.iloc[0]
            
            # 转换为标准格式
            index_stock_data = StandardStockData(
                source=DataSource.AKSHARE,
                timestamp=datetime.now(),
                symbol=index_code,
                name=row['名称'],
                market_type='index',
                open=Decimal(str(row['今开'])),
                high=Decimal(str(row['最高'])),
                low=Decimal(str(row['最低'])),
                close=Decimal(str(row['最新价'])),
                volume=int(row['成交量']) if '成交量' in row else 0,
                amount=Decimal(str(row['成交额'])) if '成交额' in row else None
            )
            
            return DataResponse(
                status="success",
                success=True,
                data=index_stock_data,
                count=1,
                request_id=f"akshare_index_{index_code}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_error(e, "get_index_data", {"index_code": index_code})
            raise
    
    # ============ 接口能力查询 ============
    
    async def get_supported_markets(self) -> List[str]:
        """获取支持的市场列表"""
        return self._supported_markets.copy()
    
    async def get_supported_data_types(self) -> List[str]:
        """获取支持的数据类型"""
        return self._supported_data_types.copy()
    
    async def get_adapter_info(self) -> AdapterInfo:
        """获取适配器信息"""
        base_info = await super().get_info()
        
        # AKShare特定信息
        akshare_info = AdapterInfo(
            **base_info.model_dump(),
            config=AdapterConfig(
                **self.config.model_dump(),
                custom_params={
                    **self.config.custom_params,
                    'akshare_version': getattr(ak, '__version__', 'unknown') if ak else 'not_installed',
                    'supported_markets': self._supported_markets,
                    'supported_data_types': self._supported_data_types,
                    'free_data_source': True,
                    'requires_api_key': False
                }
            )
        )
        
        return akshare_info
    
    # ============ 缓存支持 ============
    
    async def _get_from_cache(self, cache_key: str) -> Optional[Any]:
        """从缓存获取数据"""
        if not self.cache_enabled:
            return None
        
        # 这里可以集成Redis或其他缓存系统
        # 暂时返回None，表示无缓存
        return None
    
    async def _set_cache(self, cache_key: str, data: Any, ttl: Optional[int] = None) -> bool:
        """设置缓存数据"""
        if not self.cache_enabled:
            return False
        
        # 这里可以集成Redis或其他缓存系统
        # 暂时返回False，表示未实现缓存
        return False
    
    # ============ 工具方法 ============
    
    def _validate_symbol(self, symbol: str) -> bool:
        """验证股票代码格式"""
        import re
        return bool(re.match(r'^\d{6}\.(SH|SZ)$', symbol))
    
    def _get_market_from_symbol(self, symbol: str) -> str:
        """从股票代码获取市场"""
        if symbol.endswith('.SH'):
            return 'SH'
        elif symbol.endswith('.SZ'):
            return 'SZ'
        else:
            raise ValueError(f"无法识别市场: {symbol}")
    
    async def get_available_functions(self) -> List[str]:
        """获取AKShare可用函数列表"""
        if not AKSHARE_AVAILABLE:
            return []
        
        # 获取AKShare主要数据获取函数
        functions = [
            'stock_zh_a_spot_em',          # 实时行情
            'stock_zh_a_hist',             # 历史行情
            'stock_individual_info_em',     # 个股信息
            'stock_info_a_code_name',       # 股票列表
            'index_zh_a_spot_em',           # 指数行情
            'fund_etf_spot_em',             # ETF行情
        ]
        
        return functions


# 延迟实例化函数
def get_akshare_client(config=None):
    """获取AKShare客户端实例"""
    if config is None:
        from L_ADAPTER.base.models.adapter_models import AdapterConfig, AdapterType
        config = AdapterConfig(
            name="akshare",
            type=AdapterType.DATA_SOURCE,
            version="1.0.0",
            description="AKShare数据源适配器，提供免费股票数据访问",
            cache_enabled=True,
            timeout=30
        )
    return AKShareClient(config)

# 导出
__all__ = ['AKShareClient', 'get_akshare_client']