"""
风险告警服务接口定义
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any
from datetime import datetime
from enum import Enum
from dataclasses import dataclass


class AlertLevel(Enum):
    """告警级别"""
    INFO = "info"          # 信息级别
    WARNING = "warning"    # 警告级别  
    HIGH = "high"         # 高危级别
    CRITICAL = "critical" # 严重级别


class AlertStatus(Enum):
    """告警状态"""
    ACTIVE = "active"        # 活跃
    ACKNOWLEDGED = "acked"   # 已确认
    RESOLVED = "resolved"    # 已解决
    SUPPRESSED = "suppressed" # 已抑制


@dataclass
class AlertConfig:
    """告警配置"""
    alert_type: str                    # 告警类型
    threshold: float                   # 告警阈值
    level: AlertLevel                  # 告警级别
    enabled: bool = True               # 是否启用
    cooldown_seconds: int = 300        # 冷却时间(秒)
    auto_resolve: bool = False         # 是否自动解决
    notification_channels: List[str] = None  # 通知渠道
    
    def __post_init__(self):
        if self.notification_channels is None:
            self.notification_channels = []


@dataclass
class Alert:
    """风险告警"""
    alert_id: str                      # 告警ID
    alert_type: str                    # 告警类型
    level: AlertLevel                  # 告警级别
    status: AlertStatus                # 告警状态
    title: str                         # 告警标题
    message: str                       # 告警消息
    portfolio_id: Optional[str] = None # 组合ID
    symbol: Optional[str] = None       # 股票代码
    current_value: Optional[float] = None  # 当前值
    threshold_value: Optional[float] = None  # 阈值
    metadata: Dict[str, Any] = None    # 元数据
    created_at: datetime = None        # 创建时间
    updated_at: datetime = None        # 更新时间
    resolved_at: Optional[datetime] = None  # 解决时间
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.updated_at is None:
            self.updated_at = self.created_at
        if self.metadata is None:
            self.metadata = {}


class IAlertService(ABC):
    """风险告警服务接口"""
    
    @abstractmethod
    async def create_alert(self, alert_type: str, level: AlertLevel, 
                         title: str, message: str, **kwargs) -> Alert:
        """
        创建风险告警
        
        Args:
            alert_type: 告警类型
            level: 告警级别
            title: 告警标题
            message: 告警消息
            **kwargs: 其他告警数据
            
        Returns:
            Alert: 创建的告警对象
        """
        pass
    
    @abstractmethod
    async def acknowledge_alert(self, alert_id: str, user_id: str, 
                              comment: Optional[str] = None) -> bool:
        """
        确认告警
        
        Args:
            alert_id: 告警ID
            user_id: 确认用户ID
            comment: 确认备注
            
        Returns:
            bool: 确认是否成功
        """
        pass
    
    @abstractmethod
    async def resolve_alert(self, alert_id: str, user_id: str,
                          resolution: Optional[str] = None) -> bool:
        """
        解决告警
        
        Args:
            alert_id: 告警ID
            user_id: 解决用户ID
            resolution: 解决方案描述
            
        Returns:
            bool: 解决是否成功
        """
        pass
    
    @abstractmethod
    async def suppress_alert(self, alert_id: str, duration_minutes: int,
                           reason: Optional[str] = None) -> bool:
        """
        抑制告警
        
        Args:
            alert_id: 告警ID
            duration_minutes: 抑制时长(分钟)
            reason: 抑制原因
            
        Returns:
            bool: 抑制是否成功
        """
        pass
    
    @abstractmethod
    async def get_active_alerts(self, portfolio_id: Optional[str] = None, 
                              level: Optional[AlertLevel] = None) -> List[Alert]:
        """
        获取活跃告警
        
        Args:
            portfolio_id: 组合ID(可选)
            level: 告警级别过滤(可选)
            
        Returns:
            List[Alert]: 活跃告警列表
        """
        pass
    
    @abstractmethod
    async def get_alert_statistics(self, start_time: datetime,
                                 end_time: datetime) -> Dict[str, Any]:
        """
        获取告警统计
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            
        Returns:
            Dict[str, Any]: 告警统计数据
        """
        pass
    
    @abstractmethod
    async def configure_alert(self, alert_type: str, config: AlertConfig) -> bool:
        """
        配置告警规则
        
        Args:
            alert_type: 告警类型
            config: 告警配置
            
        Returns:
            bool: 配置是否成功
        """
        pass
    
    @abstractmethod
    async def test_alert(self, alert_type: str, test_data: Dict[str, Any]) -> Alert:
        """
        测试告警规则
        
        Args:
            alert_type: 告警类型
            test_data: 测试数据
            
        Returns:
            Alert: 测试生成的告警(不会实际保存)
        """
        pass