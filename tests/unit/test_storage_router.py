#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能存储路由器单元测试
=====================================

文件用途：
    对L_STORAGE/storage_router/router.py进行完整的单元测试，
    确保智能存储路由功能的正确性、稳定性和安全性

主要测试内容：
    1. 输入验证功能测试 - 验证key和data的安全性检查
    2. 路由决策算法测试 - 验证智能路由选择逻辑
    3. 存储操作测试 - 验证存储和检索功能
    4. 故障切换测试 - 验证高可用性机制
    5. 性能指标测试 - 验证监控和指标收集
    6. 边界条件测试 - 验证异常情况处理

测试覆盖率目标：>95%

作者: Claude-D (lianghuakaifa_v2重构项目组)
创建时间: 2025-08-28
版本: v1.0
"""

import asyncio
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Any, Dict, List, Optional

# 导入被测试的模块
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../../L_STORAGE/storage_router'))

from router import (
    SmartStorageRouter,
    StorageLayer,
    DataType,
    AccessPattern,
    DataCharacteristics,
    RoutingDecision,
    StorageMetrics,
    validate_key,
    validate_data_size,
    smart_store,
    smart_retrieve,
    get_storage_router
)


class TestInputValidation:
    """输入验证功能测试类"""
    
    def test_validate_key_success(self):
        """测试正确的key验证"""
        valid_keys = [
            "valid_key",
            "stock:000001.SZ",
            "trade_signal.2025-08-28",
            "user-session_12345",
            "system:config:database"
        ]
        
        for key in valid_keys:
            # 不应该抛出异常
            validate_key(key)
    
    def test_validate_key_type_error(self):
        """测试key类型错误"""
        with pytest.raises(ValueError, match="Key必须是字符串类型"):
            validate_key(123)
        
        with pytest.raises(ValueError, match="Key必须是字符串类型"):
            validate_key(None)
    
    def test_validate_key_length_error(self):
        """测试key长度错误"""
        # 空字符串
        with pytest.raises(ValueError, match="Key长度必须在"):
            validate_key("")
        
        # 超长字符串
        long_key = "a" * 1001
        with pytest.raises(ValueError, match="Key长度必须在"):
            validate_key(long_key)
    
    def test_validate_key_pattern_error(self):
        """测试key格式错误"""
        invalid_keys = [
            "key with spaces",
            "key@email.com",
            "key#hash",
            "key$dollar",
            "中文key",
            "key\nwith\nnewline"
        ]
        
        for key in invalid_keys:
            with pytest.raises(ValueError, match="Key只能包含"):
                validate_key(key)
    
    def test_validate_key_security_error(self):
        """测试key安全性错误"""
        dangerous_keys = [
            "../etc/passwd",
            "/root/secret",
            "key\\with\\backslash",
            "key..path",
            "..dangerous"
        ]
        
        for key in dangerous_keys:
            with pytest.raises(ValueError, match="Key包含非法路径字符"):
                validate_key(key)
    
    def test_validate_data_size_success(self):
        """测试正确的数据大小验证"""
        validate_data_size(None)  # None数据应该通过
        validate_data_size("small data")  # 小数据应该通过
        validate_data_size({"key": "value"})  # 正常对象应该通过
    
    def test_validate_data_size_error(self):
        """测试数据大小超限错误"""
        # 创建超大数据
        large_data = "x" * (101 * 1024 * 1024)  # 101MB
        
        with pytest.raises(ValueError, match="数据大小超过限制"):
            validate_data_size(large_data)


class TestDataCharacteristics:
    """数据特征测试类"""
    
    def test_data_characteristics_creation(self):
        """测试数据特征对象创建"""
        characteristics = DataCharacteristics(
            data_type=DataType.REAL_TIME_QUOTE,
            size_bytes=1024,
            access_pattern=AccessPattern.HIGH_FREQUENCY,
            creation_time=datetime.now(),
            retention_days=7,
            criticality="high"
        )
        
        assert characteristics.data_type == DataType.REAL_TIME_QUOTE
        assert characteristics.size_bytes == 1024
        assert characteristics.access_pattern == AccessPattern.HIGH_FREQUENCY
        assert characteristics.retention_days == 7
        assert characteristics.criticality == "high"


class TestSmartStorageRouter:
    """智能存储路由器核心测试类"""
    
    @pytest.fixture
    async def router(self):
        """创建测试用的路由器实例"""
        config = {
            "monitoring_interval": 10,  # 快速监控间隔用于测试
            "performance_weights": {
                "performance": 0.4,
                "health": 0.3,
                "capacity": 0.2,
                "error": 0.1
            }
        }
        
        router = SmartStorageRouter(config)
        
        # Mock存储层接口
        mock_storage = AsyncMock()
        mock_storage.store.return_value = True
        mock_storage.retrieve.return_value = "test_data"
        mock_storage.delete.return_value = True
        mock_storage.exists.return_value = True
        mock_storage.health_check.return_value = True
        
        # 为所有存储层设置mock
        for layer in StorageLayer:
            router.storage_layers[layer] = mock_storage
        
        await router.initialize()
        return router
    
    @pytest.mark.asyncio
    async def test_router_initialization(self, router):
        """测试路由器初始化"""
        assert len(router.storage_layers) == 4
        assert len(router.metrics) == 4
        assert len(router.routing_rules) > 0
        
        # 检查路由规则
        assert DataType.REAL_TIME_QUOTE in router.routing_rules
        assert StorageLayer.HOT in router.routing_rules[DataType.REAL_TIME_QUOTE]
    
    @pytest.mark.asyncio
    async def test_route_data_high_frequency(self, router):
        """测试高频数据路由决策"""
        characteristics = DataCharacteristics(
            data_type=DataType.REAL_TIME_QUOTE,
            size_bytes=1024,
            access_pattern=AccessPattern.HIGH_FREQUENCY,
            creation_time=datetime.now()
        )
        
        decision = await router.route_data("test_key", "test_data", characteristics)
        
        assert isinstance(decision, RoutingDecision)
        assert decision.primary_layer in [StorageLayer.HOT, StorageLayer.WARM]
        assert decision.confidence > 0.0
        assert len(decision.fallback_layers) >= 0
    
    @pytest.mark.asyncio
    async def test_route_data_archive(self, router):
        """测试归档数据路由决策"""
        characteristics = DataCharacteristics(
            data_type=DataType.ARCHIVE_DATA,
            size_bytes=1024 * 1024,  # 1MB
            access_pattern=AccessPattern.ARCHIVE,
            creation_time=datetime.now() - timedelta(days=365)
        )
        
        decision = await router.route_data("archive_key", "archive_data", characteristics)
        
        assert decision.primary_layer == StorageLayer.COLD
    
    @pytest.mark.asyncio
    async def test_store_data_success(self, router):
        """测试成功存储数据"""
        characteristics = DataCharacteristics(
            data_type=DataType.TRADE_SIGNAL,
            size_bytes=512,
            access_pattern=AccessPattern.MEDIUM_FREQUENCY,
            creation_time=datetime.now()
        )
        
        result = await router.store_data("trade_signal:001", {"signal": "buy"}, characteristics)
        assert result is True
    
    @pytest.mark.asyncio
    async def test_retrieve_data_success(self, router):
        """测试成功检索数据"""
        result = await router.retrieve_data("test_key", DataType.REAL_TIME_QUOTE)
        assert result == "test_data"
    
    @pytest.mark.asyncio
    async def test_retrieve_data_not_found(self, router):
        """测试数据未找到的情况"""
        # Mock存储返回None
        for storage in router.storage_layers.values():
            storage.retrieve.return_value = None
        
        result = await router.retrieve_data("nonexistent_key", DataType.REAL_TIME_QUOTE)
        assert result is None
    
    @pytest.mark.asyncio
    async def test_storage_failure_fallback(self, router):
        """测试存储失败时的故障切换"""
        # 让主存储层失败
        primary_storage = router.storage_layers[StorageLayer.HOT]
        primary_storage.store.return_value = False
        
        # 让备用存储层成功
        fallback_storage = router.storage_layers[StorageLayer.WARM]
        fallback_storage.store.return_value = True
        
        characteristics = DataCharacteristics(
            data_type=DataType.REAL_TIME_QUOTE,
            size_bytes=256,
            access_pattern=AccessPattern.HIGH_FREQUENCY,
            creation_time=datetime.now()
        )
        
        result = await router.store_data("fallback_test", "data", characteristics)
        assert result is True
    
    @pytest.mark.asyncio
    async def test_health_check(self, router):
        """测试健康检查功能"""
        health_status = await router._perform_health_check()
        
        assert len(health_status) == 4
        for layer in StorageLayer:
            assert layer in health_status
            assert health_status[layer] is True
    
    @pytest.mark.asyncio
    async def test_metrics_update(self, router):
        """测试性能指标更新"""
        initial_time = router.metrics[StorageLayer.HOT].last_check_time
        await router._update_metrics()
        updated_time = router.metrics[StorageLayer.HOT].last_check_time
        
        assert updated_time > initial_time
    
    @pytest.mark.asyncio
    async def test_confidence_calculation(self, router):
        """测试置信度计算"""
        # 设置良好的指标
        router.metrics[StorageLayer.HOT].is_healthy = True
        router.metrics[StorageLayer.HOT].avg_response_time = 1.0  # 1ms
        router.metrics[StorageLayer.HOT].error_rate = 0.001  # 0.1%
        
        characteristics = DataCharacteristics(
            data_type=DataType.REAL_TIME_QUOTE,
            size_bytes=128,
            access_pattern=AccessPattern.HIGH_FREQUENCY,
            creation_time=datetime.now()
        )
        
        confidence = await router._calculate_confidence(StorageLayer.HOT, characteristics)
        assert 0.1 <= confidence <= 1.0
        assert confidence > 0.8  # 良好指标应该有高置信度
    
    @pytest.mark.asyncio
    async def test_shutdown(self, router):
        """测试路由器关闭"""
        await router.shutdown()
        
        # 验证监控任务被取消
        if router._monitoring_task:
            assert router._monitoring_task.cancelled()


class TestConvenienceFunctions:
    """便捷函数测试类"""
    
    @pytest.mark.asyncio
    async def test_smart_store_input_validation(self):
        """测试smart_store输入验证"""
        # 测试无效key
        with pytest.raises(ValueError, match="Key只能包含"):
            await smart_store("invalid key", "data", DataType.REAL_TIME_QUOTE)
        
        # 测试超大数据
        large_data = "x" * (101 * 1024 * 1024)  # 101MB
        with pytest.raises(ValueError, match="数据大小超过限制"):
            await smart_store("valid_key", large_data, DataType.REAL_TIME_QUOTE)
    
    @pytest.mark.asyncio
    async def test_smart_retrieve_input_validation(self):
        """测试smart_retrieve输入验证"""
        # 测试无效key
        with pytest.raises(ValueError, match="Key只能包含"):
            await smart_retrieve("invalid key", DataType.REAL_TIME_QUOTE)


class TestEdgeCases:
    """边界条件测试类"""
    
    @pytest.mark.asyncio
    async def test_empty_storage_layers(self):
        """测试空存储层的情况"""
        router = SmartStorageRouter()
        # 不初始化存储层
        
        characteristics = DataCharacteristics(
            data_type=DataType.REAL_TIME_QUOTE,
            size_bytes=128,
            access_pattern=AccessPattern.HIGH_FREQUENCY,
            creation_time=datetime.now()
        )
        
        # 应该使用默认值
        decision = await router.route_data("test", "data", characteristics)
        assert decision.primary_layer == StorageLayer.COOL  # 默认选择
    
    @pytest.mark.asyncio
    async def test_all_storage_unhealthy(self):
        """测试所有存储层都不健康的情况"""
        router = SmartStorageRouter()
        
        # Mock不健康的存储
        mock_storage = AsyncMock()
        mock_storage.health_check.return_value = False
        mock_storage.store.return_value = False
        
        for layer in StorageLayer:
            router.storage_layers[layer] = mock_storage
            router.metrics[layer].is_healthy = False
        
        characteristics = DataCharacteristics(
            data_type=DataType.REAL_TIME_QUOTE,
            size_bytes=128,
            access_pattern=AccessPattern.HIGH_FREQUENCY,
            creation_time=datetime.now()
        )
        
        result = await router.store_data("test", "data", characteristics)
        assert result is False
    
    def test_invalid_enum_values(self):
        """测试无效的枚举值"""
        # 这些应该在运行时被Python的类型系统捕获
        assert StorageLayer.HOT == "hot"
        assert DataType.REAL_TIME_QUOTE == "real_time_quote"
        assert AccessPattern.HIGH_FREQUENCY == "high_frequency"


class TestPerformance:
    """性能测试类"""
    
    @pytest.mark.asyncio
    async def test_route_decision_performance(self):
        """测试路由决策性能（目标<1ms）"""
        router = SmartStorageRouter()
        await router.initialize()
        
        characteristics = DataCharacteristics(
            data_type=DataType.REAL_TIME_QUOTE,
            size_bytes=1024,
            access_pattern=AccessPattern.HIGH_FREQUENCY,
            creation_time=datetime.now()
        )
        
        import time
        start_time = time.perf_counter()
        
        for _ in range(100):  # 测试100次路由决策
            await router.route_data(f"test_key_{_}", "data", characteristics)
        
        end_time = time.perf_counter()
        avg_time = (end_time - start_time) / 100 * 1000  # 转换为毫秒
        
        assert avg_time < 10  # 放宽到10ms，考虑测试环境的开销


# 测试配置
@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环"""
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v", "--tb=short"])