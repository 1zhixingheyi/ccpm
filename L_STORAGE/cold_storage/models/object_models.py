#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-04
Purpose: MinIO对象存储数据模型定义
Dependencies: pydantic, datetime, minio
Status: Active

Description:
    定义MinIO对象存储相关的数据模型，包括对象信息、存储桶配置、
    元数据管理等核心数据结构，支持TB级文件存储。
"""

import time
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ObjectStorageType(str, Enum):
    """对象存储类型枚举"""

    STANDARD = "STANDARD"  # 标准存储
    INFREQUENT_ACCESS = "IA"  # 低频访问
    GLACIER = "GLACIER"  # 归档存储
    DEEP_ARCHIVE = "DEEP_ARCHIVE"  # 深度归档


class CompressionAlgorithm(str, Enum):
    """压缩算法枚举"""

    NONE = "none"
    GZIP = "gzip"
    LZ4 = "lz4"
    ZSTD = "zstd"
    BROTLI = "brotli"


class ObjectInfo(BaseModel):
    """MinIO对象信息模型"""

    model_config = ConfigDict(
        str_strip_whitespace=True, validate_assignment=True, use_enum_values=True
    )

    bucket_name: str = Field(description="存储桶名称", max_length=63)
    object_name: str = Field(description="对象名称", max_length=1024)
    size: int = Field(description="对象大小(字节)", ge=0)
    etag: str = Field(description="对象ETag", max_length=64)
    content_type: str = Field(
        description="内容类型", default="application/octet-stream"
    )
    last_modified: datetime = Field(description="最后修改时间")
    storage_class: ObjectStorageType = Field(
        description="存储类型", default=ObjectStorageType.STANDARD
    )
    metadata: Dict[str, str] = Field(description="对象元数据", default_factory=dict)
    version_id: Optional[str] = Field(description="版本ID", default=None)

    # 量化系统专用字段
    symbol: Optional[str] = Field(description="股票代码", default=None, max_length=20)
    data_type: Optional[str] = Field(description="数据类型", default=None)
    market_date: Optional[datetime] = Field(description="市场日期", default=None)
    compression: CompressionAlgorithm = Field(
        description="压缩算法", default=CompressionAlgorithm.NONE
    )


class BucketInfo(BaseModel):
    """MinIO存储桶信息模型"""

    model_config = ConfigDict(str_strip_whitespace=True, validate_assignment=True)

    name: str = Field(description="存储桶名称", max_length=63)
    creation_date: datetime = Field(description="创建时间")
    region: str = Field(description="区域", default="us-east-1")
    versioning: bool = Field(description="是否启用版本控制", default=False)
    encryption: bool = Field(description="是否启用加密", default=True)
    lifecycle_enabled: bool = Field(description="是否启用生命周期", default=False)
    object_count: int = Field(description="对象数量", default=0, ge=0)
    total_size: int = Field(description="总大小(字节)", default=0, ge=0)

    # 量化系统专用配置
    data_categories: List[str] = Field(description="数据分类", default_factory=list)
    retention_days: int = Field(description="保留天数", default=365, ge=1)
    auto_archive: bool = Field(description="自动归档", default=True)


class ObjectMetadata(BaseModel):
    """对象元数据模型"""

    model_config = ConfigDict(str_strip_whitespace=True, validate_assignment=True)

    # 基础元数据
    content_encoding: Optional[str] = Field(description="内容编码", default=None)
    content_language: Optional[str] = Field(description="内容语言", default="zh-CN")
    cache_control: Optional[str] = Field(description="缓存控制", default=None)
    expires: Optional[datetime] = Field(description="过期时间", default=None)

    # 业务元数据
    business_type: str = Field(description="业务类型", default="market_data")
    data_source: str = Field(description="数据源", default="unknown")
    processing_status: str = Field(description="处理状态", default="raw")
    quality_score: float = Field(description="质量评分", default=0.0, ge=0.0, le=10.0)

    # 系统元数据
    upload_time: datetime = Field(description="上传时间", default_factory=datetime.now)
    uploader: str = Field(description="上传者", default="system")
    checksum: Optional[str] = Field(description="文件校验和", default=None)
    original_path: Optional[str] = Field(description="原始路径", default=None)

    # 访问统计
    access_count: int = Field(description="访问次数", default=0, ge=0)
    last_access: Optional[datetime] = Field(description="最后访问时间", default=None)

    # 自定义标签
    tags: Dict[str, str] = Field(description="自定义标签", default_factory=dict)


class ObjectOperationResult(BaseModel):
    """对象操作结果模型"""

    model_config = ConfigDict(str_strip_whitespace=True)

    success: bool = Field(description="操作是否成功")
    object_info: Optional[ObjectInfo] = Field(description="对象信息", default=None)
    error_message: Optional[str] = Field(description="错误消息", default=None)
    operation_time: datetime = Field(
        description="操作时间", default_factory=datetime.now
    )
    duration_ms: float = Field(description="操作耗时(毫秒)", ge=0.0)
    bytes_transferred: Optional[int] = Field(
        description="传输字节数", default=None, ge=0
    )


class BucketOperationResult(BaseModel):
    """存储桶操作结果模型"""

    model_config = ConfigDict(str_strip_whitespace=True)

    success: bool = Field(description="操作是否成功")
    bucket_info: Optional[BucketInfo] = Field(description="存储桶信息", default=None)
    error_message: Optional[str] = Field(description="错误消息", default=None)
    operation_time: datetime = Field(
        description="操作时间", default_factory=datetime.now
    )
    duration_ms: float = Field(description="操作耗时(毫秒)", ge=0.0)


class ObjectListQuery(BaseModel):
    """对象列表查询模型"""

    model_config = ConfigDict(str_strip_whitespace=True)

    bucket_name: str = Field(description="存储桶名称")
    prefix: Optional[str] = Field(description="对象前缀", default=None)
    recursive: bool = Field(description="是否递归查询", default=True)
    max_keys: int = Field(description="最大返回数量", default=1000, ge=1, le=10000)
    start_after: Optional[str] = Field(description="起始对象", default=None)

    # 过滤条件
    modified_after: Optional[datetime] = Field(
        description="修改时间筛选(之后)", default=None
    )
    modified_before: Optional[datetime] = Field(
        description="修改时间筛选(之前)", default=None
    )
    size_min: Optional[int] = Field(description="最小文件大小", default=None, ge=0)
    size_max: Optional[int] = Field(description="最大文件大小", default=None, ge=0)
    storage_class: Optional[ObjectStorageType] = Field(
        description="存储类型筛选", default=None
    )


class PresignedUrlRequest(BaseModel):
    """预签名URL请求模型"""

    model_config = ConfigDict(str_strip_whitespace=True)

    bucket_name: str = Field(description="存储桶名称")
    object_name: str = Field(description="对象名称")
    method: str = Field(description="HTTP方法", default="GET")
    expires: int = Field(description="过期时间(秒)", default=3600, ge=1, le=86400)
    extra_query_params: Optional[Dict[str, str]] = Field(
        description="额外查询参数", default=None
    )


class ObjectUploadResult(BaseModel):
    """对象上传结果模型"""

    model_config = ConfigDict(str_strip_whitespace=True)

    success: bool = Field(description="上传是否成功")
    bucket_name: str = Field(description="存储桶名称")
    object_name: str = Field(description="对象名称")
    etag: Optional[str] = Field(description="对象ETag", default=None)
    version_id: Optional[str] = Field(description="版本ID", default=None)
    size: int = Field(description="上传文件大小", ge=0)
    upload_time: datetime = Field(description="上传时间", default_factory=datetime.now)
    duration_ms: float = Field(description="上传耗时(毫秒)", ge=0.0)
    transfer_rate_mbps: float = Field(description="传输速率(MB/s)", ge=0.0)
    error_message: Optional[str] = Field(description="错误消息", default=None)
