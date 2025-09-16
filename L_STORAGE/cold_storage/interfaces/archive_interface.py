#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02
Purpose: 归档服务接口定义
Dependencies: abc, typing, datetime
Status: Active

Description:
    定义MinIO归档管理和生命周期管理的标准接口，
    支持数据自动分层、压缩归档和生命周期管理。
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional

from L_STORAGE.cold_storage.models.archive_schemas import (
    ArchivePolicy,
    ArchiveStatus,
    ArchiveTask,
    CompressionStats,
    LifecycleRule,
    RetentionPolicy,
)
from L_STORAGE.cold_storage.models.object_models import ObjectInfo


class IArchiveService(ABC):
    """归档服务统一接口"""

    # ================== 归档策略管理 ==================

    @abstractmethod
    async def create_archive_policy(self, policy: ArchivePolicy) -> bool:
        """
        创建归档策略

        Args:
            policy: 归档策略

        Returns:
            bool: 创建成功返回True
        """
        pass

    @abstractmethod
    async def update_archive_policy(
        self, policy_name: str, policy: ArchivePolicy
    ) -> bool:
        """
        更新归档策略

        Args:
            policy_name: 策略名称
            policy: 新的归档策略

        Returns:
            bool: 更新成功返回True
        """
        pass

    @abstractmethod
    async def delete_archive_policy(self, policy_name: str) -> bool:
        """
        删除归档策略

        Args:
            policy_name: 策略名称

        Returns:
            bool: 删除成功返回True
        """
        pass

    @abstractmethod
    async def get_archive_policy(self, policy_name: str) -> Optional[ArchivePolicy]:
        """
        获取归档策略

        Args:
            policy_name: 策略名称

        Returns:
            Optional[ArchivePolicy]: 归档策略
        """
        pass

    @abstractmethod
    async def list_archive_policies(self) -> List[ArchivePolicy]:
        """
        列出所有归档策略

        Returns:
            List[ArchivePolicy]: 策略列表
        """
        pass

    # ================== 保留策略管理 ==================

    @abstractmethod
    async def create_retention_policy(self, policy: RetentionPolicy) -> bool:
        """
        创建保留策略

        Args:
            policy: 保留策略

        Returns:
            bool: 创建成功返回True
        """
        pass

    @abstractmethod
    async def get_retention_policy(self, policy_name: str) -> Optional[RetentionPolicy]:
        """
        获取保留策略

        Args:
            policy_name: 策略名称

        Returns:
            Optional[RetentionPolicy]: 保留策略
        """
        pass

    @abstractmethod
    async def list_retention_policies(self) -> List[RetentionPolicy]:
        """
        列出所有保留策略

        Returns:
            List[RetentionPolicy]: 策略列表
        """
        pass

    # ================== 生命周期规则管理 ==================

    @abstractmethod
    async def create_lifecycle_rule(
        self, bucket_name: str, rule: LifecycleRule
    ) -> bool:
        """
        创建生命周期规则

        Args:
            bucket_name: 存储桶名称
            rule: 生命周期规则

        Returns:
            bool: 创建成功返回True
        """
        pass

    @abstractmethod
    async def update_lifecycle_rule(
        self, bucket_name: str, rule_id: str, rule: LifecycleRule
    ) -> bool:
        """
        更新生命周期规则

        Args:
            bucket_name: 存储桶名称
            rule_id: 规则ID
            rule: 新的生命周期规则

        Returns:
            bool: 更新成功返回True
        """
        pass

    @abstractmethod
    async def delete_lifecycle_rule(self, bucket_name: str, rule_id: str) -> bool:
        """
        删除生命周期规则

        Args:
            bucket_name: 存储桶名称
            rule_id: 规则ID

        Returns:
            bool: 删除成功返回True
        """
        pass

    @abstractmethod
    async def get_lifecycle_rules(self, bucket_name: str) -> List[LifecycleRule]:
        """
        获取存储桶的生命周期规则

        Args:
            bucket_name: 存储桶名称

        Returns:
            List[LifecycleRule]: 规则列表
        """
        pass

    # ================== 归档任务管理 ==================

    @abstractmethod
    async def create_archive_task(
        self,
        task_name: str,
        policy_name: str,
        source_bucket: str,
        source_prefix: Optional[str] = None,
    ) -> str:
        """
        创建归档任务

        Args:
            task_name: 任务名称
            policy_name: 归档策略名称
            source_bucket: 源存储桶
            source_prefix: 源对象前缀

        Returns:
            str: 任务ID
        """
        pass

    @abstractmethod
    async def start_archive_task(self, task_id: str) -> bool:
        """
        启动归档任务

        Args:
            task_id: 任务ID

        Returns:
            bool: 启动成功返回True
        """
        pass

    @abstractmethod
    async def cancel_archive_task(self, task_id: str) -> bool:
        """
        取消归档任务

        Args:
            task_id: 任务ID

        Returns:
            bool: 取消成功返回True
        """
        pass

    @abstractmethod
    async def get_archive_task(self, task_id: str) -> Optional[ArchiveTask]:
        """
        获取归档任务

        Args:
            task_id: 任务ID

        Returns:
            Optional[ArchiveTask]: 归档任务
        """
        pass

    @abstractmethod
    async def list_archive_tasks(
        self, status: Optional[ArchiveStatus] = None, limit: int = 100
    ) -> List[ArchiveTask]:
        """
        列出归档任务

        Args:
            status: 任务状态筛选
            limit: 返回数量限制

        Returns:
            List[ArchiveTask]: 任务列表
        """
        pass

    # ================== 数据压缩功能 ==================

    @abstractmethod
    async def compress_object(
        self, bucket_name: str, object_name: str, compression_type: str = "zstd"
    ) -> CompressionStats:
        """
        压缩对象

        Args:
            bucket_name: 存储桶名称
            object_name: 对象名称
            compression_type: 压缩算法

        Returns:
            CompressionStats: 压缩统计
        """
        pass

    @abstractmethod
    async def decompress_object(
        self, bucket_name: str, object_name: str
    ) -> CompressionStats:
        """
        解压对象

        Args:
            bucket_name: 存储桶名称
            object_name: 对象名称

        Returns:
            CompressionStats: 解压统计
        """
        pass

    # ================== 数据迁移功能 ==================

    @abstractmethod
    async def migrate_to_archive(
        self, bucket_name: str, prefix: Optional[str] = None, age_days: int = 30
    ) -> str:
        """
        迁移数据到归档存储

        Args:
            bucket_name: 存储桶名称
            prefix: 对象前缀
            age_days: 文件年龄阈值

        Returns:
            str: 迁移任务ID
        """
        pass

    @abstractmethod
    async def restore_from_archive(
        self, bucket_name: str, object_name: str, days: int = 7
    ) -> str:
        """
        从归档存储恢复数据

        Args:
            bucket_name: 存储桶名称
            object_name: 对象名称
            days: 恢复有效天数

        Returns:
            str: 恢复任务ID
        """
        pass

    # ================== 存储统计功能 ==================

    @abstractmethod
    async def get_storage_statistics(self, bucket_name: str) -> Dict[str, Any]:
        """
        获取存储统计信息

        Args:
            bucket_name: 存储桶名称

        Returns:
            Dict[str, Any]: 统计信息
        """
        pass

    @abstractmethod
    async def get_archive_statistics(self) -> Dict[str, Any]:
        """
        获取归档统计信息

        Returns:
            Dict[str, Any]: 归档统计
        """
        pass
