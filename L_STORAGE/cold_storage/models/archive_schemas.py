#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-04
Purpose: 归档数据结构和策略定义
Dependencies: pydantic, datetime, enum
Status: Active

Description:
    定义MinIO对象存储的归档策略、生命周期管理、数据压缩等核心数据结构，
    支持智能数据分层和自动归档功能。
"""

import time
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, validator

# 导入ObjectStorageType
from L_STORAGE.cold_storage.models.object_models import ObjectStorageType


class CompressionType(str, Enum):
    """压缩类型枚举"""

    NONE = "none"
    GZIP = "gzip"
    LZ4 = "lz4"
    ZSTD = "zstd"
    BROTLI = "brotli"
    SNAPPY = "snappy"


class ArchiveAction(str, Enum):
    """归档操作类型"""

    TRANSITION = "transition"  # 转换存储类型
    EXPIRATION = "expiration"  # 过期删除
    ABORT_UPLOAD = "abort_upload"  # 中止未完成上传
    DELETE_MARKER = "delete_marker"  # 删除标记清理


class ArchiveStatus(str, Enum):
    """归档状态"""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class LifecycleStatus(str, Enum):
    """生命周期状态"""

    ENABLED = "enabled"
    DISABLED = "disabled"
    SUSPENDED = "suspended"


class ArchivePolicy(BaseModel):
    """归档策略模型"""

    model_config = ConfigDict(
        str_strip_whitespace=True, validate_assignment=True, use_enum_values=True
    )

    # 基础配置
    policy_name: str = Field(description="策略名称", max_length=100)
    description: str = Field(description="策略描述", max_length=500)
    enabled: bool = Field(description="是否启用", default=True)
    priority: int = Field(description="优先级", default=100, ge=1, le=1000)

    # 触发条件
    age_days: int = Field(description="文件年龄天数", ge=1, le=36500)  # 最大100年
    size_threshold_gb: Optional[float] = Field(
        description="文件大小阈值(GB)", default=None, ge=0
    )
    access_pattern: Optional[str] = Field(description="访问模式", default=None)

    # 归档行为
    action: ArchiveAction = Field(description="归档操作")
    target_storage_class: Optional[ObjectStorageType] = Field(
        description="目标存储类型", default=None
    )
    compression: CompressionType = Field(
        description="压缩算法", default=CompressionType.ZSTD
    )

    # 业务配置
    data_categories: List[str] = Field(description="适用数据分类", default_factory=list)
    exclude_patterns: List[str] = Field(description="排除模式", default_factory=list)

    # 时间配置
    created_time: datetime = Field(description="创建时间", default_factory=datetime.now)
    last_modified: datetime = Field(
        description="最后修改时间", default_factory=datetime.now
    )

    @validator("target_storage_class")
    def validate_target_storage_class(cls, v, values):
        """验证目标存储类型"""
        if values.get("action") == ArchiveAction.TRANSITION and v is None:
            raise ValueError("转换操作必须指定目标存储类型")
        return v


class RetentionPolicy(BaseModel):
    """数据保留策略模型"""

    model_config = ConfigDict(str_strip_whitespace=True, validate_assignment=True)

    # 基础配置
    policy_name: str = Field(description="策略名称", max_length=100)
    retention_years: int = Field(description="保留年数", ge=1, le=100)
    legal_hold: bool = Field(description="法律保留", default=False)
    compliance_mode: bool = Field(description="合规模式", default=False)

    # 业务配置
    data_type: str = Field(description="数据类型")
    business_importance: str = Field(description="业务重要性", default="normal")
    regulatory_requirement: Optional[str] = Field(description="监管要求", default=None)

    # 自动清理配置
    auto_delete: bool = Field(description="自动删除", default=False)
    delete_confirmation_required: bool = Field(description="删除需要确认", default=True)
    backup_before_delete: bool = Field(description="删除前备份", default=True)


class LifecycleRule(BaseModel):
    """生命周期规则模型"""

    model_config = ConfigDict(
        str_strip_whitespace=True, validate_assignment=True, use_enum_values=True
    )

    # 规则基础信息
    rule_id: str = Field(description="规则ID", max_length=100)
    rule_name: str = Field(description="规则名称", max_length=200)
    status: LifecycleStatus = Field(
        description="规则状态", default=LifecycleStatus.ENABLED
    )

    # 筛选条件
    prefix: Optional[str] = Field(description="对象前缀", default=None)
    tags: Dict[str, str] = Field(description="对象标签", default_factory=dict)

    # 转换规则
    transitions: List[Dict[str, Any]] = Field(
        description="存储类型转换规则", default_factory=list
    )
    expiration: Optional[Dict[str, Any]] = Field(description="过期规则", default=None)

    # 非当前版本管理
    noncurrent_version_transitions: List[Dict[str, Any]] = Field(
        description="非当前版本转换规则", default_factory=list
    )
    noncurrent_version_expiration: Optional[Dict[str, Any]] = Field(
        description="非当前版本过期规则", default=None
    )

    # 未完成上传管理
    abort_incomplete_multipart_upload: Optional[Dict[str, int]] = Field(
        description="中止未完成分片上传", default=None
    )


class ArchiveTask(BaseModel):
    """归档任务模型"""

    model_config = ConfigDict(
        str_strip_whitespace=True, validate_assignment=True, use_enum_values=True
    )

    # 任务基础信息
    task_id: str = Field(description="任务ID", max_length=100)
    task_name: str = Field(description="任务名称", max_length=200)
    policy_name: str = Field(description="关联策略", max_length=100)

    # 任务目标
    source_bucket: str = Field(description="源存储桶")
    source_prefix: Optional[str] = Field(description="源对象前缀", default=None)
    target_bucket: Optional[str] = Field(description="目标存储桶", default=None)
    target_storage_class: Optional[ObjectStorageType] = Field(
        description="目标存储类型", default=None
    )

    # 任务状态
    status: ArchiveStatus = Field(description="任务状态", default=ArchiveStatus.PENDING)
    progress_percentage: float = Field(
        description="进度百分比", default=0.0, ge=0.0, le=100.0
    )
    objects_processed: int = Field(description="已处理对象数", default=0, ge=0)
    objects_total: int = Field(description="总对象数", default=0, ge=0)
    bytes_processed: int = Field(description="已处理字节数", default=0, ge=0)

    # 时间信息
    created_time: datetime = Field(description="创建时间", default_factory=datetime.now)
    started_time: Optional[datetime] = Field(description="开始时间", default=None)
    completed_time: Optional[datetime] = Field(description="完成时间", default=None)
    estimated_completion: Optional[datetime] = Field(
        description="预计完成时间", default=None
    )

    # 错误处理
    error_count: int = Field(description="错误数量", default=0, ge=0)
    error_details: List[str] = Field(description="错误详情", default_factory=list)
    retry_count: int = Field(description="重试次数", default=0, ge=0)
    max_retries: int = Field(description="最大重试次数", default=3, ge=0)


class CompressionStats(BaseModel):
    """压缩统计模型"""

    model_config = ConfigDict(str_strip_whitespace=True)

    algorithm: CompressionType = Field(description="压缩算法")
    original_size: int = Field(description="原始大小", ge=0)
    compressed_size: int = Field(description="压缩后大小", ge=0)
    compression_ratio: float = Field(description="压缩比", ge=0.0, le=1.0)
    compression_time_ms: float = Field(description="压缩耗时(毫秒)", ge=0.0)
    decompression_time_ms: Optional[float] = Field(
        description="解压耗时(毫秒)", default=None, ge=0.0
    )

    @property
    def space_saved_bytes(self) -> int:
        """节省的空间(字节)"""
        return self.original_size - self.compressed_size

    @property
    def space_saved_percentage(self) -> float:
        """节省空间百分比"""
        if self.original_size == 0:
            return 0.0
        return (self.space_saved_bytes / self.original_size) * 100.0
