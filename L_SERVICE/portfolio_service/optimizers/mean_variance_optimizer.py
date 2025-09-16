"""
Mean Variance Optimizer Implementation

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
import cvxpy as cp

from L_SERVICE.portfolio_service.interfaces.portfolio_interfaces import IAssetOptimizer
from L_SERVICE.portfolio_service.models.portfolio_models import AssetAllocation, OptimizationType
from L_SERVICE.base.decorators.service_decorators import (
    track_performance, handle_service_errors, 
    with_caching, validate_inputs, with_rate_limiting
)


class MeanVarianceOptimizer(IAssetOptimizer):
    """均值方差优化器 - 基于Markowitz理论"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._optimization_cache = {}
        self._solver_params = {
            'solver': cp.ECOS,
            'verbose': False,
            'max_iters': 1000,
            'abstol': 1e-7,
            'reltol': 1e-6
        }
    
    @track_performance
    @handle_service_errors
    @with_caching(ttl_seconds=300)
    @validate_inputs
    @with_rate_limiting(max_calls=100, window_seconds=60)
    async def optimize_allocation(self,
                                expected_returns: Dict[str, Decimal],
                                covariance_matrix: Dict[str, Dict[str, Decimal]], 
                                constraints: Dict[str, Any],
                                optimization_type: OptimizationType) -> AssetAllocation:
        """优化资产配置 - Markowitz均值方差优化"""
        
        try:
            # 转换数据格式
            assets = list(expected_returns.keys())
            n_assets = len(assets)
            
            returns_array = np.array([float(expected_returns[asset]) for asset in assets])
            cov_matrix = np.array([[float(covariance_matrix[assets[i]][assets[j]]) 
                                  for j in range(n_assets)] for i in range(n_assets)])
            
            # 定义优化变量
            weights = cp.Variable(n_assets, nonneg=True)
            
            # 约束条件
            constraints_list = [cp.sum(weights) == 1.0]  # 权重和为1
            
            # 处理各种约束
            if 'max_weight' in constraints:
                max_weight = float(constraints['max_weight'])
                constraints_list.append(weights <= max_weight)
            
            if 'min_weight' in constraints:
                min_weight = float(constraints['min_weight'])
                constraints_list.append(weights >= min_weight)
            
            if 'sector_limits' in constraints:
                sector_limits = constraints['sector_limits']
                for sector, limit in sector_limits.items():
                    # 简化处理：假设sector映射到资产索引
                    sector_indices = self._get_sector_indices(assets, sector)
                    if sector_indices:
                        constraints_list.append(
                            cp.sum([weights[i] for i in sector_indices]) <= float(limit)
                        )
            
            # 目标函数根据优化类型
            if optimization_type == OptimizationType.MAX_RETURN:
                # 最大化期望收益
                objective = cp.Maximize(returns_array @ weights)
                
                # 添加风险约束
                if 'max_volatility' in constraints:
                    max_vol = float(constraints['max_volatility'])
                    risk = cp.quad_form(weights, cov_matrix)
                    constraints_list.append(risk <= max_vol ** 2)
                    
            elif optimization_type == OptimizationType.MIN_RISK:
                # 最小化风险
                objective = cp.Minimize(cp.quad_form(weights, cov_matrix))
                
                # 添加收益约束
                if 'min_return' in constraints:
                    min_ret = float(constraints['min_return'])
                    constraints_list.append(returns_array @ weights >= min_ret)
                    
            elif optimization_type == OptimizationType.MAX_SHARPE:
                # 最大化夏普比率（使用辅助变量技巧）
                risk_free_rate = float(constraints.get('risk_free_rate', 0.0))
                
                # 使用辅助变量进行分式规划
                kappa = cp.Variable(pos=True)
                y = cp.Variable(n_assets, nonneg=True)
                
                constraints_list = [
                    cp.sum(y) == kappa,
                    (returns_array - risk_free_rate) @ y >= 1,
                ]
                
                objective = cp.Minimize(cp.quad_form(y, cov_matrix))
                weights = y / kappa  # 最终权重
                
            else:  # UTILITY_MAX
                # 效用最大化
                risk_aversion = float(constraints.get('risk_aversion', 1.0))
                utility = returns_array @ weights - 0.5 * risk_aversion * cp.quad_form(weights, cov_matrix)
                objective = cp.Maximize(utility)
            
            # 求解优化问题
            problem = cp.Problem(objective, constraints_list)
            problem.solve(**self._solver_params)
            
            if problem.status not in ["infeasible", "unbounded"]:
                if optimization_type == OptimizationType.MAX_SHARPE:
                    optimal_weights = (y.value / kappa.value).tolist()
                else:
                    optimal_weights = weights.value.tolist()
                
                # 构建结果
                allocation_dict = {assets[i]: Decimal(str(optimal_weights[i])) 
                                 for i in range(n_assets)}
                
                # 计算优化后的预期收益和风险
                portfolio_return = sum(float(expected_returns[asset]) * optimal_weights[i] 
                                     for i, asset in enumerate(assets))
                portfolio_risk = np.sqrt(np.dot(optimal_weights, np.dot(cov_matrix, optimal_weights)))
                
                allocation = AssetAllocation(
                    portfolio_id=f"opt_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                    asset_weights=allocation_dict,
                    total_weight=Decimal('1.0'),
                    optimization_method=optimization_type.value,
                    expected_return=Decimal(str(portfolio_return)),
                    expected_risk=Decimal(str(portfolio_risk)),
                    optimization_date=datetime.now(),
                    rebalance_frequency="quarterly",
                    constraints=constraints,
                    optimization_metadata={
                        'solver_status': problem.status,
                        'solver_time': problem.solver_stats.solve_time if problem.solver_stats else 0,
                        'objective_value': float(problem.value) if problem.value else 0,
                        'n_assets': n_assets,
                        'optimization_type': optimization_type.value
                    }
                )
                
                self.logger.info(f"优化完成 - 类型: {optimization_type.value}, 资产数: {n_assets}, "
                               f"预期收益: {portfolio_return:.4f}, 预期风险: {portfolio_risk:.4f}")
                
                return allocation
                
            else:
                raise ValueError(f"优化求解失败: {problem.status}")
                
        except Exception as e:
            self.logger.error(f"均值方差优化失败: {str(e)}")
            raise
    
    async def calculate_efficient_frontier(self,
                                         assets: List[str],
                                         expected_returns: Dict[str, Decimal],
                                         covariance_matrix: Dict[str, Dict[str, Decimal]],
                                         num_points: int = 100) -> List[Dict[str, Any]]:
        """计算有效前沿"""
        
        try:
            n_assets = len(assets)
            returns_array = np.array([float(expected_returns[asset]) for asset in assets])
            cov_matrix = np.array([[float(covariance_matrix[assets[i]][assets[j]]) 
                                  for j in range(n_assets)] for i in range(n_assets)])
            
            # 计算最小方差组合和最大收益组合
            weights = cp.Variable(n_assets, nonneg=True)
            constraints = [cp.sum(weights) == 1.0]
            
            # 最小风险点
            min_risk_obj = cp.Minimize(cp.quad_form(weights, cov_matrix))
            min_risk_prob = cp.Problem(min_risk_obj, constraints)
            min_risk_prob.solve(**self._solver_params)
            min_return = float(returns_array @ weights.value)
            
            # 最大收益点
            max_return = float(np.max(returns_array))
            
            # 在收益范围内计算有效前沿
            efficient_frontier = []
            target_returns = np.linspace(min_return, max_return, num_points)
            
            for target_return in target_returns:
                weights = cp.Variable(n_assets, nonneg=True)
                constraints = [
                    cp.sum(weights) == 1.0,
                    returns_array @ weights >= target_return
                ]
                
                objective = cp.Minimize(cp.quad_form(weights, cov_matrix))
                problem = cp.Problem(objective, constraints)
                problem.solve(**self._solver_params)
                
                if problem.status not in ["infeasible", "unbounded"]:
                    portfolio_return = float(returns_array @ weights.value)
                    portfolio_risk = float(np.sqrt(problem.value))
                    
                    allocation_dict = {assets[i]: float(weights.value[i]) 
                                     for i in range(n_assets)}
                    
                    efficient_frontier.append({
                        'return': portfolio_return,
                        'risk': portfolio_risk,
                        'sharpe': (portfolio_return - 0.03) / portfolio_risk if portfolio_risk > 0 else 0,
                        'weights': allocation_dict
                    })
            
            self.logger.info(f"有效前沿计算完成 - 点数: {len(efficient_frontier)}")
            return efficient_frontier
            
        except Exception as e:
            self.logger.error(f"有效前沿计算失败: {str(e)}")
            raise
    
    async def optimize_risk_parity(self,
                                 assets: List[str],
                                 covariance_matrix: Dict[str, Dict[str, Decimal]],
                                 constraints: Optional[Dict[str, Any]] = None) -> AssetAllocation:
        """风险平价优化 - 等风险贡献"""
        
        try:
            n_assets = len(assets)
            cov_matrix = np.array([[float(covariance_matrix[assets[i]][assets[j]]) 
                                  for j in range(n_assets)] for i in range(n_assets)])
            
            # 风险平价目标：每个资产的边际风险贡献相等
            weights = cp.Variable(n_assets, nonneg=True)
            constraints_list = [cp.sum(weights) == 1.0]
            
            # 添加额外约束
            if constraints:
                if 'max_weight' in constraints:
                    max_weight = float(constraints['max_weight'])
                    constraints_list.append(weights <= max_weight)
                
                if 'min_weight' in constraints:
                    min_weight = float(constraints['min_weight'])
                    constraints_list.append(weights >= min_weight)
            
            # 风险平价目标函数（简化版本）
            # 最小化风险贡献的方差
            portfolio_var = cp.quad_form(weights, cov_matrix)
            marginal_contributions = cov_matrix @ weights
            risk_contributions = cp.multiply(weights, marginal_contributions)
            
            # 最小化风险贡献的标准差
            avg_risk_contrib = cp.sum(risk_contributions) / n_assets
            risk_contrib_var = cp.sum(cp.square(risk_contributions - avg_risk_contrib))
            
            objective = cp.Minimize(risk_contrib_var)
            problem = cp.Problem(objective, constraints_list)
            problem.solve(**self._solver_params)
            
            if problem.status not in ["infeasible", "unbounded"]:
                optimal_weights = weights.value.tolist()
                
                # 归一化权重
                total_weight = sum(optimal_weights)
                optimal_weights = [w / total_weight for w in optimal_weights]
                
                allocation_dict = {assets[i]: Decimal(str(optimal_weights[i])) 
                                 for i in range(n_assets)}
                
                portfolio_risk = float(np.sqrt(np.dot(optimal_weights, np.dot(cov_matrix, optimal_weights))))
                
                allocation = AssetAllocation(
                    portfolio_id=f"rp_opt_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                    asset_weights=allocation_dict,
                    total_weight=Decimal('1.0'),
                    optimization_method="risk_parity",
                    expected_return=Decimal('0'),  # 风险平价不关注收益
                    expected_risk=Decimal(str(portfolio_risk)),
                    optimization_date=datetime.now(),
                    rebalance_frequency="monthly",
                    constraints=constraints or {},
                    optimization_metadata={
                        'solver_status': problem.status,
                        'risk_contributions_std': float(np.sqrt(problem.value)),
                        'portfolio_volatility': portfolio_risk,
                        'optimization_method': 'risk_parity'
                    }
                )
                
                self.logger.info(f"风险平价优化完成 - 资产数: {n_assets}, 组合风险: {portfolio_risk:.4f}")
                return allocation
                
            else:
                raise ValueError(f"风险平价优化求解失败: {problem.status}")
                
        except Exception as e:
            self.logger.error(f"风险平价优化失败: {str(e)}")
            raise
    
    async def black_litterman_optimization(self,
                                         market_caps: Dict[str, Decimal],
                                         views: Dict[str, Decimal],
                                         view_confidence: Dict[str, Decimal],
                                         covariance_matrix: Dict[str, Dict[str, Decimal]],
                                         risk_aversion: Decimal) -> AssetAllocation:
        """Black-Litterman模型优化"""
        
        try:
            assets = list(market_caps.keys())
            n_assets = len(assets)
            
            # 市场权重（基于市值）
            total_market_cap = sum(market_caps.values())
            market_weights = np.array([float(market_caps[asset] / total_market_cap) 
                                     for asset in assets])
            
            # 协方差矩阵
            cov_matrix = np.array([[float(covariance_matrix[assets[i]][assets[j]]) 
                                  for j in range(n_assets)] for i in range(n_assets)])
            
            # 隐含均衡收益率
            tau = 0.05  # 不确定性参数
            implied_returns = float(risk_aversion) * np.dot(cov_matrix, market_weights)
            
            # 观点矩阵P和观点向量Q
            n_views = len(views)
            if n_views > 0:
                P = np.zeros((n_views, n_assets))
                Q = np.zeros(n_views)
                omega = np.zeros((n_views, n_views))
                
                view_idx = 0
                for asset, view_return in views.items():
                    if asset in assets:
                        asset_idx = assets.index(asset)
                        P[view_idx, asset_idx] = 1.0
                        Q[view_idx] = float(view_return)
                        
                        # 观点不确定性
                        confidence = float(view_confidence.get(asset, Decimal('0.5')))
                        omega[view_idx, view_idx] = tau * cov_matrix[asset_idx, asset_idx] / confidence
                        view_idx += 1
                
                # Black-Litterman公式
                M1 = np.linalg.inv(tau * cov_matrix)
                M2 = np.dot(P.T, np.dot(np.linalg.inv(omega), P))
                M3 = np.dot(np.linalg.inv(tau * cov_matrix), implied_returns)
                M4 = np.dot(P.T, np.dot(np.linalg.inv(omega), Q))
                
                # 新的期望收益
                new_expected_returns = np.dot(np.linalg.inv(M1 + M2), M3 + M4)
                
                # 新的协方差矩阵
                new_cov_matrix = np.linalg.inv(M1 + M2)
                
            else:
                new_expected_returns = implied_returns
                new_cov_matrix = tau * cov_matrix
            
            # 使用均值方差优化求解
            weights = cp.Variable(n_assets, nonneg=True)
            constraints_list = [cp.sum(weights) == 1.0]
            
            # 效用最大化
            utility = new_expected_returns @ weights - 0.5 * float(risk_aversion) * cp.quad_form(weights, new_cov_matrix)
            objective = cp.Maximize(utility)
            
            problem = cp.Problem(objective, constraints_list)
            problem.solve(**self._solver_params)
            
            if problem.status not in ["infeasible", "unbounded"]:
                optimal_weights = weights.value.tolist()
                allocation_dict = {assets[i]: Decimal(str(optimal_weights[i])) 
                                 for i in range(n_assets)}
                
                portfolio_return = float(np.dot(new_expected_returns, optimal_weights))
                portfolio_risk = float(np.sqrt(np.dot(optimal_weights, np.dot(new_cov_matrix, optimal_weights))))
                
                allocation = AssetAllocation(
                    portfolio_id=f"bl_opt_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                    asset_weights=allocation_dict,
                    total_weight=Decimal('1.0'),
                    optimization_method="black_litterman",
                    expected_return=Decimal(str(portfolio_return)),
                    expected_risk=Decimal(str(portfolio_risk)),
                    optimization_date=datetime.now(),
                    rebalance_frequency="monthly",
                    constraints={"risk_aversion": float(risk_aversion)},
                    optimization_metadata={
                        'solver_status': problem.status,
                        'num_views': n_views,
                        'tau': tau,
                        'implied_returns': implied_returns.tolist(),
                        'utility_value': float(problem.value)
                    }
                )
                
                self.logger.info(f"Black-Litterman优化完成 - 观点数: {n_views}, "
                               f"预期收益: {portfolio_return:.4f}, 风险: {portfolio_risk:.4f}")
                return allocation
                
            else:
                raise ValueError(f"Black-Litterman优化求解失败: {problem.status}")
                
        except Exception as e:
            self.logger.error(f"Black-Litterman优化失败: {str(e)}")
            raise
    
    def _get_sector_indices(self, assets: List[str], sector: str) -> List[int]:
        """获取特定行业的资产索引"""
        # 简化实现：基于股票代码前缀判断
        sector_mapping = {
            'financial': ['00', '60'],  # 金融股
            'technology': ['30'],       # 科技股  
            'consumer': ['00'],         # 消费股
        }
        
        indices = []
        prefixes = sector_mapping.get(sector.lower(), [])
        
        for i, asset in enumerate(assets):
            for prefix in prefixes:
                if asset.startswith(prefix):
                    indices.append(i)
                    break
        
        return indices
    
    async def calculate_portfolio_var(self,
                                    weights: Dict[str, Decimal],
                                    covariance_matrix: Dict[str, Dict[str, Decimal]],
                                    confidence: Decimal = Decimal('0.95'),
                                    horizon: int = 1) -> Decimal:
        """计算组合VaR"""
        
        try:
            assets = list(weights.keys())
            n_assets = len(assets)
            
            weights_array = np.array([float(weights[asset]) for asset in assets])
            cov_matrix = np.array([[float(covariance_matrix[assets[i]][assets[j]]) 
                                  for j in range(n_assets)] for i in range(n_assets)])
            
            # 组合方差
            portfolio_variance = np.dot(weights_array, np.dot(cov_matrix, weights_array))
            portfolio_std = np.sqrt(portfolio_variance) * np.sqrt(horizon)
            
            # 正态分布假设下的VaR
            from scipy import stats
            z_score = stats.norm.ppf(float(confidence))
            var = -z_score * portfolio_std
            
            return Decimal(str(var))
            
        except Exception as e:
            self.logger.error(f"组合VaR计算失败: {str(e)}")
            raise