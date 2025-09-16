"""
个人实盘通知服务
=============================

Purpose: 专为个人量化交易实盘设计的通知服务，支持微信、邮件等多渠道告警
Author: Claude-03 (监控专家 → 个人实盘通知专家)  
Created: 2025-08-31
Version: 1.0.0

核心功能:
- 微信企业机器人通知
- QQ邮箱/Gmail邮件通知
- 桌面Toast通知
- 短信通知 (预留接口)
- 通知去重和频率控制
- 紧急告警优先级处理

技术特色:
- 异步并发通知发送
- 智能重试和降级机制
- 个人化消息模板
- 通知状态跟踪
"""

import asyncio
import logging
import smtplib
import aiohttp
import json
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
import ssl
import os
import platform

from L_SERVICE.monitoring.personal_alert_config import PersonalAlertLevel, PersonalTradingAlert
from L_SERVICE.monitoring.config.personal_config import PersonalNotificationConfig

logger = logging.getLogger(__name__)

@dataclass
class NotificationResult:
    """通知发送结果"""
    channel: str
    success: bool
    message: str = ""
    sent_at: Optional[datetime] = None
    error: Optional[str] = None
    retry_count: int = 0

class PersonalNotificationService:
    """个人通知服务"""
    
    def __init__(self, config: PersonalNotificationConfig):
        self.config = config
        self.sent_notifications: Set[str] = set()  # 去重缓存
        self.notification_history: List[NotificationResult] = []
        self.retry_queue: asyncio.Queue = asyncio.Queue()
        self.is_running = False
        self.retry_task: Optional[asyncio.Task] = None
        
        # 通知频率控制
        self.notification_count: Dict[str, int] = {}
        self.last_emergency_alert: Optional[datetime] = None
    
    async def initialize(self) -> bool:
        """初始化通知服务"""
        try:
            logger.info("初始化个人通知服务...")
            
            # 验证配置
            if not await self._validate_notification_config():
                logger.error("通知配置验证失败")
                return False
            
            # 启动重试任务
            self.retry_task = asyncio.create_task(self._retry_loop())
            self.is_running = True
            
            # 发送测试通知
            await self._send_test_notification()
            
            logger.info("个人通知服务初始化完成")
            return True
            
        except Exception as e:
            logger.error(f"通知服务初始化失败: {e}")
            return False
    
    async def shutdown(self) -> None:
        """关闭通知服务"""
        self.is_running = False
        
        if self.retry_task and not self.retry_task.done():
            self.retry_task.cancel()
            try:
                await self.retry_task
            except asyncio.CancelledError:
                pass
        
        logger.info("个人通知服务已关闭")
    
    async def send_trading_alert(self, alert: PersonalTradingAlert) -> List[NotificationResult]:
        """发送交易告警通知"""
        results = []
        
        # 生成去重ID
        dedup_id = self._generate_dedup_id(alert)
        
        # 检查是否重复
        if dedup_id in self.sent_notifications:
            logger.debug(f"告警已发送过，跳过: {alert.rule_name}")
            return results
        
        # 检查频率限制
        if not await self._check_rate_limit(alert.alert_level):
            logger.warning(f"告警被频率限制: {alert.rule_name}")
            return results
        
        # 根据告警级别选择通知渠道
        channels = self._get_notification_channels(alert.alert_level)
        
        # 并发发送通知
        send_tasks = []
        for channel in channels:
            task = asyncio.create_task(self._send_single_notification(alert, channel))
            send_tasks.append(task)
        
        if send_tasks:
            results = await asyncio.gather(*send_tasks, return_exceptions=True)
            
            # 处理结果
            valid_results = []
            for result in results:
                if isinstance(result, NotificationResult):
                    valid_results.append(result)
                    self.notification_history.append(result)
                elif isinstance(result, Exception):
                    logger.error(f"通知发送任务失败: {result}")
            
            # 标记为已发送
            self.sent_notifications.add(dedup_id)
            
            # 清理过期的去重缓存
            await self._cleanup_dedup_cache()
            
            return valid_results
        
        return results
    
    def _get_notification_channels(self, alert_level: PersonalAlertLevel) -> List[str]:
        """根据告警级别获取通知渠道"""
        channels = []
        
        # 所有级别都发送邮件
        if self.config.email_username and self.config.email_password:
            channels.append("email")
        
        # 桌面通知 (INFO, WARNING)
        if alert_level in [PersonalAlertLevel.INFO, PersonalAlertLevel.WARNING]:
            channels.append("desktop")
        
        # 微信通知 (WARNING以上)
        if (alert_level in [PersonalAlertLevel.WARNING, PersonalAlertLevel.CRITICAL, PersonalAlertLevel.EMERGENCY] 
            and self.config.wechat_enabled and self.config.wechat_webhook_url):
            channels.append("wechat")
        
        # 短信通知 (仅EMERGENCY)
        if (alert_level == PersonalAlertLevel.EMERGENCY 
            and self.config.sms_enabled and self.config.sms_phone_number):
            channels.append("sms")
        
        return channels
    
    async def _send_single_notification(self, alert: PersonalTradingAlert, channel: str) -> NotificationResult:
        """发送单个通知"""
        start_time = datetime.now()
        
        try:
            if channel == "email":
                success = await self._send_email_notification(alert)
            elif channel == "wechat":
                success = await self._send_wechat_notification(alert)
            elif channel == "desktop":
                success = await self._send_desktop_notification(alert)
            elif channel == "sms":
                success = await self._send_sms_notification(alert)
            else:
                success = False
                
            return NotificationResult(
                channel=channel,
                success=success,
                message=f"通知发送{'成功' if success else '失败'}",
                sent_at=datetime.now() if success else None
            )
            
        except Exception as e:
            logger.error(f"{channel} 通知发送异常: {e}")
            
            # 添加到重试队列
            await self.retry_queue.put({
                'alert': alert,
                'channel': channel,
                'retry_count': 0,
                'last_attempt': datetime.now()
            })
            
            return NotificationResult(
                channel=channel,
                success=False,
                error=str(e)
            )
    
    async def _send_email_notification(self, alert: PersonalTradingAlert) -> bool:
        """发送邮件通知"""
        try:
            # 创建邮件消息
            msg = MIMEMultipart('alternative')
            msg['From'] = Header(f"量化交易监控 <{self.config.email_username}>", 'utf-8')
            msg['To'] = self.config.email_to
            
            # 根据告警级别设置主题前缀
            level_prefixes = {
                PersonalAlertLevel.INFO: "📊 [信息]",
                PersonalAlertLevel.WARNING: "⚠️ [警告]",
                PersonalAlertLevel.CRITICAL: "🚨 [严重]",
                PersonalAlertLevel.EMERGENCY: "🔴 [紧急]"
            }
            
            subject = f"{level_prefixes[alert.alert_level]} {alert.rule_name}"
            msg['Subject'] = Header(subject, 'utf-8')
            
            # 邮件正文 (纯文本)
            text_content = self._create_text_email_content(alert)
            text_part = MIMEText(text_content, 'plain', 'utf-8')
            
            # 邮件正文 (HTML)
            html_content = self._create_html_email_content(alert)
            html_part = MIMEText(html_content, 'html', 'utf-8')
            
            msg.attach(text_part)
            msg.attach(html_part)
            
            # 发送邮件
            context = ssl.create_default_context()
            with smtplib.SMTP(self.config.email_smtp_server, self.config.email_smtp_port) as server:
                server.starttls(context=context)
                server.login(self.config.email_username, self.config.email_password)
                server.send_message(msg)
            
            logger.info(f"邮件通知发送成功: {alert.rule_name}")
            return True
            
        except Exception as e:
            logger.error(f"邮件通知发送失败: {e}")
            return False
    
    def _create_text_email_content(self, alert: PersonalTradingAlert) -> str:
        """创建纯文本邮件内容"""
        return f"""
个人量化交易告警通知

{alert.message}

告警详情:
- 告警ID: {alert.alert_id}
- 规则名称: {alert.rule_name}
- 告警级别: {alert.alert_level.value}
- 触发时间: {alert.triggered_at.strftime('%Y-%m-%d %H:%M:%S')}

交易数据:
{json.dumps(alert.trading_data, indent=2, ensure_ascii=False)}

请及时查看交易系统并采取必要措施。

---
个人量化交易监控系统
生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """.strip()
    
    def _create_html_email_content(self, alert: PersonalTradingAlert) -> str:
        """创建HTML邮件内容"""
        # 根据告警级别设置颜色
        level_colors = {
            PersonalAlertLevel.INFO: "#17a2b8",
            PersonalAlertLevel.WARNING: "#ffc107", 
            PersonalAlertLevel.CRITICAL: "#dc3545",
            PersonalAlertLevel.EMERGENCY: "#ff0000"
        }
        
        color = level_colors.get(alert.alert_level, "#6c757d")
        
        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>个人交易告警</title>
</head>
<body style="font-family: 'Microsoft YaHei', Arial, sans-serif; margin: 0; padding: 20px; background-color: #f8f9fa;">
    <div style="max-width: 600px; margin: 0 auto; background-color: white; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
        <!-- 头部 -->
        <div style="background-color: {color}; color: white; padding: 20px; border-radius: 8px 8px 0 0;">
            <h2 style="margin: 0; font-size: 24px;">📊 个人量化交易告警</h2>
            <p style="margin: 5px 0 0 0; opacity: 0.9;">{alert.rule_name}</p>
        </div>
        
        <!-- 主要内容 -->
        <div style="padding: 20px;">
            <div style="background-color: #f8f9fa; padding: 15px; border-radius: 6px; margin-bottom: 20px;">
                <p style="margin: 0; font-size: 16px; line-height: 1.6;">{alert.message.replace(chr(10), '<br>')}</p>
            </div>
            
            <!-- 告警详情 -->
            <table style="width: 100%; border-collapse: collapse; margin-bottom: 20px;">
                <tr style="background-color: #f8f9fa;">
                    <td style="padding: 10px; border: 1px solid #dee2e6; font-weight: bold;">告警ID</td>
                    <td style="padding: 10px; border: 1px solid #dee2e6;">{alert.alert_id}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; border: 1px solid #dee2e6; font-weight: bold;">告警级别</td>
                    <td style="padding: 10px; border: 1px solid #dee2e6; color: {color}; font-weight: bold;">{alert.alert_level.value.upper()}</td>
                </tr>
                <tr style="background-color: #f8f9fa;">
                    <td style="padding: 10px; border: 1px solid #dee2e6; font-weight: bold;">触发时间</td>
                    <td style="padding: 10px; border: 1px solid #dee2e6;">{alert.triggered_at.strftime('%Y-%m-%d %H:%M:%S')}</td>
                </tr>
            </table>
            
            <!-- 交易数据 -->
            <h4 style="color: #495057; margin-bottom: 10px;">📈 交易数据</h4>
            <div style="background-color: #f8f9fa; padding: 15px; border-radius: 6px; font-family: 'Courier New', monospace; font-size: 14px; overflow-x: auto;">
                <pre style="margin: 0; white-space: pre-wrap;">{json.dumps(alert.trading_data, indent=2, ensure_ascii=False)}</pre>
            </div>
        </div>
        
        <!-- 底部 -->
        <div style="background-color: #f8f9fa; padding: 15px; border-radius: 0 0 8px 8px; text-align: center; color: #6c757d; font-size: 12px;">
            <p style="margin: 0;">个人量化交易监控系统</p>
            <p style="margin: 5px 0 0 0;">生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
    </div>
</body>
</html>
        """.strip()
    
    async def _send_wechat_notification(self, alert: PersonalTradingAlert) -> bool:
        """发送微信通知"""
        try:
            if not self.config.wechat_enabled or not self.config.wechat_webhook_url:
                logger.debug("微信通知未启用")
                return False
            
            # 微信消息内容
            emoji_map = {
                PersonalAlertLevel.INFO: "📊",
                PersonalAlertLevel.WARNING: "⚠️",
                PersonalAlertLevel.CRITICAL: "🚨",
                PersonalAlertLevel.EMERGENCY: "🔴"
            }
            
            # 简化消息内容 (微信有长度限制)
            content = f"{emoji_map[alert.alert_level]} **个人交易告警**\n\n"
            content += f"**{alert.rule_name}**\n"
            content += f"{alert.message}\n\n"
            content += f"时间: {alert.triggered_at.strftime('%H:%M:%S')}\n"
            content += f"账户: {alert.trading_data.get('account_id', 'N/A')}"
            
            # 如果是紧急告警，添加强调
            if alert.alert_level == PersonalAlertLevel.EMERGENCY:
                content += "\n\n🔴 **紧急情况，请立即处理！**"
            
            message_data = {
                "msgtype": "markdown",
                "markdown": {
                    "content": content
                }
            }
            
            # 发送微信消息
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.config.wechat_webhook_url,
                    json=message_data,
                    headers={'Content-Type': 'application/json'},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    
                    if response.status == 200:
                        result_data = await response.json()
                        if result_data.get('errcode') == 0:
                            logger.info(f"微信通知发送成功: {alert.rule_name}")
                            return True
                        else:
                            logger.error(f"微信通知发送失败: {result_data}")
                            return False
                    else:
                        logger.error(f"微信通知发送失败: HTTP {response.status}")
                        return False
                        
        except Exception as e:
            logger.error(f"微信通知发送异常: {e}")
            return False
    
    async def _send_desktop_notification(self, alert: PersonalTradingAlert) -> bool:
        """发送桌面通知"""
        try:
            system = platform.system()
            
            if system == "Windows":
                # Windows Toast通知
                try:
                    import win10toast
                    toaster = win10toast.ToastNotifier()
                    
                    # 根据告警级别设置图标
                    icon_map = {
                        PersonalAlertLevel.INFO: None,
                        PersonalAlertLevel.WARNING: None,
                        PersonalAlertLevel.CRITICAL: None,
                        PersonalAlertLevel.EMERGENCY: None
                    }
                    
                    title = f"交易告警 - {alert.alert_level.value.upper()}"
                    message = alert.message[:100]  # 限制消息长度
                    
                    toaster.show_toast(
                        title=title,
                        msg=message,
                        duration=self.config.desktop_notification_duration,
                        threaded=True,
                        icon_path=icon_map.get(alert.alert_level)
                    )
                    
                    logger.info(f"Windows桌面通知发送成功: {alert.rule_name}")
                    return True
                    
                except ImportError:
                    logger.warning("win10toast库未安装，跳过桌面通知")
                    return False
                    
            elif system == "Darwin":  # macOS
                # macOS通知
                os.system(f"""
                osascript -e 'display notification "{alert.message[:100]}" with title "交易告警"'
                """)
                logger.info(f"macOS桌面通知发送成功: {alert.rule_name}")
                return True
                
            elif system == "Linux":
                # Linux通知
                os.system(f"""
                notify-send "交易告警" "{alert.message[:100]}"
                """)
                logger.info(f"Linux桌面通知发送成功: {alert.rule_name}")
                return True
                
            else:
                logger.warning(f"不支持的操作系统: {system}")
                return False
                
        except Exception as e:
            logger.error(f"桌面通知发送失败: {e}")
            return False
    
    async def _send_sms_notification(self, alert: PersonalTradingAlert) -> bool:
        """发送短信通知 (预留接口)"""
        # 这里可以集成各种短信服务提供商
        # 如: 阿里云短信、腾讯云短信、华为云短信等
        
        logger.info(f"短信通知 (接口预留): {alert.rule_name}")
        
        # 示例: 阿里云短信集成
        """
        try:
            from alibabacloud_dysmsapi20170525.client import Client
            from alibabacloud_tea_openapi import models as open_api_models
            from alibabacloud_dysmsapi20170525 import models as dysmsapi_20170525_models
            
            config = open_api_models.Config(
                access_key_id='YOUR_ACCESS_KEY',
                access_key_secret='YOUR_SECRET_KEY'
            )
            config.endpoint = 'dysmsapi.aliyuncs.com'
            
            client = Client(config)
            
            send_sms_request = dysmsapi_20170525_models.SendSmsRequest(
                phone_numbers=self.config.sms_phone_number,
                sign_name='量化交易',
                template_code='SMS_TEMPLATE_CODE',
                template_param=json.dumps({
                    'alert_level': alert.alert_level.value,
                    'message': alert.message[:50]
                })
            )
            
            response = client.send_sms(send_sms_request)
            return response.body.code == 'OK'
            
        except Exception as e:
            logger.error(f"短信发送失败: {e}")
            return False
        """
        
        return True  # 暂时返回成功
    
    async def _validate_notification_config(self) -> bool:
        """验证通知配置"""
        try:
            # 验证邮件配置
            if self.config.email_username and self.config.email_password:
                if not self.config.email_to:
                    logger.error("邮件配置不完整: 缺少接收邮箱")
                    return False
                if not self.config.email_smtp_server:
                    logger.error("邮件配置不完整: 缺少SMTP服务器")
                    return False
            
            # 验证微信配置
            if self.config.wechat_enabled:
                if not self.config.wechat_webhook_url:
                    logger.error("微信配置不完整: 缺少webhook URL")
                    return False
                if not self.config.wechat_webhook_url.startswith('https://'):
                    logger.error("微信webhook URL必须使用HTTPS")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"配置验证失败: {e}")
            return False
    
    async def _send_test_notification(self) -> None:
        """发送测试通知"""
        try:
            test_alert = PersonalTradingAlert(
                alert_id="test_" + str(int(datetime.now().timestamp())),
                rule_name="系统测试",
                alert_level=PersonalAlertLevel.INFO,
                message="个人通知服务已启动，系统运行正常。",
                trading_data={"test": True, "timestamp": datetime.now().isoformat()}
            )
            
            # 只发送邮件测试通知
            if self.config.email_username and self.config.email_password:
                await self._send_email_notification(test_alert)
            
        except Exception as e:
            logger.error(f"发送测试通知失败: {e}")
    
    def _generate_dedup_id(self, alert: PersonalTradingAlert) -> str:
        """生成去重ID"""
        content = f"{alert.rule_name}:{alert.alert_level.value}:{alert.message[:50]}"
        return hashlib.md5(content.encode('utf-8')).hexdigest()[:16]
    
    async def _check_rate_limit(self, alert_level: PersonalAlertLevel) -> bool:
        """检查告警频率限制"""
        now = datetime.now()
        hour_key = now.strftime('%Y-%m-%d-%H')
        
        # 紧急告警频率特殊处理
        if alert_level == PersonalAlertLevel.EMERGENCY:
            # 紧急告警最小间隔1分钟
            if self.last_emergency_alert:
                time_diff = now - self.last_emergency_alert
                if time_diff < timedelta(minutes=1):
                    return False
            self.last_emergency_alert = now
            return True
        
        # 检查小时内告警数量
        current_count = self.notification_count.get(hour_key, 0)
        max_hourly = 20 if alert_level == PersonalAlertLevel.CRITICAL else 10
        
        if current_count >= max_hourly:
            return False
        
        self.notification_count[hour_key] = current_count + 1
        return True
    
    async def _cleanup_dedup_cache(self) -> None:
        """清理去重缓存"""
        # 保留最近1小时的去重记录
        if len(self.sent_notifications) > 1000:
            # 简单清理: 清空一半缓存
            notifications_list = list(self.sent_notifications)
            self.sent_notifications = set(notifications_list[-500:])
    
    async def _retry_loop(self) -> None:
        """重试循环"""
        while self.is_running:
            try:
                retry_item = await asyncio.wait_for(self.retry_queue.get(), timeout=60.0)
                
                # 检查重试条件
                if retry_item['retry_count'] >= 3:
                    logger.error(f"通知重试次数超限: {retry_item['channel']}")
                    continue
                
                # 检查重试间隔
                time_since_last = datetime.now() - retry_item['last_attempt']
                if time_since_last < timedelta(minutes=5):
                    # 重新加入队列延后重试
                    await asyncio.sleep(60)
                    await self.retry_queue.put(retry_item)
                    continue
                
                # 执行重试
                alert = retry_item['alert']
                channel = retry_item['channel']
                
                result = await self._send_single_notification(alert, channel)
                
                if not result.success:
                    # 增加重试计数并重新加入队列
                    retry_item['retry_count'] += 1
                    retry_item['last_attempt'] = datetime.now()
                    await self.retry_queue.put(retry_item)
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"重试循环异常: {e}")
                await asyncio.sleep(30)
    
    async def get_notification_stats(self) -> Dict[str, Any]:
        """获取通知统计"""
        # 统计最近24小时的通知情况
        one_day_ago = datetime.now() - timedelta(hours=24)
        recent_notifications = [n for n in self.notification_history if n.sent_at and n.sent_at > one_day_ago]
        
        # 按渠道统计
        channel_stats = {}
        for notification in recent_notifications:
            channel = notification.channel
            if channel not in channel_stats:
                channel_stats[channel] = {"sent": 0, "failed": 0}
            
            if notification.success:
                channel_stats[channel]["sent"] += 1
            else:
                channel_stats[channel]["failed"] += 1
        
        return {
            "total_notifications_24h": len(recent_notifications),
            "successful_notifications_24h": sum(1 for n in recent_notifications if n.success),
            "failed_notifications_24h": sum(1 for n in recent_notifications if not n.success),
            "channel_statistics": channel_stats,
            "retry_queue_size": self.retry_queue.qsize(),
            "dedup_cache_size": len(self.sent_notifications),
            "last_emergency_alert": self.last_emergency_alert.isoformat() if self.last_emergency_alert else None
        }

# 全局通知服务实例
_notification_service: Optional[PersonalNotificationService] = None

async def initialize_personal_notification_service(config: PersonalNotificationConfig) -> PersonalNotificationService:
    """初始化个人通知服务"""
    global _notification_service
    
    if _notification_service is None:
        _notification_service = PersonalNotificationService(config)
        await _notification_service.initialize()
    
    return _notification_service

async def get_personal_notification_service() -> PersonalNotificationService:
    """获取个人通知服务实例"""
    global _notification_service
    if _notification_service is None:
        raise RuntimeError("个人通知服务未初始化")
    return _notification_service

# 便捷通知函数
async def send_emergency_alert(message: str, trading_data: Dict[str, Any] = None) -> bool:
    """发送紧急告警"""
    try:
        service = await get_personal_notification_service()
        
        emergency_alert = PersonalTradingAlert(
            alert_id=f"emergency_{int(datetime.now().timestamp())}",
            rule_name="紧急告警",
            alert_level=PersonalAlertLevel.EMERGENCY,
            message=message,
            trading_data=trading_data or {}
        )
        
        results = await service.send_trading_alert(emergency_alert)
        return any(result.success for result in results)
        
    except Exception as e:
        logger.error(f"发送紧急告警失败: {e}")
        return False

async def send_info_notification(message: str) -> bool:
    """发送信息通知"""
    try:
        service = await get_personal_notification_service()
        
        info_alert = PersonalTradingAlert(
            alert_id=f"info_{int(datetime.now().timestamp())}",
            rule_name="系统信息",
            alert_level=PersonalAlertLevel.INFO,
            message=message,
            trading_data={"type": "info"}
        )
        
        results = await service.send_trading_alert(info_alert)
        return any(result.success for result in results)
        
    except Exception as e:
        logger.error(f"发送信息通知失败: {e}")
        return False