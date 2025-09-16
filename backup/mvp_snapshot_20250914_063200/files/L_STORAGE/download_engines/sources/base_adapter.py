#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据源基础适配器 - AI友好的统一数据源接口

设计目标:
- 为所有数据源(AKShare/Tushare/QMT)提供统一的接口规范
- 便于AI理解不同数据源的差异和使用方式
- 支持数据源的动态切换和故障恢复

核心职责:
✅ 定义统一的数据源接口规范
✅ 提供数据源可用性检测
✅ 实现通用的错误处理机制
✅ 支持数据源的配置和初始化
"""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Union

import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class DataSourceInfo:
    """数据源信息"""

    name: str  # 数据源名称
    version: Optional[str]  # 版本信息
    is_available: bool  # 是否可用
    capabilities: List[str]  # 支持的功能列表
    rate_limit: Optional[int]  # 请求频率限制(次/分钟)
    auth_required: bool  # 是否需要认证
    last_check: Optional[datetime] = None  # 最后检查时间
    error_message: Optional[str] = None  # 错误信息


@dataclass
class DownloadRequest:
    """下载请求数据结构"""

    interface_name: str  # 接口名称
    parameters: Dict[str, Any]  # 请求参数
    data_source: Optional[str] = None  # 指定数据源（可为空，由上层自动选择）
    retry_count: int = 3  # 重试次数
    timeout: int = 30  # 超时时间(秒)
    cache_ttl: Optional[int] = None  # 缓存生存时间


@dataclass
class DownloadResult:
    """下载结果数据结构"""

    success: bool  # 是否成功
    data: Optional[pd.DataFrame]  # 数据内容
    data_source: str  # 实际使用的数据源
    interface_name: str  # 接口名称
    request_time: datetime  # 请求时间
    response_time: float  # 响应时间(秒)
    record_count: int  # 记录数量
    error_message: Optional[str] = None  # 错误信息
    metadata: Dict[str, Any] = None  # 元数据

    @property
    def source(self) -> str:
        """兼容字段: 一些调用方读取 result.source"""
        return self.data_source


class BaseDataAdapter(ABC):
    """
    数据源基础适配器抽象类

    所有数据源适配器(AKShare/Tushare/QMT)都必须继承此类
    并实现核心方法，确保接口一致性。

    设计原则:
    - 每个适配器专注一个数据源
    - 统一的错误处理和日志记录
    - 支持异步操作和并发控制
    - 便于AI理解和维护
    """

    def __init__(self, name: str, **config):
        """
        初始化数据适配器

        Args:
            name: 数据源名称
            **config: 配置参数
        """
        self.name = name
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.{name}")
        self._info: Optional[DataSourceInfo] = None
        self._initialized = False

    @abstractmethod
    async def initialize(self) -> bool:
        """
        初始化数据源连接

        Returns:
            bool: 初始化是否成功
        """
        pass

    @abstractmethod
    async def check_availability(self) -> DataSourceInfo:
        """
        检查数据源可用性

        Returns:
            DataSourceInfo: 数据源状态信息
        """
        pass

    @abstractmethod
    async def download_data(self, request: DownloadRequest) -> DownloadResult:
        """
        下载数据的核心方法

        Args:
            request: 下载请求

        Returns:
            DownloadResult: 下载结果
        """
        pass

    @abstractmethod
    def get_supported_interfaces(self) -> List[str]:
        """
        获取支持的接口列表

        Returns:
            List[str]: 支持的接口名称列表
        """
        pass

    async def validate_parameters(
        self, interface_name: str, parameters: Dict[str, Any]
    ) -> bool:
        """
        验证接口参数

        Args:
            interface_name: 接口名称
            parameters: 参数字典

        Returns:
            bool: 参数是否有效
        """
        try:
            # 基础验证逻辑，子类可以重写
            if not interface_name:
                self.logger.error("接口名称不能为空")
                return False

            if not isinstance(parameters, dict):
                self.logger.error("参数必须是字典类型")
                return False

            return True

        except Exception as e:
            self.logger.error(f"参数验证失败: {e}")
            return False

    async def get_info(self) -> DataSourceInfo:
        """
        获取数据源信息

        Returns:
            DataSourceInfo: 数据源详细信息
        """
        if self._info is None or self._should_refresh_info():
            self._info = await self.check_availability()
        return self._info

    def _should_refresh_info(self) -> bool:
        """检查是否需要刷新信息"""
        if self._info is None:
            return True
        if self._info.last_check is None:
            return True
        # 5分钟内的信息认为是新鲜的
        return (datetime.now() - self._info.last_check).seconds > 300

    async def test_connection(self) -> bool:
        """
        测试连接可用性

        Returns:
            bool: 连接是否正常
        """
        try:
            info = await self.check_availability()
            return info.is_available
        except Exception as e:
            self.logger.error(f"连接测试失败: {e}")
            return False

    def get_rate_limit_info(self) -> Dict[str, Any]:
        """
        获取限流信息

        Returns:
            Dict[str, Any]: 限流配置信息
        """
        return {
            "requests_per_minute": getattr(self._info, "rate_limit", None),
            "current_usage": 0,  # 子类实现具体统计
            "remaining_quota": None,
        }


class MockDataAdapter(BaseDataAdapter):
    """
    模拟数据适配器 - 用于测试和开发

    当真实数据源不可用时，可以使用此适配器
    提供模拟数据，保证系统正常运行。
    """

    def __init__(self, **config):
        super().__init__("mock", **config)

    async def initialize(self) -> bool:
        """初始化模拟适配器"""
        try:
            self.logger.info("模拟数据适配器初始化")
            self._initialized = True
            return True
        except Exception as e:
            self.logger.error(f"模拟适配器初始化失败: {e}")
            return False

    async def check_availability(self) -> DataSourceInfo:
        """检查模拟数据源可用性"""
        return DataSourceInfo(
            name="mock",
            version="1.0.0",
            is_available=True,
            capabilities=["stock_basic", "stock_daily", "stock_realtime"],
            rate_limit=1000,  # 每分钟1000次请求
            auth_required=False,
            last_check=datetime.now(),
        )

    async def download_data(self, request: DownloadRequest) -> DownloadResult:
        """下载模拟数据"""
        try:
            start_time = datetime.now()

            # 模拟网络延迟
            await asyncio.sleep(0.1)

            # 生成模拟数据
            mock_data = pd.DataFrame(
                {
                    "symbol": ["000001.SZ", "000002.SZ", "000003.SZ"],
                    "name": ["平安银行", "万科A", "国农科技"],
                    "price": [10.5, 28.3, 15.8],
                    "volume": [1000000, 2000000, 500000],
                    "date": [datetime.now().date()] * 3,
                }
            )

            response_time = (datetime.now() - start_time).total_seconds()

            return DownloadResult(
                success=True,
                data=mock_data,
                data_source="mock",
                interface_name=request.interface_name,
                request_time=start_time,
                response_time=response_time,
                record_count=len(mock_data),
                metadata={"source": "mock_generator", "version": "1.0"},
            )

        except Exception as e:
            self.logger.error(f"模拟数据生成失败: {e}")
            return DownloadResult(
                success=False,
                data=None,
                data_source="mock",
                interface_name=request.interface_name,
                request_time=datetime.now(),
                response_time=0,
                record_count=0,
                error_message=str(e),
            )

    def get_supported_interfaces(self) -> List[str]:
        """获取模拟支持的接口"""
        return [
            "stock_basic",  # 股票基础信息
            "stock_daily",  # 日线数据
            "stock_realtime",  # 实时行情
            "trade_calendar",  # 交易日历
            "stock_industry",  # 行业信息
        ]


# AI友好的工厂函数
def create_data_adapter(adapter_type: str, **config) -> Optional[BaseDataAdapter]:
    """
    创建数据适配器 - AI友好的工厂函数

    Args:
        adapter_type: 适配器类型 ('akshare', 'tushare', 'qmt', 'mock')
        **config: 配置参数

    Returns:
        BaseDataAdapter: 数据适配器实例
    """
    try:
        if adapter_type.lower() == "mock":
            return MockDataAdapter(**config)
        elif adapter_type.lower() == "akshare":
            from L_STORAGE.download_engines.sources.akshare_adapter import (
                AKShareAdapter,
            )

            return AKShareAdapter(**config)
        elif adapter_type.lower() == "tushare":
            from L_STORAGE.download_engines.sources.tushare_adapter import (
                TushareAdapter,
            )

            return TushareAdapter(**config)
        elif adapter_type.lower() == "qmt":
            from L_STORAGE.download_engines.sources.qmt_adapter import QMTAdapter

            return QMTAdapter(**config)
        else:
            logger.error(f"不支持的适配器类型: {adapter_type}")
            return None
    except ImportError as e:
        logger.warning(f"适配器 {adapter_type} 导入失败，返回模拟适配器: {e}")
        return MockDataAdapter(**config)
    except Exception as e:
        logger.error(f"创建适配器失败: {e}")
        return None


# 便于AI使用的快捷函数
async def test_all_adapters() -> Dict[str, bool]:
    """
    测试所有可用适配器 - AI便捷测试函数

    Returns:
        Dict[str, bool]: 各适配器的可用性状态
    """
    results = {}
    adapter_types = ["mock", "akshare", "tushare", "qmt"]

    for adapter_type in adapter_types:
        try:
            adapter = create_data_adapter(adapter_type)
            if adapter:
                await adapter.initialize()
                results[adapter_type] = await adapter.test_connection()
            else:
                results[adapter_type] = False
        except Exception as e:
            logger.error(f"测试适配器 {adapter_type} 失败: {e}")
            results[adapter_type] = False

    return results


# AI使用指南
"""
🤖 AI使用指南:

1. 创建数据适配器:
   >>> adapter = create_data_adapter('akshare')
   >>> await adapter.initialize()

2. 检查数据源可用性:
   >>> info = await adapter.get_info()
   >>> print(f"数据源可用: {info.is_available}")

3. 下载数据:
   >>> request = DownloadRequest('stock_basic', {'symbol': '000001.SZ'})
   >>> result = await adapter.download_data(request)
   >>> print(f"下载成功: {result.success}, 记录数: {result.record_count}")

4. 测试所有适配器:
   >>> statuses = await test_all_adapters()
   >>> print(f"可用适配器: {[k for k, v in statuses.items() if v]}")

设计优势:
- 统一接口: 所有数据源使用相同的调用方式
- 错误处理: 完善的异常处理和日志记录
- 状态管理: 自动检测和刷新数据源状态
- 模拟支持: 提供Mock适配器用于测试
- AI友好: 清晰的类结构和方法命名
"""
