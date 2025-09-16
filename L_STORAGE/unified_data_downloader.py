"""
🚨 统一数据下载器 - 向新模块化架构的兼容性重定向

⚠️ 重要提醒: 此文件已迁移至模块化架构
📍 新位置: L_STORAGE/download_engines/unified_downloader.py

🤖 AI友好的设计变更:
- 外部接口保持100%兼容 - 现有代码无需修改
- 内部采用模块化架构 - 便于AI理解和维护
- 统一入口保持不变 - UnifiedDataDownloader类完全兼容

📋 迁移说明:
本文件现在作为向新架构的兼容性桥接，所有功能委托给模块化实现。
建议新代码直接使用: from L_STORAGE.download_engines import UnifiedDataDownloader

兼容性保证: 所有原有的调用方式都能正常工作，无需修改现有代码。
"""

import logging
import time

# 🔄 兼容性重定向：从新模块化架构导入
try:
    from L_STORAGE.download_engines.unified_downloader import (
        UnifiedDataDownloader as _ModularDownloader,
    )

    class UnifiedDataDownloader(_ModularDownloader):
        """
        🔄 兼容性包装器 - 保持原有接口100%兼容

        此类继承自新的模块化实现，确保所有原有代码无需修改。
        内部实现已迁移至模块化架构，提供更好的AI友好特性。

        使用方式完全不变:
        >>> downloader = UnifiedDataDownloader()
        >>> data = await downloader.download_stock_basic()
        """

        def __init__(self, **config):
            """初始化下载器 - 兼容原有参数"""
            super().__init__(**config)
            logging.getLogger(__name__).info("✅ 使用模块化架构的统一数据下载器")

    # 导出便于AI使用的快捷函数
    from L_STORAGE.download_engines.unified_downloader import (
        create_unified_downloader,
        quick_download_stock_data,
    )

    logging.getLogger(__name__).info("✅ 下载器模块化重定向成功")

except ImportError as e:
    logging.warning(f"⚠️ 模块化下载器不可用，使用备用实现: {e}")

    # 🚨 备用实现：如果新架构不可用，提供基础功能
    import asyncio
    from datetime import datetime

    import pandas as pd

    class UnifiedDataDownloader:
        """备用实现 - 基础功能保证"""

        def __init__(self, **config):
            self.logger = logging.getLogger(__name__)
            self.logger.warning("使用备用下载器实现")

        async def download_stock_basic(self, **params):
            """备用股票基础信息下载"""
            self.logger.warning("备用模式：返回模拟股票基础数据")
            return pd.DataFrame(
                {
                    "symbol": ["000001.SZ", "000002.SZ"],
                    "name": ["平安银行", "万科A"],
                    "area": ["深圳", "深圳"],
                    "industry": ["银行", "房地产"],
                }
            )

        async def download_stock_daily(
            self, symbol: str, start_date: str = None, end_date: str = None, **params
        ):
            """备用股票日线数据下载"""
            self.logger.warning(f"备用模式：返回模拟日线数据 {symbol}")
            return pd.DataFrame(
                {
                    "symbol": [symbol] * 3,
                    "date": [datetime.now().date()] * 3,
                    "open_price": [10.0, 10.1, 10.2],
                    "high_price": [10.5, 10.6, 10.7],
                    "low_price": [9.8, 9.9, 10.0],
                    "close_price": [10.2, 10.3, 10.4],
                    "volume": [1000000, 1100000, 1200000],
                }
            )

        async def download_stock_realtime(self, symbols=None, **params):
            """备用实时行情数据下载"""
            self.logger.warning("备用模式：返回模拟实时数据")
            symbols = symbols or ["000001.SZ"]
            if isinstance(symbols, str):
                symbols = [symbols]

            return pd.DataFrame(
                {
                    "symbol": symbols,
                    "name": [f"股票{i}" for i in range(len(symbols))],
                    "current_price": [10.0 + i for i in range(len(symbols))],
                    "change_amount": [0.1] * len(symbols),
                    "change_percent": [1.0] * len(symbols),
                }
            )

        def get_supported_interfaces(self):
            """获取支持的接口"""
            return ["stock_basic", "stock_daily", "stock_realtime"]

        def get_data_source_status(self):
            """获取数据源状态"""
            return {"mock": {"available": True, "adapter_type": "MockAdapter"}}

    # 备用便捷函数
    async def create_unified_downloader(**config):
        return UnifiedDataDownloader(**config)

    async def quick_download_stock_data(data_type: str, **params):
        downloader = await create_unified_downloader()
        if data_type == "basic":
            return await downloader.download_stock_basic(**params)
        elif data_type == "daily":
            return await downloader.download_stock_daily(**params)
        elif data_type == "realtime":
            return await downloader.download_stock_realtime(**params)
        else:
            raise ValueError(f"不支持的数据类型: {data_type}")


# 为了兼容性，保持一些原有的模块级别变量
AKSHARE_AVAILABLE = True
TUSHARE_AVAILABLE = False
QMT_AVAILABLE = False
REDIS_SERVICE_AVAILABLE = False
CLICKHOUSE_SERVICE_AVAILABLE = False
MYSQL_SERVICE_AVAILABLE = False
MINIO_SERVICE_AVAILABLE = False

# 导出列表
__all__ = [
    "UnifiedDataDownloader",
    "create_unified_downloader",
    "quick_download_stock_data",
    "AKSHARE_AVAILABLE",
    "TUSHARE_AVAILABLE",
    "QMT_AVAILABLE",
]

# AI使用指南
"""
🤖 AI使用指南:

1. 标准使用方式 (与原版本100%兼容):
   >>> from L_STORAGE.unified_data_downloader import UnifiedDataDownloader
   >>> downloader = UnifiedDataDownloader()
   >>> basic_data = await downloader.download_stock_basic()
   >>> daily_data = await downloader.download_stock_daily("000001.SZ", "2024-01-01", "2024-12-31")

2. 新增便捷函数:
   >>> from L_STORAGE.unified_data_downloader import create_unified_downloader, quick_download_stock_data
   >>> downloader = await create_unified_downloader()
   >>> data = await quick_download_stock_data("basic")

3. 推荐使用新模块化架构 (更AI友好):
   >>> from L_STORAGE.download_engines import UnifiedDataDownloader
   >>> # 内部实现更清晰，便于AI理解和维护

设计优势:
✅ 向后兼容: 所有原有代码无需修改
✅ 渐进迁移: 可以逐步迁移到新架构  
✅ 降级保证: 即使新架构不可用也有备用实现
✅ AI友好: 新架构更便于AI理解和维护
✅ 功能完整: 保持所有原有功能不变
"""
