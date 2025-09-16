"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: Tushare数据客户端实现
Dependencies: tushare、pandas、asyncio、base_adapter
Status: Development

Description:
    Tushare数据源客户端实现，提供专业级A股数据获取能力。
    支持股票、基金、期货等多类型数据，需要Token认证，
    具备配额管理和限流控制。

Change History:
- v1.0 (2025-08-28): 初始版本，实现Tushare客户端核心功能
"""

import asyncio
import logging
import time
from datetime import datetime, date, timedelta
from typing import Any, Dict, List, Optional, Union
from decimal import Decimal
import pandas as pd
from collections import deque
from dataclasses import dataclass

try:
    import tushare as ts
    TUSHARE_AVAILABLE = True
except ImportError:
    TUSHARE_AVAILABLE = False
    ts = None

from L_ADAPTER.base.services.base_adapter import BaseAdapter
from L_ADAPTER.base.interfaces.data_source_interface import IDataSourceAdapter
from L_ADAPTER.base.models.data_schemas import (
    StandardStockData,
    StandardKlineData,
    StandardFinancial,
    DataSource
)
from L_ADAPTER.base.models.response_models import DataResponse, HealthResponse
from L_ADAPTER.base.models.adapter_models import (
    AdapterConfig,
    AdapterType,
    HealthStatus,
    HealthLevel
)
from L_ADAPTER.base.exceptions.adapter_exceptions import (
    AdapterError,
    AuthenticationError,
    QuotaExceededError,
    RateLimitExceededError,
    ServiceUnavailableError,
    DataNotFoundError,
    UnsupportedOperationError
)

# 导入财务数据专用客户端
from L_ADAPTER.data_adapters.tushare_adapter.services.financial_data_client import TushareFinancialClient

logger = logging.getLogger(__name__)


@dataclass
class QuotaInfo:
    """配额信息"""
    daily_limit: int
    used_today: int
    reset_time: datetime
    
    @property
    def remaining(self) -> int:
        return max(0, self.daily_limit - self.used_today)
    
    @property
    def usage_rate(self) -> float:
        return self.used_today / self.daily_limit if self.daily_limit > 0 else 0.0


class TushareClient(BaseAdapter, IDataSourceAdapter):
    """Tushare数据源客户端
    
    提供Tushare专业数据的标准化访问能力：
    - 基于用户2000积分优势的财务数据获取
    - 专业级股票基础信息和行情数据
    - 需要Token认证和积分权限
    - 支持配额管理和限流控制
    - 提供高质量的基本面和行情数据
    - 支持期货、基金等多类型数据
    
    特点：
    - 数据质量高，更新及时
    - 需要付费或积分获取高级功能
    - API调用有频率和配额限制
    - 支持机构级数据服务
    """
    
    def __init__(self, config: AdapterConfig):
        """初始化Tushare客户端
        
        Args:
            config: 适配器配置，必须包含token
        """
        super().__init__(config)
        
        # Tushare特定配置
        self.token = config.custom_params.get('token')
        if not self.token:
            raise ValueError("Tushare Token不能为空")
        
        # 配额和限流管理 - 基于用户2000积分配置
        self.daily_quota = config.quota_limit or 2000  # 用户2000积分优势配置
        self.rate_limit = config.rate_limit or 200  # 每分钟请求数
        self.quota_info = QuotaInfo(
            daily_limit=self.daily_quota,
            used_today=0,
            reset_time=self._get_next_reset_time()
        )
        
        # 请求历史记录（用于限流）
        self._request_history = deque(maxlen=self.rate_limit)
        
        # Tushare Pro API客户端
        self.pro_api = None
        
        # 财务数据专用客户端 - 基于2000积分优势
        self.financial_client: Optional[TushareFinancialClient] = None
        
        # 支持的数据类型 - 基于2000积分优势增强
        self._supported_data_types = [
            'stock_basic',      # 股票列表
            'daily',           # 日线行情
            'weekly',          # 周线行情 
            'monthly',         # 月线行情
            'income',          # 利润表
            'balancesheet',    # 资产负债表
            'cashflow',        # 现金流量表
            'fina_indicator',  # 财务指标
            'daily_basic',     # 每日基础数据(估值指标)
            'index_basic',     # 指数基本信息
            'fund_basic',      # 基金基本信息
            'comprehensive_financial'  # 综合财务数据(新增)
        ]
        
        self.logger.info(f"Tushare适配器初始化完成, Token: {self.token[:8]}****")
    
    # ============ 生命周期管理 ============
    
    async def _do_initialize(self) -> None:
        """Tushare适配器初始化"""
        if not TUSHARE_AVAILABLE:
            raise AdapterError("Tushare库未安装，请执行: pip install tushare")
        
        try:
            # 设置Token
            ts.set_token(self.token)
            
            # 初始化Pro API
            self.pro_api = ts.pro_api()
            
            # 初始化财务数据专用客户端
            self.financial_client = TushareFinancialClient(self.token)
            await self.financial_client.initialize()
            
            # 测试连接和Token有效性
            test_data = await self._call_api_with_limits('stock_basic', limit=1)
            
            if test_data.empty:
                raise AuthenticationError("Token", self.config.name, "API调用返回空数据")
            
            self.logger.info("Tushare连接和Token验证成功")
            
        except Exception as e:
            raise AdapterError(f"Tushare初始化失败: {e}") from e
    
    async def _do_health_check(self) -> Dict[str, Any]:
        """Tushare健康检查"""
        try:
            start_time = time.time()
            
            # 快速API调用测试
            test_data = await self._call_api_with_limits(
                'trade_cal',
                start_date=datetime.now().strftime('%Y%m%d'),
                end_date=datetime.now().strftime('%Y%m%d')
            )
            
            response_time = (time.time() - start_time) * 1000
            
            if test_data is None:
                return {
                    'is_healthy': False,
                    'level': HealthLevel.CRITICAL,
                    'message': 'Tushare API无响应',
                    'details': {'response_time': response_time}
                }
            
            # 检查配额使用情况
            usage_rate = self.quota_info.usage_rate
            
            if usage_rate < 0.8:
                level = HealthLevel.HEALTHY
                message = f"Tushare运行正常，配额使用率 {usage_rate:.1%}"
            elif usage_rate < 0.95:
                level = HealthLevel.WARNING
                message = f"Tushare配额即将用尽，使用率 {usage_rate:.1%}"
            else:
                level = HealthLevel.CRITICAL
                message = f"Tushare配额严重不足，使用率 {usage_rate:.1%}"
            
            return {
                'is_healthy': level != HealthLevel.CRITICAL,
                'level': level,
                'message': message,
                'details': {
                    'response_time': response_time,
                    'quota_used': self.quota_info.used_today,
                    'quota_limit': self.quota_info.daily_limit,
                    'quota_remaining': self.quota_info.remaining,
                    'reset_time': self.quota_info.reset_time.isoformat()
                }
            }
            
        except Exception as e:
            return {
                'is_healthy': False,
                'level': HealthLevel.CRITICAL,
                'message': f'Tushare健康检查失败: {e}',
                'details': {'error': str(e)}
            }
    
    # ============ 限流和配额管理 ============
    
    async def _check_rate_limit(self) -> None:
        """检查限流限制"""
        now = time.time()
        
        # 清理1分钟前的请求记录
        cutoff_time = now - 60
        while self._request_history and self._request_history[0] < cutoff_time:
            self._request_history.popleft()
        
        # 检查是否超过限流
        if len(self._request_history) >= self.rate_limit:
            wait_time = 60 - (now - self._request_history[0])
            raise RateLimitExceededError(
                limit=self.rate_limit,
                current_rate=len(self._request_history),
                adapter_name=self.config.name,
                retry_after=int(wait_time)
            )
        
        # 记录新请求
        self._request_history.append(now)
    
    async def _check_quota_limit(self) -> None:
        """检查配额限制"""
        # 检查是否需要重置配额
        if datetime.now() >= self.quota_info.reset_time:
            self.quota_info.used_today = 0
            self.quota_info.reset_time = self._get_next_reset_time()
            self.logger.info("Tushare配额已重置")
        
        # 检查配额是否足够
        if self.quota_info.used_today >= self.quota_info.daily_limit:
            raise QuotaExceededError(
                quota_type="daily",
                limit=self.quota_info.daily_limit,
                used=self.quota_info.used_today,
                adapter_name=self.config.name,
                reset_time=self.quota_info.reset_time
            )
    
    def _get_next_reset_time(self) -> datetime:
        """获取下次配额重置时间(每日凌晨)"""
        tomorrow = datetime.now().date() + timedelta(days=1)
        return datetime.combine(tomorrow, datetime.min.time())
    
    # ============ API调用封装 ============
    
    async def _call_api_with_limits(self, api_name: str, **kwargs) -> pd.DataFrame:
        """带限流和配额检查的API调用
        
        Args:
            api_name: API函数名
            **kwargs: API参数
            
        Returns:
            pd.DataFrame: API返回数据
        """
        # 检查限流
        await self._check_rate_limit()
        
        # 检查配额
        await self._check_quota_limit()
        
        try:
            # 获取API函数
            api_func = getattr(self.pro_api, api_name)
            
            # 异步执行API调用
            result = await self._run_sync_in_executor(api_func, **kwargs)
            
            # 更新配额使用
            self.quota_info.used_today += 1
            
            return result
            
        except Exception as e:
            self.logger.error(f"Tushare API调用失败: {api_name}, 参数: {kwargs}, 错误: {e}")
            raise
    
    # ============ 数据获取接口实现 ============
    
    async def get_stock_list(self, market: Optional[str] = None) -> DataResponse[StandardStockData]:
        """获取股票列表"""
        try:
            self.logger.info(f"获取股票列表: 市场={market}")
            
            # 调用Tushare API
            params = {'list_status': 'L'}  # 上市状态
            if market:
                params['exchange'] = market
            
            stock_basic = await self._call_api_with_limits('stock_basic', **params)
            
            # 转换数据格式
            converted_data = []
            for _, row in stock_basic.iterrows():
                try:
                    stock_data = StandardStockData(
                        source=DataSource.TUSHARE,
                        timestamp=datetime.now(),
                        symbol=row['ts_code'],
                        name=row['name'],
                        industry=row.get('industry', ''),
                        market_type='stock',
                        # 基础信息不包含价格，需要单独获取
                        open=Decimal('0'), high=Decimal('0'),
                        low=Decimal('0'), close=Decimal('0'),
                        volume=0
                    )
                    converted_data.append(stock_data)
                except Exception as e:
                    self.logger.warning(f"跳过无效股票: {row['ts_code']}, 错误: {e}")
                    continue
            
            return DataResponse[StandardStockData](
                status="success",
                success=True,
                data=converted_data,
                count=len(converted_data),
                request_id=f"tushare_stock_list_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_error(e, "get_stock_list", {"market": market})
            raise
    
    async def get_stock_kline(self, 
                            symbol: str,
                            period: str = "1d",
                            start_date: Optional[date] = None,
                            end_date: Optional[date] = None,
                            adjust: str = "qfq") -> DataResponse[StandardKlineData]:
        """获取K线数据"""
        try:
            self.logger.info(f"获取K线数据: {symbol}, 周期={period}")
            
            # 参数处理
            start_str = start_date.strftime('%Y%m%d') if start_date else '20200101'
            end_str = end_date.strftime('%Y%m%d') if end_date else datetime.now().strftime('%Y%m%d')
            
            # 根据周期选择API
            if period == '1d':
                # 日线数据
                hist_data = await self._call_api_with_limits(
                    'daily',
                    ts_code=symbol,
                    start_date=start_str,
                    end_date=end_str
                )
            elif period == '1w':
                # 周线数据
                hist_data = await self._call_api_with_limits(
                    'weekly',
                    ts_code=symbol,
                    start_date=start_str,
                    end_date=end_str
                )
            elif period == '1M':
                # 月线数据
                hist_data = await self._call_api_with_limits(
                    'monthly',
                    ts_code=symbol,
                    start_date=start_str,
                    end_date=end_str
                )
            else:
                raise UnsupportedOperationError(f"Tushare不支持{period}级别数据")
            
            if hist_data.empty:
                return DataResponse[StandardKlineData](
                    status="success",
                    success=True,
                    data=[],
                    count=0,
                    request_id=f"tushare_kline_{symbol}_{datetime.now().isoformat()}",
                    adapter_name=self.config.name,
                    timestamp=datetime.now(),
                    processing_time=0.0
                )
            
            # 转换数据格式
            kline_data = []
            for _, row in hist_data.iterrows():
                try:
                    kline = StandardKlineData(
                        source=DataSource.TUSHARE,
                        timestamp=pd.to_datetime(row['trade_date']).to_pydatetime(),
                        symbol=symbol,
                        period=period,
                        open=Decimal(str(row['open'])),
                        high=Decimal(str(row['high'])),
                        low=Decimal(str(row['low'])),
                        close=Decimal(str(row['close'])),
                        volume=int(row['vol'] * 100),  # Tushare单位是手，转为股
                        amount=Decimal(str(row['amount'])) * 1000 if 'amount' in row else None  # 转为元
                    )
                    kline_data.append(kline)
                except Exception as e:
                    self.logger.warning(f"跳过无效K线数据: {row['trade_date']}, 错误: {e}")
                    continue
            
            # 按时间排序
            kline_data.sort(key=lambda x: x.timestamp)
            
            return DataResponse[StandardKlineData](
                status="success",
                success=True,
                data=kline_data,
                count=len(kline_data),
                request_id=f"tushare_kline_{symbol}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_error(e, "get_stock_kline", {
                "symbol": symbol, "period": period
            })
            raise
    
    async def get_financial_data(self, 
                               symbol: str,
                               report_period: Optional[date] = None) -> DataResponse[StandardFinancial]:
        """获取财务数据"""
        try:
            self.logger.info(f"获取财务数据: {symbol}")
            
            # 参数处理
            if report_period:
                period_str = report_period.strftime('%Y%m%d')
            else:
                # 获取最近的报告期
                period_str = None
            
            # 获取财务指标
            fina_data = await self._call_api_with_limits(
                'fina_indicator',
                ts_code=symbol,
                period=period_str
            )
            
            if fina_data.empty:
                raise DataNotFoundError("financial_data", {"symbol": symbol})
            
            # 取最新数据
            latest_data = fina_data.iloc[0]
            
            financial = StandardFinancial(
                source=DataSource.TUSHARE,
                timestamp=datetime.now(),
                symbol=symbol,
                report_period=pd.to_datetime(latest_data['end_date']).date(),
                report_type=self._get_report_type(latest_data['end_date']),
                revenue=Decimal(str(latest_data.get('revenue', 0))) if latest_data.get('revenue') else None,
                net_profit=Decimal(str(latest_data.get('n_income', 0))) if latest_data.get('n_income') else None,
                eps=Decimal(str(latest_data.get('basic_eps', 0))) if latest_data.get('basic_eps') else None,
                roe=float(latest_data.get('roe', 0)) if latest_data.get('roe') else None,
                total_assets=Decimal(str(latest_data.get('total_assets', 0))) if latest_data.get('total_assets') else None
            )
            
            return DataResponse[StandardFinancial](
                status="success",
                success=True,
                data=financial,
                count=1,
                request_id=f"tushare_financial_{symbol}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_error(e, "get_financial_data", {"symbol": symbol})
            raise
    
    # ============ 增强财务数据接口 (基于2000积分优势) ============
    
    async def get_comprehensive_financial_data(self,
                                             symbol: str,
                                             period: Optional[str] = None) -> DataResponse[Dict]:
        """获取综合财务数据 (基于财务专用客户端)
        
        Args:
            symbol: 股票代码
            period: 报告期 (YYYYMMDD格式)
            
        Returns:
            DataResponse[Dict]: 包含财务指标、利润表、资产负债表的综合数据
        """
        if not self.financial_client:
            raise AdapterError("财务数据客户端未初始化")
        
        try:
            self.logger.info(f"获取综合财务数据: {symbol}, 期间={period}")
            
            # 并行获取多种财务数据
            financial_indicators = await self.financial_client.get_financial_indicators(symbol, period)
            income_statement = await self.financial_client.get_income_statement(symbol, period)
            balance_sheet = await self.financial_client.get_balance_sheet(symbol, period)
            
            # 整合数据
            comprehensive_data = {
                'symbol': symbol,
                'period': period,
                'financial_indicators': financial_indicators.data,
                'income_statement': income_statement.data,
                'balance_sheet': balance_sheet.data,
                'data_source': DataSource.TUSHARE.value,
                'timestamp': datetime.now().isoformat()
            }
            
            # 同步配额使用情况
            if hasattr(self.financial_client, 'quota_used_today'):
                self.quota_info.used_today += self.financial_client.quota_used_today
            
            return DataResponse[Dict](
                status="success",
                success=True,
                data=comprehensive_data,
                count=1,
                request_id=f"tushare_comprehensive_financial_{symbol}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_error(e, "get_comprehensive_financial_data", {"symbol": symbol})
            raise
    
    async def get_daily_basic_data(self,
                                 symbol: Optional[str] = None,
                                 trade_date: Optional[str] = None) -> DataResponse[Dict]:
        """获取每日基础数据 - 估值指标"""
        if not self.financial_client:
            raise AdapterError("财务数据客户端未初始化")
        
        try:
            return await self.financial_client.get_daily_basic(symbol, trade_date)
        except Exception as e:
            await self._handle_error(e, "get_daily_basic_data", {
                "symbol": symbol, "trade_date": trade_date
            })
            raise
    
    # ============ 接口能力查询 ============
    
    async def get_supported_markets(self) -> List[str]:
        """获取支持的市场列表"""
        return ['SSE', 'SZSE', 'BSE']  # 沪深北交所
    
    async def get_supported_data_types(self) -> List[str]:
        """获取支持的数据类型"""
        return self._supported_data_types.copy()
    
    # ============ 工具方法 ============
    
    def _get_report_type(self, end_date: str) -> str:
        """根据结束日期判断报告类型"""
        month = int(end_date[4:6])
        if month == 12:
            return "年报"
        elif month == 6:
            return "中报"
        elif month == 3:
            return "一季报"
        elif month == 9:
            return "三季报"
        else:
            return "其他"
    
    async def get_quota_info(self) -> Dict[str, Any]:
        """获取配额使用信息 - 整合财务客户端配额"""
        financial_quota = 0
        if self.financial_client and hasattr(self.financial_client, 'quota_used_today'):
            financial_quota = self.financial_client.quota_used_today
        
        return {
            'daily_limit': self.quota_info.daily_limit,
            'used_today': self.quota_info.used_today,
            'financial_client_used': financial_quota,
            'total_used': self.quota_info.used_today + financial_quota,
            'remaining': max(0, self.quota_info.daily_limit - (self.quota_info.used_today + financial_quota)),
            'usage_rate': min(1.0, (self.quota_info.used_today + financial_quota) / self.quota_info.daily_limit),
            'reset_time': self.quota_info.reset_time.isoformat(),
            'rate_limit_per_minute': self.rate_limit,
            'is_2000_credits_user': self.quota_info.daily_limit == 2000
        }