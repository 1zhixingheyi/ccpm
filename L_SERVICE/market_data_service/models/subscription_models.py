"""
订阅数据模型

定义实时数据订阅相关的数据模型：
1. 订阅请求和响应模型
2. 订阅状态和指标模型
3. 订阅配置和管理模型
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime
from enum import Enum


class SubscriptionType(str, Enum):
    """订阅类型"""
    REAL_TIME = "real_time"
    LEVEL2 = "level2"
    TRADE = "trade"
    ORDER_BOOK = "order_book"


class SubscriptionStatus(str, Enum):
    """订阅状态"""
    PENDING = "pending"
    ACTIVE = "active"
    PAUSED = "paused"
    ERROR = "error"
    CANCELLED = "cancelled"


class SubscriptionRequest(BaseModel):
    """订阅请求模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    symbols: List[str] = Field(description="订阅股票代码", min_items=1)
    subscription_type: SubscriptionType = Field(description="订阅类型")
    push_interval_ms: int = Field(description="推送间隔(毫秒)", default=100, ge=10)
    subscriber_id: str = Field(description="订阅者ID")


class SubscriptionResponse(BaseModel):
    """订阅响应模型"""
    model_config = ConfigDict(str_strip_whitespace=True, validate_assignment=True)
    
    subscription_id: str = Field(description="订阅ID")
    status: SubscriptionStatus = Field(description="订阅状态")
    message: str = Field(description="响应消息", default="")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")


class SubscriptionMetrics(BaseModel):
    """订阅指标模型"""
    model_config = ConfigDict(str_strip_whitespace=True, validate_assignment=True)
    
    subscription_id: str = Field(description="订阅ID")
    push_count: int = Field(description="推送次数", default=0)
    error_count: int = Field(description="错误次数", default=0)
    last_push_time: Optional[datetime] = Field(description="最后推送时间", default=None)
    avg_latency_ms: float = Field(description="平均延迟(毫秒)", default=0.0)