#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
🔧 one_click_downloader 兼容性包装模块

创建目的: 解决文档引用与实际实现不一致的历史技术债务
文档来源: docs/临时对话.ipynb:978, 1080 引用此模块作为唯一用户入口
实际实现: L_STORAGE/download_engines/unified_downloader.py

兼容性策略:
✅ 提供文档期望的one_click_downloader入口点
✅ 内部委托给实际的unified_downloader实现
✅ 保持轻量级包装，不重复业务逻辑
✅ 添加适当的历史背景注释便于理解

历史背景:
- 2025-09-02五层架构重命名过程中的遗留文档引用
- 文档将此模块标注为"唯一用户入口"但实际未实现
- 为保持文档兼容性而创建的技术债务修复模块
"""

import logging
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Union

import pandas as pd

# 导入实际的统一下载器实现
from L_STORAGE.download_engines.unified_downloader import UnifiedDataDownloader

logger = logging.getLogger(__name__)


class OneClickDownloader:
    """
    一键数据下载器 - 兼容性包装类

    这是一个轻量级包装类，将调用委托给实际的UnifiedDownloader实现。
    设计目的是解决文档引用与实际代码结构不匹配的技术债务。
    """

    def __init__(self):
        """初始化一键下载器"""
        self._unified_downloader = UnifiedDataDownloader()
        logger.info(
            "OneClickDownloader 兼容性包装初始化完成，委托给UnifiedDataDownloader"
        )

    async def download_stock_data(
        self,
        symbol: str,
        start_date: Optional[Union[str, datetime, date]] = None,
        end_date: Optional[Union[str, datetime, date]] = None,
        data_type: str = "daily",
        source: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        下载股票数据 - 委托给统一下载器

        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            data_type: 数据类型 (daily, minute, etc.)
            source: 数据源 (可选，自动选择最优)

        Returns:
            包含股票数据的DataFrame
        """
        logger.debug(f"OneClickDownloader委托下载股票数据: {symbol}")
        return await self._unified_downloader.download_stock_data(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            data_type=data_type,
            source=source,
        )

    async def download_financial_data(
        self, symbol: str, report_type: str = "balance_sheet", period: str = "annual"
    ) -> pd.DataFrame:
        """
        下载财务数据 - 委托给统一下载器

        Args:
            symbol: 股票代码
            report_type: 报告类型
            period: 报告期间

        Returns:
            包含财务数据的DataFrame
        """
        logger.debug(f"OneClickDownloader委托下载财务数据: {symbol}")
        return await self._unified_downloader.download_financial_data(
            symbol=symbol, report_type=report_type, period=period
        )

    async def download_market_data(self, data_type: str, **kwargs) -> pd.DataFrame:
        """
        下载市场数据 - 委托给统一下载器

        Args:
            data_type: 数据类型
            **kwargs: 其他参数

        Returns:
            包含市场数据的DataFrame
        """
        logger.debug(f"OneClickDownloader委托下载市场数据: {data_type}")
        return await self._unified_downloader.download_market_data(
            data_type=data_type, **kwargs
        )

    def get_supported_sources(self) -> List[str]:
        """获取支持的数据源列表"""
        return self._unified_downloader.get_supported_sources()

    def get_health_status(self) -> Dict[str, Any]:
        """获取下载器健康状态"""
        base_status = self._unified_downloader.get_health_status()
        base_status.update(
            {
                "wrapper_type": "OneClickDownloader_compatibility_wrapper",
                "creation_reason": "Fix historical technical debt from docs reference",
                "delegate_to": "UnifiedDataDownloader",
            }
        )
        return base_status


# 便于直接导入使用的实例和函数
_default_downloader = None


def get_one_click_downloader() -> OneClickDownloader:
    """获取默认的一键下载器实例 (单例模式)"""
    global _default_downloader
    if _default_downloader is None:
        _default_downloader = OneClickDownloader()
    return _default_downloader


# 便于文档中直接使用的快捷函数
async def download_stock_data(
    symbol: str,
    start_date: Optional[Union[str, datetime, date]] = None,
    end_date: Optional[Union[str, datetime, date]] = None,
    data_type: str = "daily",
    source: Optional[str] = None,
) -> pd.DataFrame:
    """便捷的股票数据下载函数"""
    downloader = get_one_click_downloader()
    return await downloader.download_stock_data(
        symbol=symbol,
        start_date=start_date,
        end_date=end_date,
        data_type=data_type,
        source=source,
    )


async def download_financial_data(
    symbol: str, report_type: str = "balance_sheet", period: str = "annual"
) -> pd.DataFrame:
    """便捷的财务数据下载函数"""
    downloader = get_one_click_downloader()
    return await downloader.download_financial_data(
        symbol=symbol, report_type=report_type, period=period
    )


async def download_market_data(data_type: str, **kwargs) -> pd.DataFrame:
    """便捷的市场数据下载函数"""
    downloader = get_one_click_downloader()
    return await downloader.download_market_data(data_type=data_type, **kwargs)


# 模块级别的元信息
__version__ = "1.0.0-compatibility"
__author__ = "Claude Code Assistant"
__purpose__ = "Historical technical debt fix - docs reference compatibility"
__delegate_to__ = "L_STORAGE.download_engines.unified_downloader"

if __name__ == "__main__":
    # 简单的兼容性验证
    async def test_compatibility():
        """测试兼容性包装是否正常工作"""
        print("🔧 OneClickDownloader兼容性测试")
        downloader = get_one_click_downloader()

        print(f"✅ 支持的数据源: {downloader.get_supported_sources()}")
        print(f"✅ 健康状态: {downloader.get_health_status()}")
        print("✅ 兼容性包装模块创建成功")

    import asyncio

    asyncio.run(test_compatibility())
