"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 策略适配器统一接口定义
Dependencies: abc、typing、datetime、pydantic
Status: Development

Description:
    定义策略适配器的统一接口标准，
    所有策略适配器(CZSC/FinRL/VeighNa/Backtrader等)必须实现此接口。

Change History:
- v1.0 (2025-08-28): 初始版本，定义策略适配器统一接口
"""

from abc import ABC, abstractmethod
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, ConfigDict
from L_ADAPTER.base.models.data_schemas import (
    StandardStockData,
    StandardKlineData, 
    StandardSignal,
    DataRequest
)
from L_ADAPTER.base.models.response_models import SignalResponse, HealthResponse
from L_ADAPTER.base.models.adapter_models import HealthStatus, AdapterInfo


class StrategyConfig(BaseModel):
    """策略配置模型"""
    model_config = ConfigDict(validate_assignment=True)
    
    # 策略基础信息
    strategy_name: str = Field(description="策略名称")
    strategy_version: str = Field(description="策略版本")
    strategy_type: str = Field(description="策略类型")
    
    # 策略参数
    parameters: Dict[str, Any] = Field(default_factory=dict, description="策略参数")
    
    # 回测配置
    backtest_start: Optional[date] = Field(None, description="回测开始日期")
    backtest_end: Optional[date] = Field(None, description="回测结束日期")
    initial_capital: Optional[float] = Field(None, description="初始资金", gt=0)
    
    # 风控配置
    max_position: Optional[float] = Field(None, description="最大仓位", ge=0, le=1)
    stop_loss: Optional[float] = Field(None, description="止损比例", ge=0, le=1)
    take_profit: Optional[float] = Field(None, description="止盈比例", ge=0)


class BacktestResult(BaseModel):
    """回测结果模型"""
    model_config = ConfigDict(validate_assignment=True)
    
    # 基础统计
    total_return: float = Field(description="总收益率")
    annual_return: float = Field(description="年化收益率") 
    volatility: float = Field(description="收益率波动率")
    sharpe_ratio: float = Field(description="夏普比率")
    max_drawdown: float = Field(description="最大回撤")
    
    # 交易统计
    total_trades: int = Field(description="总交易次数", ge=0)
    win_trades: int = Field(description="盈利交易次数", ge=0)
    lose_trades: int = Field(description="亏损交易次数", ge=0)
    win_rate: float = Field(description="胜率", ge=0, le=1)
    
    # 资金曲线
    equity_curve: List[Dict[str, Any]] = Field(description="资金曲线")
    
    # 详细记录
    trade_records: List[Dict[str, Any]] = Field(default_factory=list, description="交易记录")
    position_records: List[Dict[str, Any]] = Field(default_factory=list, description="持仓记录")


class IStrategyAdapter(ABC):
    """策略适配器统一接口
    
    所有策略适配器(CZSC、FinRL、VeighNa、Backtrader等)必须实现此接口，
    提供统一的策略分析和信号生成能力。
    """
    
    # ============ 生命周期管理 ============
    
    @abstractmethod
    async def initialize(self, config: StrategyConfig) -> None:
        """初始化策略适配器
        
        Args:
            config: 策略配置
            
        Raises:
            AdapterError: 初始化失败时抛出
        """
        pass
    
    @abstractmethod
    async def shutdown(self) -> None:
        """关闭策略适配器"""
        pass
    
    @abstractmethod
    async def health_check(self) -> HealthResponse:
        """健康检查
        
        Returns:
            HealthResponse: 策略引擎健康状态
        """
        pass
    
    @abstractmethod
    async def get_adapter_info(self) -> AdapterInfo:
        """获取适配器信息
        
        Returns:
            AdapterInfo: 适配器详细信息
        """
        pass
    
    # ============ 策略管理 ============
    
    @abstractmethod
    async def load_strategy(self, strategy_config: StrategyConfig) -> str:
        """加载策略
        
        Args:
            strategy_config: 策略配置
            
        Returns:
            str: 策略ID
        """
        pass
    
    @abstractmethod
    async def unload_strategy(self, strategy_id: str) -> bool:
        """卸载策略
        
        Args:
            strategy_id: 策略ID
            
        Returns:
            bool: 是否成功卸载
        """
        pass
    
    @abstractmethod
    async def get_loaded_strategies(self) -> List[Dict[str, Any]]:
        """获取已加载的策略列表
        
        Returns:
            List[Dict]: 策略信息列表
        """
        pass
    
    # ============ 信号生成 ============
    
    @abstractmethod
    async def generate_signals(self, 
                             strategy_id: str,
                             market_data: List[StandardKlineData]) -> SignalResponse:
        """生成交易信号
        
        Args:
            strategy_id: 策略ID
            market_data: 市场数据
            
        Returns:
            SignalResponse: 信号生成响应
        """
        pass
    
    @abstractmethod
    async def get_realtime_signals(self, 
                                 strategy_id: str,
                                 symbols: List[str]) -> SignalResponse:
        """获取实时信号
        
        Args:
            strategy_id: 策略ID
            symbols: 股票代码列表
            
        Returns:
            SignalResponse: 实时信号响应
        """
        pass
    
    async def batch_generate_signals(self, 
                                   strategy_configs: List[StrategyConfig],
                                   market_data: Dict[str, List[StandardKlineData]]) -> List[SignalResponse]:
        """批量生成信号
        
        Args:
            strategy_configs: 策略配置列表
            market_data: 市场数据字典 {symbol: kline_data}
            
        Returns:
            List[SignalResponse]: 批量信号响应
        """
        # 默认实现：并发处理
        import asyncio
        
        tasks = []
        for config in strategy_configs:
            strategy_id = await self.load_strategy(config)
            for symbol, kline_data in market_data.items():
                task = self.generate_signals(strategy_id, kline_data)
                tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        return [r for r in results if not isinstance(r, Exception)]
    
    # ============ 回测功能 ============
    
    @abstractmethod
    async def run_backtest(self, 
                         strategy_config: StrategyConfig,
                         market_data: Dict[str, List[StandardKlineData]]) -> BacktestResult:
        """运行策略回测
        
        Args:
            strategy_config: 策略配置
            market_data: 回测市场数据
            
        Returns:
            BacktestResult: 回测结果
        """
        pass
    
    async def optimize_strategy(self, 
                              strategy_config: StrategyConfig,
                              market_data: Dict[str, List[StandardKlineData]],
                              param_ranges: Dict[str, List[Any]]) -> List[BacktestResult]:
        """策略参数优化(可选实现)
        
        Args:
            strategy_config: 基础策略配置
            market_data: 市场数据
            param_ranges: 参数范围 {'param_name': [value1, value2, ...]}
            
        Returns:
            List[BacktestResult]: 优化结果列表
        """
        # 默认实现：不支持
        from L_ADAPTER.base.exceptions.adapter_exceptions import UnsupportedOperationError
        raise UnsupportedOperationError(f"{self.__class__.__name__} does not support strategy optimization")
    
    # ============ 策略分析 ============
    
    async def analyze_strategy_performance(self, 
                                        strategy_id: str,
                                        start_date: date,
                                        end_date: date) -> Dict[str, Any]:
        """分析策略表现(可选实现)
        
        Args:
            strategy_id: 策略ID
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            Dict[str, Any]: 策略表现分析结果
        """
        # 默认实现：基础统计
        return {
            "strategy_id": strategy_id,
            "analysis_period": f"{start_date} to {end_date}",
            "supported": False,
            "message": f"{self.__class__.__name__} does not support performance analysis"
        }
    
    # ============ 工具方法 ============
    
    @abstractmethod
    async def validate_strategy_config(self, config: StrategyConfig) -> bool:
        """验证策略配置
        
        Args:
            config: 策略配置
            
        Returns:
            bool: 配置是否有效
        """
        pass
    
    async def get_strategy_requirements(self) -> Dict[str, Any]:
        """获取策略引擎要求
        
        Returns:
            Dict[str, Any]: 数据要求、依赖库等信息
        """
        return {
            "min_data_points": getattr(self, 'min_data_points', 20),
            "required_indicators": getattr(self, 'required_indicators', []),
            "supported_periods": getattr(self, 'supported_periods', ['1d']),
            "memory_usage": "unknown",
            "cpu_intensive": False
        }