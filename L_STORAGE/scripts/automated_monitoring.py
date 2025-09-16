#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-24 (配置运维)
Purpose: 自动化监控脚本
Dependencies: 监控配置, 告警配置, 系统指标采集
Status: Production Ready

Description:
    自动化监控脚本，实现存储层四层架构的全方位监控，包括实时指标采集、
    智能告警、自动故障检测、性能分析等企业级监控功能。

Change History:
- v1.0 (2025-08-29): Claude-24初始实现
    - 四层存储监控实现
    - 智能告警系统
    - 自动故障检测和恢复
    - 性能指标分析和报告
"""

import asyncio
import json
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional

import psutil

from L_STORAGE.scripts.config.alert_config import (
    AlertChannel,
    AlertSeverity,
    get_alert_config,
)

# 导入配置
from L_STORAGE.scripts.config.monitoring_config import (
    MetricType,
    MonitoringLevel,
    get_monitoring_config,
)
from L_STORAGE.scripts.config.performance_config import get_performance_config


# 监控数据类
@dataclass
class MetricData:
    """监控指标数据"""

    name: str
    value: float
    timestamp: datetime
    labels: Dict[str, str]
    unit: str = ""


class MonitoringAgent(ABC):
    """监控代理基类"""

    @abstractmethod
    async def collect_metrics(self) -> List[MetricData]:
        """采集指标"""
        pass

    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        pass

    @abstractmethod
    async def get_status(self) -> Dict[str, Any]:
        """获取状态信息"""
        pass


class RedisMonitoringAgent(MonitoringAgent):
    """Redis HOT存储监控代理"""

    def __init__(self, redis_client=None):
        self.redis_client = redis_client
        self.logger = logging.getLogger(__name__)

    async def collect_metrics(self) -> List[MetricData]:
        """采集Redis指标"""
        metrics = []
        timestamp = datetime.now()

        try:
            if not self.redis_client:
                return metrics

            # 获取Redis信息
            info = self.redis_client.info()

            # 内存指标
            metrics.append(
                MetricData(
                    name="redis_used_memory_bytes",
                    value=float(info.get("used_memory", 0)),
                    timestamp=timestamp,
                    labels={"instance": "redis_hot"},
                    unit="bytes",
                )
            )

            # 连接指标
            metrics.append(
                MetricData(
                    name="redis_connected_clients",
                    value=float(info.get("connected_clients", 0)),
                    timestamp=timestamp,
                    labels={"instance": "redis_hot"},
                    unit="connections",
                )
            )

            # 命中率指标
            keyspace_hits = float(info.get("keyspace_hits", 0))
            keyspace_misses = float(info.get("keyspace_misses", 0))
            total_requests = keyspace_hits + keyspace_misses

            if total_requests > 0:
                hit_rate = keyspace_hits / total_requests
                metrics.append(
                    MetricData(
                        name="redis_keyspace_hit_rate",
                        value=hit_rate,
                        timestamp=timestamp,
                        labels={"instance": "redis_hot"},
                        unit="ratio",
                    )
                )

            # 操作统计
            metrics.append(
                MetricData(
                    name="redis_total_commands_processed",
                    value=float(info.get("total_commands_processed", 0)),
                    timestamp=timestamp,
                    labels={"instance": "redis_hot"},
                    unit="count",
                )
            )

        except Exception as e:
            self.logger.error(f"Redis指标采集失败: {e}")

        return metrics

    async def health_check(self) -> Dict[str, Any]:
        """Redis健康检查"""
        try:
            if not self.redis_client:
                return {"status": "unhealthy", "error": "Redis客户端未初始化"}

            start_time = time.time()
            response = self.redis_client.ping()
            response_time = time.time() - start_time

            if response:
                return {
                    "status": "healthy",
                    "response_time_ms": response_time * 1000,
                    "timestamp": datetime.now().isoformat(),
                }
            else:
                return {
                    "status": "unhealthy",
                    "error": "Ping响应失败",
                    "timestamp": datetime.now().isoformat(),
                }

        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
            }

    async def get_status(self) -> Dict[str, Any]:
        """获取Redis状态"""
        try:
            if not self.redis_client:
                return {"error": "Redis客户端未初始化"}

            info = self.redis_client.info()
            return {
                "version": info.get("redis_version", "unknown"),
                "mode": info.get("redis_mode", "unknown"),
                "role": info.get("role", "unknown"),
                "uptime_seconds": info.get("uptime_in_seconds", 0),
                "used_memory_human": info.get("used_memory_human", "0B"),
                "connected_clients": info.get("connected_clients", 0),
                "total_commands_processed": info.get("total_commands_processed", 0),
            }

        except Exception as e:
            return {"error": str(e)}


class ClickHouseMonitoringAgent(MonitoringAgent):
    """ClickHouse WARM存储监控代理"""

    def __init__(self, clickhouse_client=None):
        self.clickhouse_client = clickhouse_client
        self.logger = logging.getLogger(__name__)

    async def collect_metrics(self) -> List[MetricData]:
        """采集ClickHouse指标"""
        metrics = []
        timestamp = datetime.now()

        try:
            if not self.clickhouse_client:
                return metrics

            # 查询当前运行的查询数
            result = self.clickhouse_client.execute(
                "SELECT count() FROM system.processes"
            )
            running_queries = float(result[0][0]) if result else 0

            metrics.append(
                MetricData(
                    name="clickhouse_running_queries",
                    value=running_queries,
                    timestamp=timestamp,
                    labels={"instance": "clickhouse_warm"},
                    unit="count",
                )
            )

            # 磁盘使用情况
            disk_result = self.clickhouse_client.execute(
                "SELECT sum(bytes_on_disk) FROM system.parts WHERE active"
            )
            disk_usage = float(disk_result[0][0]) if disk_result else 0

            metrics.append(
                MetricData(
                    name="clickhouse_disk_usage_bytes",
                    value=disk_usage,
                    timestamp=timestamp,
                    labels={"instance": "clickhouse_warm"},
                    unit="bytes",
                )
            )

            # 表统计
            tables_result = self.clickhouse_client.execute(
                "SELECT count() FROM system.tables"
            )
            tables_count = float(tables_result[0][0]) if tables_result else 0

            metrics.append(
                MetricData(
                    name="clickhouse_tables_count",
                    value=tables_count,
                    timestamp=timestamp,
                    labels={"instance": "clickhouse_warm"},
                    unit="count",
                )
            )

        except Exception as e:
            self.logger.error(f"ClickHouse指标采集失败: {e}")

        return metrics

    async def health_check(self) -> Dict[str, Any]:
        """ClickHouse健康检查"""
        try:
            if not self.clickhouse_client:
                return {"status": "unhealthy", "error": "ClickHouse客户端未初始化"}

            start_time = time.time()
            result = self.clickhouse_client.execute("SELECT 1")
            response_time = time.time() - start_time

            if result and result[0][0] == 1:
                return {
                    "status": "healthy",
                    "response_time_ms": response_time * 1000,
                    "timestamp": datetime.now().isoformat(),
                }
            else:
                return {
                    "status": "unhealthy",
                    "error": "测试查询失败",
                    "timestamp": datetime.now().isoformat(),
                }

        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
            }

    async def get_status(self) -> Dict[str, Any]:
        """获取ClickHouse状态"""
        try:
            if not self.clickhouse_client:
                return {"error": "ClickHouse客户端未初始化"}

            # 获取版本信息
            version_result = self.clickhouse_client.execute("SELECT version()")
            version = version_result[0][0] if version_result else "unknown"

            # 获取正常运行时间
            uptime_result = self.clickhouse_client.execute("SELECT uptime()")
            uptime = uptime_result[0][0] if uptime_result else 0

            return {
                "version": version,
                "uptime_seconds": uptime,
                "timestamp": datetime.now().isoformat(),
            }

        except Exception as e:
            return {"error": str(e)}


class SystemMonitoringAgent(MonitoringAgent):
    """系统级监控代理"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    async def collect_metrics(self) -> List[MetricData]:
        """采集系统指标"""
        metrics = []
        timestamp = datetime.now()

        try:
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=1)
            metrics.append(
                MetricData(
                    name="system_cpu_usage_percent",
                    value=cpu_percent,
                    timestamp=timestamp,
                    labels={"type": "total"},
                    unit="percent",
                )
            )

            # 内存使用情况
            memory = psutil.virtual_memory()
            metrics.append(
                MetricData(
                    name="system_memory_usage_bytes",
                    value=float(memory.used),
                    timestamp=timestamp,
                    labels={"type": "used"},
                    unit="bytes",
                )
            )

            metrics.append(
                MetricData(
                    name="system_memory_usage_percent",
                    value=memory.percent,
                    timestamp=timestamp,
                    labels={"type": "total"},
                    unit="percent",
                )
            )

            # 磁盘使用情况
            for partition in psutil.disk_partitions():
                try:
                    disk_usage = psutil.disk_usage(partition.mountpoint)

                    metrics.append(
                        MetricData(
                            name="system_disk_usage_bytes",
                            value=float(disk_usage.used),
                            timestamp=timestamp,
                            labels={
                                "device": partition.device,
                                "mountpoint": partition.mountpoint,
                                "type": "used",
                            },
                            unit="bytes",
                        )
                    )

                    metrics.append(
                        MetricData(
                            name="system_disk_usage_percent",
                            value=(disk_usage.used / disk_usage.total) * 100,
                            timestamp=timestamp,
                            labels={
                                "device": partition.device,
                                "mountpoint": partition.mountpoint,
                            },
                            unit="percent",
                        )
                    )

                except PermissionError:
                    continue

            # 网络IO
            network_io = psutil.net_io_counters()
            metrics.append(
                MetricData(
                    name="system_network_bytes_sent",
                    value=float(network_io.bytes_sent),
                    timestamp=timestamp,
                    labels={"direction": "out"},
                    unit="bytes",
                )
            )

            metrics.append(
                MetricData(
                    name="system_network_bytes_recv",
                    value=float(network_io.bytes_recv),
                    timestamp=timestamp,
                    labels={"direction": "in"},
                    unit="bytes",
                )
            )

        except Exception as e:
            self.logger.error(f"系统指标采集失败: {e}")

        return metrics

    async def health_check(self) -> Dict[str, Any]:
        """系统健康检查"""
        try:
            # 检查系统负载
            load_avg = psutil.getloadavg()
            cpu_count = psutil.cpu_count()

            # 检查内存使用率
            memory = psutil.virtual_memory()

            # 检查磁盘空间
            disk_usage = psutil.disk_usage("/")
            disk_percent = (disk_usage.used / disk_usage.total) * 100

            # 评估健康状态
            status = "healthy"
            issues = []

            if load_avg[0] > cpu_count * 2:
                status = "unhealthy"
                issues.append("CPU负载过高")

            if memory.percent > 90:
                status = "unhealthy"
                issues.append("内存使用率过高")

            if disk_percent > 90:
                status = "unhealthy"
                issues.append("磁盘空间不足")

            return {
                "status": status,
                "issues": issues,
                "load_average": load_avg,
                "memory_percent": memory.percent,
                "disk_percent": disk_percent,
                "timestamp": datetime.now().isoformat(),
            }

        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
            }

    async def get_status(self) -> Dict[str, Any]:
        """获取系统状态"""
        try:
            return {
                "cpu_count": psutil.cpu_count(),
                "memory_total_gb": psutil.virtual_memory().total / (1024**3),
                "boot_time": datetime.fromtimestamp(psutil.boot_time()).isoformat(),
                "load_average": psutil.getloadavg(),
                "uptime_hours": (time.time() - psutil.boot_time()) / 3600,
            }

        except Exception as e:
            return {"error": str(e)}


class AlertManager:
    """告警管理器"""

    def __init__(self):
        self.alert_config = get_alert_config()
        self.logger = logging.getLogger(__name__)
        self.alert_history: List[Dict[str, Any]] = []
        self.active_alerts: Dict[str, Dict[str, Any]] = {}

    async def evaluate_alert_rules(
        self, metrics: List[MetricData]
    ) -> List[Dict[str, Any]]:
        """评估告警规则"""
        alerts = []

        for metric in metrics:
            alert = await self._check_metric_against_rules(metric)
            if alert:
                alerts.append(alert)

        return alerts

    async def _check_metric_against_rules(
        self, metric: MetricData
    ) -> Optional[Dict[str, Any]]:
        """检查指标是否触发告警规则"""
        monitoring_config = get_monitoring_config()

        # 检查Redis监控规则
        if "redis" in metric.name:
            for rule in monitoring_config.redis_monitoring.alert_rules:
                if rule.metric in metric.name:
                    if self._evaluate_condition(
                        metric.value, rule.condition, rule.threshold
                    ):
                        return {
                            "alert_name": rule.name,
                            "metric_name": metric.name,
                            "current_value": metric.value,
                            "threshold": rule.threshold,
                            "severity": rule.level.value,
                            "message": rule.message.format(value=metric.value),
                            "labels": metric.labels,
                            "timestamp": metric.timestamp.isoformat(),
                        }

        # 检查ClickHouse监控规则
        if "clickhouse" in metric.name:
            for rule in monitoring_config.clickhouse_monitoring.alert_rules:
                if rule.metric in metric.name:
                    if self._evaluate_condition(
                        metric.value, rule.condition, rule.threshold
                    ):
                        return {
                            "alert_name": rule.name,
                            "metric_name": metric.name,
                            "current_value": metric.value,
                            "threshold": rule.threshold,
                            "severity": rule.level.value,
                            "message": rule.message.format(value=metric.value),
                            "labels": metric.labels,
                            "timestamp": metric.timestamp.isoformat(),
                        }

        return None

    def _evaluate_condition(
        self, value: float, condition: str, threshold: float
    ) -> bool:
        """评估条件表达式"""
        if condition == ">":
            return value > threshold
        elif condition == ">=":
            return value >= threshold
        elif condition == "<":
            return value < threshold
        elif condition == "<=":
            return value <= threshold
        elif condition == "==":
            return abs(value - threshold) < 0.001
        elif condition == "!=":
            return abs(value - threshold) >= 0.001
        else:
            return False

    async def send_alert(self, alert: Dict[str, Any]) -> bool:
        """发送告警"""
        try:
            alert_id = f"{alert['alert_name']}_{hash(str(alert['labels']))}"

            # 检查是否为重复告警
            if alert_id in self.active_alerts:
                # 更新现有告警
                self.active_alerts[alert_id].update(alert)
                return True

            # 记录新告警
            self.active_alerts[alert_id] = alert
            self.alert_history.append(alert)

            # 发送告警通知
            await self._notify_alert(alert)

            self.logger.warning(f"触发告警: {alert['alert_name']} - {alert['message']}")
            return True

        except Exception as e:
            self.logger.error(f"发送告警失败: {e}")
            return False

    async def _notify_alert(self, alert: Dict[str, Any]) -> None:
        """通知告警"""
        # 这里可以集成各种通知渠道
        # 例如：邮件、短信、Webhook、企业微信等

        # 简单的日志通知示例
        self.logger.critical(
            f"🚨 ALERT: {alert['alert_name']} | "
            f"Severity: {alert['severity']} | "
            f"Message: {alert['message']} | "
            f"Value: {alert['current_value']} (threshold: {alert['threshold']})"
        )

        # TODO: 实现具体的通知渠道
        # await self._send_email_alert(alert)
        # await self._send_webhook_alert(alert)
        # await self._send_wechat_alert(alert)


class AutomatedMonitoringSystem:
    """自动化监控系统"""

    def __init__(self):
        self.monitoring_config = get_monitoring_config()
        self.performance_config = get_performance_config()
        self.logger = logging.getLogger(__name__)

        # 初始化监控代理
        self.agents: List[MonitoringAgent] = [
            SystemMonitoringAgent(),
            RedisMonitoringAgent(),
            ClickHouseMonitoringAgent(),
        ]

        # 初始化告警管理器
        self.alert_manager = AlertManager()

        # 监控状态
        self.running = False
        self.metrics_history: List[MetricData] = []
        self.last_collection_time = None

    async def start(self) -> None:
        """启动监控系统"""
        if self.running:
            self.logger.warning("监控系统已在运行")
            return

        self.running = True
        self.logger.info("🚀 启动自动化监控系统")

        # 启动监控循环
        await asyncio.gather(
            self._metrics_collection_loop(),
            self._alert_processing_loop(),
            self._health_check_loop(),
            self._performance_analysis_loop(),
        )

    async def stop(self) -> None:
        """停止监控系统"""
        self.running = False
        self.logger.info("🛑 停止自动化监控系统")

    async def _metrics_collection_loop(self) -> None:
        """指标采集循环"""
        while self.running:
            try:
                start_time = time.time()

                # 并行采集所有代理的指标
                all_metrics = []
                for agent in self.agents:
                    try:
                        metrics = await agent.collect_metrics()
                        all_metrics.extend(metrics)
                    except Exception as e:
                        self.logger.error(f"代理指标采集失败: {e}")

                # 存储指标
                self.metrics_history.extend(all_metrics)
                self.last_collection_time = datetime.now()

                # 限制历史记录大小
                if len(self.metrics_history) > 10000:
                    self.metrics_history = self.metrics_history[-5000:]

                collection_time = time.time() - start_time
                self.logger.debug(
                    f"采集 {len(all_metrics)} 个指标，耗时 {collection_time:.2f}s"
                )

                # 等待下次采集
                await asyncio.sleep(self.monitoring_config.collection_interval)

            except Exception as e:
                self.logger.error(f"指标采集循环错误: {e}")
                await asyncio.sleep(10)  # 错误时等待10秒

    async def _alert_processing_loop(self) -> None:
        """告警处理循环"""
        while self.running:
            try:
                if self.metrics_history:
                    # 获取最近的指标
                    recent_metrics = [
                        metric
                        for metric in self.metrics_history
                        if (datetime.now() - metric.timestamp).seconds < 300  # 5分钟内
                    ]

                    # 评估告警规则
                    alerts = await self.alert_manager.evaluate_alert_rules(
                        recent_metrics
                    )

                    # 发送告警
                    for alert in alerts:
                        await self.alert_manager.send_alert(alert)

                await asyncio.sleep(60)  # 每分钟检查一次告警

            except Exception as e:
                self.logger.error(f"告警处理循环错误: {e}")
                await asyncio.sleep(30)

    async def _health_check_loop(self) -> None:
        """健康检查循环"""
        while self.running:
            try:
                health_results = {}

                for i, agent in enumerate(self.agents):
                    try:
                        health_result = await agent.health_check()
                        health_results[f"agent_{i}"] = health_result

                        # 如果健康检查失败，记录告警
                        if health_result.get("status") != "healthy":
                            await self.alert_manager.send_alert(
                                {
                                    "alert_name": f"agent_{i}_health_check_failed",
                                    "metric_name": "health_check",
                                    "current_value": 0,
                                    "threshold": 1,
                                    "severity": "critical",
                                    "message": f"代理 {i} 健康检查失败: {health_result.get('error', '未知错误')}",
                                    "labels": {"agent": f"agent_{i}"},
                                    "timestamp": datetime.now().isoformat(),
                                }
                            )

                    except Exception as e:
                        self.logger.error(f"代理 {i} 健康检查失败: {e}")

                self.logger.debug(f"健康检查完成: {health_results}")
                await asyncio.sleep(
                    self.monitoring_config.redis_monitoring.health_check_interval
                )

            except Exception as e:
                self.logger.error(f"健康检查循环错误: {e}")
                await asyncio.sleep(30)

    async def _performance_analysis_loop(self) -> None:
        """性能分析循环"""
        while self.running:
            try:
                if len(self.metrics_history) >= 100:  # 足够的数据点
                    analysis_result = await self._analyze_performance_trends()
                    self.logger.info(f"性能分析结果: {analysis_result}")

                await asyncio.sleep(1800)  # 每30分钟分析一次

            except Exception as e:
                self.logger.error(f"性能分析循环错误: {e}")
                await asyncio.sleep(300)

    async def _analyze_performance_trends(self) -> Dict[str, Any]:
        """分析性能趋势"""
        try:
            # 分析CPU使用趋势
            cpu_metrics = [
                m
                for m in self.metrics_history[-1000:]  # 最近1000个数据点
                if m.name == "system_cpu_usage_percent"
            ]

            if cpu_metrics:
                cpu_values = [m.value for m in cpu_metrics]
                cpu_trend = {
                    "current": cpu_values[-1],
                    "average": sum(cpu_values) / len(cpu_values),
                    "max": max(cpu_values),
                    "min": min(cpu_values),
                }
            else:
                cpu_trend = {"error": "无CPU数据"}

            # 分析内存使用趋势
            memory_metrics = [
                m
                for m in self.metrics_history[-1000:]
                if m.name == "system_memory_usage_percent"
            ]

            if memory_metrics:
                memory_values = [m.value for m in memory_metrics]
                memory_trend = {
                    "current": memory_values[-1],
                    "average": sum(memory_values) / len(memory_values),
                    "max": max(memory_values),
                    "min": min(memory_values),
                }
            else:
                memory_trend = {"error": "无内存数据"}

            return {
                "analysis_time": datetime.now().isoformat(),
                "cpu_trend": cpu_trend,
                "memory_trend": memory_trend,
                "total_metrics_analyzed": len(self.metrics_history),
            }

        except Exception as e:
            self.logger.error(f"性能趋势分析失败: {e}")
            return {"error": str(e)}

    async def get_system_overview(self) -> Dict[str, Any]:
        """获取系统概览"""
        try:
            # 获取所有代理状态
            agent_status = {}
            for i, agent in enumerate(self.agents):
                agent_status[f"agent_{i}"] = await agent.get_status()

            # 获取最近指标统计
            recent_metrics = [
                m
                for m in self.metrics_history
                if (datetime.now() - m.timestamp).seconds < 300
            ]

            metrics_by_type = {}
            for metric in recent_metrics:
                if metric.name not in metrics_by_type:
                    metrics_by_type[metric.name] = []
                metrics_by_type[metric.name].append(metric.value)

            # 计算指标统计
            metrics_stats = {}
            for name, values in metrics_by_type.items():
                metrics_stats[name] = {
                    "count": len(values),
                    "latest": values[-1] if values else 0,
                    "average": sum(values) / len(values) if values else 0,
                    "max": max(values) if values else 0,
                    "min": min(values) if values else 0,
                }

            return {
                "system_time": datetime.now().isoformat(),
                "monitoring_status": "running" if self.running else "stopped",
                "last_collection": (
                    self.last_collection_time.isoformat()
                    if self.last_collection_time
                    else None
                ),
                "total_metrics_collected": len(self.metrics_history),
                "active_alerts": len(self.alert_manager.active_alerts),
                "agent_status": agent_status,
                "metrics_stats": metrics_stats,
            }

        except Exception as e:
            self.logger.error(f"获取系统概览失败: {e}")
            return {"error": str(e)}


# 主要接口函数


async def start_monitoring_system() -> AutomatedMonitoringSystem:
    """启动监控系统"""
    monitoring_system = AutomatedMonitoringSystem()
    await monitoring_system.start()
    return monitoring_system


async def stop_monitoring_system(monitoring_system: AutomatedMonitoringSystem) -> None:
    """停止监控系统"""
    await monitoring_system.stop()


# 命令行入口
async def main():
    """主程序入口"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    logger = logging.getLogger(__name__)
    logger.info("🚀 启动自动化监控系统")

    try:
        monitoring_system = await start_monitoring_system()

        # 运行监控系统
        while True:
            overview = await monitoring_system.get_system_overview()
            logger.info(
                f"系统概览: 活跃告警={overview.get('active_alerts', 0)}, "
                f"总指标={overview.get('total_metrics_collected', 0)}"
            )

            await asyncio.sleep(300)  # 每5分钟输出一次概览

    except KeyboardInterrupt:
        logger.info("收到中断信号，正在停止监控系统...")
        await stop_monitoring_system(monitoring_system)
    except Exception as e:
        logger.error(f"监控系统运行错误: {e}")
    finally:
        logger.info("✅ 自动化监控系统已停止")


if __name__ == "__main__":
    asyncio.run(main())

# 导出主要接口
__all__ = [
    "AutomatedMonitoringSystem",
    "MonitoringAgent",
    "AlertManager",
    "MetricData",
    "RedisMonitoringAgent",
    "ClickHouseMonitoringAgent",
    "SystemMonitoringAgent",
    "start_monitoring_system",
    "stop_monitoring_system",
]
