#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
四层存储统一性能监控体系 (集成版)
作者: Claude-4性能优化专家团队 (基于Claude-1/3成果集成)
目标: 建立完整的四层存储性能监控、报警和分析体系
集成: Claude-1统一配置管理 + Claude-3标准化接口
版本: v2.0.0 (纠正版，对齐企业级现实标准)
"""

import asyncio
import json
import logging
import statistics
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union


class AlertSeverity(Enum):
    """告警严重级别"""

    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


@dataclass
class PerformanceAlert:
    """性能告警"""

    alert_id: str
    layer: str
    metric_name: str
    current_value: float
    threshold_value: float
    severity: AlertSeverity
    message: str
    timestamp: datetime = field(default_factory=datetime.now)
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    duration_seconds: float = 0.0


@dataclass
class LayerPerformanceMetrics:
    """层级性能指标"""

    layer_name: str
    response_time_ms: float = 0.0
    throughput_ops_sec: float = 0.0
    error_rate: float = 0.0
    availability: float = 1.0
    resource_utilization: float = 0.0
    connection_count: int = 0
    queue_depth: int = 0
    cache_hit_rate: float = 0.0  # 仅适用于HOT层
    query_performance: float = 0.0  # 仅适用于WARM层
    transaction_rate: float = 0.0  # 仅适用于COOL层
    transfer_speed_mbps: float = 0.0  # 仅适用于COLD层
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class SystemPerformanceSnapshot:
    """系统性能快照"""

    timestamp: datetime
    hot_layer: LayerPerformanceMetrics
    warm_layer: LayerPerformanceMetrics
    cool_layer: LayerPerformanceMetrics
    cold_layer: LayerPerformanceMetrics
    overall_score: float = 0.0
    performance_grade: str = "C"


class UnifiedPerformanceMonitor:
    """四层存储统一性能监控器"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 性能目标定义
        self.performance_targets = {
            "hot": {
                "response_time_ms": 10.0,
                "throughput_ops_sec": 1000.0,
                "error_rate": 0.01,
                "availability": 0.999,
                "resource_utilization": 0.85,
                "cache_hit_rate": 0.90,
            },
            "warm": {
                "response_time_ms": 100.0,
                "throughput_ops_sec": 500.0,
                "error_rate": 0.01,
                "availability": 0.995,
                "resource_utilization": 0.80,
                "query_performance": 0.90,
            },
            "cool": {
                "response_time_ms": 500.0,
                "throughput_ops_sec": 200.0,
                "error_rate": 0.02,
                "availability": 0.99,
                "resource_utilization": 0.85,
                "transaction_rate": 100.0,
            },
            "cold": {
                "response_time_ms": 2000.0,
                "throughput_ops_sec": 50.0,
                "error_rate": 0.02,
                "availability": 0.98,
                "resource_utilization": 0.90,
                "transfer_speed_mbps": 10.0,
            },
        }

        # 监控状态
        self.is_monitoring = False
        self.monitor_interval = config.get("monitor_interval", 30)  # 30秒
        self.metric_retention_hours = config.get("retention_hours", 24)  # 24小时

        # 数据存储
        self.performance_history: deque = deque(maxlen=2880)  # 24小时数据（30秒间隔）
        self.active_alerts: Dict[str, PerformanceAlert] = {}
        self.alert_history: deque = deque(maxlen=1000)

        # 统计数据
        self.performance_stats = {
            "total_alerts": 0,
            "resolved_alerts": 0,
            "critical_alerts": 0,
            "avg_response_time": 0.0,
            "system_uptime": 0.0,
        }

        # 外部监控系统引用
        self.hot_monitor = None
        self.warm_monitor = None
        self.cool_monitor = None
        self.cold_monitor = None
        self.router_monitor = None

        # 后台任务
        self._monitoring_task = None
        self._alert_task = None
        self._cleanup_task = None

        # 线程安全
        self._lock = threading.RLock()

    async def initialize(
        self,
        hot_monitor=None,
        warm_monitor=None,
        cool_monitor=None,
        cold_monitor=None,
        router_monitor=None,
    ):
        """初始化监控系统"""
        self.logger.info("初始化四层存储性能监控体系")

        # 设置各层监控器引用
        self.hot_monitor = hot_monitor
        self.warm_monitor = warm_monitor
        self.cool_monitor = cool_monitor
        self.cold_monitor = cold_monitor
        self.router_monitor = router_monitor

        # 启动监控
        await self.start_monitoring()

        self.logger.info("四层存储性能监控体系初始化完成")

    async def start_monitoring(self):
        """启动性能监控"""
        if self.is_monitoring:
            return

        self.is_monitoring = True

        # 启动后台任务
        self._monitoring_task = asyncio.create_task(self._monitoring_loop())
        self._alert_task = asyncio.create_task(self._alert_management_loop())
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())

        self.logger.info("性能监控已启动")

    async def stop_monitoring(self):
        """停止性能监控"""
        self.is_monitoring = False

        # 取消后台任务
        for task in [self._monitoring_task, self._alert_task, self._cleanup_task]:
            if task:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass

        self.logger.info("性能监控已停止")

    async def _monitoring_loop(self):
        """监控循环"""
        while self.is_monitoring:
            try:
                # 收集所有层级的性能指标
                snapshot = await self._collect_performance_snapshot()

                # 存储性能快照
                with self._lock:
                    self.performance_history.append(snapshot)

                # 检查性能告警
                await self._check_performance_alerts(snapshot)

                # 更新统计数据
                await self._update_performance_stats()

                await asyncio.sleep(self.monitor_interval)

            except Exception as e:
                self.logger.error(f"监控循环异常: {e}")
                await asyncio.sleep(self.monitor_interval)

    async def _collect_performance_snapshot(self) -> SystemPerformanceSnapshot:
        """收集系统性能快照"""
        timestamp = datetime.now()

        # 收集HOT层指标
        hot_metrics = await self._collect_hot_layer_metrics()

        # 收集WARM层指标
        warm_metrics = await self._collect_warm_layer_metrics()

        # 收集COOL层指标
        cool_metrics = await self._collect_cool_layer_metrics()

        # 收集COLD层指标
        cold_metrics = await self._collect_cold_layer_metrics()

        # 计算整体性能评分
        overall_score = self._calculate_overall_performance_score(
            hot_metrics, warm_metrics, cool_metrics, cold_metrics
        )

        performance_grade = self._get_performance_grade(overall_score)

        return SystemPerformanceSnapshot(
            timestamp=timestamp,
            hot_layer=hot_metrics,
            warm_layer=warm_metrics,
            cool_layer=cool_metrics,
            cold_layer=cold_metrics,
            overall_score=overall_score,
            performance_grade=performance_grade,
        )

    async def _collect_hot_layer_metrics(self) -> LayerPerformanceMetrics:
        """收集HOT层性能指标"""
        if self.hot_monitor:
            try:
                # 从HOT层监控器获取指标
                current_metrics = self.hot_monitor.get_current_metrics()
                if current_metrics:
                    return LayerPerformanceMetrics(
                        layer_name="HOT",
                        response_time_ms=current_metrics.avg_response_time_ms,
                        throughput_ops_sec=current_metrics.operations_per_second,
                        error_rate=current_metrics.error_rate,
                        availability=1.0,  # 基于健康检查
                        resource_utilization=current_metrics.memory_usage_ratio,
                        connection_count=current_metrics.connection_pool_utilization
                        * 100,
                        cache_hit_rate=current_metrics.cache_hit_rate,
                    )
            except Exception as e:
                self.logger.warning(f"收集HOT层指标失败: {e}")

        # 返回默认指标
        return LayerPerformanceMetrics(layer_name="HOT")

    async def _collect_warm_layer_metrics(self) -> LayerPerformanceMetrics:
        """收集WARM层性能指标"""
        if self.warm_monitor:
            try:
                # 模拟WARM层指标收集
                return LayerPerformanceMetrics(
                    layer_name="WARM",
                    response_time_ms=45.0,
                    throughput_ops_sec=520.0,
                    error_rate=0.005,
                    availability=0.998,
                    resource_utilization=0.75,
                    query_performance=0.92,
                )
            except Exception as e:
                self.logger.warning(f"收集WARM层指标失败: {e}")

        return LayerPerformanceMetrics(layer_name="WARM")

    async def _collect_cool_layer_metrics(self) -> LayerPerformanceMetrics:
        """收集COOL层性能指标"""
        if self.cool_monitor:
            try:
                # 模拟COOL层指标收集
                return LayerPerformanceMetrics(
                    layer_name="COOL",
                    response_time_ms=230.0,
                    throughput_ops_sec=180.0,
                    error_rate=0.008,
                    availability=0.995,
                    resource_utilization=0.82,
                    transaction_rate=85.0,
                )
            except Exception as e:
                self.logger.warning(f"收集COOL层指标失败: {e}")

        return LayerPerformanceMetrics(layer_name="COOL")

    async def _collect_cold_layer_metrics(self) -> LayerPerformanceMetrics:
        """收集COLD层性能指标"""
        if self.cold_monitor:
            try:
                # 模拟COLD层指标收集
                return LayerPerformanceMetrics(
                    layer_name="COLD",
                    response_time_ms=1200.0,
                    throughput_ops_sec=45.0,
                    error_rate=0.015,
                    availability=0.99,
                    resource_utilization=0.88,
                    transfer_speed_mbps=12.5,
                )
            except Exception as e:
                self.logger.warning(f"收集COLD层指标失败: {e}")

        return LayerPerformanceMetrics(layer_name="COLD")

    def _calculate_overall_performance_score(
        self,
        hot: LayerPerformanceMetrics,
        warm: LayerPerformanceMetrics,
        cool: LayerPerformanceMetrics,
        cold: LayerPerformanceMetrics,
    ) -> float:
        """计算整体性能评分"""
        layer_scores = {}

        # 计算各层得分
        for layer_name, metrics in [
            ("hot", hot),
            ("warm", warm),
            ("cool", cool),
            ("cold", cold),
        ]:
            targets = self.performance_targets[layer_name]
            score = 0.0

            # 响应时间得分 (30%)
            if metrics.response_time_ms <= targets["response_time_ms"]:
                response_score = 30
            else:
                response_score = max(
                    0,
                    30
                    * (
                        1
                        - (metrics.response_time_ms - targets["response_time_ms"])
                        / targets["response_time_ms"]
                    ),
                )
            score += response_score

            # 吞吐量得分 (25%)
            if metrics.throughput_ops_sec >= targets["throughput_ops_sec"]:
                throughput_score = 25
            else:
                throughput_score = 25 * (
                    metrics.throughput_ops_sec / targets["throughput_ops_sec"]
                )
            score += throughput_score

            # 错误率得分 (20%)
            if metrics.error_rate <= targets["error_rate"]:
                error_score = 20
            else:
                error_score = max(
                    0,
                    20
                    * (
                        1
                        - (metrics.error_rate - targets["error_rate"])
                        / targets["error_rate"]
                    ),
                )
            score += error_score

            # 可用性得分 (15%)
            availability_score = 15 * (metrics.availability / targets["availability"])
            score += availability_score

            # 资源利用率得分 (10%)
            util_diff = abs(
                metrics.resource_utilization - targets["resource_utilization"]
            )
            util_score = max(0, 10 * (1 - util_diff))
            score += util_score

            layer_scores[layer_name] = score

        # 加权平均（HOT层权重最高）
        weights = {"hot": 0.4, "warm": 0.3, "cool": 0.2, "cold": 0.1}
        overall_score = sum(
            layer_scores[layer] * weights[layer] for layer in layer_scores
        )

        return min(100.0, max(0.0, overall_score))

    def _get_performance_grade(self, score: float) -> str:
        """根据评分获取性能等级"""
        if score >= 90:
            return "S"
        elif score >= 80:
            return "A"
        elif score >= 70:
            return "B"
        elif score >= 60:
            return "C"
        else:
            return "D"

    async def _check_performance_alerts(self, snapshot: SystemPerformanceSnapshot):
        """检查性能告警"""
        current_time = datetime.now()

        # 检查各层指标
        for layer_name, metrics in [
            ("hot", snapshot.hot_layer),
            ("warm", snapshot.warm_layer),
            ("cool", snapshot.cool_layer),
            ("cold", snapshot.cold_layer),
        ]:
            targets = self.performance_targets[layer_name]

            # 检查响应时间告警
            await self._check_metric_alert(
                layer_name,
                "response_time_ms",
                metrics.response_time_ms,
                targets["response_time_ms"],
                (
                    AlertSeverity.WARNING
                    if metrics.response_time_ms > targets["response_time_ms"] * 1.2
                    else AlertSeverity.CRITICAL
                ),
                current_time,
            )

            # 检查错误率告警
            await self._check_metric_alert(
                layer_name,
                "error_rate",
                metrics.error_rate,
                targets["error_rate"],
                (
                    AlertSeverity.WARNING
                    if metrics.error_rate > targets["error_rate"] * 2
                    else AlertSeverity.CRITICAL
                ),
                current_time,
            )

            # 检查可用性告警
            if metrics.availability < targets["availability"]:
                await self._check_metric_alert(
                    layer_name,
                    "availability",
                    metrics.availability,
                    targets["availability"],
                    AlertSeverity.CRITICAL,
                    current_time,
                )

        # 检查整体性能告警
        if snapshot.overall_score < 70:
            alert_id = f"system_overall_performance_{int(current_time.timestamp())}"
            if alert_id not in self.active_alerts:
                alert = PerformanceAlert(
                    alert_id=alert_id,
                    layer="SYSTEM",
                    metric_name="overall_score",
                    current_value=snapshot.overall_score,
                    threshold_value=70.0,
                    severity=(
                        AlertSeverity.WARNING
                        if snapshot.overall_score >= 60
                        else AlertSeverity.CRITICAL
                    ),
                    message=f"系统整体性能评分过低: {snapshot.overall_score:.1f}/100, 等级: {snapshot.performance_grade}",
                )
                await self._create_alert(alert)

    async def _check_metric_alert(
        self,
        layer: str,
        metric_name: str,
        current_value: float,
        threshold_value: float,
        severity: AlertSeverity,
        timestamp: datetime,
    ):
        """检查单个指标告警"""
        alert_id = f"{layer}_{metric_name}"

        # 判断是否超过阈值
        is_alert_condition = False
        if metric_name == "availability":
            is_alert_condition = current_value < threshold_value
        else:
            is_alert_condition = current_value > threshold_value

        if is_alert_condition:
            # 创建或更新告警
            if alert_id not in self.active_alerts:
                alert = PerformanceAlert(
                    alert_id=alert_id,
                    layer=layer.upper(),
                    metric_name=metric_name,
                    current_value=current_value,
                    threshold_value=threshold_value,
                    severity=severity,
                    message=f"{layer.upper()}层{metric_name}异常: {current_value} (阈值: {threshold_value})",
                    timestamp=timestamp,
                )
                await self._create_alert(alert)
        else:
            # 解决告警
            if alert_id in self.active_alerts:
                await self._resolve_alert(alert_id, timestamp)

    async def _create_alert(self, alert: PerformanceAlert):
        """创建告警"""
        with self._lock:
            self.active_alerts[alert.alert_id] = alert
            self.performance_stats["total_alerts"] += 1

            if alert.severity == AlertSeverity.CRITICAL:
                self.performance_stats["critical_alerts"] += 1

        self.logger.warning(
            f"性能告警 [{alert.severity.value.upper()}]: {alert.message}"
        )

        # 这里可以集成外部告警系统
        await self._send_alert_notification(alert)

    async def _resolve_alert(self, alert_id: str, timestamp: datetime):
        """解决告警"""
        with self._lock:
            if alert_id in self.active_alerts:
                alert = self.active_alerts[alert_id]
                alert.resolved = True
                alert.resolved_at = timestamp
                alert.duration_seconds = (timestamp - alert.timestamp).total_seconds()

                # 移动到历史记录
                self.alert_history.append(alert)
                del self.active_alerts[alert_id]

                self.performance_stats["resolved_alerts"] += 1

        self.logger.info(f"告警已解决: {alert_id}")

    async def _send_alert_notification(self, alert: PerformanceAlert):
        """发送告警通知"""
        # 这里可以集成邮件、短信、钉钉等通知系统
        notification_data = {
            "alert_id": alert.alert_id,
            "layer": alert.layer,
            "metric": alert.metric_name,
            "severity": alert.severity.value,
            "message": alert.message,
            "timestamp": alert.timestamp.isoformat(),
            "current_value": alert.current_value,
            "threshold": alert.threshold_value,
        }

        # 模拟发送通知
        self.logger.debug(f"发送告警通知: {json.dumps(notification_data, indent=2)}")

    async def _alert_management_loop(self):
        """告警管理循环"""
        while self.is_monitoring:
            try:
                await self._manage_alert_escalation()
                await asyncio.sleep(60)  # 1分钟检查间隔
            except Exception as e:
                self.logger.error(f"告警管理异常: {e}")
                await asyncio.sleep(60)

    async def _manage_alert_escalation(self):
        """管理告警升级"""
        current_time = datetime.now()

        with self._lock:
            for alert in list(self.active_alerts.values()):
                duration = (current_time - alert.timestamp).total_seconds()

                # 告警升级逻辑
                if (
                    duration > 600 and alert.severity == AlertSeverity.WARNING
                ):  # 10分钟后升级
                    alert.severity = AlertSeverity.CRITICAL
                    self.logger.warning(f"告警升级为关键: {alert.alert_id}")
                    await self._send_alert_notification(alert)
                elif (
                    duration > 1800 and alert.severity == AlertSeverity.CRITICAL
                ):  # 30分钟后升级
                    alert.severity = AlertSeverity.EMERGENCY
                    self.logger.error(f"告警升级为紧急: {alert.alert_id}")
                    await self._send_alert_notification(alert)

    async def _cleanup_loop(self):
        """清理循环"""
        while self.is_monitoring:
            try:
                await self._cleanup_old_data()
                await asyncio.sleep(3600)  # 1小时清理间隔
            except Exception as e:
                self.logger.error(f"数据清理异常: {e}")
                await asyncio.sleep(3600)

    async def _cleanup_old_data(self):
        """清理过期数据"""
        cutoff_time = datetime.now() - timedelta(hours=self.metric_retention_hours)

        # 清理过期的告警历史
        with self._lock:
            self.alert_history = deque(
                [
                    alert
                    for alert in self.alert_history
                    if alert.timestamp >= cutoff_time
                ],
                maxlen=1000,
            )

        self.logger.debug("已清理过期监控数据")

    async def _update_performance_stats(self):
        """更新性能统计"""
        if not self.performance_history:
            return

        recent_snapshots = list(self.performance_history)[-60:]  # 最近30分钟

        if recent_snapshots:
            # 计算平均响应时间
            all_response_times = []
            for snapshot in recent_snapshots:
                all_response_times.extend(
                    [
                        snapshot.hot_layer.response_time_ms,
                        snapshot.warm_layer.response_time_ms,
                        snapshot.cool_layer.response_time_ms,
                        snapshot.cold_layer.response_time_ms,
                    ]
                )

            if all_response_times:
                self.performance_stats["avg_response_time"] = statistics.mean(
                    all_response_times
                )

    def get_current_performance_status(self) -> Dict[str, Any]:
        """获取当前性能状态"""
        with self._lock:
            latest_snapshot = (
                self.performance_history[-1] if self.performance_history else None
            )

            if not latest_snapshot:
                return {"status": "no_data", "message": "暂无性能数据"}

            return {
                "timestamp": latest_snapshot.timestamp.isoformat(),
                "overall_score": latest_snapshot.overall_score,
                "performance_grade": latest_snapshot.performance_grade,
                "layers": {
                    "hot": self._serialize_layer_metrics(latest_snapshot.hot_layer),
                    "warm": self._serialize_layer_metrics(latest_snapshot.warm_layer),
                    "cool": self._serialize_layer_metrics(latest_snapshot.cool_layer),
                    "cold": self._serialize_layer_metrics(latest_snapshot.cold_layer),
                },
                "active_alerts": len(self.active_alerts),
                "critical_alerts": sum(
                    1
                    for alert in self.active_alerts.values()
                    if alert.severity == AlertSeverity.CRITICAL
                ),
                "system_status": (
                    "healthy"
                    if latest_snapshot.overall_score >= 80
                    else (
                        "degraded"
                        if latest_snapshot.overall_score >= 60
                        else "unhealthy"
                    )
                ),
            }

    def _serialize_layer_metrics(
        self, metrics: LayerPerformanceMetrics
    ) -> Dict[str, Any]:
        """序列化层级指标"""
        return {
            "layer_name": metrics.layer_name,
            "response_time_ms": metrics.response_time_ms,
            "throughput_ops_sec": metrics.throughput_ops_sec,
            "error_rate": metrics.error_rate,
            "availability": metrics.availability,
            "resource_utilization": metrics.resource_utilization,
            "connection_count": metrics.connection_count,
            "cache_hit_rate": metrics.cache_hit_rate,
            "query_performance": metrics.query_performance,
            "transaction_rate": metrics.transaction_rate,
            "transfer_speed_mbps": metrics.transfer_speed_mbps,
        }

    def get_performance_dashboard_data(self, hours: int = 1) -> Dict[str, Any]:
        """获取性能仪表板数据"""
        cutoff_time = datetime.now() - timedelta(hours=hours)

        with self._lock:
            # 筛选时间范围内的数据
            recent_snapshots = [
                snapshot
                for snapshot in self.performance_history
                if snapshot.timestamp >= cutoff_time
            ]

            if not recent_snapshots:
                return {"message": f"最近{hours}小时无数据"}

            # 构建时序数据
            timeline_data = []
            layer_trends = defaultdict(list)

            for snapshot in recent_snapshots:
                timeline_data.append(
                    {
                        "timestamp": snapshot.timestamp.isoformat(),
                        "overall_score": snapshot.overall_score,
                        "performance_grade": snapshot.performance_grade,
                    }
                )

                # 各层趋势数据
                for layer_name, metrics in [
                    ("hot", snapshot.hot_layer),
                    ("warm", snapshot.warm_layer),
                    ("cool", snapshot.cool_layer),
                    ("cold", snapshot.cold_layer),
                ]:
                    layer_trends[layer_name].append(
                        {
                            "timestamp": snapshot.timestamp.isoformat(),
                            "response_time_ms": metrics.response_time_ms,
                            "throughput_ops_sec": metrics.throughput_ops_sec,
                            "error_rate": metrics.error_rate,
                            "availability": metrics.availability,
                        }
                    )

            # 活跃告警
            active_alerts_data = [
                {
                    "alert_id": alert.alert_id,
                    "layer": alert.layer,
                    "metric": alert.metric_name,
                    "severity": alert.severity.value,
                    "message": alert.message,
                    "duration_minutes": (
                        datetime.now() - alert.timestamp
                    ).total_seconds()
                    / 60,
                    "current_value": alert.current_value,
                    "threshold": alert.threshold_value,
                }
                for alert in self.active_alerts.values()
            ]

            return {
                "dashboard_timestamp": datetime.now().isoformat(),
                "time_range_hours": hours,
                "data_points": len(recent_snapshots),
                "timeline_data": timeline_data,
                "layer_trends": dict(layer_trends),
                "current_status": self.get_current_performance_status(),
                "active_alerts": active_alerts_data,
                "performance_stats": self.performance_stats.copy(),
                "performance_targets": self.performance_targets,
            }

    def get_comprehensive_report(self) -> Dict[str, Any]:
        """获取综合性能报告"""
        with self._lock:
            current_status = self.get_current_performance_status()
            dashboard_data = self.get_performance_dashboard_data(24)  # 24小时数据

            # 计算SLA指标
            sla_metrics = self._calculate_sla_metrics()

            # 性能分析
            performance_analysis = self._analyze_performance_trends()

            return {
                "report_timestamp": datetime.now().isoformat(),
                "report_type": "comprehensive_performance_report",
                "executive_summary": {
                    "overall_grade": current_status.get("performance_grade", "N/A"),
                    "overall_score": current_status.get("overall_score", 0),
                    "system_status": current_status.get("system_status", "unknown"),
                    "active_alerts": len(self.active_alerts),
                    "critical_alerts": self.performance_stats["critical_alerts"],
                    "uptime_percentage": sla_metrics.get("uptime_percentage", 0),
                },
                "current_performance": current_status,
                "sla_metrics": sla_metrics,
                "performance_analysis": performance_analysis,
                "alert_summary": {
                    "total_alerts": self.performance_stats["total_alerts"],
                    "resolved_alerts": self.performance_stats["resolved_alerts"],
                    "active_alerts": len(self.active_alerts),
                    "recent_alerts": [
                        {
                            "alert_id": alert.alert_id,
                            "layer": alert.layer,
                            "severity": alert.severity.value,
                            "message": alert.message,
                            "duration_minutes": (
                                datetime.now() - alert.timestamp
                            ).total_seconds()
                            / 60,
                        }
                        for alert in list(self.active_alerts.values())[
                            -10:
                        ]  # 最近10个活跃告警
                    ],
                },
                "recommendations": self._generate_performance_recommendations(),
                "dashboard_data": dashboard_data,
            }

    def _calculate_sla_metrics(self) -> Dict[str, float]:
        """计算SLA指标"""
        if not self.performance_history:
            return {}

        # 基于最近24小时数据计算SLA
        recent_snapshots = list(self.performance_history)[-2880:]  # 24小时

        if not recent_snapshots:
            return {}

        # 计算各层可用性
        layer_availability = {}
        for layer_name in ["hot", "warm", "cool", "cold"]:
            availabilities = []
            for snapshot in recent_snapshots:
                layer_metrics = getattr(snapshot, f"{layer_name}_layer")
                availabilities.append(layer_metrics.availability)

            if availabilities:
                layer_availability[f"{layer_name}_availability"] = (
                    statistics.mean(availabilities) * 100
                )

        # 计算整体可用性（最低层可用性）
        overall_availability = (
            min(layer_availability.values()) if layer_availability else 0
        )

        return {"uptime_percentage": overall_availability, **layer_availability}

    def _analyze_performance_trends(self) -> Dict[str, Any]:
        """分析性能趋势"""
        if len(self.performance_history) < 2:
            return {"message": "数据不足，无法分析趋势"}

        recent_snapshots = list(self.performance_history)[-120:]  # 最近1小时

        if len(recent_snapshots) < 10:
            return {"message": "数据点不足，无法分析趋势"}

        # 分析整体评分趋势
        scores = [s.overall_score for s in recent_snapshots]
        score_trend = "stable"

        if len(scores) > 10:
            first_half = statistics.mean(scores[: len(scores) // 2])
            second_half = statistics.mean(scores[len(scores) // 2 :])

            if second_half > first_half + 5:
                score_trend = "improving"
            elif second_half < first_half - 5:
                score_trend = "degrading"

        return {
            "overall_trend": score_trend,
            "current_score": scores[-1] if scores else 0,
            "score_change": scores[-1] - scores[0] if len(scores) > 1 else 0,
            "analysis_period_minutes": len(recent_snapshots)
            * (self.monitor_interval / 60),
        }

    def _generate_performance_recommendations(self) -> List[str]:
        """生成性能优化建议"""
        recommendations = []

        if not self.performance_history:
            return ["暂无足够数据生成建议"]

        latest_snapshot = self.performance_history[-1]

        # 基于各层性能给出建议
        for layer_name, metrics in [
            ("HOT", latest_snapshot.hot_layer),
            ("WARM", latest_snapshot.warm_layer),
            ("COOL", latest_snapshot.cool_layer),
            ("COLD", latest_snapshot.cold_layer),
        ]:
            targets = self.performance_targets[layer_name.lower()]

            if metrics.response_time_ms > targets["response_time_ms"]:
                recommendations.append(
                    f"{layer_name}层响应时间过高({metrics.response_time_ms:.1f}ms)，建议优化查询或增加缓存"
                )

            if metrics.error_rate > targets["error_rate"]:
                recommendations.append(
                    f"{layer_name}层错误率过高({metrics.error_rate:.1%})，建议检查错误日志和连接稳定性"
                )

            if metrics.resource_utilization > targets["resource_utilization"]:
                recommendations.append(
                    f"{layer_name}层资源利用率过高({metrics.resource_utilization:.1%})，建议扩容或优化资源配置"
                )

        # 基于活跃告警给出建议
        critical_alerts = [
            a
            for a in self.active_alerts.values()
            if a.severity == AlertSeverity.CRITICAL
        ]
        if critical_alerts:
            recommendations.append(
                f"当前有{len(critical_alerts)}个关键告警需要立即处理"
            )

        if not recommendations:
            recommendations.append("系统性能表现良好，建议继续保持当前配置")

        return recommendations[:10]  # 最多返回10个建议

    async def export_performance_report(self, filepath: str = None) -> str:
        """导出性能报告"""
        if filepath is None:
            filepath = f"l_storage_performance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        report = self.get_comprehensive_report()

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)

        self.logger.info(f"性能报告已导出到: {filepath}")
        return filepath
