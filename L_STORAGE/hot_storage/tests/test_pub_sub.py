#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
File Version: v1.0
Created Date: 2025-08-29
Author: Claude-01
Purpose: 发布订阅服务测试套件
"""

import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from config.configuration_manager import get_redis_config
from L_STORAGE.hot_storage.interfaces.realtime_interface import (
    DataPriority,
    SubscriptionType,
)
from L_STORAGE.hot_storage.models.cache_schemas import (
    CacheStrategy,
    CompressionPolicy,
    EvictionPolicy,
    SerializationPolicy,
    TTLPolicy,
)
from L_STORAGE.hot_storage.services.pub_sub_service import PubSubService


@pytest.mark.asyncio
async def test_pub_sub_basic_operations():
    """测试发布订阅基本操作"""
    # 创建配置
    config = RedisConfig(host="localhost", port=6379)
    strategy = CacheStrategy(
        name="pubsub_test",
        ttl_policy=TTLPolicy(name="pubsub_ttl"),
        eviction_policy=EvictionPolicy(),
        compression_policy=CompressionPolicy(),
        serialization_policy=SerializationPolicy(),
    )

    # 使用mock Redis
    with patch("aioredis.from_url") as mock_from_url:
        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(return_value=True)
        mock_redis.publish = AsyncMock(return_value=1)  # 1个订阅者

        # 模拟订阅功能
        async def mock_subscribe(*channels):
            for channel in channels:
                yield {"type": "subscribe", "channel": channel, "data": 1}
                yield {
                    "type": "message",
                    "channel": channel,
                    "data": b'{"test": "message"}',
                }

        mock_redis.subscribe = AsyncMock(return_value=mock_subscribe())
        mock_from_url.return_value = mock_redis

        # 创建发布订阅服务
        pubsub_service = PubSubService(config, strategy)
        await pubsub_service.connect()

        # 测试发布消息
        test_channel = "test_channel"
        test_message = {"type": "test", "data": "basic_ops_test"}

        subscriber_count = await pubsub_service.publish(test_channel, test_message)
        assert subscriber_count >= 0

        # 验证发布调用
        mock_redis.publish.assert_called_once()

        await pubsub_service.disconnect()


@pytest.mark.asyncio
async def test_realtime_data_publishing():
    """测试实时数据发布"""
    config = RedisConfig(host="localhost", port=6379)
    strategy = CacheStrategy(
        name="realtime_test",
        ttl_policy=TTLPolicy(name="realtime_ttl"),
        eviction_policy=EvictionPolicy(),
        compression_policy=CompressionPolicy(),
        serialization_policy=SerializationPolicy(),
    )

    with patch("aioredis.from_url") as mock_from_url:
        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(return_value=True)

        # 模拟发布到不同优先级频道
        publish_calls = []

        async def mock_publish(channel, message):
            publish_calls.append((channel, message))
            return 1

        mock_redis.publish = mock_publish
        mock_from_url.return_value = mock_redis

        pubsub_service = PubSubService(config, strategy)
        await pubsub_service.connect()

        # 测试不同优先级的实时数据
        realtime_data = [
            {
                "symbol": "000001.SZ",
                "price": 15.67,
                "volume": 1000000,
                "timestamp": datetime.now(),
                "priority": DataPriority.HIGH,
            },
            {
                "symbol": "000002.SZ",
                "price": 25.34,
                "volume": 500000,
                "timestamp": datetime.now(),
                "priority": DataPriority.MEDIUM,
            },
            {
                "symbol": "000003.SZ",
                "price": 8.91,
                "volume": 200000,
                "timestamp": datetime.now(),
                "priority": DataPriority.LOW,
            },
        ]

        # 发布实时数据
        for data in realtime_data:
            channel = f"market_data_{data['priority'].value}"
            await pubsub_service.publish_realtime_data(channel, data)

        # 验证所有数据都被发布
        assert len(publish_calls) == 3

        # 验证高优先级数据发布到正确频道
        high_priority_calls = [call for call in publish_calls if "HIGH" in call[0]]
        assert len(high_priority_calls) == 1

        await pubsub_service.disconnect()


@pytest.mark.asyncio
async def test_subscription_filtering():
    """测试订阅过滤"""
    config = RedisConfig(host="localhost", port=6379)
    strategy = CacheStrategy(
        name="filter_test",
        ttl_policy=TTLPolicy(name="filter_ttl"),
        eviction_policy=EvictionPolicy(),
        compression_policy=CompressionPolicy(),
        serialization_policy=SerializationPolicy(),
    )

    with patch("aioredis.from_url") as mock_from_url:
        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(return_value=True)

        # 模拟不同类型的消息
        test_messages = [
            {"type": "price_update", "symbol": "000001.SZ", "price": 15.67},
            {"type": "volume_update", "symbol": "000001.SZ", "volume": 1000000},
            {"type": "price_update", "symbol": "000002.SZ", "price": 25.34},
            {"type": "trade_signal", "symbol": "000001.SZ", "signal": "buy"},
            {"type": "price_update", "symbol": "000003.SZ", "price": 8.91},
        ]

        received_messages = []

        async def mock_subscribe(*channels):
            # 模拟订阅确认
            for channel in channels:
                yield {"type": "subscribe", "channel": channel, "data": 1}

            # 模拟接收消息
            for msg in test_messages:
                # 根据订阅类型过滤消息
                if any(
                    subscription_type.value in channel
                    for channel in channels
                    for subscription_type in [
                        SubscriptionType.PRICE_UPDATES,
                        SubscriptionType.VOLUME_UPDATES,
                        SubscriptionType.TRADE_SIGNALS,
                    ]
                ):
                    yield {
                        "type": "message",
                        "channel": f"market_data_{msg['type']}",
                        "data": str(msg).encode(),
                    }

        mock_redis.subscribe = AsyncMock(return_value=mock_subscribe())
        mock_from_url.return_value = mock_redis

        pubsub_service = PubSubService(config, strategy)
        await pubsub_service.connect()

        # 测试订阅特定类型的数据
        subscription_filters = [
            SubscriptionType.PRICE_UPDATES,
            SubscriptionType.TRADE_SIGNALS,
        ]

        # 创建订阅
        subscription_channels = [
            f"market_data_{sub_type.value}" for sub_type in subscription_filters
        ]

        message_count = 0
        async for message in pubsub_service.subscribe_with_filter(
            subscription_channels, max_messages=5
        ):
            if message["type"] == "message":
                received_messages.append(message)
                message_count += 1
                if message_count >= 3:  # 限制测试消息数量
                    break

        # 验证接收到消息
        assert len(received_messages) >= 1

        # 验证消息类型过滤
        for msg in received_messages:
            assert "price_update" in str(msg["data"]) or "trade_signal" in str(
                msg["data"]
            )
            assert "volume_update" not in str(msg["data"])  # 应该被过滤掉

        await pubsub_service.disconnect()


@pytest.mark.asyncio
async def test_pub_sub_performance():
    """测试发布订阅性能"""
    import time

    config = RedisConfig(host="localhost", port=6379)
    strategy = CacheStrategy(
        name="performance_test",
        ttl_policy=TTLPolicy(name="perf_ttl"),
        eviction_policy=EvictionPolicy(),
        compression_policy=CompressionPolicy(enabled=False),  # 禁用压缩提高性能
        serialization_policy=SerializationPolicy(),
    )

    with patch("aioredis.from_url") as mock_from_url:
        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(return_value=True)

        # 模拟快速发布响应
        publish_times = []

        async def mock_publish(channel, message):
            return 1  # 模拟1个订阅者

        mock_redis.publish = mock_publish

        mock_from_url.return_value = mock_redis

        pubsub_service = PubSubService(config, strategy)
        await pubsub_service.connect()

        # 性能测试参数
        test_message_count = 1000
        test_channel = "performance_test_channel"

        # 批量发布性能测试
        publish_tasks = []
        start_time = time.time()

        for i in range(test_message_count):
            test_message = {
                "id": i,
                "data": f"performance_test_message_{i}",
                "timestamp": datetime.now().isoformat(),
            }
            task = pubsub_service.publish(test_channel, test_message)
            publish_tasks.append(task)

        # 并发执行所有发布任务
        results = await asyncio.gather(*publish_tasks, return_exceptions=True)
        total_duration = time.time() - start_time

        # 统计结果
        successful_publishes = sum(1 for r in results if isinstance(r, int) and r >= 0)
        publish_qps = (
            successful_publishes / total_duration
            if total_duration > 0
            else float("inf")
        )

        # 性能断言
        assert successful_publishes >= test_message_count * 0.95  # 95%成功率
        assert publish_qps > 500  # 发布QPS > 500
        assert total_duration < 5.0  # 总时间不超过5秒

        # 测试订阅性能 - 消息处理速度
        message_processing_times = []
        processed_message_count = 0

        # 模拟高频消息流
        async def mock_high_frequency_subscribe(*channels):
            # 订阅确认
            for channel in channels:
                yield {"type": "subscribe", "channel": channel, "data": 1}

            # 高频消息流
            for i in range(100):  # 100条消息
                yield {
                    "type": "message",
                    "channel": test_channel,
                    "data": f'{{"id": {i}, "timestamp": "{datetime.now().isoformat()}"}}'.encode(),
                }

        mock_redis.subscribe = AsyncMock(return_value=mock_high_frequency_subscribe())

        # 测试消息处理速度
        start_time = time.time()
        async for message in pubsub_service.subscribe([test_channel]):
            if message["type"] == "message":
                process_start = time.time()
                # 模拟消息处理
                await asyncio.sleep(0.001)  # 1ms处理时间
                process_time = (time.time() - process_start) * 1000
                message_processing_times.append(process_time)
                processed_message_count += 1

                if processed_message_count >= 50:  # 处理50条消息后停止
                    break

        subscription_duration = time.time() - start_time
        avg_processing_time = sum(message_processing_times) / len(
            message_processing_times
        )
        message_processing_qps = processed_message_count / subscription_duration

        # 订阅性能断言
        assert processed_message_count >= 50
        assert avg_processing_time < 10  # 平均处理时间 < 10ms
        assert message_processing_qps > 100  # 消息处理QPS > 100

        await pubsub_service.disconnect()
