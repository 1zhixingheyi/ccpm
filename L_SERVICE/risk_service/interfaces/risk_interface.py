"""
风险管理服务统一接口定义
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any, AsyncIterator
from datetime import datetime
from enum import Enum
from dataclasses import dataclass

from L_SERVICE.base.interfaces.service_interface import IQuantService


class RiskLevel(Enum):
    """风险级别"""
    LOW = "low"
    MEDIUM = "medium" 
    HIGH = "high"
    CRITICAL = "critical"


class CheckStatus(Enum):
    """检查状态"""
    PASSED = "passed"
    FAILED = "failed"
    WARNING = "warning"
    BLOCKED = "blocked"


@dataclass
class RiskCheckResult:
    """风险检查结果"""
    check_type: str                    # 检查类型
    status: CheckStatus                # 检查状态
    risk_level: RiskLevel              # 风险级别
    message: str                       # 检查消息
    details: Dict[str, Any]            # 详细信息
    threshold: Optional[float] = None  # 风险阈值
    current_value: Optional[float] = None  # 当前值
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class IRiskService(IQuantService):
    """风险管理服务统一接口"""
    
    @abstractmethod
    async def pre_trade_check(self, order_data: Dict[str, Any]) -> List[RiskCheckResult]:
        """
        事前风险检查
        
        Args:
            order_data: 订单数据，包含symbol, quantity, side, price等
            
        Returns:
            List[RiskCheckResult]: 风险检查结果列表
        """
        pass
    
    @abstractmethod 
    async def real_time_monitor(self, portfolio_id: str) -> AsyncIterator[RiskCheckResult]:
        """
        实时风险监控
        
        Args:
            portfolio_id: 组合ID
            
        Yields:
            RiskCheckResult: 实时风险检查结果
        """
        pass
    
    @abstractmethod
    async def calculate_var(self, portfolio_id: str, confidence: float = 0.95, 
                          horizon: int = 1) -> Dict[str, float]:
        """
        计算风险价值(VaR)
        
        Args:
            portfolio_id: 组合ID
            confidence: 置信度
            horizon: 时间跨度(天)
            
        Returns:
            Dict[str, float]: VaR计算结果
        """
        pass
    
    @abstractmethod
    async def calculate_cvar(self, portfolio_id: str, confidence: float = 0.95,
                           horizon: int = 1) -> Dict[str, float]:
        """
        计算条件风险价值(CVaR)
        
        Args:
            portfolio_id: 组合ID
            confidence: 置信度  
            horizon: 时间跨度(天)
            
        Returns:
            Dict[str, float]: CVaR计算结果
        """
        pass
    
    @abstractmethod
    async def get_risk_metrics(self, portfolio_id: str) -> Dict[str, Any]:
        """
        获取组合风险指标
        
        Args:
            portfolio_id: 组合ID
            
        Returns:
            Dict[str, Any]: 风险指标数据
        """
        pass
    
    @abstractmethod
    async def set_risk_limit(self, limit_type: str, limit_value: float, 
                           scope: str = "global") -> bool:
        """
        设置风险限额
        
        Args:
            limit_type: 限额类型 (position, capital, concentration等)
            limit_value: 限额值
            scope: 适用范围 (global, portfolio, symbol等)
            
        Returns:
            bool: 设置是否成功
        """
        pass
    
    @abstractmethod
    async def emergency_stop(self, portfolio_id: str, reason: str) -> bool:
        """
        紧急停止交易
        
        Args:
            portfolio_id: 组合ID
            reason: 停止原因
            
        Returns:
            bool: 停止是否成功
        """
        pass
    
    @abstractmethod
    async def get_alert_history(self, portfolio_id: str, 
                              start_time: datetime, 
                              end_time: datetime) -> List[Dict[str, Any]]:
        """
        获取风险告警历史
        
        Args:
            portfolio_id: 组合ID
            start_time: 开始时间
            end_time: 结束时间
            
        Returns:
            List[Dict[str, Any]]: 告警历史记录
        """
        pass
    
    @abstractmethod
    async def generate_risk_report(self, portfolio_id: str, 
                                 report_type: str = "daily") -> Dict[str, Any]:
        """
        生成风险报告
        
        Args:
            portfolio_id: 组合ID
            report_type: 报告类型 (daily, weekly, monthly)
            
        Returns:
            Dict[str, Any]: 风险报告数据
        """
        pass


class IRiskCalculator(ABC):
    """风险计算器接口"""
    
    @abstractmethod
    async def calculate(self, data: Dict[str, Any]) -> Dict[str, float]:
        """执行风险计算"""
        pass
    
    @abstractmethod
    def get_required_data(self) -> List[str]:
        """获取计算所需数据字段"""
        pass


class IRiskMonitor(ABC):
    """风险监控器接口"""
    
    @abstractmethod
    async def start_monitoring(self, target_id: str) -> None:
        """启动监控"""
        pass
    
    @abstractmethod
    async def stop_monitoring(self, target_id: str) -> None:
        """停止监控"""
        pass
    
    @abstractmethod
    async def get_monitoring_status(self, target_id: str) -> Dict[str, Any]:
        """获取监控状态"""
        pass