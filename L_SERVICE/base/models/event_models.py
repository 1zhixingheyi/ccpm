"""
事件数据模型

定义事件总线使用的标准事件模型，基于Pydantic v2实现：
1. 基础事件模型和事件类型
2. 特定领域事件模型（交易、风险、数据等）
3. 事件订阅和处理模型
4. 事件持久化和重放模型
"""

from pydantic import BaseModel, Field, ConfigDict, validator
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from enum import Enum
import uuid


class EventSeverity(str, Enum):
    """事件严重级别"""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class EventCategory(str, Enum):
    """事件分类"""
    SYSTEM = "system"        # 系统事件
    BUSINESS = "business"    # 业务事件
    DATA = "data"           # 数据事件
    TRADING = "trading"     # 交易事件
    RISK = "risk"          # 风险事件
    MONITORING = "monitoring" # 监控事件


class BaseEvent(BaseModel):
    """基础事件模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        extra="allow"  # 允许额外字段
    )
    
    # 基础标识
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="事件ID")
    type: str = Field(description="事件类型")
    category: EventCategory = Field(description="事件分类")
    severity: EventSeverity = Field(description="严重级别", default=EventSeverity.INFO)
    
    # 来源信息
    source_service: str = Field(description="来源服务")
    source_method: Optional[str] = Field(description="来源方法", default=None)
    correlation_id: Optional[str] = Field(description="关联ID", default=None)
    
    # 目标信息
    target_service: Optional[str] = Field(description="目标服务", default=None)
    target_method: Optional[str] = Field(description="目标方法", default=None)
    
    # 事件数据
    data: Dict[str, Any] = Field(default_factory=dict, description="事件数据")
    context: Dict[str, Any] = Field(default_factory=dict, description="事件上下文")
    
    # 时间信息
    timestamp: datetime = Field(default_factory=datetime.now, description="事件时间")
    expires_at: Optional[datetime] = Field(description="过期时间", default=None)
    
    # 处理控制
    retry_count: int = Field(description="重试次数", default=0, ge=0)
    max_retries: int = Field(description="最大重试", default=3, ge=0)
    processing_timeout: int = Field(description="处理超时(秒)", default=30, ge=1)
    
    @property
    def is_expired(self) -> bool:
        """检查事件是否过期"""
        if self.expires_at is None:
            return False
        return datetime.now() > self.expires_at
    
    @property
    def can_retry(self) -> bool:
        """检查是否可以重试"""
        return self.retry_count < self.max_retries


class ServiceEvent(BaseEvent):
    """服务事件模型"""
    category: EventCategory = Field(default=EventCategory.SYSTEM, description="事件分类")
    
    # 服务状态事件
    service_version: Optional[str] = Field(description="服务版本", default=None)
    previous_status: Optional[str] = Field(description="之前状态", default=None) 
    current_status: Optional[str] = Field(description="当前状态", default=None)
    
    # 性能指标
    response_time_ms: Optional[float] = Field(description="响应时间(毫秒)", ge=0, default=None)
    memory_usage_mb: Optional[float] = Field(description="内存使用(MB)", ge=0, default=None)
    cpu_usage_percent: Optional[float] = Field(description="CPU使用率", ge=0, le=100, default=None)


class DataEvent(BaseEvent):
    """数据事件模型"""
    category: EventCategory = Field(default=EventCategory.DATA, description="事件分类")
    
    # 数据来源
    data_source: str = Field(description="数据来源")
    data_type: str = Field(description="数据类型")  # tick, kline, fundamental等
    
    # 数据标识
    symbols: List[str] = Field(description="股票代码列表", default_factory=list)
    start_time: Optional[datetime] = Field(description="数据开始时间", default=None)
    end_time: Optional[datetime] = Field(description="数据结束时间", default=None)
    
    # 数据质量
    record_count: Optional[int] = Field(description="记录数量", ge=0, default=None)
    data_quality_score: Optional[float] = Field(description="数据质量分数", ge=0, le=1, default=None)
    missing_data_count: Optional[int] = Field(description="缺失数据数量", ge=0, default=None)


class TradingEvent(BaseEvent):
    """交易事件模型"""
    category: EventCategory = Field(default=EventCategory.TRADING, description="事件分类")
    
    # 交易标识
    order_id: Optional[str] = Field(description="订单ID", default=None)
    symbol: str = Field(description="股票代码")
    account_id: str = Field(description="账户ID")
    
    # 交易信息
    side: str = Field(description="买卖方向")  # buy, sell
    quantity: Optional[float] = Field(description="数量", ge=0, default=None)
    price: Optional[float] = Field(description="价格", ge=0, default=None)
    order_type: Optional[str] = Field(description="订单类型", default=None)
    
    # 执行信息
    broker_name: Optional[str] = Field(description="券商名称", default=None)
    execution_venue: Optional[str] = Field(description="执行场所", default=None)
    commission: Optional[float] = Field(description="手续费", ge=0, default=None)


class RiskEvent(BaseEvent):
    """风险事件模型"""
    category: EventCategory = Field(default=EventCategory.RISK, description="事件分类")
    severity: EventSeverity = Field(default=EventSeverity.WARNING, description="严重级别")
    
    # 风险标识
    portfolio_id: Optional[str] = Field(description="组合ID", default=None)
    account_id: Optional[str] = Field(description="账户ID", default=None)
    symbol: Optional[str] = Field(description="股票代码", default=None)
    
    # 风险指标
    risk_type: str = Field(description="风险类型")  # position, var, concentration等
    risk_value: Optional[float] = Field(description="风险值", default=None)
    risk_limit: Optional[float] = Field(description="风险限额", default=None)
    breach_ratio: Optional[float] = Field(description="违约比率", ge=0, default=None)
    
    # 处理信息
    action_required: bool = Field(description="需要处理", default=True)
    auto_handled: bool = Field(description="自动处理", default=False)
    responsible_user: Optional[str] = Field(description="责任人", default=None)


class EventSubscription(BaseModel):
    """事件订阅模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    # 订阅标识
    subscription_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="订阅ID")
    subscriber_service: str = Field(description="订阅者服务")
    
    # 订阅配置
    event_types: List[str] = Field(description="订阅的事件类型", min_items=1)
    event_categories: Optional[List[EventCategory]] = Field(description="事件分类过滤", default=None)
    severity_filter: Optional[EventSeverity] = Field(description="严重级别过滤", default=None)
    
    # 处理配置
    handler_method: str = Field(description="处理方法名")
    async_processing: bool = Field(description="异步处理", default=True)
    batch_processing: bool = Field(description="批量处理", default=False)
    batch_size: Optional[int] = Field(description="批量大小", ge=1, default=None)
    
    # 订阅元数据
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    last_processed: Optional[datetime] = Field(description="最后处理时间", default=None)
    is_active: bool = Field(description="是否活跃", default=True)
    
    # 统计信息
    processed_count: int = Field(description="已处理数量", default=0, ge=0)
    error_count: int = Field(description="错误数量", default=0, ge=0)
    
    @property
    def success_rate(self) -> float:
        """处理成功率"""
        if self.processed_count == 0:
            return 0.0
        return (self.processed_count - self.error_count) / self.processed_count


class EventProcessingResult(BaseModel):
    """事件处理结果"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    event_id: str = Field(description="事件ID")
    subscription_id: str = Field(description="订阅ID")
    success: bool = Field(description="处理是否成功")
    processing_time_ms: float = Field(description="处理时间(毫秒)", ge=0)
    
    # 结果数据
    result_data: Optional[Dict[str, Any]] = Field(description="处理结果数据", default=None)
    error_message: Optional[str] = Field(description="错误消息", default=None)
    
    # 处理元数据
    processed_at: datetime = Field(default_factory=datetime.now, description="处理时间")
    processor_service: str = Field(description="处理服务")
    processor_method: str = Field(description="处理方法")