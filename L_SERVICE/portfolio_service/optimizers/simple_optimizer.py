"""
简单资产配置优化器

提供基础的等权重和目标权重资产配置功能
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from decimal import Decimal
from datetime import datetime
import pandas as pd
import numpy as np

from L_SERVICE.portfolio_service.interfaces.portfolio_interfaces import IAssetOptimizer
from L_SERVICE.portfolio_service.models.portfolio_models import AssetAllocation, OptimizationType


class SimpleOptimizer(IAssetOptimizer):
    """简单资产配置优化器
    
    支持的优化类型:
    1. 等权重配置
    2. 目标权重配置
    3. 风险平价配置 (简化版)
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.SimpleOptimizer")
        
        # 配置参数
        self.min_weight = Decimal(str(config.get('min_weight', 0.01)))  # 最小权重1%
        self.max_weight = Decimal(str(config.get('max_weight', 0.30)))  # 最大权重30%
        self.rebalance_threshold = Decimal(str(config.get('rebalance_threshold', 0.05)))  # 5%偏离阈值
        
    async def initialize(self) -> None:
        """初始化优化器"""
        self.logger.info("Simple optimizer initialized")
    
    async def optimize(self, optimization_data: Dict[str, Any]) -> AssetAllocation:
        """执行资产配置优化"""
        try:
            optimization_type = optimization_data.get('optimization_type', OptimizationType.EQUAL_WEIGHT)
            symbols = optimization_data.get('symbols', [])
            current_weights = optimization_data.get('current_weights', {})
            target_weights = optimization_data.get('target_weights', {})
            
            if not symbols:
                raise ValueError("No symbols provided for optimization")
            
            # 根据优化类型计算目标权重
            if optimization_type == OptimizationType.EQUAL_WEIGHT:
                optimal_weights = await self._calculate_equal_weights(symbols)
            elif optimization_type == OptimizationType.TARGET_WEIGHT:
                optimal_weights = await self._validate_target_weights(symbols, target_weights)
            elif optimization_type == OptimizationType.RISK_PARITY:
                optimal_weights = await self._calculate_risk_parity_weights(symbols, optimization_data)
            else:
                raise ValueError(f"Unsupported optimization type: {optimization_type}")
            
            # 创建资产配置结果
            allocation = AssetAllocation(
                portfolio_id=optimization_data.get('portfolio_id'),
                allocation_date=datetime.now().date(),
                optimization_type=optimization_type,
                target_weights=optimal_weights,
                expected_return=await self._estimate_expected_return(optimal_weights, optimization_data),
                expected_risk=await self._estimate_expected_risk(optimal_weights, optimization_data),
                constraints_met=True,
                optimization_metadata={
                    'method': 'simple_optimizer',
                    'min_weight': float(self.min_weight),
                    'max_weight': float(self.max_weight),
                    'symbols_count': len(symbols)
                }
            )
            
            self.logger.info(f"Optimization completed for {len(symbols)} symbols")
            return allocation
            
        except Exception as e:
            self.logger.error(f"Optimization failed: {e}")
            raise
    
    async def _calculate_equal_weights(self, symbols: List[str]) -> Dict[str, Decimal]:
        """计算等权重配置"""
        if not symbols:
            return {}
        
        equal_weight = Decimal('1.0') / len(symbols)
        # 确保权重在约束范围内
        weight = max(self.min_weight, min(equal_weight, self.max_weight))
        
        return {symbol: weight for symbol in symbols}
    
    async def _validate_target_weights(self, symbols: List[str], 
                                     target_weights: Dict[str, float]) -> Dict[str, Decimal]:
        """验证和调整目标权重"""
        if not target_weights:
            return await self._calculate_equal_weights(symbols)
        
        # 转换为Decimal并验证
        validated_weights = {}
        total_weight = Decimal('0')
        
        for symbol in symbols:
            if symbol in target_weights:
                weight = Decimal(str(target_weights[symbol]))
                # 应用约束
                weight = max(self.min_weight, min(weight, self.max_weight))
                validated_weights[symbol] = weight
                total_weight += weight
            else:
                validated_weights[symbol] = self.min_weight
                total_weight += self.min_weight
        
        # 标准化权重使总和为1
        if total_weight > 0:
            for symbol in validated_weights:
                validated_weights[symbol] = validated_weights[symbol] / total_weight
        
        return validated_weights
    
    async def _calculate_risk_parity_weights(self, symbols: List[str], 
                                           optimization_data: Dict[str, Any]) -> Dict[str, Decimal]:
        """计算风险平价权重 (简化版)"""
        try:
            # 获取历史数据
            returns_data = optimization_data.get('returns_data', {})
            
            if not returns_data:
                # 如果没有历史数据，使用等权重
                self.logger.warning("No returns data for risk parity, using equal weights")
                return await self._calculate_equal_weights(symbols)
            
            # 简化的风险平价：基于历史波动率的倒数
            volatilities = {}
            for symbol in symbols:
                if symbol in returns_data:
                    returns = np.array(returns_data[symbol])
                    volatility = np.std(returns) if len(returns) > 1 else 1.0
                    volatilities[symbol] = max(volatility, 0.01)  # 避免除零
                else:
                    volatilities[symbol] = 1.0
            
            # 计算权重：波动率倒数的归一化
            inv_volatilities = {symbol: 1.0 / vol for symbol, vol in volatilities.items()}
            total_inv_vol = sum(inv_volatilities.values())
            
            risk_parity_weights = {}
            for symbol in symbols:
                weight = Decimal(str(inv_volatilities[symbol] / total_inv_vol))
                # 应用约束
                weight = max(self.min_weight, min(weight, self.max_weight))
                risk_parity_weights[symbol] = weight
            
            return risk_parity_weights
            
        except Exception as e:
            self.logger.error(f"Risk parity calculation failed: {e}")
            return await self._calculate_equal_weights(symbols)
    
    async def _estimate_expected_return(self, weights: Dict[str, Decimal], 
                                      optimization_data: Dict[str, Any]) -> Optional[Decimal]:
        """估算预期收益率"""
        try:
            expected_returns = optimization_data.get('expected_returns', {})
            if not expected_returns:
                return None
            
            portfolio_return = Decimal('0')
            for symbol, weight in weights.items():
                if symbol in expected_returns:
                    portfolio_return += weight * Decimal(str(expected_returns[symbol]))
            
            return portfolio_return
            
        except Exception as e:
            self.logger.warning(f"Failed to estimate expected return: {e}")
            return None
    
    async def _estimate_expected_risk(self, weights: Dict[str, Decimal], 
                                    optimization_data: Dict[str, Any]) -> Optional[Decimal]:
        """估算预期风险 (简化为平均权重)"""
        try:
            if not weights:
                return None
            
            # 简化的风险估算：基于权重分散度
            weight_values = list(weights.values())
            avg_weight = sum(weight_values) / len(weight_values)
            
            # 计算权重偏离度作为风险指标
            risk = sum(abs(w - avg_weight) for w in weight_values) / len(weight_values)
            
            return Decimal(str(risk))
            
        except Exception as e:
            self.logger.warning(f"Failed to estimate expected risk: {e}")
            return None
    
    async def should_rebalance(self, current_weights: Dict[str, Decimal],
                             target_weights: Dict[str, Decimal]) -> bool:
        """判断是否需要再平衡"""
        try:
            if not current_weights or not target_weights:
                return True
            
            # 计算权重偏离度
            max_deviation = Decimal('0')
            for symbol in target_weights:
                current_weight = current_weights.get(symbol, Decimal('0'))
                target_weight = target_weights[symbol]
                deviation = abs(current_weight - target_weight)
                max_deviation = max(max_deviation, deviation)
            
            return max_deviation > self.rebalance_threshold
            
        except Exception as e:
            self.logger.error(f"Failed to check rebalance condition: {e}")
            return True


class MeanVarianceOptimizer(SimpleOptimizer):
    """均值方差优化器 (继承自SimpleOptimizer)"""
    
    async def optimize(self, optimization_data: Dict[str, Any]) -> AssetAllocation:
        """执行均值方差优化"""
        # 当前简化为调用父类的优化方法
        # 实际实现需要引入优化库如cvxpy或scipy.optimize
        self.logger.info("Using simplified mean-variance optimization")
        return await super().optimize(optimization_data)