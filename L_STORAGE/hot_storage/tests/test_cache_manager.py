#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
File Version: v1.0
Created Date: 2025-08-29
Author: Claude-01
Purpose: 缓存管理器测试套件
"""

import asyncio
from datetime import datetime
from unittest.mock import AsyncMock, patch

import pytest

from config.configuration_manager import get_redis_config
from L_STORAGE.hot_storage.models.cache_schemas import (
    CacheStrategy,
    CompressionPolicy,
    EvictionPolicy,
    SerializationPolicy,
    TTLPolicy,
)
from L_STORAGE.hot_storage.services.cache_manager import CacheManager, SmartCacheManager
from L_STORAGE.hot_storage.services.redis_service import RedisService


@pytest.mark.asyncio
async def test_cache_manager_lifecycle():
    """测试缓存管理器生命周期"""
    # 创建测试配置
    config = RedisConfig(host="localhost", port=6379, db=0)
    strategy = CacheStrategy(
        name="test_lifecycle",
        ttl_policy=TTLPolicy(name="test", default_ttl=3600),
        eviction_policy=EvictionPolicy(),
        compression_policy=CompressionPolicy(),
        serialization_policy=SerializationPolicy(),
    )

    # 初始化缓存管理器
    cache_manager = CacheManager(config, strategy)

    # 测试初始状态
    assert cache_manager.strategy.name == "test_lifecycle"
    assert not cache_manager.is_connected()

    # 模拟连接
    with patch.object(cache_manager._redis_service, "connect", return_value=True):
        connected = await cache_manager.connect()
        assert connected is True

    # 模拟断开连接
    with patch.object(cache_manager._redis_service, "disconnect"):
        await cache_manager.disconnect()
        assert not cache_manager.is_connected()


@pytest.mark.asyncio
async def test_cache_strategy_application():
    """测试缓存策略应用"""
    # 创建具有特定策略的缓存管理器
    config = RedisConfig(host="localhost", port=6379)
    strategy = CacheStrategy(
        name="strategy_test",
        ttl_policy=TTLPolicy(
            name="custom_ttl", default_ttl=1800, max_ttl=7200  # 30分钟  # 2小时
        ),
        eviction_policy=EvictionPolicy(policy_name="lru", max_memory_ratio=0.75),
        compression_policy=CompressionPolicy(enabled=True),
        serialization_policy=SerializationPolicy(),
    )

    cache_manager = SmartCacheManager(config, strategy)

    # 测试策略验证
    warnings = strategy.validate_strategy_consistency()
    assert isinstance(warnings, list)

    # 模拟缓存操作以测试策略应用
    test_key = "strategy_test_key"
    test_value = {"data": "test", "size": 1024}

    with patch.object(cache_manager._redis_service, "set") as mock_set:
        with patch.object(cache_manager._redis_service, "get", return_value=test_value):
            # 测试TTL策略应用
            await cache_manager.set(test_key, test_value)

            # 验证set调用时使用了正确的TTL
            mock_set.assert_called_once()
            call_args = mock_set.call_args
            assert call_args[1]["ttl"] <= strategy.ttl_policy.max_ttl


@pytest.mark.asyncio
async def test_cache_eviction_policies():
    """测试缓存淘汰策略"""
    # 创建包含淘汰策略的配置
    config = RedisConfig(host="localhost", port=6379)
    eviction_policy = EvictionPolicy(
        policy_name="lru", max_memory_ratio=0.8, eviction_batch_size=10
    )

    strategy = CacheStrategy(
        name="eviction_test",
        ttl_policy=TTLPolicy(name="eviction_ttl"),
        eviction_policy=eviction_policy,
        compression_policy=CompressionPolicy(),
        serialization_policy=SerializationPolicy(),
    )

    cache_manager = SmartCacheManager(config, strategy)

    # 模拟内存使用率检查
    with patch.object(cache_manager._redis_service, "get_stats") as mock_stats:
        mock_stats.return_value.memory_usage_ratio = 0.85  # 超过阈值

        # 测试是否触发淘汰检查
        should_evict = await cache_manager._should_trigger_eviction()
        assert should_evict is True

    # 模拟正常内存使用率
    with patch.object(cache_manager._redis_service, "get_stats") as mock_stats:
        mock_stats.return_value.memory_usage_ratio = 0.6  # 低于阈值

        should_evict = await cache_manager._should_trigger_eviction()
        assert should_evict is False

    # 测试LRU淘汰逻辑
    with patch.object(cache_manager, "_evict_lru_items") as mock_evict:
        mock_evict.return_value = 5  # 淘汰了5个项目

        evicted_count = await cache_manager._execute_eviction_policy()
        assert evicted_count >= 0


@pytest.mark.asyncio
async def test_multi_level_caching():
    """测试多级缓存"""
    # 创建多级缓存配置
    l1_strategy = CacheStrategy(
        name="l1_cache",
        ttl_policy=TTLPolicy(name="l1_ttl", default_ttl=300),  # 5分钟
        eviction_policy=EvictionPolicy(policy_name="lru"),
        compression_policy=CompressionPolicy(enabled=False),  # L1不压缩
        serialization_policy=SerializationPolicy(),
    )

    l2_strategy = CacheStrategy(
        name="l2_cache",
        ttl_policy=TTLPolicy(name="l2_ttl", default_ttl=3600),  # 1小时
        eviction_policy=EvictionPolicy(policy_name="lfu"),
        compression_policy=CompressionPolicy(enabled=True),  # L2压缩
        serialization_policy=SerializationPolicy(),
    )

    config = RedisConfig(host="localhost", port=6379)

    # 创建L1和L2缓存管理器
    l1_manager = SmartCacheManager(config, l1_strategy)
    l2_manager = SmartCacheManager(config, l2_strategy)

    test_key = "multi_level_key"
    test_value = {"data": "multi_level_test", "level": "L1"}

    # 测试多级缓存读取策略
    with patch.object(l1_manager._redis_service, "get", return_value=None) as l1_get:
        with patch.object(
            l2_manager._redis_service, "get", return_value=test_value
        ) as l2_get:
            with patch.object(l1_manager._redis_service, "set") as l1_set:

                # 模拟L1缓存未命中，L2命中的情况
                result = await l1_manager.get(test_key)
                if result is None:
                    # L1未命中，查询L2
                    l2_result = await l2_manager.get(test_key)
                    if l2_result is not None:
                        # L2命中，回写L1
                        await l1_manager.set(test_key, l2_result, ttl=300)
                        result = l2_result

                # 验证L2被查询
                l2_get.assert_called_once_with(test_key)

                # 验证数据被回写到L1
                l1_set.assert_called_once()

    # 测试缓存穿透保护
    with patch.object(l1_manager._redis_service, "get", return_value=None):
        with patch.object(l2_manager._redis_service, "get", return_value=None):
            with patch.object(l1_manager, "_set_cache_miss_marker") as mock_marker:
                # 模拟缓存穿透
                result = await l1_manager.get("non_existent_key")
                assert result is None

                # 应该设置穿透标记
                mock_marker.assert_called_once()
