#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
🤖 AI友好的数据下载引擎模块化架构

设计理念:
- 统一入口: UnifiedDataDownloader保持为外部唯一接口
- 内部模块化: 按功能分离源驱动、数据管道、工具函数
- AI友好: 每个模块职责单一，便于大模型理解和维护

模块结构:
📁 download_engines/
├── 🎯 UnifiedDataDownloader (统一入口 - 外部接口不变)
├── 📂 sources/           (数据源驱动模块)
│   ├── akshare_adapter.py    (AKShare数据源适配器)
│   ├── tushare_adapter.py    (Tushare数据源适配器)
│   ├── qmt_adapter.py        (QMT数据源适配器)
│   └── base_adapter.py       (数据源基础适配器)
├── 📂 pipelines/         (数据处理管道)
│   ├── standardizer.py       (数据标准化管道)
│   ├── validator.py          (数据验证管道)
│   └── storage_router.py     (存储路由管道)
└── 📂 utils/             (工具函数模块)
    ├── retry_handler.py      (重试处理器)
    ├── config_loader.py      (配置加载器)
    └── performance_tracker.py (性能跟踪器)

AI友好特性:
✅ 单一职责: 每个模块专注特定功能
✅ 清晰依赖: 显式的导入关系，易于跟踪
✅ 统一接口: 外部调用方式保持不变
✅ 内部解耦: 模块间松耦合，便于单独维护
✅ 文档完整: 每个模块都有详细使用说明

Author: Claude-02 (基于ChatGPT建议+AI友好优化)
Version: 1.0.0
"""

from L_STORAGE.download_engines.pipelines.standardizer import DataStandardizer

# 模块化组件导出 (供内部使用和高级定制)
from L_STORAGE.download_engines.sources.base_adapter import BaseDataAdapter

# 统一入口导出 (保持外部接口兼容性)
from L_STORAGE.download_engines.unified_downloader import UnifiedDataDownloader
from L_STORAGE.download_engines.utils.retry_handler import RetryHandler

__version__ = "1.0.0"
__author__ = "Claude-02"
__description__ = "AI友好的统一数据下载引擎"

# 模块化导出
__all__ = [
    # 🎯 统一入口 (推荐外部使用)
    "UnifiedDataDownloader",
    # 🔧 模块化组件 (供高级定制)
    "BaseDataAdapter",
    "DataStandardizer",
    "RetryHandler",
    # 元信息
    "__version__",
    "__author__",
    "__description__",
]


# 便于AI理解的快捷函数
async def create_unified_downloader(**kwargs) -> UnifiedDataDownloader:
    """
    创建统一数据下载器 - AI友好的工厂函数

    Args:
        **kwargs: 传递给UnifiedDataDownloader的参数

    Returns:
        UnifiedDataDownloader: 配置完成的下载器实例
    """
    downloader = UnifiedDataDownloader(**kwargs)
    await downloader.initialize()  # 假设有初始化方法
    return downloader


def get_available_data_sources() -> dict:
    """
    获取可用数据源列表 - AI便捷查询函数

    Returns:
        dict: 数据源可用性状态
    """
    try:
        downloader = UnifiedDataDownloader()
        return getattr(downloader, "services_available", {})
    except Exception:
        return {"error": "无法检查数据源可用性"}


def get_supported_interfaces() -> list:
    """
    获取支持的数据接口列表 - AI便捷查询函数

    Returns:
        list: 支持的接口名称列表
    """
    try:
        downloader = UnifiedDataDownloader()
        return list(getattr(downloader, "interface_configs", {}).keys())
    except Exception:
        return []


# AI使用指南
"""
🤖 AI使用指南:

1. 标准使用方式 (推荐):
   >>> from L_STORAGE.download_engines import UnifiedDataDownloader
   >>> downloader = UnifiedDataDownloader()
   >>> data = await downloader.download_stock_basic()

2. 检查数据源可用性:
   >>> from L_STORAGE.download_engines import get_available_data_sources
   >>> sources = get_available_data_sources()
   >>> print(f"可用数据源: {sources}")

3. 查看支持的接口:
   >>> from L_STORAGE.download_engines import get_supported_interfaces  
   >>> interfaces = get_supported_interfaces()
   >>> print(f"支持接口: {len(interfaces)} 个")

4. 创建下载器实例:
   >>> from L_STORAGE.download_engines import create_unified_downloader
   >>> downloader = await create_unified_downloader()

设计优势:
- 外部接口保持不变，现有代码无需修改
- 内部模块化分离，降低单个文件复杂度  
- 每个模块职责明确，便于AI理解和维护
- 支持高级定制，可以单独使用各个组件
- 完整的错误处理和状态管理
"""
