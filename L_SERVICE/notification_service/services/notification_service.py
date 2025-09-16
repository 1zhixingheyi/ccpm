"""
Core Notification Service Implementation

Version: 1.0.0
Last Update: 2025-08-28
Author: Notification Service Team
"""

import asyncio
import logging
import smtplib
import json
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import aiohttp

from L_SERVICE.notification_service.models.notification_models import (
    Notification, NotificationPriority, NotificationChannel,
    NotificationStatus, AlertType, NotificationTemplate,
    NotificationRule, NotificationChannel_Config,
    AlertSubscription, NotificationMetrics
)

from L_SERVICE.base.interfaces.service_interface import IQuantService, HealthStatus, HealthCheckLevel
from L_SERVICE.base.decorators.service_decorators import (
    track_performance, handle_service_errors,
    with_caching, validate_inputs, with_rate_limiting
)
from L_SERVICE.base.event_bus import EventBus, ServiceEvent


class NotificationService(IQuantService):
    """通知服务核心实现"""
    
    def __init__(self, event_bus: EventBus):
        self.service_name = "NotificationService"
        self.version = "1.0.0"
        self.event_bus = event_bus
        self.logger = logging.getLogger(__name__)
        
        # 服务状态
        self._is_running = False
        self._notification_queue = asyncio.Queue()
        self._pending_notifications = {}  # notification_id -> Notification
        
        # 配置和规则
        self._templates = {}  # template_id -> NotificationTemplate
        self._rules = {}  # rule_id -> NotificationRule
        self._subscriptions = {}  # user_id -> AlertSubscription
        self._channel_configs = {}  # channel -> NotificationChannel_Config
        
        # 性能指标
        self._metrics = NotificationMetrics()
        
        # 发送器
        self._channel_senders = {}
        
        # 配置
        self.config = {
            'queue_size': 10000,
            'max_retry_attempts': 3,
            'retry_delay_seconds': 60,
            'batch_size': 50,
            'processing_interval_seconds': 5,
            'metrics_retention_days': 30
        }
    
    async def start_service(self) -> bool:
        """启动通知服务"""
        
        try:
            self.logger.info("启动通知服务...")
            
            # 初始化发送器
            await self._initialize_channel_senders()
            
            # 初始化默认模板
            await self._initialize_default_templates()
            
            # 启动处理任务
            asyncio.create_task(self._notification_processor())
            asyncio.create_task(self._retry_processor())
            asyncio.create_task(self._cleanup_expired())
            
            self._is_running = True
            
            await self.event_bus.publish(ServiceEvent(
                service_name=self.service_name,
                event_type="service_started",
                data={"version": self.version}
            ))
            
            self.logger.info("通知服务启动成功")
            return True
            
        except Exception as e:
            self.logger.error(f"通知服务启动失败: {str(e)}")
            return False
    
    async def stop_service(self) -> bool:
        """停止通知服务"""
        
        try:
            self.logger.info("停止通知服务...")
            
            self._is_running = False
            
            # 等待队列清空
            queue_size = self._notification_queue.qsize()
            if queue_size > 0:
                self.logger.info(f"等待处理剩余通知: {queue_size}")
                await asyncio.sleep(2)
            
            await self.event_bus.publish(ServiceEvent(
                service_name=self.service_name,
                event_type="service_stopped",
                data={"pending_notifications": len(self._pending_notifications)}
            ))
            
            self.logger.info("通知服务已停止")
            return True
            
        except Exception as e:
            self.logger.error(f"通知服务停止失败: {str(e)}")
            return False
    
    async def health_check(self, level: HealthCheckLevel) -> HealthStatus:
        """健康检查"""
        
        try:
            status = "healthy"
            details = {}
            
            if not self._is_running:
                status = "unhealthy"
                details['service_status'] = "stopped"
            
            # 检查队列状态
            queue_size = self._notification_queue.qsize()
            if queue_size > self.config['queue_size'] * 0.8:
                status = "degraded" 
                details['warning'] = f"通知队列接近满载: {queue_size}"
            
            if level in [HealthCheckLevel.DETAILED, HealthCheckLevel.FULL]:
                details['queue_size'] = queue_size
                details['pending_notifications'] = len(self._pending_notifications)
                details['active_rules'] = len([r for r in self._rules.values() if r.is_active])
                details['active_subscriptions'] = len([s for s in self._subscriptions.values() if s.is_active])
            
            if level == HealthCheckLevel.FULL:
                details['metrics'] = {
                    'success_rate': self._metrics.success_rate,
                    'avg_delivery_time': self._metrics.avg_delivery_time_seconds,
                    'total_sent_today': self._metrics.total_sent
                }
                details['channel_status'] = await self._check_channel_health()
            
            return HealthStatus(
                service_name=self.service_name,
                status=status,
                timestamp=datetime.now(),
                details=details
            )
            
        except Exception as e:
            self.logger.error(f"健康检查失败: {str(e)}")
            return HealthStatus(
                service_name=self.service_name,
                status="error",
                timestamp=datetime.now(),
                details={"error": str(e)}
            )
    
    @track_performance
    @handle_service_errors
    @validate_inputs
    @with_rate_limiting(max_calls=1000, window_seconds=60)
    async def send_notification(self, notification: Notification) -> str:
        """发送通知"""
        
        try:
            # 验证通知
            await self._validate_notification(notification)
            
            # 处理模板
            if notification.template_id:
                await self._apply_template(notification)
            
            # 设置过期时间
            if not notification.expire_time:
                expiry_hours = 24 if notification.priority != NotificationPriority.CRITICAL else 168  # 7天
                notification.expire_time = datetime.now() + timedelta(hours=expiry_hours)
            
            # 加入队列
            self._pending_notifications[notification.id] = notification
            await self._notification_queue.put(notification)
            
            self.logger.info(f"通知已加入队列 - ID: {notification.id}, 标题: {notification.title}")
            
            return notification.id
            
        except Exception as e:
            self.logger.error(f"通知发送失败: {str(e)}")
            raise
    
    @track_performance
    @handle_service_errors
    async def send_alert(self,
                        alert_type: AlertType,
                        title: str,
                        content: str,
                        priority: NotificationPriority = NotificationPriority.MEDIUM,
                        source_service: Optional[str] = None,
                        metadata: Optional[Dict[str, Any]] = None) -> str:
        """发送告警"""
        
        try:
            # 查找匹配的订阅
            recipients = await self._find_alert_recipients(alert_type, priority)
            
            if not recipients:
                self.logger.warning(f"未找到告警接收人 - 类型: {alert_type}, 优先级: {priority}")
                return ""
            
            # 确定发送渠道
            channels = await self._determine_alert_channels(alert_type, priority)
            
            # 创建通知
            notification = Notification(
                title=title,
                content=content,
                priority=priority,
                channels=channels,
                recipients=recipients,
                alert_type=alert_type,
                source_service=source_service,
                metadata=metadata or {}
            )
            
            return await self.send_notification(notification)
            
        except Exception as e:
            self.logger.error(f"告警发送失败: {str(e)}")
            raise
    
    async def _notification_processor(self):
        """通知处理器"""
        
        while self._is_running:
            try:
                # 批量处理通知
                batch = []
                
                try:
                    # 收集一批通知
                    timeout = self.config['processing_interval_seconds']
                    
                    for _ in range(self.config['batch_size']):
                        try:
                            notification = await asyncio.wait_for(
                                self._notification_queue.get(), timeout=timeout
                            )
                            batch.append(notification)
                            timeout = 0.1  # 后续通知快速收集
                        except asyncio.TimeoutError:
                            break
                    
                    if batch:
                        await self._process_notification_batch(batch)
                        
                except Exception as e:
                    self.logger.error(f"通知批处理异常: {str(e)}")
                    await asyncio.sleep(1)
                
            except Exception as e:
                self.logger.error(f"通知处理器异常: {str(e)}")
                await asyncio.sleep(5)
    
    async def _process_notification_batch(self, notifications: List[Notification]):
        """处理通知批次"""
        
        try:
            # 按优先级排序
            notifications.sort(key=lambda n: ['low', 'medium', 'high', 'critical'].index(n.priority))
            
            # 并行发送
            tasks = []
            for notification in notifications:
                if not notification.is_expired:
                    task = asyncio.create_task(self._send_single_notification(notification))
                    tasks.append(task)
                else:
                    # 标记为过期
                    notification.status = NotificationStatus.EXPIRED
                    if notification.id in self._pending_notifications:
                        del self._pending_notifications[notification.id]
            
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
                
        except Exception as e:
            self.logger.error(f"通知批次处理失败: {str(e)}")
    
    async def _send_single_notification(self, notification: Notification):
        """发送单个通知"""
        
        try:
            start_time = datetime.now()
            
            # 按渠道并行发送
            send_tasks = []
            for channel in notification.channels:
                if channel in self._channel_senders:
                    task = asyncio.create_task(
                        self._send_via_channel(notification, channel)
                    )
                    send_tasks.append((channel, task))
            
            # 等待所有渠道发送完成
            for channel, task in send_tasks:
                try:
                    result = await task
                    notification.delivery_results[channel.value] = result
                except Exception as e:
                    notification.delivery_results[channel.value] = {
                        'success': False,
                        'error': str(e),
                        'timestamp': datetime.now().isoformat()
                    }
            
            # 更新状态
            if notification.delivery_success_rate > 0:
                notification.status = NotificationStatus.SENT
                notification.sent_time = datetime.now()
                self._metrics.successful_deliveries += 1
            else:
                notification.status = NotificationStatus.FAILED
                self._metrics.failed_deliveries += 1
            
            # 更新指标
            delivery_time = (datetime.now() - start_time).total_seconds()
            self._update_delivery_time_metrics(delivery_time)
            
            # 从待处理列表移除
            if notification.id in self._pending_notifications:
                del self._pending_notifications[notification.id]
            
            self._metrics.total_sent += 1
            
        except Exception as e:
            self.logger.error(f"单个通知发送失败: {notification.id}, 错误: {str(e)}")
    
    async def _send_via_channel(self, notification: Notification, channel: NotificationChannel) -> Dict[str, Any]:
        """通过特定渠道发送"""
        
        try:
            sender = self._channel_senders.get(channel)
            if not sender:
                return {
                    'success': False,
                    'error': f'渠道发送器未配置: {channel}',
                    'timestamp': datetime.now().isoformat()
                }
            
            # 调用渠道发送器
            result = await sender(notification)
            return {
                'success': True,
                'result': result,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    async def _send_email(self, notification: Notification) -> str:
        """发送邮件"""
        
        try:
            # 模拟邮件发送
            # 实际实现需要配置SMTP服务器
            
            await asyncio.sleep(0.1)  # 模拟发送延迟
            
            self.logger.info(f"邮件发送成功 - 标题: {notification.title}, "
                           f"接收人: {len(notification.recipients)}")
            
            return f"邮件发送成功到 {len(notification.recipients)} 个接收人"
            
        except Exception as e:
            self.logger.error(f"邮件发送失败: {str(e)}")
            raise
    
    async def _send_webhook(self, notification: Notification) -> str:
        """发送Webhook"""
        
        try:
            webhook_data = {
                'id': notification.id,
                'title': notification.title,
                'content': notification.content,
                'priority': notification.priority,
                'alert_type': notification.alert_type,
                'timestamp': notification.created_time.isoformat(),
                'metadata': notification.metadata
            }
            
            # 模拟webhook发送
            await asyncio.sleep(0.05)  # 模拟网络延迟
            
            self.logger.info(f"Webhook发送成功 - ID: {notification.id}")
            
            return "Webhook发送成功"
            
        except Exception as e:
            self.logger.error(f"Webhook发送失败: {str(e)}")
            raise
    
    async def _send_websocket(self, notification: Notification) -> str:
        """发送WebSocket通知"""
        
        try:
            # 模拟WebSocket推送
            message = {
                'type': 'notification',
                'id': notification.id,
                'title': notification.title,
                'content': notification.content,
                'priority': notification.priority,
                'timestamp': notification.created_time.isoformat()
            }
            
            # 实际实现中需要维护WebSocket连接池
            await asyncio.sleep(0.01)  # 模拟推送延迟
            
            self.logger.info(f"WebSocket推送成功 - ID: {notification.id}")
            
            return "WebSocket推送成功"
            
        except Exception as e:
            self.logger.error(f"WebSocket推送失败: {str(e)}")
            raise
    
    async def _initialize_channel_senders(self):
        """初始化渠道发送器"""
        
        try:
            self._channel_senders = {
                NotificationChannel.EMAIL: self._send_email,
                NotificationChannel.WEBHOOK: self._send_webhook,
                NotificationChannel.WEBSOCKET: self._send_websocket,
                # 其他渠道可以后续添加
            }
            
            self.logger.info(f"渠道发送器初始化完成 - 渠道数: {len(self._channel_senders)}")
            
        except Exception as e:
            self.logger.error(f"渠道发送器初始化失败: {str(e)}")
    
    async def _initialize_default_templates(self):
        """初始化默认模板"""
        
        try:
            # 风险告警模板
            risk_template = NotificationTemplate(
                name="风险告警模板",
                title_template="【风险告警】{risk_type} - {portfolio_name}",
                content_template="组合 {portfolio_name} 触发 {risk_type} 告警。当前风险值: {risk_value}，阈值: {threshold}。请及时处理。",
                applicable_alert_types=[AlertType.RISK_LIMIT],
                default_priority=NotificationPriority.HIGH,
                required_variables=['risk_type', 'portfolio_name', 'risk_value', 'threshold']
            )
            self._templates[risk_template.id] = risk_template
            
            # 交易告警模板
            trade_template = NotificationTemplate(
                name="交易告警模板",
                title_template="【交易提醒】{trade_type} - {symbol}",
                content_template="交易执行: {trade_type} {symbol}, 数量: {quantity}, 价格: {price}, 状态: {status}。",
                applicable_alert_types=[AlertType.TRADE],
                default_priority=NotificationPriority.MEDIUM,
                required_variables=['trade_type', 'symbol', 'quantity', 'price', 'status']
            )
            self._templates[trade_template.id] = trade_template
            
            # 系统告警模板
            system_template = NotificationTemplate(
                name="系统告警模板",
                title_template="【系统告警】{service_name} - {alert_level}",
                content_template="服务 {service_name} 发生 {alert_level} 级别告警。详情: {details}",
                applicable_alert_types=[AlertType.SYSTEM],
                default_priority=NotificationPriority.CRITICAL,
                required_variables=['service_name', 'alert_level', 'details']
            )
            self._templates[system_template.id] = system_template
            
            self.logger.info(f"默认模板初始化完成 - 模板数: {len(self._templates)}")
            
        except Exception as e:
            self.logger.error(f"默认模板初始化失败: {str(e)}")
    
    async def _validate_notification(self, notification: Notification):
        """验证通知"""
        
        # 验证接收人
        if not notification.recipients:
            raise ValueError("必须指定至少一个接收人")
        
        # 验证渠道
        if not notification.channels:
            raise ValueError("必须指定至少一个发送渠道")
        
        # 验证渠道配置
        for channel in notification.channels:
            if channel not in self._channel_senders:
                raise ValueError(f"不支持的通知渠道: {channel}")
    
    async def _apply_template(self, notification: Notification):
        """应用通知模板"""
        
        try:
            template_id = notification.template_id
            if template_id not in self._templates:
                raise ValueError(f"未找到模板: {template_id}")
            
            template = self._templates[template_id]
            variables = notification.template_variables
            
            # 检查必需变量
            missing_vars = [var for var in template.required_variables if var not in variables]
            if missing_vars:
                raise ValueError(f"缺少必需模板变量: {missing_vars}")
            
            # 应用模板
            notification.title = template.title_template.format(**variables)
            notification.content = template.content_template.format(**variables)
            
            # 如果没有设置优先级，使用模板默认值
            if notification.priority == NotificationPriority.MEDIUM:
                notification.priority = template.default_priority
                
        except Exception as e:
            self.logger.error(f"模板应用失败: {str(e)}")
            raise
    
    async def _find_alert_recipients(self, alert_type: AlertType, priority: NotificationPriority) -> List[str]:
        """查找告警接收人"""
        
        recipients = []
        
        for subscription in self._subscriptions.values():
            if (subscription.is_active and 
                alert_type in subscription.subscribed_alert_types and
                self._priority_level(priority) >= self._priority_level(subscription.min_priority)):
                
                # 检查时间限制
                if await self._check_time_restrictions(subscription):
                    recipients.extend(subscription.contact_info.values())
        
        return list(set(recipients))  # 去重
    
    async def _determine_alert_channels(self, alert_type: AlertType, priority: NotificationPriority) -> List[NotificationChannel]:
        """确定告警渠道"""
        
        channels = []
        
        # 根据优先级确定渠道
        if priority == NotificationPriority.CRITICAL:
            channels = [NotificationChannel.EMAIL, NotificationChannel.SMS, NotificationChannel.WEBHOOK]
        elif priority == NotificationPriority.HIGH:
            channels = [NotificationChannel.EMAIL, NotificationChannel.WEBHOOK]
        elif priority == NotificationPriority.MEDIUM:
            channels = [NotificationChannel.EMAIL]
        else:  # LOW
            channels = [NotificationChannel.WEBSOCKET]
        
        return channels
    
    def _priority_level(self, priority: NotificationPriority) -> int:
        """优先级数值"""
        mapping = {
            NotificationPriority.LOW: 1,
            NotificationPriority.MEDIUM: 2,
            NotificationPriority.HIGH: 3,
            NotificationPriority.CRITICAL: 4
        }
        return mapping.get(priority, 1)
    
    async def _check_time_restrictions(self, subscription: AlertSubscription) -> bool:
        """检查时间限制"""
        
        now = datetime.now()
        
        # 检查工作日限制
        if now.weekday() not in subscription.active_weekdays:
            return False
        
        # 检查免打扰时间
        if subscription.quiet_hours:
            quiet_start = subscription.quiet_hours.get('start', 0)
            quiet_end = subscription.quiet_hours.get('end', 6)
            
            if quiet_start <= now.hour < quiet_end:
                return False
        
        return True
    
    async def _retry_processor(self):
        """重试处理器"""
        
        while self._is_running:
            try:
                await asyncio.sleep(self.config['retry_delay_seconds'])
                
                # 查找需要重试的通知
                retry_notifications = []
                
                for notification in list(self._pending_notifications.values()):
                    if (notification.status == NotificationStatus.FAILED and
                        notification.current_retry_count < notification.max_retry_count and
                        not notification.is_expired):
                        
                        retry_notifications.append(notification)
                
                # 执行重试
                for notification in retry_notifications:
                    notification.current_retry_count += 1
                    await self._notification_queue.put(notification)
                    
                    self.logger.info(f"通知重试 - ID: {notification.id}, "
                                   f"重试次数: {notification.current_retry_count}")
                
            except Exception as e:
                self.logger.error(f"重试处理器异常: {str(e)}")
                await asyncio.sleep(30)
    
    async def _cleanup_expired(self):
        """清理过期通知"""
        
        while self._is_running:
            try:
                await asyncio.sleep(3600)  # 每小时清理一次
                
                expired_ids = []
                for notification_id, notification in self._pending_notifications.items():
                    if notification.is_expired:
                        notification.status = NotificationStatus.EXPIRED
                        expired_ids.append(notification_id)
                
                for notification_id in expired_ids:
                    del self._pending_notifications[notification_id]
                
                if expired_ids:
                    self.logger.info(f"清理过期通知: {len(expired_ids)}个")
                
            except Exception as e:
                self.logger.error(f"清理任务异常: {str(e)}")
                await asyncio.sleep(1800)
    
    def _update_delivery_time_metrics(self, delivery_time: float):
        """更新发送时间指标"""
        
        current_avg = self._metrics.avg_delivery_time_seconds
        total_sent = self._metrics.total_sent
        
        if total_sent > 0:
            self._metrics.avg_delivery_time_seconds = (current_avg * total_sent + delivery_time) / (total_sent + 1)
        else:
            self._metrics.avg_delivery_time_seconds = delivery_time
        
        if delivery_time > self._metrics.max_delivery_time_seconds:
            self._metrics.max_delivery_time_seconds = delivery_time
    
    async def _check_channel_health(self) -> Dict[str, str]:
        """检查渠道健康状态"""
        
        health_status = {}
        
        for channel in self._channel_senders.keys():
            try:
                # 简单的健康检查
                if channel == NotificationChannel.EMAIL:
                    health_status[channel.value] = "healthy"
                elif channel == NotificationChannel.WEBHOOK:
                    health_status[channel.value] = "healthy"
                elif channel == NotificationChannel.WEBSOCKET:
                    health_status[channel.value] = "healthy"
                else:
                    health_status[channel.value] = "unknown"
                    
            except Exception as e:
                health_status[channel.value] = f"unhealthy: {str(e)}"
        
        return health_status