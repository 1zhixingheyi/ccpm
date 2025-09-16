#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
COLD存储层工具函数模块

提供MinIO操作的工具函数，包括连接检查、
URL生成、数据压缩等辅助功能。
"""

from L_STORAGE.cold_storage.utils.compression import (
    compress_data,
    decompress_data,
    get_optimal_compression,
)
from L_STORAGE.cold_storage.utils.minio_utils import (
    generate_presigned_url,
    minio_bucket_exists,
    minio_object_exists,
)

__all__ = [
    "minio_bucket_exists",
    "minio_object_exists",
    "generate_presigned_url",
    "compress_data",
    "decompress_data",
    "get_optimal_compression",
]
