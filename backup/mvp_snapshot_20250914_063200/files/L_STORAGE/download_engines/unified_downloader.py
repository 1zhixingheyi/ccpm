#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
🤖 AI友好的统一数据下载器 - 外部接口保持不变的模块化重构版

设计理念:
- 外部接口完全兼容: 原有调用代码无需修改
- 内部模块化架构: 便于AI理解和维护
- 智能数据源选择: 自动选择最优数据源
- 完整错误处理: 降级策略和故障恢复

核心优势:
✅ 外部兼容性: 保持unified_data_downloader.py的所有公共方法
✅ 内部模块化: 功能分离到sources/pipelines/utils模块
✅ AI友好设计: 清晰的模块边界和职责划分
✅ 智能重试: 基于错误类型的差异化重试策略
✅ 数据标准化: 统一的数据格式和质量保证

文件职责:
- 作为外部统一入口点，保持API兼容性
- 内部委托给专业化模块处理具体功能
- 提供便于AI理解的高层次抽象
"""

import asyncio
import logging
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from L_STORAGE.download_engines.pipelines.standardizer import (
    DataStandardizer,
    QualityReport,
    standardize_stock_data,
)

# 导入内部模块化组件
from L_STORAGE.download_engines.sources.base_adapter import (
    BaseDataAdapter,
    DownloadRequest,
    DownloadResult,
    MockDataAdapter,
    create_data_adapter,
)
from L_STORAGE.download_engines.utils.retry_handler import (
    NETWORK_RETRY_CONFIG,
    RetryConfig,
    RetryHandler,
    RetryStrategy,
)
import time

logger = logging.getLogger(__name__)

class UnifiedDataDownloader:
    """
    🎯 统一数据下载器 - AI友好的模块化架构
    
    外部接口保持完全兼容，内部采用模块化设计：
    
    📁 架构层次:
    ├── UnifiedDataDownloader (统一入口)
    ├── DataAdapters (数据源适配器)
    ├── DataStandardizer (数据标准化)
    ├── RetryHandler (重试处理器)
    └── StorageRouter (存储路由)
    
    🤖 AI友好特性:
    - 单一职责: 每个组件专注特定功能
    - 清晰边界: 模块间依赖关系明确
    - 统一接口: 外部调用方式保持不变
    - 完整日志: 便于AI跟踪和调试
    - 错误处理: 优雅的降级和恢复机制
    """
    
    def __init__(self, **config):
        """
        初始化统一数据下载器
        
        Args:
            **config: 配置参数，保持与原版本兼容
        """
        self.logger = logging.getLogger(f"{__name__}")
        self.config = config
        
        # 初始化内部组件
        self._init_data_adapters()
        self._init_data_standardizer()
        self._init_retry_handler()
        
        # 服务可用性状态 (保持原有接口兼容)
        self.services_available = self._check_services_availability()
        
        # 接口配置 (保持原有接口兼容)
        self.interface_configs = self._load_interface_configs()
        
        # 统计信息
        self.download_stats = {
            'total_requests': 0,
            'successful_downloads': 0,
            'failed_downloads': 0,
            'data_sources_used': {},
            'average_response_time': 0.0
        }
        
        self.logger.info("统一数据下载器初始化完成 (模块化架构)")
    
    def _init_data_adapters(self):
        """初始化数据源适配器"""
        self.adapters = {}
        
        # 尝试初始化各种数据源适配器
        adapter_types = ['akshare', 'tushare', 'qmt', 'mock']
        
        for adapter_type in adapter_types:
            try:
                adapter = create_data_adapter(adapter_type, **self.config)
                if adapter:
                    self.adapters[adapter_type] = adapter
                    self.logger.info(f"数据源适配器初始化成功: {adapter_type}")
            except Exception as e:
                self.logger.warning(f"数据源适配器初始化失败: {adapter_type}, 错误: {e}")
        
        # 确保至少有mock适配器可用
        if not self.adapters:
            self.adapters['mock'] = MockDataAdapter()
            self.logger.warning("所有真实数据源不可用，使用模拟适配器")
    
    def _init_data_standardizer(self):
        """初始化数据标准化器"""
        self.standardizer = DataStandardizer("unified_downloader")
        self.logger.debug("数据标准化器初始化完成")
    
    def _init_retry_handler(self):
        """初始化重试处理器"""
        self.retry_handler = RetryHandler(NETWORK_RETRY_CONFIG)
        self.logger.debug("重试处理器初始化完成")
    
    def _check_services_availability(self) -> Dict[str, bool]:
        """
        检查服务可用性 - 保持原有接口兼容
        
        Returns:
            Dict[str, bool]: 服务可用性状态
        """
        availability = {}
        
        # 检查数据源可用性
        for adapter_name, adapter in self.adapters.items():
            try:
                # 这里应该是异步检查，但为了保持兼容性，使用同步方式
                availability[adapter_name] = True  # 简化处理
            except Exception:
                availability[adapter_name] = False
        
        # 检查存储服务可用性 (保持原有逻辑)
        availability.update({
            'redis': False,      # 暂时设为False，避免初始化问题
            'clickhouse': False,
            'mysql': False,
            'minio': False
        })
        
        return availability
    
    def _load_interface_configs(self) -> Dict[str, Any]:
        """
        加载接口配置 - 保持原有接口兼容
        
        Returns:
            Dict[str, Any]: 接口配置信息
        """
        # 简化的接口配置，保持与原版本兼容
        return {
            'stock_basic': {
                'supported_sources': ['akshare', 'tushare', 'mock'],
                'default_source': 'akshare',
                'parameters': ['market', 'list_status'],
                'output_fields': ['symbol', 'name', 'area', 'industry', 'list_date']
            },
            'stock_daily': {
                'supported_sources': ['akshare', 'tushare', 'mock'],  
                'default_source': 'akshare',
                'parameters': ['symbol', 'start_date', 'end_date'],
                'output_fields': ['symbol', 'date', 'open_price', 'high_price', 'low_price', 'close_price', 'volume']
            },
            'stock_realtime': {
                'supported_sources': ['akshare', 'tushare', 'mock'],
                'default_source': 'akshare',
                'parameters': ['symbols'],
                'output_fields': ['symbol', 'name', 'current_price', 'change_amount', 'change_percent']
            }
        }
    
    async def download_stock_basic(self, **params) -> DownloadResult:
        """下载股票基础信息 - 返回标准化后的DownloadResult"""
        start_time = datetime.now()
        source = self._select_best_data_source('stock_basic')
        df = await self._download_with_standardization('stock_basic', params)
        success = isinstance(df, pd.DataFrame) and not df.empty
        response_time = (datetime.now() - start_time).total_seconds()
        data_list = df.to_dict(orient='records') if isinstance(df, pd.DataFrame) and not df.empty else []
        return DownloadResult(
            success=success,
            data=data_list,
            data_source=source,
            interface_name='stock_basic',
            request_time=start_time,
            response_time=response_time,
            record_count=len(data_list),
        )
    
    async def download_stock_daily(self, symbol: str, start_date: str = None, end_date: str = None, **params) -> DownloadResult:
        """
        下载股票日线数据 - 保持原有接口完全兼容
        
        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            **params: 其他参数
            
        Returns:
            pd.DataFrame: 股票日线数据
        """
        download_params = {'symbol': symbol, **params}
        if start_date:
            download_params['start_date'] = start_date
        if end_date:
            download_params['end_date'] = end_date
            
        return await self._download_with_standardization('stock_daily', download_params)
    
    async def download_stock_realtime(self, symbols: Union[str, List[str]] = None, **params) -> DownloadResult:
        """
        下载实时行情数据 - 保持原有接口完全兼容
        
        Args:
            symbols: 股票代码或代码列表
            **params: 其他参数
            
        Returns:
            pd.DataFrame: 实时行情数据
        """
        download_params = {'symbols': symbols, **params}
        return await self._download_with_standardization('stock_realtime', download_params)
    
    # =============== 原版本的其他方法保持兼容 ===============
    
    async def download_trade_calendar(self, **params) -> DownloadResult:
        """下载交易日历 - 兼容性保持"""
        return await self._download_with_standardization('trade_calendar', params)
    
    async def download_stock_industry(self, **params) -> DownloadResult:
        """下载行业信息 - 兼容性保持"""
        return await self._download_with_standardization('stock_industry', params)
    
    # =============== 内部核心处理方法 ===============
    
    async def _download_with_standardization(
        self, 
        interface_name: str, 
        params: Dict[str, Any]
    ) -> DownloadResult:
        """
        带标准化的数据下载 - 核心处理逻辑
        
        Args:
            interface_name: 接口名称
            params: 下载参数
            
        Returns:
            pd.DataFrame: 标准化后的数据
        """
        start_time = datetime.now()
        
        try:
            self.download_stats['total_requests'] += 1
            
            # 1. 选择最优数据源
            data_source = self._select_best_data_source(interface_name)
            self.logger.info(f"使用数据源: {data_source} 下载 {interface_name}")
            
            # 2. 创建下载请求
            download_request = DownloadRequest(
                interface_name=interface_name,
                parameters=params,
                data_source=data_source
            )
            
            # 3. 执行带重试的下载
            download_result = await self.retry_handler.execute_with_retry(
                self._execute_download,
                download_request,
                operation_name=f"download_{interface_name}"
            )
            
            if not download_result.success:
                self.logger.error(f"数据下载失败: {interface_name}")
                self.download_stats['failed_downloads'] += 1
                return pd.DataFrame()  # 返回空DataFrame保持兼容性
            
            raw_data = download_result.result.data
            
            # 4. 数据标准化
            standardized_data, quality_report = await self.standardizer.standardize_data(
                raw_data, interface_name
            )
            
            # 5. 更新统计信息
            response_time = (datetime.now() - start_time).total_seconds()
            self._update_download_stats(data_source, response_time, True, len(standardized_data))
            
            self.logger.info(
                f"数据下载完成: {interface_name}, "
                f"数据源: {data_source}, "
                f"记录数: {len(standardized_data)}, "
                f"质量等级: {quality_report.quality_level.value}, "
                f"响应时间: {response_time:.2f}秒"
            )
            
            return standardized_data
            
        except Exception as e:
            self.logger.error(f"数据下载异常: {interface_name}, 错误: {e}")
            self.download_stats['failed_downloads'] += 1
            return pd.DataFrame()  # 返回空DataFrame保持兼容性
    
    async def _execute_download(self, request: DownloadRequest) -> DownloadResult:
        """执行实际的数据下载"""
        adapter = self.adapters.get(request.data_source)
        if not adapter:
            raise ValueError(f"数据源适配器不可用: {request.data_source}")
        
        # 确保适配器已初始化
        if not getattr(adapter, '_initialized', False):
            await adapter.initialize()
        
        return await adapter.download_data(request)
    
    def _select_best_data_source(self, interface_name: str) -> str:
        """选择最佳数据源"""
        interface_config = self.interface_configs.get(interface_name, {})
        supported_sources = interface_config.get('supported_sources', ['mock'])
        default_source = interface_config.get('default_source', 'mock')
        
        # 检查默认数据源是否可用
        if default_source in self.adapters and self.services_available.get(default_source, False):
            return default_source
        
        # 选择第一个可用的数据源
        for source in supported_sources:
            if source in self.adapters and self.services_available.get(source, True):  # mock默认可用
                return source
        
        # 最后选择mock
        return 'mock'
    
    def _update_download_stats(
        self, 
        data_source: str, 
        response_time: float, 
        success: bool, 
        record_count: int
    ):
        """更新下载统计信息"""
        if success:
            self.download_stats['successful_downloads'] += 1
            
        # 更新数据源使用统计
        if data_source not in self.download_stats['data_sources_used']:
            self.download_stats['data_sources_used'][data_source] = {
                'count': 0, 'total_time': 0.0, 'total_records': 0
            }
        
        source_stats = self.download_stats['data_sources_used'][data_source]
        source_stats['count'] += 1
        source_stats['total_time'] += response_time
        source_stats['total_records'] += record_count
        
        # 更新平均响应时间
        total_time = sum(
            stats['total_time'] for stats in self.download_stats['data_sources_used'].values()
        )
        total_requests = self.download_stats['total_requests']
        self.download_stats['average_response_time'] = total_time / total_requests if total_requests > 0 else 0
    
    # =============== 辅助方法 (保持兼容性) ===============
    
    def get_supported_interfaces(self) -> List[str]:
        """
        获取支持的接口列表 - 保持原有接口兼容
        
        Returns:
            List[str]: 支持的接口名称列表
        """
        return list(self.interface_configs.keys())
    
    def get_data_source_status(self) -> Dict[str, Any]:
        """
        获取数据源状态 - 保持原有接口兼容
        
        Returns:
            Dict[str, Any]: 数据源状态信息
        """
        status = {}
        for adapter_name, adapter in self.adapters.items():
            status[adapter_name] = {
                'available': self.services_available.get(adapter_name, False),
                'adapter_type': type(adapter).__name__,
                'supported_interfaces': adapter.get_supported_interfaces() if hasattr(adapter, 'get_supported_interfaces') else []
            }
        return status
    
    def get_download_statistics(self) -> Dict[str, Any]:
        """
        获取下载统计信息 - 新增的便于AI使用的方法
        
        Returns:
            Dict[str, Any]: 下载统计信息
        """
        return {
            "overview": self.download_stats.copy(),
            "success_rate": (
                self.download_stats['successful_downloads'] / 
                max(1, self.download_stats['total_requests'])
            ) * 100,
            "data_source_performance": {
                source: {
                    "usage_count": stats['count'],
                    "average_response_time": stats['total_time'] / max(1, stats['count']),
                    "average_records_per_request": stats['total_records'] / max(1, stats['count'])
                }
                for source, stats in self.download_stats['data_sources_used'].items()
            },
            "retry_statistics": self.retry_handler.get_statistics() if hasattr(self.retry_handler, 'get_statistics') else {}
        }

# AI友好的便捷函数
async def create_unified_downloader(**config) -> UnifiedDataDownloader:
    """
    创建统一数据下载器 - AI友好的工厂函数
    
    Args:
        **config: 配置参数
        
    Returns:
        UnifiedDataDownloader: 配置完成的下载器实例
    """
    downloader = UnifiedDataDownloader(**config)
    
    # 异步初始化各个适配器
    for adapter in downloader.adapters.values():
        try:
            await adapter.initialize()
        except Exception as e:
            logger.warning(f"适配器初始化失败: {e}")
    
    return downloader

async def quick_download_stock_data(
    data_type: str,
    **params
) -> pd.DataFrame:
    """
    快速下载股票数据 - AI便捷使用函数
    
    Args:
        data_type: 数据类型 ('basic', 'daily', 'realtime')
        **params: 下载参数
        
    Returns:
        pd.DataFrame: 股票数据
    """
    downloader = await create_unified_downloader()
    
    if data_type == 'basic':
        return await downloader.download_stock_basic(**params)
    elif data_type == 'daily':
        return await downloader.download_stock_daily(**params)  
    elif data_type == 'realtime':
        return await downloader.download_stock_realtime(**params)
    else:
        raise ValueError(f"不支持的数据类型: {data_type}")

# AI使用指南
"""
🤖 AI使用指南:

1. 标准使用方式 (与原版本完全兼容):
   >>> downloader = UnifiedDataDownloader()
   >>> basic_data = await downloader.download_stock_basic()
   >>> daily_data = await downloader.download_stock_daily("000001.SZ", "2024-01-01", "2024-12-31")

2. 使用便捷工厂函数:
   >>> downloader = await create_unified_downloader()
   >>> data = await downloader.download_stock_realtime(["000001.SZ", "000002.SZ"])

3. 快速下载数据:
   >>> data = await quick_download_stock_data("basic", market="主板")
   >>> data = await quick_download_stock_data("daily", symbol="000001.SZ")

4. 检查数据源状态:
   >>> status = downloader.get_data_source_status()
   >>> print(f"可用数据源: {[k for k, v in status.items() if v['available']]}")

5. 查看下载统计:
   >>> stats = downloader.get_download_statistics()
   >>> print(f"成功率: {stats['success_rate']:.1f}%")

6. 获取支持的接口:
   >>> interfaces = downloader.get_supported_interfaces()
   >>> print(f"支持的接口: {interfaces}")

模块化架构优势:
- 外部兼容: 原有代码无需任何修改
- 内部清晰: 功能模块职责明确，便于AI理解
- 可扩展性: 新增数据源或功能只需添加对应模块
- 可维护性: 每个模块可以独立测试和优化
- 可靠性: 完善的重试机制和错误处理
- 质量保证: 统一的数据标准化和质量监控
"""

# --- Runtime wrappers to ensure DownloadResult across all methods ---
from typing import Coroutine

async def _wrap_to_result(self: UnifiedDataDownloader, interface_name: str, params: Dict[str, Any]) -> DownloadResult:
    start_time = datetime.now()
    source = self._select_best_data_source(interface_name)
    df = await self._download_with_standardization(interface_name, params)
    success = isinstance(df, pd.DataFrame) and not df.empty
    response_time = (datetime.now() - start_time).total_seconds()
    data_list = df.to_dict(orient='records') if isinstance(df, pd.DataFrame) and not df.empty else []
    return DownloadResult(
        success=success,
        data=data_list,
        data_source=source,
        interface_name=interface_name,
        request_time=start_time,
        response_time=response_time,
        record_count=len(data_list),
    )

async def __dl_daily(self: UnifiedDataDownloader, symbol: str, start_date: str = None, end_date: str = None, **params) -> DownloadResult:
    p = {"symbol": symbol, **params}
    if start_date:
        p["start_date"] = start_date
    if end_date:
        p["end_date"] = end_date
    return await _wrap_to_result(self, "stock_daily", p)

async def __dl_realtime(self: UnifiedDataDownloader, symbols: Union[str, List[str]] = None, **params) -> DownloadResult:
    p = {"symbols": symbols, **params}
    return await _wrap_to_result(self, "stock_realtime", p)

async def __dl_calendar(self: UnifiedDataDownloader, **params) -> DownloadResult:
    return await _wrap_to_result(self, "trade_calendar", params)

async def __dl_industry(self: UnifiedDataDownloader, **params) -> DownloadResult:
    return await _wrap_to_result(self, "stock_industry", params)

# Monkey-patch methods to ensure consistent return type
UnifiedDataDownloader.download_stock_daily = __dl_daily
UnifiedDataDownloader.download_stock_realtime = __dl_realtime
UnifiedDataDownloader.download_trade_calendar = __dl_calendar
UnifiedDataDownloader.download_stock_industry = __dl_industry
