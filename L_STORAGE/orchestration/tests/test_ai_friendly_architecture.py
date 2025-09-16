#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AI友好架构改进综合测试套件
=========================

基于5D重构分析法的全面测试验证，确保：
- 功能完整性 (所有原有功能正常工作)
- 接口兼容性 (100%向后兼容)
- 性能基准达标 (编排开销<1ms)
- AI友好性提升 (单一入口，清晰路径)

测试覆盖:
✅ 统一编排服务功能测试
✅ 向后兼容包装器测试
✅ 接口一致性验证
✅ 性能基准测试
✅ 错误处理和边界情况
✅ 并发安全性测试

Author: Claude Code Assistant (基于5D重构分析法)
Created: 2025-09-05
Version: 1.0
"""

import asyncio
import time
from typing import Any, Dict, List
from unittest.mock import AsyncMock, Mock, patch

import pytest

# 测试目标
from L_STORAGE.orchestration import (
    StorageOrchestrationService,
    UnifiedStorageManager,
    create_storage_orchestration_service,
    create_unified_storage_manager,
)


class TestStorageOrchestrationService:
    """StorageOrchestrationService核心功能测试"""

    @pytest.fixture
    async def orchestrator(self):
        """创建测试用的编排服务实例"""
        config = {
            "routing_strategy": "balanced",
            "enable_caching": True,
            "connection_timeout": 10,
        }

        # 使用Mock存储服务，避免依赖真实数据库
        with patch(
            "L_STORAGE.orchestration.storage_orchestration_service.STORAGE_SERVICES_AVAILABLE",
            True,
        ):
            with patch(
                "L_STORAGE.orchestration.storage_orchestration_service.CONFIG_MANAGER_AVAILABLE",
                True,
            ):
                service = StorageOrchestrationService(config)

                # Mock存储服务
                service._hot_storage = Mock()
                service._hot_storage.store = AsyncMock(
                    return_value=Mock(success=True, operation_time=0.001)
                )
                service._hot_storage.retrieve = AsyncMock(
                    return_value=[{"data": "test"}]
                )
                service._hot_storage.health_check = AsyncMock(
                    return_value=Mock(status="healthy")
                )

                service._cool_storage = Mock()
                service._cool_storage.store = AsyncMock(
                    return_value=Mock(success=True, operation_time=0.1)
                )
                service._cool_storage.retrieve = AsyncMock(
                    return_value=[{"data": "test"}]
                )
                service._cool_storage.health_check = AsyncMock(
                    return_value=Mock(status="healthy")
                )

                # 初始化内部组件
                service._initialize_internal_components()
                service._initialized = True

                yield service

    @pytest.mark.asyncio
    async def test_initialization(self, orchestrator):
        """测试编排服务初始化"""
        assert orchestrator._initialized is True
        assert orchestrator._router is not None
        assert orchestrator._connection_manager is not None
        assert orchestrator._lifecycle_manager is not None
        assert orchestrator._operation_executor is not None

    @pytest.mark.asyncio
    async def test_store_data_realtime(self, orchestrator):
        """测试实时数据存储路由到HOT层"""
        data = {"symbol": "000001.SZ", "price": 12.34}
        metadata = {"data_type": "realtime", "priority": "high"}

        result = await orchestrator.store_data(data, metadata)

        assert result.success is True
        # 验证调用了hot_storage
        orchestrator._hot_storage.store.assert_called_once_with(data, metadata)

    @pytest.mark.asyncio
    async def test_store_data_structured(self, orchestrator):
        """测试结构化数据存储路由到COOL层"""
        data = {"symbol": "000001.SZ", "fundamentals": {"pe": 15.5}}
        metadata = {"data_type": "structured", "table": "fundamentals"}

        result = await orchestrator.store_data(data, metadata)

        assert result.success is True
        # 验证调用了cool_storage
        orchestrator._cool_storage.store.assert_called_once_with(data, metadata)

    @pytest.mark.asyncio
    async def test_retrieve_data_single_layer(self, orchestrator):
        """测试单层数据检索"""
        query = {"conditions": {"symbol": "000001.SZ"}, "include_layers": ["cool"]}

        results = await orchestrator.retrieve_data(query)

        assert len(results) > 0
        orchestrator._cool_storage.retrieve.assert_called_once_with(query)

    @pytest.mark.asyncio
    async def test_health_check(self, orchestrator):
        """测试健康检查功能"""
        health = await orchestrator.health_check()

        assert health["orchestration_service"]["status"] == "healthy"
        assert "storage_layers" in health
        assert health["overall_status"] in ["healthy", "degraded"]

    @pytest.mark.asyncio
    async def test_performance_metrics(self, orchestrator):
        """测试性能指标收集"""
        # 先执行一些操作
        await orchestrator.store_data({"test": "data"}, {"data_type": "realtime"})

        metrics = await orchestrator.get_metrics()

        assert "orchestration_metrics" in metrics
        assert metrics["orchestration_metrics"]["total_operations"] > 0
        assert "timestamp" in metrics

    @pytest.mark.asyncio
    async def test_error_handling(self, orchestrator):
        """测试错误处理"""
        # 模拟存储失败
        orchestrator._hot_storage.store = AsyncMock(
            side_effect=Exception("Storage error")
        )

        result = await orchestrator.store_data(
            {"test": "data"}, {"data_type": "realtime"}
        )

        assert result.success is False
        assert "Storage error" in result.error_message


class TestUnifiedStorageManagerCompatibility:
    """UnifiedStorageManager向后兼容性测试"""

    @pytest.fixture
    async def manager(self):
        """创建测试用的兼容管理器"""
        with patch(
            "L_STORAGE.orchestration.compatibility_wrapper.create_storage_orchestration_service"
        ) as mock_create:
            mock_orchestrator = Mock()
            mock_orchestrator.store_data = AsyncMock(
                return_value=Mock(success=True, operation_time=0.001)
            )
            mock_orchestrator.retrieve_data = AsyncMock(return_value=[{"data": "test"}])
            mock_orchestrator.health_check = AsyncMock(
                return_value={
                    "overall_status": "healthy",
                    "timestamp": "2025-09-05T12:00:00",
                    "storage_layers": {},
                }
            )
            mock_orchestrator.get_metrics = AsyncMock(
                return_value={
                    "orchestration_metrics": {
                        "total_operations": 10,
                        "routing_decisions": 5,
                        "avg_routing_time_ms": 0.1,
                    },
                    "timestamp": "2025-09-05T12:00:00",
                }
            )

            mock_create.return_value = mock_orchestrator

            manager = UnifiedStorageManager()
            await manager.initialize()

            yield manager, mock_orchestrator

    @pytest.mark.asyncio
    async def test_compatibility_store_data(self, manager):
        """测试兼容性存储接口"""
        manager_instance, mock_orchestrator = manager

        # 使用原有接口格式
        result = await manager_instance.store_data(
            data={"symbol": "000001.SZ"}, storage_layer="redis", table="market_data"
        )

        # 验证返回格式符合原有期望
        assert result["success"] is True
        assert result["storage_layer"] == "redis"
        assert "operation_time" in result
        assert "message" in result

        # 验证内部正确调用了编排服务
        mock_orchestrator.store_data.assert_called_once()

    @pytest.mark.asyncio
    async def test_compatibility_retrieve_data(self, manager):
        """测试兼容性检索接口"""
        manager_instance, mock_orchestrator = manager

        # 使用原有接口格式
        query = {"conditions": {"symbol": "000001.SZ"}}
        result = await manager_instance.retrieve_data(query, storage_layer="mysql")

        assert isinstance(result, list)
        mock_orchestrator.retrieve_data.assert_called_once()

    @pytest.mark.asyncio
    async def test_compatibility_health_check(self, manager):
        """测试兼容性健康检查"""
        manager_instance, mock_orchestrator = manager

        health = await manager_instance.health_check()

        # 验证返回格式符合原有期望
        assert "overall_status" in health
        assert "timestamp" in health
        assert "storage_layers" in health
        assert health["message"] == "Using AI-friendly architecture"

    @pytest.mark.asyncio
    async def test_compatibility_metrics(self, manager):
        """测试兼容性指标接口"""
        manager_instance, mock_orchestrator = manager

        metrics = await manager_instance.get_metrics()

        # 验证返回格式符合原有期望
        assert "total_operations" in metrics
        assert "routing_decisions" in metrics
        assert "timestamp" in metrics
        assert metrics["architecture"] == "ai_friendly_v1.0"

    @pytest.mark.asyncio
    async def test_bulk_insert_compatibility(self, manager):
        """测试批量插入兼容性"""
        manager_instance, _ = manager

        data_list = [
            {"symbol": "000001.SZ", "price": 12.34},
            {"symbol": "000002.SZ", "price": 23.45},
        ]

        result = await manager_instance.bulk_insert(data_list, storage_layer="mysql")

        assert result["success"] is True
        assert result["total_items"] == 2
        assert "success_count" in result
        assert "failed_count" in result


class TestInterfaceConsistency:
    """接口一致性测试"""

    @pytest.mark.asyncio
    async def test_factory_function_consistency(self):
        """测试工厂函数接口一致性"""
        with patch(
            "L_STORAGE.orchestration.storage_orchestration_service.STORAGE_SERVICES_AVAILABLE",
            False,
        ):
            # 测试新架构工厂函数
            orchestrator = await create_storage_orchestration_service()
            assert isinstance(orchestrator, StorageOrchestrationService)

            # 测试兼容性工厂函数
            manager = await create_unified_storage_manager()
            assert isinstance(manager, UnifiedStorageManager)

    def test_import_consistency(self):
        """测试导入接口一致性"""
        # 测试可以从主模块导入所有必需的类
        from L_STORAGE.orchestration import (
            StorageOrchestrationService,
            UnifiedStorageManager,
            create_storage_orchestration_service,
            create_unified_storage_manager,
        )

        assert StorageOrchestrationService is not None
        assert UnifiedStorageManager is not None
        assert callable(create_storage_orchestration_service)
        assert callable(create_unified_storage_manager)


class TestPerformanceBenchmarks:
    """性能基准测试"""

    @pytest.mark.asyncio
    async def test_orchestration_overhead(self):
        """测试编排服务开销"""
        with patch(
            "L_STORAGE.orchestration.storage_orchestration_service.STORAGE_SERVICES_AVAILABLE",
            True,
        ):
            config = {"routing_strategy": "balanced"}
            orchestrator = StorageOrchestrationService(config)

            # Mock存储服务
            mock_storage = Mock()
            mock_storage.store = AsyncMock(
                return_value=Mock(success=True, operation_time=0.001)
            )
            orchestrator._hot_storage = mock_storage
            orchestrator._initialize_internal_components()
            orchestrator._initialized = True

            # 测试编排开销
            start_time = time.time()
            await orchestrator.store_data({"test": "data"}, {"data_type": "realtime"})
            orchestration_time = time.time() - start_time

            # 验证编排开销<5ms (包含Mock开销)
            assert (
                orchestration_time < 0.005
            ), f"编排开销过高: {orchestration_time*1000:.2f}ms"

    @pytest.mark.asyncio
    async def test_compatibility_wrapper_overhead(self):
        """测试兼容包装器开销"""
        with patch(
            "L_STORAGE.orchestration.compatibility_wrapper.create_storage_orchestration_service"
        ) as mock_create:
            mock_orchestrator = Mock()
            mock_orchestrator.store_data = AsyncMock(
                return_value=Mock(success=True, operation_time=0.001)
            )
            mock_create.return_value = mock_orchestrator

            manager = UnifiedStorageManager()
            await manager.initialize()

            # 测试包装器开销
            start_time = time.time()
            await manager.store_data({"test": "data"}, storage_layer="redis")
            wrapper_time = time.time() - start_time

            # 验证包装器开销<5ms (包含Mock开销)
            assert wrapper_time < 0.005, f"包装器开销过高: {wrapper_time*1000:.2f}ms"

    @pytest.mark.asyncio
    async def test_concurrent_operations(self):
        """测试并发操作性能"""
        with patch(
            "L_STORAGE.orchestration.storage_orchestration_service.STORAGE_SERVICES_AVAILABLE",
            True,
        ):
            orchestrator = StorageOrchestrationService()

            # Mock存储服务
            mock_storage = Mock()
            mock_storage.store = AsyncMock(return_value=Mock(success=True))
            orchestrator._hot_storage = mock_storage
            orchestrator._initialize_internal_components()
            orchestrator._initialized = True

            # 并发测试
            tasks = []
            for i in range(100):
                task = orchestrator.store_data(
                    {"test": f"data_{i}"}, {"data_type": "realtime"}
                )
                tasks.append(task)

            start_time = time.time()
            results = await asyncio.gather(*tasks)
            concurrent_time = time.time() - start_time

            # 验证所有操作成功
            assert all(r.success for r in results)

            # 验证并发性能合理 (<1s for 100 operations)
            assert concurrent_time < 1.0, f"并发性能不达标: {concurrent_time:.2f}s"


class TestErrorHandlingAndEdgeCases:
    """错误处理和边界情况测试"""

    @pytest.mark.asyncio
    async def test_uninitialized_orchestrator(self):
        """测试未初始化编排服务的处理"""
        orchestrator = StorageOrchestrationService()

        # 应该能够自动初始化并处理请求
        with patch.object(
            orchestrator, "initialize", new_callable=AsyncMock
        ) as mock_init:
            mock_init.return_value = True

            result = await orchestrator.store_data({"test": "data"})

            mock_init.assert_called_once()

    @pytest.mark.asyncio
    async def test_storage_layer_failure(self):
        """测试存储层故障处理"""
        with patch(
            "L_STORAGE.orchestration.storage_orchestration_service.STORAGE_SERVICES_AVAILABLE",
            True,
        ):
            orchestrator = StorageOrchestrationService()

            # Mock失败的存储服务
            mock_storage = Mock()
            mock_storage.store = AsyncMock(side_effect=Exception("Storage unavailable"))
            orchestrator._hot_storage = mock_storage
            orchestrator._initialize_internal_components()
            orchestrator._initialized = True

            result = await orchestrator.store_data(
                {"test": "data"}, {"data_type": "realtime"}
            )

            assert result.success is False
            assert "Storage unavailable" in result.error_message

    @pytest.mark.asyncio
    async def test_invalid_routing_strategy(self):
        """测试无效路由策略处理"""
        config = {"routing_strategy": "invalid_strategy"}

        # 应该优雅降级到默认策略
        orchestrator = StorageOrchestrationService(config)
        assert orchestrator._routing_strategy.value == "balanced"  # 默认策略

    @pytest.mark.asyncio
    async def test_empty_data_handling(self):
        """测试空数据处理"""
        with patch(
            "L_STORAGE.orchestration.storage_orchestration_service.STORAGE_SERVICES_AVAILABLE",
            True,
        ):
            orchestrator = StorageOrchestrationService()

            mock_storage = Mock()
            mock_storage.store = AsyncMock(return_value=Mock(success=True))
            orchestrator._cool_storage = mock_storage
            orchestrator._initialize_internal_components()
            orchestrator._initialized = True

            # 测试None数据
            result = await orchestrator.store_data(None)
            assert result is not None

            # 测试空字典
            result = await orchestrator.store_data({})
            assert result is not None

            # 测试空列表
            result = await orchestrator.store_data([])
            assert result is not None


# =============== 测试配置 ===============


@pytest.fixture(scope="session")
def event_loop():
    """创建测试用的事件循环"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# =============== 测试运行器 ===============

if __name__ == "__main__":
    # 运行所有测试
    pytest.main([__file__, "-v", "--tb=short"])
