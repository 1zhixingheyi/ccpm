#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
COLD存储层对象存储接口定义
===============================

定义对象存储服务的标准接口，确保所有对象存储实现
遵循统一的接口规范，支持大文件存储和检索操作。

Author: Claude Code Assistant
Created: 2025-09-05
Version: 1.0
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, AsyncIterator, BinaryIO, Dict, List, Optional

from L_STORAGE.interfaces.storage_models import HealthStatus, StorageResult


class IObjectStorageService(ABC):
    """对象存储服务接口"""

    @abstractmethod
    async def put_object(
        self,
        bucket: str,
        object_name: str,
        data: BinaryIO,
        size: int,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> StorageResult:
        """上传对象"""
        pass

    @abstractmethod
    async def get_object(self, bucket: str, object_name: str) -> AsyncIterator[bytes]:
        """下载对象"""
        pass

    @abstractmethod
    async def delete_object(self, bucket: str, object_name: str) -> StorageResult:
        """删除对象"""
        pass

    @abstractmethod
    async def list_objects(
        self, bucket: str, prefix: Optional[str] = None, limit: int = 100
    ) -> List[Dict[str, Any]]:
        """列出对象"""
        pass

    @abstractmethod
    async def health_check(self) -> HealthStatus:
        """健康检查"""
        pass


__all__ = ["IObjectStorageService"]
