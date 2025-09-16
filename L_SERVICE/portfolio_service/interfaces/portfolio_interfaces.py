"""
Portfolio Service Interface Definitions

Version: 1.0.0
Last Update: 2025-08-28
Author: Portfolio Service Team
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Tuple
from decimal import Decimal
from datetime import datetime
import asyncio

from L_SERVICE.portfolio_service.models.portfolio_models import (
    Portfolio, Position, AssetAllocation, 
    PortfolioPerformance, Trade, Rebalancing,
    Attribution, CashFlow, PortfolioSnapshot,
    PortfolioOptimization, PortfolioType,
    AssetClass, RebalancingTrigger,
    OptimizationType, AttributionType
)
from L_SERVICE.base.interfaces.service_interface import IQuantService


class IPortfolioService(IQuantService):
    """组合管理服务接口"""
    
    @abstractmethod
    async def create_portfolio(self, portfolio_data: Dict[str, Any]) -> Portfolio:
        """创建新组合"""
        pass
    
    @abstractmethod
    async def get_portfolio(self, portfolio_id: str) -> Optional[Portfolio]:
        """获取组合信息"""
        pass
    
    @abstractmethod
    async def update_portfolio(self, portfolio_id: str, updates: Dict[str, Any]) -> Portfolio:
        """更新组合配置"""
        pass
    
    @abstractmethod
    async def delete_portfolio(self, portfolio_id: str) -> bool:
        """删除组合"""
        pass
    
    @abstractmethod
    async def get_positions(self, portfolio_id: str) -> List[Position]:
        """获取组合持仓"""
        pass
    
    @abstractmethod
    async def update_position(self, portfolio_id: str, position: Position) -> Position:
        """更新持仓"""
        pass
    
    @abstractmethod
    async def calculate_portfolio_value(self, portfolio_id: str) -> Decimal:
        """计算组合总价值"""
        pass
    
    @abstractmethod
    async def rebalance_portfolio(self, portfolio_id: str, 
                                target_allocation: Dict[str, Decimal]) -> Rebalancing:
        """组合再平衡"""
        pass
    
    @abstractmethod
    async def get_portfolio_performance(self, portfolio_id: str,
                                      start_date: datetime,
                                      end_date: datetime) -> PortfolioPerformance:
        """获取组合绩效"""
        pass


class IAssetOptimizer(ABC):
    """资产配置优化器接口"""
    
    @abstractmethod
    async def optimize_allocation(self, 
                                expected_returns: Dict[str, Decimal],
                                covariance_matrix: Dict[str, Dict[str, Decimal]],
                                constraints: Dict[str, Any],
                                optimization_type: OptimizationType) -> AssetAllocation:
        """优化资产配置"""
        pass
    
    @abstractmethod
    async def calculate_efficient_frontier(self,
                                         assets: List[str],
                                         expected_returns: Dict[str, Decimal],
                                         covariance_matrix: Dict[str, Dict[str, Decimal]],
                                         num_points: int = 100) -> List[Dict[str, Any]]:
        """计算有效前沿"""
        pass
    
    @abstractmethod
    async def optimize_risk_parity(self,
                                 assets: List[str], 
                                 covariance_matrix: Dict[str, Dict[str, Decimal]],
                                 constraints: Optional[Dict[str, Any]] = None) -> AssetAllocation:
        """风险平价优化"""
        pass
    
    @abstractmethod
    async def black_litterman_optimization(self,
                                         market_caps: Dict[str, Decimal],
                                         views: Dict[str, Decimal],
                                         view_confidence: Dict[str, Decimal],
                                         covariance_matrix: Dict[str, Dict[str, Decimal]],
                                         risk_aversion: Decimal) -> AssetAllocation:
        """Black-Litterman模型优化"""
        pass


class IPerformanceAnalyzer(ABC):
    """绩效分析器接口"""
    
    @abstractmethod
    async def calculate_performance_metrics(self,
                                          portfolio_id: str,
                                          returns: List[Decimal],
                                          benchmark_returns: Optional[List[Decimal]] = None,
                                          risk_free_rate: Optional[Decimal] = None) -> PortfolioPerformance:
        """计算绩效指标"""
        pass
    
    @abstractmethod
    async def calculate_sharpe_ratio(self,
                                   returns: List[Decimal],
                                   risk_free_rate: Decimal) -> Decimal:
        """计算夏普比率"""
        pass
    
    @abstractmethod
    async def calculate_max_drawdown(self, values: List[Decimal]) -> Tuple[Decimal, datetime, datetime]:
        """计算最大回撤"""
        pass
    
    @abstractmethod
    async def calculate_value_at_risk(self,
                                    returns: List[Decimal],
                                    confidence: Decimal = Decimal('0.95')) -> Decimal:
        """计算VaR"""
        pass
    
    @abstractmethod
    async def calculate_beta(self,
                           portfolio_returns: List[Decimal],
                           benchmark_returns: List[Decimal]) -> Decimal:
        """计算贝塔系数"""
        pass


class IRiskAttributor(ABC):
    """风险归因分析接口"""
    
    @abstractmethod
    async def analyze_performance_attribution(self,
                                            portfolio_id: str,
                                            benchmark_id: str,
                                            start_date: datetime,
                                            end_date: datetime,
                                            attribution_type: AttributionType) -> Attribution:
        """绩效归因分析"""
        pass
    
    @abstractmethod
    async def sector_attribution(self,
                                portfolio_positions: List[Position],
                                benchmark_weights: Dict[str, Decimal]) -> Dict[str, Dict[str, Decimal]]:
        """行业归因分析"""
        pass
    
    @abstractmethod
    async def style_attribution(self,
                               portfolio_positions: List[Position],
                               style_factors: Dict[str, Dict[str, Decimal]]) -> Dict[str, Decimal]:
        """风格归因分析"""
        pass
    
    @abstractmethod
    async def currency_attribution(self,
                                 portfolio_positions: List[Position]) -> Dict[str, Decimal]:
        """货币归因分析"""
        pass


class IRebalancer(ABC):
    """组合再平衡器接口"""
    
    @abstractmethod
    async def should_rebalance(self,
                             portfolio: Portfolio,
                             current_allocation: Dict[str, Decimal],
                             target_allocation: Dict[str, Decimal],
                             trigger: RebalancingTrigger) -> bool:
        """判断是否需要再平衡"""
        pass
    
    @abstractmethod
    async def calculate_rebalancing_trades(self,
                                         portfolio_id: str,
                                         current_positions: List[Position],
                                         target_allocation: Dict[str, Decimal]) -> List[Trade]:
        """计算再平衡交易"""
        pass
    
    @abstractmethod
    async def execute_rebalancing(self,
                                portfolio_id: str,
                                trades: List[Trade],
                                execution_settings: Dict[str, Any]) -> Rebalancing:
        """执行再平衡"""
        pass
    
    @abstractmethod
    async def optimize_rebalancing_timing(self,
                                        portfolio_id: str,
                                        market_conditions: Dict[str, Any]) -> datetime:
        """优化再平衡时机"""
        pass


class IPositionManager(ABC):
    """持仓管理器接口"""
    
    @abstractmethod
    async def add_position(self,
                         portfolio_id: str,
                         symbol: str,
                         quantity: Decimal,
                         avg_price: Decimal,
                         position_type: str = "long") -> Position:
        """添加持仓"""
        pass
    
    @abstractmethod
    async def update_position(self,
                            portfolio_id: str,
                            symbol: str,
                            quantity_change: Decimal,
                            price: Decimal,
                            transaction_type: str) -> Position:
        """更新持仓"""
        pass
    
    @abstractmethod
    async def close_position(self,
                           portfolio_id: str,
                           symbol: str,
                           close_price: Decimal,
                           close_reason: str) -> Position:
        """平仓"""
        pass
    
    @abstractmethod
    async def calculate_position_pnl(self,
                                   position: Position,
                                   current_price: Decimal) -> Dict[str, Decimal]:
        """计算持仓盈亏"""
        pass
    
    @abstractmethod
    async def get_position_risk_metrics(self,
                                      position: Position,
                                      market_data: Dict[str, Any]) -> Dict[str, Any]:
        """获取持仓风险指标"""
        pass