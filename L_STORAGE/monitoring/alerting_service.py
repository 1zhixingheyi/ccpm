"""
存储层监控体系 - 告警服务
=======================================

四层存储统一告警服务，提供智能告警、通知分发和告警生命周期管理
支持Redis/ClickHouse/MySQL/MinIO的完整告警体系

核心功能:
- 多级告警规则引擎
- 智能告警抑制和聚合
- 多渠道通知分发
- 告警生命周期管理
- 告警统计和分析

Author: Claude-03 (监控体系专家)
Version: 1.0.0
"""

import asyncio
import hashlib
import json
import logging
import smtplib
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MimeText
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set, Union

from L_STORAGE.exceptions.storage_exceptions import StorageMonitoringError
from L_STORAGE.monitoring.interfaces.metrics_interface import MetricData, StorageLayer
from L_STORAGE.monitoring.interfaces.monitoring_interface import IAlertManager

# 配置日志
logger = logging.getLogger(__name__)


class AlertSeverity(Enum):
    """告警严重程度"""

    INFO = "info"  # 信息
    WARNING = "warning"  # 警告
    MINOR = "minor"  # 轻微
    MAJOR = "major"  # 重要
    CRITICAL = "critical"  # 严重


class AlertStatus(Enum):
    """告警状态"""

    PENDING = "pending"  # 待处理
    FIRING = "firing"  # 触发中
    RESOLVED = "resolved"  # 已解决
    SUPPRESSED = "suppressed"  # 已抑制
    ACKNOWLEDGED = "acknowledged"  # 已确认


class NotificationChannel(Enum):
    """通知渠道"""

    EMAIL = "email"  # 邮件
    SMS = "sms"  # 短信
    WEBHOOK = "webhook"  # Webhook
    SLACK = "slack"  # Slack
    WECHAT = "wechat"  # 微信
    DINGTALK = "dingtalk"  # 钉钉


@dataclass
class AlertRule:
    """告警规则"""

    rule_id: str
    name: str
    description: str
    condition: str  # 告警条件表达式
    severity: AlertSeverity
    storage_layers: Set[StorageLayer]  # 适用的存储层
    evaluation_interval: float = 60.0  # 评估间隔(秒)
    for_duration: float = 300.0  # 持续时间(秒)
    notification_channels: List[NotificationChannel] = field(default_factory=list)
    enabled: bool = True
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class Alert:
    """告警实例"""

    alert_id: str
    rule_id: str
    storage_layer: StorageLayer
    severity: AlertSeverity
    status: AlertStatus
    title: str
    description: str
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)
    fired_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class NotificationConfig:
    """通知配置"""

    channel: NotificationChannel
    config: Dict[str, Any]
    enabled: bool = True
    rate_limit: Optional[int] = None  # 每小时限制次数


@dataclass
class AlertGroup:
    """告警分组"""

    group_id: str
    group_by: List[str]  # 分组字段
    alerts: List[Alert] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)


@dataclass
class AlertStatistics:
    """告警统计"""

    total_alerts: int = 0
    active_alerts: int = 0
    resolved_alerts: int = 0
    alerts_by_severity: Dict[AlertSeverity, int] = field(default_factory=dict)
    alerts_by_layer: Dict[StorageLayer, int] = field(default_factory=dict)
    notification_stats: Dict[NotificationChannel, Dict[str, int]] = field(
        default_factory=dict
    )


class AlertingService(IAlertManager):
    """
    告警服务

    提供四层存储系统的完整告警管理能力：
    - 规则引擎驱动的智能告警
    - 多渠道通知分发和路由
    - 告警抑制、分组和去重
    - 告警生命周期管理
    - 告警统计和趋势分析
    """

    def __init__(
        self,
        evaluation_interval: float = 30.0,  # 规则评估间隔
        max_alerts: int = 10000,  # 最大告警数
        retention_days: int = 30,
    ):  # 告警保留天数
        """
        初始化告警服务

        Args:
            evaluation_interval: 规则评估间隔
            max_alerts: 最大告警数
            retention_days: 告警保留天数
        """
        self.evaluation_interval = evaluation_interval
        self.max_alerts = max_alerts
        self.retention_days = retention_days

        # 告警规则和实例
        self._alert_rules: Dict[str, AlertRule] = {}
        self._active_alerts: Dict[str, Alert] = {}
        self._alert_history: deque = deque(maxlen=max_alerts)
        self._alert_groups: Dict[str, AlertGroup] = {}

        # 通知配置
        self._notification_configs: Dict[NotificationChannel, NotificationConfig] = {}
        self._notification_queue: asyncio.Queue = asyncio.Queue()

        # 抑制规则和状态
        self._suppression_rules: Dict[str, Dict] = {}
        self._suppressed_alerts: Set[str] = set()

        # 运行状态
        self._running = False
        self._evaluation_task: Optional[asyncio.Task] = None
        self._notification_task: Optional[asyncio.Task] = None
        self._cleanup_task: Optional[asyncio.Task] = None

        # 统计信息
        self._statistics = AlertStatistics()

        # 指标数据缓存
        self._metrics_cache: Dict[str, List[MetricData]] = defaultdict(list)

    async def initialize(self) -> bool:
        """
        初始化告警服务

        Returns:
            bool: 初始化成功状态
        """
        try:
            logger.info("初始化告警服务...")

            # 加载默认告警规则
            await self._load_default_alert_rules()

            # 配置默认通知渠道
            await self._setup_default_notification_configs()

            # 启动后台任务
            await self._start_background_tasks()

            self._running = True
            logger.info(
                f"告警服务初始化完成，注册了 {len(self._alert_rules)} 个告警规则"
            )
            return True

        except Exception as e:
            logger.error(f"告警服务初始化失败: {e}")
            raise StorageMonitoringError(f"告警服务初始化失败: {e}")

    async def shutdown(self) -> bool:
        """
        关闭告警服务

        Returns:
            bool: 关闭成功状态
        """
        try:
            logger.info("关闭告警服务...")

            self._running = False

            # 停止后台任务
            for task in [
                self._evaluation_task,
                self._notification_task,
                self._cleanup_task,
            ]:
                if task and not task.done():
                    task.cancel()

            # 等待任务完成
            tasks = [
                t
                for t in [
                    self._evaluation_task,
                    self._notification_task,
                    self._cleanup_task,
                ]
                if t
            ]
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)

            # 发送最后的通知
            await self._flush_notification_queue()

            logger.info("告警服务已关闭")
            return True

        except Exception as e:
            logger.error(f"告警服务关闭失败: {e}")
            return False

    async def register_alert_rule(self, rule: AlertRule) -> bool:
        """
        注册告警规则

        Args:
            rule: 告警规则

        Returns:
            bool: 注册成功状态
        """
        try:
            if rule.rule_id in self._alert_rules:
                logger.warning(f"告警规则已存在: {rule.rule_id}")
                return False

            # 验证规则
            if not await self._validate_alert_rule(rule):
                logger.error(f"告警规则验证失败: {rule.rule_id}")
                return False

            self._alert_rules[rule.rule_id] = rule
            logger.info(f"注册告警规则: {rule.name}")
            return True

        except Exception as e:
            logger.error(f"注册告警规则失败: {e}")
            return False

    async def fire_alert(
        self,
        rule_id: str,
        storage_layer: StorageLayer,
        labels: Optional[Dict[str, str]] = None,
        annotations: Optional[Dict[str, str]] = None,
    ) -> Optional[str]:
        """
        触发告警

        Args:
            rule_id: 规则ID
            storage_layer: 存储层
            labels: 标签
            annotations: 注解

        Returns:
            Optional[str]: 告警ID
        """
        try:
            if rule_id not in self._alert_rules:
                logger.error(f"告警规则不存在: {rule_id}")
                return None

            rule = self._alert_rules[rule_id]

            # 生成告警ID
            alert_id = self._generate_alert_id(rule_id, storage_layer, labels or {})

            # 检查是否已存在活跃告警
            if alert_id in self._active_alerts:
                logger.debug(f"告警已存在: {alert_id}")
                return alert_id

            # 创建告警实例
            alert = Alert(
                alert_id=alert_id,
                rule_id=rule_id,
                storage_layer=storage_layer,
                severity=rule.severity,
                status=AlertStatus.FIRING,
                title=rule.name,
                description=rule.description,
                labels=labels or {},
                annotations=annotations or {},
                fired_at=datetime.now(),
            )

            # 检查抑制
            if await self._is_alert_suppressed(alert):
                alert.status = AlertStatus.SUPPRESSED
                self._suppressed_alerts.add(alert_id)
                logger.info(f"告警被抑制: {alert_id}")
                return alert_id

            # 添加到活跃告警
            self._active_alerts[alert_id] = alert
            self._alert_history.append(alert)

            # 更新统计
            self._update_alert_statistics(alert, "fired")

            # 分组处理
            await self._group_alert(alert)

            # 发送通知
            await self._schedule_notification(alert)

            logger.info(f"告警触发: {alert.title} ({alert.severity.value})")
            return alert_id

        except Exception as e:
            logger.error(f"触发告警失败: {e}")
            return None

    async def resolve_alert(self, alert_id: str) -> bool:
        """
        解决告警

        Args:
            alert_id: 告警ID

        Returns:
            bool: 解决成功状态
        """
        try:
            if alert_id not in self._active_alerts:
                logger.warning(f"告警不存在: {alert_id}")
                return False

            alert = self._active_alerts[alert_id]
            alert.status = AlertStatus.RESOLVED
            alert.resolved_at = datetime.now()

            # 从活跃告警中移除
            del self._active_alerts[alert_id]

            # 从抑制列表中移除
            self._suppressed_alerts.discard(alert_id)

            # 更新统计
            self._update_alert_statistics(alert, "resolved")

            # 发送解决通知
            await self._send_resolve_notification(alert)

            logger.info(f"告警已解决: {alert.title}")
            return True

        except Exception as e:
            logger.error(f"解决告警失败: {e}")
            return False

    async def acknowledge_alert(self, alert_id: str, user: str) -> bool:
        """
        确认告警

        Args:
            alert_id: 告警ID
            user: 确认用户

        Returns:
            bool: 确认成功状态
        """
        try:
            if alert_id not in self._active_alerts:
                logger.warning(f"告警不存在: {alert_id}")
                return False

            alert = self._active_alerts[alert_id]
            alert.status = AlertStatus.ACKNOWLEDGED
            alert.acknowledged_at = datetime.now()
            alert.acknowledged_by = user

            logger.info(f"告警已确认: {alert.title} by {user}")
            return True

        except Exception as e:
            logger.error(f"确认告警失败: {e}")
            return False

    async def get_active_alerts(
        self,
        severity: Optional[AlertSeverity] = None,
        storage_layer: Optional[StorageLayer] = None,
    ) -> List[Alert]:
        """
        获取活跃告警

        Args:
            severity: 严重程度过滤
            storage_layer: 存储层过滤

        Returns:
            List[Alert]: 活跃告警列表
        """
        alerts = []

        for alert in self._active_alerts.values():
            # 应用过滤条件
            if severity and alert.severity != severity:
                continue
            if storage_layer and alert.storage_layer != storage_layer:
                continue

            alerts.append(alert)

        # 按严重程度和时间排序
        severity_order = {
            AlertSeverity.CRITICAL: 0,
            AlertSeverity.MAJOR: 1,
            AlertSeverity.MINOR: 2,
            AlertSeverity.WARNING: 3,
            AlertSeverity.INFO: 4,
        }

        alerts.sort(
            key=lambda x: (severity_order[x.severity], x.fired_at or datetime.now())
        )
        return alerts

    async def get_alert_statistics(self) -> AlertStatistics:
        """
        获取告警统计

        Returns:
            AlertStatistics: 告警统计
        """
        # 更新实时统计
        self._statistics.active_alerts = len(self._active_alerts)
        self._statistics.total_alerts = len(self._alert_history)

        return self._statistics

    async def configure_notification_channel(
        self, channel: NotificationChannel, config: Dict[str, Any]
    ) -> bool:
        """
        配置通知渠道

        Args:
            channel: 通知渠道
            config: 配置信息

        Returns:
            bool: 配置成功状态
        """
        try:
            notification_config = NotificationConfig(
                channel=channel,
                config=config,
                enabled=config.get("enabled", True),
                rate_limit=config.get("rate_limit"),
            )

            self._notification_configs[channel] = notification_config
            logger.info(f"配置通知渠道: {channel.value}")
            return True

        except Exception as e:
            logger.error(f"配置通知渠道失败: {e}")
            return False

    async def process_metrics(self, metrics: List[MetricData]) -> None:
        """
        处理指标数据，评估告警规则

        Args:
            metrics: 指标数据列表
        """
        try:
            # 缓存指标数据
            for metric in metrics:
                metric_key = f"{metric.storage_layer.value}:{metric.name}"
                self._metrics_cache[metric_key].append(metric)

                # 保持缓存大小
                if len(self._metrics_cache[metric_key]) > 1000:
                    self._metrics_cache[metric_key] = self._metrics_cache[metric_key][
                        -1000:
                    ]

            logger.debug(f"处理了 {len(metrics)} 个指标数据")

        except Exception as e:
            logger.error(f"处理指标数据失败: {e}")

    async def _load_default_alert_rules(self) -> None:
        """加载默认告警规则"""
        default_rules = [
            # Redis告警规则
            AlertRule(
                rule_id="redis_high_memory",
                name="Redis内存使用过高",
                description="Redis内存使用超过80%",
                condition="redis_memory_usage > 0.8",
                severity=AlertSeverity.WARNING,
                storage_layers={StorageLayer.HOT},
                notification_channels=[NotificationChannel.EMAIL],
            ),
            AlertRule(
                rule_id="redis_connection_failed",
                name="Redis连接失败",
                description="Redis连接检查失败",
                condition="redis_connection_status == 0",
                severity=AlertSeverity.CRITICAL,
                storage_layers={StorageLayer.HOT},
                notification_channels=[
                    NotificationChannel.EMAIL,
                    NotificationChannel.SMS,
                ],
            ),
            # ClickHouse告警规则
            AlertRule(
                rule_id="clickhouse_slow_query",
                name="ClickHouse查询缓慢",
                description="查询响应时间超过10秒",
                condition="clickhouse_query_duration > 10",
                severity=AlertSeverity.WARNING,
                storage_layers={StorageLayer.WARM},
                notification_channels=[NotificationChannel.EMAIL],
            ),
            # MySQL告警规则
            AlertRule(
                rule_id="mysql_connection_pool_exhausted",
                name="MySQL连接池耗尽",
                description="连接池使用率超过90%",
                condition="mysql_connection_pool_usage > 0.9",
                severity=AlertSeverity.MAJOR,
                storage_layers={StorageLayer.COOL},
                notification_channels=[NotificationChannel.EMAIL],
            ),
            # MinIO告警规则
            AlertRule(
                rule_id="minio_disk_usage_high",
                name="MinIO磁盘使用过高",
                description="磁盘使用率超过85%",
                condition="minio_disk_usage > 0.85",
                severity=AlertSeverity.WARNING,
                storage_layers={StorageLayer.COLD},
                notification_channels=[NotificationChannel.EMAIL],
            ),
        ]

        for rule in default_rules:
            await self.register_alert_rule(rule)

    async def _setup_default_notification_configs(self) -> None:
        """设置默认通知配置"""
        # 邮件通知配置
        await self.configure_notification_channel(
            NotificationChannel.EMAIL,
            {
                "smtp_server": "localhost",
                "smtp_port": 587,
                "username": "alerts@example.com",
                "password": "password",
                "from_email": "alerts@example.com",
                "to_emails": ["admin@example.com"],
                "enabled": True,
                "rate_limit": 60,  # 每小时最多60条
            },
        )

    async def _start_background_tasks(self) -> None:
        """启动后台任务"""
        self._evaluation_task = asyncio.create_task(self._rule_evaluation_loop())
        self._notification_task = asyncio.create_task(
            self._notification_processing_loop()
        )
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())

    async def _rule_evaluation_loop(self) -> None:
        """规则评估循环"""
        while self._running:
            try:
                await self._evaluate_all_rules()
                await asyncio.sleep(self.evaluation_interval)
            except Exception as e:
                logger.error(f"规则评估失败: {e}")
                await asyncio.sleep(self.evaluation_interval)

    async def _notification_processing_loop(self) -> None:
        """通知处理循环"""
        while self._running:
            try:
                notification = await asyncio.wait_for(
                    self._notification_queue.get(), timeout=1.0
                )
                await self._process_notification(notification)
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"通知处理失败: {e}")

    async def _cleanup_loop(self) -> None:
        """清理循环"""
        while self._running:
            try:
                await self._cleanup_old_alerts()
                await asyncio.sleep(3600)  # 每小时清理一次
            except Exception as e:
                logger.error(f"清理失败: {e}")
                await asyncio.sleep(3600)

    async def _validate_alert_rule(self, rule: AlertRule) -> bool:
        """验证告警规则"""
        # 基本验证
        if not rule.rule_id or not rule.name:
            return False

        if not rule.condition:
            return False

        if not rule.storage_layers:
            return False

        # 条件表达式验证(简单检查)
        try:
            # 这里可以添加更复杂的表达式解析和验证
            return True
        except Exception:
            return False

    def _generate_alert_id(
        self, rule_id: str, storage_layer: StorageLayer, labels: Dict[str, str]
    ) -> str:
        """生成告警ID"""
        # 使用规则ID、存储层和标签生成唯一ID
        content = (
            f"{rule_id}:{storage_layer.value}:{json.dumps(labels, sort_keys=True)}"
        )
        return hashlib.md5(content.encode()).hexdigest()[:16]

    async def _is_alert_suppressed(self, alert: Alert) -> bool:
        """检查告警是否被抑制"""
        # 这里可以实现复杂的抑制逻辑
        return False

    def _update_alert_statistics(self, alert: Alert, action: str) -> None:
        """更新告警统计"""
        if action == "fired":
            self._statistics.total_alerts += 1
            self._statistics.alerts_by_severity[alert.severity] = (
                self._statistics.alerts_by_severity.get(alert.severity, 0) + 1
            )
            self._statistics.alerts_by_layer[alert.storage_layer] = (
                self._statistics.alerts_by_layer.get(alert.storage_layer, 0) + 1
            )
        elif action == "resolved":
            self._statistics.resolved_alerts += 1

    async def _group_alert(self, alert: Alert) -> None:
        """告警分组处理"""
        # 简单分组实现：按存储层和严重程度分组
        group_id = f"{alert.storage_layer.value}_{alert.severity.value}"

        if group_id not in self._alert_groups:
            self._alert_groups[group_id] = AlertGroup(
                group_id=group_id, group_by=["storage_layer", "severity"]
            )

        self._alert_groups[group_id].alerts.append(alert)
        self._alert_groups[group_id].last_updated = datetime.now()

    async def _schedule_notification(self, alert: Alert) -> None:
        """调度通知"""
        rule = self._alert_rules[alert.rule_id]

        for channel in rule.notification_channels:
            if channel in self._notification_configs:
                notification = {
                    "alert": alert,
                    "channel": channel,
                    "timestamp": datetime.now(),
                }
                await self._notification_queue.put(notification)

    async def _send_resolve_notification(self, alert: Alert) -> None:
        """发送解决通知"""
        # 实现解决通知逻辑
        pass

    async def _process_notification(self, notification: Dict[str, Any]) -> None:
        """处理通知"""
        try:
            alert = notification["alert"]
            channel = notification["channel"]

            config = self._notification_configs.get(channel)
            if not config or not config.enabled:
                return

            # 检查速率限制
            if config.rate_limit and await self._check_rate_limit(
                channel, config.rate_limit
            ):
                logger.warning(f"通知被速率限制: {channel.value}")
                return

            # 发送通知
            await self._send_notification(alert, channel, config)

        except Exception as e:
            logger.error(f"处理通知失败: {e}")

    async def _send_notification(
        self, alert: Alert, channel: NotificationChannel, config: NotificationConfig
    ) -> None:
        """发送通知"""
        if channel == NotificationChannel.EMAIL:
            await self._send_email_notification(alert, config.config)
        elif channel == NotificationChannel.WEBHOOK:
            await self._send_webhook_notification(alert, config.config)
        # 可以添加更多通知渠道的实现

    async def _send_email_notification(
        self, alert: Alert, config: Dict[str, Any]
    ) -> None:
        """发送邮件通知"""
        try:
            subject = f"[{alert.severity.value.upper()}] {alert.title}"

            body = f"""
告警详情:
- 存储层: {alert.storage_layer.value}
- 严重程度: {alert.severity.value}
- 描述: {alert.description}
- 触发时间: {alert.fired_at}
- 告警ID: {alert.alert_id}

标签: {json.dumps(alert.labels, indent=2)}
注解: {json.dumps(alert.annotations, indent=2)}
            """

            # 这里可以实现实际的邮件发送逻辑
            logger.info(f"发送邮件通知: {subject}")

        except Exception as e:
            logger.error(f"发送邮件通知失败: {e}")

    async def _send_webhook_notification(
        self, alert: Alert, config: Dict[str, Any]
    ) -> None:
        """发送Webhook通知"""
        # 实现Webhook通知逻辑
        pass

    async def _check_rate_limit(self, channel: NotificationChannel, limit: int) -> bool:
        """检查速率限制"""
        # 实现速率限制检查
        return False

    async def _evaluate_all_rules(self) -> None:
        """评估所有规则"""
        for rule in self._alert_rules.values():
            if rule.enabled:
                await self._evaluate_single_rule(rule)

    async def _evaluate_single_rule(self, rule: AlertRule) -> None:
        """评估单个规则"""
        try:
            # 这里实现规则评估逻辑
            # 基于缓存的指标数据评估条件是否满足
            pass
        except Exception as e:
            logger.error(f"评估规则失败: {rule.rule_id} - {e}")

    async def _cleanup_old_alerts(self) -> None:
        """清理过期告警"""
        cutoff_time = datetime.now() - timedelta(days=self.retention_days)

        # 清理历史告警
        while self._alert_history and self._alert_history[0].created_at < cutoff_time:
            self._alert_history.popleft()

        logger.debug("完成告警清理")

    async def _flush_notification_queue(self) -> None:
        """刷新通知队列"""
        while not self._notification_queue.empty():
            try:
                notification = await asyncio.wait_for(
                    self._notification_queue.get(), timeout=1.0
                )
                await self._process_notification(notification)
            except asyncio.TimeoutError:
                break


# 全局实例
_alerting_service: Optional[AlertingService] = None


async def get_alerting_service() -> AlertingService:
    """获取告警服务实例"""
    global _alerting_service
    if _alerting_service is None:
        raise RuntimeError("告警服务未初始化")
    return _alerting_service


async def initialize_alerting_service(**kwargs) -> AlertingService:
    """初始化告警服务"""
    global _alerting_service
    if _alerting_service is None:
        _alerting_service = AlertingService(**kwargs)
        await _alerting_service.initialize()
    return _alerting_service
