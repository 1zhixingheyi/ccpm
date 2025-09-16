#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-21 (兼职Claude-01 Redis专家)
Purpose: 基于数据大小的路由策略 - 智能容量分层存储
Dependencies: asyncio, logging, dataclasses
Status: Production

Description:
    实现基于数据大小的智能路由策略，根据数据体积和存储特性，
    智能选择最适合的存储层。基于Redis专家经验优化小数据路由。

Change History:
- v1.0 (2025-08-29): 初始版本，大小驱动的四层存储智能路由
"""

import asyncio
import logging
import math
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from L_STORAGE.interfaces.storage_interface import StorageLayer
from L_STORAGE.storage_router.interfaces.routing_interface import (
    IRoutingStrategy,
    RoutingContext,
    RoutingDecision,
)
from L_STORAGE.storage_router.models.strategy_models import SizeBasedConfiguration


class DataSizeCategory(Enum):
    """数据大小分类"""

    TINY = "tiny"  # < 1KB
    SMALL = "small"  # 1KB - 1MB
    MEDIUM = "medium"  # 1MB - 100MB
    LARGE = "large"  # 100MB - 1GB
    HUGE = "huge"  # 1GB - 10GB
    MASSIVE = "massive"  # > 10GB


@dataclass
class SizeBasedMetrics:
    """基于大小的度量指标"""

    data_size_bytes: int
    compressed_size_bytes: Optional[int] = None
    compression_ratio: float = 1.0
    estimated_memory_usage: int = 0

    # 存储特性
    is_compressible: bool = True
    requires_streaming: bool = False
    supports_chunking: bool = True

    # 访问特性
    typical_access_size: int = 0  # 典型访问数据量
    partial_access_frequency: float = 0.0  # 部分访问频率

    def get_size_category(self) -> DataSizeCategory:
        """获取数据大小分类"""
        size = self.data_size_bytes

        if size < 1024:  # 1KB
            return DataSizeCategory.TINY
        elif size < 1024 * 1024:  # 1MB
            return DataSizeCategory.SMALL
        elif size < 100 * 1024 * 1024:  # 100MB
            return DataSizeCategory.MEDIUM
        elif size < 1024 * 1024 * 1024:  # 1GB
            return DataSizeCategory.LARGE
        elif size < 10 * 1024 * 1024 * 1024:  # 10GB
            return DataSizeCategory.HUGE
        else:
            return DataSizeCategory.MASSIVE

    def get_size_mb(self) -> float:
        """获取数据大小(MB)"""
        return self.data_size_bytes / (1024 * 1024)

    def get_size_gb(self) -> float:
        """获取数据大小(GB)"""
        return self.data_size_bytes / (1024 * 1024 * 1024)


class SizeBasedRoutingStrategy(IRoutingStrategy):
    """
    基于数据大小的路由策略

    基于Claude-01 Redis专家经验，针对不同数据大小实现最优存储选择：
    - 小数据优先使用Redis高速缓存
    - 大数据智能分层存储和压缩
    - 巨型数据使用对象存储
    """

    def __init__(self, config: SizeBasedConfiguration):
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 存储层容量和性能特征 - 基于Redis专家经验
        self._layer_characteristics = {
            StorageLayer.HOT: {
                "optimal_size_range": (0, 10 * 1024 * 1024),  # 0-10MB (Redis内存限制)
                "max_size_bytes": 100 * 1024 * 1024,  # 100MB硬限制
                "cost_per_mb": 10.0,  # 相对成本
                "access_speed_score": 100,  # 访问速度评分
                "supports_compression": False,  # Redis原生不压缩
                "memory_overhead": 1.5,  # 内存开销倍数
            },
            StorageLayer.WARM: {
                "optimal_size_range": (1024 * 1024, 1024 * 1024 * 1024),  # 1MB-1GB
                "max_size_bytes": 10 * 1024 * 1024 * 1024,  # 10GB
                "cost_per_mb": 3.0,
                "access_speed_score": 85,
                "supports_compression": True,  # ClickHouse压缩
                "memory_overhead": 1.2,
            },
            StorageLayer.COOL: {
                "optimal_size_range": (100 * 1024, 100 * 1024 * 1024),  # 100KB-100MB
                "max_size_bytes": 1024 * 1024 * 1024,  # 1GB
                "cost_per_mb": 2.0,
                "access_speed_score": 70,
                "supports_compression": False,  # MySQL原生存储
                "memory_overhead": 1.3,
            },
            StorageLayer.COLD: {
                "optimal_size_range": (10 * 1024 * 1024, float("inf")),  # 10MB+
                "max_size_bytes": float("inf"),  # 无限制
                "cost_per_mb": 0.5,
                "access_speed_score": 40,
                "supports_compression": True,  # MinIO对象压缩
                "memory_overhead": 1.0,
            },
        }

        # 数据大小分类到存储层的偏好映射
        self._size_layer_preferences = {
            DataSizeCategory.TINY: [
                StorageLayer.HOT,
                StorageLayer.WARM,
                StorageLayer.COOL,
            ],
            DataSizeCategory.SMALL: [
                StorageLayer.HOT,
                StorageLayer.WARM,
                StorageLayer.COOL,
            ],
            DataSizeCategory.MEDIUM: [
                StorageLayer.WARM,
                StorageLayer.COOL,
                StorageLayer.COLD,
            ],
            DataSizeCategory.LARGE: [
                StorageLayer.WARM,
                StorageLayer.COLD,
                StorageLayer.COOL,
            ],
            DataSizeCategory.HUGE: [StorageLayer.COLD, StorageLayer.WARM],
            DataSizeCategory.MASSIVE: [StorageLayer.COLD],
        }

        self.logger.info(f"大小路由策略初始化完成 - 配置: {config}")

    async def calculate_routing_score(
        self, context: RoutingContext, layer: StorageLayer
    ) -> float:
        """
        计算基于数据大小的路由评分

        Args:
            context: 路由上下文
            layer: 目标存储层

        Returns:
            float: 路由评分 (0-100)
        """
        try:
            # 提取大小相关度量
            size_metrics = self._extract_size_metrics(context)

            # 获取数据大小分类
            size_category = size_metrics.get_size_category()

            # 基础评分 - 基于大小分类匹配度
            base_score = self._calculate_size_category_score(size_category, layer)

            # 容量适配性评分
            capacity_score = self._calculate_capacity_score(size_metrics, layer)

            # 成本效率评分
            cost_score = self._calculate_cost_efficiency_score(size_metrics, layer)

            # 性能影响评分
            performance_score = self._calculate_performance_impact_score(
                size_metrics, layer
            )

            # 压缩优化评分
            compression_score = self._calculate_compression_score(size_metrics, layer)

            # 内存使用评分 - Redis专家经验
            memory_score = self._calculate_memory_usage_score(size_metrics, layer)

            # 综合评分计算
            total_score = (
                base_score * 0.25  # 25% 大小分类匹配
                + capacity_score * 0.20  # 20% 容量适配性
                + cost_score * 0.15  # 15% 成本效率
                + performance_score * 0.20  # 20% 性能影响
                + compression_score * 0.10  # 10% 压缩优化
                + memory_score * 0.10  # 10% 内存使用
            )

            # 应用配置策略
            total_score = self._apply_configuration_adjustments(
                total_score, size_metrics, layer
            )

            return max(0, min(100, total_score))

        except Exception as e:
            self.logger.error(f"计算大小路由评分失败: {e}")
            return 50.0  # 默认中等评分

    async def should_trigger_rebalancing(self, context: RoutingContext) -> bool:
        """
        判断是否应该基于大小变化触发重新平衡
        """
        try:
            size_metrics = self._extract_size_metrics(context)
            current_layer = context.metadata.get("current_storage_layer")

            if not current_layer:
                return False

            current_layer = StorageLayer(current_layer)

            # 检查数据是否超出当前层的最大容量限制
            layer_chars = self._layer_characteristics[current_layer]
            if size_metrics.data_size_bytes > layer_chars["max_size_bytes"]:
                self.logger.info(
                    f"数据大小({size_metrics.get_size_mb():.1f}MB) 超出 {current_layer.value} 层限制，"
                    f"触发重新平衡"
                )
                return True

            # 检查是否有更优的存储层选择
            current_score = await self.calculate_routing_score(context, current_layer)

            # 计算所有层的评分，找到最优层
            best_score = 0
            best_layer = current_layer

            for layer in StorageLayer:
                score = await self.calculate_routing_score(context, layer)
                if score > best_score:
                    best_score = score
                    best_layer = layer

            # 如果最优层与当前层不同，且评分差异显著，触发重新平衡
            score_improvement = best_score - current_score
            if best_layer != current_layer and score_improvement > 20:
                self.logger.info(
                    f"发现更优存储层: {current_layer.value}({current_score:.1f}) -> "
                    f"{best_layer.value}({best_score:.1f}), 触发重新平衡"
                )
                return True

            return False

        except Exception as e:
            self.logger.error(f"判断大小重新平衡失败: {e}")
            return False

    def get_strategy_name(self) -> str:
        """获取策略名称"""
        return "SizeBasedStrategy"

    def _extract_size_metrics(self, context: RoutingContext) -> SizeBasedMetrics:
        """提取大小相关度量指标"""
        metadata = context.metadata

        # 从上下文中提取大小信息
        data_size = metadata.get("data_size_bytes", 0)
        if data_size == 0:
            # 尝试从其他字段推断
            data_size = metadata.get("content_length", 0)
            if data_size == 0:
                # 估算大小（基于数据类型）
                data_size = self._estimate_data_size(context)

        compressed_size = metadata.get("compressed_size_bytes")
        compression_ratio = 1.0
        if compressed_size and data_size > 0:
            compression_ratio = data_size / compressed_size

        return SizeBasedMetrics(
            data_size_bytes=data_size,
            compressed_size_bytes=compressed_size,
            compression_ratio=compression_ratio,
            estimated_memory_usage=int(
                data_size * metadata.get("memory_overhead", 1.5)
            ),
            is_compressible=metadata.get("is_compressible", True),
            requires_streaming=metadata.get(
                "requires_streaming", data_size > 100 * 1024 * 1024
            ),
            supports_chunking=metadata.get("supports_chunking", True),
            typical_access_size=metadata.get(
                "typical_access_size", min(data_size, 1024 * 1024)
            ),
            partial_access_frequency=metadata.get("partial_access_frequency", 0.0),
        )

    def _estimate_data_size(self, context: RoutingContext) -> int:
        """估算数据大小"""
        data_type = context.metadata.get("data_type", "unknown")

        # 基于数据类型的大小估算
        size_estimates = {
            "market_tick": 100,  # 市场行情数据，约100字节
            "market_kline": 200,  # K线数据，约200字节
            "order": 500,  # 订单数据，约500字节
            "transaction": 300,  # 交易记录，约300字节
            "strategy_signal": 150,  # 策略信号，约150字节
            "log_entry": 200,  # 日志条目，约200字节
            "config": 1024,  # 配置数据，约1KB
            "backup": 10 * 1024 * 1024,  # 备份数据，约10MB
            "report": 1024 * 1024,  # 报告数据，约1MB
        }

        estimated_size = size_estimates.get(data_type, 1024)  # 默认1KB

        # 考虑数据数量
        record_count = context.metadata.get("record_count", 1)
        total_size = estimated_size * record_count

        return total_size

    def _calculate_size_category_score(
        self, category: DataSizeCategory, layer: StorageLayer
    ) -> float:
        """计算大小分类匹配评分"""
        preferences = self._size_layer_preferences.get(category, [])

        if layer in preferences:
            # 根据偏好顺序给分
            preference_rank = preferences.index(layer)
            if preference_rank == 0:
                return 100.0  # 最优选择
            elif preference_rank == 1:
                return 80.0  # 次优选择
            elif preference_rank == 2:
                return 60.0  # 可接受选择
            else:
                return 40.0  # 勉强可用
        else:
            return 20.0  # 不推荐

    def _calculate_capacity_score(
        self, metrics: SizeBasedMetrics, layer: StorageLayer
    ) -> float:
        """计算容量适配性评分"""
        layer_chars = self._layer_characteristics[layer]
        data_size = metrics.data_size_bytes

        min_size, max_size = layer_chars["optimal_size_range"]

        # 检查是否在最优范围内
        if min_size <= data_size <= max_size:
            return 100.0

        # 检查是否超出硬限制
        if data_size > layer_chars["max_size_bytes"]:
            return 0.0  # 完全不适用

        # 计算与最优范围的偏差
        if data_size < min_size:
            # 数据过小
            ratio = data_size / min_size
            return 60.0 + 30.0 * ratio  # 60-90分
        else:
            # 数据过大但未超限
            ratio = max_size / data_size
            return 40.0 + 40.0 * ratio  # 40-80分

    def _calculate_cost_efficiency_score(
        self, metrics: SizeBasedMetrics, layer: StorageLayer
    ) -> float:
        """计算成本效率评分"""
        layer_chars = self._layer_characteristics[layer]
        cost_per_mb = layer_chars["cost_per_mb"]
        data_size_mb = metrics.get_size_mb()

        # 计算总成本
        total_cost = cost_per_mb * data_size_mb

        # 基于配置的成本敏感度调整评分
        if self.config.cost_optimization_enabled:
            # 成本优先模式
            if cost_per_mb <= 1.0:
                return 100.0
            elif cost_per_mb <= 2.0:
                return 80.0
            elif cost_per_mb <= 5.0:
                return 60.0
            else:
                return 30.0
        else:
            # 平衡模式 - 考虑成本与性能的权衡
            performance_factor = layer_chars["access_speed_score"] / 100.0
            cost_factor = max(0.1, 10.0 / cost_per_mb)  # 成本越低分数越高

            return (performance_factor + cost_factor) * 50.0

    def _calculate_performance_impact_score(
        self, metrics: SizeBasedMetrics, layer: StorageLayer
    ) -> float:
        """计算性能影响评分"""
        layer_chars = self._layer_characteristics[layer]
        data_size_mb = metrics.get_size_mb()

        # 基础性能评分
        base_performance = layer_chars["access_speed_score"]

        # 根据数据大小调整性能影响
        if layer == StorageLayer.HOT:
            # Redis对大数据性能下降明显
            if data_size_mb > 50:
                penalty = min(50, (data_size_mb - 50) * 0.5)
                base_performance -= penalty

        elif layer == StorageLayer.WARM:
            # ClickHouse对中等大小数据性能最佳
            if 1 <= data_size_mb <= 100:
                base_performance += 10  # 性能奖励

        elif layer == StorageLayer.COOL:
            # MySQL对小数据有额外开销
            if data_size_mb < 0.1:
                base_performance -= 20

        # 流式访问需求
        if metrics.requires_streaming and layer == StorageLayer.COLD:
            base_performance += 15  # MinIO支持流式访问

        return max(0, min(100, base_performance))

    def _calculate_compression_score(
        self, metrics: SizeBasedMetrics, layer: StorageLayer
    ) -> float:
        """计算压缩优化评分"""
        layer_chars = self._layer_characteristics[layer]

        if not metrics.is_compressible:
            return 70.0  # 不可压缩数据的基础分

        supports_compression = layer_chars["supports_compression"]

        if supports_compression and metrics.compression_ratio > 1.5:
            # 支持压缩且数据可压缩性好
            compression_benefit = min(30, (metrics.compression_ratio - 1) * 20)
            return 70.0 + compression_benefit
        elif supports_compression:
            return 80.0  # 支持压缩
        else:
            # 不支持压缩但数据可压缩 - 机会成本
            if metrics.compression_ratio > 2.0:
                return 50.0  # 较大机会成本
            else:
                return 65.0  # 一般机会成本

    def _calculate_memory_usage_score(
        self, metrics: SizeBasedMetrics, layer: StorageLayer
    ) -> float:
        """计算内存使用评分 - Redis专家经验优化"""
        layer_chars = self._layer_characteristics[layer]
        memory_overhead = layer_chars["memory_overhead"]
        estimated_memory = metrics.data_size_bytes * memory_overhead

        if layer == StorageLayer.HOT:
            # Redis内存使用评分 - 基于Claude-01专家经验
            memory_mb = estimated_memory / (1024 * 1024)

            if memory_mb < 1:
                return 100.0  # 小数据，Redis最佳
            elif memory_mb < 10:
                return 90.0  # 中小数据，很适合
            elif memory_mb < 50:
                return 70.0  # 中等数据，尚可
            elif memory_mb < 100:
                return 50.0  # 较大数据，需要考虑
            else:
                return 20.0  # 大数据，不推荐

        elif layer == StorageLayer.WARM:
            # ClickHouse内存使用相对灵活
            return 85.0

        elif layer == StorageLayer.COOL:
            # MySQL内存使用中等
            return 75.0

        else:
            # MinIO主要使用磁盘，内存占用小
            return 95.0

    def _apply_configuration_adjustments(
        self, base_score: float, metrics: SizeBasedMetrics, layer: StorageLayer
    ) -> float:
        """应用配置调整"""
        adjusted_score = base_score

        # 小文件优化配置
        if self.config.small_file_optimization and metrics.get_size_mb() < 1:
            if layer == StorageLayer.HOT:
                adjusted_score *= 1.15  # Redis优化小文件
            elif layer == StorageLayer.COOL:
                adjusted_score *= 0.90  # MySQL对小文件不太优化

        # 大文件处理配置
        if self.config.large_file_handling and metrics.get_size_gb() > 1:
            if layer == StorageLayer.COLD:
                adjusted_score *= 1.20  # MinIO优化大文件
            elif layer == StorageLayer.HOT:
                adjusted_score *= 0.70  # Redis不适合大文件

        # 流式处理配置
        if self.config.enable_streaming and metrics.requires_streaming:
            if layer in [StorageLayer.WARM, StorageLayer.COLD]:
                adjusted_score *= 1.10  # 支持流式处理

        return adjusted_score

    def __repr__(self) -> str:
        return f"SizeBasedRoutingStrategy(config={self.config})"
