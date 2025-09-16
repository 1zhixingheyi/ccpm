#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
COLD存储层接口定义模块

定义MinIO对象存储的标准接口，确保与其他存储层
接口一致性和可替换性。
"""

from L_STORAGE.cold_storage.interfaces.archive_interface import IArchiveService
from L_STORAGE.cold_storage.interfaces.object_interface import IObjectStorageService

__all__ = ["IObjectStorageService", "IArchiveService"]
