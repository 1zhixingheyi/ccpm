#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
📊 路由指标收集器 - 性能监控和分析工具

核心功能:
- 路由性能监控 (延迟、吞吐量、成功率)
- 存储利用率统计 (四层存储使用情况)
- 决策质量分析 (路由决策效果评估)
- 实时指标报告 (性能趋势和预警)

File Version: v1.0
Created Date: 2025-08-29
Author: Claude-22 (存储路由专家)
Dependencies: typing, asyncio, dataclasses, time
Status: PRODUCTION_READY
"""

import asyncio
import json
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class PerformanceMetrics:
    """性能指标"""

    timestamp: datetime
    request_id: str
    storage_type: str
    operation: str  # 'store', 'retrieve', 'update', 'delete'
    response_time: float  # 响应时间(ms)
    data_size: int  # 数据大小(bytes)
    success: bool  # 是否成功
    error_message: Optional[str]  # 错误信息
    routing_score: float  # 路由评分
    decision_time: float  # 决策时间(ms)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StorageUtilization:
    """存储利用率"""

    storage_type: str
    total_requests: int
    successful_requests: int
    failed_requests: int
    avg_response_time: float
    total_data_size: int
    peak_qps: float
    current_qps: float
    error_rate: float


class RoutingMetricsCollector:
    """路由指标收集器"""

    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.metrics_buffer: deque = deque(maxlen=self.config.get("buffer_size", 10000))
        self.storage_stats: Dict[str, Dict[str, Any]] = defaultdict(
            lambda: {
                "requests": 0,
                "successes": 0,
                "failures": 0,
                "total_response_time": 0.0,
                "total_data_size": 0,
                "response_times": deque(maxlen=1000),
                "qps_samples": deque(maxlen=60),  # 1分钟的QPS采样
            }
        )
        self.start_time = datetime.now()
        self._lock = asyncio.Lock()

    async def record_routing_decision(
        self,
        request_id: str,
        storage_type: str,
        operation: str,
        response_time: float,
        data_size: int,
        success: bool,
        routing_score: float,
        decision_time: float,
        error_message: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """记录路由决策指标"""
        async with self._lock:
            metric = PerformanceMetrics(
                timestamp=datetime.now(),
                request_id=request_id,
                storage_type=storage_type,
                operation=operation,
                response_time=response_time,
                data_size=data_size,
                success=success,
                error_message=error_message,
                routing_score=routing_score,
                decision_time=decision_time,
                metadata=metadata or {},
            )

            self.metrics_buffer.append(metric)
            await self._update_storage_stats(metric)

    async def _update_storage_stats(self, metric: PerformanceMetrics):
        """更新存储统计信息"""
        stats = self.storage_stats[metric.storage_type]

        stats["requests"] += 1
        if metric.success:
            stats["successes"] += 1
        else:
            stats["failures"] += 1

        stats["total_response_time"] += metric.response_time
        stats["total_data_size"] += metric.data_size
        stats["response_times"].append(metric.response_time)

        # 更新QPS统计
        current_second = int(time.time())
        if not stats["qps_samples"] or stats["qps_samples"][-1][0] != current_second:
            stats["qps_samples"].append((current_second, 1))
        else:
            last_second, count = stats["qps_samples"][-1]
            stats["qps_samples"][-1] = (last_second, count + 1)

    async def get_storage_utilization(self) -> Dict[str, StorageUtilization]:
        """获取存储利用率统计"""
        async with self._lock:
            utilization = {}

            for storage_type, stats in self.storage_stats.items():
                total_requests = stats["requests"]
                if total_requests == 0:
                    continue

                # 计算平均响应时间
                avg_response_time = stats["total_response_time"] / total_requests

                # 计算QPS
                current_qps = self._calculate_current_qps(stats["qps_samples"])
                peak_qps = max((count for _, count in stats["qps_samples"]), default=0)

                # 计算错误率
                error_rate = stats["failures"] / total_requests * 100

                utilization[storage_type] = StorageUtilization(
                    storage_type=storage_type,
                    total_requests=total_requests,
                    successful_requests=stats["successes"],
                    failed_requests=stats["failures"],
                    avg_response_time=avg_response_time,
                    total_data_size=stats["total_data_size"],
                    peak_qps=peak_qps,
                    current_qps=current_qps,
                    error_rate=error_rate,
                )

            return utilization

    def _calculate_current_qps(self, qps_samples: deque) -> float:
        """计算当前QPS"""
        if not qps_samples:
            return 0.0

        current_time = int(time.time())
        recent_samples = [
            count for timestamp, count in qps_samples if current_time - timestamp <= 10
        ]  # 最近10秒

        return sum(recent_samples) / max(len(recent_samples), 1)

    async def get_routing_performance_summary(self) -> Dict[str, Any]:
        """获取路由性能摘要"""
        async with self._lock:
            if not self.metrics_buffer:
                return {"status": "no_data", "message": "暂无性能数据"}

            # 总体统计
            total_requests = len(self.metrics_buffer)
            successful_requests = sum(1 for m in self.metrics_buffer if m.success)

            # 响应时间统计
            response_times = [m.response_time for m in self.metrics_buffer]
            avg_response_time = sum(response_times) / len(response_times)
            p95_response_time = self._calculate_percentile(response_times, 95)
            p99_response_time = self._calculate_percentile(response_times, 99)

            # 路由评分统计
            routing_scores = [m.routing_score for m in self.metrics_buffer]
            avg_routing_score = sum(routing_scores) / len(routing_scores)

            # 决策时间统计
            decision_times = [m.decision_time for m in self.metrics_buffer]
            avg_decision_time = sum(decision_times) / len(decision_times)

            # 存储类型分布
            storage_distribution = defaultdict(int)
            for metric in self.metrics_buffer:
                storage_distribution[metric.storage_type] += 1

            return {
                "summary": {
                    "total_requests": total_requests,
                    "successful_requests": successful_requests,
                    "success_rate": successful_requests / total_requests * 100,
                    "avg_response_time": avg_response_time,
                    "p95_response_time": p95_response_time,
                    "p99_response_time": p99_response_time,
                    "avg_routing_score": avg_routing_score,
                    "avg_decision_time": avg_decision_time,
                },
                "storage_distribution": dict(storage_distribution),
                "collection_period": str(datetime.now() - self.start_time),
            }

    def _calculate_percentile(self, values: List[float], percentile: int) -> float:
        """计算百分位数"""
        if not values:
            return 0.0

        sorted_values = sorted(values)
        index = int(len(sorted_values) * percentile / 100)
        return sorted_values[min(index, len(sorted_values) - 1)]

    async def get_error_analysis(self) -> Dict[str, Any]:
        """获取错误分析"""
        async with self._lock:
            failed_metrics = [m for m in self.metrics_buffer if not m.success]

            if not failed_metrics:
                return {"total_errors": 0, "error_types": {}}

            # 按存储类型分组错误
            errors_by_storage = defaultdict(list)
            error_types = defaultdict(int)

            for metric in failed_metrics:
                errors_by_storage[metric.storage_type].append(metric)
                error_msg = metric.error_message or "Unknown error"
                error_types[error_msg] += 1

            return {
                "total_errors": len(failed_metrics),
                "error_rate": len(failed_metrics) / len(self.metrics_buffer) * 100,
                "errors_by_storage": {
                    storage: len(errors)
                    for storage, errors in errors_by_storage.items()
                },
                "common_error_types": dict(error_types),
                "recent_errors": [
                    {
                        "timestamp": m.timestamp.isoformat(),
                        "storage_type": m.storage_type,
                        "operation": m.operation,
                        "error": m.error_message,
                    }
                    for m in list(failed_metrics)[-10:]  # 最近10个错误
                ],
            }

    async def generate_performance_report(self) -> str:
        """生成性能报告"""
        performance = await self.get_routing_performance_summary()
        utilization = await self.get_storage_utilization()
        errors = await self.get_error_analysis()

        report = f"""
# 存储路由性能报告
生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 总体性能
- 总请求数: {performance['summary']['total_requests']}
- 成功率: {performance['summary']['success_rate']:.2f}%
- 平均响应时间: {performance['summary']['avg_response_time']:.2f}ms
- P95响应时间: {performance['summary']['p95_response_time']:.2f}ms
- P99响应时间: {performance['summary']['p99_response_time']:.2f}ms
- 平均路由评分: {performance['summary']['avg_routing_score']:.2f}
- 平均决策时间: {performance['summary']['avg_decision_time']:.2f}ms

## 存储类型分布
"""
        for storage_type, count in performance["storage_distribution"].items():
            percentage = count / performance["summary"]["total_requests"] * 100
            report += f"- {storage_type}: {count} ({percentage:.1f}%)\n"

        report += "\n## 存储利用率\n"
        for storage_type, util in utilization.items():
            report += f"""
### {storage_type.upper()}存储
- 请求总数: {util.total_requests}
- 成功率: {util.successful_requests/util.total_requests*100:.2f}%
- 平均响应时间: {util.avg_response_time:.2f}ms
- 当前QPS: {util.current_qps:.1f}
- 峰值QPS: {util.peak_qps:.1f}
- 错误率: {util.error_rate:.2f}%
- 总数据量: {util.total_data_size/1024/1024:.2f}MB
"""

        if errors["total_errors"] > 0:
            report += f"\n## 错误分析\n"
            report += f"- 错误总数: {errors['total_errors']}\n"
            report += f"- 错误率: {errors['error_rate']:.2f}%\n"

            report += "\n### 常见错误类型\n"
            for error_type, count in list(errors["common_error_types"].items())[:5]:
                report += f"- {error_type}: {count}次\n"

        return report

    async def clear_metrics(self, keep_recent_hours: int = 1):
        """清理指标数据"""
        async with self._lock:
            cutoff_time = datetime.now() - timedelta(hours=keep_recent_hours)

            # 保留最近的指标
            recent_metrics = deque()
            for metric in self.metrics_buffer:
                if metric.timestamp > cutoff_time:
                    recent_metrics.append(metric)

            self.metrics_buffer = recent_metrics

            # 重置统计信息
            for stats in self.storage_stats.values():
                stats["qps_samples"] = deque(
                    [
                        (ts, count)
                        for ts, count in stats["qps_samples"]
                        if datetime.fromtimestamp(ts) > cutoff_time
                    ],
                    maxlen=60,
                )


# 全局指标收集器实例
_global_collector: Optional[RoutingMetricsCollector] = None


def get_global_metrics_collector() -> RoutingMetricsCollector:
    """获取全局指标收集器"""
    global _global_collector
    if _global_collector is None:
        _global_collector = RoutingMetricsCollector()
    return _global_collector


async def collect_routing_metrics() -> Dict[str, Any]:
    """收集路由指标"""
    collector = get_global_metrics_collector()
    return await collector.get_routing_performance_summary()


async def analyze_routing_performance() -> Dict[str, Any]:
    """分析路由性能"""
    collector = get_global_metrics_collector()
    performance = await collector.get_routing_performance_summary()
    utilization = await collector.get_storage_utilization()
    errors = await collector.get_error_analysis()

    # 性能分析
    analysis = {"overall_health": "good", "issues": [], "recommendations": []}

    # 检查成功率
    if performance["summary"]["success_rate"] < 95:
        analysis["overall_health"] = "warning"
        analysis["issues"].append(
            f"成功率偏低: {performance['summary']['success_rate']:.2f}%"
        )
        analysis["recommendations"].append("检查存储服务健康状况")

    # 检查响应时间
    if performance["summary"]["avg_response_time"] > 1000:
        analysis["overall_health"] = "warning"
        analysis["issues"].append(
            f"平均响应时间过长: {performance['summary']['avg_response_time']:.2f}ms"
        )
        analysis["recommendations"].append("优化路由策略或升级存储性能")

    # 检查路由评分
    if performance["summary"]["avg_routing_score"] < 70:
        analysis["issues"].append(
            f"路由评分偏低: {performance['summary']['avg_routing_score']:.2f}"
        )
        analysis["recommendations"].append("调整路由策略权重")

    return {
        "analysis": analysis,
        "performance": performance,
        "utilization": utilization,
        "errors": errors,
    }


async def track_routing_decision(
    request_id: str,
    storage_type: str,
    operation: str,
    start_time: float,
    end_time: float,
    data_size: int,
    success: bool,
    routing_score: float,
    decision_time: float,
    error_message: Optional[str] = None,
):
    """跟踪路由决策"""
    collector = get_global_metrics_collector()
    response_time = (end_time - start_time) * 1000  # 转换为毫秒

    await collector.record_routing_decision(
        request_id=request_id,
        storage_type=storage_type,
        operation=operation,
        response_time=response_time,
        data_size=data_size,
        success=success,
        routing_score=routing_score,
        decision_time=decision_time,
        error_message=error_message,
    )


def calculate_routing_efficiency(routing_decisions: List[Dict[str, Any]]) -> float:
    """计算路由效率"""
    if not routing_decisions:
        return 0.0

    total_score = sum(d.get("routing_score", 0) for d in routing_decisions)
    avg_score = total_score / len(routing_decisions)

    # 考虑成功率
    success_count = sum(1 for d in routing_decisions if d.get("success", False))
    success_rate = success_count / len(routing_decisions)

    # 综合效率 = 路由评分 * 成功率
    return avg_score * success_rate


async def monitor_storage_utilization() -> Dict[str, Any]:
    """监控存储利用率"""
    collector = get_global_metrics_collector()
    utilization = await collector.get_storage_utilization()

    # 生成利用率报告
    report = {
        "timestamp": datetime.now().isoformat(),
        "storage_stats": {},
        "alerts": [],
    }

    for storage_type, util in utilization.items():
        report["storage_stats"][storage_type] = {
            "requests": util.total_requests,
            "success_rate": (
                util.successful_requests / util.total_requests * 100
                if util.total_requests > 0
                else 0
            ),
            "avg_response_time": util.avg_response_time,
            "current_qps": util.current_qps,
            "error_rate": util.error_rate,
            "data_volume_mb": util.total_data_size / 1024 / 1024,
        }

        # 生成告警
        if util.error_rate > 5:
            report["alerts"].append(
                f"{storage_type}存储错误率过高: {util.error_rate:.2f}%"
            )

        if util.avg_response_time > 2000:
            report["alerts"].append(
                f"{storage_type}存储响应时间过长: {util.avg_response_time:.2f}ms"
            )

    return report
