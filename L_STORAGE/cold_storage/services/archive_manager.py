#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-04
Purpose: 归档管理器实现
Dependencies: asyncio, typing, datetime
Status: Active

Description:
    MinIO归档管理器实现，提供数据自动归档、策略管理、
    压缩存储等企业级归档功能。
"""

import asyncio
import json
import logging
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from L_STORAGE.cold_storage.interfaces.archive_interface import IArchiveService
from L_STORAGE.cold_storage.models.archive_schemas import (
    ArchivePolicy,
    ArchiveStatus,
    ArchiveTask,
    CompressionStats,
    CompressionType,
    LifecycleRule,
    RetentionPolicy,
)
from L_STORAGE.cold_storage.models.object_models import ObjectInfo, ObjectListQuery
from L_STORAGE.cold_storage.services.minio_service import MinIOService
from L_STORAGE.cold_storage.utils.compression import compress_data, decompress_data


class ArchiveManager(IArchiveService):
    """归档管理器实现"""

    def __init__(self, minio_service: MinIOService):
        self.minio_service = minio_service
        self.logger = logging.getLogger(__name__)

        # 策略存储 (实际项目中应使用数据库)
        self._archive_policies: Dict[str, ArchivePolicy] = {}
        self._retention_policies: Dict[str, RetentionPolicy] = {}
        self._lifecycle_rules: Dict[str, Dict[str, LifecycleRule]] = (
            {}
        )  # bucket_name -> rule_id -> rule
        self._archive_tasks: Dict[str, ArchiveTask] = {}

        # 任务执行器
        self.executor = ThreadPoolExecutor(max_workers=5)
        self._running_tasks: Dict[str, asyncio.Task] = {}

    # ================== 归档策略管理 ==================

    async def create_archive_policy(self, policy: ArchivePolicy) -> bool:
        """创建归档策略"""
        try:
            if policy.policy_name in self._archive_policies:
                self.logger.warning(f"归档策略已存在: {policy.policy_name}")
                return False

            # 验证策略有效性
            if not self._validate_archive_policy(policy):
                return False

            self._archive_policies[policy.policy_name] = policy
            self.logger.info(f"创建归档策略成功: {policy.policy_name}")
            return True

        except Exception as e:
            self.logger.error(f"创建归档策略失败: {e}")
            return False

    async def update_archive_policy(
        self, policy_name: str, policy: ArchivePolicy
    ) -> bool:
        """更新归档策略"""
        try:
            if policy_name not in self._archive_policies:
                self.logger.warning(f"归档策略不存在: {policy_name}")
                return False

            # 验证策略有效性
            if not self._validate_archive_policy(policy):
                return False

            # 更新策略
            old_policy = self._archive_policies[policy_name]
            policy.created_time = old_policy.created_time
            policy.last_modified = datetime.now()

            self._archive_policies[policy_name] = policy
            self.logger.info(f"更新归档策略成功: {policy_name}")
            return True

        except Exception as e:
            self.logger.error(f"更新归档策略失败: {e}")
            return False

    async def delete_archive_policy(self, policy_name: str) -> bool:
        """删除归档策略"""
        try:
            if policy_name not in self._archive_policies:
                self.logger.warning(f"归档策略不存在: {policy_name}")
                return False

            # 检查是否有正在运行的任务使用此策略
            active_tasks = [
                task
                for task in self._archive_tasks.values()
                if task.policy_name == policy_name
                and task.status == ArchiveStatus.IN_PROGRESS
            ]

            if active_tasks:
                self.logger.error(
                    f"无法删除策略，有{len(active_tasks)}个任务正在使用此策略"
                )
                return False

            del self._archive_policies[policy_name]
            self.logger.info(f"删除归档策略成功: {policy_name}")
            return True

        except Exception as e:
            self.logger.error(f"删除归档策略失败: {e}")
            return False

    async def get_archive_policy(self, policy_name: str) -> Optional[ArchivePolicy]:
        """获取归档策略"""
        return self._archive_policies.get(policy_name)

    async def list_archive_policies(self) -> List[ArchivePolicy]:
        """列出所有归档策略"""
        return list(self._archive_policies.values())

    # ================== 保留策略管理 ==================

    async def create_retention_policy(self, policy: RetentionPolicy) -> bool:
        """创建保留策略"""
        try:
            if policy.policy_name in self._retention_policies:
                return False

            self._retention_policies[policy.policy_name] = policy
            self.logger.info(f"创建保留策略成功: {policy.policy_name}")
            return True

        except Exception as e:
            self.logger.error(f"创建保留策略失败: {e}")
            return False

    async def get_retention_policy(self, policy_name: str) -> Optional[RetentionPolicy]:
        """获取保留策略"""
        return self._retention_policies.get(policy_name)

    async def list_retention_policies(self) -> List[RetentionPolicy]:
        """列出所有保留策略"""
        return list(self._retention_policies.values())

    # ================== 生命周期规则管理 ==================

    async def create_lifecycle_rule(
        self, bucket_name: str, rule: LifecycleRule
    ) -> bool:
        """创建生命周期规则"""
        try:
            if bucket_name not in self._lifecycle_rules:
                self._lifecycle_rules[bucket_name] = {}

            if rule.rule_id in self._lifecycle_rules[bucket_name]:
                self.logger.warning(f"生命周期规则已存在: {rule.rule_id}")
                return False

            self._lifecycle_rules[bucket_name][rule.rule_id] = rule

            # 应用到MinIO (实际应调用MinIO的生命周期API)
            await self._apply_lifecycle_rule_to_minio(bucket_name, rule)

            self.logger.info(f"创建生命周期规则成功: {bucket_name}/{rule.rule_id}")
            return True

        except Exception as e:
            self.logger.error(f"创建生命周期规则失败: {e}")
            return False

    async def update_lifecycle_rule(
        self, bucket_name: str, rule_id: str, rule: LifecycleRule
    ) -> bool:
        """更新生命周期规则"""
        try:
            if (
                bucket_name not in self._lifecycle_rules
                or rule_id not in self._lifecycle_rules[bucket_name]
            ):
                return False

            self._lifecycle_rules[bucket_name][rule_id] = rule
            await self._apply_lifecycle_rule_to_minio(bucket_name, rule)

            self.logger.info(f"更新生命周期规则成功: {bucket_name}/{rule_id}")
            return True

        except Exception as e:
            self.logger.error(f"更新生命周期规则失败: {e}")
            return False

    async def delete_lifecycle_rule(self, bucket_name: str, rule_id: str) -> bool:
        """删除生命周期规则"""
        try:
            if (
                bucket_name not in self._lifecycle_rules
                or rule_id not in self._lifecycle_rules[bucket_name]
            ):
                return False

            del self._lifecycle_rules[bucket_name][rule_id]

            # 从MinIO移除规则
            await self._remove_lifecycle_rule_from_minio(bucket_name, rule_id)

            self.logger.info(f"删除生命周期规则成功: {bucket_name}/{rule_id}")
            return True

        except Exception as e:
            self.logger.error(f"删除生命周期规则失败: {e}")
            return False

    async def get_lifecycle_rules(self, bucket_name: str) -> List[LifecycleRule]:
        """获取存储桶的生命周期规则"""
        if bucket_name not in self._lifecycle_rules:
            return []
        return list(self._lifecycle_rules[bucket_name].values())

    # ================== 归档任务管理 ==================

    async def create_archive_task(
        self,
        task_name: str,
        policy_name: str,
        source_bucket: str,
        source_prefix: Optional[str] = None,
    ) -> str:
        """创建归档任务"""
        try:
            # 验证策略存在
            policy = await self.get_archive_policy(policy_name)
            if not policy:
                raise ValueError(f"归档策略不存在: {policy_name}")

            # 生成任务ID
            task_id = str(uuid.uuid4())

            # 查询待归档对象
            query = ObjectListQuery(
                bucket_name=source_bucket, prefix=source_prefix, recursive=True
            )
            objects = await self.minio_service.list_objects(query)

            # 筛选符合条件的对象
            now = datetime.now()
            cutoff_date = now - timedelta(days=policy.age_days)

            eligible_objects = [
                obj for obj in objects if obj.last_modified < cutoff_date
            ]

            # 创建任务
            task = ArchiveTask(
                task_id=task_id,
                task_name=task_name,
                policy_name=policy_name,
                source_bucket=source_bucket,
                source_prefix=source_prefix,
                status=ArchiveStatus.PENDING,
                objects_total=len(eligible_objects),
                estimated_completion=now
                + timedelta(
                    minutes=max(1, len(eligible_objects) // 100)  # 估算完成时间
                ),
            )

            self._archive_tasks[task_id] = task
            self.logger.info(
                f"创建归档任务成功: {task_id}, 对象数量: {len(eligible_objects)}"
            )
            return task_id

        except Exception as e:
            self.logger.error(f"创建归档任务失败: {e}")
            raise

    async def start_archive_task(self, task_id: str) -> bool:
        """启动归档任务"""
        try:
            task = self._archive_tasks.get(task_id)
            if not task:
                return False

            if task.status != ArchiveStatus.PENDING:
                self.logger.warning(f"任务状态不是待执行: {task.status}")
                return False

            # 更新任务状态
            task.status = ArchiveStatus.IN_PROGRESS
            task.started_time = datetime.now()

            # 启动异步任务
            async_task = asyncio.create_task(self._execute_archive_task(task))
            self._running_tasks[task_id] = async_task

            self.logger.info(f"启动归档任务: {task_id}")
            return True

        except Exception as e:
            self.logger.error(f"启动归档任务失败: {e}")
            return False

    async def cancel_archive_task(self, task_id: str) -> bool:
        """取消归档任务"""
        try:
            task = self._archive_tasks.get(task_id)
            if not task:
                return False

            # 取消正在运行的任务
            if task_id in self._running_tasks:
                self._running_tasks[task_id].cancel()
                del self._running_tasks[task_id]

            task.status = ArchiveStatus.CANCELLED
            task.completed_time = datetime.now()

            self.logger.info(f"取消归档任务: {task_id}")
            return True

        except Exception as e:
            self.logger.error(f"取消归档任务失败: {e}")
            return False

    async def get_archive_task(self, task_id: str) -> Optional[ArchiveTask]:
        """获取归档任务"""
        return self._archive_tasks.get(task_id)

    async def list_archive_tasks(
        self, status: Optional[ArchiveStatus] = None, limit: int = 100
    ) -> List[ArchiveTask]:
        """列出归档任务"""
        tasks = list(self._archive_tasks.values())

        if status:
            tasks = [task for task in tasks if task.status == status]

        # 按创建时间排序，最新的在前
        tasks.sort(key=lambda x: x.created_time, reverse=True)

        return tasks[:limit]

    # ================== 压缩功能 ==================

    async def compress_object(
        self, bucket_name: str, object_name: str, compression_type: str = "zstd"
    ) -> CompressionStats:
        """压缩对象"""
        start_time = time.time()

        try:
            # 获取原始对象
            original_data = await self.minio_service.get_object(
                bucket_name, object_name
            )
            original_size = len(original_data)

            # 压缩数据
            compression_start = time.time()
            compressed_data = await asyncio.get_event_loop().run_in_executor(
                self.executor,
                compress_data,
                original_data,
                CompressionType(compression_type),
            )
            compression_time = (time.time() - compression_start) * 1000

            # 上传压缩后的对象
            compressed_object_name = f"{object_name}.{compression_type}"
            await self.minio_service.put_object(
                bucket_name=bucket_name,
                object_name=compressed_object_name,
                data=compressed_data,
                content_type="application/octet-stream",
                metadata={
                    "original-name": object_name,
                    "compression": compression_type,
                    "original-size": str(original_size),
                    "compressed-size": str(len(compressed_data)),
                },
            )

            # 删除原始对象
            await self.minio_service.delete_object(bucket_name, object_name)

            # 构造统计信息
            stats = CompressionStats(
                algorithm=CompressionType(compression_type),
                original_size=original_size,
                compressed_size=len(compressed_data),
                compression_ratio=len(compressed_data) / original_size,
                compression_time_ms=compression_time,
            )

            self.logger.info(
                f"对象压缩成功: {object_name}, 节省空间: {stats.space_saved_percentage:.1f}%"
            )
            return stats

        except Exception as e:
            self.logger.error(f"对象压缩失败: {e}")
            raise

    async def decompress_object(
        self, bucket_name: str, object_name: str
    ) -> CompressionStats:
        """解压对象"""
        start_time = time.time()

        try:
            # 获取压缩对象
            compressed_data = await self.minio_service.get_object(
                bucket_name, object_name
            )

            # 获取元数据确定压缩算法
            metadata = await self.minio_service.get_object_metadata(
                bucket_name, object_name
            )
            compression_type = metadata.tags.get("compression", "gzip")
            original_name = metadata.tags.get(
                "original-name", object_name.rsplit(".", 1)[0]
            )

            # 解压数据
            decompression_start = time.time()
            original_data = await asyncio.get_event_loop().run_in_executor(
                self.executor,
                decompress_data,
                compressed_data,
                CompressionType(compression_type),
            )
            decompression_time = (time.time() - decompression_start) * 1000

            # 上传解压后的对象
            await self.minio_service.put_object(
                bucket_name=bucket_name,
                object_name=original_name,
                data=original_data,
                content_type="application/json",  # 根据实际情况调整
            )

            # 删除压缩对象
            await self.minio_service.delete_object(bucket_name, object_name)

            # 构造统计信息
            stats = CompressionStats(
                algorithm=CompressionType(compression_type),
                original_size=len(original_data),
                compressed_size=len(compressed_data),
                compression_ratio=len(compressed_data) / len(original_data),
                compression_time_ms=0,  # 这里是解压过程
                decompression_time_ms=decompression_time,
            )

            self.logger.info(f"对象解压成功: {object_name}")
            return stats

        except Exception as e:
            self.logger.error(f"对象解压失败: {e}")
            raise

    # ================== 数据迁移功能 ==================

    async def migrate_to_archive(
        self, bucket_name: str, prefix: Optional[str] = None, age_days: int = 30
    ) -> str:
        """迁移数据到归档存储"""
        try:
            # 创建默认归档策略
            policy = ArchivePolicy(
                policy_name=f"auto_archive_{bucket_name}_{int(time.time())}",
                description=f"自动归档策略 - {bucket_name}",
                age_days=age_days,
                action="transition",
                target_storage_class="GLACIER",
                compression=CompressionType.ZSTD,
            )

            await self.create_archive_policy(policy)

            # 创建并启动归档任务
            task_id = await self.create_archive_task(
                task_name=f"迁移_{bucket_name}_{age_days}天",
                policy_name=policy.policy_name,
                source_bucket=bucket_name,
                source_prefix=prefix,
            )

            await self.start_archive_task(task_id)
            return task_id

        except Exception as e:
            self.logger.error(f"迁移到归档存储失败: {e}")
            raise

    async def restore_from_archive(
        self, bucket_name: str, object_name: str, days: int = 7
    ) -> str:
        """从归档存储恢复数据"""
        try:
            # 创建恢复任务ID
            restore_id = str(uuid.uuid4())

            # 这里应该调用MinIO的restore API
            # 由于MinIO社区版可能不支持，这里模拟实现
            self.logger.info(
                f"请求恢复归档对象: {bucket_name}/{object_name}, 有效期: {days}天"
            )

            # 在实际实现中，这里会:
            # 1. 调用MinIO的restore API
            # 2. 跟踪恢复状态
            # 3. 在恢复完成后通知用户

            return restore_id

        except Exception as e:
            self.logger.error(f"从归档存储恢复失败: {e}")
            raise

    # ================== 存储统计功能 ==================

    async def get_storage_statistics(self, bucket_name: str) -> Dict[str, Any]:
        """获取存储统计信息"""
        try:
            # 获取存储桶中的所有对象
            query = ObjectListQuery(bucket_name=bucket_name, max_keys=10000)
            objects = await self.minio_service.list_objects(query)

            # 计算统计信息
            total_objects = len(objects)
            total_size = sum(obj.size for obj in objects)

            # 按存储类型分组
            storage_class_stats = {}
            for obj in objects:
                storage_class = obj.storage_class.value
                if storage_class not in storage_class_stats:
                    storage_class_stats[storage_class] = {"count": 0, "size": 0}
                storage_class_stats[storage_class]["count"] += 1
                storage_class_stats[storage_class]["size"] += obj.size

            # 计算平均文件大小
            avg_size = total_size / total_objects if total_objects > 0 else 0

            return {
                "bucket_name": bucket_name,
                "total_objects": total_objects,
                "total_size_bytes": total_size,
                "total_size_gb": total_size / (1024**3),
                "average_size_bytes": avg_size,
                "storage_classes": storage_class_stats,
                "last_updated": datetime.now().isoformat(),
            }

        except Exception as e:
            self.logger.error(f"获取存储统计失败: {e}")
            return {"error": str(e)}

    async def get_archive_statistics(self) -> Dict[str, Any]:
        """获取归档统计信息"""
        try:
            # 统计所有任务
            total_tasks = len(self._archive_tasks)
            completed_tasks = sum(
                1
                for task in self._archive_tasks.values()
                if task.status == ArchiveStatus.COMPLETED
            )
            failed_tasks = sum(
                1
                for task in self._archive_tasks.values()
                if task.status == ArchiveStatus.FAILED
            )
            in_progress_tasks = sum(
                1
                for task in self._archive_tasks.values()
                if task.status == ArchiveStatus.IN_PROGRESS
            )

            # 统计处理的数据量
            total_objects_processed = sum(
                task.objects_processed for task in self._archive_tasks.values()
            )
            total_bytes_processed = sum(
                task.bytes_processed for task in self._archive_tasks.values()
            )

            return {
                "total_tasks": total_tasks,
                "completed_tasks": completed_tasks,
                "failed_tasks": failed_tasks,
                "in_progress_tasks": in_progress_tasks,
                "success_rate": (
                    (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
                ),
                "total_objects_processed": total_objects_processed,
                "total_bytes_processed": total_bytes_processed,
                "total_data_processed_gb": total_bytes_processed / (1024**3),
                "active_policies": len(self._archive_policies),
                "active_lifecycle_rules": sum(
                    len(rules) for rules in self._lifecycle_rules.values()
                ),
                "last_updated": datetime.now().isoformat(),
            }

        except Exception as e:
            self.logger.error(f"获取归档统计失败: {e}")
            return {"error": str(e)}

    # ================== 私有方法 ==================

    def _validate_archive_policy(self, policy: ArchivePolicy) -> bool:
        """验证归档策略有效性"""
        try:
            # 检查基本参数
            if policy.age_days < 1:
                self.logger.error("归档年龄必须大于0天")
                return False

            if policy.priority < 1 or policy.priority > 1000:
                self.logger.error("策略优先级必须在1-1000之间")
                return False

            # 检查操作和目标存储类型的一致性
            if policy.action.value == "transition" and not policy.target_storage_class:
                self.logger.error("转换操作必须指定目标存储类型")
                return False

            return True

        except Exception as e:
            self.logger.error(f"策略验证失败: {e}")
            return False

    async def _apply_lifecycle_rule_to_minio(
        self, bucket_name: str, rule: LifecycleRule
    ) -> None:
        """应用生命周期规则到MinIO"""
        try:
            # 在实际实现中，这里会调用MinIO的生命周期管理API
            # 由于MinIO Python SDK的限制，这里记录规则信息
            self.logger.info(f"应用生命周期规则到MinIO: {bucket_name}/{rule.rule_id}")

            # 实际实现应该:
            # 1. 构造MinIO生命周期配置XML
            # 2. 调用set_bucket_lifecycle API
            # 3. 验证规则是否生效

        except Exception as e:
            self.logger.error(f"应用生命周期规则失败: {e}")
            raise

    async def _remove_lifecycle_rule_from_minio(
        self, bucket_name: str, rule_id: str
    ) -> None:
        """从MinIO移除生命周期规则"""
        try:
            self.logger.info(f"从MinIO移除生命周期规则: {bucket_name}/{rule_id}")

            # 实际实现应该:
            # 1. 获取当前生命周期配置
            # 2. 移除指定规则
            # 3. 更新生命周期配置

        except Exception as e:
            self.logger.error(f"移除生命周期规则失败: {e}")
            raise

    async def _execute_archive_task(self, task: ArchiveTask) -> None:
        """执行归档任务"""
        try:
            self.logger.info(f"开始执行归档任务: {task.task_id}")

            # 获取归档策略
            policy = await self.get_archive_policy(task.policy_name)
            if not policy:
                raise ValueError(f"归档策略不存在: {task.policy_name}")

            # 查询需要归档的对象
            query = ObjectListQuery(
                bucket_name=task.source_bucket,
                prefix=task.source_prefix,
                recursive=True,
                max_keys=10000,
            )
            objects = await self.minio_service.list_objects(query)

            # 筛选符合条件的对象
            now = datetime.now()
            cutoff_date = now - timedelta(days=policy.age_days)

            eligible_objects = [
                obj for obj in objects if obj.last_modified < cutoff_date
            ]

            task.objects_total = len(eligible_objects)

            # 处理每个对象
            for i, obj in enumerate(eligible_objects):
                try:
                    # 执行归档操作
                    if policy.action.value == "transition":
                        await self._transition_object(task, obj, policy)
                    elif policy.action.value == "expiration":
                        await self._expire_object(task, obj)

                    # 更新进度
                    task.objects_processed += 1
                    task.bytes_processed += obj.size
                    task.progress_percentage = (
                        task.objects_processed / task.objects_total
                    ) * 100

                    # 每处理100个对象记录一次进度
                    if (i + 1) % 100 == 0:
                        self.logger.info(
                            f"归档任务进度: {task.task_id} - {task.progress_percentage:.1f}%"
                        )

                except Exception as e:
                    task.error_count += 1
                    task.error_details.append(
                        f"对象{obj.object_name}归档失败: {str(e)}"
                    )

                    if task.error_count > task.max_retries:
                        self.logger.error(
                            f"归档任务失败次数过多，中止任务: {task.task_id}"
                        )
                        task.status = ArchiveStatus.FAILED
                        return

            # 任务完成
            task.status = ArchiveStatus.COMPLETED
            task.completed_time = datetime.now()
            task.progress_percentage = 100.0

            self.logger.info(
                f"归档任务完成: {task.task_id}, 处理对象: {task.objects_processed}"
            )

        except Exception as e:
            task.status = ArchiveStatus.FAILED
            task.error_details.append(f"任务执行失败: {str(e)}")
            self.logger.error(f"归档任务执行失败: {task.task_id} - {e}")

        finally:
            # 清理运行任务记录
            if task.task_id in self._running_tasks:
                del self._running_tasks[task.task_id]

    async def _transition_object(
        self, task: ArchiveTask, obj: ObjectInfo, policy: ArchivePolicy
    ) -> None:
        """转换对象存储类型"""
        try:
            # 如果配置了压缩，先压缩对象
            if policy.compression != CompressionType.NONE:
                await self.compress_object(
                    obj.bucket_name, obj.object_name, policy.compression.value
                )

            # 实际项目中，这里会调用MinIO的存储类型转换API
            self.logger.info(
                f"转换对象存储类型: {obj.object_name} -> {policy.target_storage_class}"
            )

        except Exception as e:
            self.logger.error(f"对象转换失败: {e}")
            raise

    async def _expire_object(self, task: ArchiveTask, obj: ObjectInfo) -> None:
        """过期删除对象"""
        try:
            await self.minio_service.delete_object(obj.bucket_name, obj.object_name)
            self.logger.info(f"过期删除对象: {obj.object_name}")

        except Exception as e:
            self.logger.error(f"过期删除失败: {e}")
            raise
