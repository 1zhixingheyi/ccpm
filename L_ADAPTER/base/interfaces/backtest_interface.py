"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 回测引擎适配器统一接口定义
Dependencies: abc、typing、datetime、pydantic
Status: Development

Description:
    定义回测引擎适配器的统一接口标准，
    所有回测适配器(Backtrader/QUANTAXIS等)必须实现此接口。

Change History:
- v1.0 (2025-08-28): 初始版本，定义回测引擎统一接口
"""

from abc import ABC, abstractmethod
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal

from L_ADAPTER.base.models.data_schemas import StandardKlineData
from L_ADAPTER.base.models.response_models import HealthResponse
from L_ADAPTER.base.models.adapter_models import AdapterInfo


class BacktestConfig(BaseModel):
    """回测配置模型"""
    model_config = ConfigDict(validate_assignment=True)
    
    # 回测基础信息
    backtest_name: str = Field(description="回测名称")
    backtest_version: str = Field(description="回测版本")
    strategy_code: str = Field(description="策略代码")
    
    # 回测时间范围
    start_date: date = Field(description="回测开始日期")
    end_date: date = Field(description="回测结束日期")
    
    # 资金配置
    initial_capital: Decimal = Field(gt=0, description="初始资金")
    
    # 交易成本
    commission_rate: Decimal = Field(
        default=Decimal("0.0003"),
        ge=0, le=1,
        description="手续费率"
    )
    slippage_rate: Decimal = Field(
        default=Decimal("0.0001"), 
        ge=0, le=1,
        description="滑点率"
    )
    
    # 仓位管理
    max_position_per_stock: Decimal = Field(
        default=Decimal("0.2"),
        ge=0, le=1,
        description="单股最大仓位"
    )
    max_total_position: Decimal = Field(
        default=Decimal("0.95"),
        ge=0, le=1,
        description="最大总仓位"
    )
    
    # 风险控制
    stop_loss: Optional[Decimal] = Field(None, description="止损比例")
    take_profit: Optional[Decimal] = Field(None, description="止盈比例")
    
    # 回测参数
    parameters: Dict[str, Any] = Field(default_factory=dict, description="回测引擎特定参数")


class TradeRecord(BaseModel):
    """交易记录模型"""
    model_config = ConfigDict(validate_assignment=True)
    
    # 交易基本信息
    trade_id: str = Field(description="交易ID")
    symbol: str = Field(description="交易标的")
    timestamp: datetime = Field(description="交易时间")
    
    # 交易类型和方向
    trade_type: str = Field(description="交易类型: OPEN/CLOSE")
    direction: str = Field(description="交易方向: BUY/SELL")
    
    # 价格和数量
    price: Decimal = Field(gt=0, description="交易价格")
    quantity: int = Field(gt=0, description="交易数量")
    amount: Decimal = Field(description="交易金额")
    
    # 交易成本
    commission: Decimal = Field(ge=0, description="手续费")
    slippage: Decimal = Field(ge=0, description="滑点成本")
    
    # 盈亏信息
    pnl: Optional[Decimal] = Field(None, description="盈亏金额")
    pnl_pct: Optional[Decimal] = Field(None, description="盈亏比例")
    
    # 附加信息
    metadata: Dict[str, Any] = Field(default_factory=dict, description="附加信息")


class PositionRecord(BaseModel):
    """持仓记录模型"""
    model_config = ConfigDict(validate_assignment=True)
    
    # 持仓基本信息
    position_id: str = Field(description="持仓ID")
    symbol: str = Field(description="持仓标的")
    timestamp: datetime = Field(description="记录时间")
    
    # 持仓详情
    quantity: int = Field(description="持仓数量，负数表示空仓")
    avg_cost: Decimal = Field(description="平均成本")
    market_value: Decimal = Field(description="市值")
    
    # 盈亏信息
    unrealized_pnl: Decimal = Field(description="浮动盈亏")
    realized_pnl: Decimal = Field(description="已实现盈亏")
    total_pnl: Decimal = Field(description="总盈亏")
    
    # 持仓比例
    position_pct: Decimal = Field(
        ge=0, le=1,
        description="持仓比例"
    )


class BacktestResult(BaseModel):
    """回测结果模型"""
    model_config = ConfigDict(validate_assignment=True)
    
    # 回测基础信息
    backtest_id: str = Field(description="回测ID")
    backtest_name: str = Field(description="回测名称")
    start_date: date = Field(description="回测开始日期")
    end_date: date = Field(description="回测结束日期")
    duration_days: int = Field(ge=0, description="回测天数")
    
    # 收益统计
    total_return: Decimal = Field(description="总收益率")
    annual_return: Decimal = Field(description="年化收益率")
    volatility: Decimal = Field(description="波动率")
    sharpe_ratio: Decimal = Field(description="夏普比率")
    sortino_ratio: Optional[Decimal] = Field(None, description="索提诺比率")
    max_drawdown: Decimal = Field(description="最大回撤")
    
    # 交易统计
    total_trades: int = Field(ge=0, description="总交易次数")
    win_trades: int = Field(ge=0, description="盈利交易次数")
    lose_trades: int = Field(ge=0, description="亏损交易次数")
    win_rate: Decimal = Field(ge=0, le=1, description="胜率")
    
    # 盈亏统计
    avg_win: Decimal = Field(description="平均盈利")
    avg_loss: Decimal = Field(description="平均亏损")
    profit_loss_ratio: Decimal = Field(description="盈亏比")
    
    # 资金曲线和详细记录
    equity_curve: List[Dict[str, Any]] = Field(description="资金曲线")
    trade_records: List[TradeRecord] = Field(default_factory=list, description="交易记录")
    position_records: List[PositionRecord] = Field(default_factory=list, description="持仓记录")
    
    # 风险指标
    var_95: Optional[Decimal] = Field(None, description="95% VaR值")
    cvar_95: Optional[Decimal] = Field(None, description="95% CVaR值")
    
    # 附加统计
    benchmark_return: Optional[Decimal] = Field(None, description="基准收益率")
    alpha: Optional[Decimal] = Field(None, description="阿尔法")
    beta: Optional[Decimal] = Field(None, description="贝塔")
    
    # 回测元数据
    metadata: Dict[str, Any] = Field(default_factory=dict, description="回测元数据")


class IBacktestAdapter(ABC):
    """回测引擎适配器统一接口
    
    所有回测适配器(Backtrader、QUANTAXIS等)必须实现此接口，
    提供统一的策略回测和性能分析能力。
    """
    
    # ============ 生命周期管理 ============
    
    @abstractmethod
    async def initialize(self, config: Optional[BacktestConfig] = None) -> None:
        """初始化回测引擎适配器
        
        Args:
            config: 回测配置
            
        Raises:
            AdapterError: 初始化失败时抛出
        """
        pass
    
    @abstractmethod
    async def shutdown(self) -> None:
        """关闭回测引擎适配器"""
        pass
    
    @abstractmethod
    async def health_check(self) -> HealthResponse:
        """健康检查
        
        Returns:
            HealthResponse: 回测引擎健康状态
        """
        pass
    
    @abstractmethod
    async def get_adapter_info(self) -> AdapterInfo:
        """获取适配器信息
        
        Returns:
            AdapterInfo: 适配器详细信息
        """
        pass
    
    # ============ 回测管理 ============
    
    @abstractmethod
    async def create_backtest(self, config: BacktestConfig) -> str:
        """创建回测实例
        
        Args:
            config: 回测配置
            
        Returns:
            str: 回测ID
        """
        pass
    
    @abstractmethod
    async def delete_backtest(self, backtest_id: str) -> bool:
        """删除回测实例
        
        Args:
            backtest_id: 回测ID
            
        Returns:
            bool: 是否成功删除
        """
        pass
    
    @abstractmethod
    async def get_backtest_list(self) -> List[Dict[str, Any]]:
        """获取回测实例列表
        
        Returns:
            List[Dict]: 回测实例信息列表
        """
        pass
    
    # ============ 回测执行 ============
    
    @abstractmethod
    async def run_backtest(self, 
                         backtest_id: str,
                         market_data: Dict[str, List[StandardKlineData]],
                         strategy_code: str) -> BacktestResult:
        """执行回测
        
        Args:
            backtest_id: 回测ID
            market_data: 市场数据
            strategy_code: 策略代码
            
        Returns:
            BacktestResult: 回测结果
        """
        pass
    
    @abstractmethod
    async def get_backtest_status(self, backtest_id: str) -> Dict[str, Any]:
        """获取回测状态
        
        Args:
            backtest_id: 回测ID
            
        Returns:
            Dict[str, Any]: 回测状态信息
        """
        pass
    
    async def stop_backtest(self, backtest_id: str) -> bool:
        """停止回测(可选实现)
        
        Args:
            backtest_id: 回测ID
            
        Returns:
            bool: 是否成功停止
        """
        # 默认实现：不支持停止
        from L_ADAPTER.base.exceptions.adapter_exceptions import UnsupportedOperationError
        raise UnsupportedOperationError(f"{self.__class__.__name__} does not support stopping backtests")
    
    # ============ 结果分析 ============
    
    @abstractmethod
    async def get_backtest_result(self, backtest_id: str) -> BacktestResult:
        """获取回测结果
        
        Args:
            backtest_id: 回测ID
            
        Returns:
            BacktestResult: 详细回测结果
        """
        pass
    
    async def analyze_backtest_performance(self, 
                                        backtest_id: str,
                                        benchmark_data: Optional[List[StandardKlineData]] = None) -> Dict[str, Any]:
        """分析回测表现(可选实现)
        
        Args:
            backtest_id: 回测ID
            benchmark_data: 基准数据
            
        Returns:
            Dict[str, Any]: 性能分析结果
        """
        # 默认实现：基础分析
        result = await self.get_backtest_result(backtest_id)
        
        return {
            "backtest_id": backtest_id,
            "basic_stats": {
                "total_return": result.total_return,
                "sharpe_ratio": result.sharpe_ratio,
                "max_drawdown": result.max_drawdown,
                "win_rate": result.win_rate
            },
            "advanced_analysis": False,
            "message": f"{self.__class__.__name__} provides basic analysis only"
        }
    
    # ============ 策略验证 ============
    
    @abstractmethod
    async def validate_strategy_code(self, strategy_code: str) -> Dict[str, Any]:
        """验证策略代码
        
        Args:
            strategy_code: 策略代码
            
        Returns:
            Dict[str, Any]: 验证结果
        """
        pass
    
    async def get_strategy_template(self, template_type: str = "basic") -> str:
        """获取策略模板(可选实现)
        
        Args:
            template_type: 模板类型
            
        Returns:
            str: 策略模板代码
        """
        # 默认实现：基础模板
        return """
# 基础策略模板
class BasicStrategy:
    def __init__(self):
        pass
    
    def on_bar(self, bar):
        # 策略逻辑实现
        pass
        """
    
    # ============ 工具方法 ============
    
    async def get_engine_capabilities(self) -> Dict[str, Any]:
        """获取回测引擎能力
        
        Returns:
            Dict[str, Any]: 引擎能力描述
        """
        return {
            "supports_multi_asset": True,
            "supports_live_trading": False,
            "supports_custom_indicators": True,
            "supports_vectorized_backtest": False,
            "memory_usage": "medium",
            "cpu_intensive": True
        }