"""
策略服务接口定义

定义策略服务的扩展接口，在IStrategyService基础上提供：
1. 策略引擎接口
2. 信号处理接口  
3. 策略优化接口
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from datetime import datetime

from L_SERVICE.strategy_service.models.strategy_models import (
    Strategy, StrategyParameter, TradingSignal, 
    StrategyExecutionResult, StrategyPerformance
)


class IStrategyEngine(ABC):
    """策略引擎接口"""
    
    @abstractmethod
    async def initialize(self, strategy: Strategy) -> None:
        """初始化策略引擎"""
        pass
    
    @abstractmethod
    async def generate_signals(self, market_data: Dict[str, Any]) -> List[TradingSignal]:
        """生成交易信号"""
        pass
    
    @abstractmethod
    async def validate_parameters(self, parameters: Dict[str, Any]) -> bool:
        """验证策略参数"""
        pass
    
    @abstractmethod
    async def get_required_data(self) -> Dict[str, Any]:
        """获取所需数据配置"""
        pass


class ISignalProcessor(ABC):
    """信号处理器接口"""
    
    @abstractmethod
    async def process_signal(self, signal: TradingSignal) -> TradingSignal:
        """处理交易信号"""
        pass
    
    @abstractmethod
    async def validate_signal(self, signal: TradingSignal) -> bool:
        """验证信号有效性"""
        pass


class IStrategyOptimizer(ABC):
    """策略优化器接口"""
    
    @abstractmethod
    async def optimize_parameters(self, strategy: Strategy,
                                objective_function: str,
                                constraints: Dict[str, Any]) -> Dict[str, Any]:
        """优化策略参数"""
        pass
    
    @abstractmethod
    async def backtest_optimization(self, strategy: Strategy,
                                  parameter_sets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """回测优化结果"""
        pass


class IStrategyRepository(ABC):
    """策略存储库接口"""
    
    @abstractmethod
    async def save_strategy(self, strategy: Strategy) -> str:
        """保存策略"""
        pass
    
    @abstractmethod
    async def load_strategy(self, strategy_id: str) -> Optional[Strategy]:
        """加载策略"""
        pass
    
    @abstractmethod
    async def delete_strategy(self, strategy_id: str) -> bool:
        """删除策略"""
        pass
    
    @abstractmethod
    async def list_strategies(self, filters: Optional[Dict[str, Any]] = None) -> List[Strategy]:
        """列出策略"""
        pass


class IStrategyMetrics(ABC):
    """策略指标接口"""
    
    @abstractmethod
    async def record_execution(self, result: StrategyExecutionResult) -> None:
        """记录执行结果"""
        pass
    
    @abstractmethod
    async def get_performance_summary(self, strategy_id: str) -> Dict[str, Any]:
        """获取性能摘要"""
        pass
    
    @abstractmethod
    async def get_real_time_metrics(self, strategy_id: str) -> Dict[str, Any]:
        """获取实时指标"""
        pass