"""
市场数据服务接口定义

定义市场数据服务的扩展接口，在IMarketDataService基础上提供：
1. 数据提供者接口
2. 订阅管理接口
3. 数据质量监控接口
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, AsyncIterator
from datetime import datetime

from L_SERVICE.market_data_service.models.market_models import MarketDataRequest, OHLCV, StockInfo, DataQualityMetrics
from L_SERVICE.market_data_service.models.realtime_models import TickData, Level2Data, TradeData
from L_SERVICE.market_data_service.models.subscription_models import SubscriptionRequest, SubscriptionMetrics


class IMarketDataProvider(ABC):
    """市场数据提供者接口"""
    
    @abstractmethod
    async def fetch_real_time_data(self, symbols: List[str]) -> Dict[str, TickData]:
        """获取实时数据"""
        pass
    
    @abstractmethod
    async def fetch_historical_data(self, request: MarketDataRequest) -> List[OHLCV]:
        """获取历史数据"""
        pass
    
    @abstractmethod
    async def fetch_stock_info(self, symbol: str) -> StockInfo:
        """获取股票信息"""
        pass
    
    @abstractmethod
    async def check_health(self) -> bool:
        """健康检查"""
        pass


class ISubscriptionManager(ABC):
    """订阅管理器接口"""
    
    @abstractmethod
    async def create_subscription(self, request: SubscriptionRequest) -> str:
        """创建订阅"""
        pass
    
    @abstractmethod
    async def cancel_subscription(self, subscription_id: str) -> bool:
        """取消订阅"""
        pass
    
    @abstractmethod
    async def get_subscription_metrics(self, subscription_id: str) -> SubscriptionMetrics:
        """获取订阅指标"""
        pass


class IDataQualityMonitor(ABC):
    """数据质量监控接口"""
    
    @abstractmethod
    async def validate_real_time_data(self, data: Dict[str, TickData]) -> DataQualityMetrics:
        """验证实时数据质量"""
        pass
    
    @abstractmethod
    async def validate_historical_data(self, data: List[OHLCV], 
                                     request: MarketDataRequest) -> DataQualityMetrics:
        """验证历史数据质量"""
        pass