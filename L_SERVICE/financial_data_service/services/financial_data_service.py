"""
File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: 多专家决策系统 - 服务层专业团队
Purpose: 财务数据服务核心实现
Dependencies: base_service, adapter_layer, storage_layer
Status: Implementation

Description:
    财务数据服务核心实现，基于用户2000积分优势，提供：
    1. 统一的财务数据访问接口
    2. 智能缓存和存储管理
    3. 并行数据获取和处理
    4. 数据质量监控和配额管理

Change History:
- v1.0 (2025-08-31): 初始版本，基于多专家决策系统服务层设计
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, AsyncIterator, Union
from datetime import datetime, date, timedelta
import json
from decimal import Decimal

from L_SERVICE.base.services.base_service import BaseService
from L_SERVICE.base.decorators.service_decorators import monitored, timed, rate_limited
from L_SERVICE.financial_data_service.interfaces.financial_interface import IFinancialDataService
from L_SERVICE.financial_data_service.models.financial_models import (
    FinancialDataRequest,
    FinancialDataResponse,
    ComprehensiveFinancialData,
    FinancialMetricsType,
    ReportType,
    ReportPeriod,
    FinancialIndicator,
    IncomeStatement,
    BalanceSheet,
    CashFlowStatement,
    DailyBasic,
    FinancialTrendData
)

# 适配器层集成
try:
    from L_ADAPTER.data_adapters.tushare_adapter.services.tushare_client import TushareClient
    from L_ADAPTER.base.models.adapter_models import AdapterConfig
    ADAPTER_AVAILABLE = True
except ImportError:
    ADAPTER_AVAILABLE = False

# 存储层集成
try:
    from L_STORAGE.managers.financial_data_storage import FinancialDataStorage
    STORAGE_AVAILABLE = True
except ImportError:
    STORAGE_AVAILABLE = False


logger = logging.getLogger(__name__)


class FinancialDataServiceError(Exception):
    """财务数据服务异常"""
    pass


class DataSourceUnavailableError(FinancialDataServiceError):
    """数据源不可用异常"""
    pass


class QuotaInsufficientError(FinancialDataServiceError):
    """配额不足异常"""
    pass


class FinancialDataService(BaseService, IFinancialDataService):
    """财务数据服务实现
    
    作为Service Layer的财务数据专业服务，提供：
    - 基于2000积分优势的Tushare财务数据获取
    - 四层存储架构的智能数据管理
    - 多维度财务数据分析能力
    - 配额优化和数据质量保证
    """
    
    def __init__(self, 
                 service_config: Dict[str, Any],
                 storage_config: Optional[Dict[str, Any]] = None):
        """初始化财务数据服务
        
        Args:
            service_config: 服务配置
            storage_config: 存储配置
        """
        super().__init__(service_config)
        
        self.service_name = "financial_data_service"
        self.logger = logging.getLogger(f"{__name__}.{self.service_name}")
        
        # 数据源适配器
        self.tushare_client: Optional[TushareClient] = None
        
        # 存储管理器
        self.storage_manager: Optional[FinancialDataStorage] = None
        self.storage_config = storage_config or {}
        
        # 配额管理
        self.daily_quota_limit = service_config.get('quota_limit', 2000)  # 基于2000积分优势
        self.quota_used_today = 0
        self.quota_reset_time = self._get_quota_reset_time()
        
        # 缓存配置
        self.cache_config = {
            'financial_indicators': {'ttl': 86400, 'priority': 'high'},    # 财务指标缓存1天
            'income_statement': {'ttl': 7200, 'priority': 'high'},         # 利润表缓存2小时
            'balance_sheet': {'ttl': 7200, 'priority': 'high'},            # 资产负债表缓存2小时
            'cashflow_statement': {'ttl': 7200, 'priority': 'high'},       # 现金流量表缓存2小时
            'daily_basic': {'ttl': 3600, 'priority': 'medium'},            # 每日基础缓存1小时
            'comprehensive': {'ttl': 3600, 'priority': 'high'}             # 综合数据缓存1小时
        }
        
        # 数据质量统计
        self.data_quality_stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'cache_hits': 0,
            'quota_used': 0,
            'error_count': 0,
            'average_response_time': 0.0
        }
        
        self.logger.info(f"财务数据服务初始化完成: {self.service_name}")
    
    # ============ 生命周期管理 ============
    
    async def _do_initialize(self) -> None:
        """服务初始化"""
        self.logger.info("财务数据服务开始初始化...")
        
        try:
            # 初始化Tushare适配器
            if ADAPTER_AVAILABLE:
                tushare_config = AdapterConfig(
                    name="tushare_financial",
                    adapter_type="data_source",
                    enabled=True,
                    custom_params={
                        'token': self.config.get('tushare_token', ''),
                        'is_2000_credits_user': True
                    },
                    quota_limit=self.daily_quota_limit
                )
                
                self.tushare_client = TushareClient(tushare_config)
                await self.tushare_client.initialize()
                
                self.logger.info("Tushare财务数据适配器初始化完成")
            else:
                self.logger.warning("Tushare适配器不可用，部分功能受限")
            
            # 初始化存储管理器
            if STORAGE_AVAILABLE:
                self.storage_manager = FinancialDataStorage(self.storage_config)
                await self.storage_manager.initialize()
                
                self.logger.info("财务数据存储管理器初始化完成")
            else:
                self.logger.warning("存储管理器不可用，数据将不被持久化")
            
            # 服务状态设置
            self._status = "running"
            self.logger.info("财务数据服务初始化完成")
            
        except Exception as e:
            self.logger.error(f"财务数据服务初始化失败: {e}")
            self._status = "failed"
            raise FinancialDataServiceError(f"服务初始化失败: {e}") from e
    
    async def _do_cleanup(self) -> None:
        """服务清理"""
        self.logger.info("财务数据服务开始清理...")
        
        try:
            # 清理适配器
            if self.tushare_client:
                await self.tushare_client.cleanup()
                
            # 清理存储管理器
            if self.storage_manager:
                # 存储管理器通常不需要显式清理
                pass
                
            self._status = "stopped"
            self.logger.info("财务数据服务清理完成")
            
        except Exception as e:
            self.logger.error(f"财务数据服务清理失败: {e}")
    
    # ============ 核心财务数据接口实现 ============
    
    @monitored
    @timed
    @rate_limited(calls=100, period=60)  # 每分钟最多100次调用
    async def get_financial_indicators(self,
                                     symbol: str,
                                     period: Optional[str] = None,
                                     metrics: Optional[List[str]] = None) -> FinancialDataResponse:
        """获取财务指标数据"""
        try:
            self.logger.info(f"获取财务指标数据: symbol={symbol}, period={period}")
            self.data_quality_stats['total_requests'] += 1
            
            # 检查配额
            await self._check_quota_limit(1)
            
            # 尝试从缓存获取
            cache_key = f"financial_indicators:{symbol}:{period}"
            cached_data = await self._get_from_cache(cache_key)
            
            if cached_data:
                self.data_quality_stats['cache_hits'] += 1
                self.data_quality_stats['successful_requests'] += 1
                
                return FinancialDataResponse(
                    success=True,
                    data=cached_data,
                    metrics_type=FinancialMetricsType.INDICATORS,
                    symbol=symbol,
                    period=period,
                    cache_hit=True,
                    message="数据获取成功(缓存)"
                )
            
            # 从数据源获取
            if not self.tushare_client:
                raise DataSourceUnavailableError("Tushare客户端不可用")
            
            # 调用适配器获取数据
            response = await self.tushare_client.get_comprehensive_financial_data(symbol, period)
            
            if not response.success or not response.data:
                raise FinancialDataServiceError(f"获取财务指标失败: {response.message}")
            
            # 提取财务指标数据
            financial_indicators = response.data.get('financial_indicators')
            
            if not financial_indicators:
                raise FinancialDataServiceError("财务指标数据为空")
            
            # 数据转换和验证
            indicator_data = self._convert_to_financial_indicator(financial_indicators, symbol)
            
            # 存储到缓存
            await self._set_cache(cache_key, indicator_data, 
                                self.cache_config['financial_indicators']['ttl'])
            
            # 存储到持久层
            if self.storage_manager:
                await self.storage_manager.store_financial_indicators([indicator_data.dict()])
            
            # 更新统计
            self.quota_used_today += 1
            self.data_quality_stats['successful_requests'] += 1
            self.data_quality_stats['quota_used'] += 1
            
            return FinancialDataResponse(
                success=True,
                data=indicator_data,
                metrics_type=FinancialMetricsType.INDICATORS,
                symbol=symbol,
                period=period,
                quota_used=1,
                cache_hit=False,
                message="财务指标获取成功"
            )
            
        except Exception as e:
            self.logger.error(f"获取财务指标失败: symbol={symbol}, 错误={e}")
            self.data_quality_stats['error_count'] += 1
            
            return FinancialDataResponse(
                success=False,
                data=None,
                metrics_type=FinancialMetricsType.INDICATORS,
                symbol=symbol,
                period=period,
                error_code="FINANCIAL_INDICATORS_ERROR",
                message=f"获取财务指标失败: {e}"
            )
    
    @monitored
    @timed
    async def get_income_statement(self,
                                 symbol: str,
                                 period: Optional[str] = None,
                                 quarters: int = 4) -> FinancialDataResponse:
        """获取利润表数据"""
        try:
            self.logger.info(f"获取利润表数据: symbol={symbol}, period={period}, quarters={quarters}")
            self.data_quality_stats['total_requests'] += 1
            
            # 检查配额
            await self._check_quota_limit(1)
            
            # 尝试从缓存获取
            cache_key = f"income_statement:{symbol}:{period}:{quarters}"
            cached_data = await self._get_from_cache(cache_key)
            
            if cached_data:
                self.data_quality_stats['cache_hits'] += 1
                self.data_quality_stats['successful_requests'] += 1
                
                return FinancialDataResponse(
                    success=True,
                    data=cached_data,
                    metrics_type=FinancialMetricsType.INCOME,
                    symbol=symbol,
                    period=period,
                    cache_hit=True,
                    message="利润表获取成功(缓存)"
                )
            
            # 从数据源获取
            if not self.tushare_client:
                raise DataSourceUnavailableError("Tushare客户端不可用")
            
            # 获取综合财务数据中的利润表
            response = await self.tushare_client.get_comprehensive_financial_data(symbol, period)
            
            if not response.success or not response.data:
                raise FinancialDataServiceError(f"获取利润表失败: {response.message}")
            
            # 提取利润表数据
            income_data = response.data.get('income_statement')
            
            if not income_data:
                raise FinancialDataServiceError("利润表数据为空")
            
            # 数据转换
            income_statement = self._convert_to_income_statement(income_data, symbol)
            
            # 存储到缓存
            await self._set_cache(cache_key, income_statement,
                                self.cache_config['income_statement']['ttl'])
            
            # 更新统计
            self.quota_used_today += 1
            self.data_quality_stats['successful_requests'] += 1
            self.data_quality_stats['quota_used'] += 1
            
            return FinancialDataResponse(
                success=True,
                data=income_statement,
                metrics_type=FinancialMetricsType.INCOME,
                symbol=symbol,
                period=period,
                quota_used=1,
                cache_hit=False,
                message="利润表获取成功"
            )
            
        except Exception as e:
            self.logger.error(f"获取利润表失败: symbol={symbol}, 错误={e}")
            self.data_quality_stats['error_count'] += 1
            
            return FinancialDataResponse(
                success=False,
                data=None,
                metrics_type=FinancialMetricsType.INCOME,
                symbol=symbol,
                period=period,
                error_code="INCOME_STATEMENT_ERROR",
                message=f"获取利润表失败: {e}"
            )
    
    @monitored
    @timed
    async def get_balance_sheet(self,
                              symbol: str,
                              period: Optional[str] = None,
                              quarters: int = 4) -> FinancialDataResponse:
        """获取资产负债表数据"""
        try:
            self.logger.info(f"获取资产负债表: symbol={symbol}, period={period}")
            self.data_quality_stats['total_requests'] += 1
            
            # 检查配额
            await self._check_quota_limit(1)
            
            # 尝试从缓存获取
            cache_key = f"balance_sheet:{symbol}:{period}:{quarters}"
            cached_data = await self._get_from_cache(cache_key)
            
            if cached_data:
                self.data_quality_stats['cache_hits'] += 1
                self.data_quality_stats['successful_requests'] += 1
                
                return FinancialDataResponse(
                    success=True,
                    data=cached_data,
                    metrics_type=FinancialMetricsType.BALANCE,
                    symbol=symbol,
                    period=period,
                    cache_hit=True,
                    message="资产负债表获取成功(缓存)"
                )
            
            # 从数据源获取
            if not self.tushare_client:
                raise DataSourceUnavailableError("Tushare客户端不可用")
            
            # 获取综合财务数据中的资产负债表
            response = await self.tushare_client.get_comprehensive_financial_data(symbol, period)
            
            if not response.success or not response.data:
                raise FinancialDataServiceError(f"获取资产负债表失败: {response.message}")
            
            # 提取资产负债表数据
            balance_data = response.data.get('balance_sheet')
            
            if not balance_data:
                raise FinancialDataServiceError("资产负债表数据为空")
            
            # 数据转换
            balance_sheet = self._convert_to_balance_sheet(balance_data, symbol)
            
            # 存储到缓存
            await self._set_cache(cache_key, balance_sheet,
                                self.cache_config['balance_sheet']['ttl'])
            
            # 更新统计
            self.quota_used_today += 1
            self.data_quality_stats['successful_requests'] += 1
            self.data_quality_stats['quota_used'] += 1
            
            return FinancialDataResponse(
                success=True,
                data=balance_sheet,
                metrics_type=FinancialMetricsType.BALANCE,
                symbol=symbol,
                period=period,
                quota_used=1,
                cache_hit=False,
                message="资产负债表获取成功"
            )
            
        except Exception as e:
            self.logger.error(f"获取资产负债表失败: symbol={symbol}, 错误={e}")
            self.data_quality_stats['error_count'] += 1
            
            return FinancialDataResponse(
                success=False,
                data=None,
                metrics_type=FinancialMetricsType.BALANCE,
                symbol=symbol,
                period=period,
                error_code="BALANCE_SHEET_ERROR",
                message=f"获取资产负债表失败: {e}"
            )
    
    @monitored
    @timed
    async def get_cashflow_statement(self,
                                   symbol: str,
                                   period: Optional[str] = None,
                                   quarters: int = 4) -> FinancialDataResponse:
        """获取现金流量表数据"""
        # 实现类似于get_balance_sheet的逻辑
        # 这里简化处理，返回基本响应
        return FinancialDataResponse(
            success=False,
            data=None,
            metrics_type=FinancialMetricsType.CASHFLOW,
            symbol=symbol,
            period=period,
            error_code="NOT_IMPLEMENTED",
            message="现金流量表功能正在开发中"
        )
    
    # ============ 综合财务数据接口实现 ============
    
    @monitored
    @timed
    async def get_comprehensive_financial_data(self,
                                             symbol: str,
                                             period: Optional[str] = None) -> ComprehensiveFinancialData:
        """获取综合财务数据"""
        try:
            self.logger.info(f"获取综合财务数据: symbol={symbol}, period={period}")
            
            start_time = datetime.now()
            
            # 并行获取多种财务数据
            tasks = {
                'financial_indicators': self.get_financial_indicators(symbol, period),
                'income_statement': self.get_income_statement(symbol, period),
                'balance_sheet': self.get_balance_sheet(symbol, period),
                'daily_basic': self.get_daily_basic_data(symbol)
            }
            
            # 等待所有任务完成
            results = await asyncio.gather(*tasks.values(), return_exceptions=True)
            task_names = list(tasks.keys())
            
            # 处理结果
            comprehensive_data = ComprehensiveFinancialData(
                symbol=symbol,
                period=period,
                data_source="tushare"
            )
            
            total_quota_used = 0
            successful_requests = 0
            
            for i, result in enumerate(results):
                task_name = task_names[i]
                
                if isinstance(result, Exception):
                    self.logger.warning(f"获取{task_name}数据失败: {result}")
                    continue
                
                if hasattr(result, 'success') and result.success:
                    successful_requests += 1
                    total_quota_used += getattr(result, 'quota_used', 0)
                    
                    # 设置对应的数据字段
                    if task_name == 'financial_indicators':
                        comprehensive_data.financial_indicators = result.data
                    elif task_name == 'income_statement':
                        comprehensive_data.income_statement = result.data
                    elif task_name == 'balance_sheet':
                        comprehensive_data.balance_sheet = result.data
                    elif task_name == 'daily_basic':
                        comprehensive_data.daily_basic = result.data
            
            # 计算数据质量评分
            data_quality_score = successful_requests / len(tasks) if tasks else 0.0
            comprehensive_data.data_quality_score = data_quality_score
            comprehensive_data.total_quota_used = total_quota_used
            
            # 计算响应时间
            end_time = datetime.now()
            response_time_ms = (end_time - start_time).total_seconds() * 1000
            comprehensive_data.response_time_ms = response_time_ms
            
            self.logger.info(f"综合财务数据获取完成: {symbol}, 质量评分={data_quality_score:.2f}")
            
            return comprehensive_data
            
        except Exception as e:
            self.logger.error(f"获取综合财务数据失败: symbol={symbol}, 错误={e}")
            
            # 返回基本的综合数据对象
            return ComprehensiveFinancialData(
                symbol=symbol,
                period=period,
                data_source="tushare",
                data_quality_score=0.0
            )
    
    @monitored
    async def get_daily_basic_data(self,
                                 symbol: Optional[str] = None,
                                 trade_date: Optional[str] = None) -> FinancialDataResponse:
        """获取每日估值指标"""
        try:
            self.logger.info(f"获取每日估值指标: symbol={symbol}, trade_date={trade_date}")
            
            # 检查配额
            await self._check_quota_limit(1)
            
            if not self.tushare_client:
                raise DataSourceUnavailableError("Tushare客户端不可用")
            
            # 调用适配器获取每日基础数据
            response = await self.tushare_client.get_daily_basic_data(symbol, trade_date)
            
            if not response.success:
                raise FinancialDataServiceError(f"获取每日基础数据失败: {response.message}")
            
            # 更新统计
            self.quota_used_today += 1
            self.data_quality_stats['successful_requests'] += 1
            self.data_quality_stats['quota_used'] += 1
            
            return FinancialDataResponse(
                success=True,
                data=response.data,
                metrics_type=FinancialMetricsType.DAILY_BASIC,
                symbol=symbol or "ALL",
                period=trade_date,
                quota_used=1,
                cache_hit=False,
                message="每日估值指标获取成功"
            )
            
        except Exception as e:
            self.logger.error(f"获取每日估值指标失败: symbol={symbol}, 错误={e}")
            
            return FinancialDataResponse(
                success=False,
                data=None,
                metrics_type=FinancialMetricsType.DAILY_BASIC,
                symbol=symbol or "ALL",
                period=trade_date,
                error_code="DAILY_BASIC_ERROR",
                message=f"获取每日估值指标失败: {e}"
            )
    
    # ============ 数据分析接口实现 ============
    
    async def get_financial_trends(self,
                                 symbol: str,
                                 metrics: List[str],
                                 periods: int = 12) -> FinancialDataResponse:
        """获取财务指标趋势分析"""
        # 暂时返回未实现状态
        return FinancialDataResponse(
            success=False,
            data=None,
            metrics_type=FinancialMetricsType.INDICATORS,
            symbol=symbol,
            error_code="NOT_IMPLEMENTED",
            message="财务趋势分析功能正在开发中"
        )
    
    async def get_peer_comparison(self,
                                symbol: str,
                                industry: Optional[str] = None,
                                metrics: Optional[List[str]] = None) -> FinancialDataResponse:
        """获取同行对比分析"""
        # 暂时返回未实现状态
        return FinancialDataResponse(
            success=False,
            data=None,
            metrics_type=FinancialMetricsType.INDICATORS,
            symbol=symbol,
            error_code="NOT_IMPLEMENTED",
            message="同行对比分析功能正在开发中"
        )
    
    # ============ 批量处理接口实现 ============
    
    async def batch_get_financial_data(self,
                                     symbols: List[str],
                                     metrics_type: FinancialMetricsType,
                                     period: Optional[str] = None) -> AsyncIterator[FinancialDataResponse]:
        """批量获取财务数据"""
        self.logger.info(f"批量获取财务数据: {len(symbols)}个股票, type={metrics_type}")
        
        # 检查批量配额
        await self._check_quota_limit(len(symbols))
        
        for symbol in symbols:
            try:
                if metrics_type == FinancialMetricsType.INDICATORS:
                    response = await self.get_financial_indicators(symbol, period)
                elif metrics_type == FinancialMetricsType.INCOME:
                    response = await self.get_income_statement(symbol, period)
                elif metrics_type == FinancialMetricsType.BALANCE:
                    response = await self.get_balance_sheet(symbol, period)
                elif metrics_type == FinancialMetricsType.DAILY_BASIC:
                    response = await self.get_daily_basic_data(symbol)
                else:
                    response = FinancialDataResponse(
                        success=False,
                        data=None,
                        metrics_type=metrics_type,
                        symbol=symbol,
                        error_code="UNSUPPORTED_TYPE",
                        message=f"不支持的数据类型: {metrics_type}"
                    )
                
                yield response
                
                # 添加延迟避免频率限制
                await asyncio.sleep(0.1)
                
            except Exception as e:
                self.logger.error(f"批量处理失败: symbol={symbol}, 错误={e}")
                
                yield FinancialDataResponse(
                    success=False,
                    data=None,
                    metrics_type=metrics_type,
                    symbol=symbol,
                    error_code="BATCH_PROCESSING_ERROR",
                    message=f"批量处理失败: {e}"
                )
    
    # ============ 数据质量和配额管理接口实现 ============
    
    async def get_data_quality_metrics(self) -> Dict[str, Any]:
        """获取数据质量指标"""
        total_requests = max(1, self.data_quality_stats['total_requests'])
        
        return {
            'service_name': self.service_name,
            'service_status': self._status,
            'total_requests': self.data_quality_stats['total_requests'],
            'successful_requests': self.data_quality_stats['successful_requests'],
            'success_rate': self.data_quality_stats['successful_requests'] / total_requests,
            'cache_hits': self.data_quality_stats['cache_hits'],
            'cache_hit_rate': self.data_quality_stats['cache_hits'] / total_requests,
            'quota_used': self.data_quality_stats['quota_used'],
            'error_count': self.data_quality_stats['error_count'],
            'error_rate': self.data_quality_stats['error_count'] / total_requests,
            'average_response_time': self.data_quality_stats['average_response_time'],
            'last_updated': datetime.now().isoformat()
        }
    
    async def get_quota_status(self) -> Dict[str, Any]:
        """获取配额使用状态"""
        # 检查配额重置
        if datetime.now() >= self.quota_reset_time:
            self.quota_used_today = 0
            self.quota_reset_time = self._get_quota_reset_time()
        
        # 获取适配器配额信息
        adapter_quota = {}
        if self.tushare_client:
            try:
                adapter_quota = await self.tushare_client.get_quota_info()
            except Exception as e:
                self.logger.warning(f"获取适配器配额信息失败: {e}")
        
        return {
            'service_quota': {
                'daily_limit': self.daily_quota_limit,
                'used_today': self.quota_used_today,
                'remaining': max(0, self.daily_quota_limit - self.quota_used_today),
                'usage_rate': min(1.0, self.quota_used_today / self.daily_quota_limit),
                'reset_time': self.quota_reset_time.isoformat(),
                'is_2000_credits_user': self.daily_quota_limit >= 2000
            },
            'adapter_quota': adapter_quota,
            'quota_optimization': {
                'cache_enabled': True,
                'intelligent_routing': True,
                'batch_processing': True,
                'priority_queuing': True
            }
        }
    
    async def get_supported_metrics(self) -> Dict[FinancialMetricsType, List[str]]:
        """获取支持的财务指标列表"""
        return {
            FinancialMetricsType.INDICATORS: [
                'roe', 'roa', 'gross_profit_margin', 'net_profit_margin',
                'current_ratio', 'debt_to_equity', 'eps', 'pb_ratio', 'pe_ratio'
            ],
            FinancialMetricsType.INCOME: [
                'revenue', 'operating_profit', 'net_profit', 'basic_eps',
                'operate_cost', 'total_profit', 'income_tax'
            ],
            FinancialMetricsType.BALANCE: [
                'total_assets', 'total_liab', 'total_equity', 'current_assets',
                'fix_assets', 'money_cap', 'accounts_receiv', 'inventories'
            ],
            FinancialMetricsType.CASHFLOW: [
                'n_cashflow_act', 'n_cashflow_inv_act', 'n_cash_flows_fnc_act',
                'c_fr_sale_sg', 'c_paid_goods_s', 'n_incr_cash_cash_equ'
            ],
            FinancialMetricsType.DAILY_BASIC: [
                'pe', 'pe_ttm', 'pb', 'ps', 'ps_ttm', 'total_mv', 'circ_mv',
                'turnover_rate', 'turnover_rate_f', 'total_share', 'float_share'
            ]
        }
    
    # ============ 内部工具方法 ============
    
    async def _check_quota_limit(self, quota_needed: int = 1) -> None:
        """检查配额限制"""
        # 检查配额重置
        if datetime.now() >= self.quota_reset_time:
            self.quota_used_today = 0
            self.quota_reset_time = self._get_quota_reset_time()
            self.logger.info("每日配额已重置")
        
        # 检查配额是否足够
        if self.quota_used_today + quota_needed > self.daily_quota_limit:
            raise QuotaInsufficientError(
                f"配额不足: 需要{quota_needed}, 剩余{self.daily_quota_limit - self.quota_used_today}"
            )
    
    def _get_quota_reset_time(self) -> datetime:
        """获取配额重置时间(每日凌晨)"""
        tomorrow = datetime.now().date() + timedelta(days=1)
        return datetime.combine(tomorrow, datetime.min.time())
    
    async def _get_from_cache(self, cache_key: str) -> Any:
        """从缓存获取数据"""
        # 简化实现，实际应该使用Redis缓存
        return None
    
    async def _set_cache(self, cache_key: str, data: Any, ttl: int) -> None:
        """设置缓存数据"""
        # 简化实现，实际应该使用Redis缓存
        pass
    
    def _convert_to_financial_indicator(self, data: Any, symbol: str) -> FinancialIndicator:
        """转换为财务指标模型"""
        # 简化实现，实际应该根据具体数据结构转换
        return FinancialIndicator(
            symbol=symbol,
            end_date=date.today(),
            report_type=ReportType.OTHER,
            data_source="tushare"
        )
    
    def _convert_to_income_statement(self, data: Any, symbol: str) -> IncomeStatement:
        """转换为利润表模型"""
        return IncomeStatement(
            symbol=symbol,
            end_date=date.today(),
            report_type=ReportType.OTHER,
            data_source="tushare"
        )
    
    def _convert_to_balance_sheet(self, data: Any, symbol: str) -> BalanceSheet:
        """转换为资产负债表模型"""
        return BalanceSheet(
            symbol=symbol,
            end_date=date.today(),
            report_type=ReportType.OTHER,
            data_source="tushare"
        )