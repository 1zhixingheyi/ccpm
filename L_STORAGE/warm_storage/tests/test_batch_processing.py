#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (WARM存储层专用开发者)
Purpose: WARM存储层批处理服务测试套件
Dependencies: pytest, pytest-asyncio, asyncio
Status: Development

Description:
    WARM存储层BatchProcessor批处理服务测试套件，验证>1M rows/sec
    高性能批量数据处理能力，确保企业级性能要求达标。

Change History:
- v1.0 (2025-08-28): 初始版本，批处理性能和功能测试

测试覆盖范围:
- 批量插入性能测试
- 批量更新和删除测试
- 数据验证和清洗测试
- 错误处理和重试机制
- 内存优化测试
- 并发处理测试
"""

import asyncio
import time
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import numpy as np
import pytest

from L_STORAGE.warm_storage.models.analytics_models import TechnicalIndicatorsModel
from L_STORAGE.warm_storage.models.clickhouse_models import (
    MarketDataModel,
    TradeDataModel,
)

# 导入被测试模块
from L_STORAGE.warm_storage.services.batch_processor import BatchProcessor


class TestBatchProcessor:
    """BatchProcessor核心功能测试"""

    @pytest.fixture
    async def batch_processor(self):
        """创建批处理器实例"""
        with patch("clickhouse_connect.get_client"):
            processor = BatchProcessor()
            processor.client = AsyncMock()
            return processor

    @pytest.fixture
    def sample_market_data(self):
        """生成样本市场数据"""
        return [
            MarketDataModel(
                id=f"market_{i}",
                symbol="000001.SZ",
                open_price=Decimal(f"{10.0 + i * 0.01:.3f}"),
                high_price=Decimal(f"{11.0 + i * 0.01:.3f}"),
                low_price=Decimal(f"{9.5 + i * 0.01:.3f}"),
                close_price=Decimal(f"{10.5 + i * 0.01:.3f}"),
                volume=1000000 + i * 1000,
                amount=Decimal(f"{10500000.00 + i * 1000:.2f}"),
                trade_date=datetime(2025, 8, 28) + timedelta(minutes=i),
                data_type="1min",
            )
            for i in range(1000)
        ]


class TestBatchInsertPerformance:
    """批量插入性能测试"""

    @pytest.fixture
    async def batch_processor(self):
        with patch("clickhouse_connect.get_client"):
            processor = BatchProcessor()
            processor.client = AsyncMock()
            # 模拟插入成功
            processor.client.insert.return_value = None
            return processor

    @pytest.mark.asyncio
    async def test_large_batch_insert_performance(
        self, batch_processor, sample_market_data
    ):
        """测试大批量数据插入性能"""
        # 生成100万条记录用于性能测试
        large_dataset = sample_market_data * 1000  # 100万条记录

        start_time = time.time()

        # 执行批量插入
        result = await batch_processor.batch_insert(
            table_name="market_data", data=large_dataset, batch_size=10000
        )

        end_time = time.time()
        execution_time = end_time - start_time

        # 性能要求验证: >1M rows/sec
        rows_per_second = len(large_dataset) / execution_time
        assert (
            rows_per_second >= 1_000_000
        ), f"性能不达标: {rows_per_second:.0f} rows/sec < 1M"

        assert result.success is True
        assert result.processed_rows == len(large_dataset)

    @pytest.mark.asyncio
    async def test_optimized_batch_size_performance(self, batch_processor):
        """测试最优批次大小性能"""
        test_data = [
            MarketDataModel(
                id=f"test_{i}",
                symbol="000001.SZ",
                open_price=Decimal("10.00"),
                high_price=Decimal("11.00"),
                low_price=Decimal("9.50"),
                close_price=Decimal("10.50"),
                volume=1000000,
                amount=Decimal("10500000.00"),
                trade_date=datetime.now(),
                data_type="1min",
            )
            for i in range(50000)
        ]

        # 测试不同批次大小的性能
        batch_sizes = [1000, 5000, 10000, 20000, 50000]
        performance_results = {}

        for batch_size in batch_sizes:
            start_time = time.time()

            await batch_processor.batch_insert(
                table_name="market_data", data=test_data, batch_size=batch_size
            )

            end_time = time.time()
            performance_results[batch_size] = end_time - start_time

        # 找出最优批次大小
        optimal_batch_size = min(performance_results, key=performance_results.get)
        assert optimal_batch_size in batch_sizes

        # 最优性能应该 < 0.1秒处理5万条记录
        assert performance_results[optimal_batch_size] < 0.1

    @pytest.mark.asyncio
    async def test_concurrent_batch_insert_performance(self, batch_processor):
        """测试并发批量插入性能"""
        # 创建多个并发批次
        batch_count = 10
        batch_size = 10000

        async def insert_batch(batch_id: int):
            data = [
                MarketDataModel(
                    id=f"concurrent_{batch_id}_{i}",
                    symbol=f"00000{batch_id}.SZ",
                    open_price=Decimal("10.00"),
                    high_price=Decimal("11.00"),
                    low_price=Decimal("9.50"),
                    close_price=Decimal("10.50"),
                    volume=1000000,
                    amount=Decimal("10500000.00"),
                    trade_date=datetime.now(),
                    data_type="1min",
                )
                for i in range(batch_size)
            ]

            return await batch_processor.batch_insert(
                table_name="market_data", data=data, batch_size=1000
            )

        start_time = time.time()

        # 并发执行批量插入
        tasks = [insert_batch(i) for i in range(batch_count)]
        results = await asyncio.gather(*tasks)

        end_time = time.time()
        execution_time = end_time - start_time

        # 验证所有批次成功
        assert all(result.success for result in results)

        total_rows = batch_count * batch_size
        rows_per_second = total_rows / execution_time

        # 并发处理应该显著提升性能
        assert rows_per_second >= 500_000  # 至少50万行/秒


class TestBatchUpdateDelete:
    """批量更新删除测试"""

    @pytest.fixture
    async def batch_processor(self):
        with patch("clickhouse_connect.get_client"):
            processor = BatchProcessor()
            processor.client = AsyncMock()
            return processor

    @pytest.mark.asyncio
    async def test_batch_update_performance(self, batch_processor):
        """测试批量更新性能"""
        update_data = [
            {
                "id": f"update_{i}",
                "close_price": Decimal(f"{10.0 + i * 0.01:.3f}"),
                "updated_at": datetime.now(),
            }
            for i in range(100000)
        ]

        start_time = time.time()

        result = await batch_processor.batch_update(
            table_name="market_data", update_data=update_data, key_fields=["id"]
        )

        end_time = time.time()
        execution_time = end_time - start_time

        # 性能要求: 10万条更新 < 1秒
        assert execution_time < 1.0
        assert result.success is True
        assert result.processed_rows == len(update_data)

    @pytest.mark.asyncio
    async def test_conditional_batch_delete(self, batch_processor):
        """测试条件批量删除"""
        # 模拟删除条件
        delete_conditions = {
            "symbol": "000001.SZ",
            "trade_date__lt": date(2025, 7, 1),  # 删除7月前数据
        }

        # 模拟删除返回
        batch_processor.client.command.return_value = None

        result = await batch_processor.batch_delete(
            table_name="market_data", conditions=delete_conditions
        )

        assert result.success is True
        batch_processor.client.command.assert_called_once()

    @pytest.mark.asyncio
    async def test_batch_upsert_performance(self, batch_processor):
        """测试批量upsert性能"""
        upsert_data = [
            {
                "symbol": "000001.SZ",
                "calculation_date": date(2025, 8, 28),
                "ma5": Decimal(f"{12.0 + i * 0.01:.3f}"),
                "ma20": Decimal(f"{11.8 + i * 0.01:.3f}"),
                "rsi6": 60.0 + i * 0.1,
            }
            for i in range(50000)
        ]

        start_time = time.time()

        result = await batch_processor.batch_upsert(
            table_name="technical_indicators",
            data=upsert_data,
            key_fields=["symbol", "calculation_date"],
        )

        end_time = time.time()
        execution_time = end_time - start_time

        # 性能要求: 5万条upsert < 0.5秒
        assert execution_time < 0.5
        assert result.success is True


class TestDataValidationCleaning:
    """数据验证和清洗测试"""

    @pytest.fixture
    async def batch_processor(self):
        with patch("clickhouse_connect.get_client"):
            processor = BatchProcessor()
            processor.client = AsyncMock()
            return processor

    @pytest.mark.asyncio
    async def test_data_validation_pipeline(self, batch_processor):
        """测试数据验证流水线"""
        # 包含有效和无效数据的混合数据集
        mixed_data = [
            # 有效数据
            MarketDataModel(
                id="valid_1",
                symbol="000001.SZ",
                open_price=Decimal("10.00"),
                high_price=Decimal("11.00"),
                low_price=Decimal("9.50"),
                close_price=Decimal("10.50"),
                volume=1000000,
                amount=Decimal("10500000.00"),
                trade_date=datetime(2025, 8, 28),
                data_type="1min",
            ),
            # 无效数据 - 价格异常
            MarketDataModel(
                id="invalid_1",
                symbol="000002.SZ",
                open_price=Decimal("0.00"),  # 异常价格
                high_price=Decimal("-1.00"),  # 负价格
                low_price=Decimal("100000.00"),  # 异常高价
                close_price=Decimal("10.50"),
                volume=0,  # 异常成交量
                amount=Decimal("0.00"),
                trade_date=datetime(2025, 8, 28),
                data_type="1min",
            ),
        ]

        valid_data, invalid_data, validation_report = (
            await batch_processor.validate_and_clean_data(
                data=mixed_data,
                validation_rules={
                    "price_range": {"min": 0.01, "max": 10000},
                    "volume_min": 1,
                    "required_fields": ["symbol", "trade_date"],
                },
            )
        )

        assert len(valid_data) == 1
        assert len(invalid_data) == 1
        assert validation_report["total_records"] == 2
        assert validation_report["valid_records"] == 1
        assert validation_report["invalid_records"] == 1

    @pytest.mark.asyncio
    async def test_duplicate_detection_removal(self, batch_processor):
        """测试重复数据检测和去除"""
        # 创建包含重复记录的数据集
        data_with_duplicates = [
            MarketDataModel(
                id="dup_1",
                symbol="000001.SZ",
                trade_date=datetime(2025, 8, 28, 9, 30),
                close_price=Decimal("10.50"),
                volume=1000000,
                open_price=Decimal("10.00"),
                high_price=Decimal("11.00"),
                low_price=Decimal("9.50"),
                amount=Decimal("10500000.00"),
                data_type="1min",
            ),
            # 重复记录（相同symbol和时间）
            MarketDataModel(
                id="dup_2",
                symbol="000001.SZ",
                trade_date=datetime(2025, 8, 28, 9, 30),  # 相同时间
                close_price=Decimal("10.55"),  # 略有不同的价格
                volume=1000100,
                open_price=Decimal("10.00"),
                high_price=Decimal("11.00"),
                low_price=Decimal("9.50"),
                amount=Decimal("10550000.00"),
                data_type="1min",
            ),
        ]

        deduplicated_data = await batch_processor.remove_duplicates(
            data=data_with_duplicates, key_fields=["symbol", "trade_date"]
        )

        assert len(deduplicated_data) == 1  # 应该只保留一条记录
        # 默认保留最新的记录
        assert deduplicated_data[0].id == "dup_2"

    @pytest.mark.asyncio
    async def test_data_type_conversion(self, batch_processor):
        """测试数据类型转换和标准化"""
        # 原始字典数据（来自API）
        raw_data = [
            {
                "symbol": "000001.SZ",
                "open": "10.50",  # 字符串价格
                "high": "11.20",
                "low": "10.30",
                "close": "11.00",
                "volume": "1000000",  # 字符串数量
                "amount": "11000000.00",
                "date": "2025-08-28 09:30:00",  # 字符串时间
                "type": "minute",
            }
        ]

        converted_data = await batch_processor.convert_to_models(
            raw_data=raw_data,
            model_class=MarketDataModel,
            field_mapping={
                "open": "open_price",
                "high": "high_price",
                "low": "low_price",
                "close": "close_price",
                "date": "trade_date",
                "type": "data_type",
            },
        )

        assert len(converted_data) == 1
        model = converted_data[0]
        assert isinstance(model.open_price, Decimal)
        assert isinstance(model.volume, int)
        assert isinstance(model.trade_date, datetime)


class TestBatchMemoryOptimization:
    """批处理内存优化测试"""

    @pytest.fixture
    async def batch_processor(self):
        with patch("clickhouse_connect.get_client"):
            processor = BatchProcessor()
            processor.client = AsyncMock()
            return processor

    @pytest.mark.asyncio
    async def test_streaming_batch_processing(self, batch_processor):
        """测试流式批处理（内存优化）"""

        # 模拟超大数据集迭代器
        class LargeDataIterator:
            def __init__(self, total_size: int = 1_000_000):
                self.total_size = total_size
                self.current = 0

            def __aiter__(self):
                return self

            async def __anext__(self):
                if self.current >= self.total_size:
                    raise StopAsyncIteration

                data = MarketDataModel(
                    id=f"stream_{self.current}",
                    symbol="000001.SZ",
                    open_price=Decimal("10.00"),
                    high_price=Decimal("11.00"),
                    low_price=Decimal("9.50"),
                    close_price=Decimal("10.50"),
                    volume=1000000,
                    amount=Decimal("10500000.00"),
                    trade_date=datetime.now(),
                    data_type="1min",
                )
                self.current += 1
                return data

        data_stream = LargeDataIterator(100000)  # 10万条记录

        # 使用流式处理
        result = await batch_processor.streaming_batch_insert(
            table_name="market_data",
            data_stream=data_stream,
            batch_size=5000,
            max_memory_mb=100,  # 限制内存使用
        )

        assert result.success is True
        assert result.processed_rows == 100000
        assert result.memory_peak_mb <= 100  # 内存使用不超过限制

    @pytest.mark.asyncio
    async def test_memory_usage_monitoring(self, batch_processor):
        """测试内存使用监控"""
        import os

        import psutil

        # 获取当前进程
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB

        # 处理大量数据
        large_dataset = [
            MarketDataModel(
                id=f"memory_test_{i}",
                symbol="000001.SZ",
                open_price=Decimal("10.00"),
                high_price=Decimal("11.00"),
                low_price=Decimal("9.50"),
                close_price=Decimal("10.50"),
                volume=1000000,
                amount=Decimal("10500000.00"),
                trade_date=datetime.now(),
                data_type="1min",
            )
            for i in range(100000)
        ]

        result = await batch_processor.batch_insert_with_monitoring(
            table_name="market_data",
            data=large_dataset,
            batch_size=10000,
            memory_limit_mb=500,
        )

        peak_memory = process.memory_info().rss / 1024 / 1024
        memory_increase = peak_memory - initial_memory

        assert result.success is True
        assert memory_increase < 500  # 内存增长应在控制范围内


class TestBatchErrorHandling:
    """批处理错误处理测试"""

    @pytest.fixture
    async def batch_processor(self):
        with patch("clickhouse_connect.get_client"):
            processor = BatchProcessor()
            processor.client = AsyncMock()
            return processor

    @pytest.mark.asyncio
    async def test_partial_failure_handling(self, batch_processor):
        """测试部分失败处理"""
        # 模拟部分批次失败
        batch_processor.client.insert.side_effect = [
            None,  # 第一批成功
            Exception("Database error"),  # 第二批失败
            None,  # 第三批成功
        ]

        test_data = [
            MarketDataModel(
                id=f"partial_{i}",
                symbol="000001.SZ",
                open_price=Decimal("10.00"),
                high_price=Decimal("11.00"),
                low_price=Decimal("9.50"),
                close_price=Decimal("10.50"),
                volume=1000000,
                amount=Decimal("10500000.00"),
                trade_date=datetime.now(),
                data_type="1min",
            )
            for i in range(15000)  # 15000条记录，分3批
        ]

        result = await batch_processor.batch_insert_with_retry(
            table_name="market_data", data=test_data, batch_size=5000, max_retries=3
        )

        # 应该报告部分成功
        assert result.success is False  # 整体失败
        assert result.processed_rows == 10000  # 两批成功
        assert result.failed_rows == 5000  # 一批失败
        assert len(result.failed_batches) == 1

    @pytest.mark.asyncio
    async def test_retry_mechanism(self, batch_processor):
        """测试重试机制"""
        # 模拟网络不稳定：前2次失败，第3次成功
        failure_count = 0

        def mock_insert(*args, **kwargs):
            nonlocal failure_count
            failure_count += 1
            if failure_count < 3:
                raise ConnectionError("Network timeout")
            return None  # 成功

        batch_processor.client.insert.side_effect = mock_insert

        test_data = [
            MarketDataModel(
                id="retry_test",
                symbol="000001.SZ",
                open_price=Decimal("10.00"),
                high_price=Decimal("11.00"),
                low_price=Decimal("9.50"),
                close_price=Decimal("10.50"),
                volume=1000000,
                amount=Decimal("10500000.00"),
                trade_date=datetime.now(),
                data_type="1min",
            )
        ]

        result = await batch_processor.batch_insert(
            table_name="market_data", data=test_data, max_retries=5, retry_delay=0.1
        )

        assert result.success is True
        assert failure_count == 3  # 重试了3次

    @pytest.mark.asyncio
    async def test_transaction_rollback(self, batch_processor):
        """测试事务回滚"""
        # 模拟事务中间失败
        batch_processor.client.insert.side_effect = [
            None,  # 第一批成功
            Exception("Constraint violation"),  # 第二批失败
        ]

        test_data = [
            MarketDataModel(
                id=f"trans_{i}",
                symbol="000001.SZ",
                open_price=Decimal("10.00"),
                high_price=Decimal("11.00"),
                low_price=Decimal("9.50"),
                close_price=Decimal("10.50"),
                volume=1000000,
                amount=Decimal("10500000.00"),
                trade_date=datetime.now(),
                data_type="1min",
            )
            for i in range(10000)
        ]

        result = await batch_processor.batch_insert_with_transaction(
            table_name="market_data", data=test_data, batch_size=5000
        )

        # 事务应该全部回滚
        assert result.success is False
        assert result.processed_rows == 0  # 全部回滚
        assert "rolled back" in result.error_message.lower()


class TestBatchAnalyticsProcessing:
    """批量分析处理测试"""

    @pytest.fixture
    async def batch_processor(self):
        with patch("clickhouse_connect.get_client"):
            processor = BatchProcessor()
            processor.client = AsyncMock()
            return processor

    @pytest.mark.asyncio
    async def test_batch_technical_indicators_calculation(self, batch_processor):
        """测试批量技术指标计算"""
        # 模拟多个股票的历史数据
        symbols = [f"00000{i}.SZ" for i in range(1, 101)]  # 100只股票

        # 模拟查询返回历史价格数据
        mock_price_data = []
        for symbol in symbols:
            for day in range(30):  # 30天历史数据
                mock_price_data.append(
                    {
                        "symbol": symbol,
                        "close_price": 10.0 + day * 0.1 + np.random.normal(0, 0.5),
                        "trade_date": date(2025, 8, 28) - timedelta(days=29 - day),
                    }
                )

        batch_processor.client.query.return_value = mock_price_data

        start_time = time.time()

        # 批量计算技术指标
        result = await batch_processor.batch_calculate_technical_indicators(
            symbols=symbols,
            calculation_date=date(2025, 8, 28),
            indicators=["ma5", "ma20", "rsi6", "macd"],
        )

        end_time = time.time()
        execution_time = end_time - start_time

        # 性能要求: 100只股票技术指标计算 < 2秒
        assert execution_time < 2.0
        assert result.success is True
        assert len(result.processed_symbols) == 100

    @pytest.mark.asyncio
    async def test_batch_correlation_matrix(self, batch_processor):
        """测试批量相关性矩阵计算"""
        symbols = [f"00000{i:02d}.SZ" for i in range(1, 51)]  # 50只股票

        # 模拟价格数据
        mock_data = {}
        for symbol in symbols:
            prices = [
                10.0 + i * 0.1 + np.random.normal(0, 0.2) for i in range(252)
            ]  # 一年数据
            mock_data[symbol] = prices

        start_time = time.time()

        result = await batch_processor.batch_calculate_correlation_matrix(
            symbols=symbols, period_days=252
        )

        end_time = time.time()
        execution_time = end_time - start_time

        # 性能要求: 50x50相关性矩阵计算 < 5秒
        assert execution_time < 5.0
        assert result.success is True
        assert result.matrix_size == (50, 50)


class TestBatchDataPipeline:
    """批量数据流水线测试"""

    @pytest.fixture
    async def batch_processor(self):
        with patch("clickhouse_connect.get_client"):
            processor = BatchProcessor()
            processor.client = AsyncMock()
            return processor

    @pytest.mark.asyncio
    async def test_etl_pipeline_performance(self, batch_processor):
        """测试ETL流水线性能"""
        # Extract: 模拟从多个数据源提取数据
        raw_sources = {
            "tushare": [
                {"symbol": f"00000{i}.SZ", "price": 10.0 + i} for i in range(5000)
            ],
            "akshare": [
                {"code": f"00000{i}.SZ", "close": 10.1 + i} for i in range(5000)
            ],
            "qmt": [
                {"stock_code": f"00000{i}.SZ", "last_price": 9.9 + i}
                for i in range(5000)
            ],
        }

        start_time = time.time()

        # Transform: 数据转换和标准化
        normalized_data = await batch_processor.normalize_multi_source_data(
            sources=raw_sources, target_schema=MarketDataModel
        )

        # Load: 批量加载到ClickHouse
        load_result = await batch_processor.batch_insert(
            table_name="market_data", data=normalized_data, batch_size=1000
        )

        end_time = time.time()
        execution_time = end_time - start_time

        # ETL性能要求: 1.5万条记录处理 < 3秒
        assert execution_time < 3.0
        assert load_result.success is True
        assert len(normalized_data) <= 15000  # 去重后可能减少

    @pytest.mark.asyncio
    async def test_real_time_batch_processing(self, batch_processor):
        """测试实时批处理"""

        # 模拟实时数据流
        async def data_generator():
            """模拟实时数据生成器"""
            for i in range(1000):
                yield MarketDataModel(
                    id=f"realtime_{i}",
                    symbol="000001.SZ",
                    open_price=Decimal("10.00"),
                    high_price=Decimal("11.00"),
                    low_price=Decimal("9.50"),
                    close_price=Decimal("10.50"),
                    volume=1000000,
                    amount=Decimal("10500000.00"),
                    trade_date=datetime.now(),
                    data_type="tick",
                )
                await asyncio.sleep(0.001)  # 模拟数据到达间隔

        start_time = time.time()

        # 实时批处理
        result = await batch_processor.real_time_batch_processing(
            data_stream=data_generator(),
            table_name="market_data",
            batch_size=100,
            max_wait_time=0.1,  # 100ms最大等待
        )

        end_time = time.time()
        total_time = end_time - start_time

        assert result.success is True
        assert result.processed_rows == 1000
        # 实时处理不应显著增加延迟
        assert total_time < 2.0


class TestBatchConcurrency:
    """批处理并发测试"""

    @pytest.fixture
    async def batch_processor(self):
        with patch("clickhouse_connect.get_client"):
            processor = BatchProcessor()
            processor.client = AsyncMock()
            processor.max_concurrent_batches = 5  # 限制并发数
            return processor

    @pytest.mark.asyncio
    async def test_concurrent_batch_limits(self, batch_processor):
        """测试并发批次限制"""

        # 创建10个并发任务（超过限制）
        async def batch_task(task_id: int):
            data = [
                MarketDataModel(
                    id=f"concurrent_{task_id}_{i}",
                    symbol=f"00000{task_id}.SZ",
                    open_price=Decimal("10.00"),
                    high_price=Decimal("11.00"),
                    low_price=Decimal("9.50"),
                    close_price=Decimal("10.50"),
                    volume=1000000,
                    amount=Decimal("10500000.00"),
                    trade_date=datetime.now(),
                    data_type="1min",
                )
                for i in range(1000)
            ]

            return await batch_processor.batch_insert(
                table_name="market_data", data=data
            )

        # 启动10个并发任务
        tasks = [batch_task(i) for i in range(10)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 验证并发控制生效
        successful_results = [r for r in results if hasattr(r, "success") and r.success]
        assert len(successful_results) >= 5  # 至少有5个成功（并发限制内）

    @pytest.mark.asyncio
    async def test_deadlock_prevention(self, batch_processor):
        """测试死锁预防"""

        # 模拟可能导致死锁的操作序列
        async def operation_a():
            return await batch_processor.batch_update(
                table_name="table_a",
                update_data=[{"id": "1", "value": "new_value"}],
                key_fields=["id"],
            )

        async def operation_b():
            return await batch_processor.batch_update(
                table_name="table_b",
                update_data=[{"id": "1", "value": "new_value"}],
                key_fields=["id"],
            )

        # 并发执行可能冲突的操作
        start_time = time.time()
        results = await asyncio.gather(
            operation_a(), operation_b(), return_exceptions=True
        )
        end_time = time.time()

        # 不应该出现死锁（超时）
        assert end_time - start_time < 10.0  # 10秒超时防护
        assert len(results) == 2


class TestBatchDataIntegrity:
    """批处理数据完整性测试"""

    @pytest.fixture
    async def batch_processor(self):
        with patch("clickhouse_connect.get_client"):
            processor = BatchProcessor()
            processor.client = AsyncMock()
            return processor

    @pytest.mark.asyncio
    async def test_data_consistency_check(self, batch_processor):
        """测试数据一致性检查"""
        # 插入数据
        insert_data = [
            MarketDataModel(
                id=f"consistency_{i}",
                symbol="000001.SZ",
                open_price=Decimal("10.00"),
                high_price=Decimal("11.00"),
                low_price=Decimal("9.50"),
                close_price=Decimal("10.50"),
                volume=1000000,
                amount=Decimal("10500000.00"),
                trade_date=datetime(2025, 8, 28, 9, 30 + i),
                data_type="1min",
            )
            for i in range(1000)
        ]

        # 模拟插入成功
        batch_processor.client.insert.return_value = None

        # 模拟验证查询
        batch_processor.client.query.return_value = [
            {"count": 1000, "symbol": "000001.SZ"}
        ]

        result = await batch_processor.batch_insert_with_verification(
            table_name="market_data", data=insert_data, verify_count=True
        )

        assert result.success is True
        assert result.verification_passed is True
        assert result.processed_rows == 1000

    @pytest.mark.asyncio
    async def test_foreign_key_constraint_handling(self, batch_processor):
        """测试外键约束处理"""
        # 模拟违反外键约束的数据
        invalid_trade_data = [
            TradeDataModel(
                id="fk_test",
                trade_id="T001",
                symbol="INVALID.XX",  # 不存在的股票代码
                side="buy",
                price=Decimal("10.00"),
                quantity=1000,
                amount=Decimal("10000.00"),
                trade_time=datetime.now(),
            )
        ]

        # 模拟外键约束违反
        batch_processor.client.insert.side_effect = Exception(
            "Foreign key constraint violation"
        )

        result = await batch_processor.batch_insert(
            table_name="trade_data", data=invalid_trade_data, validate_foreign_keys=True
        )

        assert result.success is False
        assert "foreign key" in result.error_message.lower()


class TestBatchPerformanceBenchmarks:
    """批处理性能基准测试"""

    @pytest.fixture
    async def batch_processor(self):
        with patch("clickhouse_connect.get_client"):
            processor = BatchProcessor()
            processor.client = AsyncMock()
            return processor

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_million_row_insert_benchmark(self, batch_processor):
        """测试百万行插入基准测试"""
        # 生成100万条测试数据
        million_records = [
            MarketDataModel(
                id=f"benchmark_{i}",
                symbol=f"00000{i % 100:02d}.SZ",
                open_price=Decimal(f"{10.0 + (i % 1000) * 0.01:.3f}"),
                high_price=Decimal(f"{11.0 + (i % 1000) * 0.01:.3f}"),
                low_price=Decimal(f"{9.5 + (i % 1000) * 0.01:.3f}"),
                close_price=Decimal(f"{10.5 + (i % 1000) * 0.01:.3f}"),
                volume=1000000 + i,
                amount=Decimal(f"{10500000.00 + i:.2f}"),
                trade_date=datetime(2025, 8, 28) + timedelta(seconds=i),
                data_type="tick",
            )
            for i in range(1_000_000)
        ]

        start_time = time.time()

        result = await batch_processor.batch_insert(
            table_name="market_data",
            data=million_records,
            batch_size=50000,
            optimize_for_performance=True,
        )

        end_time = time.time()
        execution_time = end_time - start_time

        # 核心性能要求: >1M rows/sec
        rows_per_second = 1_000_000 / execution_time

        assert result.success is True
        assert (
            rows_per_second >= 1_000_000
        ), f"性能基准未达标: {rows_per_second:.0f} rows/sec < 1M rows/sec"

        # 记录性能基准
        print(f"\n性能基准测试结果:")
        print(f"- 处理记录数: 1,000,000")
        print(f"- 执行时间: {execution_time:.2f}秒")
        print(f"- 处理速度: {rows_per_second:.0f} rows/sec")
        print(f"- 内存使用: {result.memory_usage_mb:.1f} MB")

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_complex_analytics_benchmark(self, batch_processor):
        """测试复杂分析计算基准"""
        # 50只股票 × 252个交易日 = 12.6万数据点
        symbols = [f"00000{i:02d}.SZ" for i in range(1, 51)]
        trading_days = 252

        start_time = time.time()

        # 并行计算多种分析指标
        tasks = [
            batch_processor.batch_calculate_technical_indicators(
                symbols, date(2025, 8, 28)
            ),
            batch_processor.batch_calculate_correlation_matrix(symbols, trading_days),
            batch_processor.batch_calculate_risk_metrics(symbols, date(2025, 8, 28)),
            batch_processor.batch_calculate_volume_analytics(
                symbols, date(2025, 8, 28)
            ),
        ]

        results = await asyncio.gather(*tasks)

        end_time = time.time()
        execution_time = end_time - start_time

        # 复合分析性能要求: < 10秒完成所有计算
        assert execution_time < 10.0
        assert all(result.success for result in results)


class TestBatchConfigurationOptimization:
    """批处理配置优化测试"""

    @pytest.fixture
    async def batch_processor(self):
        with patch("clickhouse_connect.get_client"):
            processor = BatchProcessor()
            processor.client = AsyncMock()
            return processor

    @pytest.mark.asyncio
    async def test_adaptive_batch_sizing(self, batch_processor):
        """测试自适应批次大小"""
        # 测试不同数据量下的最优批次大小
        data_sizes = [1000, 10000, 100000, 500000]
        optimal_sizes = {}

        for data_size in data_sizes:
            test_data = [
                MarketDataModel(
                    id=f"adaptive_{i}",
                    symbol="000001.SZ",
                    open_price=Decimal("10.00"),
                    high_price=Decimal("11.00"),
                    low_price=Decimal("9.50"),
                    close_price=Decimal("10.50"),
                    volume=1000000,
                    amount=Decimal("10500000.00"),
                    trade_date=datetime.now(),
                    data_type="1min",
                )
                for i in range(data_size)
            ]

            optimal_batch_size = await batch_processor.find_optimal_batch_size(
                data=test_data, table_name="market_data"
            )

            optimal_sizes[data_size] = optimal_batch_size

            # 验证最优大小合理性
            assert 100 <= optimal_batch_size <= data_size

        # 验证自适应逻辑：更大数据量应该用更大批次
        assert optimal_sizes[500000] >= optimal_sizes[1000]

    @pytest.mark.asyncio
    async def test_resource_based_optimization(self, batch_processor):
        """测试基于资源的优化"""
        # 模拟不同系统负载下的批处理
        system_loads = [
            {"cpu_usage": 20, "memory_usage": 30, "expected_batch_size": 20000},
            {"cpu_usage": 70, "memory_usage": 60, "expected_batch_size": 10000},
            {"cpu_usage": 90, "memory_usage": 85, "expected_batch_size": 5000},
        ]

        for load_scenario in system_loads:
            with patch("psutil.cpu_percent", return_value=load_scenario["cpu_usage"]):
                with patch("psutil.virtual_memory") as mock_memory:
                    mock_memory.return_value.percent = load_scenario["memory_usage"]

                    batch_size = await batch_processor.calculate_optimal_batch_size(
                        base_batch_size=15000
                    )

                    # 高负载时应该减小批次
                    expected_size = load_scenario["expected_batch_size"]
                    assert (
                        abs(batch_size - expected_size) / expected_size < 0.3
                    )  # 30%误差范围


class TestBatchIntegration:
    """批处理集成测试"""

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_end_to_end_batch_pipeline(self):
        """端到端批处理流水线集成测试"""
        # 跳过集成测试（需要真实数据库）
        pytest.skip("Integration test requires real ClickHouse connection")

        # 集成测试流程:
        # 1. 连接真实ClickHouse
        # 2. 批量插入真实数据
        # 3. 验证数据完整性
        # 4. 性能基准验证
        # 5. 清理测试数据

        processor = BatchProcessor()

        try:
            # 健康检查
            health_status = await processor.health_check()
            assert health_status.is_healthy

            # 创建测试表
            await processor.create_test_table("batch_integration_test")

            # 批量插入测试
            test_data = [
                MarketDataModel(
                    id=f"integration_{i}",
                    symbol="000001.SZ",
                    open_price=Decimal("10.00"),
                    high_price=Decimal("11.00"),
                    low_price=Decimal("9.50"),
                    close_price=Decimal("10.50"),
                    volume=1000000,
                    amount=Decimal("10500000.00"),
                    trade_date=datetime.now(),
                    data_type="1min",
                )
                for i in range(10000)
            ]

            result = await processor.batch_insert(
                table_name="batch_integration_test", data=test_data
            )

            assert result.success is True

        finally:
            # 清理测试数据
            await processor.drop_test_table("batch_integration_test")


class TestBatchMonitoring:
    """批处理监控测试"""

    @pytest.fixture
    async def batch_processor(self):
        with patch("clickhouse_connect.get_client"):
            processor = BatchProcessor()
            processor.client = AsyncMock()
            return processor

    @pytest.mark.asyncio
    async def test_batch_progress_monitoring(self, batch_processor):
        """测试批处理进度监控"""
        test_data = [
            MarketDataModel(
                id=f"monitor_{i}",
                symbol="000001.SZ",
                open_price=Decimal("10.00"),
                high_price=Decimal("11.00"),
                low_price=Decimal("9.50"),
                close_price=Decimal("10.50"),
                volume=1000000,
                amount=Decimal("10500000.00"),
                trade_date=datetime.now(),
                data_type="1min",
            )
            for i in range(10000)
        ]

        # 启用进度监控
        progress_callback = Mock()

        result = await batch_processor.batch_insert(
            table_name="market_data",
            data=test_data,
            batch_size=1000,
            progress_callback=progress_callback,
        )

        # 验证进度回调被调用
        assert progress_callback.call_count >= 10  # 至少10次进度更新
        assert result.success is True

    @pytest.mark.asyncio
    async def test_performance_metrics_collection(self, batch_processor):
        """测试性能指标收集"""
        test_data = [
            MarketDataModel(
                id=f"metrics_{i}",
                symbol="000001.SZ",
                open_price=Decimal("10.00"),
                high_price=Decimal("11.00"),
                low_price=Decimal("9.50"),
                close_price=Decimal("10.50"),
                volume=1000000,
                amount=Decimal("10500000.00"),
                trade_date=datetime.now(),
                data_type="1min",
            )
            for i in range(5000)
        ]

        result = await batch_processor.batch_insert(
            table_name="market_data", data=test_data, collect_metrics=True
        )

        # 验证性能指标收集
        assert hasattr(result, "performance_metrics")
        metrics = result.performance_metrics

        assert "execution_time" in metrics
        assert "rows_per_second" in metrics
        assert "memory_usage_mb" in metrics
        assert "cpu_usage_percent" in metrics

        # 验证指标合理性
        assert metrics["rows_per_second"] > 0
        assert metrics["execution_time"] > 0
        assert 0 <= metrics["cpu_usage_percent"] <= 100


# 边界条件和异常测试
class TestBatchBoundaryConditions:
    """批处理边界条件测试"""

    @pytest.fixture
    async def batch_processor(self):
        with patch("clickhouse_connect.get_client"):
            processor = BatchProcessor()
            processor.client = AsyncMock()
            return processor

    @pytest.mark.asyncio
    async def test_empty_data_handling(self, batch_processor):
        """测试空数据处理"""
        empty_data = []

        result = await batch_processor.batch_insert(
            table_name="market_data", data=empty_data
        )

        assert result.success is True
        assert result.processed_rows == 0
        assert "empty data" in result.message.lower()

    @pytest.mark.asyncio
    async def test_single_record_batch(self, batch_processor):
        """测试单条记录批处理"""
        single_record = [
            MarketDataModel(
                id="single",
                symbol="000001.SZ",
                open_price=Decimal("10.00"),
                high_price=Decimal("11.00"),
                low_price=Decimal("9.50"),
                close_price=Decimal("10.50"),
                volume=1000000,
                amount=Decimal("10500000.00"),
                trade_date=datetime.now(),
                data_type="1min",
            )
        ]

        result = await batch_processor.batch_insert(
            table_name="market_data", data=single_record
        )

        assert result.success is True
        assert result.processed_rows == 1

    @pytest.mark.asyncio
    async def test_extremely_large_batch_handling(self, batch_processor):
        """测试超大批次处理"""
        # 模拟内存不足的超大批次
        with patch.object(
            batch_processor, "_check_memory_availability", return_value=False
        ):
            large_data = [Mock() for _ in range(10_000_000)]  # 1000万条记录

            result = await batch_processor.batch_insert(
                table_name="market_data", data=large_data, auto_split_large_batches=True
            )

            # 应该自动分割批次处理
            assert result.success is True or result.auto_split_applied is True


if __name__ == "__main__":
    # 运行性能测试
    pytest.main(
        [
            __file__,
            "-v",
            "--tb=short",
            "-m",
            "not benchmark",  # 默认跳过耗时的基准测试
            "--durations=10",  # 显示最慢的10个测试
        ]
    )
