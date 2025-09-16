#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-01
Purpose: Redis发布订阅服务实现
Dependencies: aioredis, asyncio
Status: Active

Description:
    Redis发布订阅服务，专门用于实时数据流分发和事件驱动架构，
    支持高性能消息发布和智能订阅管理。
"""

import asyncio
import json
import logging
import time
from datetime import datetime
from typing import Any, AsyncIterator, Callable, Dict, List, Optional, Set

from L_STORAGE.hot_storage.interfaces.realtime_interface import (
    DataPriority,
    IDataPublisher,
    IDataSubscriber,
    RealtimeMessage,
    SubscriptionFilter,
    SubscriptionType,
)
from L_STORAGE.hot_storage.models.cache_schemas import RealtimeDataSchema
from L_STORAGE.hot_storage.services.redis_service import RedisService

logger = logging.getLogger(__name__)


class PubSubService(IDataPublisher, IDataSubscriber):
    """
    Redis发布订阅核心服务
    实现高性能实时数据发布和订阅功能
    """

    def __init__(self, redis_service: RedisService):
        self.redis_service = redis_service
        self.logger = logging.getLogger(__name__)

        # 订阅管理
        self._active_subscriptions: Set[str] = set()
        self._subscription_callbacks: Dict[str, List[Callable]] = {}
        self._pubsub_client = None

    async def publish_market_data(
        self,
        symbol: str,
        data_type: SubscriptionType,
        data: Dict[str, Any],
        priority: DataPriority = DataPriority.NORMAL,
    ) -> int:
        """发布市场数据"""
        try:
            channel = f"market:{data_type.value}:{symbol}"

            message = RealtimeMessage(
                message_id=f"{symbol}_{int(datetime.now().timestamp())}",
                channel=channel,
                data_type=data_type,
                symbol=symbol,
                data=data,
                timestamp=datetime.now(),
                priority=priority,
                source="market_data_service",
            )

            return await self.redis_service.publish(channel, message.dict())

        except Exception as e:
            self.logger.error(f"发布市场数据失败: {symbol}, {e}")
            return 0

    async def subscribe_market_data(
        self,
        symbols: List[str],
        data_types: List[SubscriptionType],
        filter_config: Optional[SubscriptionFilter] = None,
    ) -> AsyncIterator[RealtimeMessage]:
        """订阅市场数据"""
        try:
            channels = []
            for symbol in symbols:
                for data_type in data_types:
                    channel = f"market:{data_type.value}:{symbol}"
                    channels.append(channel)

            async for redis_message in self.redis_service.subscribe(channels):
                try:
                    message_data = redis_message["data"]
                    message = RealtimeMessage(**message_data)

                    # 应用过滤器
                    if filter_config and not self._apply_filter(message, filter_config):
                        continue

                    yield message

                except Exception as e:
                    self.logger.warning(f"消息解析失败: {e}")

        except Exception as e:
            self.logger.error(f"订阅市场数据失败: {e}")

    def _apply_filter(
        self, message: RealtimeMessage, filter_config: SubscriptionFilter
    ) -> bool:
        """应用订阅过滤器"""
        # 股票代码过滤
        if filter_config.symbols and message.symbol not in filter_config.symbols:
            return False

        # 数据类型过滤
        if (
            filter_config.data_types
            and message.data_type not in filter_config.data_types
        ):
            return False

        # 优先级过滤
        priority_values = {p: i for i, p in enumerate(DataPriority)}
        if (
            priority_values[message.priority]
            < priority_values[filter_config.priority_min]
        ):
            return False

        # 自定义过滤器
        if filter_config.custom_filter:
            try:
                return filter_config.custom_filter(message)
            except Exception as e:
                logger.warning(f"自定义过滤器执行失败: {e}")
                return True

        return True


class RealtimeDataPublisher(IDataPublisher):
    """实时数据发布器"""

    def __init__(self, pub_sub_service: PubSubService):
        self.pub_sub = pub_sub_service

    async def publish_market_data(
        self,
        symbol: str,
        data_type: SubscriptionType,
        data: Dict[str, Any],
        priority: DataPriority = DataPriority.NORMAL,
    ) -> int:
        return await self.pub_sub.publish_market_data(symbol, data_type, data, priority)


class MarketDataSubscriber(IDataSubscriber):
    """市场数据订阅器"""

    def __init__(self, pub_sub_service: PubSubService):
        self.pub_sub = pub_sub_service

    async def subscribe_market_data(
        self,
        symbols: List[str],
        data_types: List[SubscriptionType],
        filter_config: Optional[SubscriptionFilter] = None,
    ) -> AsyncIterator[RealtimeMessage]:
        async for message in self.pub_sub.subscribe_market_data(
            symbols, data_types, filter_config
        ):
            yield message
