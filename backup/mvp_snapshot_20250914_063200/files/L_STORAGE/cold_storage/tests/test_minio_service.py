#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-04
Purpose: MinIO服务测试套件
Dependencies: pytest, pytest-asyncio, minio
Status: Active

Description:
    MinIO核心服务的完整测试套件，包括单元测试、集成测试、
    性能测试和异常情况测试，确保80%+代码覆盖率。
"""

import asyncio
import json
from datetime import datetime, timedelta
from typing import Any, Dict
from unittest.mock import AsyncMock, Mock, patch

import pytest

from config.configuration_manager import get_minio_config
from L_STORAGE.cold_storage.models.object_models import (
    BucketInfo,
    ObjectInfo,
    ObjectListQuery,
    ObjectOperationResult,
    ObjectUploadResult,
)
from L_STORAGE.cold_storage.services.minio_service import MinIOService


@pytest.fixture
def minio_config():
    """MinIO测试配置"""
    return MinIOConfig(
        endpoint="localhost:9001",
        access_key="test_access_key",
        secret_key="test_secret_key",
        secure=False,
        region="us-east-1",
        max_pool_connections=5
    )


@pytest.fixture
async def minio_service(minio_config):
    """MinIO服务测试实例"""
    service = MinIOService(minio_config)
    
    # Mock MinIO客户端
    with patch('minio.Minio') as mock_minio_class:
        mock_client = Mock()
        mock_minio_class.return_value = mock_client
        
        # Mock基础方法
        mock_client.list_buckets.return_value = []
        mock_client.bucket_exists.return_value = True
        
        service.client = mock_client
        service._connected = True
        
        yield service
        
        await service.disconnect()


class TestMinIOService:
    """MinIO服务测试类"""
    
    @pytest.mark.asyncio
    async def test_connect_success(self, minio_config):
        """测试成功连接"""
        with patch('minio.Minio') as mock_minio_class:
            mock_client = Mock()
            mock_client.list_buckets.return_value = []
            mock_minio_class.return_value = mock_client
            
            service = MinIOService(minio_config)
            result = await service.connect()
            
            assert result is True
            assert service._connected is True
            assert service.client == mock_client
    
    @pytest.mark.asyncio
    async def test_connect_failure(self, minio_config):
        """测试连接失败"""
        with patch('minio.Minio') as mock_minio_class:
            mock_client = Mock()
            mock_client.list_buckets.side_effect = Exception("连接失败")
            mock_minio_class.return_value = mock_client
            
            service = MinIOService(minio_config)
            result = await service.connect()
            
            assert result is False
            assert service._connected is False
    
    @pytest.mark.asyncio
    async def test_health_check_healthy(self, minio_service):
        """测试健康检查 - 健康状态"""
        minio_service.client.list_buckets.return_value = []
        
        result = await minio_service.health_check()
        
        assert result['status'] == 'healthy'
        assert 'response_time_ms' in result
        assert 'bucket_count' in result
        assert result['bucket_count'] == 0
    
    @pytest.mark.asyncio
    async def test_health_check_unhealthy(self, minio_service):
        """测试健康检查 - 不健康状态"""
        minio_service._connected = False
        
        result = await minio_service.health_check()
        
        assert result['status'] == 'unhealthy'
        assert 'MinIO未连接' in result['message']
    
    @pytest.mark.asyncio
    async def test_create_bucket_success(self, minio_service):
        """测试创建存储桶成功"""
        bucket_name = "test-bucket"
        minio_service.client.bucket_exists.return_value = False
        minio_service.client.make_bucket.return_value = None
        
        result = await minio_service.create_bucket(bucket_name)
        
        assert result.success is True
        assert result.bucket_info.name == bucket_name
        assert result.error_message is None
    
    @pytest.mark.asyncio
    async def test_create_bucket_exists(self, minio_service):
        """测试创建已存在的存储桶"""
        bucket_name = "existing-bucket"
        minio_service.client.bucket_exists.return_value = True
        
        result = await minio_service.create_bucket(bucket_name)
        
        assert result.success is False
        assert "已存在" in result.error_message
    
    @pytest.mark.asyncio
    async def test_put_object_success(self, minio_service):
        """测试上传对象成功"""
        bucket_name = "test-bucket"
        object_name = "test-object.json"
        test_data = b'{"test": "data"}'
        
        # Mock返回结果
        mock_result = Mock()
        mock_result.etag = "test-etag"
        mock_result.version_id = "test-version"
        
        minio_service.client.bucket_exists.return_value = True
        minio_service.client.put_object.return_value = mock_result
        
        result = await minio_service.put_object(
            bucket_name=bucket_name,
            object_name=object_name,
            data=test_data,
            content_type="application/json"
        )
        
        assert result.success is True
        assert result.bucket_name == bucket_name
        assert result.object_name == object_name
        assert result.etag == "test-etag"
        assert result.size == len(test_data)
    
    @pytest.mark.asyncio
    async def test_get_object_success(self, minio_service):
        """测试下载对象成功"""
        bucket_name = "test-bucket"
        object_name = "test-object.json"
        expected_data = b'{"test": "data"}'
        
        # Mock HTTP响应
        mock_response = Mock()
        mock_response.read.return_value = expected_data
        mock_response.close = Mock()
        mock_response.release_conn = Mock()
        
        minio_service.client.get_object.return_value = mock_response
        
        result = await minio_service.get_object(bucket_name, object_name)
        
        assert result == expected_data
        mock_response.close.assert_called_once()
        mock_response.release_conn.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_delete_object_success(self, minio_service):
        """测试删除对象成功"""
        bucket_name = "test-bucket"
        object_name = "test-object.json"
        
        minio_service.client.remove_object.return_value = None
        
        result = await minio_service.delete_object(bucket_name, object_name)
        
        assert result.success is True
        assert result.error_message is None
    
    @pytest.mark.asyncio
    async def test_list_objects_with_filters(self, minio_service):
        """测试带过滤条件的对象列表"""
        bucket_name = "test-bucket"
        
        # 创建模拟对象
        mock_objects = []
        base_time = datetime.now()
        
        for i in range(5):
            mock_obj = Mock()
            mock_obj.object_name = f"object_{i}.json"
            mock_obj.size = 1000 + i * 100
            mock_obj.last_modified = base_time - timedelta(days=i)
            mock_obj.etag = f"etag_{i}"
            mock_objects.append(mock_obj)
        
        minio_service.client.list_objects.return_value = mock_objects
        
        # 测试大小过滤
        query = ObjectListQuery(
            bucket_name=bucket_name,
            size_min=1200,
            max_keys=10
        )
        
        result = await minio_service.list_objects(query)
        
        # 应该只返回大小>=1200的对象
        assert len(result) == 3  # object_2, object_3, object_4
        assert all(obj.size >= 1200 for obj in result)
    
    @pytest.mark.asyncio
    async def test_batch_delete_objects(self, minio_service):
        """测试批量删除对象"""
        bucket_name = "test-bucket"
        object_names = ["obj1.json", "obj2.json", "obj3.json"]
        
        minio_service.client.remove_object.return_value = None
        
        results = await minio_service.delete_objects(bucket_name, object_names)
        
        assert len(results) == 3
        assert all(result.success for result in results)
    
    @pytest.mark.asyncio
    async def test_store_interface_json_data(self, minio_service):
        """测试IStorageService接口 - JSON数据存储"""
        test_data = {"symbol": "000001.SZ", "price": 10.50}
        metadata = {
            "bucket_name": "market-data",
            "object_name": "test_market_data.json",
            "content_type": "application/json"
        }
        
        # Mock put_object
        mock_result = Mock()
        mock_result.etag = "test-etag"
        mock_result.version_id = "test-version"
        minio_service.client.bucket_exists.return_value = True
        minio_service.client.put_object.return_value = mock_result
        
        result = await minio_service.store(test_data, metadata)
        
        assert isinstance(result, ObjectUploadResult)
        assert result.success is True
        assert result.bucket_name == "market-data"
        assert result.object_name == "test_market_data.json"
    
    @pytest.mark.asyncio
    async def test_retrieve_interface_query(self, minio_service):
        """测试IStorageService接口 - 数据检索"""
        query_dict = {
            "bucket_name": "test-bucket",
            "prefix": "market/",
            "max_keys": 100
        }
        
        # Mock list_objects
        mock_objects = [
            Mock(
                object_name="market/test1.json",
                size=1000,
                last_modified=datetime.now(),
                etag="etag1"
            )
        ]
        minio_service.client.list_objects.return_value = mock_objects
        
        result = await minio_service.retrieve(query_dict)
        
        assert isinstance(result, list)
        assert len(result) == 1
        assert isinstance(result[0], ObjectInfo)
        assert result[0].object_name == "market/test1.json"
    
    @pytest.mark.asyncio
    async def test_copy_object_success(self, minio_service):
        """测试复制对象成功"""
        source_bucket = "source-bucket"
        source_object = "source.json"
        dest_bucket = "dest-bucket"
        dest_object = "dest.json"
        
        # Mock copy_object
        mock_result = Mock()
        mock_result.etag = "new-etag"
        minio_service.client.copy_object.return_value = mock_result
        
        result = await minio_service.copy_object(
            source_bucket, source_object, dest_bucket, dest_object
        )
        
        assert result.success is True
        assert result.error_message is None
    
    @pytest.mark.asyncio
    async def test_stat_object_success(self, minio_service):
        """测试获取对象信息成功"""
        bucket_name = "test-bucket"
        object_name = "test.json"
        
        # Mock stat_object
        mock_stat = Mock()
        mock_stat.size = 1024
        mock_stat.etag = "test-etag"
        mock_stat.content_type = "application/json"
        mock_stat.last_modified = datetime.now()
        mock_stat.metadata = {"key": "value"}
        
        minio_service.client.stat_object.return_value = mock_stat
        
        result = await minio_service.stat_object(bucket_name, object_name)
        
        assert isinstance(result, ObjectInfo)
        assert result.bucket_name == bucket_name
        assert result.object_name == object_name
        assert result.size == 1024
        assert result.etag == "test-etag"
    
    @pytest.mark.asyncio
    async def test_generate_presigned_url_get(self, minio_service):
        """测试生成GET预签名URL"""
        from L_STORAGE.cold_storage.models.object_models import PresignedUrlRequest
        
        request = PresignedUrlRequest(
            bucket_name="test-bucket",
            object_name="test.json",
            method="GET",
            expires=3600
        )
        
        expected_url = "http://localhost:9001/test-bucket/test.json?presigned=true"
        minio_service.client.presigned_get_object.return_value = expected_url
        
        result = await minio_service.generate_presigned_url(request)
        
        assert result == expected_url
    
    @pytest.mark.asyncio
    async def test_get_object_stream(self, minio_service):
        """测试流式下载对象"""
        bucket_name = "test-bucket"
        object_name = "large-file.dat"
        
        # Mock流式响应
        test_chunks = [b"chunk1", b"chunk2", b"chunk3", b""]
        
        mock_response = Mock()
        mock_response.read.side_effect = test_chunks
        mock_response.close = Mock()
        mock_response.release_conn = Mock()
        
        minio_service.client.get_object.return_value = mock_response
        
        # 收集所有数据块
        chunks = []
        async for chunk in minio_service.get_object_stream(bucket_name, object_name):
            chunks.append(chunk)
        
        assert chunks == [b"chunk1", b"chunk2", b"chunk3"]
        mock_response.close.assert_called_once()
        mock_response.release_conn.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_operation_retry_mechanism(self, minio_service):
        """测试操作重试机制"""
        bucket_name = "test-bucket"
        
        # 模拟前两次失败，第三次成功
        call_count = 0
        def mock_operation(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                raise Exception("临时错误")
            return []
        
        minio_service.client.list_buckets.side_effect = mock_operation
        
        # 应该重试并最终成功
        result = await minio_service._execute_with_retry('list_buckets', minio_service.client.list_buckets)
        
        assert result == []
        assert call_count == 3
    
    @pytest.mark.asyncio 
    async def test_get_service_info(self, minio_service):
        """测试获取服务信息"""
        result = await minio_service.get_service_info()
        
        assert result['service_type'] == 'MinIO'
        assert result['endpoint'] == minio_service.config.endpoint
        assert result['connected'] == minio_service._connected
        assert 'stats' in result
        assert 'config' in result


@pytest.mark.integration
class TestMinIOServiceIntegration:
    """MinIO服务集成测试类"""
    
    @pytest.fixture
    async def real_minio_service(self):
        """真实MinIO服务实例 (需要运行MinIO服务器)"""
        config = MinIOConfig(
            endpoint="localhost:9001",
            access_key="lianghua_minio", 
            secret_key="liuyan860721",
            secure=False
        )
        
        service = MinIOService(config)
        
        # 尝试连接真实服务
        connected = await service.connect()
        if not connected:
            pytest.skip("MinIO服务未运行，跳过集成测试")
        
        yield service
        await service.disconnect()
    
    @pytest.mark.asyncio
    async def test_full_object_lifecycle(self, real_minio_service):
        """测试完整对象生命周期"""
        if real_minio_service is None:
            pytest.skip("需要真实MinIO服务")
        
        bucket_name = "test-integration-bucket"
        object_name = "test-lifecycle.json"
        test_data = b'{"test": "integration test"}'
        
        try:
            # 1. 创建存储桶
            bucket_result = await real_minio_service.create_bucket(bucket_name)
            if not bucket_result.success and "已存在" not in bucket_result.error_message:
                pytest.fail(f"创建存储桶失败: {bucket_result.error_message}")
            
            # 2. 上传对象
            upload_result = await real_minio_service.put_object(
                bucket_name=bucket_name,
                object_name=object_name,
                data=test_data,
                content_type="application/json"
            )
            assert upload_result.success is True
            
            # 3. 获取对象信息
            stat_result = await real_minio_service.stat_object(bucket_name, object_name)
            assert stat_result.object_name == object_name
            assert stat_result.size == len(test_data)
            
            # 4. 下载对象
            downloaded_data = await real_minio_service.get_object(bucket_name, object_name)
            assert downloaded_data == test_data
            
            # 5. 删除对象
            delete_result = await real_minio_service.delete_object(bucket_name, object_name)
            assert delete_result.success is True
            
        except Exception as e:
            pytest.fail(f"集成测试失败: {e}")
        
        finally:
            # 清理测试存储桶
            try:
                await real_minio_service.delete_bucket(bucket_name, force=True)
            except Exception:
                pass  # 清理失败不影响测试结果
    
    @pytest.mark.asyncio
    async def test_large_file_upload(self, real_minio_service):
        """测试大文件上传"""
        if real_minio_service is None:
            pytest.skip("需要真实MinIO服务")
        
        bucket_name = "test-large-file-bucket"
        object_name = "large-test-file.dat"
        
        # 生成10MB测试数据
        large_data = b"0" * (10 * 1024 * 1024)
        
        try:
            # 创建存储桶
            await real_minio_service.create_bucket(bucket_name)
            
            # 上传大文件
            start_time = datetime.now()
            upload_result = await real_minio_service.put_object(
                bucket_name=bucket_name,
                object_name=object_name,
                data=large_data
            )
            upload_time = (datetime.now() - start_time).total_seconds()
            
            assert upload_result.success is True
            assert upload_result.size == len(large_data)
            
            # 验证传输速率 (应该>1MB/s)
            transfer_rate_mbps = (len(large_data) / 1024 / 1024) / upload_time
            assert transfer_rate_mbps > 1.0, f"传输速率过慢: {transfer_rate_mbps:.2f} MB/s"
            
            # 清理
            await real_minio_service.delete_object(bucket_name, object_name)
            await real_minio_service.delete_bucket(bucket_name)
            
        except Exception as e:
            pytest.fail(f"大文件上传测试失败: {e}")


@pytest.mark.performance
class TestMinIOPerformance:
    """MinIO性能测试类"""
    
    @pytest.mark.asyncio
    async def test_concurrent_uploads(self, minio_service):
        """测试并发上传性能"""
        bucket_name = "perf-test-bucket"
        object_count = 10
        test_data = b'{"test": "performance test"}' * 100  # ~2KB per object
        
        minio_service.client.bucket_exists.return_value = True
        
        # Mock上传结果
        mock_result = Mock()
        mock_result.etag = "perf-etag"
        mock_result.version_id = "perf-version"
        minio_service.client.put_object.return_value = mock_result
        
        # 并发上传
        start_time = datetime.now()
        
        tasks = []
        for i in range(object_count):
            task = minio_service.put_object(
                bucket_name=bucket_name,
                object_name=f"perf_test_{i}.json",
                data=test_data
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks)
        execution_time = (datetime.now() - start_time).total_seconds()
        
        # 验证结果
        assert len(results) == object_count
        assert all(result.success for result in results)
        
        # 性能要求: 10个小文件并发上传应在2秒内完成
        assert execution_time < 2.0, f"并发上传性能不达标: {execution_time:.2f}秒"
        
        # 计算QPS
        qps = object_count / execution_time
        assert qps > 5, f"QPS不达标: {qps:.2f}"
    
    @pytest.mark.asyncio
    async def test_memory_usage_large_objects(self, minio_service):
        """测试大对象内存使用"""
        import os

        import psutil
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss
        
        # 模拟处理大对象 (100MB)
        large_data = b"x" * (100 * 1024 * 1024)
        
        # Mock上传
        mock_result = Mock()
        mock_result.etag = "large-etag"
        mock_result.version_id = "large-version"
        minio_service.client.bucket_exists.return_value = True
        minio_service.client.put_object.return_value = mock_result
        
        await minio_service.put_object(
            bucket_name="perf-bucket",
            object_name="large-object.dat",
            data=large_data
        )
        
        final_memory = process.memory_info().rss
        memory_increase = (final_memory - initial_memory) / 1024 / 1024  # MB
        
        # 内存增长不应超过150MB (数据本身100MB + 50MB缓冲)
        assert memory_increase < 150, f"内存使用过多: {memory_increase:.2f}MB"


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v", "--tb=short"])
