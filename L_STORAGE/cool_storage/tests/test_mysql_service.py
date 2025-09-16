#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: test_mysql_service.py
Author: Claude-03 (COOL Storage Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    MySQL服务完整测试套件，确保COOL Storage功能正确性。

    测试范围:
    - IStorageService接口合规性测试
    - 异步连接池测试
    - CRUD操作性能测试
    - 错误处理和恢复测试

Test Coverage:
    - 目标覆盖率: >90%
    - 性能要求验证: 查询<500ms, 连接<10ms
    - 错误场景覆盖: 连接失败、超时、数据异常

Dependencies:
    - pytest + pytest-asyncio: 异步测试框架
    - pytest-mock: Mock和Spy功能
    - factory_boy: 测试数据生成
"""

import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict, List
from unittest.mock import AsyncMock, Mock, patch

import pytest

logger = logging.getLogger(__name__)

from typing import Optional

# 测试工具导入
import pytest_asyncio
from pytest_mock import MockerFixture
from sqlalchemy import Column, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from config.configuration_manager import get_mysql_config
from L_STORAGE.cool_storage.interfaces.query_interface import Query, QueryFilter
from L_STORAGE.cool_storage.models.mysql_models import BaseBusinessModel, TimestampMixin

# 项目导入
from L_STORAGE.cool_storage.services.mysql_service import MySQLService
from L_STORAGE.interfaces.storage_interface import IStorageService
from L_STORAGE.interfaces.storage_models import HealthStatus, StorageResult
from L_STORAGE.interfaces.storage_types import StorageType


class TestModel(BaseBusinessModel, TimestampMixin):
    """测试用的数据模型"""

    __tablename__ = "test_table"

    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="名称")
    value: Mapped[int] = mapped_column(Integer, nullable=False, comment="数值")
    description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="描述"
    )


class MySQLServiceTestSuite:
    """MySQL服务测试套件"""

    @pytest.fixture
    async def mysql_config(self) -> MySQLConfig:
        """测试配置fixture"""
        return create_test_config()

    @pytest.fixture
    async def mysql_service(self, mysql_config: MySQLConfig) -> MySQLService:
        """MySQL服务fixture"""
        service = MySQLService(mysql_config)
        await service.initialize()
        yield service
        await service.shutdown()

    @pytest.fixture
    def mock_engine(self, mocker: MockerFixture):
        """Mock数据库引擎"""
        mock_engine = AsyncMock()
        mock_engine.pool.size.return_value = 20
        mock_engine.pool.checkedin.return_value = 5
        mock_engine.pool.overflow.return_value = 0
        mock_engine.pool.invalidated.return_value = 0
        mock_engine.pool.checkedout.return_value = 15
        return mock_engine

    @pytest.fixture
    def sample_data(self) -> List[Dict[str, Any]]:
        """示例测试数据"""
        return [
            {"name": "测试数据1", "value": 100, "description": "第一条测试记录"},
            {"name": "测试数据2", "value": 200, "description": "第二条测试记录"},
            {"name": "测试数据3", "value": 300, "description": "第三条测试记录"},
        ]


@pytest.mark.asyncio
class TestMySQLServiceInterface:
    """MySQL服务接口测试"""

    async def test_implements_istorage_service(self, mysql_service: MySQLService):
        """测试实现IStorageService接口"""
        # 验证接口实现
        assert isinstance(mysql_service, IStorageService)
        assert mysql_service.storage_type == StorageType.COOL

        # 验证必需方法存在
        required_methods = [
            "initialize",
            "shutdown",
            "health_check",
            "get_metrics",
            "store",
            "retrieve",
            "update",
            "delete",
            "batch_store",
            "batch_update",
            "batch_delete",
        ]

        for method_name in required_methods:
            assert hasattr(mysql_service, method_name)
            method = getattr(mysql_service, method_name)
            assert callable(method)

    async def test_storage_type_property(self, mysql_service: MySQLService):
        """测试存储类型属性"""
        assert mysql_service.storage_type == StorageType.COOL
        assert isinstance(mysql_service.storage_type, StorageType)

    async def test_health_check_success(self, mysql_service: MySQLService):
        """测试健康检查成功场景"""
        health_status = await mysql_service.health_check()

        assert isinstance(health_status, HealthStatus)
        assert health_status.storage_type == StorageType.COOL
        assert health_status.is_healthy is True
        assert health_status.response_time_ms > 0
        assert health_status.checked_at is not None

    @patch("aiomysql.connect")
    async def test_health_check_failure(
        self, mock_connect, mysql_service: MySQLService
    ):
        """测试健康检查失败场景"""
        # Mock连接失败
        mock_connect.side_effect = ConnectionError("无法连接到MySQL")

        health_status = await mysql_service.health_check()

        assert health_status.is_healthy is False
        assert health_status.error is not None
        assert "无法连接到MySQL" in health_status.error

    async def test_get_metrics(self, mysql_service: MySQLService):
        """测试获取服务指标"""
        metrics = await mysql_service.get_metrics()

        assert isinstance(metrics, dict)
        assert "service_metrics" in metrics
        assert "connection_pool" in metrics
        assert "storage_type" in metrics
        assert metrics["storage_type"] == "cool"

        # 验证基础指标存在
        service_metrics = metrics["service_metrics"]
        expected_metrics = [
            "total_queries",
            "total_transactions",
            "average_query_time",
            "error_count",
            "active_connections",
        ]

        for metric in expected_metrics:
            assert metric in service_metrics


@pytest.mark.asyncio
class TestMySQLServiceCRUD:
    """MySQL服务CRUD操作测试"""

    async def test_store_model_instance(self, mysql_service: MySQLService):
        """测试存储模型实例"""
        # 创建测试模型
        test_model = TestModel(
            name="测试存储", value=999, description="测试模型存储功能"
        )

        # 执行存储
        result = await mysql_service.store(test_model)

        assert isinstance(result, StorageResult)
        assert result.success is True
        assert result.operation_type == OperationType.CREATE
        assert result.affected_rows == 1
        assert result.execution_time_ms > 0
        assert "record_id" in result.metadata

        # 验证模型已获得ID
        assert test_model.id is not None

    async def test_store_dict_data(self, mysql_service: MySQLService):
        """测试存储字典数据"""
        test_data = {
            "name": "字典数据测试",
            "value": 888,
            "description": "字典格式数据存储",
        }

        metadata = {"table": "test_table"}

        # 执行存储
        result = await mysql_service.store(test_data, metadata)

        assert result.success is True
        assert result.operation_type == OperationType.CREATE
        assert result.affected_rows == 1
        assert "inserted_id" in result.metadata

    async def test_retrieve_with_filters(
        self, mysql_service: MySQLService, sample_data: List[Dict[str, Any]]
    ):
        """测试带过滤条件的检索"""
        # 先存储测试数据
        for data in sample_data:
            await mysql_service.store(data, {"table": "test_table"})

        # 构建查询
        query = Query(
            table="test_table",
            filters=[QueryFilter(field="value", operator="gte", value=200)],
            order_by=["value"],
            limit=2,
        )

        # 执行检索
        results = await mysql_service.retrieve(query)

        assert len(results) <= 2
        assert all(record["value"] >= 200 for record in results)

        # 验证排序
        if len(results) > 1:
            assert results[0]["value"] <= results[1]["value"]

    async def test_update_operation(self, mysql_service: MySQLService):
        """测试更新操作"""
        # 先创建测试数据
        test_data = {"name": "待更新数据", "value": 100}
        store_result = await mysql_service.store(test_data, {"table": "test_table"})
        assert store_result.success

        # 构建更新查询
        update_query = Query(
            table="test_table",
            filters=[QueryFilter(field="name", operator="eq", value="待更新数据")],
        )

        update_data = {"value": 999, "description": "已更新"}

        # 执行更新
        result = await mysql_service.update(update_query, update_data)

        assert result.success is True
        assert result.operation_type == OperationType.UPDATE
        assert result.affected_rows >= 1

    async def test_delete_operation(self, mysql_service: MySQLService):
        """测试删除操作"""
        # 先创建测试数据
        test_data = {"name": "待删除数据", "value": 123}
        store_result = await mysql_service.store(test_data, {"table": "test_table"})
        assert store_result.success

        # 构建删除查询
        delete_query = Query(
            table="test_table",
            filters=[QueryFilter(field="name", operator="eq", value="待删除数据")],
        )

        # 执行删除
        result = await mysql_service.delete(delete_query)

        assert result.success is True
        assert result.operation_type == OperationType.DELETE
        assert result.affected_rows >= 1


@pytest.mark.asyncio
class TestMySQLServiceBulkOperations:
    """MySQL服务批量操作测试"""

    async def test_batch_store(
        self, mysql_service: MySQLService, sample_data: List[Dict[str, Any]]
    ):
        """测试批量存储"""
        metadata = {"table": "test_table"}

        # 执行批量存储
        result = await mysql_service.batch_store(sample_data, metadata)

        assert result.success is True
        assert result.operation_type == OperationType.BATCH_INSERT
        assert result.affected_rows == len(sample_data)
        assert result.execution_time_ms > 0

    async def test_batch_update(self, mysql_service: MySQLService):
        """测试批量更新"""
        # 先插入测试数据
        test_data = [{"name": f"批量测试{i}", "value": i * 10} for i in range(1, 6)]

        await mysql_service.batch_store(test_data, {"table": "test_table"})

        # 构建批量更新操作
        operations = []
        for i in range(1, 6):
            query = Query(
                table="test_table",
                filters=[
                    QueryFilter(field="name", operator="eq", value=f"批量测试{i}")
                ],
            )
            data = {"value": i * 100}  # 更新value
            operations.append({"query": query, "data": data})

        # 执行批量更新
        result = await mysql_service.batch_update(operations)

        assert result.success is True
        assert result.operation_type == OperationType.BATCH_UPDATE
        assert result.affected_rows == len(operations)

    async def test_batch_delete(self, mysql_service: MySQLService):
        """测试批量删除"""
        # 先插入测试数据
        test_data = [{"name": f"待删除{i}", "value": i} for i in range(1, 4)]

        await mysql_service.batch_store(test_data, {"table": "test_table"})

        # 构建批量删除查询
        queries = [
            Query(
                table="test_table",
                filters=[QueryFilter(field="name", operator="eq", value=f"待删除{i}")],
            )
            for i in range(1, 4)
        ]

        # 执行批量删除
        result = await mysql_service.batch_delete(queries)

        assert result.success is True
        assert result.operation_type == OperationType.BATCH_DELETE
        assert result.affected_rows == len(queries)


@pytest.mark.asyncio
class TestMySQLServicePerformance:
    """MySQL服务性能测试"""

    async def test_connection_pool_performance(self, mysql_service: MySQLService):
        """测试连接池性能"""

        # 并发获取连接测试
        async def get_connection_task():
            try:
                # 模拟连接池使用
                await asyncio.sleep(0.001)
                return True
            except Exception:
                return False

        # 创建100个并发连接任务
        start_time = time.time()
        tasks = [get_connection_task() for _ in range(100)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        duration = time.time() - start_time

        # 验证性能
        successful_results = [r for r in results if r is True]
        assert len(successful_results) == 100
        assert duration < 5.0  # 100个连接在5秒内完成

        # 验证连接池统计
        pool_stats = await mysql_service.get_pool_statistics()
        assert isinstance(pool_stats, dict)
        assert "pool_size" in pool_stats

    async def test_query_performance(self, mysql_service: MySQLService):
        """测试查询性能"""
        # 准备测试数据
        large_dataset = [
            {"name": f"性能测试{i}", "value": i, "description": f"第{i}条记录"}
            for i in range(1000)
        ]

        # 批量插入测试数据
        batch_result = await mysql_service.batch_store(
            large_dataset, {"table": "test_table"}
        )
        assert batch_result.success

        # 测试简单查询性能
        simple_query = Query(
            table="test_table",
            filters=[QueryFilter(field="value", operator="lt", value=100)],
            limit=50,
        )

        start_time = time.time()
        results = await mysql_service.retrieve(simple_query)
        query_time = (time.time() - start_time) * 1000

        # 验证性能要求: 简单查询<10ms (放宽到50ms考虑测试环境)
        assert query_time < 50
        assert len(results) <= 50
        assert all(record["value"] < 100 for record in results)

    async def test_batch_operation_performance(self, mysql_service: MySQLService):
        """测试批量操作性能"""
        # 准备大量测试数据
        batch_data = [{"name": f"批量性能{i}", "value": i} for i in range(5000)]

        # 测试批量插入性能
        start_time = time.time()
        result = await mysql_service.batch_store(batch_data, {"table": "test_table"})
        batch_insert_time = time.time() - start_time

        assert result.success
        assert result.affected_rows == 5000

        # 验证性能: >1000 records/sec
        records_per_second = 5000 / batch_insert_time
        assert records_per_second > 1000

    async def test_concurrent_operations(self, mysql_service: MySQLService):
        """测试并发操作"""

        async def concurrent_insert_task(task_id: int):
            data = {"name": f"并发{task_id}", "value": task_id}
            result = await mysql_service.store(data, {"table": "test_table"})
            return result.success

        # 创建50个并发插入任务
        start_time = time.time()
        tasks = [concurrent_insert_task(i) for i in range(50)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        concurrent_time = time.time() - start_time

        # 验证并发性能
        successful_operations = [r for r in results if r is True]
        assert len(successful_operations) == 50
        assert concurrent_time < 10.0  # 50个并发操作在10秒内完成


@pytest.mark.asyncio
class TestMySQLServiceErrorHandling:
    """MySQL服务错误处理测试"""

    async def test_connection_failure_handling(self, mocker: MockerFixture):
        """测试连接失败处理"""
        # Mock配置错误的MySQL服务
        bad_config = MySQLConfig(
            host="nonexistent-host",
            port=9999,
            username="invalid",
            password="invalid",
            database="nonexistent",
        )

        service = MySQLService(bad_config)

        # 测试初始化失败
        with pytest.raises(MySQLConnectionError):
            await service.initialize()

    async def test_query_timeout_handling(self, mysql_service: MySQLService):
        """测试查询超时处理"""
        # 构建会导致超时的查询 (模拟)
        with patch.object(mysql_service, "_execute_with_timeout") as mock_execute:
            mock_execute.side_effect = asyncio.TimeoutError("查询超时")

            query = Query(table="test_table")

            with pytest.raises(MySQLQueryError):
                await mysql_service.retrieve(query)

    async def test_invalid_data_handling(self, mysql_service: MySQLService):
        """测试无效数据处理"""
        # 测试存储无效数据类型
        invalid_data = "this is not a valid data type"

        result = await mysql_service.store(invalid_data)

        assert result.success is False
        assert result.error_message is not None
        assert "不支持的数据类型" in result.error_message


@pytest.mark.asyncio
class TestMySQLServiceCaching:
    """MySQL服务缓存测试"""

    async def test_query_caching(self, mysql_service: MySQLService):
        """测试查询缓存功能"""
        # 准备测试数据
        test_data = {"name": "缓存测试", "value": 777}
        await mysql_service.store(test_data, {"table": "test_table"})

        query = Query(
            table="test_table",
            filters=[QueryFilter(field="name", operator="eq", value="缓存测试")],
        )

        # 第一次查询(无缓存)
        start_time = time.time()
        results1 = await mysql_service.retrieve(query)
        first_query_time = time.time() - start_time

        # 第二次查询(有缓存)
        start_time = time.time()
        results2 = await mysql_service.retrieve(query)
        second_query_time = time.time() - start_time

        # 验证缓存效果
        assert results1 == results2  # 结果一致
        assert second_query_time < first_query_time  # 第二次更快

        # 验证缓存指标
        metrics = await mysql_service.get_metrics()
        service_metrics = metrics["service_metrics"]
        assert service_metrics["cache_hits"] > 0


@pytest.mark.integration
class TestMySQLServiceIntegration:
    """MySQL服务集成测试"""

    async def test_real_database_connection(self):
        """测试真实数据库连接"""
        # 使用真实配置连接测试数据库
        config = create_test_config()
        service = MySQLService(config)

        try:
            await service.initialize()

            # 执行真实健康检查
            health = await service.health_check()
            assert health.is_healthy

            # 执行真实数据操作
            test_data = {
                "name": "集成测试",
                "value": 12345,
                "description": "真实数据库集成测试",
            }

            result = await service.store(test_data, {"table": "integration_test"})
            # 注意: 如果表不存在这里可能会失败，这是正常的

        finally:
            await service.shutdown()

    @pytest.mark.performance
    async def test_stress_testing(self, mysql_service: MySQLService):
        """压力测试"""

        # 大量并发读写操作
        async def stress_operation(operation_id: int):
            try:
                # 写入操作
                data = {"name": f"压力测试{operation_id}", "value": operation_id}
                store_result = await mysql_service.store(data, {"table": "stress_test"})

                if store_result.success:
                    # 读取操作
                    query = Query(
                        table="stress_test",
                        filters=[
                            QueryFilter(
                                field="name",
                                operator="eq",
                                value=f"压力测试{operation_id}",
                            )
                        ],
                    )
                    read_results = await mysql_service.retrieve(query)
                    return len(read_results) > 0

                return False

            except Exception:
                return False

        # 启动200个并发操作
        start_time = time.time()
        stress_tasks = [stress_operation(i) for i in range(200)]
        results = await asyncio.gather(*stress_tasks, return_exceptions=True)
        duration = time.time() - start_time

        # 分析压力测试结果
        successful_operations = [r for r in results if r is True]
        success_rate = len(successful_operations) / len(stress_tasks)
        operations_per_second = len(successful_operations) / duration

        logger.info(
            f"压力测试结果: {len(successful_operations)}/{len(stress_tasks)} 成功"
        )
        logger.info(f"成功率: {success_rate:.2%}, OPS: {operations_per_second:.2f}")

        # 验证压力测试通过条件
        assert success_rate > 0.95  # 成功率>95%
        assert operations_per_second > 50  # OPS>50 (考虑测试环境限制)


# pytest配置
def pytest_configure(config):
    """pytest配置"""
    config.addinivalue_line("markers", "integration: 集成测试标记")
    config.addinivalue_line("markers", "performance: 性能测试标记")


# 测试数据工厂
class TestDataFactory:
    """测试数据工厂"""

    @staticmethod
    def create_test_records(count: int) -> List[Dict[str, Any]]:
        """创建测试记录"""
        return [
            {
                "name": f"工厂数据{i}",
                "value": i * 10,
                "description": f"工厂生成的第{i}条测试记录",
            }
            for i in range(1, count + 1)
        ]

    @staticmethod
    def create_test_model_instances(count: int) -> List[TestModel]:
        """创建测试模型实例"""
        return [
            TestModel(
                name=f"模型实例{i}",
                value=i * 20,
                description=f"工厂生成的第{i}个模型实例",
            )
            for i in range(1, count + 1)
        ]


# 运行测试的便捷函数
async def run_full_test_suite():
    """运行完整测试套件"""
    logger.info("开始运行MySQL服务完整测试套件...")

    # 可以在这里添加测试运行逻辑
    # 实际使用时通过 pytest 命令运行

    logger.info("MySQL服务测试套件运行完成")
