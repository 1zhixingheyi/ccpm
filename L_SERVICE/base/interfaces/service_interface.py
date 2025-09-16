"""
量化服务统一接口定义

定义所有量化服务必须实现的标准接口，确保服务间一致性和可互换性。
基于DRY设计理念，统一服务生命周期管理、健康检查、指标收集等通用功能。
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum
from dataclasses import dataclass


class ServiceStatus(str, Enum):
    """服务状态枚举"""
    INITIALIZING = "initializing"
    RUNNING = "running" 
    DEGRADED = "degraded"
    ERROR = "error"
    STOPPING = "stopping"
    STOPPED = "stopped"


class HealthCheckLevel(str, Enum):
    """健康检查级别"""
    BASIC = "basic"      # 基础检查：服务是否响应
    DETAILED = "detailed" # 详细检查：依赖服务、资源使用
    DEEP = "deep"        # 深度检查：完整业务功能


@dataclass
class HealthStatus:
    """健康状态模型"""
    status: ServiceStatus
    message: str
    timestamp: datetime
    dependencies: Dict[str, bool] = None
    metrics: Dict[str, Any] = None
    details: Dict[str, Any] = None
    
    @property
    def is_healthy(self) -> bool:
        """判断服务是否健康"""
        return self.status in [ServiceStatus.RUNNING, ServiceStatus.DEGRADED]


@dataclass  
class ServiceMetrics:
    """服务指标模型"""
    service_name: str
    request_count: int = 0
    error_count: int = 0
    avg_response_time: float = 0.0
    memory_usage_mb: float = 0.0
    cpu_usage_percent: float = 0.0
    active_connections: int = 0
    cache_hit_rate: float = 0.0
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()
    
    @property
    def error_rate(self) -> float:
        """错误率计算"""
        if self.request_count == 0:
            return 0.0
        return self.error_count / self.request_count
    
    @property
    def success_rate(self) -> float:
        """成功率计算"""
        return 1.0 - self.error_rate


class IQuantService(ABC):
    """量化服务统一接口
    
    所有Service Layer的服务都必须实现此接口，确保：
    1. 统一的服务生命周期管理
    2. 标准化的健康检查机制
    3. 一致的指标收集和监控
    4. 优雅的服务关闭处理
    """
    
    @property
    @abstractmethod
    def service_name(self) -> str:
        """服务名称"""
        pass
    
    @property
    @abstractmethod
    def version(self) -> str:
        """服务版本"""
        pass
    
    @abstractmethod
    async def initialize(self) -> None:
        """
        服务初始化
        
        包括：
        - 配置加载和验证
        - 数据库连接初始化
        - 缓存系统连接
        - 依赖服务连接检查
        - 事件总线订阅
        """
        pass
    
    @abstractmethod
    async def start(self) -> None:
        """
        启动服务
        
        包括：
        - 启动后台任务
        - 注册到服务发现
        - 开始健康检查
        - 启动监控指标收集
        """
        pass
    
    @abstractmethod
    async def stop(self) -> None:
        """
        停止服务（优雅关闭）
        
        包括：
        - 停止接收新请求
        - 等待现有请求完成
        - 清理资源和连接
        - 从服务发现中注销
        """
        pass
    
    @abstractmethod
    async def health_check(self, level: HealthCheckLevel = HealthCheckLevel.BASIC) -> HealthStatus:
        """
        健康检查
        
        Args:
            level: 检查级别（基础/详细/深度）
            
        Returns:
            HealthStatus: 健康状态信息
        """
        pass
    
    @abstractmethod
    async def get_metrics(self) -> ServiceMetrics:
        """
        获取服务运行指标
        
        Returns:
            ServiceMetrics: 服务性能和状态指标
        """
        pass
    
    @abstractmethod
    async def reset_metrics(self) -> None:
        """重置服务指标计数器"""
        pass


class IMarketDataService(IQuantService):
    """市场数据服务接口"""
    
    @abstractmethod
    async def get_real_time_data(self, symbols: List[str]) -> Dict[str, Any]:
        """获取实时行情数据"""
        pass
    
    @abstractmethod
    async def get_historical_data(self, symbol: str, start_date: str, 
                                end_date: str, frequency: str = "1d") -> List[Dict]:
        """获取历史行情数据"""
        pass
    
    @abstractmethod
    async def subscribe_real_time(self, symbols: List[str], callback) -> str:
        """订阅实时数据推送"""
        pass
    
    @abstractmethod
    async def unsubscribe(self, subscription_id: str) -> bool:
        """取消订阅"""
        pass


class ITradingService(IQuantService):
    """交易服务接口"""
    
    @abstractmethod
    async def place_order(self, order_request: Dict[str, Any]) -> Dict[str, Any]:
        """下单"""
        pass
    
    @abstractmethod
    async def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        pass
    
    @abstractmethod
    async def get_orders(self, account_id: Optional[str] = None) -> List[Dict]:
        """获取订单列表"""
        pass
    
    @abstractmethod
    async def get_positions(self, account_id: Optional[str] = None) -> List[Dict]:
        """获取持仓列表"""
        pass


class IStrategyService(IQuantService):
    """策略服务接口"""
    
    @abstractmethod
    async def register_strategy(self, strategy: Dict[str, Any]) -> str:
        """注册策略"""
        pass
    
    @abstractmethod
    async def execute_strategy(self, strategy_id: str, market_data: List[Dict]) -> List[Dict]:
        """执行策略生成信号"""
        pass
    
    @abstractmethod
    async def optimize_parameters(self, strategy_id: str, config: Dict) -> Dict[str, Any]:
        """优化策略参数"""
        pass


class IRiskService(IQuantService):
    """风险管理服务接口"""
    
    @abstractmethod
    async def pre_trade_check(self, order_request: Dict[str, Any]) -> Dict[str, Any]:
        """事前风险检查"""
        pass
    
    @abstractmethod
    async def calculate_portfolio_risk(self, portfolio_id: str) -> Dict[str, Any]:
        """计算组合风险"""
        pass
    
    @abstractmethod
    async def start_real_time_monitoring(self, portfolio_id: str) -> None:
        """启动实时风险监控"""
        pass


class IPortfolioService(IQuantService):
    """组合管理服务接口"""
    
    @abstractmethod
    async def create_portfolio(self, portfolio_config: Dict[str, Any]) -> str:
        """创建组合"""
        pass
    
    @abstractmethod
    async def rebalance_portfolio(self, portfolio_id: str, target_weights: Dict[str, float]) -> Dict:
        """组合再平衡"""
        pass
    
    @abstractmethod
    async def calculate_performance(self, portfolio_id: str, start_date: str, end_date: str) -> Dict:
        """计算组合绩效"""
        pass


class IBacktestService(IQuantService):
    """回测服务接口"""
    
    @abstractmethod
    async def run_backtest(self, strategy_id: str, config: Dict[str, Any]) -> str:
        """运行回测"""
        pass
    
    @abstractmethod
    async def get_backtest_result(self, backtest_id: str) -> Dict[str, Any]:
        """获取回测结果"""
        pass


class INotificationService(IQuantService):
    """通知服务接口"""
    
    @abstractmethod
    async def send_notification(self, message: Dict[str, Any]) -> bool:
        """发送通知"""
        pass
    
    @abstractmethod
    async def register_notification_channel(self, channel_config: Dict[str, Any]) -> str:
        """注册通知渠道"""
        pass