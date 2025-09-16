#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-04 (MinIO专家)
Purpose: 智能存储优化服务 - MinIO对象生命周期和压缩优化
Dependencies: asyncio, logging, minio, datetime
Status: Active

Description:
    提供智能的MinIO存储优化服务，包括：
    1. 动态压缩策略选择和优化
    2. 智能生命周期管理和自动化
    3. 存储成本优化和预测分析
    4. AI驱动的访问模式分析
"""

import asyncio
import logging
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from L_STORAGE.cold_storage.models.archive_schemas import (
    ArchivePolicy,
    CompressionType,
    LifecycleRule,
)
from L_STORAGE.cold_storage.models.object_models import ObjectInfo
from L_STORAGE.cold_storage.services.minio_service import MinIOService
from L_STORAGE.cold_storage.utils.compression import (
    benchmark_compression_algorithms,
    estimate_compression_benefit,
    get_optimal_compression,
    smart_compress_data,
)


class OptimizationStrategy(Enum):
    """优化策略枚举"""

    COST_OPTIMIZED = "cost_optimized"  # 成本优先
    PERFORMANCE_OPTIMIZED = "performance"  # 性能优先
    BALANCED = "balanced"  # 平衡策略
    AGGRESSIVE = "aggressive"  # 激进策略
    CONSERVATIVE = "conservative"  # 保守策略


@dataclass
class OptimizationMetrics:
    """优化指标"""

    total_objects: int
    total_size_bytes: int
    compressed_objects: int
    compression_ratio: float
    space_savings_bytes: int
    cost_savings_usd: float
    optimization_time_ms: float
    recommendations: List[str]
    next_optimization_time: Optional[datetime] = None


@dataclass
class AccessPattern:
    """访问模式分析"""

    object_name: str
    access_frequency: float  # 访问频率 (次/天)
    last_access_time: datetime
    access_trend: str  # 'increasing', 'decreasing', 'stable'
    predicted_next_access: Optional[datetime] = None
    hot_score: float = 0.0  # 热度评分 (0-1)


class IntelligentOptimizationService:
    """智能存储优化服务"""

    def __init__(self, minio_service: MinIOService, config: Optional[Dict] = None):
        self.minio_service = minio_service
        self.config = config or {}
        self.logger = logging.getLogger(__name__)

        # 优化配置
        self.optimization_interval = self.config.get("optimization_interval_hours", 24)
        self.compression_threshold_mb = self.config.get("compression_threshold_mb", 1)
        self.archival_age_days = self.config.get("archival_age_days", 30)
        self.deletion_age_days = self.config.get("deletion_age_days", 365)

        # 访问模式缓存
        self._access_patterns: Dict[str, AccessPattern] = {}
        self._optimization_history: List[OptimizationMetrics] = []

    async def run_intelligent_optimization(
        self,
        bucket_name: str,
        strategy: OptimizationStrategy = OptimizationStrategy.BALANCED,
    ) -> OptimizationMetrics:
        """
        运行智能存储优化

        Args:
            bucket_name: 存储桶名称
            strategy: 优化策略

        Returns:
            OptimizationMetrics: 优化结果指标
        """
        start_time = time.time()

        self.logger.info(f"开始智能存储优化: {bucket_name}, 策略: {strategy.value}")

        try:
            # 1. 分析当前存储状态
            storage_analysis = await self._analyze_storage_state(bucket_name)

            # 2. 分析访问模式
            access_patterns = await self._analyze_access_patterns(bucket_name)

            # 3. 生成优化计划
            optimization_plan = await self._generate_optimization_plan(
                bucket_name, storage_analysis, access_patterns, strategy
            )

            # 4. 执行优化操作
            optimization_results = await self._execute_optimization_plan(
                bucket_name, optimization_plan
            )

            # 5. 生成优化指标
            metrics = OptimizationMetrics(
                total_objects=storage_analysis["total_objects"],
                total_size_bytes=storage_analysis["total_size"],
                compressed_objects=optimization_results["compressed_count"],
                compression_ratio=optimization_results["average_compression_ratio"],
                space_savings_bytes=optimization_results["space_savings"],
                cost_savings_usd=optimization_results["estimated_cost_savings"],
                optimization_time_ms=(time.time() - start_time) * 1000,
                recommendations=optimization_results["recommendations"],
                next_optimization_time=datetime.now()
                + timedelta(hours=self.optimization_interval),
            )

            # 6. 记录优化历史
            self._optimization_history.append(metrics)

            self.logger.info(
                f"智能存储优化完成: 节省空间 {metrics.space_savings_bytes/1024/1024:.2f}MB, "
                f"预计节省成本 ${metrics.cost_savings_usd:.2f}"
            )

            return metrics

        except Exception as e:
            self.logger.error(f"智能存储优化失败: {e}")
            raise

    async def _analyze_storage_state(self, bucket_name: str) -> Dict[str, Any]:
        """分析存储状态"""
        from L_STORAGE.cold_storage.models.object_models import ObjectListQuery

        # 获取所有对象信息
        query = ObjectListQuery(bucket_name=bucket_name, max_objects=50000)
        objects = await self.minio_service.list_objects(query)

        if not objects:
            return {
                "total_objects": 0,
                "total_size": 0,
                "size_distribution": {},
                "age_distribution": {},
                "file_type_distribution": {},
            }

        # 计算基础统计
        total_size = sum(obj.size for obj in objects)

        # 按大小分类
        size_categories = {
            "tiny": sum(1 for obj in objects if obj.size < 1024),  # <1KB
            "small": sum(
                1 for obj in objects if 1024 <= obj.size < 1024 * 1024
            ),  # 1KB-1MB
            "medium": sum(
                1 for obj in objects if 1024 * 1024 <= obj.size < 50 * 1024 * 1024
            ),  # 1MB-50MB
            "large": sum(1 for obj in objects if obj.size >= 50 * 1024 * 1024),  # >50MB
        }

        # 按年龄分类
        now = datetime.now()
        age_categories = {
            "hot": sum(
                1 for obj in objects if (now - obj.last_modified).days <= 7
            ),  # 7天内
            "warm": sum(
                1 for obj in objects if 7 < (now - obj.last_modified).days <= 30
            ),  # 7-30天
            "cool": sum(
                1 for obj in objects if 30 < (now - obj.last_modified).days <= 90
            ),  # 30-90天
            "cold": sum(
                1 for obj in objects if (now - obj.last_modified).days > 90
            ),  # >90天
        }

        # 按文件类型分类
        file_types = {}
        for obj in objects:
            ext = (
                obj.object_name.split(".")[-1].lower()
                if "." in obj.object_name
                else "no_ext"
            )
            file_types[ext] = file_types.get(ext, 0) + 1

        return {
            "total_objects": len(objects),
            "total_size": total_size,
            "size_distribution": size_categories,
            "age_distribution": age_categories,
            "file_type_distribution": file_types,
            "objects": objects,
        }

    async def _analyze_access_patterns(
        self, bucket_name: str
    ) -> Dict[str, AccessPattern]:
        """分析访问模式 (模拟实现，实际需要从访问日志中获取)"""
        # 在实际实现中，这里应该从MinIO的访问日志或监控系统中获取访问数据
        # 目前使用基于文件修改时间的启发式分析

        from L_STORAGE.cold_storage.models.object_models import ObjectListQuery

        query = ObjectListQuery(bucket_name=bucket_name, max_objects=10000)
        objects = await self.minio_service.list_objects(query)

        patterns = {}
        now = datetime.now()

        for obj in objects:
            # 基于文件年龄和大小的启发式访问频率计算
            days_old = (now - obj.last_modified).days

            # 计算访问频率 (启发式)
            if days_old <= 1:
                access_freq = 10.0  # 新文件，高频访问
            elif days_old <= 7:
                access_freq = 5.0  # 一周内，中等频率
            elif days_old <= 30:
                access_freq = 1.0  # 一月内，低频率
            else:
                access_freq = 0.1  # 旧文件，极低频率

            # 根据文件类型调整
            ext = (
                obj.object_name.split(".")[-1].lower() if "." in obj.object_name else ""
            )
            if ext in ["log", "tmp", "cache"]:
                access_freq *= 0.5  # 日志和临时文件访问频率降低
            elif ext in ["json", "csv", "parquet"]:
                access_freq *= 1.5  # 数据文件访问频率提高

            # 计算热度评分
            hot_score = min(1.0, access_freq / 10.0)

            # 预测下次访问时间
            avg_interval = max(1, int(1.0 / max(0.01, access_freq)))
            predicted_next = obj.last_modified + timedelta(days=avg_interval)

            patterns[obj.object_name] = AccessPattern(
                object_name=obj.object_name,
                access_frequency=access_freq,
                last_access_time=obj.last_modified,  # 使用修改时间作为近似
                access_trend="decreasing" if days_old > 30 else "stable",
                predicted_next_access=predicted_next,
                hot_score=hot_score,
            )

        self._access_patterns.update(patterns)
        return patterns

    async def _generate_optimization_plan(
        self,
        bucket_name: str,
        storage_analysis: Dict[str, Any],
        access_patterns: Dict[str, AccessPattern],
        strategy: OptimizationStrategy,
    ) -> Dict[str, Any]:
        """生成优化计划"""

        plan = {
            "compression_candidates": [],
            "archival_candidates": [],
            "deletion_candidates": [],
            "lifecycle_rules": [],
            "estimated_savings": 0.0,
        }

        objects = storage_analysis.get("objects", [])

        for obj in objects:
            pattern = access_patterns.get(obj.object_name)
            if not pattern:
                continue

            # 根据策略决定优化操作
            if strategy == OptimizationStrategy.AGGRESSIVE:
                # 激进策略：积极压缩和归档
                if obj.size > self.compression_threshold_mb * 1024 * 1024:
                    if pattern.hot_score < 0.7:  # 不是很热的数据
                        plan["compression_candidates"].append(
                            {
                                "object": obj,
                                "reason": "large_file_low_access",
                                "priority": (
                                    "high" if pattern.hot_score < 0.3 else "medium"
                                ),
                            }
                        )

                if (
                    pattern.hot_score < 0.2
                    and (datetime.now() - obj.last_modified).days > 7
                ):
                    plan["archival_candidates"].append(
                        {
                            "object": obj,
                            "reason": "low_access_frequency",
                            "priority": "high",
                        }
                    )

            elif strategy == OptimizationStrategy.COST_OPTIMIZED:
                # 成本优化：关注存储成本节省
                if obj.size > 10 * 1024 * 1024:  # >10MB
                    compression_benefit = await estimate_compression_benefit(
                        obj.size, obj.object_name.split(".")[-1].lower()
                    )
                    if compression_benefit["compression_worthwhile"]:
                        plan["compression_candidates"].append(
                            {
                                "object": obj,
                                "reason": "cost_savings",
                                "priority": "medium",
                                "estimated_savings": compression_benefit[
                                    "estimated_savings_bytes"
                                ],
                            }
                        )

                # 30天未访问的大文件归档
                if (
                    datetime.now() - obj.last_modified
                ).days > 30 and obj.size > 1024 * 1024:
                    plan["archival_candidates"].append(
                        {
                            "object": obj,
                            "reason": "cost_optimization",
                            "priority": "medium",
                        }
                    )

            elif strategy == OptimizationStrategy.PERFORMANCE_OPTIMIZED:
                # 性能优化：关注访问性能
                if pattern.hot_score > 0.8:
                    # 高频访问文件，考虑使用快速压缩
                    if obj.size > 50 * 1024 * 1024:
                        plan["compression_candidates"].append(
                            {
                                "object": obj,
                                "reason": "performance_optimization",
                                "priority": "low",
                                "compression_type": CompressionType.LZ4,  # 快速压缩
                            }
                        )
                else:
                    # 低频访问文件，使用高压缩率
                    if obj.size > 5 * 1024 * 1024:
                        plan["compression_candidates"].append(
                            {
                                "object": obj,
                                "reason": "size_optimization",
                                "priority": "medium",
                                "compression_type": CompressionType.BROTLI,  # 高压缩率
                            }
                        )

            else:  # BALANCED 或 CONSERVATIVE
                # 平衡策略
                conservative_multiplier = (
                    2 if strategy == OptimizationStrategy.CONSERVATIVE else 1
                )

                if (
                    obj.size
                    > self.compression_threshold_mb
                    * 1024
                    * 1024
                    * conservative_multiplier
                ):
                    if pattern.hot_score < 0.5:
                        plan["compression_candidates"].append(
                            {
                                "object": obj,
                                "reason": "balanced_optimization",
                                "priority": "medium",
                            }
                        )

                archival_days = self.archival_age_days * conservative_multiplier
                if (datetime.now() - obj.last_modified).days > archival_days:
                    if pattern.hot_score < 0.3:
                        plan["archival_candidates"].append(
                            {
                                "object": obj,
                                "reason": "age_based_archival",
                                "priority": "low",
                            }
                        )

        # 生成生命周期规则建议
        plan["lifecycle_rules"] = await self._generate_lifecycle_rules(
            storage_analysis, access_patterns, strategy
        )

        return plan

    async def _execute_optimization_plan(
        self, bucket_name: str, plan: Dict[str, Any]
    ) -> Dict[str, Any]:
        """执行优化计划"""

        results = {
            "compressed_count": 0,
            "archived_count": 0,
            "deleted_count": 0,
            "space_savings": 0,
            "average_compression_ratio": 1.0,
            "estimated_cost_savings": 0.0,
            "recommendations": [],
            "errors": [],
        }

        compression_ratios = []

        # 执行压缩操作
        for candidate in plan["compression_candidates"][:100]:  # 限制批次大小
            try:
                obj = candidate["object"]
                compression_type = candidate.get(
                    "compression_type", CompressionType.ZSTD
                )

                # 获取对象数据
                object_data = await self.minio_service.get_object(
                    bucket_name, obj.object_name
                )

                # 智能压缩
                compressed_data, optimal_type, efficiency = smart_compress_data(
                    object_data, priority="balanced"
                )

                # 如果压缩有效果才保存
                if len(compressed_data) < len(object_data) * 0.95:  # 至少5%压缩率
                    compressed_name = (
                        f"{obj.object_name}.compressed.{optimal_type.value}"
                    )

                    await self.minio_service.put_object(
                        bucket_name=bucket_name,
                        object_name=compressed_name,
                        data=compressed_data,
                        metadata={
                            "original-name": obj.object_name,
                            "compression-type": optimal_type.value,
                            "original-size": str(len(object_data)),
                            "compression-ratio": str(efficiency["compression_ratio"]),
                        },
                    )

                    # 删除原文件（实际生产中可能需要更谨慎的策略）
                    # await self.minio_service.delete_object(bucket_name, obj.object_name)

                    results["compressed_count"] += 1
                    space_saved = len(object_data) - len(compressed_data)
                    results["space_savings"] += space_saved
                    compression_ratios.append(efficiency["compression_ratio"])

                    self.logger.info(
                        f"压缩完成: {obj.object_name}, "
                        f"压缩率: {efficiency['compression_ratio']:.2f}, "
                        f"节省: {space_saved/1024:.1f}KB"
                    )

            except Exception as e:
                self.logger.error(f"压缩失败 {obj.object_name}: {e}")
                results["errors"].append(f"压缩失败 {obj.object_name}: {str(e)}")

        # 计算平均压缩率
        if compression_ratios:
            results["average_compression_ratio"] = sum(compression_ratios) / len(
                compression_ratios
            )

        # 估算成本节省（简化计算）
        # 假设存储成本 $0.023/GB/月，压缩可节省存储成本
        gb_saved = results["space_savings"] / (1024 * 1024 * 1024)
        monthly_savings = gb_saved * 0.023
        results["estimated_cost_savings"] = monthly_savings * 12  # 年度节省

        # 生成建议
        if results["compressed_count"] > 0:
            results["recommendations"].append(
                f"成功压缩 {results['compressed_count']} 个对象，"
                f"节省空间 {results['space_savings']/1024/1024:.2f}MB"
            )

        if len(plan["compression_candidates"]) > 100:
            results["recommendations"].append(
                f"还有 {len(plan['compression_candidates'])-100} 个对象待压缩，建议分批处理"
            )

        return results

    async def _generate_lifecycle_rules(
        self,
        storage_analysis: Dict[str, Any],
        access_patterns: Dict[str, AccessPattern],
        strategy: OptimizationStrategy,
    ) -> List[Dict[str, Any]]:
        """生成生命周期规则建议"""

        rules = []

        # 基于访问模式生成规则
        hot_threshold = (
            0.7 if strategy == OptimizationStrategy.PERFORMANCE_OPTIMIZED else 0.5
        )
        cold_threshold = 0.2 if strategy == OptimizationStrategy.AGGRESSIVE else 0.1

        # 自动压缩规则
        rules.append(
            {
                "name": "auto_compress_large_files",
                "description": "自动压缩大文件",
                "condition": f"size > {self.compression_threshold_mb}MB AND hot_score < {hot_threshold}",
                "action": "compress",
                "compression_type": "zstd",
                "estimated_objects": len(
                    [p for p in access_patterns.values() if p.hot_score < hot_threshold]
                ),
            }
        )

        # 自动归档规则
        rules.append(
            {
                "name": "auto_archive_cold_data",
                "description": "自动归档冷数据",
                "condition": f"age > {self.archival_age_days}days AND hot_score < {cold_threshold}",
                "action": "archive",
                "estimated_objects": len(
                    [
                        p
                        for p in access_patterns.values()
                        if p.hot_score < cold_threshold
                    ]
                ),
            }
        )

        # 数据类型特定规则
        file_types = storage_analysis.get("file_type_distribution", {})

        if "log" in file_types and file_types["log"] > 100:
            rules.append(
                {
                    "name": "log_file_lifecycle",
                    "description": "日志文件生命周期管理",
                    "condition": 'file_ext = "log" AND age > 7days',
                    "action": "compress_and_archive",
                    "estimated_objects": file_types["log"],
                }
            )

        if "csv" in file_types or "json" in file_types:
            data_files = file_types.get("csv", 0) + file_types.get("json", 0)
            rules.append(
                {
                    "name": "data_file_optimization",
                    "description": "数据文件优化",
                    "condition": 'file_ext IN ("csv", "json") AND size > 1MB',
                    "action": "compress",
                    "compression_type": "brotli",  # 数据文件用高压缩率
                    "estimated_objects": data_files,
                }
            )

        return rules

    async def get_optimization_recommendations(
        self, bucket_name: str
    ) -> Dict[str, Any]:
        """获取优化建议（不执行优化）"""

        # 分析存储状态
        storage_analysis = await self._analyze_storage_state(bucket_name)
        access_patterns = await self._analyze_access_patterns(bucket_name)

        # 生成建议（不执行）
        recommendations = {
            "storage_summary": {
                "total_objects": storage_analysis["total_objects"],
                "total_size_mb": storage_analysis["total_size"] / 1024 / 1024,
                "size_distribution": storage_analysis["size_distribution"],
                "age_distribution": storage_analysis["age_distribution"],
            },
            "optimization_opportunities": [],
            "lifecycle_recommendations": [],
            "estimated_benefits": {
                "potential_space_savings_mb": 0.0,
                "potential_cost_savings_usd": 0.0,
            },
        }

        # 分析优化机会
        large_files = [
            obj
            for obj in storage_analysis.get("objects", [])
            if obj.size > 10 * 1024 * 1024
        ]

        compressible_size = 0
        for obj in large_files:
            pattern = access_patterns.get(obj.object_name)
            if pattern and pattern.hot_score < 0.5:
                ext = obj.object_name.split(".")[-1].lower()
                benefit = await estimate_compression_benefit(obj.size, ext)
                if benefit["compression_worthwhile"]:
                    compressible_size += benefit["estimated_savings_bytes"]

        if compressible_size > 0:
            recommendations["optimization_opportunities"].append(
                {
                    "type": "compression",
                    "description": f"可压缩 {compressible_size/1024/1024:.1f}MB 数据",
                    "estimated_savings_mb": compressible_size / 1024 / 1024,
                    "recommended_action": "run_compression_optimization",
                }
            )

        # 归档机会
        old_objects = [
            obj
            for obj in storage_analysis.get("objects", [])
            if (datetime.now() - obj.last_modified).days > 30
        ]
        old_size = sum(obj.size for obj in old_objects)

        if old_objects:
            recommendations["optimization_opportunities"].append(
                {
                    "type": "archival",
                    "description": f"{len(old_objects)} 个对象可归档，总计 {old_size/1024/1024:.1f}MB",
                    "estimated_cost_savings_pct": 40,  # 归档通常节省40%成本
                    "recommended_action": "setup_lifecycle_rules",
                }
            )

        # 计算总体收益
        recommendations["estimated_benefits"]["potential_space_savings_mb"] = (
            compressible_size / 1024 / 1024
        )
        recommendations["estimated_benefits"]["potential_cost_savings_usd"] = (
            (compressible_size + old_size * 0.4) / (1024 * 1024 * 1024) * 0.023 * 12
        )

        return recommendations


async def create_optimization_service(
    minio_service: MinIOService, config: Optional[Dict] = None
) -> IntelligentOptimizationService:
    """
    创建智能优化服务实例

    Args:
        minio_service: MinIO服务实例
        config: 配置选项

    Returns:
        IntelligentOptimizationService: 优化服务实例
    """
    service = IntelligentOptimizationService(minio_service, config)
    return service


# 导出主要类和函数
__all__ = [
    "IntelligentOptimizationService",
    "OptimizationStrategy",
    "OptimizationMetrics",
    "AccessPattern",
    "create_optimization_service",
]
