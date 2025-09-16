#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
COLD存储层服务模块

提供MinIO对象存储的核心服务，包括对象操作、
归档管理和生命周期管理等企业级功能。
"""

from L_STORAGE.cold_storage.services.archive_manager import ArchiveManager
from L_STORAGE.cold_storage.services.intelligent_optimization import (
    IntelligentOptimizationService,
    OptimizationMetrics,
    OptimizationStrategy,
    create_optimization_service,
)
from L_STORAGE.cold_storage.services.lifecycle_manager import LifecycleManager
from L_STORAGE.cold_storage.services.minio_service import MinIOService

__all__ = [
    "MinIOService",
    "ArchiveManager",
    "LifecycleManager",
    "IntelligentOptimizationService",
    "OptimizationStrategy",
    "OptimizationMetrics",
    "create_optimization_service",
]
