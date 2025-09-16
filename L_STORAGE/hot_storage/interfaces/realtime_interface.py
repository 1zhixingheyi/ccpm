#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-01
Purpose: 实时数据服务接口定义
Dependencies: abc, typing, asyncio
Status: Active

Description:
    实时数据服务接口定义，专门用于股票行情、交易信号等实时数据的
    发布订阅和缓存管理，支持高频数据流处理。
"""

from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any, AsyncIterator, Callable, Dict, List, Optional

from pydantic import BaseModel


class DataPriority(str, Enum):
    """数据优先级"""

    CRITICAL = "critical"  # 关键数据，立即处理
    HIGH = "high"  # 高优先级
    NORMAL = "normal"  # 普通优先级
    LOW = "low"  # 低优先级


class SubscriptionType(str, Enum):
    """订阅类型"""

    TICK = "tick"  # 逐笔数据
    KLINE = "kline"  # K线数据
    ORDER_BOOK = "order_book"  # 订单簿
    TRADE = "trade"  # 成交数据
    QUOTE = "quote"  # 报价数据
    INDEX = "index"  # 指数数据
    NEWS = "news"  # 新闻数据
    SIGNAL = "signal"  # 交易信号


class RealtimeMessage(BaseModel):
    """实时消息模型"""

    message_id: str
    channel: str
    data_type: SubscriptionType
    symbol: str
    data: Dict[str, Any]
    timestamp: datetime
    sequence_id: Optional[int] = None
    priority: DataPriority = DataPriority.NORMAL
    source: str = "unknown"

    def get_cache_key(self) -> str:
        """生成缓存键"""
        return f"realtime:{self.data_type.value}:{self.symbol}:{int(self.timestamp.timestamp())}"


class SubscriptionFilter(BaseModel):
    """订阅过滤器"""

    symbols: Optional[List[str]] = None  # 股票代码过滤
    data_types: Optional[List[SubscriptionType]] = None  # 数据类型过滤
    priority_min: DataPriority = DataPriority.LOW  # 最低优先级
    custom_filter: Optional[Callable[[RealtimeMessage], bool]] = None  # 自定义过滤函数


class IRealtimeDataService(ABC):
    """
    实时数据服务接口
    专门用于高频实时数据的处理和分发
    """

    @abstractmethod
    async def cache_realtime_data(
        self,
        symbol: str,
        data_type: SubscriptionType,
        data: Dict[str, Any],
        ttl: Optional[int] = None,
    ) -> bool:
        """
        缓存实时数据

        Args:
            symbol: 股票代码
            data_type: 数据类型
            data: 数据内容
            ttl: 生存时间

        Returns:
            bool: 缓存成功返回True
        """
        pass

    @abstractmethod
    async def get_realtime_data(
        self, symbol: str, data_type: SubscriptionType, max_age_seconds: int = 60
    ) -> Optional[Dict[str, Any]]:
        """
        获取实时数据

        Args:
            symbol: 股票代码
            data_type: 数据类型
            max_age_seconds: 最大数据年龄(秒)

        Returns:
            Optional[Dict]: 数据内容，超时或不存在返回None
        """
        pass

    @abstractmethod
    async def get_latest_data_batch(
        self, symbols: List[str], data_type: SubscriptionType, limit: int = 100
    ) -> Dict[str, Dict[str, Any]]:
        """
        批量获取最新数据

        Args:
            symbols: 股票代码列表
            data_type: 数据类型
            limit: 每个股票的最大数据条数

        Returns:
            Dict[str, Dict]: 按股票代码分组的数据
        """
        pass

    @abstractmethod
    async def cleanup_expired_data(self, older_than_hours: int = 24) -> int:
        """
        清理过期实时数据

        Args:
            older_than_hours: 保留时间(小时)

        Returns:
            int: 清理的数据条数
        """
        pass


class IDataPublisher(ABC):
    """
    数据发布者接口
    用于向Redis频道发布实时数据
    """

    @abstractmethod
    async def publish_market_data(
        self,
        symbol: str,
        data_type: SubscriptionType,
        data: Dict[str, Any],
        priority: DataPriority = DataPriority.NORMAL,
    ) -> int:
        """
        发布市场数据

        Args:
            symbol: 股票代码
            data_type: 数据类型
            data: 数据内容
            priority: 优先级

        Returns:
            int: 接收消息的订阅者数量
        """
        pass

    @abstractmethod
    async def publish_trading_signal(
        self,
        strategy_id: str,
        signal_data: Dict[str, Any],
        target_symbols: Optional[List[str]] = None,
    ) -> int:
        """
        发布交易信号

        Args:
            strategy_id: 策略ID
            signal_data: 信号数据
            target_symbols: 目标股票(None表示广播)

        Returns:
            int: 接收信号的订阅者数量
        """
        pass

    @abstractmethod
    async def publish_system_event(
        self,
        event_type: str,
        event_data: Dict[str, Any],
        priority: DataPriority = DataPriority.NORMAL,
    ) -> int:
        """
        发布系统事件

        Args:
            event_type: 事件类型
            event_data: 事件数据
            priority: 优先级

        Returns:
            int: 接收事件的订阅者数量
        """
        pass


class IDataSubscriber(ABC):
    """
    数据订阅者接口
    用于订阅Redis频道的实时数据流
    """

    @abstractmethod
    async def subscribe_market_data(
        self,
        symbols: List[str],
        data_types: List[SubscriptionType],
        filter_config: Optional[SubscriptionFilter] = None,
    ) -> AsyncIterator[RealtimeMessage]:
        """
        订阅市场数据

        Args:
            symbols: 股票代码列表
            data_types: 数据类型列表
            filter_config: 过滤配置

        Yields:
            RealtimeMessage: 实时消息
        """
        pass

    @abstractmethod
    async def subscribe_trading_signals(
        self, strategy_ids: Optional[List[str]] = None
    ) -> AsyncIterator[RealtimeMessage]:
        """
        订阅交易信号

        Args:
            strategy_ids: 策略ID列表，None表示订阅所有

        Yields:
            RealtimeMessage: 交易信号消息
        """
        pass

    @abstractmethod
    async def subscribe_system_events(
        self, event_types: Optional[List[str]] = None
    ) -> AsyncIterator[RealtimeMessage]:
        """
        订阅系统事件

        Args:
            event_types: 事件类型列表，None表示订阅所有

        Yields:
            RealtimeMessage: 系统事件消息
        """
        pass

    @abstractmethod
    async def unsubscribe(self, channels: Optional[List[str]] = None) -> None:
        """
        取消订阅

        Args:
            channels: 频道列表，None表示取消所有订阅
        """
        pass

    @abstractmethod
    async def get_subscription_status(self) -> Dict[str, Any]:
        """
        获取订阅状态

        Returns:
            Dict[str, Any]: 订阅状态信息
        """
        pass


class ICacheWarmup(ABC):
    """
    缓存预热接口
    """

    @abstractmethod
    async def warmup_popular_data(self, symbol_list: List[str]) -> int:
        """预热热门数据"""
        pass

    @abstractmethod
    async def warmup_strategy_data(self, strategy_id: str) -> int:
        """预热策略相关数据"""
        pass

    @abstractmethod
    async def schedule_warmup(
        self, cron_expression: str, warmup_config: Dict[str, Any]
    ) -> str:
        """调度缓存预热任务"""
        pass

    @abstractmethod
    async def get_warmup_status(self) -> Dict[str, Any]:
        """获取预热状态"""
        pass
