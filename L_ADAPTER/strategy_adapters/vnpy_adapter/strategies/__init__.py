"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: VeighNa策略模块初始化
Dependencies: vnpy
Status: Production Ready

Description:
    VeighNa策略模块统一导出接口，包含完整的CTA策略、网格策略、
    套利策略等多种量化交易策略实现。

Change History:
- v1.0 (2025-08-29): 初始版本，统一VeighNa策略导出
"""

from L_ADAPTER.strategy_adapters.vnpy_adapter.strategies.cta_strategies.turtle_strategy import TurtleStrategy
from L_ADAPTER.strategy_adapters.vnpy_adapter.strategies.cta_strategies.dual_thrust import DualThrustStrategy
from L_ADAPTER.strategy_adapters.vnpy_adapter.strategies.cta_strategies.rbreaker import RBreakerStrategy
from L_ADAPTER.strategy_adapters.vnpy_adapter.strategies.cta_strategies.ma_crossover import MACrossoverStrategy

from L_ADAPTER.strategy_adapters.vnpy_adapter.strategies.grid_strategies.classic_grid import ClassicGridStrategy
from L_ADAPTER.strategy_adapters.vnpy_adapter.strategies.grid_strategies.adaptive_grid import AdaptiveGridStrategy

from L_ADAPTER.strategy_adapters.vnpy_adapter.strategies.arbitrage_strategies.basis_arbitrage import BasisArbitrageStrategy
from L_ADAPTER.strategy_adapters.vnpy_adapter.strategies.arbitrage_strategies.spread_arbitrage import SpreadArbitrageStrategy

__all__ = [
    # CTA策略
    "TurtleStrategy",
    "DualThrustStrategy", 
    "RBreakerStrategy",
    "MACrossoverStrategy",
    
    # 网格策略
    "ClassicGridStrategy",
    "AdaptiveGridStrategy",
    
    # 套利策略
    "BasisArbitrageStrategy",
    "SpreadArbitrageStrategy"
]