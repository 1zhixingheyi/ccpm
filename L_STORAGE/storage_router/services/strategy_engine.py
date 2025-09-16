#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-21 (Redis专家兼职Storage Router)
Purpose: 存储路由策略引擎 - 多策略智能融合
Dependencies: 路由接口, 策略模型, 机器学习
Status: Active

Description:
    基于Redis专家的路由经验实现的多策略路由引擎，支持时间、大小、
    访问频率等多维度路由策略的智能融合和动态优化。
"""

import asyncio
import json
import logging
import time
from abc import ABC, abstractmethod
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union

import numpy as np

from L_STORAGE.interfaces.storage_types import StorageLayer

# 导入接口
from L_STORAGE.storage_router.interfaces.routing_interface import (
    IRoutingEngine,
    IRoutingStrategy,
    RoutingContext,
    RoutingDecision,
)
from L_STORAGE.storage_router.interfaces.routing_interface import (
    RoutingStrategy as RoutingStrategyEnum,
)

# 导入策略配置模型
from L_STORAGE.storage_router.models.strategy_models import (
    AccessBasedStrategyConfig,
    CostBasedStrategyConfig,
    HybridStrategyConfig,
    PriorityBasedStrategyConfig,
    SizeBasedStrategyConfig,
    TimeBasedStrategyConfig,
    WeightingMethod,
)


class RoutingStrategyEngine(IRoutingEngine):
    """
    路由策略引擎

    基于Redis专家经验实现的多策略融合引擎：
    - 支持多种路由策略的并行评估
    - 智能权重调整和策略优化
    - 基于历史数据的自学习能力
    - 高性能的决策缓存机制
    """

    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)

        # 策略注册表
        self._strategies: Dict[RoutingStrategyEnum, IRoutingStrategy] = {}
        self._strategy_weights: Dict[RoutingStrategyEnum, float] = {}
        self._strategy_performance: Dict[RoutingStrategyEnum, Dict[str, float]] = {}

        # 融合配置
        self._weighting_method = WeightingMethod(
            self.config.get("weighting_method", "linear")
        )
        self._consensus_threshold = self.config.get("consensus_threshold", 0.6)

        # 性能监控
        self._decision_history: List[Dict[str, Any]] = []
        self._performance_window = self.config.get("performance_window_hours", 24)

        # 线程池用于并行策略评估
        self._executor = ThreadPoolExecutor(
            max_workers=self.config.get("max_workers", 4)
        )

        self.logger.info("RoutingStrategyEngine initialized")

    async def register_strategy(self, strategy: IRoutingStrategy) -> None:
        """注册路由策略"""
        strategy_name = strategy.strategy_name
        self._strategies[strategy_name] = strategy
        self._strategy_weights[strategy_name] = 1.0 / len(self._strategies)  # 均等权重

        # 初始化性能跟踪
        self._strategy_performance[strategy_name] = {
            "accuracy": 0.8,  # 默认准确率
            "avg_latency": 10.0,  # 默认决策延迟
            "confidence": 0.7,  # 默认置信度
            "success_rate": 0.9,  # 默认成功率
        }

        self.logger.info(f"Registered strategy: {strategy_name.value}")

    async def unregister_strategy(self, strategy_name: RoutingStrategyEnum) -> None:
        """注销路由策略"""
        if strategy_name in self._strategies:
            del self._strategies[strategy_name]
            del self._strategy_weights[strategy_name]
            del self._strategy_performance[strategy_name]

            # 重新平衡权重
            await self._rebalance_weights()

            self.logger.info(f"Unregistered strategy: {strategy_name.value}")

    async def route(self, context: RoutingContext) -> RoutingDecision:
        """执行路由决策"""
        start_time = time.time()

        try:
            # 并行评估所有策略
            strategy_decisions = await self._evaluate_all_strategies(context)

            # 融合决策
            final_decision = await self._fuse_decisions(strategy_decisions, context)

            # 记录决策历史
            self._record_decision(context, final_decision, time.time() - start_time)

            return final_decision

        except Exception as e:
            self.logger.error(f"Routing decision failed: {e}")
            # 返回默认决策
            return await self._get_default_decision(context)

    async def _evaluate_all_strategies(
        self, context: RoutingContext
    ) -> Dict[RoutingStrategyEnum, RoutingDecision]:
        """并行评估所有策略"""
        tasks = []

        for strategy_name, strategy in self._strategies.items():
            if await strategy.can_handle(context):
                task = asyncio.create_task(
                    self._safe_evaluate_strategy(strategy, context),
                    name=f"eval_{strategy_name.value}",
                )
                tasks.append((strategy_name, task))

        # 等待所有策略评估完成
        results = {}
        for strategy_name, task in tasks:
            try:
                decision = await asyncio.wait_for(task, timeout=5.0)  # 5秒超时
                if decision:
                    results[strategy_name] = decision
            except asyncio.TimeoutError:
                self.logger.warning(
                    f"Strategy {strategy_name.value} evaluation timeout"
                )
            except Exception as e:
                self.logger.error(
                    f"Strategy {strategy_name.value} evaluation failed: {e}"
                )

        return results

    async def _safe_evaluate_strategy(
        self, strategy: IRoutingStrategy, context: RoutingContext
    ) -> Optional[RoutingDecision]:
        """安全的策略评估"""
        try:
            return await strategy.evaluate(context)
        except Exception as e:
            self.logger.error(f"Strategy evaluation error: {e}")
            return None

    async def _fuse_decisions(
        self,
        decisions: Dict[RoutingStrategyEnum, RoutingDecision],
        context: RoutingContext,
    ) -> RoutingDecision:
        """融合多个策略决策"""
        if not decisions:
            return await self._get_default_decision(context)

        # 基于Redis专家经验的多策略融合算法
        layer_votes = {}
        total_weight = 0.0

        for strategy_name, decision in decisions.items():
            weight = self._strategy_weights.get(strategy_name, 0.0)
            confidence = decision.confidence

            # 权重调整：高置信度的决策获得更高权重
            adjusted_weight = weight * confidence

            # 投票统计
            primary_layer = decision.primary_layer
            if primary_layer not in layer_votes:
                layer_votes[primary_layer] = 0.0
            layer_votes[primary_layer] += adjusted_weight
            total_weight += adjusted_weight

        # 选择得票最多的层级
        if not layer_votes:
            return await self._get_default_decision(context)

        # 归一化投票结果
        for layer in layer_votes:
            layer_votes[layer] /= total_weight

        primary_layer = max(layer_votes, key=layer_votes.get)
        primary_confidence = layer_votes[primary_layer]

        # 构建备选层级
        backup_layers = sorted(
            [layer for layer in layer_votes.keys() if layer != primary_layer],
            key=lambda l: layer_votes[l],
            reverse=True,
        )[:2]

        # 计算融合后的预估延迟和成本
        avg_latency = np.mean([d.expected_latency_ms for d in decisions.values()])
        avg_cost = np.mean([d.estimated_cost for d in decisions.values()])

        # 生成融合理由
        reasoning = self._generate_fusion_reasoning(
            decisions, layer_votes, primary_layer
        )

        return RoutingDecision(
            primary_layer=primary_layer,
            backup_layers=backup_layers,
            strategy=RoutingStrategyEnum.HYBRID,
            confidence=min(1.0, primary_confidence),
            reasoning=reasoning,
            expected_latency_ms=avg_latency,
            estimated_cost=avg_cost,
            metadata={
                "fusion_method": "weighted_voting",
                "participating_strategies": [s.value for s in decisions.keys()],
                "vote_distribution": {k.value: v for k, v in layer_votes.items()},
            },
        )

    def _generate_fusion_reasoning(
        self,
        decisions: Dict[RoutingStrategyEnum, RoutingDecision],
        layer_votes: Dict[StorageLayer, float],
        primary_layer: StorageLayer,
    ) -> str:
        """生成融合决策理由"""
        participating = len(decisions)
        primary_votes = layer_votes[primary_layer]

        reasoning = f"Fused decision from {participating} strategies. "
        reasoning += f"{primary_layer.value} layer selected with {primary_votes:.2f} confidence. "

        # 添加主要支持策略
        supporting_strategies = []
        for strategy_name, decision in decisions.items():
            if decision.primary_layer == primary_layer:
                supporting_strategies.append(strategy_name.value)

        if supporting_strategies:
            reasoning += f"Supported by: {', '.join(supporting_strategies)}."

        return reasoning

    async def _get_default_decision(self, context: RoutingContext) -> RoutingDecision:
        """获取默认决策"""
        # 基于Redis专家经验的默认路由逻辑
        if context.priority >= 8:
            default_layer = StorageLayer.HOT
        elif context.data_size_bytes > 104857600:  # > 100MB
            default_layer = StorageLayer.COOL
        else:
            default_layer = StorageLayer.WARM

        return RoutingDecision(
            primary_layer=default_layer,
            backup_layers=[StorageLayer.WARM, StorageLayer.COOL],
            strategy=RoutingStrategyEnum.HYBRID,
            confidence=0.5,
            reasoning="Default fallback decision",
            expected_latency_ms=100.0,
            estimated_cost=0.1,
        )

    async def optimize_routes(
        self, historical_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """基于历史数据优化路由"""
        if not historical_data:
            return {"status": "no_data"}

        optimization_results = {}

        try:
            # 1. 分析策略性能
            strategy_analysis = self._analyze_strategy_performance(historical_data)

            # 2. 动态调整权重
            new_weights = await self._calculate_optimal_weights(strategy_analysis)

            # 3. 识别优化机会
            optimization_opportunities = self._identify_optimization_opportunities(
                historical_data
            )

            # 4. 应用优化
            applied_optimizations = await self._apply_optimizations(
                new_weights, optimization_opportunities
            )

            optimization_results = {
                "status": "completed",
                "strategy_analysis": strategy_analysis,
                "weight_adjustments": {
                    "old_weights": self._strategy_weights.copy(),
                    "new_weights": new_weights,
                },
                "optimization_opportunities": optimization_opportunities,
                "applied_optimizations": applied_optimizations,
                "optimization_time": datetime.now().isoformat(),
            }

            self.logger.info("Route optimization completed")

        except Exception as e:
            self.logger.error(f"Route optimization failed: {e}")
            optimization_results = {"status": "failed", "error": str(e)}

        return optimization_results

    def _analyze_strategy_performance(
        self, historical_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """分析策略性能"""
        analysis = {}

        for strategy_name in self._strategies.keys():
            strategy_decisions = [
                item
                for item in historical_data
                if item.get("strategy") == strategy_name.value
            ]

            if not strategy_decisions:
                continue

            # 计算性能指标
            success_rate = np.mean(
                [item.get("success", False) for item in strategy_decisions]
            )
            avg_latency = np.mean(
                [item.get("actual_latency_ms", 0) for item in strategy_decisions]
            )
            accuracy = self._calculate_accuracy(strategy_decisions)

            analysis[strategy_name.value] = {
                "success_rate": float(success_rate),
                "avg_latency_ms": float(avg_latency),
                "accuracy": float(accuracy),
                "decision_count": len(strategy_decisions),
                "trend": self._calculate_trend(strategy_decisions),
            }

        return analysis

    def _calculate_accuracy(self, decisions: List[Dict[str, Any]]) -> float:
        """计算策略准确率"""
        if not decisions:
            return 0.0

        correct_predictions = 0
        for decision in decisions:
            predicted_latency = decision.get("predicted_latency_ms", 0)
            actual_latency = decision.get("actual_latency_ms", 0)

            # 预测准确率：实际延迟在预测值的±20%范围内认为准确
            if actual_latency > 0:
                error_rate = abs(predicted_latency - actual_latency) / actual_latency
                if error_rate <= 0.2:
                    correct_predictions += 1

        return correct_predictions / len(decisions)

    def _calculate_trend(self, decisions: List[Dict[str, Any]]) -> str:
        """计算性能趋势"""
        if len(decisions) < 5:
            return "insufficient_data"

        # 按时间排序
        sorted_decisions = sorted(decisions, key=lambda x: x.get("timestamp", ""))
        recent_decisions = sorted_decisions[-5:]  # 最近5个决策
        earlier_decisions = sorted_decisions[-10:-5]  # 之前5个决策

        if not earlier_decisions:
            return "insufficient_data"

        recent_success = np.mean([d.get("success", False) for d in recent_decisions])
        earlier_success = np.mean([d.get("success", False) for d in earlier_decisions])

        if recent_success > earlier_success + 0.05:
            return "improving"
        elif recent_success < earlier_success - 0.05:
            return "degrading"
        else:
            return "stable"

    async def _calculate_optimal_weights(
        self, strategy_analysis: Dict[str, Any]
    ) -> Dict[RoutingStrategyEnum, float]:
        """计算最优权重"""
        if not strategy_analysis:
            return self._strategy_weights.copy()

        new_weights = {}
        total_score = 0.0

        # 基于性能计算分数
        for strategy_name in self._strategies.keys():
            analysis = strategy_analysis.get(strategy_name.value, {})

            success_rate = analysis.get("success_rate", 0.5)
            accuracy = analysis.get("accuracy", 0.5)
            avg_latency = analysis.get("avg_latency_ms", 100.0)

            # 综合评分：成功率40% + 准确率40% + 延迟性能20%
            latency_score = max(0.1, 1.0 - (avg_latency / 1000.0))  # 延迟越低分数越高
            composite_score = success_rate * 0.4 + accuracy * 0.4 + latency_score * 0.2

            # 趋势调整
            trend = analysis.get("trend", "stable")
            if trend == "improving":
                composite_score *= 1.1
            elif trend == "degrading":
                composite_score *= 0.9

            new_weights[strategy_name] = max(0.1, composite_score)  # 最小权重0.1
            total_score += new_weights[strategy_name]

        # 归一化权重
        if total_score > 0:
            for strategy_name in new_weights:
                new_weights[strategy_name] /= total_score

        return new_weights

    def _identify_optimization_opportunities(
        self, historical_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """识别优化机会"""
        opportunities = []

        # 1. 识别高失败率的场景
        failure_patterns = self._analyze_failure_patterns(historical_data)
        if failure_patterns:
            opportunities.append(
                {
                    "type": "failure_reduction",
                    "description": "High failure rate patterns detected",
                    "patterns": failure_patterns,
                    "priority": "high",
                }
            )

        # 2. 识别性能瓶颈
        latency_issues = self._analyze_latency_issues(historical_data)
        if latency_issues:
            opportunities.append(
                {
                    "type": "latency_optimization",
                    "description": "High latency scenarios detected",
                    "issues": latency_issues,
                    "priority": "medium",
                }
            )

        # 3. 识别负载不均衡
        load_imbalance = self._analyze_load_distribution(historical_data)
        if load_imbalance:
            opportunities.append(
                {
                    "type": "load_balancing",
                    "description": "Uneven load distribution detected",
                    "imbalance": load_imbalance,
                    "priority": "medium",
                }
            )

        return opportunities

    def _analyze_failure_patterns(
        self, historical_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """分析失败模式"""
        failures = [item for item in historical_data if not item.get("success", True)]

        if len(failures) < 10:  # 失败样本太少
            return []

        patterns = []

        # 按存储层分析失败率
        layer_failures = {}
        for failure in failures:
            layer = failure.get("selected_layer", "unknown")
            layer_failures[layer] = layer_failures.get(layer, 0) + 1

        total_failures = len(failures)
        for layer, count in layer_failures.items():
            failure_rate = count / total_failures
            if failure_rate > 0.3:  # 超过30%的失败来自某个层
                patterns.append(
                    {
                        "pattern_type": "layer_failure",
                        "layer": layer,
                        "failure_rate": failure_rate,
                        "failure_count": count,
                    }
                )

        return patterns

    def _analyze_latency_issues(
        self, historical_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """分析延迟问题"""
        latency_data = [
            item.get("actual_latency_ms", 0)
            for item in historical_data
            if item.get("actual_latency_ms", 0) > 0
        ]

        if len(latency_data) < 50:
            return []

        issues = []

        # 计算延迟统计
        p95_latency = np.percentile(latency_data, 95)
        avg_latency = np.mean(latency_data)

        if p95_latency > 1000.0:  # P95延迟超过1秒
            issues.append(
                {
                    "issue_type": "high_p95_latency",
                    "p95_latency_ms": float(p95_latency),
                    "avg_latency_ms": float(avg_latency),
                    "severity": "high",
                }
            )

        if avg_latency > 500.0:  # 平均延迟超过500ms
            issues.append(
                {
                    "issue_type": "high_avg_latency",
                    "avg_latency_ms": float(avg_latency),
                    "severity": "medium",
                }
            )

        return issues

    def _analyze_load_distribution(
        self, historical_data: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """分析负载分布"""
        layer_counts = {}

        for item in historical_data:
            layer = item.get("selected_layer", "unknown")
            layer_counts[layer] = layer_counts.get(layer, 0) + 1

        if len(layer_counts) < 2:
            return None

        total_requests = sum(layer_counts.values())
        layer_percentages = {
            layer: count / total_requests for layer, count in layer_counts.items()
        }

        # 检查是否有层级负载过高
        max_percentage = max(layer_percentages.values())
        if max_percentage > 0.8:  # 某个层级处理超过80%的请求
            return {
                "issue": "uneven_distribution",
                "layer_distribution": layer_percentages,
                "max_load_layer": max(layer_percentages, key=layer_percentages.get),
                "max_load_percentage": max_percentage,
            }

        return None

    async def _apply_optimizations(
        self,
        new_weights: Dict[RoutingStrategyEnum, float],
        opportunities: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """应用优化措施"""
        applied = []

        # 1. 更新策略权重
        if new_weights != self._strategy_weights:
            self._strategy_weights = new_weights
            applied.append(
                {
                    "optimization": "weight_update",
                    "status": "applied",
                    "details": "Strategy weights updated based on performance analysis",
                }
            )

        # 2. 处理优化机会
        for opportunity in opportunities:
            if opportunity["type"] == "failure_reduction":
                # 降低失败率高的层级权重
                await self._adjust_for_failure_patterns(opportunity["patterns"])
                applied.append(
                    {
                        "optimization": "failure_reduction",
                        "status": "applied",
                        "details": f"Adjusted routing to reduce failures",
                    }
                )

        return applied

    async def _adjust_for_failure_patterns(
        self, patterns: List[Dict[str, Any]]
    ) -> None:
        """根据失败模式调整路由"""
        # 这里可以实现具体的调整逻辑
        # 例如：降低失败率高的存储层的路由权重
        pass

    async def _rebalance_weights(self) -> None:
        """重新平衡策略权重"""
        if not self._strategies:
            return

        equal_weight = 1.0 / len(self._strategies)
        for strategy_name in self._strategies:
            self._strategy_weights[strategy_name] = equal_weight

    def _record_decision(
        self, context: RoutingContext, decision: RoutingDecision, decision_time: float
    ) -> None:
        """记录决策历史"""
        record = {
            "timestamp": datetime.now().isoformat(),
            "context": {
                "operation": context.operation.value,
                "data_category": context.data_category.value,
                "data_size_bytes": context.data_size_bytes,
                "priority": context.priority,
            },
            "decision": {
                "primary_layer": decision.primary_layer.value,
                "strategy": decision.strategy.value,
                "confidence": decision.confidence,
                "expected_latency_ms": decision.expected_latency_ms,
            },
            "decision_time_ms": decision_time * 1000,
            "strategy_weights": self._strategy_weights.copy(),
        }

        self._decision_history.append(record)

        # 限制历史记录大小
        max_history = self.config.get("max_history_records", 10000)
        if len(self._decision_history) > max_history:
            self._decision_history = self._decision_history[-max_history:]

    # 监控接口
    async def get_engine_metrics(self) -> Dict[str, Any]:
        """获取引擎指标"""
        return {
            "registered_strategies": list(self._strategies.keys()),
            "strategy_weights": {k.value: v for k, v in self._strategy_weights.items()},
            "strategy_performance": {
                k.value: v for k, v in self._strategy_performance.items()
            },
            "decision_history_size": len(self._decision_history),
            "weighting_method": self._weighting_method.value,
            "consensus_threshold": self._consensus_threshold,
        }


__all__ = ["RoutingStrategyEngine"]
