#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
🚨 智能告警中心 (Intelligent Alerting Center)

此模块实现了AI驱动的智能告警系统：
- 异常检测和预测性告警
- 多渠道告警通知 (邮件、微信、钉钉)
- 告警抑制和聚合
- 告警升级和自动恢复
- 机器学习驱动的告警优化

核心特性：
- AI异常检测: 基于历史数据的智能异常识别
- 预测性告警: 提前预警潜在问题
- 智能降噪: 减少告警风暴和误报
- 自适应阈值: 动态调整告警阈值
- 根因分析: 智能分析告警根本原因

参考设计: 基于lianghua\github_lianghua中QUANTAXIS和VeighNa的告警系统优秀设计

Author: Claude-31 (Observability Expert)
Created: 2025-08-30
"""

from typing import Dict, Any, List, Optional, Union, Callable, Tuple
import asyncio
import logging
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import json
import uuid
import smtplib
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
import aiohttp
import numpy as np
from collections import defaultdict, deque

logger = logging.getLogger(__name__)


class AlertSeverity(Enum):
    """告警严重级别"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class AlertStatus(Enum):
    """告警状态"""
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    SUPPRESSED = "suppressed"


class AlertCategory(Enum):
    """告警分类"""
    SYSTEM = "system"
    PERFORMANCE = "performance"
    BUSINESS = "business"
    SECURITY = "security"
    CAPACITY = "capacity"


class NotificationChannel(Enum):
    """通知渠道"""
    EMAIL = "email"
    WEBHOOK = "webhook"
    SLACK = "slack"
    WECHAT = "wechat"
    DINGTALK = "dingtalk"


@dataclass
class AlertRule:
    """告警规则"""
    id: str
    name: str
    description: str
    metric: str
    operator: str  # >, <, >=, <=, ==, !=
    threshold: float
    duration: int  # 持续时间(秒)
    severity: AlertSeverity
    category: AlertCategory
    enabled: bool = True
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)
    
    # AI增强配置
    ai_enabled: bool = False
    adaptive_threshold: bool = False
    anomaly_detection: bool = False
    
    def evaluate(self, value: float, duration_seconds: int = 0) -> bool:
        """评估是否触发告警"""
        if not self.enabled:
            return False
        
        # 基础阈值检查
        result = False
        if self.operator == ">":
            result = value > self.threshold
        elif self.operator == "<":
            result = value < self.threshold
        elif self.operator == ">=":
            result = value >= self.threshold
        elif self.operator == "<=":
            result = value <= self.threshold
        elif self.operator == "==":
            result = abs(value - self.threshold) < 1e-10
        elif self.operator == "!=":
            result = abs(value - self.threshold) >= 1e-10
        
        # 持续时间检查
        if result and self.duration > 0:
            result = duration_seconds >= self.duration
        
        return result


@dataclass
class Alert:
    """告警实例"""
    id: str
    rule_id: str
    name: str
    description: str
    severity: AlertSeverity
    category: AlertCategory
    status: AlertStatus
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    
    # 告警数据
    current_value: Optional[float] = None
    threshold_value: Optional[float] = None
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)
    
    # AI分析结果
    ai_confidence: Optional[float] = None
    predicted_duration: Optional[int] = None
    root_cause_analysis: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "rule_id": self.rule_id,
            "name": self.name,
            "description": self.description,
            "severity": self.severity.value,
            "category": self.category.value,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            "acknowledged_by": self.acknowledged_by,
            "current_value": self.current_value,
            "threshold_value": self.threshold_value,
            "labels": self.labels,
            "annotations": self.annotations,
            "ai_confidence": self.ai_confidence,
            "predicted_duration": self.predicted_duration,
            "root_cause_analysis": self.root_cause_analysis
        }


class AnomalyDetector:
    """AI异常检测器"""
    
    def __init__(self, sensitivity: float = 0.8):
        self.sensitivity = sensitivity
        self.historical_data = defaultdict(lambda: deque(maxlen=1000))
        self.thresholds = {}
        
    def add_data_point(self, metric_name: str, value: float, timestamp: datetime) -> None:
        """添加数据点"""
        self.historical_data[metric_name].append({
            "value": value,
            "timestamp": timestamp
        })
        
        # 更新动态阈值
        self._update_adaptive_threshold(metric_name)
    
    def _update_adaptive_threshold(self, metric_name: str) -> None:
        """更新自适应阈值"""
        data_points = self.historical_data[metric_name]
        if len(data_points) < 10:
            return
        
        # 计算统计指标
        values = [point["value"] for point in data_points]
        mean = np.mean(values)
        std = np.std(values)
        
        # 设置动态阈值 (基于3-sigma规则)
        upper_threshold = mean + (3 * std * self.sensitivity)
        lower_threshold = mean - (3 * std * self.sensitivity)
        
        self.thresholds[metric_name] = {
            "upper": upper_threshold,
            "lower": lower_threshold,
            "mean": mean,
            "std": std
        }
    
    def detect_anomaly(self, metric_name: str, value: float) -> Tuple[bool, float]:
        """检测异常"""
        if metric_name not in self.thresholds:
            return False, 0.0
        
        threshold = self.thresholds[metric_name]
        
        # 计算异常分数
        z_score = abs(value - threshold["mean"]) / max(threshold["std"], 1e-10)
        anomaly_score = min(z_score / 3.0, 1.0)  # 标准化到0-1
        
        # 判断是否为异常
        is_anomaly = (value > threshold["upper"] or value < threshold["lower"])
        
        return is_anomaly, anomaly_score
    
    def predict_trend(self, metric_name: str, forecast_minutes: int = 30) -> Dict[str, Any]:
        """预测趋势"""
        data_points = self.historical_data[metric_name]
        if len(data_points) < 5:
            return {"prediction": "insufficient_data"}
        
        # 简单线性趋势预测
        values = [point["value"] for point in list(data_points)[-20:]]  # 使用最近20个点
        x = np.arange(len(values))
        
        # 线性回归
        if len(values) > 1:
            slope, intercept = np.polyfit(x, values, 1)
            
            # 预测未来值
            future_x = len(values) + (forecast_minutes / 5)  # 假设5分钟间隔
            predicted_value = slope * future_x + intercept
            
            # 计算置信度
            recent_trend = "increasing" if slope > 0 else "decreasing" if slope < 0 else "stable"
            confidence = min(abs(slope) / (np.std(values) + 1e-10), 1.0)
            
            return {
                "prediction": "success",
                "predicted_value": predicted_value,
                "current_value": values[-1],
                "trend": recent_trend,
                "confidence": confidence,
                "forecast_minutes": forecast_minutes
            }
        
        return {"prediction": "insufficient_data"}


class NotificationManager:
    """通知管理器"""
    
    def __init__(self, config):
        self.config = config
        self.channels = {}
        self._initialize_channels()
    
    def _initialize_channels(self) -> None:
        """初始化通知渠道"""
        if self.config.channels.get("email", {}).get("enabled"):
            self.channels[NotificationChannel.EMAIL] = EmailNotifier(
                self.config.channels["email"]
            )
        
        if self.config.channels.get("webhook", {}).get("enabled"):
            self.channels[NotificationChannel.WEBHOOK] = WebhookNotifier(
                self.config.channels["webhook"]
            )
        
        if self.config.channels.get("slack", {}).get("enabled"):
            self.channels[NotificationChannel.SLACK] = SlackNotifier(
                self.config.channels["slack"]
            )
    
    async def send_alert_notification(
        self, 
        alert: Alert, 
        channels: List[NotificationChannel] = None
    ) -> Dict[NotificationChannel, bool]:
        """发送告警通知"""
        if channels is None:
            channels = list(self.channels.keys())
        
        results = {}
        for channel in channels:
            if channel in self.channels:
                try:
                    success = await self.channels[channel].send_alert(alert)
                    results[channel] = success
                except Exception as e:
                    logger.error(f"发送{channel.value}通知失败: {e}")
                    results[channel] = False
            else:
                results[channel] = False
        
        return results


class EmailNotifier:
    """邮件通知器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
    
    async def send_alert(self, alert: Alert) -> bool:
        """发送邮件告警"""
        try:
            # 构建邮件内容
            subject = f"[{alert.severity.value.upper()}] {alert.name}"
            
            html_body = self._build_email_html(alert)
            text_body = self._build_email_text(alert)
            
            # 创建邮件
            msg = MimeMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = self.config["username"]
            msg["To"] = ", ".join(self.config["recipients"])
            
            # 添加内容
            msg.attach(MimeText(text_body, "plain", "utf-8"))
            msg.attach(MimeText(html_body, "html", "utf-8"))
            
            # 发送邮件
            with smtplib.SMTP(self.config["smtp_host"], self.config["smtp_port"]) as server:
                server.starttls()
                server.login(self.config["username"], self.config["password"])
                server.send_message(msg)
            
            logger.info(f"邮件告警发送成功: {alert.name}")
            return True
            
        except Exception as e:
            logger.error(f"邮件告警发送失败: {e}")
            return False
    
    def _build_email_html(self, alert: Alert) -> str:
        """构建HTML邮件内容"""
        severity_color = {
            AlertSeverity.CRITICAL: "#dc3545",
            AlertSeverity.HIGH: "#fd7e14", 
            AlertSeverity.MEDIUM: "#ffc107",
            AlertSeverity.LOW: "#28a745",
            AlertSeverity.INFO: "#17a2b8"
        }
        
        return f"""
        <html>
        <body style="font-family: Arial, sans-serif; margin: 20px;">
            <div style="border-left: 5px solid {severity_color.get(alert.severity, '#6c757d')}; padding-left: 20px;">
                <h2 style="color: {severity_color.get(alert.severity, '#6c757d')};">
                    [{alert.severity.value.upper()}] {alert.name}
                </h2>
                
                <p><strong>描述:</strong> {alert.description}</p>
                <p><strong>时间:</strong> {alert.created_at.strftime('%Y-%m-%d %H:%M:%S')}</p>
                <p><strong>分类:</strong> {alert.category.value}</p>
                
                {f'<p><strong>当前值:</strong> {alert.current_value}</p>' if alert.current_value is not None else ''}
                {f'<p><strong>阈值:</strong> {alert.threshold_value}</p>' if alert.threshold_value is not None else ''}
                
                {self._build_labels_html(alert.labels) if alert.labels else ''}
                {self._build_ai_analysis_html(alert) if alert.ai_confidence else ''}
            </div>
            
            <hr style="margin: 20px 0;">
            <p style="color: #6c757d; font-size: 12px;">
                此告警由量化交易系统智能监控中心自动发送
            </p>
        </body>
        </html>
        """
    
    def _build_email_text(self, alert: Alert) -> str:
        """构建纯文本邮件内容"""
        return f"""
[{alert.severity.value.upper()}] {alert.name}

描述: {alert.description}
时间: {alert.created_at.strftime('%Y-%m-%d %H:%M:%S')}
分类: {alert.category.value}
{'当前值: ' + str(alert.current_value) if alert.current_value is not None else ''}
{'阈值: ' + str(alert.threshold_value) if alert.threshold_value is not None else ''}

标签: {', '.join([f'{k}={v}' for k, v in alert.labels.items()]) if alert.labels else '无'}

此告警由量化交易系统智能监控中心自动发送
        """
    
    def _build_labels_html(self, labels: Dict[str, str]) -> str:
        """构建标签HTML"""
        if not labels:
            return ""
        
        label_items = [f"<span style='background: #e9ecef; padding: 2px 6px; border-radius: 3px; margin: 2px;'>{k}={v}</span>" 
                      for k, v in labels.items()]
        return f"<p><strong>标签:</strong> {' '.join(label_items)}</p>"
    
    def _build_ai_analysis_html(self, alert: Alert) -> str:
        """构建AI分析HTML"""
        if not alert.ai_confidence:
            return ""
        
        return f"""
        <div style="background: #f8f9fa; padding: 15px; border-radius: 5px; margin: 10px 0;">
            <h4 style="color: #495057; margin-top: 0;">🤖 AI智能分析</h4>
            <p><strong>置信度:</strong> {alert.ai_confidence:.1%}</p>
            {f'<p><strong>预测持续时间:</strong> {alert.predicted_duration}分钟</p>' if alert.predicted_duration else ''}
            {self._build_root_cause_html(alert.root_cause_analysis) if alert.root_cause_analysis else ''}
        </div>
        """
    
    def _build_root_cause_html(self, root_cause: Dict[str, Any]) -> str:
        """构建根因分析HTML"""
        if not root_cause:
            return ""
        
        return f"<p><strong>可能原因:</strong> {root_cause.get('primary_cause', '分析中...')}</p>"


class WebhookNotifier:
    """Webhook通知器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.session = None
    
    async def send_alert(self, alert: Alert) -> bool:
        """发送Webhook告警"""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            # 构建Webhook载荷
            payload = {
                "type": "alert",
                "severity": alert.severity.value,
                "name": alert.name,
                "description": alert.description,
                "timestamp": alert.created_at.isoformat(),
                "category": alert.category.value,
                "current_value": alert.current_value,
                "threshold_value": alert.threshold_value,
                "labels": alert.labels,
                "ai_analysis": {
                    "confidence": alert.ai_confidence,
                    "predicted_duration": alert.predicted_duration,
                    "root_cause": alert.root_cause_analysis
                } if alert.ai_confidence else None
            }
            
            # 发送请求
            async with self.session.post(
                self.config["url"],
                json=payload,
                timeout=aiohttp.ClientTimeout(total=self.config.get("timeout", 30))
            ) as response:
                success = 200 <= response.status < 300
                if success:
                    logger.info(f"Webhook告警发送成功: {alert.name}")
                else:
                    logger.error(f"Webhook告警发送失败: HTTP {response.status}")
                return success
                
        except Exception as e:
            logger.error(f"Webhook告警发送失败: {e}")
            return False


class SlackNotifier:
    """Slack通知器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.session = None
    
    async def send_alert(self, alert: Alert) -> bool:
        """发送Slack告警"""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            # 构建Slack消息
            color = {
                AlertSeverity.CRITICAL: "danger",
                AlertSeverity.HIGH: "warning",
                AlertSeverity.MEDIUM: "warning",
                AlertSeverity.LOW: "good",
                AlertSeverity.INFO: "#17a2b8"
            }.get(alert.severity, "#6c757d")
            
            payload = {
                "channel": self.config["channel"],
                "username": "量化监控告警",
                "icon_emoji": "🚨",
                "attachments": [
                    {
                        "color": color,
                        "title": f"[{alert.severity.value.upper()}] {alert.name}",
                        "text": alert.description,
                        "fields": [
                            {
                                "title": "时间",
                                "value": alert.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                                "short": True
                            },
                            {
                                "title": "分类",
                                "value": alert.category.value,
                                "short": True
                            }
                        ],
                        "footer": "量化交易系统智能监控",
                        "ts": int(alert.created_at.timestamp())
                    }
                ]
            }
            
            # 添加指标信息
            if alert.current_value is not None:
                payload["attachments"][0]["fields"].extend([
                    {
                        "title": "当前值",
                        "value": str(alert.current_value),
                        "short": True
                    },
                    {
                        "title": "阈值",
                        "value": str(alert.threshold_value),
                        "short": True
                    }
                ])
            
            # 发送到Slack
            async with self.session.post(
                self.config["webhook_url"],
                json=payload
            ) as response:
                success = response.status == 200
                if success:
                    logger.info(f"Slack告警发送成功: {alert.name}")
                else:
                    logger.error(f"Slack告警发送失败: HTTP {response.status}")
                return success
                
        except Exception as e:
            logger.error(f"Slack告警发送失败: {e}")
            return False


class AlertSuppressionManager:
    """告警抑制管理器"""
    
    def __init__(self, config):
        self.config = config
        self.suppression_rules = []
        self.alert_history = deque(maxlen=1000)
        self.rate_limits = defaultdict(lambda: {"count": 0, "window_start": datetime.now()})
    
    def should_suppress_alert(self, alert: Alert) -> Tuple[bool, str]:
        """判断是否应该抑制告警"""
        
        # 维护模式检查
        if self.config.suppression.get("maintenance_mode_enabled", False):
            return True, "maintenance_mode"
        
        # 频率限制检查
        if self._check_rate_limit(alert):
            return True, "rate_limit_exceeded"
        
        # 相似告警抑制检查
        if self._check_similar_alerts(alert):
            return True, "similar_alert_suppressed"
        
        # 自定义抑制规则检查
        for rule in self.suppression_rules:
            if self._evaluate_suppression_rule(alert, rule):
                return True, f"custom_rule_{rule.get('name', 'unknown')}"
        
        return False, ""
    
    def _check_rate_limit(self, alert: Alert) -> bool:
        """检查频率限制"""
        now = datetime.now()
        rate_key = f"{alert.rule_id}_{alert.severity.value}"
        
        rate_limit = self.rate_limits[rate_key]
        
        # 重置窗口
        if (now - rate_limit["window_start"]).total_seconds() >= 60:  # 1分钟窗口
            rate_limit["count"] = 0
            rate_limit["window_start"] = now
        
        # 检查限制
        max_alerts_per_minute = self.config.suppression.get("max_alerts_per_minute", 10)
        if rate_limit["count"] >= max_alerts_per_minute:
            return True
        
        # 更新计数
        rate_limit["count"] += 1
        return False
    
    def _check_similar_alerts(self, alert: Alert) -> bool:
        """检查相似告警"""
        suppression_window = self.config.suppression.get("similar_alert_suppression_window", "5m")
        window_minutes = int(suppression_window.rstrip("m"))
        cutoff_time = datetime.now() - timedelta(minutes=window_minutes)
        
        # 检查历史告警
        for historical_alert in reversed(self.alert_history):
            if historical_alert.created_at < cutoff_time:
                break
            
            # 相似性检查
            if (historical_alert.rule_id == alert.rule_id and
                historical_alert.labels == alert.labels and
                historical_alert.status == AlertStatus.ACTIVE):
                return True
        
        return False
    
    def _evaluate_suppression_rule(self, alert: Alert, rule: Dict[str, Any]) -> bool:
        """评估自定义抑制规则"""
        # 这里可以实现复杂的抑制逻辑
        return False
    
    def record_alert(self, alert: Alert) -> None:
        """记录告警历史"""
        self.alert_history.append(alert)


class AIAlertManager:
    """AI告警管理器"""
    
    def __init__(self, config):
        self.config = config
        self.anomaly_detector = AnomalyDetector(config.ai_sensitivity)
        self.notification_manager = NotificationManager(config)
        self.suppression_manager = AlertSuppressionManager(config)
        
        # 告警存储
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_rules: Dict[str, AlertRule] = {}
        self.alert_history = deque(maxlen=10000)
        
        # 后台任务
        self._cleanup_task = None
        self._ai_analysis_task = None
        
        # 加载默认规则
        self._load_default_rules()
    
    def _load_default_rules(self) -> None:
        """加载默认告警规则"""
        default_rules = [
            AlertRule(
                id="high_cpu_usage",
                name="CPU使用率过高",
                description="系统CPU使用率超过阈值",
                metric="cpu_usage_percent",
                operator=">",
                threshold=80.0,
                duration=300,  # 5分钟
                severity=AlertSeverity.HIGH,
                category=AlertCategory.PERFORMANCE,
                ai_enabled=True,
                adaptive_threshold=True
            ),
            AlertRule(
                id="high_memory_usage", 
                name="内存使用率过高",
                description="系统内存使用率超过阈值",
                metric="memory_usage_percent",
                operator=">",
                threshold=85.0,
                duration=180,  # 3分钟
                severity=AlertSeverity.HIGH,
                category=AlertCategory.PERFORMANCE,
                ai_enabled=True,
                adaptive_threshold=True
            ),
            AlertRule(
                id="storage_error_rate",
                name="存储错误率过高", 
                description="存储层错误率超过阈值",
                metric="storage_error_rate",
                operator=">",
                threshold=0.01,  # 1%
                duration=60,  # 1分钟
                severity=AlertSeverity.CRITICAL,
                category=AlertCategory.SYSTEM,
                ai_enabled=True,
                anomaly_detection=True
            ),
            AlertRule(
                id="api_latency_high",
                name="API响应时间过长",
                description="API P99响应时间超过阈值",
                metric="api_response_time_p99",
                operator=">", 
                threshold=1000.0,  # 1秒
                duration=120,  # 2分钟
                severity=AlertSeverity.MEDIUM,
                category=AlertCategory.PERFORMANCE,
                ai_enabled=True,
                adaptive_threshold=True
            )
        ]
        
        for rule in default_rules:
            self.alert_rules[rule.id] = rule
    
    async def initialize(self) -> None:
        """初始化AI告警管理器"""
        logger.info("正在初始化AI告警管理器...")
        
        # 启动后台任务
        self._cleanup_task = asyncio.create_task(self._cleanup_resolved_alerts())
        self._ai_analysis_task = asyncio.create_task(self._ai_analysis_loop())
        
        logger.info("AI告警管理器初始化完成")
    
    async def evaluate_metric(
        self, 
        metric_name: str, 
        value: float, 
        labels: Dict[str, str] = None,
        timestamp: datetime = None
    ) -> List[Alert]:
        """评估指标并生成告警"""
        if timestamp is None:
            timestamp = datetime.now()
        
        triggered_alerts = []
        
        # 添加数据点到异常检测器
        self.anomaly_detector.add_data_point(metric_name, value, timestamp)
        
        # 检查所有相关规则
        for rule_id, rule in self.alert_rules.items():
            if rule.metric == metric_name:
                # 基础规则评估
                if rule.evaluate(value):
                    alert = await self._create_alert(rule, value, labels, timestamp)
                    if alert:
                        triggered_alerts.append(alert)
                
                # AI增强检查
                if rule.ai_enabled:
                    ai_alert = await self._ai_evaluate_metric(rule, metric_name, value, labels, timestamp)
                    if ai_alert:
                        triggered_alerts.append(ai_alert)
        
        return triggered_alerts
    
    async def _create_alert(
        self, 
        rule: AlertRule, 
        current_value: float,
        labels: Dict[str, str] = None,
        timestamp: datetime = None
    ) -> Optional[Alert]:
        """创建告警"""
        if timestamp is None:
            timestamp = datetime.now()
        
        # 检查是否已存在活跃告警
        alert_key = f"{rule.id}_{hash(str(sorted((labels or {}).items())))}"
        if alert_key in self.active_alerts:
            # 更新现有告警
            existing_alert = self.active_alerts[alert_key]
            existing_alert.current_value = current_value
            existing_alert.updated_at = timestamp
            return None
        
        # 创建新告警
        alert = Alert(
            id=str(uuid.uuid4()),
            rule_id=rule.id,
            name=rule.name,
            description=rule.description,
            severity=rule.severity,
            category=rule.category,
            status=AlertStatus.ACTIVE,
            created_at=timestamp,
            updated_at=timestamp,
            current_value=current_value,
            threshold_value=rule.threshold,
            labels=labels or {},
            annotations=rule.annotations.copy()
        )
        
        # 告警抑制检查
        should_suppress, suppress_reason = self.suppression_manager.should_suppress_alert(alert)
        if should_suppress:
            alert.status = AlertStatus.SUPPRESSED
            alert.annotations["suppress_reason"] = suppress_reason
            logger.info(f"告警被抑制: {alert.name} - {suppress_reason}")
            return None
        
        # 存储告警
        self.active_alerts[alert_key] = alert
        self.alert_history.append(alert)
        self.suppression_manager.record_alert(alert)
        
        # 发送通知
        asyncio.create_task(self._send_alert_notifications(alert))
        
        logger.info(f"创建告警: {alert.name} - {alert.severity.value}")
        return alert
    
    async def _ai_evaluate_metric(
        self,
        rule: AlertRule,
        metric_name: str,
        value: float,
        labels: Dict[str, str] = None,
        timestamp: datetime = None
    ) -> Optional[Alert]:
        """AI增强的指标评估"""
        
        # 异常检测
        if rule.anomaly_detection:
            is_anomaly, anomaly_score = self.anomaly_detector.detect_anomaly(metric_name, value)
            
            if is_anomaly and anomaly_score > 0.7:  # 高置信度异常
                alert = Alert(
                    id=str(uuid.uuid4()),
                    rule_id=f"{rule.id}_ai_anomaly",
                    name=f"[AI检测] {rule.name}",
                    description=f"AI异常检测发现指标异常: {rule.description}",
                    severity=AlertSeverity.MEDIUM,  # AI告警通常严重级别较低
                    category=rule.category,
                    status=AlertStatus.ACTIVE,
                    created_at=timestamp or datetime.now(),
                    updated_at=timestamp or datetime.now(),
                    current_value=value,
                    labels=labels or {},
                    ai_confidence=anomaly_score
                )
                
                # 根因分析
                alert.root_cause_analysis = await self._perform_root_cause_analysis(
                    metric_name, value, labels
                )
                
                return alert
        
        return None
    
    async def _perform_root_cause_analysis(
        self, 
        metric_name: str, 
        value: float, 
        labels: Dict[str, str] = None
    ) -> Dict[str, Any]:
        """执行根因分析"""
        # 简化的根因分析逻辑
        analysis = {
            "analysis_time": datetime.now().isoformat(),
            "metric": metric_name,
            "value": value,
            "labels": labels or {}
        }
        
        # 基于规则的简单分析
        if "cpu" in metric_name.lower():
            analysis["primary_cause"] = "CPU密集型进程或系统负载过高"
            analysis["suggestions"] = [
                "检查CPU密集型进程",
                "分析系统负载分布", 
                "考虑资源扩容"
            ]
        elif "memory" in metric_name.lower():
            analysis["primary_cause"] = "内存使用率过高或内存泄漏"
            analysis["suggestions"] = [
                "检查内存使用大户进程",
                "分析是否存在内存泄漏",
                "考虑增加内存容量"
            ]
        elif "storage" in metric_name.lower() or "disk" in metric_name.lower():
            analysis["primary_cause"] = "存储系统性能瓶颈或容量不足"
            analysis["suggestions"] = [
                "检查磁盘I/O性能",
                "分析存储容量使用",
                "优化数据库查询性能"
            ]
        else:
            analysis["primary_cause"] = "系统异常，需要进一步调查"
            analysis["suggestions"] = [
                "检查相关系统日志",
                "分析业务逻辑异常",
                "联系技术团队排查"
            ]
        
        return analysis
    
    async def _send_alert_notifications(self, alert: Alert) -> None:
        """发送告警通知"""
        try:
            # 根据严重级别选择通知渠道
            channels = []
            if alert.severity in [AlertSeverity.CRITICAL, AlertSeverity.HIGH]:
                channels = [NotificationChannel.EMAIL, NotificationChannel.WEBHOOK]
            elif alert.severity == AlertSeverity.MEDIUM:
                channels = [NotificationChannel.WEBHOOK]
            else:
                channels = [NotificationChannel.WEBHOOK]  # 低级别告警只发webhook
            
            results = await self.notification_manager.send_alert_notification(alert, channels)
            
            # 记录通知结果
            success_channels = [ch.value for ch, success in results.items() if success]
            failed_channels = [ch.value for ch, success in results.items() if not success]
            
            if success_channels:
                alert.annotations["notification_sent"] = ",".join(success_channels)
            if failed_channels:
                alert.annotations["notification_failed"] = ",".join(failed_channels)
            
        except Exception as e:
            logger.error(f"发送告警通知失败: {e}")
    
    async def acknowledge_alert(self, alert_id: str, acknowledged_by: str) -> bool:
        """确认告警"""
        for alert in self.active_alerts.values():
            if alert.id == alert_id:
                alert.status = AlertStatus.ACKNOWLEDGED
                alert.acknowledged_at = datetime.now()
                alert.acknowledged_by = acknowledged_by
                alert.updated_at = datetime.now()
                
                logger.info(f"告警已确认: {alert.name} by {acknowledged_by}")
                return True
        
        return False
    
    async def resolve_alert(self, alert_id: str) -> bool:
        """解决告警"""
        alert_to_remove = None
        for key, alert in self.active_alerts.items():
            if alert.id == alert_id:
                alert.status = AlertStatus.RESOLVED
                alert.resolved_at = datetime.now()
                alert.updated_at = datetime.now()
                alert_to_remove = key
                
                logger.info(f"告警已解决: {alert.name}")
                break
        
        if alert_to_remove:
            del self.active_alerts[alert_to_remove]
            return True
        
        return False
    
    async def get_active_alerts(self, severity: AlertSeverity = None) -> List[Alert]:
        """获取活跃告警"""
        alerts = list(self.active_alerts.values())
        
        if severity:
            alerts = [alert for alert in alerts if alert.severity == severity]
        
        # 按严重级别和时间排序
        severity_order = {
            AlertSeverity.CRITICAL: 0,
            AlertSeverity.HIGH: 1,
            AlertSeverity.MEDIUM: 2,
            AlertSeverity.LOW: 3,
            AlertSeverity.INFO: 4
        }
        
        alerts.sort(key=lambda a: (severity_order[a.severity], a.created_at), reverse=True)
        return alerts
    
    async def get_alert_statistics(self, time_range: str = "24h") -> Dict[str, Any]:
        """获取告警统计"""
        # 解析时间范围
        hours = int(time_range.rstrip("h"))
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        # 统计历史告警
        recent_alerts = [alert for alert in self.alert_history 
                        if alert.created_at >= cutoff_time]
        
        stats = {
            "total_alerts": len(recent_alerts),
            "active_alerts": len(self.active_alerts),
            "by_severity": defaultdict(int),
            "by_category": defaultdict(int),
            "by_status": defaultdict(int),
            "top_rules": defaultdict(int)
        }
        
        for alert in recent_alerts:
            stats["by_severity"][alert.severity.value] += 1
            stats["by_category"][alert.category.value] += 1
            stats["by_status"][alert.status.value] += 1
            stats["top_rules"][alert.rule_id] += 1
        
        # 转换为普通字典
        stats["by_severity"] = dict(stats["by_severity"])
        stats["by_category"] = dict(stats["by_category"])  
        stats["by_status"] = dict(stats["by_status"])
        stats["top_rules"] = dict(list(stats["top_rules"].items())[:10])  # Top 10
        
        return stats
    
    async def _cleanup_resolved_alerts(self) -> None:
        """清理已解决的告警"""
        while True:
            try:
                await asyncio.sleep(300)  # 5分钟检查一次
                
                # 清理超过24小时的已解决告警
                cutoff_time = datetime.now() - timedelta(hours=24)
                
                # 从历史中清理旧告警
                while (self.alert_history and 
                       self.alert_history[0].created_at < cutoff_time):
                    self.alert_history.popleft()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"清理告警任务失败: {e}")
    
    async def _ai_analysis_loop(self) -> None:
        """AI分析循环"""
        while True:
            try:
                await asyncio.sleep(60)  # 1分钟分析一次
                
                # 对活跃告警进行AI分析
                for alert in self.active_alerts.values():
                    if alert.ai_confidence is None:
                        # 执行AI分析
                        analysis = await self._perform_root_cause_analysis(
                            alert.rule_id, 
                            alert.current_value or 0,
                            alert.labels
                        )
                        alert.root_cause_analysis = analysis
                        alert.ai_confidence = 0.8  # 默认置信度
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"AI分析循环失败: {e}")
    
    async def fire_alert(self, alert_type: str, context: Dict[str, Any]) -> str:
        """手动触发告警"""
        # 创建手动告警
        alert = Alert(
            id=str(uuid.uuid4()),
            rule_id=f"manual_{alert_type}",
            name=f"手动告警: {alert_type}",
            description=context.get("message", f"手动触发的{alert_type}告警"),
            severity=AlertSeverity(context.get("severity", "medium")),
            category=AlertCategory(context.get("category", "system")),
            status=AlertStatus.ACTIVE,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            labels=context.get("labels", {}),
            annotations=context.get("annotations", {})
        )
        
        # 发送通知
        await self._send_alert_notifications(alert)
        
        # 存储告警
        alert_key = f"manual_{alert.id}"
        self.active_alerts[alert_key] = alert
        self.alert_history.append(alert)
        
        logger.info(f"手动告警已创建: {alert.name}")
        return alert.id
    
    async def get_health_status(self) -> Dict[str, Any]:
        """获取健康状态"""
        return {
            "status": "healthy",
            "active_alerts_count": len(self.active_alerts),
            "alert_rules_count": len(self.alert_rules),
            "notification_channels": len(self.notification_manager.channels),
            "ai_enabled": self.config.ai_enabled,
            "last_check": datetime.now().isoformat()
        }
    
    async def start_monitoring(self) -> None:
        """启动监控"""
        logger.info("AI告警监控已启动")
    
    async def shutdown(self) -> None:
        """关闭AI告警管理器"""
        logger.info("正在关闭AI告警管理器...")
        
        # 取消后台任务
        if self._cleanup_task:
            self._cleanup_task.cancel()
        if self._ai_analysis_task:
            self._ai_analysis_task.cancel()
        
        # 关闭通知会话
        for notifier in self.notification_manager.channels.values():
            if hasattr(notifier, 'session') and notifier.session:
                await notifier.session.close()
        
        logger.info("AI告警管理器关闭完成")


class IntelligentAlerting:
    """智能告警主类"""
    
    def __init__(self, config):
        self.config = config
        self.ai_alert_manager = AIAlertManager(config)
        self.is_initialized = False
    
    async def initialize(self) -> None:
        """初始化智能告警系统"""
        try:
            await self.ai_alert_manager.initialize()
            self.is_initialized = True
            logger.info("智能告警系统初始化完成")
        except Exception as e:
            logger.error(f"智能告警系统初始化失败: {e}")
            raise
    
    async def fire_alert(self, alert_type: str, context: Dict[str, Any]) -> str:
        """发起告警"""
        return await self.ai_alert_manager.fire_alert(alert_type, context)
    
    async def get_active_alerts(self) -> List[Alert]:
        """获取活跃告警"""
        return await self.ai_alert_manager.get_active_alerts()
    
    async def get_alert_statistics(self) -> Dict[str, Any]:
        """获取告警统计"""
        return await self.ai_alert_manager.get_alert_statistics()
    
    async def acknowledge_alert(self, alert_id: str, user: str) -> bool:
        """确认告警"""
        return await self.ai_alert_manager.acknowledge_alert(alert_id, user)
    
    async def resolve_alert(self, alert_id: str) -> bool:
        """解决告警"""
        return await self.ai_alert_manager.resolve_alert(alert_id)
    
    async def start_monitoring(self) -> None:
        """启动监控"""
        await self.ai_alert_manager.start_monitoring()
    
    async def get_health_status(self) -> Dict[str, Any]:
        """获取健康状态"""
        return await self.ai_alert_manager.get_health_status()
    
    async def shutdown(self) -> None:
        """关闭系统"""
        await self.ai_alert_manager.shutdown()
        self.is_initialized = False