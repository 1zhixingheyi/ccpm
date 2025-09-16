#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
COLD存储层数据模型模块

提供MinIO对象存储相关的数据模型定义，包括对象信息、
存储桶配置、归档策略等核心数据结构。
"""

from L_STORAGE.cold_storage.models.archive_schemas import (
    ArchivePolicy,
    CompressionType,
    RetentionPolicy,
)
from L_STORAGE.cold_storage.models.object_models import (
    BucketInfo,
    ObjectInfo,
    ObjectMetadata,
)

__all__ = [
    "ObjectInfo",
    "BucketInfo",
    "ObjectMetadata",
    "ArchivePolicy",
    "CompressionType",
    "RetentionPolicy",
]
