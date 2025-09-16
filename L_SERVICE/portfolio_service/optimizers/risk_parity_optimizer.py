"""
Risk Parity Optimizer Implementation

Version: 1.0.0
Last Update: 2025-08-28
Author: Portfolio Service Team
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any
from decimal import Decimal
import asyncio
import logging
from datetime import datetime
from scipy.optimize import minimize

from L_SERVICE.portfolio_service.interfaces.portfolio_interfaces import IAssetOptimizer
from L_SERVICE.portfolio_service.models.portfolio_models import AssetAllocation, OptimizationType
from L_SERVICE.base.decorators.service_decorators import (
    track_performance, handle_service_errors,
    with_caching, validate_inputs, with_rate_limiting
)


class RiskParityOptimizer(IAssetOptimizer):
    """风险平价优化器 - 等风险贡献配置"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._optimization_cache = {}
        
        # 优化参数配置
        self.optimization_config = {
            'method': 'SLSQP',
            'maxiter': 1000,
            'ftol': 1e-9,
            'eps': 1e-8,
            'options': {'disp': False}
        }
    
    @track_performance
    @handle_service_errors
    @with_caching(ttl_seconds=300)
    @validate_inputs
    @with_rate_limiting(max_calls=50, window_seconds=60)
    async def optimize_allocation(self,
                                expected_returns: Dict[str, Decimal],
                                covariance_matrix: Dict[str, Dict[str, Decimal]],
                                constraints: Dict[str, Any],
                                optimization_type: OptimizationType) -> AssetAllocation:
        """风险平价资产配置优化"""
        
        try:
            assets = list(expected_returns.keys())
            n_assets = len(assets)
            
            # 转换协方差矩阵为numpy数组
            cov_matrix = np.array([[float(covariance_matrix[assets[i]][assets[j]]) 
                                  for j in range(n_assets)] for i in range(n_assets)])
            
            # 风险平价优化
            if optimization_type == OptimizationType.RISK_PARITY:
                optimal_weights = await self._solve_risk_parity(cov_matrix, constraints)
            elif optimization_type == OptimizationType.EQUAL_RISK_CONTRIB:
                optimal_weights = await self._solve_equal_risk_contribution(cov_matrix, constraints)
            elif optimization_type == OptimizationType.RISK_BUDGET:
                risk_budgets = constraints.get('risk_budgets', {asset: 1.0/n_assets for asset in assets})
                optimal_weights = await self._solve_risk_budgeting(cov_matrix, risk_budgets, assets)
            else:
                # 默认标准风险平价
                optimal_weights = await self._solve_risk_parity(cov_matrix, constraints)
            
            # 构建结果
            allocation_dict = {assets[i]: Decimal(str(optimal_weights[i])) 
                             for i in range(n_assets)}
            
            # 计算组合风险指标
            portfolio_variance = np.dot(optimal_weights, np.dot(cov_matrix, optimal_weights))
            portfolio_risk = np.sqrt(portfolio_variance)
            
            # 计算风险贡献
            marginal_contributions = np.dot(cov_matrix, optimal_weights)
            risk_contributions = optimal_weights * marginal_contributions / portfolio_variance
            
            allocation = AssetAllocation(
                portfolio_id=f"rp_opt_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                asset_weights=allocation_dict,
                total_weight=Decimal('1.0'),
                optimization_method=f"risk_parity_{optimization_type.value}",
                expected_return=Decimal('0'),  # 风险平价不优化收益
                expected_risk=Decimal(str(portfolio_risk)),
                optimization_date=datetime.now(),
                rebalance_frequency="monthly",
                constraints=constraints,
                optimization_metadata={
                    'optimization_type': optimization_type.value,
                    'portfolio_volatility': portfolio_risk,
                    'risk_contributions': {assets[i]: float(risk_contributions[i]) 
                                         for i in range(n_assets)},
                    'risk_contribution_std': float(np.std(risk_contributions)),
                    'max_risk_contribution': float(np.max(risk_contributions)),
                    'min_risk_contribution': float(np.min(risk_contributions)),
                    'concentration_index': float(np.sum(risk_contributions ** 2))
                }
            )
            
            self.logger.info(f"风险平价优化完成 - 类型: {optimization_type.value}, "
                           f"风险均衡度: {np.std(risk_contributions):.6f}")
            
            return allocation
            
        except Exception as e:
            self.logger.error(f"风险平价优化失败: {str(e)}")
            raise
    
    async def _solve_risk_parity(self,
                               cov_matrix: np.ndarray,
                               constraints: Dict[str, Any]) -> np.ndarray:
        """求解标准风险平价"""
        
        n_assets = cov_matrix.shape[0]
        
        # 目标函数：最小化风险贡献的方差
        def objective(weights):
            weights = np.abs(weights)  # 确保权重非负
            weights = weights / np.sum(weights)  # 归一化
            
            portfolio_var = np.dot(weights, np.dot(cov_matrix, weights))
            if portfolio_var <= 0:
                return 1e6
            
            marginal_contrib = np.dot(cov_matrix, weights)
            risk_contrib = weights * marginal_contrib / portfolio_var
            
            # 风险贡献应该相等，最小化方差
            target_contrib = 1.0 / n_assets
            return np.sum((risk_contrib - target_contrib) ** 2)
        
        # 约束条件
        constraints_list = [{'type': 'eq', 'fun': lambda w: np.sum(np.abs(w)) - 1.0}]
        
        # 权重边界
        bounds = [(0.001, 1.0) for _ in range(n_assets)]
        
        # 添加额外约束
        if 'max_weight' in constraints:
            max_weight = float(constraints['max_weight'])
            bounds = [(0.001, max_weight) for _ in range(n_assets)]
        
        if 'min_weight' in constraints:
            min_weight = float(constraints['min_weight'])
            bounds = [(max(0.001, min_weight), bounds[i][1]) for i in range(n_assets)]
        
        # 初始猜测（等权重）
        x0 = np.ones(n_assets) / n_assets
        
        # 求解优化问题
        result = minimize(
            objective,
            x0,
            method=self.optimization_config['method'],
            bounds=bounds,
            constraints=constraints_list,
            options={'maxiter': self.optimization_config['maxiter']}
        )
        
        if result.success:
            optimal_weights = np.abs(result.x)
            optimal_weights = optimal_weights / np.sum(optimal_weights)
            return optimal_weights
        else:
            raise ValueError(f"风险平价优化失败: {result.message}")
    
    async def _solve_equal_risk_contribution(self,
                                           cov_matrix: np.ndarray,
                                           constraints: Dict[str, Any]) -> np.ndarray:
        """求解等风险贡献"""
        
        n_assets = cov_matrix.shape[0]
        
        def objective(weights):
            weights = np.abs(weights)
            weights = weights / np.sum(weights)
            
            portfolio_var = np.dot(weights, np.dot(cov_matrix, weights))
            if portfolio_var <= 0:
                return 1e6
            
            marginal_contrib = np.dot(cov_matrix, weights)
            risk_contrib = weights * marginal_contrib / portfolio_var
            
            # 等风险贡献：每个资产贡献1/n的风险
            equal_contrib = 1.0 / n_assets
            return np.sum((risk_contrib - equal_contrib) ** 2) * 1000
        
        # 约束和边界
        constraints_list = [{'type': 'eq', 'fun': lambda w: np.sum(np.abs(w)) - 1.0}]
        bounds = [(0.001, 0.5) for _ in range(n_assets)]  # 最大50%权重
        
        x0 = np.ones(n_assets) / n_assets
        
        result = minimize(objective, x0, method='SLSQP', bounds=bounds, constraints=constraints_list)
        
        if result.success:
            optimal_weights = np.abs(result.x)
            return optimal_weights / np.sum(optimal_weights)
        else:
            raise ValueError(f"等风险贡献优化失败: {result.message}")
    
    async def _solve_risk_budgeting(self,
                                  cov_matrix: np.ndarray,
                                  risk_budgets: Dict[str, float],
                                  assets: List[str]) -> np.ndarray:
        """求解风险预算优化"""
        
        n_assets = cov_matrix.shape[0]
        
        # 目标风险预算
        target_budgets = np.array([risk_budgets.get(assets[i], 1.0/n_assets) 
                                 for i in range(n_assets)])
        target_budgets = target_budgets / np.sum(target_budgets)  # 归一化
        
        def objective(weights):
            weights = np.abs(weights)
            weights = weights / np.sum(weights)
            
            portfolio_var = np.dot(weights, np.dot(cov_matrix, weights))
            if portfolio_var <= 0:
                return 1e6
            
            marginal_contrib = np.dot(cov_matrix, weights)
            risk_contrib = weights * marginal_contrib / portfolio_var
            
            # 最小化与目标风险预算的偏离
            return np.sum((risk_contrib - target_budgets) ** 2)
        
        constraints_list = [{'type': 'eq', 'fun': lambda w: np.sum(np.abs(w)) - 1.0}]
        bounds = [(0.001, 1.0) for _ in range(n_assets)]
        
        x0 = target_budgets + np.random.normal(0, 0.01, n_assets)
        x0 = np.abs(x0) / np.sum(np.abs(x0))
        
        result = minimize(objective, x0, method='SLSQP', bounds=bounds, constraints=constraints_list)
        
        if result.success:
            optimal_weights = np.abs(result.x)
            return optimal_weights / np.sum(optimal_weights)
        else:
            raise ValueError(f"风险预算优化失败: {result.message}")
    
    async def calculate_efficient_frontier(self,
                                         assets: List[str],
                                         expected_returns: Dict[str, Decimal],
                                         covariance_matrix: Dict[str, Dict[str, Decimal]],
                                         num_points: int = 100) -> List[Dict[str, Any]]:
        """计算风险平价约束下的有效前沿"""
        
        try:
            # 风险平价约束下的有效前沿与传统有效前沿不同
            # 这里计算在不同风险预算下的组合表现
            
            n_assets = len(assets)
            cov_matrix = np.array([[float(covariance_matrix[assets[i]][assets[j]]) 
                                  for j in range(n_assets)] for i in range(n_assets)])
            returns_array = np.array([float(expected_returns[asset]) for asset in assets])
            
            frontier_points = []
            
            # 生成不同的风险预算配置
            for i in range(num_points):
                # 随机生成风险预算（但保持合理性）
                random_budgets = np.random.dirichlet(np.ones(n_assets) * 2)
                risk_budgets = {assets[j]: float(random_budgets[j]) for j in range(n_assets)}
                
                try:
                    # 使用风险预算优化
                    optimal_weights = await self._solve_risk_budgeting(cov_matrix, risk_budgets, assets)
                    
                    # 计算组合指标
                    portfolio_return = np.dot(returns_array, optimal_weights)
                    portfolio_risk = np.sqrt(np.dot(optimal_weights, np.dot(cov_matrix, optimal_weights)))
                    
                    # 计算风险贡献分布
                    portfolio_var = np.dot(optimal_weights, np.dot(cov_matrix, optimal_weights))
                    marginal_contrib = np.dot(cov_matrix, optimal_weights)
                    risk_contrib = optimal_weights * marginal_contrib / portfolio_var
                    
                    frontier_points.append({
                        'return': float(portfolio_return),
                        'risk': float(portfolio_risk),
                        'sharpe': (portfolio_return - 0.03) / portfolio_risk if portfolio_risk > 0 else 0,
                        'weights': {assets[j]: float(optimal_weights[j]) for j in range(n_assets)},
                        'risk_contributions': {assets[j]: float(risk_contrib[j]) for j in range(n_assets)},
                        'risk_budget_target': risk_budgets,
                        'risk_contribution_std': float(np.std(risk_contrib))
                    })
                    
                except:
                    continue  # 跳过失败的配置
            
            # 按风险排序
            frontier_points.sort(key=lambda x: x['risk'])
            
            self.logger.info(f"风险平价有效前沿计算完成 - 有效点数: {len(frontier_points)}")
            
            return frontier_points
            
        except Exception as e:
            self.logger.error(f"风险平价有效前沿计算失败: {str(e)}")
            return []
    
    async def optimize_risk_parity(self,
                                 assets: List[str],
                                 covariance_matrix: Dict[str, Dict[str, Decimal]],
                                 constraints: Optional[Dict[str, Any]] = None) -> AssetAllocation:
        """标准风险平价优化"""
        
        try:
            n_assets = len(assets)
            cov_matrix = np.array([[float(covariance_matrix[assets[i]][assets[j]]) 
                                  for j in range(n_assets)] for i in range(n_assets)])
            
            constraints = constraints or {}
            optimal_weights = await self._solve_risk_parity(cov_matrix, constraints)
            
            # 计算风险指标
            portfolio_variance = np.dot(optimal_weights, np.dot(cov_matrix, optimal_weights))
            portfolio_risk = np.sqrt(portfolio_variance)
            
            # 计算风险贡献
            marginal_contributions = np.dot(cov_matrix, optimal_weights)
            risk_contributions = optimal_weights * marginal_contributions / portfolio_variance
            
            allocation_dict = {assets[i]: Decimal(str(optimal_weights[i])) 
                             for i in range(n_assets)}
            
            allocation = AssetAllocation(
                portfolio_id=f"rp_std_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                asset_weights=allocation_dict,
                total_weight=Decimal('1.0'),
                optimization_method="standard_risk_parity",
                expected_return=Decimal('0'),
                expected_risk=Decimal(str(portfolio_risk)),
                optimization_date=datetime.now(),
                rebalance_frequency="monthly",
                constraints=constraints,
                optimization_metadata={
                    'risk_contributions': {assets[i]: float(risk_contributions[i]) 
                                         for i in range(n_assets)},
                    'risk_contribution_equality': float(np.std(risk_contributions)),
                    'effective_number_assets': float(1 / np.sum(optimal_weights ** 2)),
                    'diversification_ratio': await self._calculate_diversification_ratio(optimal_weights, cov_matrix)
                }
            )
            
            return allocation
            
        except Exception as e:
            self.logger.error(f"标准风险平价优化失败: {str(e)}")
            raise
    
    async def black_litterman_optimization(self,
                                         market_caps: Dict[str, Decimal],
                                         views: Dict[str, Decimal],
                                         view_confidence: Dict[str, Decimal],
                                         covariance_matrix: Dict[str, Dict[str, Decimal]],
                                         risk_aversion: Decimal) -> AssetAllocation:
        """风险平价约束的Black-Litterman优化"""
        
        try:
            # 此实现结合风险平价约束和Black-Litterman观点
            assets = list(market_caps.keys())
            n_assets = len(assets)
            
            # 基础数据准备
            total_market_cap = sum(market_caps.values())
            market_weights = np.array([float(market_caps[asset] / total_market_cap) 
                                     for asset in assets])
            
            cov_matrix = np.array([[float(covariance_matrix[assets[i]][assets[j]]) 
                                  for j in range(n_assets)] for i in range(n_assets)])
            
            # Black-Litterman更新
            tau = 0.025
            implied_returns = float(risk_aversion) * np.dot(cov_matrix, market_weights)
            
            # 处理观点
            if views:
                n_views = len(views)
                P = np.zeros((n_views, n_assets))
                Q = np.zeros(n_views)
                omega = np.zeros((n_views, n_views))
                
                view_idx = 0
                for asset, view_return in views.items():
                    if asset in assets:
                        asset_idx = assets.index(asset)
                        P[view_idx, asset_idx] = 1.0
                        Q[view_idx] = float(view_return)
                        
                        confidence = float(view_confidence.get(asset, Decimal('0.5')))
                        omega[view_idx, view_idx] = tau * cov_matrix[asset_idx, asset_idx] / confidence
                        view_idx += 1
                
                # BL公式
                M1 = np.linalg.inv(tau * cov_matrix)
                M2 = np.dot(P.T, np.dot(np.linalg.inv(omega), P))
                M3 = np.dot(np.linalg.inv(tau * cov_matrix), implied_returns)
                M4 = np.dot(P.T, np.dot(np.linalg.inv(omega), Q))
                
                bl_returns = np.dot(np.linalg.inv(M1 + M2), M3 + M4)
                bl_cov = np.linalg.inv(M1 + M2)
            else:
                bl_returns = implied_returns
                bl_cov = tau * cov_matrix
            
            # 结合风险平价约束的优化
            def bl_rp_objective(weights):
                weights = np.abs(weights)
                weights = weights / np.sum(weights)
                
                # BL效用
                utility = np.dot(bl_returns, weights) - 0.5 * float(risk_aversion) * np.dot(weights, np.dot(bl_cov, weights))
                
                # 风险平价惩罚
                portfolio_var = np.dot(weights, np.dot(cov_matrix, weights))
                if portfolio_var > 0:
                    marginal_contrib = np.dot(cov_matrix, weights)
                    risk_contrib = weights * marginal_contrib / portfolio_var
                    rp_penalty = np.sum((risk_contrib - 1.0/n_assets) ** 2) * 0.1
                else:
                    rp_penalty = 1e6
                
                return -(utility - rp_penalty)  # 最大化修正效用
            
            constraints_list = [{'type': 'eq', 'fun': lambda w: np.sum(np.abs(w)) - 1.0}]
            bounds = [(0.001, 0.4) for _ in range(n_assets)]  # 最大40%限制
            
            x0 = np.ones(n_assets) / n_assets
            
            result = minimize(bl_rp_objective, x0, method='SLSQP', bounds=bounds, constraints=constraints_list)
            
            if result.success:
                optimal_weights = np.abs(result.x)
                optimal_weights = optimal_weights / np.sum(optimal_weights)
                
                allocation_dict = {assets[i]: Decimal(str(optimal_weights[i])) 
                                 for i in range(n_assets)}
                
                portfolio_return = np.dot(bl_returns, optimal_weights)
                portfolio_risk = np.sqrt(np.dot(optimal_weights, np.dot(bl_cov, optimal_weights)))
                
                allocation = AssetAllocation(
                    portfolio_id=f"bl_rp_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                    asset_weights=allocation_dict,
                    total_weight=Decimal('1.0'),
                    optimization_method="black_litterman_risk_parity",
                    expected_return=Decimal(str(portfolio_return)),
                    expected_risk=Decimal(str(portfolio_risk)),
                    optimization_date=datetime.now(),
                    rebalance_frequency="quarterly",
                    constraints={'risk_aversion': float(risk_aversion)},
                    optimization_metadata={
                        'num_views': len(views),
                        'tau': tau,
                        'utility_value': float(-result.fun),
                        'bl_implied_returns': implied_returns.tolist(),
                        'bl_updated_returns': bl_returns.tolist(),
                        'optimization_method': 'black_litterman_risk_parity'
                    }
                )
                
                return allocation
            else:
                raise ValueError(f"BL-风险平价优化失败: {result.message}")
                
        except Exception as e:
            self.logger.error(f"BL-风险平价优化失败: {str(e)}")
            raise
    
    async def _calculate_diversification_ratio(self,
                                             weights: np.ndarray,
                                             cov_matrix: np.ndarray) -> float:
        """计算分散化比率"""
        
        try:
            # 加权平均波动率
            individual_vols = np.sqrt(np.diag(cov_matrix))
            weighted_avg_vol = np.dot(weights, individual_vols)
            
            # 组合波动率
            portfolio_vol = np.sqrt(np.dot(weights, np.dot(cov_matrix, weights)))
            
            # 分散化比率
            diversification_ratio = weighted_avg_vol / portfolio_vol if portfolio_vol > 0 else 1.0
            
            return diversification_ratio
            
        except Exception as e:
            self.logger.error(f"分散化比率计算失败: {str(e)}")
            return 1.0