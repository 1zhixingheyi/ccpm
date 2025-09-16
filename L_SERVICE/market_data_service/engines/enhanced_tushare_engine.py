"""
增强版Tushare数据引擎 - 融合原项目TushareEngine与五层架构
基于原项目 TushareEngine.py，完全适配新架构并保留所有成熟功能

核心功能:
1. 保留原项目完整的Tushare数据获取能力
2. 智能API配额管理和限流控制
3. 适配五层架构的异步处理框架
4. 集成增强版数据质量控制
5. 支持多种数据类型和复权方式
"""

import asyncio
import logging
import time
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass, field
from enum import Enum
import json

from L_SERVICE.market_data_service.engines.enhanced_engine_factory import EnhancedBaseEngine, EnhancedEngineConfig
from L_SERVICE.market_data_service.models.market_models import MarketDataRequest, DataFrequency
from config.configuration_manager import get_mysql_config, get_clickhouse_config

# 导入Tushare
try:
    import tushare as ts
    TUSHARE_AVAILABLE = True
except ImportError as e:
    logging.warning(f"Tushare库导入失败: {e}")
    TUSHARE_AVAILABLE = False


class TushareDataType(Enum):
    """Tushare数据类型枚举"""
    DAILY = "daily"           # 日线数据
    MINUTE = "minute"         # 分钟数据
    BASIC = "basic"           # 基础信息
    FINANCIAL = "financial"   # 财务数据
    INDEX = "index"           # 指数数据
    DIVIDEND = "dividend"     # 分红数据
    SUSPEND = "suspend"       # 停牌数据
    TRADE_CAL = "trade_cal"   # 交易日历
    MONEY_FLOW = "money_flow" # 资金流向
    MARGIN = "margin"         # 融资融券


@dataclass
class TushareConfig(EnhancedEngineConfig):
    """Tushare引擎配置"""
    # Tushare特定配置
    token: str = ""                    # Tushare Token
    api_quota_limit: int = 500        # API配额限制/分钟
    batch_size: int = 100             # 批处理大小
    enable_pro: bool = True           # 启用Tushare Pro
    default_adj: str = 'qfq'          # 默认复权方式
    
    # API限流配置
    api_call_interval: float = 0.15    # API调用间隔(秒) - 比原项目更保守
    quota_reset_hour: int = 0         # 配额重置小时
    
    # 数据质量配置
    min_data_points: int = 10         # 最小数据点数量
    max_missing_ratio: float = 0.1    # 最大缺失数据比例
    
    # 缓存配置
    cache_expire_hours: int = 24      # 缓存过期时间
    enable_disk_cache: bool = True    # 启用磁盘缓存


class APIQuotaManager:
    """API配额管理器 - 继承原项目设计并增强"""
    
    def __init__(self, limit: int = 500, interval_seconds: float = 0.15):
        self.limit = limit
        self.interval_seconds = interval_seconds
        
        # 日配额管理
        self.daily_used = 0
        self.last_reset_date = None
        
        # 分钟级限流管理
        self.minute_calls = []
        self.last_call_time = 0.0
        
        # 统计信息
        self.total_calls = 0
        self.rejected_calls = 0
        
        self.logger = logging.getLogger(f"{__name__}.APIQuotaManager")
    
    async def acquire(self) -> bool:
        """获取API调用许可 - 异步版本"""
        current_time = time.time()
        current_date = datetime.now().strftime('%Y-%m-%d')
        
        # 检查日配额重置
        if self.last_reset_date != current_date:
            self._reset_daily_quota(current_date)
        
        # 检查日配额
        if self.daily_used >= self.limit:
            self.rejected_calls += 1
            self.logger.warning(f"Daily quota exceeded: {self.daily_used}/{self.limit}")
            return False
        
        # 检查分钟级限流
        await self._enforce_rate_limit(current_time)
        
        # 记录调用
        self.daily_used += 1
        self.total_calls += 1
        self.minute_calls.append(current_time)
        self.last_call_time = current_time
        
        return True
    
    def _reset_daily_quota(self, current_date: str) -> None:
        """重置日配额"""
        self.daily_used = 0
        self.last_reset_date = current_date
        self.logger.info(f"Daily quota reset for {current_date}")
    
    async def _enforce_rate_limit(self, current_time: float) -> None:
        """强制执行限流"""
        # 清理过期的分钟级调用记录
        cutoff_time = current_time - 60
        self.minute_calls = [t for t in self.minute_calls if t > cutoff_time]
        
        # 检查分钟级限流（保守估计每分钟最多400次）
        if len(self.minute_calls) >= 400:
            wait_time = 60 - (current_time - min(self.minute_calls))
            if wait_time > 0:
                self.logger.info(f"Rate limiting: waiting {wait_time:.2f} seconds")
                await asyncio.sleep(wait_time)
        
        # 检查调用间隔
        time_since_last = current_time - self.last_call_time
        if time_since_last < self.interval_seconds:
            wait_time = self.interval_seconds - time_since_last
            await asyncio.sleep(wait_time)
    
    def get_status(self) -> Dict[str, Any]:
        """获取配额状态"""
        current_date = datetime.now().strftime('%Y-%m-%d')
        if self.last_reset_date != current_date:
            self._reset_daily_quota(current_date)
        
        return {
            'daily_used': self.daily_used,
            'daily_limit': self.limit,
            'daily_remaining': max(0, self.limit - self.daily_used),
            'minute_calls': len([t for t in self.minute_calls if time.time() - t < 60]),
            'total_calls': self.total_calls,
            'rejected_calls': self.rejected_calls,
            'last_reset_date': self.last_reset_date
        }


class EnhancedTushareEngine(EnhancedBaseEngine):
    """
    增强版Tushare数据引擎
    
    融合特性:
    1. 保留原项目所有Tushare数据获取能力
    2. 智能API配额管理和自适应限流
    3. 适配五层架构异步处理框架
    4. 增强数据质量控制和验证
    5. 支持多存储层智能路由
    """
    
    def __init__(self, name: str, config: TushareConfig):
        super().__init__(name, config)
        self.tushare_config = config
        
        # Tushare客户端
        self.ts_pro = None
        
        # API配额管理器
        self.quota_manager = APIQuotaManager(
            limit=config.api_quota_limit,
            interval_seconds=config.api_call_interval
        )
        
        # 数据缓存
        self.cache = {
            'stock_basic': None,
            'trade_cal': None,
            'cache_timestamps': {}
        }
        
        # 性能统计 - 继承原项目设计
        self.performance_stats = {
            'api_calls': 0,
            'successful_downloads': 0,
            'failed_downloads': 0,
            'total_records': 0,
            'avg_response_time': 0.0,
            'last_download': None,
            'cache_hits': 0
        }
        
        # 数据质量统计
        self.quality_stats = {
            'total_validations': 0,
            'passed_validations': 0,
            'data_quality_score': 0.0
        }
        
        self.logger = logging.getLogger(f"{__name__}.{name}")
    
    async def _initialize_engine(self) -> None:
        """初始化Tushare引擎"""
        if not TUSHARE_AVAILABLE:
            raise RuntimeError("Tushare library is not available")
        
        if not self.tushare_config.token:
            raise ValueError("Tushare token is required")
        
        try:
            # 设置Tushare token
            ts.set_token(self.tushare_config.token)
            
            # 初始化Tushare Pro客户端
            self.ts_pro = ts.pro_api(self.tushare_config.token)
            
            # 测试连接
            await self._test_connection()
            
            # 预加载基础数据
            await self._preload_basic_data()
            
            self.logger.info("Tushare engine initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Tushare engine initialization failed: {e}")
            raise
    
    async def _test_connection(self) -> None:
        """测试Tushare连接"""
        if not await self.quota_manager.acquire():
            raise RuntimeError("No API quota available for connection test")
        
        try:
            # 异步执行测试查询
            loop = asyncio.get_event_loop()
            test_data = await loop.run_in_executor(
                None, 
                lambda: self.ts_pro.daily(ts_code='000001.SZ', start_date='20230101', end_date='20230102')
            )
            
            if test_data is None or test_data.empty:
                raise RuntimeError("Tushare connection test returned no data")
            
            self.performance_stats['api_calls'] += 1
            self.logger.info("Tushare connection test successful")
            
        except Exception as e:
            self.performance_stats['failed_downloads'] += 1
            raise RuntimeError(f"Tushare connection test failed: {e}")
    
    async def _preload_basic_data(self) -> None:
        """预加载基础数据"""
        try:
            # 预加载股票基础信息
            await self._load_stock_basic()
            
            # 预加载交易日历（最近1年）
            await self._load_trade_calendar()
            
            self.logger.info("Basic data preloading completed")
            
        except Exception as e:
            self.logger.warning(f"Basic data preloading failed: {e}")
    
    async def _load_stock_basic(self) -> None:
        """加载股票基础信息"""
        cache_key = 'stock_basic'
        
        # 检查缓存
        if self._is_cache_valid(cache_key):
            self.performance_stats['cache_hits'] += 1
            return
        
        if not await self.quota_manager.acquire():
            self.logger.warning("No quota for stock basic data loading")
            return
        
        try:
            loop = asyncio.get_event_loop()
            stock_basic = await loop.run_in_executor(
                None,
                lambda: self.ts_pro.stock_basic(exchange='', list_status='L')
            )
            
            if stock_basic is not None and not stock_basic.empty:
                self.cache[cache_key] = stock_basic
                self.cache['cache_timestamps'][cache_key] = datetime.now()
                self.performance_stats['api_calls'] += 1
                self.performance_stats['successful_downloads'] += 1
                self.performance_stats['total_records'] += len(stock_basic)
                
                self.logger.info(f"Loaded {len(stock_basic)} stock basic records")
            
        except Exception as e:
            self.performance_stats['failed_downloads'] += 1
            self.logger.error(f"Failed to load stock basic data: {e}")
    
    async def _load_trade_calendar(self) -> None:
        """加载交易日历"""
        cache_key = 'trade_cal'
        
        if self._is_cache_valid(cache_key):
            self.performance_stats['cache_hits'] += 1
            return
        
        if not await self.quota_manager.acquire():
            self.logger.warning("No quota for trade calendar loading")
            return
        
        try:
            start_date = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')
            end_date = (datetime.now() + timedelta(days=30)).strftime('%Y%m%d')
            
            loop = asyncio.get_event_loop()
            trade_cal = await loop.run_in_executor(
                None,
                lambda: self.ts_pro.trade_cal(exchange='SSE', start_date=start_date, end_date=end_date)
            )
            
            if trade_cal is not None and not trade_cal.empty:
                self.cache[cache_key] = trade_cal
                self.cache['cache_timestamps'][cache_key] = datetime.now()
                self.performance_stats['api_calls'] += 1
                self.performance_stats['successful_downloads'] += 1
                
                self.logger.info(f"Loaded {len(trade_cal)} trade calendar records")
            
        except Exception as e:
            self.performance_stats['failed_downloads'] += 1
            self.logger.error(f"Failed to load trade calendar: {e}")
    
    def _is_cache_valid(self, cache_key: str) -> bool:
        """检查缓存是否有效"""
        if cache_key not in self.cache or self.cache[cache_key] is None:
            return False
        
        timestamp = self.cache['cache_timestamps'].get(cache_key)
        if not timestamp:
            return False
        
        age_hours = (datetime.now() - timestamp).total_seconds() / 3600
        return age_hours < self.tushare_config.cache_expire_hours
    
    async def _fetch_data_impl(self, request: MarketDataRequest) -> Dict[str, Any]:
        """获取数据实现 - 主要数据获取接口"""
        start_time = datetime.now()
        
        try:
            # 根据请求类型路由到具体方法
            data = await self._route_data_request(request)
            
            # 数据质量验证
            quality_score = await self._validate_data_quality(data)
            
            # 更新性能统计
            processing_time = (datetime.now() - start_time).total_seconds() * 1000
            self._update_performance_stats(processing_time, len(data) if isinstance(data, (list, dict)) else 0)
            
            # 返回标准格式数据
            return {
                'source': 'tushare',
                'data': data,
                'metadata': {
                    'request_id': getattr(request, 'request_id', None),
                    'symbols': request.symbols,
                    'frequency': request.frequency.value if hasattr(request.frequency, 'value') else str(request.frequency),
                    'start_date': request.start_date,
                    'end_date': request.end_date,
                    'quality_score': quality_score,
                    'processing_time_ms': processing_time,
                    'api_quota_status': self.quota_manager.get_status()
                }
            }
            
        except Exception as e:
            self.performance_stats['failed_downloads'] += 1
            self.logger.error(f"Data fetch failed: {e}")
            raise
    
    async def _route_data_request(self, request: MarketDataRequest) -> Union[List, Dict, pd.DataFrame]:
        """路由数据请求到具体处理方法"""
        frequency = request.frequency
        
        # 根据频率路由
        if frequency == DataFrequency.DAY_1:
            return await self._fetch_daily_data(request)
        elif frequency in [DataFrequency.MINUTE_1, DataFrequency.MINUTE_5]:
            return await self._fetch_minute_data(request)
        else:
            # 默认获取日线数据
            return await self._fetch_daily_data(request)
    
    async def _fetch_daily_data(self, request: MarketDataRequest) -> List[Dict]:
        """获取日线数据 - 核心方法"""
        results = []
        
        # 批量处理股票
        symbol_batches = self._create_symbol_batches(request.symbols)
        
        for batch in symbol_batches:
            batch_results = await self._fetch_daily_batch(
                batch, 
                request.start_date, 
                request.end_date
            )
            results.extend(batch_results)
            
            # 批次间延迟，避免触发限流
            if len(symbol_batches) > 1:
                await asyncio.sleep(0.1)
        
        return results
    
    async def _fetch_daily_batch(self, symbols: List[str], start_date: str, end_date: str) -> List[Dict]:
        """批量获取日线数据"""
        batch_results = []
        
        for symbol in symbols:
            if not await self.quota_manager.acquire():
                self.logger.warning(f"Quota exhausted, skipping {symbol}")
                break
            
            try:
                # 转换股票代码格式
                ts_code = self._convert_symbol_format(symbol)
                
                # 异步执行Tushare API调用
                loop = asyncio.get_event_loop()
                df = await loop.run_in_executor(
                    None,
                    lambda: self.ts_pro.daily(
                        ts_code=ts_code,
                        start_date=start_date.replace('-', ''),
                        end_date=end_date.replace('-', ''),
                        adj=self.tushare_config.default_adj
                    )
                )
                
                if df is not None and not df.empty:
                    # 转换为标准格式
                    records = self._convert_daily_data_format(df, symbol)
                    batch_results.extend(records)
                    
                    self.performance_stats['successful_downloads'] += 1
                    self.performance_stats['total_records'] += len(records)
                else:
                    self.logger.warning(f"No data returned for {symbol}")
                
                self.performance_stats['api_calls'] += 1
                
            except Exception as e:
                self.performance_stats['failed_downloads'] += 1
                self.logger.error(f"Failed to fetch daily data for {symbol}: {e}")
                continue
        
        return batch_results
    
    async def _fetch_minute_data(self, request: MarketDataRequest) -> List[Dict]:
        """获取分钟数据"""
        # 分钟数据需要更高权限，这里实现基础版本
        results = []
        
        for symbol in request.symbols[:5]:  # 限制数量避免配额消耗过快
            if not await self.quota_manager.acquire():
                break
            
            try:
                ts_code = self._convert_symbol_format(symbol)
                
                # 获取最近的分钟数据
                loop = asyncio.get_event_loop()
                df = await loop.run_in_executor(
                    None,
                    lambda: self.ts_pro.daily(  # 暂时用日线代替分钟线
                        ts_code=ts_code,
                        start_date=request.start_date.replace('-', ''),
                        end_date=request.end_date.replace('-', '')
                    )
                )
                
                if df is not None and not df.empty:
                    records = self._convert_daily_data_format(df, symbol)
                    results.extend(records)
                
                self.performance_stats['api_calls'] += 1
                
            except Exception as e:
                self.logger.error(f"Failed to fetch minute data for {symbol}: {e}")
                continue
        
        return results
    
    def _create_symbol_batches(self, symbols: List[str]) -> List[List[str]]:
        """创建股票批次"""
        batch_size = self.tushare_config.batch_size
        return [symbols[i:i + batch_size] for i in range(0, len(symbols), batch_size)]
    
    def _convert_symbol_format(self, symbol: str) -> str:
        """转换股票代码格式"""
        # 将标准格式 000001.SZ 转换为Tushare格式 000001.SZ
        if '.' in symbol:
            code, market = symbol.split('.')
            if market.upper() in ['SZ', 'SH']:
                return f"{code}.{market.upper()}"
        
        # 如果没有市场后缀，尝试智能判断
        if symbol.startswith('00') or symbol.startswith('30'):
            return f"{symbol}.SZ"
        elif symbol.startswith('60') or symbol.startswith('68'):
            return f"{symbol}.SH"
        
        return symbol
    
    def _convert_daily_data_format(self, df: pd.DataFrame, original_symbol: str) -> List[Dict]:
        """转换日线数据格式"""
        records = []
        
        for _, row in df.iterrows():
            record = {
                'symbol': original_symbol,
                'trade_date': row['trade_date'],
                'open': float(row['open']) if pd.notna(row['open']) else None,
                'high': float(row['high']) if pd.notna(row['high']) else None,
                'low': float(row['low']) if pd.notna(row['low']) else None,
                'close': float(row['close']) if pd.notna(row['close']) else None,
                'volume': int(row['vol']) if pd.notna(row['vol']) else None,
                'amount': float(row['amount']) * 1000 if pd.notna(row['amount']) else None,  # 转换为元
                'pct_chg': float(row['pct_chg']) if pd.notna(row['pct_chg']) else None,
                'pre_close': float(row['pre_close']) if pd.notna(row['pre_close']) else None
            }
            records.append(record)
        
        return records
    
    async def _validate_data_quality(self, data: Any) -> float:
        """数据质量验证 - 增强版"""
        self.quality_stats['total_validations'] += 1
        
        if not data:
            return 0.0
        
        try:
            quality_score = 1.0
            
            # 基础数据检查
            if isinstance(data, list) and len(data) == 0:
                return 0.0
            
            if isinstance(data, list) and len(data) > 0:
                # 检查数据完整性
                sample_record = data[0]
                required_fields = ['symbol', 'open', 'high', 'low', 'close']
                
                missing_fields = 0
                for field in required_fields:
                    if field not in sample_record or sample_record[field] is None:
                        missing_fields += 1
                
                # 计算完整性分数
                completeness_score = 1.0 - (missing_fields / len(required_fields))
                quality_score *= completeness_score
                
                # 检查数据点数量
                if len(data) < self.tushare_config.min_data_points:
                    quality_score *= 0.8
                
                # 检查价格数据合理性
                for record in data[:10]:  # 检查前10条记录
                    if record.get('high') and record.get('low'):
                        if record['high'] < record['low']:
                            quality_score *= 0.9
                    
                    if record.get('open') and record.get('close'):
                        price_change = abs(record['close'] - record['open']) / record['open']
                        if price_change > 0.2:  # 单日涨跌幅超过20%需要注意
                            quality_score *= 0.95
            
            # 更新质量统计
            if quality_score >= 0.8:
                self.quality_stats['passed_validations'] += 1
            
            # 更新平均质量分数
            total_validations = self.quality_stats['total_validations']
            current_avg = self.quality_stats['data_quality_score']
            self.quality_stats['data_quality_score'] = (
                (current_avg * (total_validations - 1) + quality_score) / total_validations
            )
            
            return quality_score
            
        except Exception as e:
            self.logger.error(f"Data quality validation failed: {e}")
            return 0.5
    
    def _update_performance_stats(self, processing_time_ms: float, record_count: int) -> None:
        """更新性能统计"""
        # 更新平均响应时间
        total_downloads = self.performance_stats['successful_downloads'] + self.performance_stats['failed_downloads']
        if total_downloads > 0:
            current_avg = self.performance_stats['avg_response_time']
            self.performance_stats['avg_response_time'] = (
                (current_avg * (total_downloads - 1) + processing_time_ms) / total_downloads
            )
        
        # 更新最后下载时间
        self.performance_stats['last_download'] = datetime.now().isoformat()
    
    async def fetch_stock_basic_info(self, symbols: List[str] = None) -> Dict[str, Any]:
        """获取股票基础信息 - 专用方法"""
        # 确保基础数据已加载
        await self._load_stock_basic()
        
        basic_data = self.cache.get('stock_basic')
        if basic_data is None or basic_data.empty:
            return {'data': [], 'error': 'No stock basic data available'}
        
        # 如果指定了股票列表，过滤数据
        if symbols:
            ts_codes = [self._convert_symbol_format(symbol) for symbol in symbols]
            filtered_data = basic_data[basic_data['ts_code'].isin(ts_codes)]
        else:
            filtered_data = basic_data
        
        # 转换格式
        results = []
        for _, row in filtered_data.iterrows():
            record = {
                'symbol': row['ts_code'],
                'name': row['name'],
                'area': row['area'],
                'industry': row['industry'],
                'market': row['market'],
                'list_date': row['list_date']
            }
            results.append(record)
        
        return {
            'data': results,
            'count': len(results),
            'source': 'tushare_basic'
        }
    
    def get_enhanced_status(self) -> Dict[str, Any]:
        """获取增强状态信息"""
        base_status = self.get_status()
        
        # 添加Tushare特定信息
        tushare_status = {
            'tushare_config': {
                'token_configured': bool(self.tushare_config.token),
                'api_quota_limit': self.tushare_config.api_quota_limit,
                'batch_size': self.tushare_config.batch_size,
                'default_adj': self.tushare_config.default_adj
            },
            'quota_manager': self.quota_manager.get_status(),
            'performance_stats': self.performance_stats.copy(),
            'quality_stats': self.quality_stats.copy(),
            'cache_status': {
                'stock_basic_cached': self._is_cache_valid('stock_basic'),
                'trade_cal_cached': self._is_cache_valid('trade_cal'),
                'cache_timestamps': {
                    k: v.isoformat() if isinstance(v, datetime) else str(v)
                    for k, v in self.cache['cache_timestamps'].items()
                }
            }
        }
        
        # 合并状态信息
        base_status.update(tushare_status)
        return base_status
    
    async def cleanup(self) -> None:
        """清理资源"""
        try:
            # 清理缓存
            self.cache.clear()
            
            # 重置统计信息
            self.performance_stats = {
                'api_calls': 0,
                'successful_downloads': 0,
                'failed_downloads': 0,
                'total_records': 0,
                'avg_response_time': 0.0,
                'last_download': None,
                'cache_hits': 0
            }
            
            self.logger.info("Enhanced Tushare Engine cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Cleanup failed: {e}")
        
        await super().stop()