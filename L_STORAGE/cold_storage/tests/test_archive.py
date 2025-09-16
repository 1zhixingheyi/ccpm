#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-04
Purpose: 归档管理器测试套件
Dependencies: pytest, pytest-asyncio
Status: Active

Description:
    归档管理器和生命周期管理的完整测试套件，
    确保数据归档功能的可靠性和性能。
"""

import asyncio
import time
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch

import pytest

from L_STORAGE.cold_storage.models.archive_schemas import (
    ArchiveAction,
    ArchivePolicy,
    ArchiveStatus,
    ArchiveTask,
    CompressionType,
    LifecycleRule,
    LifecycleStatus,
    RetentionPolicy,
)
from L_STORAGE.cold_storage.models.object_models import ObjectInfo, ObjectListQuery
from L_STORAGE.cold_storage.services.archive_manager import ArchiveManager
from L_STORAGE.cold_storage.services.lifecycle_manager import LifecycleManager
from L_STORAGE.cold_storage.services.minio_service import MinIOService


@pytest.fixture
async def mock_minio_service():
    """Mock MinIO服务"""
    service = Mock(spec=MinIOService)
    service.get_object = AsyncMock()
    service.put_object = AsyncMock()
    service.delete_object = AsyncMock()
    service.list_objects = AsyncMock()
    service.get_object_metadata = AsyncMock()
    service.get_storage_statistics = AsyncMock()
    return service


@pytest.fixture
async def archive_manager(mock_minio_service):
    """归档管理器测试实例"""
    return ArchiveManager(mock_minio_service)


@pytest.fixture
async def lifecycle_manager(mock_minio_service):
    """生命周期管理器测试实例"""
    return LifecycleManager(mock_minio_service)


@pytest.fixture
def sample_archive_policy():
    """示例归档策略"""
    return ArchivePolicy(
        policy_name="test_policy",
        description="测试归档策略",
        age_days=30,
        action=ArchiveAction.TRANSITION,
        target_storage_class="GLACIER",
        compression=CompressionType.ZSTD,
        data_categories=["market_data"],
    )


@pytest.fixture
def sample_lifecycle_rule():
    """示例生命周期规则"""
    return LifecycleRule(
        rule_id="test_rule_001",
        rule_name="测试生命周期规则",
        status=LifecycleStatus.ENABLED,
        prefix="market/",
        transitions=[{"Days": 30, "StorageClass": "GLACIER"}],
        expiration={"Days": 365},
    )


class TestArchiveManager:
    """归档管理器测试类"""

    @pytest.mark.asyncio
    async def test_create_archive_policy_success(
        self, archive_manager, sample_archive_policy
    ):
        """测试创建归档策略成功"""
        result = await archive_manager.create_archive_policy(sample_archive_policy)

        assert result is True

        # 验证策略已保存
        retrieved_policy = await archive_manager.get_archive_policy("test_policy")
        assert retrieved_policy is not None
        assert retrieved_policy.policy_name == "test_policy"
        assert retrieved_policy.age_days == 30

    @pytest.mark.asyncio
    async def test_create_duplicate_policy(
        self, archive_manager, sample_archive_policy
    ):
        """测试创建重复策略"""
        # 创建第一个策略
        result1 = await archive_manager.create_archive_policy(sample_archive_policy)
        assert result1 is True

        # 尝试创建同名策略
        result2 = await archive_manager.create_archive_policy(sample_archive_policy)
        assert result2 is False

    @pytest.mark.asyncio
    async def test_update_archive_policy(self, archive_manager, sample_archive_policy):
        """测试更新归档策略"""
        # 先创建策略
        await archive_manager.create_archive_policy(sample_archive_policy)

        # 更新策略
        sample_archive_policy.age_days = 60
        sample_archive_policy.description = "更新后的测试策略"

        result = await archive_manager.update_archive_policy(
            "test_policy", sample_archive_policy
        )
        assert result is True

        # 验证更新
        updated_policy = await archive_manager.get_archive_policy("test_policy")
        assert updated_policy.age_days == 60
        assert "更新后的" in updated_policy.description

    @pytest.mark.asyncio
    async def test_delete_archive_policy(self, archive_manager, sample_archive_policy):
        """测试删除归档策略"""
        # 先创建策略
        await archive_manager.create_archive_policy(sample_archive_policy)

        # 删除策略
        result = await archive_manager.delete_archive_policy("test_policy")
        assert result is True

        # 验证已删除
        retrieved_policy = await archive_manager.get_archive_policy("test_policy")
        assert retrieved_policy is None

    @pytest.mark.asyncio
    async def test_list_archive_policies(self, archive_manager):
        """测试列出归档策略"""
        # 创建多个策略
        policies = []
        for i in range(3):
            policy = ArchivePolicy(
                policy_name=f"policy_{i}",
                description=f"测试策略{i}",
                age_days=30 + i * 10,
                action=ArchiveAction.TRANSITION,
            )
            policies.append(policy)
            await archive_manager.create_archive_policy(policy)

        # 列出所有策略
        result = await archive_manager.list_archive_policies()

        assert len(result) == 3
        policy_names = [p.policy_name for p in result]
        assert "policy_0" in policy_names
        assert "policy_1" in policy_names
        assert "policy_2" in policy_names

    @pytest.mark.asyncio
    async def test_create_archive_task(
        self, archive_manager, sample_archive_policy, mock_minio_service
    ):
        """测试创建归档任务"""
        # 先创建策略
        await archive_manager.create_archive_policy(sample_archive_policy)

        # Mock对象列表
        mock_objects = []
        base_time = datetime.now()

        for i in range(5):
            obj = ObjectInfo(
                bucket_name="test-bucket",
                object_name=f"old_object_{i}.json",
                size=1000 + i * 100,
                etag=f"etag_{i}",
                last_modified=base_time - timedelta(days=35 + i),  # 超过30天的旧文件
                content_type="application/json",
            )
            mock_objects.append(obj)

        mock_minio_service.list_objects.return_value = mock_objects

        # 创建归档任务
        task_id = await archive_manager.create_archive_task(
            task_name="测试归档任务",
            policy_name="test_policy",
            source_bucket="test-bucket",
        )

        assert task_id is not None
        assert isinstance(task_id, str)

        # 验证任务已创建
        task = await archive_manager.get_archive_task(task_id)
        assert task is not None
        assert task.task_name == "测试归档任务"
        assert task.policy_name == "test_policy"
        assert task.source_bucket == "test-bucket"
        assert task.status == ArchiveStatus.PENDING
        assert task.objects_total == 5

    @pytest.mark.asyncio
    async def test_start_archive_task(
        self, archive_manager, sample_archive_policy, mock_minio_service
    ):
        """测试启动归档任务"""
        # 创建策略和任务
        await archive_manager.create_archive_policy(sample_archive_policy)

        mock_minio_service.list_objects.return_value = [
            ObjectInfo(
                bucket_name="test-bucket",
                object_name="old_file.json",
                size=1000,
                etag="test-etag",
                last_modified=datetime.now() - timedelta(days=35),
                content_type="application/json",
            )
        ]

        task_id = await archive_manager.create_archive_task(
            task_name="测试启动任务",
            policy_name="test_policy",
            source_bucket="test-bucket",
        )

        # 启动任务
        result = await archive_manager.start_archive_task(task_id)
        assert result is True

        # 验证任务状态
        task = await archive_manager.get_archive_task(task_id)
        assert task.status == ArchiveStatus.IN_PROGRESS
        assert task.started_time is not None

    @pytest.mark.asyncio
    async def test_compress_object(self, archive_manager, mock_minio_service):
        """测试对象压缩"""
        bucket_name = "test-bucket"
        object_name = "test.json"
        test_data = b'{"test": "data"}' * 100  # 可压缩的JSON数据

        # Mock MinIO操作
        mock_minio_service.get_object.return_value = test_data
        mock_minio_service.put_object.return_value = Mock(etag="compressed-etag")
        mock_minio_service.delete_object.return_value = Mock(success=True)

        # 执行压缩
        stats = await archive_manager.compress_object(bucket_name, object_name, "zstd")

        assert isinstance(stats, CompressionStats)
        assert stats.algorithm == CompressionType.ZSTD
        assert stats.original_size == len(test_data)
        assert stats.compressed_size < stats.original_size  # 应该被压缩
        assert stats.compression_ratio < 1.0
        assert stats.compression_time_ms > 0

    @pytest.mark.asyncio
    async def test_get_archive_statistics(self, archive_manager):
        """测试获取归档统计"""
        # 创建一些测试任务
        for i in range(3):
            task = ArchiveTask(
                task_id=f"task_{i}",
                task_name=f"测试任务{i}",
                policy_name="test_policy",
                source_bucket="test-bucket",
                status=ArchiveStatus.COMPLETED if i < 2 else ArchiveStatus.FAILED,
                objects_processed=100 + i * 50,
                bytes_processed=1000000 + i * 500000,
            )
            archive_manager._archive_tasks[task.task_id] = task

        stats = await archive_manager.get_archive_statistics()

        assert stats["total_tasks"] == 3
        assert stats["completed_tasks"] == 2
        assert stats["failed_tasks"] == 1
        assert stats["success_rate"] == 66.7  # 2/3 * 100
        assert stats["total_objects_processed"] == 300  # 100+150+200
        assert stats["total_bytes_processed"] == 3000000  # 1M+1.5M+2M


class TestLifecycleManager:
    """生命周期管理器测试类"""

    @pytest.mark.asyncio
    async def test_add_lifecycle_rule(self, lifecycle_manager, sample_lifecycle_rule):
        """测试添加生命周期规则"""
        bucket_name = "test-bucket"

        result = await lifecycle_manager.add_lifecycle_rule(
            bucket_name, sample_lifecycle_rule
        )
        assert result is True

        # 验证规则已添加
        rules = await lifecycle_manager.get_bucket_rules(bucket_name)
        assert len(rules) == 1
        assert rules[0].rule_id == "test_rule_001"

    @pytest.mark.asyncio
    async def test_remove_lifecycle_rule(
        self, lifecycle_manager, sample_lifecycle_rule
    ):
        """测试移除生命周期规则"""
        bucket_name = "test-bucket"

        # 先添加规则
        await lifecycle_manager.add_lifecycle_rule(bucket_name, sample_lifecycle_rule)

        # 移除规则
        result = await lifecycle_manager.remove_lifecycle_rule(
            bucket_name, "test_rule_001"
        )
        assert result is True

        # 验证规则已移除
        rules = await lifecycle_manager.get_bucket_rules(bucket_name)
        assert len(rules) == 0

    @pytest.mark.asyncio
    async def test_execute_lifecycle_for_bucket(
        self, lifecycle_manager, sample_lifecycle_rule, mock_minio_service
    ):
        """测试为存储桶执行生命周期"""
        bucket_name = "test-bucket"

        # 添加生命周期规则
        await lifecycle_manager.add_lifecycle_rule(bucket_name, sample_lifecycle_rule)

        # Mock对象列表 - 包含新旧对象
        mock_objects = []
        base_time = datetime.now()

        for i in range(5):
            obj = ObjectInfo(
                bucket_name=bucket_name,
                object_name=f"market/object_{i}.json",
                size=1000 + i * 100,
                etag=f"etag_{i}",
                last_modified=base_time - timedelta(days=i * 100),  # 递增的旧文件
                content_type="application/json",
            )
            mock_objects.append(obj)

        mock_minio_service.list_objects.return_value = mock_objects
        mock_minio_service.delete_object.return_value = Mock(success=True)

        # 执行生命周期
        stats = await lifecycle_manager.execute_lifecycle_for_bucket(bucket_name)

        assert stats["bucket_name"] == bucket_name
        assert stats["rules_executed"] == 1
        assert stats["objects_processed"] > 0
        assert "execution_time_seconds" in stats

    @pytest.mark.asyncio
    async def test_scheduler_start_stop(self, lifecycle_manager):
        """测试调度器启动停止"""
        # 启动调度器
        await lifecycle_manager.start_scheduler(interval_minutes=1)  # 1分钟间隔用于测试
        assert lifecycle_manager._is_running is True
        assert lifecycle_manager._scheduler_task is not None

        # 停止调度器
        await lifecycle_manager.stop_scheduler()
        assert lifecycle_manager._is_running is False

    @pytest.mark.asyncio
    async def test_create_default_lifecycle_rules(self, lifecycle_manager):
        """测试创建默认生命周期规则"""
        # 测试市场数据存储桶
        result = await lifecycle_manager.create_default_lifecycle_rules(
            "market-data-bucket"
        )
        assert result is True

        rules = await lifecycle_manager.get_bucket_rules("market-data-bucket")
        assert len(rules) == 1
        assert "market_data" in rules[0].rule_name

        # 测试备份数据存储桶
        result = await lifecycle_manager.create_default_lifecycle_rules(
            "backup-data-bucket"
        )
        assert result is True

        rules = await lifecycle_manager.get_bucket_rules("backup-data-bucket")
        assert len(rules) == 1
        assert "backup" in rules[0].rule_name

    @pytest.mark.asyncio
    async def test_optimize_storage_costs(self, lifecycle_manager, mock_minio_service):
        """测试存储成本优化分析"""
        bucket_name = "cost-analysis-bucket"

        # Mock存储统计
        mock_minio_service.get_storage_statistics.return_value = {
            "bucket_name": bucket_name,
            "total_objects": 15000,  # 大量对象
            "total_size_gb": 150,  # 150GB
            "total_size_bytes": 150 * 1024**3,
        }

        # Mock对象列表 - 大量旧文件
        old_objects = []
        base_time = datetime.now()

        for i in range(1000):  # 1000个样本对象
            obj = ObjectInfo(
                bucket_name=bucket_name,
                object_name=f"old_data_{i}.json",
                size=1024 * 100,  # 100KB
                etag=f"etag_{i}",
                last_modified=base_time
                - timedelta(days=35 + i % 100),  # 35-135天前的文件
                content_type="application/json",
            )
            old_objects.append(obj)

        mock_minio_service.list_objects.return_value = old_objects

        # 执行成本优化分析
        result = await lifecycle_manager.optimize_storage_costs(bucket_name)

        assert result["bucket_name"] == bucket_name
        assert "current_stats" in result
        assert "recommendations" in result

        # 应该有压缩和归档建议
        recommendations = result["recommendations"]
        assert len(recommendations) >= 2

        # 检查建议类型
        recommendation_types = [rec["type"] for rec in recommendations]
        assert "compression" in recommendation_types
        assert "archival" in recommendation_types

    @pytest.mark.asyncio
    async def test_get_execution_statistics(self, lifecycle_manager):
        """测试获取执行统计"""
        # 添加一些规则
        rule1 = LifecycleRule(rule_id="rule1", rule_name="规则1")
        rule2 = LifecycleRule(rule_id="rule2", rule_name="规则2")

        await lifecycle_manager.add_lifecycle_rule("bucket1", rule1)
        await lifecycle_manager.add_lifecycle_rule("bucket2", rule2)

        # 获取统计
        stats = await lifecycle_manager.get_execution_statistics()

        assert "total_executions" in stats
        assert "active_rules_count" in stats
        assert stats["active_rules_count"] == 2
        assert stats["buckets_with_rules"] == 2
        assert "scheduler_running" in stats


class TestArchiveTaskExecution:
    """归档任务执行测试类"""

    @pytest.mark.asyncio
    async def test_archive_task_full_lifecycle(
        self, archive_manager, sample_archive_policy, mock_minio_service
    ):
        """测试归档任务完整生命周期"""
        # 创建策略
        await archive_manager.create_archive_policy(sample_archive_policy)

        # Mock对象列表 - 包含符合归档条件的对象
        old_objects = [
            ObjectInfo(
                bucket_name="test-bucket",
                object_name=f"old_file_{i}.json",
                size=1000,
                etag=f"etag_{i}",
                last_modified=datetime.now() - timedelta(days=40),  # 40天前的文件
                content_type="application/json",
            )
            for i in range(3)
        ]

        mock_minio_service.list_objects.return_value = old_objects
        mock_minio_service.get_object.return_value = b'{"test": "data"}'
        mock_minio_service.put_object.return_value = Mock(etag="compressed-etag")
        mock_minio_service.delete_object.return_value = Mock(success=True)

        # 创建任务
        task_id = await archive_manager.create_archive_task(
            task_name="完整生命周期测试",
            policy_name="test_policy",
            source_bucket="test-bucket",
        )

        # 启动任务
        start_result = await archive_manager.start_archive_task(task_id)
        assert start_result is True

        # 等待任务执行完成
        await asyncio.sleep(0.5)  # 给任务一些执行时间

        # 验证任务状态
        task = await archive_manager.get_archive_task(task_id)
        assert task.status in [ArchiveStatus.IN_PROGRESS, ArchiveStatus.COMPLETED]
        assert task.objects_total == 3

    @pytest.mark.asyncio
    async def test_cancel_archive_task(
        self, archive_manager, sample_archive_policy, mock_minio_service
    ):
        """测试取消归档任务"""
        # 创建策略和任务
        await archive_manager.create_archive_policy(sample_archive_policy)

        mock_minio_service.list_objects.return_value = [
            ObjectInfo(
                bucket_name="test-bucket",
                object_name="file.json",
                size=1000,
                etag="test-etag",
                last_modified=datetime.now() - timedelta(days=40),
                content_type="application/json",
            )
        ]

        task_id = await archive_manager.create_archive_task(
            task_name="取消测试任务",
            policy_name="test_policy",
            source_bucket="test-bucket",
        )

        # 启动任务
        await archive_manager.start_archive_task(task_id)

        # 立即取消任务
        cancel_result = await archive_manager.cancel_archive_task(task_id)
        assert cancel_result is True

        # 验证任务状态
        task = await archive_manager.get_archive_task(task_id)
        assert task.status == ArchiveStatus.CANCELLED
        assert task.completed_time is not None


@pytest.mark.performance
class TestArchivePerformance:
    """归档性能测试类"""

    @pytest.mark.asyncio
    async def test_large_scale_archive_task(self, archive_manager, mock_minio_service):
        """测试大规模归档任务性能"""
        # 创建大规模归档策略
        policy = ArchivePolicy(
            policy_name="large_scale_policy",
            description="大规模归档测试",
            age_days=30,
            action=ArchiveAction.TRANSITION,
            compression=CompressionType.LZ4,  # 使用快速压缩
        )

        await archive_manager.create_archive_policy(policy)

        # Mock大量对象
        large_object_list = []
        base_time = datetime.now()

        for i in range(1000):  # 1000个对象
            obj = ObjectInfo(
                bucket_name="large-bucket",
                object_name=f"large_file_{i:04d}.json",
                size=1024 * 10,  # 10KB每个
                etag=f"etag_{i}",
                last_modified=base_time - timedelta(days=40),
                content_type="application/json",
            )
            large_object_list.append(obj)

        mock_minio_service.list_objects.return_value = large_object_list

        # 创建大规模归档任务
        start_time = datetime.now()

        task_id = await archive_manager.create_archive_task(
            task_name="大规模归档测试",
            policy_name="large_scale_policy",
            source_bucket="large-bucket",
        )

        creation_time = (datetime.now() - start_time).total_seconds()

        # 任务创建应该很快完成
        assert creation_time < 2.0, f"大规模任务创建耗时过长: {creation_time:.2f}秒"

        # 验证任务配置正确
        task = await archive_manager.get_archive_task(task_id)
        assert task.objects_total == 1000
        assert task.status == ArchiveStatus.PENDING

    @pytest.mark.asyncio
    async def test_concurrent_archive_tasks(self, archive_manager, mock_minio_service):
        """测试并发归档任务"""
        # 创建多个策略
        policies = []
        for i in range(3):
            policy = ArchivePolicy(
                policy_name=f"concurrent_policy_{i}",
                description=f"并发测试策略{i}",
                age_days=30 + i * 10,
                action=ArchiveAction.TRANSITION,
            )
            policies.append(policy)
            await archive_manager.create_archive_policy(policy)

        # Mock对象列表
        mock_objects = [
            ObjectInfo(
                bucket_name=f"bucket_{i}",
                object_name=f"file_{i}.json",
                size=1000,
                etag=f"etag_{i}",
                last_modified=datetime.now() - timedelta(days=50),
                content_type="application/json",
            )
            for i in range(10)
        ]

        mock_minio_service.list_objects.return_value = mock_objects[
            :3
        ]  # 每个任务3个对象

        # 创建并发任务
        task_ids = []
        for i in range(3):
            task_id = await archive_manager.create_archive_task(
                task_name=f"并发任务{i}",
                policy_name=f"concurrent_policy_{i}",
                source_bucket=f"bucket_{i}",
            )
            task_ids.append(task_id)

        # 并发启动所有任务
        start_results = await asyncio.gather(
            *[archive_manager.start_archive_task(task_id) for task_id in task_ids]
        )

        assert all(start_results)

        # 验证所有任务都在运行
        for task_id in task_ids:
            task = await archive_manager.get_archive_task(task_id)
            assert task.status == ArchiveStatus.IN_PROGRESS


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "--asyncio-mode=auto"])
