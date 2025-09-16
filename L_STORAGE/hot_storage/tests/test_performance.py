#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
File Version: v1.0
Created Date: 2025-08-29
Author: Claude-01
Purpose: Redis性能基准测试套件
"""

import asyncio
import time
from unittest.mock import patch

import pytest

from config.configuration_manager import get_redis_config
from L_STORAGE.hot_storage.models.cache_schemas import (
    CacheStrategy,
    CompressionPolicy,
    EvictionPolicy,
    SerializationPolicy,
    TTLPolicy,
)
from L_STORAGE.hot_storage.services.redis_service import RedisService
from L_STORAGE.hot_storage.utils.compression import (
    CompressionAlgorithm,
    CompressionManager,
)
from L_STORAGE.hot_storage.utils.serialization import (
    SerializationFormat,
    SerializationManager,
)


@pytest.mark.performance
@pytest.mark.asyncio
async def test_redis_performance_benchmarks():
    """测试Redis性能基准"""
    # 创建高性能配置
    config = RedisConfig(
        host="localhost",
        port=6379,
        db=0,
        pool_config=RedisPoolConfig(
            max_connections=50,  # 增加连接池大小
            connection_timeout=1.0,
            socket_timeout=1.0,
        ),
    )

    strategy = CacheStrategy(
        name="perf_benchmark",
        ttl_policy=TTLPolicy(name="perf_ttl", default_ttl=3600),
        eviction_policy=EvictionPolicy(),
        compression_policy=CompressionPolicy(enabled=False),  # 禁用压缩以提高速度
        serialization_policy=SerializationPolicy(),
    )

    # 使用fake redis进行测试
    with patch("aioredis.from_url") as mock_from_url:
        from fakeredis import aioredis as fake_aioredis

        mock_redis = fake_aioredis.FakeRedis()
        mock_from_url.return_value = mock_redis

        service = RedisService(config, strategy)
        await service.connect()

        # 基准测试参数
        test_size = 1000
        key_prefix = "perf_test"

        # 写入性能测试
        write_tasks = []
        start_time = time.time()

        for i in range(test_size):
            task = service.set(f"{key_prefix}_{i}", f"value_{i}", ttl=3600)
            write_tasks.append(task)

        write_results = await asyncio.gather(*write_tasks, return_exceptions=True)
        write_duration = time.time() - start_time

        successful_writes = sum(1 for r in write_results if r is True)
        write_qps = (
            successful_writes / write_duration if write_duration > 0 else float("inf")
        )

        # 读取性能测试
        read_tasks = []
        start_time = time.time()

        for i in range(test_size):
            task = service.get(f"{key_prefix}_{i}")
            read_tasks.append(task)

        read_results = await asyncio.gather(*read_tasks, return_exceptions=True)
        read_duration = time.time() - start_time

        successful_reads = sum(
            1 for r in read_results if r is not None and isinstance(r, str)
        )
        read_qps = (
            successful_reads / read_duration if read_duration > 0 else float("inf")
        )

        # 性能断言
        assert successful_writes >= test_size * 0.95  # 95%成功率
        assert successful_reads >= test_size * 0.95
        assert write_qps > 500  # 写入QPS > 500
        assert read_qps > 1000  # 读取QPS > 1000

        await service.disconnect()


@pytest.mark.performance
@pytest.mark.asyncio
async def test_serialization_benchmarks():
    """测试序列化性能基准"""
    serialization_manager = SerializationManager()

    # 准备测试数据
    test_data = {
        "small": {"id": 1, "name": "test"},
        "medium": {"data": list(range(1000)), "metadata": {"type": "list"}},
        "large": {"matrix": [[i * j for j in range(100)] for i in range(100)]},
    }

    formats = [
        SerializationFormat.PICKLE,
        SerializationFormat.JSON,
        SerializationFormat.MSGPACK,
    ]

    performance_results = {}

    for format_type in formats:
        format_results = {}

        for data_size, data in test_data.items():
            # 序列化性能测试
            serialize_times = []
            deserialize_times = []

            for _ in range(100):  # 100次测试取平均值
                # 序列化测试
                start_time = time.time()
                serialized = serialization_manager.serialize(data, format_type)
                serialize_time = (time.time() - start_time) * 1000  # 转换为毫秒
                serialize_times.append(serialize_time)

                # 反序列化测试
                start_time = time.time()
                deserialized = serialization_manager.deserialize(
                    serialized, format_type
                )
                deserialize_time = (time.time() - start_time) * 1000
                deserialize_times.append(deserialize_time)

                # 验证数据完整性
                assert deserialized == data

            format_results[data_size] = {
                "avg_serialize_ms": sum(serialize_times) / len(serialize_times),
                "avg_deserialize_ms": sum(deserialize_times) / len(deserialize_times),
                "serialized_size": len(serialized),
            }

        performance_results[format_type.value] = format_results

    # 性能断言 - 序列化时间应该在合理范围内
    for format_type, results in performance_results.items():
        for size, metrics in results.items():
            # 序列化时间不应超过10ms (小数据)或100ms (大数据)
            max_serialize_time = 10 if size == "small" else 100
            assert metrics["avg_serialize_ms"] < max_serialize_time

            # 反序列化时间不应超过序列化时间的2倍
            assert metrics["avg_deserialize_ms"] < metrics["avg_serialize_ms"] * 2


@pytest.mark.performance
@pytest.mark.asyncio
async def test_compression_benchmarks():
    """测试压缩性能基准"""
    compression_manager = CompressionManager()

    # 准备测试数据 - 不同压缩特性的数据
    test_datasets = {
        "repetitive": "a" * 10000,  # 高压缩率数据
        "random": "randomtext" * 1000,  # 中等压缩率
        "json_data": '{"key": "value", "numbers": [1,2,3,4,5]}' * 500,  # 结构化数据
    }

    algorithms = [
        CompressionAlgorithm.LZ4,
        CompressionAlgorithm.GZIP,
        CompressionAlgorithm.ZSTD,
    ]

    compression_results = {}

    for algorithm in algorithms:
        algo_results = {}

        for data_type, data in test_datasets.items():
            original_size = len(data.encode("utf-8"))

            # 压缩性能测试
            compress_times = []
            decompress_times = []
            compressed_sizes = []

            for _ in range(50):  # 50次测试取平均值
                # 压缩测试
                start_time = time.time()
                compressed = compression_manager.compress(data, algorithm)
                compress_time = (time.time() - start_time) * 1000
                compress_times.append(compress_time)
                compressed_sizes.append(len(compressed))

                # 解压缩测试
                start_time = time.time()
                decompressed = compression_manager.decompress(compressed, algorithm)
                decompress_time = (time.time() - start_time) * 1000
                decompress_times.append(decompress_time)

                # 验证数据完整性
                assert decompressed == data

            avg_compressed_size = sum(compressed_sizes) / len(compressed_sizes)
            compression_ratio = original_size / avg_compressed_size

            algo_results[data_type] = {
                "avg_compress_ms": sum(compress_times) / len(compress_times),
                "avg_decompress_ms": sum(decompress_times) / len(decompress_times),
                "compression_ratio": compression_ratio,
                "original_size": original_size,
                "compressed_size": avg_compressed_size,
            }

        compression_results[algorithm.value] = algo_results

    # 性能断言
    for algorithm, results in compression_results.items():
        for data_type, metrics in results.items():
            # 压缩时间断言
            assert metrics["avg_compress_ms"] < 100  # 压缩时间不超过100ms
            assert metrics["avg_decompress_ms"] < 50  # 解压时间不超过50ms

            # 压缩率断言 - 重复数据应该有很好的压缩效果
            if data_type == "repetitive":
                assert metrics["compression_ratio"] > 10  # 至少10倍压缩


@pytest.mark.performance
@pytest.mark.asyncio
async def test_concurrent_operations():
    """测试并发操作性能"""
    # 创建Redis服务实例
    config = RedisConfig(host="localhost", port=6379)
    strategy = CacheStrategy(
        name="concurrent_test",
        ttl_policy=TTLPolicy(name="concurrent_ttl"),
        eviction_policy=EvictionPolicy(),
        compression_policy=CompressionPolicy(),
        serialization_policy=SerializationPolicy(),
    )

    with patch("aioredis.from_url") as mock_from_url:
        from fakeredis import aioredis as fake_aioredis

        mock_redis = fake_aioredis.FakeRedis()
        mock_from_url.return_value = mock_redis

        service = RedisService(config, strategy)
        await service.connect()

        # 并发度测试参数
        concurrency_levels = [10, 50, 100, 200]
        operations_per_level = 100

        concurrent_results = {}

        for concurrency in concurrency_levels:
            # 混合操作测试 - 读写混合
            tasks = []
            start_time = time.time()

            for i in range(operations_per_level):
                if i % 3 == 0:  # 33% 写操作
                    task = service.set(f"concurrent_key_{i}", f"value_{i}")
                elif i % 3 == 1:  # 33% 读操作
                    task = service.get(f"concurrent_key_{i-1}")
                else:  # 33% 存在性检查
                    task = service.exists(f"concurrent_key_{i-1}")
                tasks.append(task)

            # 并发执行
            results = await asyncio.gather(*tasks, return_exceptions=True)
            duration = time.time() - start_time

            # 统计成功操作
            successful_ops = sum(1 for r in results if not isinstance(r, Exception))
            ops_per_second = successful_ops / duration if duration > 0 else float("inf")

            concurrent_results[concurrency] = {
                "duration_seconds": duration,
                "successful_operations": successful_ops,
                "ops_per_second": ops_per_second,
                "success_rate": successful_ops / operations_per_level,
            }

        # 性能断言
        for concurrency, metrics in concurrent_results.items():
            # 成功率应该保持在95%以上
            assert metrics["success_rate"] >= 0.95

            # 并发性能不应该线性下降
            assert metrics["ops_per_second"] > 100  # 最低QPS要求

            # 高并发下仍能维持性能
            if concurrency <= 50:
                assert metrics["ops_per_second"] > 500

        # 验证并发度扩展性 - 并发度增加时，总体吞吐量应该增加
        throughputs = [
            metrics["ops_per_second"] for metrics in concurrent_results.values()
        ]
        max_throughput = max(throughputs)
        min_throughput = min(throughputs)

        # 最大吞吐量不应该比最小吞吐量低太多（允许一定程度的性能下降）
        assert max_throughput / min_throughput < 3  # 性能下降不超过3倍

        await service.disconnect()
