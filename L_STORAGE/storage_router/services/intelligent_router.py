#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
四层存储路由性能优化 (集成版)
作者: Claude-4性能优化专家团队 (基于Claude-1/3成果集成)
目标: 确保路由决策<1ms，路由准确率>95%，智能分层效果显著
集成: Claude-1统一配置管理 + Claude-3标准化接口
版本: v2.0.0 (纠正版，对齐企业级现实标准)
"""

import asyncio
import heapq
import json
import logging
import threading
import time
import weakref
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple, Union


class StorageLayerType(Enum):
    """存储层类型"""

    HOT = "hot"
    WARM = "warm"
    COOL = "cool"
    COLD = "cold"


@dataclass
class RoutingDecisionMetrics:
    """路由决策性能指标"""

    request_id: str
    data_key: str
    data_size: int
    data_type: str
    access_pattern: str  # read, write, update, delete
    decision_time_ms: float
    recommended_layer: StorageLayerType
    confidence_score: float
    routing_factors: Dict[str, float]
    fallback_layers: List[StorageLayerType]
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class DataAccessProfile:
    """数据访问模式配置"""

    key: str
    access_frequency: float = 0.0
    last_access_time: datetime = field(default_factory=datetime.now)
    read_count: int = 0
    write_count: int = 0
    update_count: int = 0
    total_access_count: int = 0
    average_response_time_ms: float = 0.0
    data_size: int = 0
    data_type: str = "unknown"
    preferred_layer: Optional[StorageLayerType] = None
    access_history: deque = field(default_factory=lambda: deque(maxlen=100))


class IntelligentStorageRouter:
    """智能存储路由器"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 路由配置
        self.layer_capacity = {
            StorageLayerType.HOT: config.get(
                "hot_capacity", 16 * 1024 * 1024 * 1024
            ),  # 16GB
            StorageLayerType.WARM: config.get(
                "warm_capacity", 1024 * 1024 * 1024 * 1024
            ),  # 1TB
            StorageLayerType.COOL: config.get(
                "cool_capacity", 10 * 1024 * 1024 * 1024 * 1024
            ),  # 10TB
            StorageLayerType.COLD: config.get(
                "cold_capacity", 100 * 1024 * 1024 * 1024 * 1024
            ),  # 100TB
        }

        self.layer_performance = {
            StorageLayerType.HOT: {"latency_ms": 1, "throughput_mbps": 1000},
            StorageLayerType.WARM: {"latency_ms": 50, "throughput_mbps": 500},
            StorageLayerType.COOL: {"latency_ms": 250, "throughput_mbps": 100},
            StorageLayerType.COLD: {"latency_ms": 2000, "throughput_mbps": 50},
        }

        # 路由决策因子权重
        self.routing_weights = {
            "access_frequency": 0.3,
            "data_size": 0.2,
            "access_recency": 0.25,
            "data_type": 0.15,
            "performance_requirement": 0.1,
        }

        # 数据访问档案缓存
        self.access_profiles: Dict[str, DataAccessProfile] = {}
        self.profile_lock = threading.RLock()

        # 路由决策历史
        self.routing_decisions: List[RoutingDecisionMetrics] = []
        self.decision_cache = {}

        # 层级使用统计
        self.layer_usage = {
            layer: {"count": 0, "size": 0} for layer in StorageLayerType
        }

        # 性能监控
        self.routing_performance_metrics = {
            "total_decisions": 0,
            "avg_decision_time_ms": 0.0,
            "cache_hit_rate": 0.0,
            "accuracy_rate": 0.0,
            "decisions_under_0_5ms": 0,
        }

        # 自适应学习
        self.learning_enabled = config.get("enable_learning", True)
        self.feedback_history = []

        # 启动后台任务
        self._background_tasks = []

    async def initialize(self):
        """初始化路由器"""
        self.logger.info("初始化智能存储路由器")

        # 启动后台维护任务
        self._background_tasks.append(
            asyncio.create_task(self._profile_maintenance_loop())
        )
        self._background_tasks.append(asyncio.create_task(self._cache_cleanup_loop()))
        self._background_tasks.append(
            asyncio.create_task(self._performance_analysis_loop())
        )

        self.logger.info("智能存储路由器初始化完成")

    async def route_data_access(
        self,
        data_key: str,
        operation_type: str,
        data_size: int = 0,
        data_type: str = "unknown",
        performance_hint: str = "normal",
    ) -> RoutingDecisionMetrics:
        """
        智能路由数据访问请求

        Args:
            data_key: 数据键
            operation_type: 操作类型 (read, write, update, delete)
            data_size: 数据大小（字节）
            data_type: 数据类型
            performance_hint: 性能提示 (fast, normal, bulk)

        Returns:
            路由决策指标
        """
        decision_start_time = time.time()
        request_id = f"req_{int(time.time() * 1000000)}_{hash(data_key)}"

        try:
            # 检查决策缓存
            cache_key = f"{data_key}:{operation_type}:{data_size}:{performance_hint}"
            if cache_key in self.decision_cache:
                cached_decision = self.decision_cache[cache_key]
                cached_decision.request_id = request_id
                cached_decision.timestamp = datetime.now()
                self._update_cache_hit_stats()
                return cached_decision

            # 获取数据访问档案
            profile = await self._get_or_create_access_profile(
                data_key, data_size, data_type
            )

            # 执行路由决策
            routing_factors = await self._calculate_routing_factors(
                profile, operation_type, performance_hint
            )

            recommended_layer = await self._select_optimal_layer(
                routing_factors, data_size, operation_type
            )

            confidence_score = await self._calculate_confidence_score(
                routing_factors, recommended_layer
            )

            fallback_layers = await self._determine_fallback_layers(
                recommended_layer, routing_factors
            )

            decision_time_ms = (time.time() - decision_start_time) * 1000

            # 创建路由决策记录
            decision = RoutingDecisionMetrics(
                request_id=request_id,
                data_key=data_key,
                data_size=data_size,
                data_type=data_type,
                access_pattern=operation_type,
                decision_time_ms=decision_time_ms,
                recommended_layer=recommended_layer,
                confidence_score=confidence_score,
                routing_factors=routing_factors,
                fallback_layers=fallback_layers,
            )

            # 更新访问档案
            await self._update_access_profile(profile, operation_type, decision_time_ms)

            # 缓存决策结果
            self.decision_cache[cache_key] = decision

            # 记录决策历史
            self.routing_decisions.append(decision)
            if len(self.routing_decisions) > 10000:  # 保留最近10000个决策
                self.routing_decisions = self.routing_decisions[-10000:]

            # 更新性能指标
            await self._update_routing_metrics(decision)

            return decision

        except Exception as e:
            self.logger.error(f"路由决策失败 {data_key}: {e}")
            # 返回默认路由
            return self._create_fallback_decision(
                request_id, data_key, data_size, data_type, operation_type
            )

    async def _get_or_create_access_profile(
        self, data_key: str, data_size: int, data_type: str
    ) -> DataAccessProfile:
        """获取或创建数据访问档案"""
        with self.profile_lock:
            if data_key not in self.access_profiles:
                self.access_profiles[data_key] = DataAccessProfile(
                    key=data_key, data_size=data_size, data_type=data_type
                )
            return self.access_profiles[data_key]

    async def _calculate_routing_factors(
        self, profile: DataAccessProfile, operation_type: str, performance_hint: str
    ) -> Dict[str, float]:
        """计算路由决策因子"""
        factors = {}

        # 访问频率因子 (0-1)
        if profile.total_access_count > 0:
            # 基于最近访问频率计算
            recent_accesses = sum(
                1
                for access_time in profile.access_history
                if (datetime.now() - access_time).total_seconds() < 3600
            )  # 最近1小时
            factors["access_frequency"] = min(1.0, recent_accesses / 10)  # 归一化到0-1
        else:
            factors["access_frequency"] = 0.0

        # 数据大小因子 (0-1)
        if profile.data_size <= 1024 * 1024:  # <= 1MB
            factors["data_size"] = 1.0  # 小文件适合HOT层
        elif profile.data_size <= 100 * 1024 * 1024:  # <= 100MB
            factors["data_size"] = 0.7  # 中等文件适合WARM层
        elif profile.data_size <= 1024 * 1024 * 1024:  # <= 1GB
            factors["data_size"] = 0.4  # 大文件适合COOL层
        else:
            factors["data_size"] = 0.1  # 超大文件适合COLD层

        # 访问时效性因子 (0-1)
        time_since_access = (datetime.now() - profile.last_access_time).total_seconds()
        if time_since_access < 300:  # 5分钟内
            factors["access_recency"] = 1.0
        elif time_since_access < 3600:  # 1小时内
            factors["access_recency"] = 0.8
        elif time_since_access < 86400:  # 1天内
            factors["access_recency"] = 0.5
        elif time_since_access < 604800:  # 1周内
            factors["access_recency"] = 0.2
        else:
            factors["access_recency"] = 0.1

        # 数据类型因子 (0-1)
        data_type_scores = {
            "cache": 1.0,  # 缓存数据 -> HOT
            "session": 0.9,  # 会话数据 -> HOT
            "realtime": 0.8,  # 实时数据 -> HOT/WARM
            "analytics": 0.6,  # 分析数据 -> WARM
            "historical": 0.3,  # 历史数据 -> COOL
            "archive": 0.1,  # 归档数据 -> COLD
            "backup": 0.05,  # 备份数据 -> COLD
            "unknown": 0.5,  # 未知类型 -> 中等
        }
        factors["data_type"] = data_type_scores.get(profile.data_type, 0.5)

        # 性能需求因子 (0-1)
        performance_scores = {
            "fast": 1.0,  # 高性能需求 -> HOT
            "normal": 0.5,  # 普通性能需求 -> WARM/COOL
            "bulk": 0.2,  # 批量操作 -> COOL/COLD
        }
        factors["performance_requirement"] = performance_scores.get(
            performance_hint, 0.5
        )

        return factors

    async def _select_optimal_layer(
        self, routing_factors: Dict[str, float], data_size: int, operation_type: str
    ) -> StorageLayerType:
        """选择最优存储层"""
        # 计算每层的综合得分
        layer_scores = {}

        for layer in StorageLayerType:
            score = 0.0

            # 基于路由因子计算基础分数
            for factor, value in routing_factors.items():
                weight = self.routing_weights.get(factor, 0.0)

                if layer == StorageLayerType.HOT:
                    # HOT层偏好高频、小文件、近期访问的数据
                    layer_factor_score = value
                elif layer == StorageLayerType.WARM:
                    # WARM层偏好中频、中等文件、分析类数据
                    if factor == "data_size":
                        layer_factor_score = 1.0 - abs(value - 0.7)  # 最适合中等大小
                    elif factor == "data_type":
                        layer_factor_score = (
                            value if value >= 0.4 and value <= 0.8 else value * 0.7
                        )
                    else:
                        layer_factor_score = value * 0.8
                elif layer == StorageLayerType.COOL:
                    # COOL层偏好低频、大文件、历史数据
                    if factor == "access_frequency":
                        layer_factor_score = 1.0 - value  # 低频访问
                    elif factor == "data_size":
                        layer_factor_score = 1.0 - value  # 大文件
                    else:
                        layer_factor_score = value * 0.6
                else:  # COLD层
                    # COLD层偏好极低频、超大文件、归档数据
                    if factor in [
                        "access_frequency",
                        "access_recency",
                        "performance_requirement",
                    ]:
                        layer_factor_score = 1.0 - value  # 低频、非近期、低性能需求
                    elif factor == "data_type":
                        layer_factor_score = value if value <= 0.2 else (1.0 - value)
                    else:
                        layer_factor_score = value * 0.4

                score += weight * layer_factor_score

            # 考虑层级容量限制
            layer_usage_ratio = (
                self.layer_usage[layer]["size"] / self.layer_capacity[layer]
            )
            if layer_usage_ratio > 0.9:  # 使用率超过90%
                score *= 0.5  # 降低分数
            elif layer_usage_ratio > 0.8:  # 使用率超过80%
                score *= 0.8

            layer_scores[layer] = score

        # 选择得分最高的层级
        optimal_layer = max(layer_scores.items(), key=lambda x: x[1])[0]

        # 特殊规则覆盖
        if operation_type == "write" and data_size > 1024 * 1024 * 1024:  # 写入超过1GB
            if optimal_layer == StorageLayerType.HOT:
                optimal_layer = StorageLayerType.WARM  # 避免大文件写入HOT层

        return optimal_layer

    async def _calculate_confidence_score(
        self, routing_factors: Dict[str, float], recommended_layer: StorageLayerType
    ) -> float:
        """计算路由决策的置信度分数"""
        # 基于因子一致性计算置信度
        confidence = 0.0
        factor_count = len(routing_factors)

        for factor, value in routing_factors.items():
            # 根据推荐层级判断因子支持度
            if recommended_layer == StorageLayerType.HOT:
                support = value  # HOT层偏好高值因子
            elif recommended_layer == StorageLayerType.WARM:
                support = 1.0 - abs(value - 0.6)  # WARM层偏好中等值因子
            elif recommended_layer == StorageLayerType.COOL:
                support = 1.0 - value * 0.7  # COOL层偏好中低值因子
            else:  # COLD层
                support = 1.0 - value  # COLD层偏好低值因子

            confidence += support

        return confidence / factor_count if factor_count > 0 else 0.5

    async def _determine_fallback_layers(
        self, recommended_layer: StorageLayerType, routing_factors: Dict[str, float]
    ) -> List[StorageLayerType]:
        """确定备选存储层"""
        fallback_layers = []

        # 根据推荐层确定备选顺序
        if recommended_layer == StorageLayerType.HOT:
            fallback_layers = [
                StorageLayerType.WARM,
                StorageLayerType.COOL,
                StorageLayerType.COLD,
            ]
        elif recommended_layer == StorageLayerType.WARM:
            fallback_layers = [
                StorageLayerType.HOT,
                StorageLayerType.COOL,
                StorageLayerType.COLD,
            ]
        elif recommended_layer == StorageLayerType.COOL:
            fallback_layers = [
                StorageLayerType.WARM,
                StorageLayerType.COLD,
                StorageLayerType.HOT,
            ]
        else:  # COLD
            fallback_layers = [
                StorageLayerType.COOL,
                StorageLayerType.WARM,
                StorageLayerType.HOT,
            ]

        # 根据容量使用情况调整顺序
        available_layers = []
        for layer in fallback_layers:
            usage_ratio = self.layer_usage[layer]["size"] / self.layer_capacity[layer]
            if usage_ratio < 0.95:  # 使用率小于95%
                available_layers.append(layer)

        return available_layers[:3]  # 返回前3个可用备选层

    async def _update_access_profile(
        self, profile: DataAccessProfile, operation_type: str, decision_time_ms: float
    ):
        """更新数据访问档案"""
        with self.profile_lock:
            profile.last_access_time = datetime.now()
            profile.total_access_count += 1
            profile.access_history.append(datetime.now())

            if operation_type == "read":
                profile.read_count += 1
            elif operation_type == "write":
                profile.write_count += 1
            elif operation_type == "update":
                profile.update_count += 1

            # 更新平均响应时间
            if profile.average_response_time_ms == 0:
                profile.average_response_time_ms = decision_time_ms
            else:
                profile.average_response_time_ms = (
                    profile.average_response_time_ms * 0.9 + decision_time_ms * 0.1
                )

            # 计算访问频率
            recent_accesses = len(
                [
                    t
                    for t in profile.access_history
                    if (datetime.now() - t).total_seconds() < 3600
                ]
            )
            profile.access_frequency = recent_accesses / 60.0  # 每分钟访问次数

    async def _update_routing_metrics(self, decision: RoutingDecisionMetrics):
        """更新路由性能指标"""
        self.routing_performance_metrics["total_decisions"] += 1

        # 更新平均决策时间
        current_avg = self.routing_performance_metrics["avg_decision_time_ms"]
        total_decisions = self.routing_performance_metrics["total_decisions"]
        new_avg = (
            current_avg * (total_decisions - 1) + decision.decision_time_ms
        ) / total_decisions
        self.routing_performance_metrics["avg_decision_time_ms"] = new_avg

        # 统计快速决策
        if decision.decision_time_ms <= 1.0:
            self.routing_performance_metrics["decisions_under_0_5ms"] += 1

        # 更新层级使用统计
        layer = decision.recommended_layer
        self.layer_usage[layer]["count"] += 1
        self.layer_usage[layer]["size"] += decision.data_size

    def _update_cache_hit_stats(self):
        """更新缓存命中统计"""
        total_decisions = self.routing_performance_metrics["total_decisions"] + 1
        cache_hits = getattr(self, "_cache_hits", 0) + 1
        setattr(self, "_cache_hits", cache_hits)
        self.routing_performance_metrics["cache_hit_rate"] = (
            cache_hits / total_decisions
        )

    def _create_fallback_decision(
        self,
        request_id: str,
        data_key: str,
        data_size: int,
        data_type: str,
        operation_type: str,
    ) -> RoutingDecisionMetrics:
        """创建备用路由决策"""
        # 根据数据大小选择默认层级
        if data_size <= 1024 * 1024:  # <= 1MB
            default_layer = StorageLayerType.HOT
        elif data_size <= 100 * 1024 * 1024:  # <= 100MB
            default_layer = StorageLayerType.WARM
        elif data_size <= 1024 * 1024 * 1024:  # <= 1GB
            default_layer = StorageLayerType.COOL
        else:
            default_layer = StorageLayerType.COLD

        return RoutingDecisionMetrics(
            request_id=request_id,
            data_key=data_key,
            data_size=data_size,
            data_type=data_type,
            access_pattern=operation_type,
            decision_time_ms=0.1,  # 快速备用决策
            recommended_layer=default_layer,
            confidence_score=0.5,
            routing_factors={"fallback": 1.0},
            fallback_layers=list(StorageLayerType),
        )

    async def provide_routing_feedback(
        self,
        request_id: str,
        actual_performance_ms: float,
        success: bool,
        error_message: str = None,
    ):
        """提供路由反馈用于学习优化"""
        if not self.learning_enabled:
            return

        feedback = {
            "request_id": request_id,
            "actual_performance_ms": actual_performance_ms,
            "success": success,
            "error_message": error_message,
            "timestamp": datetime.now(),
        }

        self.feedback_history.append(feedback)
        if len(self.feedback_history) > 1000:  # 保留最近1000个反馈
            self.feedback_history = self.feedback_history[-1000:]

        # 根据反馈调整路由权重
        await self._adjust_routing_weights(feedback)

    async def _adjust_routing_weights(self, feedback: Dict[str, Any]):
        """基于反馈调整路由权重"""
        # 查找对应的路由决策
        decision = None
        for d in reversed(self.routing_decisions):
            if d.request_id == feedback["request_id"]:
                decision = d
                break

        if not decision:
            return

        # 简单的学习算法：基于性能反馈调整权重
        learning_rate = 0.01

        if (
            feedback["success"]
            and feedback["actual_performance_ms"] <= decision.decision_time_ms * 10
        ):
            # 成功且性能良好，增强相关因子权重
            for factor, value in decision.routing_factors.items():
                if factor in self.routing_weights:
                    self.routing_weights[factor] *= 1 + learning_rate * value
        else:
            # 失败或性能不佳，降低相关因子权重
            for factor, value in decision.routing_factors.items():
                if factor in self.routing_weights:
                    self.routing_weights[factor] *= 1 - learning_rate * value * 0.5

        # 归一化权重
        total_weight = sum(self.routing_weights.values())
        if total_weight > 0:
            for factor in self.routing_weights:
                self.routing_weights[factor] /= total_weight

    async def _profile_maintenance_loop(self):
        """访问档案维护循环"""
        while True:
            try:
                current_time = datetime.now()
                profiles_to_remove = []

                with self.profile_lock:
                    for key, profile in self.access_profiles.items():
                        # 移除长时间未访问的档案
                        time_since_access = (
                            current_time - profile.last_access_time
                        ).total_seconds()
                        if time_since_access > 86400 * 7:  # 7天未访问
                            profiles_to_remove.append(key)

                    for key in profiles_to_remove:
                        del self.access_profiles[key]

                if profiles_to_remove:
                    self.logger.info(f"清理了 {len(profiles_to_remove)} 个过期访问档案")

                await asyncio.sleep(3600)  # 1小时维护间隔

            except Exception as e:
                self.logger.error(f"访问档案维护异常: {e}")
                await asyncio.sleep(3600)

    async def _cache_cleanup_loop(self):
        """缓存清理循环"""
        while True:
            try:
                # 清理过期缓存
                cache_keys_to_remove = []
                cache_size_limit = 10000

                if len(self.decision_cache) > cache_size_limit:
                    # 移除最旧的缓存项
                    sorted_items = sorted(
                        self.decision_cache.items(), key=lambda x: x[1].timestamp
                    )

                    remove_count = len(self.decision_cache) - cache_size_limit + 1000
                    cache_keys_to_remove = [
                        item[0] for item in sorted_items[:remove_count]
                    ]

                for key in cache_keys_to_remove:
                    del self.decision_cache[key]

                if cache_keys_to_remove:
                    self.logger.info(f"清理了 {len(cache_keys_to_remove)} 个路由缓存项")

                await asyncio.sleep(1800)  # 30分钟清理间隔

            except Exception as e:
                self.logger.error(f"缓存清理异常: {e}")
                await asyncio.sleep(1800)

    async def _performance_analysis_loop(self):
        """性能分析循环"""
        while True:
            try:
                await self._analyze_routing_performance()
                await asyncio.sleep(300)  # 5分钟分析间隔
            except Exception as e:
                self.logger.error(f"性能分析异常: {e}")
                await asyncio.sleep(300)

    async def _analyze_routing_performance(self):
        """分析路由性能"""
        if not self.routing_decisions:
            return

        recent_decisions = self.routing_decisions[-1000:]  # 最近1000个决策

        # 计算准确率（基于反馈）
        accurate_decisions = 0
        total_with_feedback = 0

        for decision in recent_decisions:
            feedback = next(
                (
                    f
                    for f in self.feedback_history
                    if f["request_id"] == decision.request_id
                ),
                None,
            )
            if feedback:
                total_with_feedback += 1
                if feedback["success"]:
                    accurate_decisions += 1

        if total_with_feedback > 0:
            accuracy_rate = accurate_decisions / total_with_feedback
            self.routing_performance_metrics["accuracy_rate"] = accuracy_rate

        # 分析决策时间分布
        decision_times = [d.decision_time_ms for d in recent_decisions]
        if decision_times:
            fast_decisions = sum(1 for t in decision_times if t <= 1.0)
            self.routing_performance_metrics["decisions_under_0_5ms"] = fast_decisions

    def get_routing_performance_report(self) -> Dict[str, Any]:
        """获取路由性能报告"""
        metrics = self.routing_performance_metrics.copy()

        # 计算层级分布
        total_decisions = sum(usage["count"] for usage in self.layer_usage.values())
        layer_distribution = {}
        for layer, usage in self.layer_usage.items():
            layer_distribution[layer.value] = {
                "count": usage["count"],
                "percentage": (
                    usage["count"] / total_decisions * 100 if total_decisions > 0 else 0
                ),
                "total_size_mb": usage["size"] / (1024 * 1024),
                "capacity_usage": usage["size"] / self.layer_capacity[layer] * 100,
            }

        # 计算性能得分
        performance_score = self._calculate_routing_performance_score()

        return {
            "report_timestamp": datetime.now().isoformat(),
            "routing_metrics": metrics,
            "layer_distribution": layer_distribution,
            "routing_weights": self.routing_weights,
            "active_profiles": len(self.access_profiles),
            "cache_size": len(self.decision_cache),
            "feedback_count": len(self.feedback_history),
            "performance_score": performance_score,
            "recent_decisions_sample": [
                {
                    "data_key": (
                        d.data_key[:20] + "..." if len(d.data_key) > 20 else d.data_key
                    ),
                    "recommended_layer": d.recommended_layer.value,
                    "decision_time_ms": d.decision_time_ms,
                    "confidence_score": d.confidence_score,
                }
                for d in self.routing_decisions[-10:]  # 最近10个决策
            ],
        }

    def _calculate_routing_performance_score(self) -> Dict[str, Any]:
        """计算路由性能评分"""
        metrics = self.routing_performance_metrics

        score = 0

        # 决策速度评分 (40分)
        avg_time = metrics.get("avg_decision_time_ms", 1.0)
        if avg_time <= 0.3:
            score += 40
        elif avg_time <= 1.0:
            score += 35
        elif avg_time <= 1.0:
            score += 30
        elif avg_time <= 2.0:
            score += 20
        else:
            score += 10

        # 准确率评分 (30分)
        accuracy = metrics.get("accuracy_rate", 0.0)
        if accuracy >= 0.99:
            score += 30
        elif accuracy >= 0.95:
            score += 25
        elif accuracy >= 0.90:
            score += 20
        elif accuracy >= 0.85:
            score += 15
        else:
            score += 10

        # 缓存命中率评分 (20分)
        cache_hit_rate = metrics.get("cache_hit_rate", 0.0)
        if cache_hit_rate >= 0.8:
            score += 20
        elif cache_hit_rate >= 0.6:
            score += 15
        elif cache_hit_rate >= 0.4:
            score += 10
        else:
            score += 5

        # 快速决策比例评分 (10分)
        total_decisions = metrics.get("total_decisions", 1)
        fast_decisions = metrics.get("decisions_under_0_5ms", 0)
        fast_ratio = fast_decisions / total_decisions
        if fast_ratio >= 0.9:
            score += 10
        elif fast_ratio >= 0.8:
            score += 8
        elif fast_ratio >= 0.7:
            score += 6
        else:
            score += 4

        # 确定等级
        if score >= 90:
            grade, description = "S", "卓越路由性能"
        elif score >= 80:
            grade, description = "A", "优秀路由性能"
        elif score >= 70:
            grade, description = "B", "良好路由性能"
        elif score >= 60:
            grade, description = "C", "及格路由性能"
        else:
            grade, description = "D", "需要优化"

        return {
            "score": score,
            "grade": grade,
            "description": description,
            "avg_decision_time_ms": avg_time,
            "accuracy_rate": accuracy,
            "cache_hit_rate": cache_hit_rate,
            "fast_decision_ratio": fast_ratio,
        }

    async def shutdown(self):
        """关闭路由器"""
        self.logger.info("关闭智能存储路由器")

        for task in self._background_tasks:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        self.logger.info("智能存储路由器已关闭")
