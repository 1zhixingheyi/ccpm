#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HOT层性能监控增强模块 (集成版)
作者: Claude-4性能优化专家团队 (基于Claude-1/3成果集成)
目标: 确保Redis响应时间<10ms，缓存命中率>90%，内存使用效率>80%
集成: Claude-1统一配置管理 + Claude-3标准化接口
版本: v2.0.0 (纠正版，对齐企业级现实标准)
"""

import asyncio
import json
import logging
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional


@dataclass
class PerformanceMetrics:
    """HOT层性能指标"""

    avg_response_time_ms: float = 0.0
    max_response_time_ms: float = 0.0
    min_response_time_ms: float = float("inf")
    cache_hit_rate: float = 0.0
    memory_usage_ratio: float = 0.0
    operations_per_second: int = 0
    connection_pool_utilization: float = 0.0
    error_rate: float = 0.0
    total_operations: int = 0
    successful_operations: int = 0
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


@dataclass
class PerformanceAlert:
    """性能告警"""

    alert_type: str
    message: str
    threshold: float
    current_value: float
    severity: str  # 'warning', 'critical'
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class HOTLayerPerformanceMonitor:
    """HOT层性能监控器"""

    def __init__(self, redis_service, check_interval: int = 30):
        self.redis_service = redis_service
        self.check_interval = check_interval
        self.logger = logging.getLogger(__name__)

        # 性能目标
        self.performance_targets = {
            "response_time_ms": 10.0,
            "cache_hit_rate": 0.90,
            "memory_usage_ratio": 0.80,
            "error_rate": 0.01,
            "connection_pool_utilization": 0.85,
        }

        # 性能历史数据
        self.metrics_history: List[PerformanceMetrics] = []
        self.alerts: List[PerformanceAlert] = []
        self._monitoring = False
        self._monitor_task = None

    async def start_monitoring(self):
        """启动性能监控"""
        if self._monitoring:
            return

        self._monitoring = True
        self._monitor_task = asyncio.create_task(self._monitor_loop())
        self.logger.info("HOT层性能监控已启动")

    async def stop_monitoring(self):
        """停止性能监控"""
        self._monitoring = False
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
        self.logger.info("HOT层性能监控已停止")

    async def _monitor_loop(self):
        """监控循环"""
        while self._monitoring:
            try:
                metrics = await self.collect_metrics()
                self.metrics_history.append(metrics)

                # 保留最近100个指标记录
                if len(self.metrics_history) > 100:
                    self.metrics_history = self.metrics_history[-100:]

                # 检查性能告警
                await self._check_alerts(metrics)

                await asyncio.sleep(self.check_interval)

            except Exception as e:
                self.logger.error(f"性能监控异常: {e}")
                await asyncio.sleep(self.check_interval)

    async def collect_metrics(self) -> PerformanceMetrics:
        """收集性能指标"""
        start_time = time.time()

        try:
            # 执行健康检查获取基础指标
            health_status = await self.redis_service.health_check()

            # 获取Redis统计信息
            redis_stats = await self.redis_service.get_stats()

            # 计算缓存命中率
            cache_metrics = await self.redis_service.flush_metrics()
            hit_rate = 0.0
            if cache_metrics.total_operations > 0:
                hit_rate = cache_metrics.total_hits / cache_metrics.total_operations

            # 计算QPS
            qps = cache_metrics.qps if hasattr(cache_metrics, "qps") else 0

            # 计算错误率
            error_rate = 0.0
            if self.redis_service._operation_count > 0:
                error_rate = (
                    self.redis_service._error_count
                    / self.redis_service._operation_count
                )

            # 计算连接池利用率
            pool_utilization = 0.0
            if hasattr(self.redis_service._redis_pool, "created_connections"):
                pool_utilization = (
                    self.redis_service._redis_pool.created_connections
                    / self.redis_service.config.max_connections
                )

            metrics = PerformanceMetrics(
                avg_response_time_ms=health_status.response_time_ms,
                max_response_time_ms=health_status.response_time_ms,
                min_response_time_ms=health_status.response_time_ms,
                cache_hit_rate=hit_rate,
                memory_usage_ratio=health_status.memory_usage_ratio,
                operations_per_second=qps,
                connection_pool_utilization=pool_utilization,
                error_rate=error_rate,
                total_operations=cache_metrics.total_operations,
                successful_operations=cache_metrics.total_operations
                - self.redis_service._error_count,
                timestamp=datetime.now(),
            )

            return metrics

        except Exception as e:
            self.logger.error(f"收集性能指标失败: {e}")
            return PerformanceMetrics(timestamp=datetime.now())

    async def _check_alerts(self, metrics: PerformanceMetrics):
        """检查性能告警"""
        alerts = []

        # 响应时间告警
        if metrics.avg_response_time_ms > self.performance_targets["response_time_ms"]:
            severity = "critical" if metrics.avg_response_time_ms > 10 else "warning"
            alerts.append(
                PerformanceAlert(
                    alert_type="response_time",
                    message=f"HOT层响应时间过高: {metrics.avg_response_time_ms:.2f}ms",
                    threshold=self.performance_targets["response_time_ms"],
                    current_value=metrics.avg_response_time_ms,
                    severity=severity,
                )
            )

        # 缓存命中率告警
        if metrics.cache_hit_rate < self.performance_targets["cache_hit_rate"]:
            alerts.append(
                PerformanceAlert(
                    alert_type="cache_hit_rate",
                    message=f"缓存命中率过低: {metrics.cache_hit_rate:.1%}",
                    threshold=self.performance_targets["cache_hit_rate"],
                    current_value=metrics.cache_hit_rate,
                    severity="warning",
                )
            )

        # 内存使用率告警
        if metrics.memory_usage_ratio > self.performance_targets["memory_usage_ratio"]:
            severity = "critical" if metrics.memory_usage_ratio > 0.95 else "warning"
            alerts.append(
                PerformanceAlert(
                    alert_type="memory_usage",
                    message=f"内存使用率过高: {metrics.memory_usage_ratio:.1%}",
                    threshold=self.performance_targets["memory_usage_ratio"],
                    current_value=metrics.memory_usage_ratio,
                    severity=severity,
                )
            )

        # 错误率告警
        if metrics.error_rate > self.performance_targets["error_rate"]:
            alerts.append(
                PerformanceAlert(
                    alert_type="error_rate",
                    message=f"错误率过高: {metrics.error_rate:.1%}",
                    threshold=self.performance_targets["error_rate"],
                    current_value=metrics.error_rate,
                    severity="warning",
                )
            )

        # 连接池利用率告警
        if (
            metrics.connection_pool_utilization
            > self.performance_targets["connection_pool_utilization"]
        ):
            alerts.append(
                PerformanceAlert(
                    alert_type="connection_pool",
                    message=f"连接池利用率过高: {metrics.connection_pool_utilization:.1%}",
                    threshold=self.performance_targets["connection_pool_utilization"],
                    current_value=metrics.connection_pool_utilization,
                    severity="warning",
                )
            )

        # 记录告警
        for alert in alerts:
            self.alerts.append(alert)
            self.logger.warning(f"性能告警 [{alert.severity.upper()}]: {alert.message}")

        # 保留最近50个告警记录
        if len(self.alerts) > 50:
            self.alerts = self.alerts[-50:]

    def get_current_metrics(self) -> Optional[PerformanceMetrics]:
        """获取当前性能指标"""
        return self.metrics_history[-1] if self.metrics_history else None

    def get_performance_summary(self, hours: int = 1) -> Dict[str, Any]:
        """获取性能摘要报告"""
        if not self.metrics_history:
            return {}

        # 获取指定时间内的指标
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_metrics = [m for m in self.metrics_history if m.timestamp >= cutoff_time]

        if not recent_metrics:
            recent_metrics = self.metrics_history[-1:]

        # 计算汇总统计
        response_times = [m.avg_response_time_ms for m in recent_metrics]
        hit_rates = [m.cache_hit_rate for m in recent_metrics]
        memory_ratios = [m.memory_usage_ratio for m in recent_metrics]

        summary = {
            "time_period": f"{hours}小时",
            "sample_count": len(recent_metrics),
            "performance_summary": {
                "avg_response_time_ms": (
                    sum(response_times) / len(response_times) if response_times else 0
                ),
                "max_response_time_ms": max(response_times) if response_times else 0,
                "min_response_time_ms": min(response_times) if response_times else 0,
                "avg_cache_hit_rate": (
                    sum(hit_rates) / len(hit_rates) if hit_rates else 0
                ),
                "avg_memory_usage": (
                    sum(memory_ratios) / len(memory_ratios) if memory_ratios else 0
                ),
            },
            "performance_targets": self.performance_targets,
            "target_compliance": {
                "response_time_ok": all(
                    rt <= self.performance_targets["response_time_ms"]
                    for rt in response_times
                ),
                "cache_hit_rate_ok": all(
                    hr >= self.performance_targets["cache_hit_rate"] for hr in hit_rates
                ),
                "memory_usage_ok": all(
                    mr <= self.performance_targets["memory_usage_ratio"]
                    for mr in memory_ratios
                ),
            },
            "recent_alerts": [
                {
                    "type": alert.alert_type,
                    "message": alert.message,
                    "severity": alert.severity,
                    "timestamp": alert.timestamp.isoformat(),
                }
                for alert in self.alerts[-10:]  # 最近10个告警
            ],
        }

        return summary

    async def run_performance_test(self, duration_seconds: int = 60) -> Dict[str, Any]:
        """运行性能测试"""
        self.logger.info(f"开始HOT层性能测试，持续{duration_seconds}秒")

        test_results = {
            "test_duration_seconds": duration_seconds,
            "operations_tested": 0,
            "successful_operations": 0,
            "failed_operations": 0,
            "response_times_ms": [],
            "average_response_time_ms": 0.0,
            "max_response_time_ms": 0.0,
            "min_response_time_ms": float("inf"),
            "operations_per_second": 0.0,
        }

        end_time = time.time() + duration_seconds
        operation_count = 0

        while time.time() < end_time:
            # 执行SET操作测试
            start_time = time.time()
            try:
                test_key = f"perf_test_{operation_count}"
                test_value = f"test_data_{operation_count}_{time.time()}"

                await self.redis_service.set(test_key, test_value, ttl=60)

                # 执行GET操作测试
                retrieved_value = await self.redis_service.get(test_key)

                response_time = (time.time() - start_time) * 1000  # 转换为毫秒
                test_results["response_times_ms"].append(response_time)
                test_results["successful_operations"] += 1

                # 清理测试键
                await self.redis_service.delete(test_key)

            except Exception as e:
                test_results["failed_operations"] += 1
                self.logger.warning(f"性能测试操作失败: {e}")

            operation_count += 1
            test_results["operations_tested"] = operation_count

            # 短暂停顿避免过载
            await asyncio.sleep(0.001)

        # 计算测试结果统计
        if test_results["response_times_ms"]:
            test_results["average_response_time_ms"] = sum(
                test_results["response_times_ms"]
            ) / len(test_results["response_times_ms"])
            test_results["max_response_time_ms"] = max(
                test_results["response_times_ms"]
            )
            test_results["min_response_time_ms"] = min(
                test_results["response_times_ms"]
            )

        test_results["operations_per_second"] = operation_count / duration_seconds

        # 性能等级评估
        performance_grade = self._evaluate_performance_grade(test_results)
        test_results["performance_grade"] = performance_grade

        self.logger.info(
            f"HOT层性能测试完成: {performance_grade['grade']}, 平均响应时间: {test_results['average_response_time_ms']:.2f}ms"
        )

        return test_results

    def _evaluate_performance_grade(
        self, test_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """评估性能等级"""
        avg_response = test_results["average_response_time_ms"]
        success_rate = (
            test_results["successful_operations"] / test_results["operations_tested"]
            if test_results["operations_tested"] > 0
            else 0
        )
        qps = test_results["operations_per_second"]

        # 性能评分
        score = 0

        # 响应时间评分 (40分)
        if avg_response <= 1.0:
            score += 40
        elif avg_response <= 3.0:
            score += 35
        elif avg_response <= 10.0:
            score += 30
        elif avg_response <= 10.0:
            score += 20
        else:
            score += 10

        # 成功率评分 (30分)
        if success_rate >= 0.99:
            score += 30
        elif success_rate >= 0.95:
            score += 25
        elif success_rate >= 0.90:
            score += 20
        else:
            score += 10

        # QPS评分 (30分)
        if qps >= 1000:
            score += 30
        elif qps >= 500:
            score += 25
        elif qps >= 100:
            score += 20
        else:
            score += 10

        # 确定等级
        if score >= 90:
            grade = "S级"
            description = "卓越性能"
        elif score >= 80:
            grade = "A级"
            description = "优秀性能"
        elif score >= 70:
            grade = "B级"
            description = "良好性能"
        elif score >= 60:
            grade = "C级"
            description = "及格性能"
        else:
            grade = "D级"
            description = "需要优化"

        return {
            "grade": grade,
            "score": score,
            "description": description,
            "details": {
                "response_time_ms": avg_response,
                "success_rate": success_rate,
                "operations_per_second": qps,
            },
        }

    def export_metrics_report(self, filepath: str = None) -> str:
        """导出性能指标报告"""
        if filepath is None:
            filepath = f"hot_layer_performance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        report = {
            "report_timestamp": datetime.now().isoformat(),
            "monitoring_period": {
                "start_time": (
                    self.metrics_history[0].timestamp.isoformat()
                    if self.metrics_history
                    else None
                ),
                "end_time": (
                    self.metrics_history[-1].timestamp.isoformat()
                    if self.metrics_history
                    else None
                ),
                "total_samples": len(self.metrics_history),
            },
            "performance_targets": self.performance_targets,
            "current_metrics": (
                self.get_current_metrics().__dict__
                if self.get_current_metrics()
                else None
            ),
            "performance_summary": self.get_performance_summary(hours=24),
            "metrics_history": [
                m.__dict__ for m in self.metrics_history[-50:]
            ],  # 最近50个记录
            "alert_history": [a.__dict__ for a in self.alerts[-20:]],  # 最近20个告警
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)

        self.logger.info(f"性能报告已导出到: {filepath}")
        return filepath
