"""
Portfolio Service Adapters
=========================

Version: 1.0.0
Author: Portfolio Service Team
Last Update: 2025-08-31

适配器模块，提供外部系统的标准化接口
"""

from L_SERVICE.portfolio_service.adapters.storage_adapter import PortfolioStorageAdapter

__all__ = [
    "PortfolioStorageAdapter"
]