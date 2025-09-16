"""
市场数据服务模块

提供统一的市场数据服务，包括：
- 实时行情数据获取和订阅
- 历史数据查询和管理
- 数据质量监控和验证
- 多数据源适配和路由
"""

from L_SERVICE.market_data_service.services.market_data_service import MarketDataService
from L_SERVICE.market_data_service.models.market_models import MarketDataRequest, MarketDataResponse
from L_SERVICE.market_data_service.models.realtime_models import RealtimeSubscription, TickData
from L_SERVICE.market_data_service.interfaces.market_data_interface import IMarketDataProvider

__all__ = [
    'MarketDataService',
    'MarketDataRequest',
    'MarketDataResponse', 
    'RealtimeSubscription',
    'TickData',
    'IMarketDataProvider'
]