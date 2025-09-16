"""
增强版Tushare数据适配器 - 完全融合原项目引擎与新项目架构
基于原项目TushareEngine，完全适配新项目数据接口和数据库表结构

核心功能:
1. 保留原项目成熟的Tushare引擎能力
2. 适配新项目Pydantic v2数据模型
3. 统一数据库表结构和字段映射
4. 集成五层架构的异步处理框架
5. 智能数据格式转换和质量控制
"""

import asyncio
import logging
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Union
from decimal import Decimal

from L_ADAPTER.base.interfaces.data_source_interface import IDataSourceAdapter
from L_ADAPTER.base.services.base_service import BaseService
from L_ADAPTER.base.decorators.service_decorators import monitored, timed

# 导入新项目数据模型
from L_SERVICE.market_data_service.models.market_models import (
    MarketDataRequest, MarketDataResponse, OHLCV, StockInfo, 
    DataFrequency, DataSourceType, DataAdjustType
)

# 导入存储层数据模型
from L_STORAGE.warm_storage.models.clickhouse_models import MarketDataModel
from L_STORAGE.cool_storage.models.mysql_models import BaseModel

# 导入增强版Tushare引擎
from L_SERVICE.market_data_service.engines.enhanced_tushare_engine import (
    EnhancedTushareEngine, TushareConfig
)

# 导入配置管理
from config.configuration_manager import get_mysql_config, get_clickhouse_config


class EnhancedTushareAdapter(BaseService, IDataSourceAdapter):
    """
    增强版Tushare数据适配器
    
    融合特性:
    1. 原项目成熟引擎能力 + 新项目架构标准
    2. 统一数据库表结构映射
    3. Pydantic v2数据模型适配
    4. 智能数据格式转换
    5. 完整的数据质量控制
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        
        # 适配器配置
        self.adapter_config = config
        
        # 创建增强版Tushare引擎
        tushare_config = TushareConfig(
            name="Enhanced Tushare Adapter Engine",
            engine_type="tushare",
            token=config.get('tushare_token', ''),
            api_quota_limit=config.get('api_quota_limit', 500),
            timeout_seconds=config.get('timeout_seconds', 30),
            retry_count=config.get('retry_count', 3),
            batch_size=config.get('batch_size', 100),
            default_adj=config.get('default_adj', 'qfq')
        )
        
        self.tushare_engine = EnhancedTushareEngine("tushare_adapter_engine", tushare_config)
        
        # 数据转换器
        self.data_converter = TushareDataConverter()
        
        # 存储层配置
        self.mysql_config = get_mysql_config()
        self.clickhouse_config = get_clickhouse_config()
        
        # 统计信息
        self.adapter_stats = {
            'total_requests': 0,
            'successful_conversions': 0,
            'failed_conversions': 0,
            'data_quality_score': 0.0
        }
        
        self.logger = logging.getLogger(__name__)
    
    @property
    def service_name(self) -> str:
        return "enhanced_tushare_adapter"
    
    @property
    def version(self) -> str:
        return "2.0.0"
    
    @property
    def data_source_type(self) -> DataSourceType:
        return DataSourceType.TUSHARE
    
    async def _custom_initialize(self) -> None:
        """初始化适配器"""
        try:
            # 初始化Tushare引擎
            await self.tushare_engine.initialize()
            await self.tushare_engine.start()
            
            # 初始化数据转换器
            await self.data_converter.initialize()
            
            self.logger.info("Enhanced Tushare Adapter initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Adapter initialization failed: {e}")
            raise
    
    @monitored("tushare_adapter")
    @timed(log_slow_calls=True, slow_threshold_ms=200.0)
    async def fetch_market_data(self, request: MarketDataRequest) -> MarketDataResponse:
        """获取市场数据 - 适配新项目接口"""
        self.adapter_stats['total_requests'] += 1
        
        try:
            # 使用原项目成熟引擎获取数据
            raw_data = await self.tushare_engine.fetch_data(request)
            
            # 转换为新项目标准格式
            converted_data = await self.data_converter.convert_to_market_data_response(
                raw_data, request
            )
            
            # 数据质量验证
            quality_score = await self._validate_converted_data(converted_data)
            
            # 更新统计
            self.adapter_stats['successful_conversions'] += 1
            self.adapter_stats['data_quality_score'] = (
                self.adapter_stats['data_quality_score'] * 0.9 + quality_score * 0.1
            )
            
            # 发布适配器事件
            await self.event_bus.publish({
                'type': 'tushare_adapter.data_fetched',
                'source_service': self.service_name,
                'data': {
                    'request_id': request.request_id if hasattr(request, 'request_id') else None,
                    'symbols_count': len(request.symbols),
                    'data_count': len(converted_data.data) if converted_data.data else 0,
                    'quality_score': quality_score
                }
            })
            
            return converted_data
            
        except Exception as e:
            self.adapter_stats['failed_conversions'] += 1
            self.logger.error(f"Market data fetch failed: {e}")
            raise
    
    async def fetch_stock_info(self, symbols: List[str]) -> List[StockInfo]:
        """获取股票基础信息 - 适配新项目StockInfo模型"""
        try:
            # 使用Tushare引擎获取基础信息
            raw_info = await self.tushare_engine.fetch_stock_basic_info(symbols)
            
            # 转换为新项目StockInfo模型
            stock_info_list = await self.data_converter.convert_to_stock_info_list(
                raw_info, symbols
            )
            
            return stock_info_list
            
        except Exception as e:
            self.logger.error(f"Stock info fetch failed: {e}")
            raise
    
    async def fetch_historical_data(self, 
                                  symbol: str, 
                                  start_date: str, 
                                  end_date: str, 
                                  frequency: DataFrequency = DataFrequency.DAY_1,
                                  adjust: DataAdjustType = DataAdjustType.FORWARD) -> List[OHLCV]:
        """获取历史数据 - 返回OHLCV模型列表"""
        try:
            # 构建请求
            request = MarketDataRequest(
                symbols=[symbol],
                start_date=start_date,
                end_date=end_date,
                frequency=frequency,
                adjust_type=adjust
            )
            
            # 获取数据
            response = await self.fetch_market_data(request)
            
            # 转换为OHLCV列表
            ohlcv_list = await self.data_converter.convert_to_ohlcv_list(
                response.data, symbol
            )
            
            return ohlcv_list
            
        except Exception as e:
            self.logger.error(f"Historical data fetch failed for {symbol}: {e}")
            raise
    
    async def test_connection(self) -> bool:
        """测试连接"""
        try:
            # 使用引擎的连接测试
            test_request = MarketDataRequest(
                symbols=['000001.SZ'],
                start_date='2023-01-01',
                end_date='2023-01-02',
                frequency=DataFrequency.DAY_1
            )
            
            response = await self.fetch_market_data(test_request)
            return bool(response.data and len(response.data) > 0)
            
        except Exception as e:
            self.logger.error(f"Connection test failed: {e}")
            return False
    
    async def get_supported_symbols(self) -> List[str]:
        """获取支持的股票代码列表"""
        try:
            # 获取所有上市股票
            raw_info = await self.tushare_engine.fetch_stock_basic_info()
            
            symbols = []
            for record in raw_info.get('data', []):
                symbol = record.get('symbol')
                if symbol:
                    symbols.append(symbol)
            
            return symbols
            
        except Exception as e:
            self.logger.error(f"Get supported symbols failed: {e}")
            return []
    
    async def get_adapter_status(self) -> Dict[str, Any]:
        """获取适配器状态"""
        engine_status = self.tushare_engine.get_enhanced_status()
        
        return {
            'adapter_info': {
                'name': self.service_name,
                'version': self.version,
                'data_source_type': self.data_source_type.value,
                'is_running': self.is_running
            },
            'engine_status': engine_status,
            'adapter_stats': self.adapter_stats.copy(),
            'data_converter_status': await self.data_converter.get_status()
        }
    
    async def _validate_converted_data(self, response: MarketDataResponse) -> float:
        """验证转换后的数据质量"""
        try:
            if not response.data:
                return 0.0
            
            quality_score = 1.0
            
            # 检查数据完整性
            for item in response.data[:10]:  # 检查前10条
                if not all([
                    hasattr(item, 'symbol'),
                    hasattr(item, 'open'),
                    hasattr(item, 'high'),
                    hasattr(item, 'low'),
                    hasattr(item, 'close')
                ]):
                    quality_score *= 0.9
            
            return quality_score
            
        except Exception as e:
            self.logger.error(f"Data validation failed: {e}")
            return 0.5
    
    async def cleanup(self) -> None:
        """清理资源"""
        try:
            if self.tushare_engine:
                await self.tushare_engine.cleanup()
            
            if self.data_converter:
                await self.data_converter.cleanup()
            
            self.logger.info("Enhanced Tushare Adapter cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Adapter cleanup failed: {e}")


class TushareDataConverter:
    """Tushare数据转换器 - 适配新项目数据模型"""
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.TushareDataConverter")
        self.conversion_stats = {
            'total_conversions': 0,
            'successful_conversions': 0,
            'failed_conversions': 0
        }
    
    async def initialize(self) -> None:
        """初始化转换器"""
        self.logger.info("Tushare Data Converter initialized")
    
    async def convert_to_market_data_response(self, 
                                            raw_data: Dict[str, Any], 
                                            request: MarketDataRequest) -> MarketDataResponse:
        """转换为MarketDataResponse模型"""
        self.conversion_stats['total_conversions'] += 1
        
        try:
            data_list = raw_data.get('data', [])
            metadata = raw_data.get('metadata', {})
            
            # 转换为OHLCV模型列表
            ohlcv_list = []
            for record in data_list:
                ohlcv = await self._convert_record_to_ohlcv(record)
                if ohlcv:
                    ohlcv_list.append(ohlcv)
            
            # 创建响应
            response = MarketDataResponse(
                request_id=getattr(request, 'request_id', None),
                symbols=request.symbols,
                frequency=request.frequency,
                data=ohlcv_list,
                metadata={
                    'source': 'tushare',
                    'total_records': len(ohlcv_list),
                    'start_date': request.start_date,
                    'end_date': request.end_date,
                    'processing_time_ms': metadata.get('processing_time_ms', 0),
                    'quality_score': metadata.get('quality_score', 1.0)
                },
                timestamp=datetime.now()
            )
            
            self.conversion_stats['successful_conversions'] += 1
            return response
            
        except Exception as e:
            self.conversion_stats['failed_conversions'] += 1
            self.logger.error(f"Market data response conversion failed: {e}")
            raise
    
    async def _convert_record_to_ohlcv(self, record: Dict[str, Any]) -> Optional[OHLCV]:
        """转换单条记录为OHLCV模型"""
        try:
            # 处理时间格式
            trade_date = record.get('trade_date')
            if isinstance(trade_date, str):
                if len(trade_date) == 8:  # YYYYMMDD格式
                    timestamp = datetime.strptime(trade_date, '%Y%m%d')
                else:
                    timestamp = datetime.fromisoformat(trade_date)
            else:
                timestamp = datetime.now()
            
            # 创建OHLCV模型实例
            ohlcv = OHLCV(
                symbol=record.get('symbol', ''),
                timestamp=timestamp,
                open=Decimal(str(record.get('open', 0))) if record.get('open') is not None else Decimal('0'),
                high=Decimal(str(record.get('high', 0))) if record.get('high') is not None else Decimal('0'),
                low=Decimal(str(record.get('low', 0))) if record.get('low') is not None else Decimal('0'),
                close=Decimal(str(record.get('close', 0))) if record.get('close') is not None else Decimal('0'),
                volume=int(record.get('volume', 0)) if record.get('volume') is not None else 0,
                amount=Decimal(str(record.get('amount', 0))) if record.get('amount') is not None else None,
                
                # 新项目特有字段
                pre_close=Decimal(str(record.get('pre_close', 0))) if record.get('pre_close') is not None else None,
                change_amount=None,  # 可以根据需要计算
                change_rate=float(record.get('pct_chg', 0)) if record.get('pct_chg') is not None else 0.0,
                turnover_rate=None,  # 换手率
                pe_ratio=None,       # 市盈率
                pb_ratio=None        # 市净率
            )
            
            return ohlcv
            
        except Exception as e:
            self.logger.error(f"OHLCV conversion failed for record {record}: {e}")
            return None
    
    async def convert_to_stock_info_list(self, 
                                       raw_info: Dict[str, Any], 
                                       symbols: List[str] = None) -> List[StockInfo]:
        """转换为StockInfo模型列表"""
        try:
            stock_info_list = []
            data_list = raw_info.get('data', [])
            
            for record in data_list:
                stock_info = await self._convert_record_to_stock_info(record)
                if stock_info:
                    stock_info_list.append(stock_info)
            
            return stock_info_list
            
        except Exception as e:
            self.logger.error(f"Stock info list conversion failed: {e}")
            return []
    
    async def _convert_record_to_stock_info(self, record: Dict[str, Any]) -> Optional[StockInfo]:
        """转换单条记录为StockInfo模型"""
        try:
            # 处理上市日期
            list_date = record.get('list_date')
            if isinstance(list_date, str) and len(list_date) == 8:
                list_date = datetime.strptime(list_date, '%Y%m%d').date()
            elif isinstance(list_date, str):
                list_date = datetime.fromisoformat(list_date).date()
            else:
                list_date = None
            
            # 确定市场类型
            symbol = record.get('symbol', '')
            if symbol.endswith('.SZ'):
                market = 'SZ'
            elif symbol.endswith('.SH'):
                market = 'SH'
            elif symbol.endswith('.BJ'):
                market = 'BJ'
            else:
                market = 'SH'  # 默认上海
            
            stock_info = StockInfo(
                symbol=symbol,
                name=record.get('name', ''),
                market=market,
                industry=record.get('industry'),
                sector=None,  # 如果Tushare数据中没有，则为None
                concept=[],   # 概念标签，需要单独获取
                list_date=list_date,
                delist_date=None,  # 退市日期，活跃股票为None
                is_active=True,    # 默认为活跃
                total_share=None,  # 总股本，需要从其他接口获取
                float_share=None,  # 流通股本
                market_cap=None    # 市值
            )
            
            return stock_info
            
        except Exception as e:
            self.logger.error(f"Stock info conversion failed for record {record}: {e}")
            return None
    
    async def convert_to_ohlcv_list(self, data_list: List[Any], symbol: str) -> List[OHLCV]:
        """转换数据列表为OHLCV模型列表"""
        try:
            ohlcv_list = []
            
            for item in data_list:
                if isinstance(item, dict):
                    ohlcv = await self._convert_record_to_ohlcv(item)
                elif hasattr(item, 'to_dict'):
                    ohlcv = await self._convert_record_to_ohlcv(item.to_dict())
                else:
                    continue
                
                if ohlcv:
                    ohlcv_list.append(ohlcv)
            
            return ohlcv_list
            
        except Exception as e:
            self.logger.error(f"OHLCV list conversion failed: {e}")
            return []
    
    async def convert_to_clickhouse_model(self, ohlcv: OHLCV) -> MarketDataModel:
        """转换OHLCV为ClickHouse数据模型"""
        try:
            # 提取股票代码和交易所
            symbol = ohlcv.symbol
            if '.' in symbol:
                code, exchange = symbol.split('.')
            else:
                code = symbol
                exchange = 'SH'  # 默认
            
            clickhouse_model = MarketDataModel(
                symbol=symbol,
                name='',  # 需要从其他地方获取股票名称
                exchange=exchange,
                
                # 价格数据
                open_price=ohlcv.open,
                high_price=ohlcv.high,
                low_price=ohlcv.low,
                close_price=ohlcv.close,
                pre_close=ohlcv.pre_close or ohlcv.close,
                
                # 成交数据
                volume=ohlcv.volume,
                amount=ohlcv.amount or Decimal('0'),
                turnover_rate=ohlcv.turnover_rate,
                
                # 涨跌数据
                change_amount=ohlcv.change_amount or (ohlcv.close - (ohlcv.pre_close or ohlcv.close)),
                change_rate=ohlcv.change_rate,
                
                # 时间戳
                timestamp=ohlcv.timestamp
            )
            
            return clickhouse_model
            
        except Exception as e:
            self.logger.error(f"ClickHouse model conversion failed: {e}")
            raise
    
    async def get_status(self) -> Dict[str, Any]:
        """获取转换器状态"""
        return {
            'conversion_stats': self.conversion_stats.copy(),
            'success_rate': (
                self.conversion_stats['successful_conversions'] / 
                max(1, self.conversion_stats['total_conversions'])
            ) * 100
        }
    
    async def cleanup(self) -> None:
        """清理转换器资源"""
        self.logger.info("Tushare Data Converter cleanup completed")


# 数据接口基类
class IDataSourceAdapter:
    """数据源适配器接口"""
    
    async def fetch_market_data(self, request: MarketDataRequest) -> MarketDataResponse:
        """获取市场数据"""
        raise NotImplementedError
    
    async def fetch_stock_info(self, symbols: List[str]) -> List[StockInfo]:
        """获取股票信息"""
        raise NotImplementedError
    
    async def test_connection(self) -> bool:
        """测试连接"""
        raise NotImplementedError
    
    async def get_supported_symbols(self) -> List[str]:
        """获取支持的股票代码"""
        raise NotImplementedError