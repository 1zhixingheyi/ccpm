#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-04
Purpose: 生命周期管理测试套件
Dependencies: pytest, pytest-asyncio
Status: Active

Description:
    生命周期管理和数据压缩功能的完整测试套件，
    验证自动化归档和存储优化功能。
"""

import asyncio
import time
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

import pytest

from L_STORAGE.cold_storage.models.archive_schemas import (
    CompressionStats,
    CompressionType,
)
from L_STORAGE.cold_storage.services.lifecycle_manager import LifecycleManager
from L_STORAGE.cold_storage.utils.compression import (
    auto_select_compression,
    benchmark_compression_algorithms,
    compress_data,
    decompress_data,
    estimate_compression_benefit,
    get_optimal_compression,
)
from L_STORAGE.cold_storage.utils.minio_utils import (
    calculate_object_checksum,
    generate_presigned_url,
    health_check_minio,
    minio_bucket_exists,
    minio_object_exists,
    optimize_multipart_config,
    validate_bucket_name,
)


class TestCompressionUtils:
    """压缩工具测试类"""

    def test_compress_decompress_gzip(self):
        """测试GZIP压缩解压"""
        original_data = b"Hello World! " * 1000  # 可压缩数据

        # 压缩
        compressed = compress_data(original_data, CompressionType.GZIP)
        assert len(compressed) < len(original_data)

        # 解压
        decompressed = decompress_data(compressed, CompressionType.GZIP)
        assert decompressed == original_data

    def test_compress_none_type(self):
        """测试无压缩类型"""
        original_data = b"test data"

        compressed = compress_data(original_data, CompressionType.NONE)
        assert compressed == original_data

        decompressed = decompress_data(compressed, CompressionType.NONE)
        assert decompressed == original_data

    def test_compress_empty_data(self):
        """测试压缩空数据"""
        empty_data = b""

        compressed = compress_data(empty_data, CompressionType.GZIP)
        assert compressed == empty_data

        decompressed = decompress_data(compressed, CompressionType.GZIP)
        assert decompressed == empty_data

    @pytest.mark.asyncio
    async def test_get_optimal_compression_small_file(self):
        """测试小文件压缩算法选择"""
        small_data = b"small"  # < 1KB

        result = await get_optimal_compression(small_data)
        assert result == CompressionType.NONE

    @pytest.mark.asyncio
    async def test_get_optimal_compression_json_data(self):
        """测试JSON数据压缩算法选择"""
        json_data = b'{"key": "value", "number": 123}' * 1000  # 重复JSON，低熵

        result = await get_optimal_compression(json_data, priority="ratio")
        # 应该选择高压缩率算法
        assert result in [
            CompressionType.BROTLI,
            CompressionType.ZSTD,
            CompressionType.GZIP,
        ]

    @pytest.mark.asyncio
    async def test_auto_select_compression_by_file_type(self):
        """测试根据文件类型自动选择压缩"""
        # JSON文件
        compression_type, level = await auto_select_compression(
            data_size_bytes=10000, data_type="json", performance_priority="balanced"
        )
        assert compression_type != CompressionType.NONE
        assert level > 0

        # 图片文件 (不应压缩)
        compression_type, level = await auto_select_compression(
            data_size_bytes=10000, data_type="image", performance_priority="balanced"
        )
        assert compression_type == CompressionType.NONE
        assert level == 0

    @pytest.mark.asyncio
    async def test_benchmark_compression_algorithms(self):
        """测试压缩算法性能基准"""
        # 创建测试数据
        test_data = b'{"symbol": "000001.SZ", "price": 10.50, "volume": 1000}' * 500

        # 测试可用的算法
        available_algorithms = [CompressionType.GZIP]  # GZIP总是可用的

        results = await benchmark_compression_algorithms(
            test_data, available_algorithms
        )

        assert len(results) >= 1
        assert CompressionType.GZIP in results

        gzip_stats = results[CompressionType.GZIP]
        assert isinstance(gzip_stats, CompressionStats)
        assert gzip_stats.original_size == len(test_data)
        assert gzip_stats.compressed_size < gzip_stats.original_size
        assert gzip_stats.compression_time_ms > 0
        assert gzip_stats.decompression_time_ms > 0

    @pytest.mark.asyncio
    async def test_estimate_compression_benefit(self):
        """测试压缩收益估算"""
        # 测试JSON文件
        result = await estimate_compression_benefit(1024 * 1024, "json")  # 1MB JSON

        assert result["original_size_bytes"] == 1024 * 1024
        assert result["estimated_compressed_size_bytes"] < result["original_size_bytes"]
        assert result["estimated_space_saved_percentage"] > 0
        assert result["compression_worthwhile"] is True
        assert result["data_type"] == "json"

        # 测试已压缩文件
        result = await estimate_compression_benefit(1024 * 1024, "image")  # 1MB图片

        assert result["compression_worthwhile"] is False  # 图片不值得压缩


class TestMinIOUtils:
    """MinIO工具函数测试类"""

    @pytest.mark.asyncio
    async def test_validate_bucket_name(self):
        """测试存储桶名称验证"""
        # 有效名称
        assert await validate_bucket_name("valid-bucket-name") is True
        assert await validate_bucket_name("bucket123") is True
        assert await validate_bucket_name("my.bucket") is True

        # 无效名称
        assert await validate_bucket_name("") is False
        assert await validate_bucket_name("InvalidBucket") is False  # 大写字母
        assert await validate_bucket_name(".start-with-dot") is False
        assert await validate_bucket_name("end-with-dot.") is False
        assert await validate_bucket_name("192.168.1.1") is False  # IP地址格式
        assert await validate_bucket_name("a" * 70) is False  # 太长

    @pytest.mark.asyncio
    async def test_calculate_object_checksum(self):
        """测试对象校验和计算"""
        test_data = b"test checksum data"

        # MD5校验和
        md5_hash = await calculate_object_checksum(test_data, "md5")
        assert len(md5_hash) == 32
        assert isinstance(md5_hash, str)

        # SHA256校验和
        sha256_hash = await calculate_object_checksum(test_data, "sha256")
        assert len(sha256_hash) == 64
        assert isinstance(sha256_hash, str)

        # 相同数据应产生相同哈希
        md5_hash2 = await calculate_object_checksum(test_data, "md5")
        assert md5_hash == md5_hash2

    @pytest.mark.asyncio
    async def test_optimize_multipart_config(self):
        """测试分片上传配置优化"""
        # 小文件 (< 100MB)
        config = await optimize_multipart_config(50 * 1024 * 1024)  # 50MB
        assert config["use_multipart"] is False

        # 中等文件 (100MB - 1GB)
        config = await optimize_multipart_config(500 * 1024 * 1024)  # 500MB
        assert config["use_multipart"] is True
        assert config["part_size_mb"] == 64

        # 大文件 (> 1GB)
        config = await optimize_multipart_config(2 * 1024 * 1024 * 1024)  # 2GB
        assert config["use_multipart"] is True
        assert config["part_size_mb"] == 128

    @pytest.mark.asyncio
    async def test_minio_bucket_exists(self):
        """测试异步存储桶存在检查"""
        mock_client = Mock()
        mock_client.bucket_exists.return_value = True

        result = await minio_bucket_exists(mock_client, "test-bucket")
        assert result is True

        mock_client.bucket_exists.assert_called_once_with("test-bucket")

    @pytest.mark.asyncio
    async def test_minio_object_exists(self):
        """测试异步对象存在检查"""
        mock_client = Mock()
        mock_stat = Mock()
        mock_client.stat_object.return_value = mock_stat

        result = await minio_object_exists(mock_client, "test-bucket", "test.json")
        assert result is True

        mock_client.stat_object.assert_called_once_with("test-bucket", "test.json")

    @pytest.mark.asyncio
    async def test_generate_presigned_url_get(self):
        """测试生成GET预签名URL"""
        mock_client = Mock()
        expected_url = "http://localhost:9001/bucket/object?presigned=true"
        mock_client.presigned_get_object.return_value = expected_url

        result = await generate_presigned_url(
            mock_client, "bucket", "object", "GET", 3600
        )

        assert result == expected_url

    @pytest.mark.asyncio
    async def test_generate_presigned_url_put(self):
        """测试生成PUT预签名URL"""
        mock_client = Mock()
        expected_url = "http://localhost:9001/bucket/object?presigned=true&upload"
        mock_client.presigned_put_object.return_value = expected_url

        result = await generate_presigned_url(
            mock_client, "bucket", "object", "PUT", 1800
        )

        assert result == expected_url

    @pytest.mark.asyncio
    async def test_health_check_minio(self):
        """测试MinIO健康检查"""
        mock_client = Mock()
        mock_client.list_buckets.return_value = [Mock(), Mock()]  # 2个存储桶

        result = await health_check_minio(mock_client, timeout_seconds=5.0)

        assert result["status"] == "healthy"
        assert result["bucket_count"] == 2
        assert "response_time_ms" in result
        assert result["response_time_ms"] > 0


@pytest.mark.integration
class TestLifecycleIntegration:
    """生命周期集成测试类"""

    @pytest.mark.asyncio
    async def test_lifecycle_scheduler_execution(self):
        """测试生命周期调度器执行"""
        mock_minio_service = Mock()
        mock_minio_service.list_objects = AsyncMock()
        mock_minio_service.delete_object = AsyncMock()

        lifecycle_manager = LifecycleManager(mock_minio_service)

        # 添加测试规则
        rule = LifecycleRule(
            rule_id="integration_test_rule",
            rule_name="集成测试规则",
            prefix="test/",
            expiration={"Days": 1},  # 1天后过期
        )

        await lifecycle_manager.add_lifecycle_rule("integration-bucket", rule)

        # Mock旧对象
        old_objects = [
            ObjectInfo(
                bucket_name="integration-bucket",
                object_name="test/old_file.json",
                size=1000,
                etag="test-etag",
                last_modified=datetime.now() - timedelta(days=2),  # 2天前的文件
                content_type="application/json",
            )
        ]

        mock_minio_service.list_objects.return_value = old_objects
        mock_minio_service.delete_object.return_value = Mock(success=True)

        # 执行生命周期
        result = await lifecycle_manager.execute_lifecycle_for_bucket(
            "integration-bucket"
        )

        assert result["bucket_name"] == "integration-bucket"
        assert result["rules_executed"] == 1
        assert result["objects_expired"] == 1
        assert len(result["errors"]) == 0

    @pytest.mark.asyncio
    async def test_lifecycle_multiple_rules_same_bucket(self):
        """测试同一存储桶的多个生命周期规则"""
        mock_minio_service = Mock()
        mock_minio_service.list_objects = AsyncMock()
        mock_minio_service.delete_object = AsyncMock()

        lifecycle_manager = LifecycleManager(mock_minio_service)

        # 添加多个规则
        rules = [
            LifecycleRule(
                rule_id="rule_logs",
                rule_name="日志文件规则",
                prefix="logs/",
                expiration={"Days": 7},
            ),
            LifecycleRule(
                rule_id="rule_temp",
                rule_name="临时文件规则",
                prefix="temp/",
                expiration={"Days": 1},
            ),
        ]

        for rule in rules:
            await lifecycle_manager.add_lifecycle_rule("multi-rule-bucket", rule)

        # 验证规则数量
        bucket_rules = await lifecycle_manager.get_bucket_rules("multi-rule-bucket")
        assert len(bucket_rules) == 2

        # Mock混合对象
        mixed_objects = [
            ObjectInfo(
                bucket_name="multi-rule-bucket",
                object_name="logs/old_log.txt",
                size=5000,
                etag="log-etag",
                last_modified=datetime.now() - timedelta(days=10),  # 应该被日志规则处理
                content_type="text/plain",
            ),
            ObjectInfo(
                bucket_name="multi-rule-bucket",
                object_name="temp/temp_file.dat",
                size=2000,
                etag="temp-etag",
                last_modified=datetime.now() - timedelta(days=3),  # 应该被临时规则处理
                content_type="application/octet-stream",
            ),
            ObjectInfo(
                bucket_name="multi-rule-bucket",
                object_name="data/keep_file.json",
                size=3000,
                etag="keep-etag",
                last_modified=datetime.now() - timedelta(days=5),  # 不匹配任何前缀
                content_type="application/json",
            ),
        ]

        mock_minio_service.list_objects.return_value = mixed_objects
        mock_minio_service.delete_object.return_value = Mock(success=True)

        # 执行生命周期
        result = await lifecycle_manager.execute_lifecycle_for_bucket(
            "multi-rule-bucket"
        )

        assert result["rules_executed"] == 2
        # 应该删除2个对象 (logs/和temp/前缀的文件)
        assert result["objects_expired"] == 2


@pytest.mark.performance
class TestCompressionPerformance:
    """压缩性能测试类"""

    def test_compression_speed_benchmark(self):
        """测试压缩速度基准"""
        # 创建1MB测试数据
        test_data = b'{"symbol": "000001.SZ", "data": [1,2,3,4,5]}' * 10000

        # 测试GZIP压缩速度
        start_time = time.time()
        compressed = compress_data(test_data, CompressionType.GZIP, level=6)
        compression_time = time.time() - start_time

        # 压缩1MB数据应该在1秒内完成
        assert compression_time < 1.0, f"GZIP压缩速度过慢: {compression_time:.3f}秒"

        # 压缩率应该合理 (JSON数据应该有50%+压缩率)
        compression_ratio = len(compressed) / len(test_data)
        assert compression_ratio < 0.5, f"GZIP压缩率不佳: {compression_ratio:.3f}"

    def test_decompression_speed_benchmark(self):
        """测试解压速度基准"""
        # 创建测试数据并压缩
        test_data = b'{"test": "performance"}' * 5000
        compressed = compress_data(test_data, CompressionType.GZIP)

        # 测试解压速度
        start_time = time.time()
        decompressed = decompress_data(compressed, CompressionType.GZIP)
        decompression_time = time.time() - start_time

        # 解压应该比压缩更快
        assert decompression_time < 0.5, f"GZIP解压速度过慢: {decompression_time:.3f}秒"

        # 验证数据完整性
        assert decompressed == test_data

    @pytest.mark.asyncio
    async def test_concurrent_compression(self):
        """测试并发压缩性能"""
        from L_STORAGE.cold_storage.utils.compression import batch_compress_objects

        # 创建多个测试对象
        objects_data = []
        for i in range(10):
            data = f'{{"id": {i}, "data": "test compression"}}' * 100
            objects_data.append((data.encode(), f"object_{i}.json"))

        # 并发压缩
        start_time = time.time()
        results = await batch_compress_objects(
            objects_data, compression_type=CompressionType.GZIP, max_concurrent=5
        )
        execution_time = time.time() - start_time

        assert len(results) == 10
        assert execution_time < 2.0, f"并发压缩耗时过长: {execution_time:.2f}秒"

        # 验证所有压缩都成功
        for compressed_data, stats in results:
            assert isinstance(compressed_data, bytes)
            assert isinstance(stats, CompressionStats)
            assert stats.compression_ratio < 1.0


@pytest.mark.stress
class TestStressTests:
    """压力测试类"""

    @pytest.mark.asyncio
    async def test_large_number_of_lifecycle_rules(self):
        """测试大量生命周期规则"""
        mock_minio_service = Mock()
        mock_minio_service.list_objects = AsyncMock(return_value=[])

        lifecycle_manager = LifecycleManager(mock_minio_service)

        # 创建100个生命周期规则
        for i in range(100):
            rule = LifecycleRule(
                rule_id=f"stress_rule_{i:03d}",
                rule_name=f"压力测试规则{i}",
                prefix=f"data_{i}/",
                expiration={"Days": 30 + i},
            )

            result = await lifecycle_manager.add_lifecycle_rule(
                f"stress_bucket_{i % 10}", rule
            )
            assert result is True

        # 验证规则数量
        stats = await lifecycle_manager.get_execution_statistics()
        assert stats["active_rules_count"] == 100
        assert stats["buckets_with_rules"] == 10  # 10个不同的存储桶

    @pytest.mark.asyncio
    async def test_memory_usage_large_compression(self):
        """测试大文件压缩的内存使用"""
        import os

        import psutil

        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss

        # 创建50MB测试数据
        large_data = b"x" * (50 * 1024 * 1024)

        # 执行压缩
        compressed = compress_data(large_data, CompressionType.GZIP)

        final_memory = process.memory_info().rss
        memory_increase = (final_memory - initial_memory) / 1024 / 1024  # MB

        # 内存增长不应超过100MB
        assert memory_increase < 100, f"压缩内存使用过多: {memory_increase:.2f}MB"

        # 清理内存
        del large_data
        del compressed


if __name__ == "__main__":
    pytest.main(
        [
            __file__,
            "-v",
            "--tb=short",
            "--asyncio-mode=auto",
            "--cov=../services",
            "--cov=../utils",
            "--cov-report=term-missing",
        ]
    )
