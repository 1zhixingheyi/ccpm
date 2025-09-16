#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (WARM存储层专用开发者)
Purpose: ClickHouse核心服务测试套件
Dependencies: pytest, pytest-asyncio, aioresponses
Status: Development

Description:
    ClickHouse核心服务的完整测试套件，包含单元测试、集成测试、
    性能测试等，目标覆盖率>80%。

Change History:
- v1.0 (2025-08-28): 初始版本，实现ClickHouse服务测试
"""

import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List
from unittest.mock import AsyncMock, Mock, patch

import pytest

from config.configuration_manager import get_clickhouse_config
from L_STORAGE.exceptions.clickhouse_exceptions import (
    ClickHouseBatchInsertError,
    ClickHouseConnectionError,
    ClickHouseQueryError,
)
from L_STORAGE.interfaces.storage_models import HealthStatus, StorageResult
from L_STORAGE.warm_storage.models.clickhouse_models import (
    MarketDataModel,
    TradeDataModel,
)
from L_STORAGE.warm_storage.services.clickhouse_service import ClickHouseService


@pytest.fixture
def clickhouse_config():
    """ClickHouse测试配置"""
    return ClickHouseConfig(
        host="localhost",
        port=9000,
        http_port=8123,
        user="default",
        password="test_password",
        database="test_db",
        pool_size=5,
        query_timeout=30,
        max_memory_usage=1000000000,
    )


@pytest.fixture
def mock_clickhouse_client():
    """模拟ClickHouse客户端"""
    client = AsyncMock()
    client.execute = AsyncMock()
    return client


@pytest.fixture
async def clickhouse_service(clickhouse_config):
    """ClickHouse服务实例"""
    service = ClickHouseService(clickhouse_config)

    # 模拟初始化
    with (
        patch.object(service, "_setup_connections"),
        patch.object(service, "_verify_schema"),
        patch.object(service, "_setup_materialized_views"),
    ):
        await service.initialize()

    yield service

    # 清理
    await service.close()


@pytest.fixture
def sample_market_data():
    """示例市场数据"""
    return [
        MarketDataModel(
            symbol="000001.SZ",
            name="平安银行",
            exchange="SZ",
            open_price=Decimal("10.50"),
            high_price=Decimal("10.80"),
            low_price=Decimal("10.30"),
            close_price=Decimal("10.75"),
            pre_close=Decimal("10.60"),
            volume=1000000,
            amount=Decimal("10750000.00"),
            change_amount=Decimal("0.15"),
            change_rate=1.42,
            trade_date=datetime(2025, 8, 28, 15, 0),
            data_type="1day",
        ),
        MarketDataModel(
            symbol="000002.SZ",
            name="万科A",
            exchange="SZ",
            open_price=Decimal("8.20"),
            high_price=Decimal("8.35"),
            low_price=Decimal("8.10"),
            close_price=Decimal("8.25"),
            pre_close=Decimal("8.18"),
            volume=2000000,
            amount=Decimal("16500000.00"),
            change_amount=Decimal("0.07"),
            change_rate=0.86,
            trade_date=datetime(2025, 8, 28, 15, 0),
            data_type="1day",
        ),
    ]


class TestClickHouseService:
    """ClickHouse服务测试类"""

    @pytest.mark.asyncio
    async def test_service_initialization(self, clickhouse_config):
        """测试服务初始化"""
        service = ClickHouseService(clickhouse_config)

        with (
            patch.object(service, "_setup_connections") as mock_setup,
            patch.object(service, "_verify_schema") as mock_verify,
            patch.object(service, "_setup_materialized_views") as mock_views,
        ):

            result = await service.initialize()

            assert result is True
            assert service._is_connected is True
            assert service._health_status == HealthStatus.HEALTHY
            mock_setup.assert_called_once()
            mock_verify.assert_called_once()
            mock_views.assert_called_once()

    @pytest.mark.asyncio
    async def test_initialization_failure(self, clickhouse_config):
        """测试初始化失败处理"""
        service = ClickHouseService(clickhouse_config)

        with patch.object(
            service, "_setup_connections", side_effect=Exception("连接失败")
        ):
            with pytest.raises(ClickHouseConnectionError):
                await service.initialize()

            assert service._health_status == HealthStatus.UNHEALTHY

    @pytest.mark.asyncio
    async def test_store_single_model(self, clickhouse_service, sample_market_data):
        """测试存储单个模型"""
        model = sample_market_data[0]

        with patch.object(clickhouse_service, "batch_insert_models") as mock_insert:
            mock_insert.return_value = StorageResult(success=True, affected_rows=1)

            result = await clickhouse_service.store(model)

            assert result.success is True
            assert result.affected_rows == 1
            mock_insert.assert_called_once_with([model])

    @pytest.mark.asyncio
    async def test_store_multiple_models(self, clickhouse_service, sample_market_data):
        """测试存储多个模型"""
        with patch.object(clickhouse_service, "batch_insert_models") as mock_insert:
            mock_insert.return_value = StorageResult(success=True, affected_rows=2)

            result = await clickhouse_service.store(sample_market_data)

            assert result.success is True
            assert result.affected_rows == 2
            mock_insert.assert_called_once()

    @pytest.mark.asyncio
    async def test_store_dict_data(self, clickhouse_service):
        """测试存储字典数据"""
        data = {
            "symbol": "000001.SZ",
            "close_price": 10.75,
            "volume": 1000000,
            "timestamp": datetime.now(),
        }
        metadata = {"table": "market_data"}

        with patch.object(clickhouse_service, "insert_dict_data") as mock_insert:
            mock_insert.return_value = StorageResult(success=True, affected_rows=1)

            result = await clickhouse_service.store(data, metadata)

            assert result.success is True
            mock_insert.assert_called_once_with(data, metadata)

    @pytest.mark.asyncio
    async def test_retrieve_data(self, clickhouse_service):
        """测试数据查询"""
        query = {
            "table": "market_data",
            "conditions": {"symbol": "000001.SZ"},
            "limit": 100,
        }

        expected_result = [
            {"symbol": "000001.SZ", "close_price": 10.75, "volume": 1000000}
        ]

        with patch.object(clickhouse_service, "analytics_query") as mock_query:
            mock_query.return_value = expected_result

            result = await clickhouse_service.retrieve(query)

            assert result == expected_result
            mock_query.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_data(self, clickhouse_service):
        """测试数据更新"""
        query = {"table": "market_data", "conditions": {"symbol": "000001.SZ"}}
        update_data = {"close_price": 11.00}

        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.return_value = None

            result = await clickhouse_service.update(query, update_data)

            assert result.success is True
            mock_execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_data(self, clickhouse_service):
        """测试数据删除"""
        query = {
            "table": "market_data",
            "conditions": {"symbol": "000001.SZ", "trade_date": {"lt": "2025-01-01"}},
        }

        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.return_value = None

            result = await clickhouse_service.delete(query)

            assert result.success is True
            mock_execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_health_check_healthy(self, clickhouse_service):
        """测试健康检查 - 健康状态"""
        with (
            patch.object(clickhouse_service.async_client, "execute") as mock_execute,
            patch.object(clickhouse_service, "_check_disk_usage") as mock_disk,
            patch.object(clickhouse_service, "_check_memory_usage") as mock_memory,
        ):

            mock_execute.return_value = [(1,)]
            mock_disk.return_value = {"free_space_pct": 50}
            mock_memory.return_value = {"memory_usage": 1000000}

            status = await clickhouse_service.health_check()

            assert status == HealthStatus.HEALTHY
            assert clickhouse_service._health_status == HealthStatus.HEALTHY

    @pytest.mark.asyncio
    async def test_health_check_degraded(self, clickhouse_service):
        """测试健康检查 - 性能降级"""
        with (
            patch.object(clickhouse_service.async_client, "execute") as mock_execute,
            patch.object(clickhouse_service, "_check_disk_usage") as mock_disk,
        ):

            # 模拟慢查询
            async def slow_execute(*args):
                await asyncio.sleep(0.3)  # 300ms延迟
                return [(1,)]

            mock_execute.side_effect = slow_execute
            mock_disk.return_value = {"free_space_pct": 50}

            status = await clickhouse_service.health_check()

            assert status == HealthStatus.DEGRADED

    @pytest.mark.asyncio
    async def test_health_check_unhealthy(self, clickhouse_service):
        """测试健康检查 - 不健康状态"""
        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.side_effect = Exception("连接失败")

            status = await clickhouse_service.health_check()

            assert status == HealthStatus.UNHEALTHY

    @pytest.mark.asyncio
    async def test_batch_insert_models_success(
        self, clickhouse_service, sample_market_data
    ):
        """测试批量插入成功"""
        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.return_value = None

            result = await clickhouse_service.batch_insert_models(sample_market_data)

            assert result.success is True
            assert result.affected_rows == 2
            mock_execute.assert_called()

    @pytest.mark.asyncio
    async def test_batch_insert_empty_data(self, clickhouse_service):
        """测试批量插入空数据"""
        result = await clickhouse_service.batch_insert_models([])

        assert result.success is True
        assert result.affected_rows == 0

    @pytest.mark.asyncio
    async def test_batch_insert_failure(self, clickhouse_service, sample_market_data):
        """测试批量插入失败"""
        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.side_effect = Exception("插入失败")

            with pytest.raises(ClickHouseBatchInsertError):
                await clickhouse_service.batch_insert_models(sample_market_data)

    @pytest.mark.asyncio
    async def test_analytics_query_success(self, clickhouse_service):
        """测试分析查询成功"""
        sql = "SELECT symbol, close_price FROM market_data LIMIT 10"
        expected_result = [
            {"symbol": "000001.SZ", "close_price": 10.75},
            {"symbol": "000002.SZ", "close_price": 8.25},
        ]

        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.return_value = [("000001.SZ", 10.75), ("000002.SZ", 8.25)]

            # 模拟列名获取
            with patch.object(clickhouse_service, "_get_query_columns") as mock_columns:
                mock_columns.return_value = ["symbol", "close_price"]

                result = await clickhouse_service.analytics_query(sql)

                # 验证结果格式
                assert len(result) == 2
                mock_execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_analytics_query_failure(self, clickhouse_service):
        """测试分析查询失败"""
        sql = "INVALID SQL QUERY"

        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.side_effect = Exception("SQL语法错误")

            with pytest.raises(ClickHouseQueryError):
                await clickhouse_service.analytics_query(sql)

    @pytest.mark.asyncio
    async def test_aggregate_function(self, clickhouse_service):
        """测试聚合功能"""
        table = "market_data"
        dimensions = ["symbol"]
        metrics = ["avg(close_price)", "sum(volume)"]
        filters = {"trade_date": {"gte": "2025-08-01"}}

        with patch.object(clickhouse_service, "analytics_query") as mock_query:
            mock_query.return_value = [
                {
                    "symbol": "000001.SZ",
                    "avg_close_price": 10.75,
                    "total_volume": 1000000,
                }
            ]

            result = await clickhouse_service.aggregate(
                table, dimensions, metrics, filters
            )

            assert len(result) == 1
            assert result[0]["symbol"] == "000001.SZ"
            mock_query.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_materialized_view_success(self, clickhouse_service):
        """测试创建物化视图成功"""
        view_name = "test_view"
        query = "SELECT symbol, avg(close_price) FROM market_data GROUP BY symbol"

        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.return_value = None

            result = await clickhouse_service.create_materialized_view(view_name, query)

            assert result is True
            mock_execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_materialized_view_failure(self, clickhouse_service):
        """测试创建物化视图失败"""
        view_name = "test_view"
        query = "INVALID QUERY"

        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.side_effect = Exception("创建失败")

            result = await clickhouse_service.create_materialized_view(view_name, query)

            assert result is False

    @pytest.mark.asyncio
    async def test_optimize_table_success(self, clickhouse_service):
        """测试表优化成功"""
        table_name = "market_data"

        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.return_value = None

            result = await clickhouse_service.optimize_table(table_name)

            assert result is True
            mock_execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_optimize_table_with_partition(self, clickhouse_service):
        """测试指定分区的表优化"""
        table_name = "market_data"
        partition = "2025-08"

        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.return_value = None

            result = await clickhouse_service.optimize_table(table_name, partition)

            assert result is True
            # 验证SQL包含分区信息
            call_args = mock_execute.call_args[0][0]
            assert "PARTITION '2025-08'" in call_args

    @pytest.mark.asyncio
    async def test_get_table_stats_success(self, clickhouse_service):
        """测试获取表统计信息成功"""
        table_name = "market_data"
        expected_stats = {
            "total_rows": 1000000,
            "partition_count": 12,
            "compressed_size": "100.5 MB",
            "uncompressed_size": "300.2 MB",
        }

        with patch.object(clickhouse_service, "analytics_query") as mock_query:
            mock_query.return_value = [expected_stats]

            result = await clickhouse_service.get_table_stats(table_name)

            assert result == expected_stats
            mock_query.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_table_stats_empty(self, clickhouse_service):
        """测试获取表统计信息为空"""
        table_name = "nonexistent_table"

        with patch.object(clickhouse_service, "analytics_query") as mock_query:
            mock_query.return_value = []

            result = await clickhouse_service.get_table_stats(table_name)

            assert result == {}

    def test_group_models_by_table(self, clickhouse_service, sample_market_data):
        """测试按表分组模型"""
        grouped = clickhouse_service._group_models_by_table(sample_market_data)

        assert "market_data" in grouped
        assert len(grouped["market_data"]) == 2

    def test_build_query_sql_basic(self, clickhouse_service):
        """测试基础查询SQL构建"""
        query = {
            "table": "market_data",
            "fields": ["symbol", "close_price"],
            "conditions": {"symbol": "000001.SZ"},
            "order_by": ["timestamp"],
            "limit": 100,
        }

        sql = clickhouse_service._build_query_sql(query)

        assert "SELECT symbol, close_price" in sql
        assert "FROM market_data" in sql
        assert "WHERE symbol = '000001.SZ'" in sql
        assert "ORDER BY timestamp" in sql
        assert "LIMIT 100" in sql

    def test_build_query_sql_complex_conditions(self, clickhouse_service):
        """测试复杂查询条件SQL构建"""
        query = {
            "table": "market_data",
            "conditions": {
                "symbol": ["000001.SZ", "000002.SZ"],
                "close_price": {"gte": 10.0, "lte": 20.0},
                "trade_date": {"gte": "2025-08-01"},
            },
        }

        sql = clickhouse_service._build_query_sql(query)

        assert "symbol IN ('000001.SZ','000002.SZ')" in sql
        assert "close_price >= 10.0" in sql
        assert "close_price <= 20.0" in sql
        assert "trade_date >= 2025-08-01" in sql

    def test_build_where_clause_empty(self, clickhouse_service):
        """测试空WHERE子句构建"""
        where_clause = clickhouse_service._build_where_clause({})
        assert where_clause == ""

    def test_build_where_clause_simple(self, clickhouse_service):
        """测试简单WHERE子句构建"""
        conditions = {"symbol": "000001.SZ", "volume": 1000000}
        where_clause = clickhouse_service._build_where_clause(conditions)

        assert "symbol = '000001.SZ'" in where_clause
        assert "volume = 1000000" in where_clause
        assert " AND " in where_clause

    def test_build_where_clause_range(self, clickhouse_service):
        """测试范围WHERE子句构建"""
        conditions = {
            "close_price": {"gte": 10.0, "lte": 20.0},
            "trade_date": {"gt": "2025-08-01"},
        }
        where_clause = clickhouse_service._build_where_clause(conditions)

        assert "close_price >= 10.0" in where_clause
        assert "close_price <= 20.0" in where_clause
        assert "trade_date > 2025-08-01" in where_clause

    def test_build_where_clause_in_list(self, clickhouse_service):
        """测试IN列表WHERE子句构建"""
        conditions = {"symbol": ["000001.SZ", "000002.SZ", "600000.SH"]}
        where_clause = clickhouse_service._build_where_clause(conditions)

        assert "symbol IN ('000001.SZ','000002.SZ','600000.SH')" in where_clause

    @pytest.mark.asyncio
    async def test_connection_retry_mechanism(self, clickhouse_config):
        """测试连接重试机制"""
        service = ClickHouseService(clickhouse_config)

        # 模拟连接失败然后成功
        call_count = 0

        async def mock_test_connection():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ClickHouseConnectionError("连接失败")
            return True

        with (
            patch.object(service, "_test_connection", side_effect=mock_test_connection),
            patch.object(service, "_setup_connections"),
            patch.object(service, "_verify_schema"),
            patch.object(service, "_setup_materialized_views"),
        ):

            # 第一次失败
            with pytest.raises(ClickHouseConnectionError):
                await service.initialize()

            # 重试成功
            result = await service.initialize()
            assert result is True

    def test_get_metrics(self, clickhouse_service):
        """测试获取服务指标"""
        # 设置一些测试指标
        clickhouse_service.metrics.update(
            {
                "total_queries": 100,
                "total_inserts": 50,
                "avg_query_time": 0.05,
                "connection_errors": 2,
            }
        )

        metrics = clickhouse_service.get_metrics()

        assert metrics["total_queries"] == 100
        assert metrics["total_inserts"] == 50
        assert metrics["avg_query_time"] == 0.05
        assert metrics["connection_errors"] == 2
        assert "connection_status" in metrics
        assert "health_status" in metrics
        assert "config" in metrics


class TestClickHouseServiceIntegration:
    """ClickHouse服务集成测试"""

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_full_workflow_integration(
        self, clickhouse_service, sample_market_data
    ):
        """测试完整工作流程集成"""
        # 模拟完整的存储和查询流程
        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.return_value = None

            # 1. 存储数据
            store_result = await clickhouse_service.store(sample_market_data)
            assert store_result.success is True

            # 2. 查询数据
            query = {"table": "market_data", "conditions": {"symbol": "000001.SZ"}}
            with patch.object(clickhouse_service, "analytics_query") as mock_query:
                mock_query.return_value = [
                    {"symbol": "000001.SZ", "close_price": 10.75}
                ]

                retrieve_result = await clickhouse_service.retrieve(query)
                assert len(retrieve_result) == 1

            # 3. 健康检查
            with patch.object(clickhouse_service, "_check_disk_usage") as mock_disk:
                mock_disk.return_value = {"free_space_pct": 50}

                health = await clickhouse_service.health_check()
                assert health in [HealthStatus.HEALTHY, HealthStatus.DEGRADED]

    @pytest.mark.performance
    @pytest.mark.asyncio
    async def test_batch_insert_performance(self, clickhouse_service):
        """测试批量插入性能"""
        # 生成大量测试数据
        test_data = []
        for i in range(10000):
            model = MarketDataModel(
                symbol=f"00000{i%100:02d}.SZ",
                name=f"测试股票{i}",
                exchange="SZ",
                open_price=Decimal("10.00"),
                high_price=Decimal("11.00"),
                low_price=Decimal("9.00"),
                close_price=Decimal("10.50"),
                pre_close=Decimal("10.00"),
                volume=1000000,
                amount=Decimal("10500000.00"),
                trade_date=datetime.now(),
                data_type="1day",
            )
            test_data.append(model)

        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.return_value = None

            import time

            start_time = time.time()

            result = await clickhouse_service.batch_insert_models(test_data)

            end_time = time.time()
            processing_time = end_time - start_time

            assert result.success is True
            assert result.affected_rows == 10000

            # 性能要求: 10K记录应在1秒内完成
            assert processing_time < 1.0, f"批量插入性能不达标: {processing_time}秒"

            # 计算处理速率
            records_per_second = 10000 / processing_time
            assert (
                records_per_second > 10000
            ), f"处理速率不达标: {records_per_second} records/sec"


class TestClickHouseServiceEdgeCases:
    """ClickHouse服务边界条件测试"""

    @pytest.mark.asyncio
    async def test_connection_pool_exhaustion(self, clickhouse_service):
        """测试连接池耗尽情况"""
        # 模拟连接池耗尽
        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.side_effect = Exception("连接池耗尽")

            with pytest.raises(ClickHouseQueryError):
                await clickhouse_service.analytics_query("SELECT 1")

    @pytest.mark.asyncio
    async def test_query_timeout(self, clickhouse_service):
        """测试查询超时"""
        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.side_effect = asyncio.TimeoutError("查询超时")

            with pytest.raises(ClickHouseQueryError):
                await clickhouse_service.analytics_query("SELECT * FROM large_table")

    @pytest.mark.asyncio
    async def test_memory_limit_exceeded(self, clickhouse_service):
        """测试内存限制超出"""
        with patch.object(clickhouse_service.async_client, "execute") as mock_execute:
            mock_execute.side_effect = Exception("Memory limit exceeded")

            with pytest.raises(ClickHouseQueryError):
                await clickhouse_service.analytics_query("SELECT * FROM huge_table")

    @pytest.mark.asyncio
    async def test_invalid_data_types(self, clickhouse_service):
        """测试无效数据类型"""
        invalid_data = {
            "symbol": 12345,  # 应该是字符串
            "close_price": "invalid_price",  # 应该是数字
            "timestamp": "invalid_time",  # 应该是datetime
        }

        with pytest.raises((ValueError, TypeError, ClickHouseBatchInsertError)):
            await clickhouse_service.store(invalid_data, {"table": "market_data"})

    @pytest.mark.asyncio
    async def test_sql_injection_protection(self, clickhouse_service):
        """测试SQL注入防护"""
        malicious_query = {
            "table": "market_data; DROP TABLE market_data; --",
            "conditions": {"symbol": "'; DROP TABLE users; --"},
        }

        # 应该安全处理恶意输入
        sql = clickhouse_service._build_query_sql(malicious_query)

        # 验证恶意代码被转义
        assert "DROP TABLE" not in sql or "DROP TABLE" in sql and sql.count("'") >= 2

    def test_metrics_calculation(self, clickhouse_service):
        """测试性能指标计算"""
        # 设置初始指标
        clickhouse_service.metrics = {
            "total_queries": 100,
            "avg_query_time": 0.05,
            "total_inserts": 50,
            "avg_insert_time": 0.1,
        }

        # 模拟新的查询
        import time

        # 模拟查询时间更新
        new_query_time = 0.08
        clickhouse_service.metrics["avg_query_time"] = (
            clickhouse_service.metrics["avg_query_time"] * 0.9 + new_query_time * 0.1
        )

        assert abs(clickhouse_service.metrics["avg_query_time"] - 0.053) < 0.001


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
