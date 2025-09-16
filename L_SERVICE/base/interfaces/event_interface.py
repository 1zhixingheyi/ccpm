"""
事件总线统一接口定义

定义服务间事件驱动通信的标准接口，支持：
1. 异步事件发布和订阅机制
2. 事件持久化和重放机制  
3. 事件过滤和路由机制
4. 事件监控和告警机制
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Callable, Optional, AsyncIterator
from datetime import datetime
from enum import Enum
from dataclasses import dataclass
import uuid


class EventType(str, Enum):
    """事件类型枚举"""
    # 数据事件
    MARKET_DATA_UPDATED = "market_data.updated"
    MARKET_DATA_ERROR = "market_data.error"
    
    # 策略事件
    STRATEGY_REGISTERED = "strategy.registered"
    STRATEGY_EXECUTED = "strategy.executed"
    SIGNALS_GENERATED = "signals.generated"
    
    # 交易事件
    ORDER_PLACED = "order.placed"
    ORDER_FILLED = "order.filled"
    ORDER_CANCELLED = "order.cancelled"
    ORDER_REJECTED = "order.rejected"
    
    # 风险事件
    RISK_ALERT = "risk.alert"
    RISK_LIMIT_BREACH = "risk.limit_breach"
    EMERGENCY_STOP = "risk.emergency_stop"
    
    # 组合事件
    PORTFOLIO_CREATED = "portfolio.created"
    PORTFOLIO_REBALANCED = "portfolio.rebalanced"
    PERFORMANCE_CALCULATED = "portfolio.performance_calculated"
    
    # 系统事件
    SERVICE_STARTED = "service.started"
    SERVICE_STOPPED = "service.stopped"
    SERVICE_ERROR = "service.error"
    HEALTH_CHECK_FAILED = "service.health_failed"


class EventPriority(int, Enum):
    """事件优先级"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class Event:
    """事件数据模型"""
    id: str
    type: EventType
    source_service: str
    target_service: Optional[str] = None
    priority: EventPriority = EventPriority.NORMAL
    data: Dict[str, Any] = None
    context: Dict[str, Any] = None
    timestamp: datetime = None
    retry_count: int = 0
    max_retries: int = 3
    
    def __post_init__(self):
        if self.id is None:
            self.id = str(uuid.uuid4())
        if self.timestamp is None:
            self.timestamp = datetime.now()
        if self.data is None:
            self.data = {}
        if self.context is None:
            self.context = {}


# 事件处理器类型定义
EventHandler = Callable[[Event], None]
AsyncEventHandler = Callable[[Event], Any]


class IEventBus(ABC):
    """事件总线接口
    
    提供高性能的异步事件发布订阅机制，支持：
    - 事件异步发布和批量发布
    - 灵活的订阅和取消订阅
    - 事件持久化和重放
    - 事件过滤和条件处理
    """
    
    @abstractmethod
    async def publish(self, event: Event) -> bool:
        """
        发布单个事件
        
        Args:
            event: 事件对象
            
        Returns:
            bool: 发布是否成功
        """
        pass
    
    @abstractmethod
    async def publish_batch(self, events: List[Event]) -> int:
        """
        批量发布事件
        
        Args:
            events: 事件列表
            
        Returns:
            int: 成功发布的事件数量
        """
        pass
    
    @abstractmethod
    async def subscribe(self, event_type: EventType, handler: AsyncEventHandler,
                       filter_func: Optional[Callable[[Event], bool]] = None) -> str:
        """
        订阅事件
        
        Args:
            event_type: 事件类型
            handler: 事件处理器
            filter_func: 事件过滤函数
            
        Returns:
            str: 订阅ID
        """
        pass
    
    @abstractmethod
    async def unsubscribe(self, subscription_id: str) -> bool:
        """
        取消订阅
        
        Args:
            subscription_id: 订阅ID
            
        Returns:
            bool: 取消是否成功
        """
        pass
    
    @abstractmethod
    async def get_event_history(self, event_type: EventType,
                              start_time: datetime,
                              end_time: datetime,
                              limit: int = 1000) -> List[Event]:
        """
        获取事件历史
        
        Args:
            event_type: 事件类型
            start_time: 开始时间
            end_time: 结束时间
            limit: 最大返回数量
            
        Returns:
            List[Event]: 历史事件列表
        """
        pass
    
    @abstractmethod
    async def replay_events(self, event_ids: List[str]) -> int:
        """
        重放事件
        
        Args:
            event_ids: 要重放的事件ID列表
            
        Returns:
            int: 成功重放的事件数量
        """
        pass


class IEventFilter(ABC):
    """事件过滤器接口"""
    
    @abstractmethod
    def should_process(self, event: Event) -> bool:
        """
        判断事件是否应该被处理
        
        Args:
            event: 事件对象
            
        Returns:
            bool: 是否处理该事件
        """
        pass


class IEventPersistence(ABC):
    """事件持久化接口"""
    
    @abstractmethod
    async def save_event(self, event: Event) -> bool:
        """保存事件到存储"""
        pass
    
    @abstractmethod
    async def load_events(self, event_type: Optional[EventType] = None,
                         start_time: Optional[datetime] = None,
                         end_time: Optional[datetime] = None,
                         limit: int = 1000) -> List[Event]:
        """从存储加载事件"""
        pass
    
    @abstractmethod
    async def delete_events(self, event_ids: List[str]) -> int:
        """删除事件"""
        pass


@dataclass
class EventMetrics:
    """事件总线指标"""
    total_published: int = 0
    total_processed: int = 0
    failed_events: int = 0
    active_subscriptions: int = 0
    avg_processing_time: float = 0.0
    queue_depth: int = 0
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class IEventMetrics(ABC):
    """事件指标接口"""
    
    @abstractmethod
    async def get_metrics(self) -> EventMetrics:
        """获取事件总线指标"""
        pass
    
    @abstractmethod
    async def reset_metrics(self) -> None:
        """重置事件指标"""
        pass