"""
个人实盘告警配置模块
====================================

Purpose: 为个人量化交易实盘提供定制化的告警配置和通知机制
Author: Claude-03 (监控专家 → 个人实盘告警配置专家)
Created: 2025-08-31
Version: 1.0.0

核心功能:
- 个人资金规模适配的告警阈值
- 微信/邮件双渠道告警通知
- 交易执行状态实时监控
- 简化版系统健康检查
- 个人化风险控制告警

基于现有基础:
- 存储层AlertingService (企业级告警框架)
- Service Layer HealthChecker (健康检查体系)
- QUANTAXIS模式监控重构成果
"""

import asyncio
import logging
import json
import smtplib
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from pathlib import Path

# 项目内部导入
from L_SERVICE.monitoring.config.personal_config import PersonalTradingConfig

logger = logging.getLogger(__name__)

class PersonalAlertLevel(Enum):
    """个人告警级别 (简化版)"""
    INFO = "info"           # 信息提示
    WARNING = "warning"     # 注意警告  
    CRITICAL = "critical"   # 严重告警 (立即处理)
    EMERGENCY = "emergency" # 紧急告警 (停止交易)

class PersonalNotificationChannel(Enum):
    """个人通知渠道"""
    EMAIL = "email"         # 邮件 (所有告警)
    WECHAT = "wechat"       # 微信 (严重告警)
    DESKTOP = "desktop"     # 桌面通知 (信息告警)
    SMS = "sms"            # 短信 (紧急告警)

@dataclass
class PersonalAlertRule:
    """个人告警规则配置"""
    rule_name: str
    description: str
    condition_check: Callable[[Dict[str, Any]], bool]
    alert_level: PersonalAlertLevel
    notification_channels: List[PersonalNotificationChannel]
    cooldown_minutes: int = 15  # 冷却时间，避免重复告警
    enabled: bool = True
    last_triggered: Optional[datetime] = None

@dataclass
class PersonalTradingAlert:
    """个人交易告警"""
    alert_id: str
    rule_name: str
    alert_level: PersonalAlertLevel
    message: str
    trading_data: Dict[str, Any]
    triggered_at: datetime = field(default_factory=datetime.now)
    acknowledged: bool = False
    resolved: bool = False

@dataclass
class PersonalAlertConfig:
    """个人告警配置"""
    # 个人信息
    user_name: str = "个人交易员"
    account_id: str = "8886163456"  # QMT账户
    
    # 资金告警配置
    total_capital: float = 100000.0    # 总资金
    max_single_loss: float = 2000.0    # 单日最大亏损
    max_position_ratio: float = 0.3    # 最大仓位比例
    max_drawdown: float = 0.1          # 最大回撤
    
    # 通知配置
    email_config: Dict[str, str] = field(default_factory=lambda: {
        "smtp_server": "smtp.qq.com",
        "smtp_port": "587",
        "username": "your_email@qq.com",
        "password": "your_app_password",
        "to_email": "your_email@qq.com"
    })
    
    wechat_config: Dict[str, str] = field(default_factory=lambda: {
        "webhook_url": "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=YOUR_KEY",
        "enabled": False  # 默认关闭，需要用户配置
    })
    
    # 监控间隔
    check_interval_seconds: int = 30
    trading_hours_only: bool = True
    
    # 告警抑制配置
    max_alerts_per_hour: int = 10
    emergency_alert_no_limit: bool = True

class PersonalAlertManager:
    """个人实盘告警管理器"""
    
    def __init__(self, config: PersonalAlertConfig):
        self.config = config
        self.alert_rules: Dict[str, PersonalAlertRule] = {}
        self.active_alerts: Dict[str, PersonalTradingAlert] = {}
        self.alert_history: List[PersonalTradingAlert] = []
        self.notification_count: Dict[str, int] = {}  # 告警计数
        self.is_running = False
        self.monitoring_task: Optional[asyncio.Task] = None
        
        # 初始化基础告警规则
        self._setup_default_alert_rules()
    
    def _setup_default_alert_rules(self) -> None:
        """设置默认个人告警规则"""
        
        # 1. 资金安全告警
        self.alert_rules["daily_loss_limit"] = PersonalAlertRule(
            rule_name="daily_loss_limit",
            description="单日亏损超过限制",
            condition_check=lambda data: data.get('daily_pnl', 0) < -self.config.max_single_loss,
            alert_level=PersonalAlertLevel.CRITICAL,
            notification_channels=[PersonalNotificationChannel.EMAIL, PersonalNotificationChannel.WECHAT],
            cooldown_minutes=60
        )
        
        self.alert_rules["high_position_ratio"] = PersonalAlertRule(
            rule_name="high_position_ratio", 
            description="仓位比例过高",
            condition_check=lambda data: data.get('position_ratio', 0) > self.config.max_position_ratio,
            alert_level=PersonalAlertLevel.WARNING,
            notification_channels=[PersonalNotificationChannel.EMAIL],
            cooldown_minutes=30
        )
        
        self.alert_rules["max_drawdown_exceeded"] = PersonalAlertRule(
            rule_name="max_drawdown_exceeded",
            description="最大回撤超限",
            condition_check=lambda data: data.get('drawdown', 0) > self.config.max_drawdown,
            alert_level=PersonalAlertLevel.EMERGENCY,
            notification_channels=[PersonalNotificationChannel.EMAIL, PersonalNotificationChannel.WECHAT, PersonalNotificationChannel.SMS],
            cooldown_minutes=120
        )
        
        # 2. 交易执行告警
        self.alert_rules["order_execution_failed"] = PersonalAlertRule(
            rule_name="order_execution_failed",
            description="订单执行失败",
            condition_check=lambda data: data.get('order_status') == 'failed',
            alert_level=PersonalAlertLevel.CRITICAL,
            notification_channels=[PersonalNotificationChannel.EMAIL, PersonalNotificationChannel.WECHAT],
            cooldown_minutes=5
        )
        
        self.alert_rules["unusual_trading_volume"] = PersonalAlertRule(
            rule_name="unusual_trading_volume",
            description="异常交易量",
            condition_check=lambda data: data.get('trading_volume', 0) > data.get('avg_volume', 0) * 5,
            alert_level=PersonalAlertLevel.WARNING,
            notification_channels=[PersonalNotificationChannel.EMAIL],
            cooldown_minutes=30
        )
        
        # 3. 系统健康告警  
        self.alert_rules["system_connection_lost"] = PersonalAlertRule(
            rule_name="system_connection_lost",
            description="交易系统连接中断",
            condition_check=lambda data: not data.get('qmt_connected', True),
            alert_level=PersonalAlertLevel.EMERGENCY,
            notification_channels=[PersonalNotificationChannel.EMAIL, PersonalNotificationChannel.WECHAT, PersonalNotificationChannel.DESKTOP],
            cooldown_minutes=10
        )
        
        self.alert_rules["data_feed_delayed"] = PersonalAlertRule(
            rule_name="data_feed_delayed", 
            description="行情数据延迟",
            condition_check=lambda data: data.get('data_delay_seconds', 0) > 30,
            alert_level=PersonalAlertLevel.WARNING,
            notification_channels=[PersonalNotificationChannel.DESKTOP],
            cooldown_minutes=15
        )
        
        # 4. 策略运行告警
        self.alert_rules["strategy_exception"] = PersonalAlertRule(
            rule_name="strategy_exception",
            description="策略运行异常",
            condition_check=lambda data: data.get('strategy_error') is not None,
            alert_level=PersonalAlertLevel.CRITICAL,
            notification_channels=[PersonalNotificationChannel.EMAIL, PersonalNotificationChannel.WECHAT],
            cooldown_minutes=30
        )
    
    async def initialize(self) -> bool:
        """初始化个人告警管理器"""
        try:
            logger.info("初始化个人实盘告警管理器...")
            
            # 验证配置
            if not await self._validate_config():
                logger.error("个人告警配置验证失败")
                return False
            
            # 启动监控任务
            self.monitoring_task = asyncio.create_task(self._monitoring_loop())
            self.is_running = True
            
            logger.info(f"个人告警管理器初始化完成，注册 {len(self.alert_rules)} 个告警规则")
            return True
            
        except Exception as e:
            logger.error(f"个人告警管理器初始化失败: {e}")
            return False
    
    async def shutdown(self) -> None:
        """关闭个人告警管理器"""
        self.is_running = False
        
        if self.monitoring_task and not self.monitoring_task.done():
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        logger.info("个人告警管理器已关闭")
    
    async def check_trading_status(self, trading_data: Dict[str, Any]) -> List[PersonalTradingAlert]:
        """检查交易状态并触发告警"""
        triggered_alerts = []
        
        for rule_name, rule in self.alert_rules.items():
            if not rule.enabled:
                continue
                
            # 检查冷却时间
            if rule.last_triggered:
                cooldown_end = rule.last_triggered + timedelta(minutes=rule.cooldown_minutes)
                if datetime.now() < cooldown_end:
                    continue
            
            # 执行条件检查
            try:
                if rule.condition_check(trading_data):
                    alert = await self._create_alert(rule, trading_data)
                    triggered_alerts.append(alert)
                    rule.last_triggered = datetime.now()
                    
            except Exception as e:
                logger.error(f"告警规则检查失败 {rule_name}: {e}")
        
        return triggered_alerts
    
    async def _create_alert(self, rule: PersonalAlertRule, trading_data: Dict[str, Any]) -> PersonalTradingAlert:
        """创建个人交易告警"""
        alert_id = f"{rule.rule_name}_{int(datetime.now().timestamp())}"
        
        # 生成告警消息
        message = await self._generate_alert_message(rule, trading_data)
        
        alert = PersonalTradingAlert(
            alert_id=alert_id,
            rule_name=rule.rule_name,
            alert_level=rule.alert_level,
            message=message,
            trading_data=trading_data.copy()
        )
        
        # 保存告警
        self.active_alerts[alert_id] = alert
        self.alert_history.append(alert)
        
        # 发送通知
        await self._send_notifications(alert, rule.notification_channels)
        
        logger.info(f"触发个人告警: {rule.rule_name} ({rule.alert_level.value})")
        return alert
    
    async def _generate_alert_message(self, rule: PersonalAlertRule, trading_data: Dict[str, Any]) -> str:
        """生成告警消息"""
        base_message = f"🚨 {rule.description}\n"
        base_message += f"账户: {self.config.account_id}\n"
        base_message += f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        
        # 根据规则类型添加具体信息
        if rule.rule_name == "daily_loss_limit":
            daily_pnl = trading_data.get('daily_pnl', 0)
            base_message += f"今日盈亏: ¥{daily_pnl:.2f}\n"
            base_message += f"告警阈值: ¥{-self.config.max_single_loss:.2f}\n"
            
        elif rule.rule_name == "high_position_ratio":
            position_ratio = trading_data.get('position_ratio', 0)
            base_message += f"当前仓位比例: {position_ratio:.1%}\n"
            base_message += f"告警阈值: {self.config.max_position_ratio:.1%}\n"
            
        elif rule.rule_name == "max_drawdown_exceeded":
            drawdown = trading_data.get('drawdown', 0)
            base_message += f"当前回撤: {drawdown:.1%}\n"
            base_message += f"最大允许回撤: {self.config.max_drawdown:.1%}\n"
            base_message += f"⚠️ 建议立即停止交易！\n"
            
        elif rule.rule_name == "order_execution_failed":
            order_info = trading_data.get('order_info', {})
            base_message += f"订单代码: {order_info.get('symbol', 'N/A')}\n"
            base_message += f"订单类型: {order_info.get('order_type', 'N/A')}\n"
            base_message += f"失败原因: {order_info.get('error_message', 'N/A')}\n"
            
        elif rule.rule_name == "system_connection_lost":
            base_message += f"QMT连接状态: {trading_data.get('qmt_connected', False)}\n"
            base_message += f"数据源状态: {trading_data.get('data_source_connected', False)}\n"
            
        return base_message
    
    async def _send_notifications(self, alert: PersonalTradingAlert, channels: List[PersonalNotificationChannel]) -> None:
        """发送个人通知"""
        # 检查告警频率限制
        if not await self._check_notification_rate_limit(alert.alert_level):
            logger.warning(f"告警被频率限制抑制: {alert.rule_name}")
            return
        
        # 发送到各个通知渠道
        for channel in channels:
            try:
                if channel == PersonalNotificationChannel.EMAIL:
                    await self._send_email_alert(alert)
                elif channel == PersonalNotificationChannel.WECHAT:
                    await self._send_wechat_alert(alert)
                elif channel == PersonalNotificationChannel.DESKTOP:
                    await self._send_desktop_alert(alert)
                elif channel == PersonalNotificationChannel.SMS:
                    await self._send_sms_alert(alert)
                    
            except Exception as e:
                logger.error(f"发送 {channel.value} 通知失败: {e}")
    
    async def _send_email_alert(self, alert: PersonalTradingAlert) -> None:
        """发送邮件告警"""
        try:
            config = self.config.email_config
            
            # 创建邮件
            msg = MimeMultipart()
            msg['From'] = config['username']
            msg['To'] = config['to_email']
            
            # 邮件主题包含告警级别
            subject_prefix = {
                PersonalAlertLevel.INFO: "📊",
                PersonalAlertLevel.WARNING: "⚠️", 
                PersonalAlertLevel.CRITICAL: "🚨",
                PersonalAlertLevel.EMERGENCY: "🔴"
            }
            
            msg['Subject'] = f"{subject_prefix[alert.alert_level]} 个人交易告警 - {alert.rule_name}"
            
            # 邮件正文
            body = f"""
个人量化交易告警通知

{alert.message}

详细数据:
{json.dumps(alert.trading_data, indent=2, ensure_ascii=False)}

告警ID: {alert.alert_id}
触发时间: {alert.triggered_at.strftime('%Y-%m-%d %H:%M:%S')}

请及时查看交易状态并采取必要措施。

---
量化交易监控系统
            """
            
            msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            # 发送邮件
            with smtplib.SMTP(config['smtp_server'], int(config['smtp_port'])) as server:
                server.starttls()
                server.login(config['username'], config['password'])
                server.send_message(msg)
            
            logger.info(f"邮件告警发送成功: {alert.rule_name}")
            
        except Exception as e:
            logger.error(f"邮件告警发送失败: {e}")
    
    async def _send_wechat_alert(self, alert: PersonalTradingAlert) -> None:
        """发送微信告警"""
        try:
            if not self.config.wechat_config.get('enabled', False):
                logger.debug("微信告警未启用")
                return
                
            webhook_url = self.config.wechat_config['webhook_url']
            
            # 微信消息格式
            emoji_map = {
                PersonalAlertLevel.INFO: "📊",
                PersonalAlertLevel.WARNING: "⚠️",
                PersonalAlertLevel.CRITICAL: "🚨", 
                PersonalAlertLevel.EMERGENCY: "🔴"
            }
            
            message_data = {
                "msgtype": "text",
                "text": {
                    "content": f"{emoji_map[alert.alert_level]} 个人交易告警\n\n{alert.message}"
                }
            }
            
            # 发送微信消息
            async with aiohttp.ClientSession() as session:
                async with session.post(webhook_url, json=message_data) as response:
                    if response.status == 200:
                        logger.info(f"微信告警发送成功: {alert.rule_name}")
                    else:
                        logger.error(f"微信告警发送失败: HTTP {response.status}")
                        
        except Exception as e:
            logger.error(f"微信告警发送失败: {e}")
    
    async def _send_desktop_alert(self, alert: PersonalTradingAlert) -> None:
        """发送桌面通知"""
        try:
            # Windows桌面通知
            if os.name == 'nt':
                import win10toast
                toaster = win10toast.ToastNotifier()
                toaster.show_toast(
                    title=f"交易告警 - {alert.rule_name}",
                    msg=alert.message[:100],  # 限制长度
                    duration=10,
                    threaded=True
                )
            
            logger.info(f"桌面通知发送成功: {alert.rule_name}")
            
        except Exception as e:
            logger.error(f"桌面通知发送失败: {e}")
    
    async def _send_sms_alert(self, alert: PersonalTradingAlert) -> None:
        """发送短信告警 (预留接口)"""
        # 这里可以集成短信服务API (如阿里云、腾讯云短信)
        logger.info(f"短信告警 (未实现): {alert.rule_name}")
    
    async def _check_notification_rate_limit(self, alert_level: PersonalAlertLevel) -> bool:
        """检查通知频率限制"""
        now = datetime.now()
        hour_key = now.strftime('%Y-%m-%d %H')
        
        # 紧急告警不受限制
        if alert_level == PersonalAlertLevel.EMERGENCY and self.config.emergency_alert_no_limit:
            return True
        
        # 检查小时内告警数量
        current_count = self.notification_count.get(hour_key, 0)
        if current_count >= self.config.max_alerts_per_hour:
            return False
        
        # 增加计数
        self.notification_count[hour_key] = current_count + 1
        
        # 清理过期计数
        cutoff_time = now - timedelta(hours=2)
        expired_keys = [k for k in self.notification_count.keys() 
                       if datetime.strptime(k, '%Y-%m-%d %H') < cutoff_time]
        for key in expired_keys:
            del self.notification_count[key]
        
        return True
    
    async def _validate_config(self) -> bool:
        """验证个人配置"""
        try:
            # 验证资金配置
            if self.config.total_capital <= 0:
                logger.error("总资金必须大于0")
                return False
            
            if self.config.max_single_loss >= self.config.total_capital:
                logger.error("单日最大亏损不能超过总资金")
                return False
            
            # 验证邮件配置
            email_config = self.config.email_config
            required_email_fields = ['smtp_server', 'smtp_port', 'username', 'password', 'to_email']
            for field in required_email_fields:
                if not email_config.get(field):
                    logger.warning(f"邮件配置缺少字段: {field}")
            
            return True
            
        except Exception as e:
            logger.error(f"配置验证失败: {e}")
            return False
    
    async def _monitoring_loop(self) -> None:
        """监控循环"""
        while self.is_running:
            try:
                # 检查是否在交易时间
                if self.config.trading_hours_only and not self._is_trading_hours():
                    await asyncio.sleep(60)  # 非交易时间延长检查间隔
                    continue
                
                # 获取当前交易数据并检查告警
                trading_data = await self._collect_trading_data()
                alerts = await self.check_trading_status(trading_data)
                
                if alerts:
                    logger.info(f"触发 {len(alerts)} 个个人告警")
                
                await asyncio.sleep(self.config.check_interval_seconds)
                
            except Exception as e:
                logger.error(f"监控循环异常: {e}")
                await asyncio.sleep(30)
    
    def _is_trading_hours(self) -> bool:
        """检查是否在交易时间"""
        now = datetime.now()
        weekday = now.weekday()
        hour = now.hour
        
        # 周一到周五
        if weekday >= 5:  # 周六日
            return False
        
        # A股交易时间: 9:30-11:30, 13:00-15:00
        morning_session = 9 <= hour < 12
        afternoon_session = 13 <= hour < 15
        
        return morning_session or afternoon_session
    
    async def _collect_trading_data(self) -> Dict[str, Any]:
        """收集当前交易数据"""
        # 这里应该集成实际的数据收集逻辑
        # 从QMT、数据库等获取实时交易数据
        
        # 模拟数据结构
        return {
            "daily_pnl": 0.0,           # 今日盈亏
            "position_ratio": 0.0,      # 仓位比例
            "drawdown": 0.0,            # 当前回撤
            "order_status": "pending",   # 订单状态
            "trading_volume": 0,         # 交易量
            "avg_volume": 1000,         # 平均交易量
            "qmt_connected": True,       # QMT连接状态
            "data_delay_seconds": 5,     # 数据延迟
            "strategy_error": None,      # 策略错误
            "timestamp": datetime.now()
        }
    
    async def get_alert_summary(self) -> Dict[str, Any]:
        """获取告警摘要"""
        active_count = len(self.active_alerts)
        critical_count = sum(1 for alert in self.active_alerts.values() 
                           if alert.alert_level in [PersonalAlertLevel.CRITICAL, PersonalAlertLevel.EMERGENCY])
        
        # 最近24小时告警统计
        one_day_ago = datetime.now() - timedelta(hours=24)
        recent_alerts = [alert for alert in self.alert_history 
                        if alert.triggered_at > one_day_ago]
        
        return {
            "active_alerts": active_count,
            "critical_alerts": critical_count,
            "alerts_24h": len(recent_alerts),
            "enabled_rules": sum(1 for rule in self.alert_rules.values() if rule.enabled),
            "last_check": datetime.now().isoformat(),
            "monitoring_status": "running" if self.is_running else "stopped"
        }
    
    async def acknowledge_alert(self, alert_id: str) -> bool:
        """确认告警"""
        if alert_id in self.active_alerts:
            self.active_alerts[alert_id].acknowledged = True
            logger.info(f"告警已确认: {alert_id}")
            return True
        return False
    
    async def resolve_alert(self, alert_id: str) -> bool:
        """解决告警"""
        if alert_id in self.active_alerts:
            alert = self.active_alerts[alert_id]
            alert.resolved = True
            del self.active_alerts[alert_id]
            logger.info(f"告警已解决: {alert_id}")
            return True
        return False
    
    def update_config(self, new_config: Dict[str, Any]) -> bool:
        """更新个人配置"""
        try:
            for key, value in new_config.items():
                if hasattr(self.config, key):
                    setattr(self.config, key, value)
            
            logger.info("个人告警配置已更新")
            return True
            
        except Exception as e:
            logger.error(f"更新配置失败: {e}")
            return False

# 全局个人告警管理器实例
_personal_alert_manager: Optional[PersonalAlertManager] = None

async def initialize_personal_alerts(config: PersonalAlertConfig) -> PersonalAlertManager:
    """初始化个人告警管理器"""
    global _personal_alert_manager
    
    if _personal_alert_manager is None:
        _personal_alert_manager = PersonalAlertManager(config)
        await _personal_alert_manager.initialize()
    
    return _personal_alert_manager

async def get_personal_alert_manager() -> PersonalAlertManager:
    """获取个人告警管理器实例"""
    global _personal_alert_manager
    if _personal_alert_manager is None:
        raise RuntimeError("个人告警管理器未初始化，请先调用 initialize_personal_alerts")
    return _personal_alert_manager

async def quick_check_trading_status(trading_data: Dict[str, Any]) -> List[PersonalTradingAlert]:
    """快速检查交易状态"""
    manager = await get_personal_alert_manager()
    return await manager.check_trading_status(trading_data)

# 便捷配置函数
def create_conservative_config(total_capital: float) -> PersonalAlertConfig:
    """创建保守型个人告警配置"""
    return PersonalAlertConfig(
        total_capital=total_capital,
        max_single_loss=total_capital * 0.02,  # 2%单日亏损
        max_position_ratio=0.3,                # 30%最大仓位
        max_drawdown=0.05,                     # 5%最大回撤
        max_alerts_per_hour=5                  # 保守告警频率
    )

def create_aggressive_config(total_capital: float) -> PersonalAlertConfig:
    """创建激进型个人告警配置"""
    return PersonalAlertConfig(
        total_capital=total_capital,
        max_single_loss=total_capital * 0.05,  # 5%单日亏损
        max_position_ratio=0.6,                # 60%最大仓位
        max_drawdown=0.15,                     # 15%最大回撤
        max_alerts_per_hour=15                 # 更多告警
    )

def create_default_config() -> PersonalAlertConfig:
    """创建默认个人告警配置"""
    return PersonalAlertConfig()  # 使用默认值