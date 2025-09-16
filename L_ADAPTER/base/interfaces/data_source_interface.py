"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 数据源适配器统一接口定义
Dependencies: abc、typing、datetime
Status: Development

Description:
    定义数据源适配器的统一接口标准，
    所有数据源适配器(AKShare/Tushare/QMT等)必须实现此接口。

Change History:
- v1.0 (2025-08-28): 初始版本，定义数据源适配器统一接口
"""

from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import Any, Dict, List, Optional, AsyncIterator
from L_ADAPTER.base.models.data_schemas import (
    StandardStockData, 
    StandardKlineData, 
    StandardTick,
    StandardFinancial,
    StandardNews,
    DataRequest
)
from L_ADAPTER.base.models.response_models import DataResponse, HealthResponse
from L_ADAPTER.base.models.adapter_models import HealthStatus, AdapterInfo


class IDataSourceAdapter(ABC):
    """数据源适配器统一接口
    
    所有数据源适配器(AKShare、Tushare、QMT等)必须实现此接口，
    提供统一的数据获取能力。
    """
    
    # ============ 生命周期管理 ============
    
    @abstractmethod
    async def initialize(self) -> None:
        """初始化适配器
        
        初始化连接、认证、配置等，准备开始数据服务。
        
        Raises:
            AdapterError: 初始化失败时抛出
        """
        pass
    
    @abstractmethod
    async def shutdown(self) -> None:
        """关闭适配器
        
        清理资源、关闭连接，优雅退出。
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> HealthResponse:
        """健康检查
        
        检查适配器状态、连接状态、API可用性等。
        
        Returns:
            HealthResponse: 详细的健康状态信息
        """
        pass
    
    @abstractmethod
    async def get_adapter_info(self) -> AdapterInfo:
        """获取适配器信息
        
        Returns:
            AdapterInfo: 适配器详细信息
        """
        pass
    
    # ============ 基础数据获取 ============
    
    @abstractmethod
    async def get_stock_list(self, market: Optional[str] = None) -> DataResponse:
        """获取股票列表
        
        Args:
            market: 市场代码 ('SH', 'SZ', None为全部)
            
        Returns:
            DataResponse: 股票列表响应
        """
        pass
    
    @abstractmethod
    async def get_stock_info(self, symbol: str) -> DataResponse:
        """获取股票基本信息
        
        Args:
            symbol: 股票代码 (格式: 000001.SZ)
            
        Returns:
            DataResponse: 股票基本信息
        """
        pass
    
    @abstractmethod
    async def get_stock_kline(self, 
                            symbol: str,
                            period: str = "1d",
                            start_date: Optional[date] = None,
                            end_date: Optional[date] = None,
                            adjust: str = "qfq") -> DataResponse:
        """获取K线数据
        
        Args:
            symbol: 股票代码
            period: K线周期 ('1min', '5min', '15min', '30min', '1h', '1d', '1w', '1M')
            start_date: 开始日期
            end_date: 结束日期  
            adjust: 复权类型 ('qfq'前复权, 'hfq'后复权, None不复权)
            
        Returns:
            DataResponse: K线数据响应
        """
        pass
    
    @abstractmethod
    async def get_realtime_data(self, symbols: List[str]) -> DataResponse:
        """获取实时行情数据
        
        Args:
            symbols: 股票代码列表
            
        Returns:
            DataResponse: 实时行情数据
        """
        pass
    
    # ============ 扩展数据获取 ============
    
    async def get_tick_data(self, 
                          symbol: str,
                          date: date) -> DataResponse:
        """获取逐笔数据(可选实现)
        
        Args:
            symbol: 股票代码
            date: 交易日期
            
        Returns:
            DataResponse: 逐笔数据响应
        """
        # 默认实现：不支持
        from L_ADAPTER.base.exceptions.adapter_exceptions import UnsupportedOperationError
        raise UnsupportedOperationError(f"{self.__class__.__name__} does not support tick data")
    
    async def get_financial_data(self, 
                               symbol: str,
                               report_period: Optional[date] = None) -> DataResponse:
        """获取财务数据(可选实现)
        
        Args:
            symbol: 股票代码
            report_period: 报告期，None为最新
            
        Returns:
            DataResponse: 财务数据响应
        """
        # 默认实现：不支持
        from L_ADAPTER.base.exceptions.adapter_exceptions import UnsupportedOperationError
        raise UnsupportedOperationError(f"{self.__class__.__name__} does not support financial data")
    
    async def get_news_data(self, 
                          symbol: Optional[str] = None,
                          start_date: Optional[date] = None,
                          end_date: Optional[date] = None) -> DataResponse:
        """获取新闻数据(可选实现)
        
        Args:
            symbol: 股票代码，None为全市场新闻
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            DataResponse: 新闻数据响应  
        """
        # 默认实现：不支持
        from L_ADAPTER.base.exceptions.adapter_exceptions import UnsupportedOperationError
        raise UnsupportedOperationError(f"{self.__class__.__name__} does not support news data")
    
    # ============ 批量数据处理 ============
    
    async def batch_get_stock_data(self, 
                                 symbols: List[str],
                                 data_type: str = "basic",
                                 **kwargs) -> DataResponse:
        """批量获取股票数据
        
        Args:
            symbols: 股票代码列表
            data_type: 数据类型 ('basic', 'kline', 'realtime')
            **kwargs: 其他参数
            
        Returns:
            DataResponse: 批量数据响应
        """
        # 默认实现：循环调用单个接口
        results = []
        errors = []
        
        for symbol in symbols:
            try:
                if data_type == "basic":
                    response = await self.get_stock_info(symbol)
                elif data_type == "realtime": 
                    response = await self.get_realtime_data([symbol])
                else:
                    continue
                
                if response.is_successful and response.data:
                    results.extend(response.data if isinstance(response.data, list) else [response.data])
                else:
                    errors.append(f"{symbol}: {response.error_message}")
                    
            except Exception as e:
                errors.append(f"{symbol}: {str(e)}")
        
        return DataResponse(
            status="partial_success" if errors else "success",
            success=len(results) > 0,
            data=results,
            count=len(results),
            request_id=f"batch_{datetime.now().isoformat()}",
            adapter_name=self.__class__.__name__,
            timestamp=datetime.now(),
            processing_time=0.0,  # 需要实际测量
            error_message="; ".join(errors) if errors else None
        )
    
    # ============ 数据流订阅 ============ 
    
    async def subscribe_realtime_data(self, 
                                    symbols: List[str]) -> AsyncIterator[StandardStockData]:
        """订阅实时数据流(可选实现)
        
        Args:
            symbols: 股票代码列表
            
        Yields:
            StandardStockData: 实时股票数据
        """
        # 默认实现：不支持
        from L_ADAPTER.base.exceptions.adapter_exceptions import UnsupportedOperationError
        raise UnsupportedOperationError(f"{self.__class__.__name__} does not support data subscription")
    
    async def unsubscribe_realtime_data(self, symbols: List[str]) -> bool:
        """取消订阅实时数据(可选实现)
        
        Args:
            symbols: 股票代码列表
            
        Returns:
            bool: 是否成功取消订阅
        """
        # 默认实现：不支持
        return False
    
    # ============ 配置和管理 ============
    
    @abstractmethod
    async def get_supported_markets(self) -> List[str]:
        """获取支持的市场列表
        
        Returns:
            List[str]: 支持的市场代码列表
        """
        pass
    
    @abstractmethod
    async def get_supported_data_types(self) -> List[str]:
        """获取支持的数据类型
        
        Returns:
            List[str]: 支持的数据类型列表
        """
        pass
    
    async def get_rate_limit_info(self) -> Dict[str, Any]:
        """获取限流信息
        
        Returns:
            Dict[str, Any]: 限流配置和使用情况
        """
        return {
            "rate_limit": getattr(self, 'rate_limit', None),
            "quota_limit": getattr(self, 'quota_limit', None),
            "current_usage": getattr(self, 'current_usage', 0),
            "reset_time": getattr(self, 'reset_time', None)
        }
    
    # ============ 缓存控制 ============
    
    async def clear_cache(self, symbol: Optional[str] = None) -> bool:
        """清理缓存
        
        Args:
            symbol: 股票代码，None为清理全部缓存
            
        Returns:
            bool: 是否成功清理
        """
        # 默认实现：无缓存
        return True
    
    async def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息
        
        Returns:
            Dict[str, Any]: 缓存统计信息
        """
        return {
            "cache_enabled": False,
            "cache_size": 0,
            "hit_rate": 0.0,
            "miss_rate": 0.0
        }