"""
Notification Service Data Models

Version: 1.0.0
Last Update: 2025-08-28
Author: Notification Service Team
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum
import uuid


class NotificationPriority(str, Enum):
    """通知优先级"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class NotificationChannel(str, Enum):
    """通知渠道"""
    EMAIL = "email"
    SMS = "sms"
    WEBHOOK = "webhook"
    WEBSOCKET = "websocket"
    PUSH = "push"
    WECHAT = "wechat"
    DINGTALK = "dingtalk"


class NotificationStatus(str, Enum):
    """通知状态"""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    EXPIRED = "expired"


class AlertType(str, Enum):
    """告警类型"""
    RISK_LIMIT = "risk_limit"
    PERFORMANCE = "performance"
    SYSTEM = "system"
    TRADE = "trade"
    MARKET = "market"
    STRATEGY = "strategy"


class Notification(BaseModel):
    """通知模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="通知ID")
    title: str = Field(description="通知标题", min_length=1, max_length=200)
    content: str = Field(description="通知内容", min_length=1)
    
    priority: NotificationPriority = Field(description="优先级")
    channels: List[NotificationChannel] = Field(description="发送渠道", min_length=1)
    
    recipients: List[str] = Field(description="接收人列表", min_length=1)
    
    alert_type: Optional[AlertType] = Field(default=None, description="告警类型")
    source_service: Optional[str] = Field(default=None, description="来源服务")
    
    created_time: datetime = Field(default_factory=datetime.now, description="创建时间")
    scheduled_time: Optional[datetime] = Field(default=None, description="计划发送时间")
    sent_time: Optional[datetime] = Field(default=None, description="实际发送时间")
    
    status: NotificationStatus = Field(default=NotificationStatus.PENDING, description="发送状态")
    
    # 发送结果
    delivery_results: Dict[str, Dict[str, Any]] = Field(default_factory=dict, description="各渠道发送结果")
    
    # 模板和格式
    template_id: Optional[str] = Field(default=None, description="模板ID")
    template_variables: Dict[str, Any] = Field(default_factory=dict, description="模板变量")
    
    # 重试配置
    max_retry_count: int = Field(default=3, description="最大重试次数", ge=0)
    current_retry_count: int = Field(default=0, description="当前重试次数", ge=0)
    
    # 过期配置
    expire_time: Optional[datetime] = Field(default=None, description="过期时间")
    
    metadata: Dict[str, Any] = Field(default_factory=dict, description="通知元数据")
    
    @property
    def is_expired(self) -> bool:
        """是否已过期"""
        return self.expire_time is not None and datetime.now() > self.expire_time
    
    @property
    def delivery_success_rate(self) -> float:
        """发送成功率"""
        if not self.delivery_results:
            return 0.0
        
        success_count = sum(1 for result in self.delivery_results.values() 
                           if result.get('success', False))
        return success_count / len(self.delivery_results)


class NotificationTemplate(BaseModel):
    """通知模板模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="模板ID")
    name: str = Field(description="模板名称", min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, description="模板描述")
    
    # 模板内容
    title_template: str = Field(description="标题模板", min_length=1)
    content_template: str = Field(description="内容模板", min_length=1)
    
    # 渠道特定模板
    channel_templates: Dict[str, Dict[str, str]] = Field(default_factory=dict, description="渠道特定模板")
    
    # 模板变量
    required_variables: List[str] = Field(default_factory=list, description="必需变量")
    optional_variables: List[str] = Field(default_factory=list, description="可选变量")
    
    # 适用配置
    applicable_alert_types: List[AlertType] = Field(default_factory=list, description="适用告警类型")
    default_priority: NotificationPriority = Field(default=NotificationPriority.MEDIUM, description="默认优先级")
    
    created_time: datetime = Field(default_factory=datetime.now, description="创建时间")
    last_modified: datetime = Field(default_factory=datetime.now, description="最后修改时间")
    
    is_active: bool = Field(default=True, description="是否启用")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="模板元数据")


class NotificationRule(BaseModel):
    """通知规则模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="规则ID")
    name: str = Field(description="规则名称", min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, description="规则描述")
    
    # 触发条件
    trigger_conditions: Dict[str, Any] = Field(description="触发条件")
    
    # 通知配置
    template_id: str = Field(description="使用的模板ID", min_length=1)
    default_channels: List[NotificationChannel] = Field(description="默认发送渠道")
    default_recipients: List[str] = Field(description="默认接收人")
    priority: NotificationPriority = Field(description="通知优先级")
    
    # 频率控制
    cooldown_minutes: int = Field(default=0, description="冷却时间（分钟）", ge=0)
    max_notifications_per_hour: Optional[int] = Field(default=None, description="每小时最大通知数", ge=1)
    
    # 时间限制
    active_hours: Optional[Dict[str, int]] = Field(default=None, description="活跃时间")  # {"start": 9, "end": 17}
    active_weekdays: List[int] = Field(default=[0,1,2,3,4], description="活跃工作日")  # 0=周一
    
    # 规则状态
    is_active: bool = Field(default=True, description="是否启用")
    created_time: datetime = Field(default_factory=datetime.now, description="创建时间")
    last_triggered: Optional[datetime] = Field(default=None, description="最后触发时间")
    
    metadata: Dict[str, Any] = Field(default_factory=dict, description="规则元数据")


class NotificationChannel_Config(BaseModel):
    """通知渠道配置模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    channel: NotificationChannel = Field(description="渠道类型")
    is_enabled: bool = Field(default=True, description="是否启用")
    
    # 渠道配置
    config: Dict[str, Any] = Field(description="渠道配置")
    
    # 发送限制
    rate_limit_per_minute: Optional[int] = Field(default=None, description="每分钟发送限制", ge=1)
    rate_limit_per_hour: Optional[int] = Field(default=None, description="每小时发送限制", ge=1)
    
    # 重试配置
    max_retries: int = Field(default=3, description="最大重试次数", ge=0)
    retry_delay_seconds: int = Field(default=60, description="重试延迟秒数", ge=1)
    
    # 优先级过滤
    min_priority: NotificationPriority = Field(default=NotificationPriority.LOW, description="最低优先级")
    
    metadata: Dict[str, Any] = Field(default_factory=dict, description="渠道元数据")


class AlertSubscription(BaseModel):
    """告警订阅模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="订阅ID")
    user_id: str = Field(description="用户ID", min_length=1)
    
    # 订阅配置
    subscribed_alert_types: List[AlertType] = Field(description="订阅的告警类型")
    subscribed_services: List[str] = Field(default_factory=list, description="订阅的服务")
    
    # 接收配置
    preferred_channels: List[NotificationChannel] = Field(description="首选渠道")
    contact_info: Dict[str, str] = Field(description="联系信息")  # {"email": "xxx", "phone": "xxx"}
    
    # 过滤条件
    min_priority: NotificationPriority = Field(default=NotificationPriority.MEDIUM, description="最低优先级")
    keywords_filter: List[str] = Field(default_factory=list, description="关键词过滤")
    
    # 时间限制
    quiet_hours: Optional[Dict[str, int]] = Field(default=None, description="免打扰时间")
    
    is_active: bool = Field(default=True, description="是否启用")
    created_time: datetime = Field(default_factory=datetime.now, description="创建时间")
    
    metadata: Dict[str, Any] = Field(default_factory=dict, description="订阅元数据")


class NotificationMetrics(BaseModel):
    """通知指标模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    # 发送统计
    total_sent: int = Field(default=0, description="总发送数", ge=0)
    successful_deliveries: int = Field(default=0, description="成功发送数", ge=0)
    failed_deliveries: int = Field(default=0, description="失败发送数", ge=0)
    
    # 按渠道统计
    channel_stats: Dict[str, Dict[str, int]] = Field(default_factory=dict, description="渠道统计")
    
    # 按优先级统计
    priority_stats: Dict[str, int] = Field(default_factory=dict, description="优先级统计")
    
    # 时间统计
    avg_delivery_time_seconds: float = Field(default=0.0, description="平均发送时间", ge=0)
    max_delivery_time_seconds: float = Field(default=0.0, description="最大发送时间", ge=0)
    
    # 错误统计
    error_types: Dict[str, int] = Field(default_factory=dict, description="错误类型统计")
    
    # 时间范围
    metrics_start_time: datetime = Field(default_factory=datetime.now, description="指标开始时间")
    metrics_end_time: datetime = Field(default_factory=datetime.now, description="指标结束时间")
    
    @property
    def success_rate(self) -> float:
        """成功率"""
        total = self.total_sent
        return self.successful_deliveries / total if total > 0 else 0.0
    
    @property
    def failure_rate(self) -> float:
        """失败率"""
        return 1.0 - self.success_rate