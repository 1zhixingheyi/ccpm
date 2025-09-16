"""
Black-Litterman Model Optimizer Implementation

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
from scipy import stats, linalg

from L_SERVICE.portfolio_service.interfaces.portfolio_interfaces import IAssetOptimizer
from L_SERVICE.portfolio_service.models.portfolio_models import AssetAllocation, OptimizationType
from L_SERVICE.base.decorators.service_decorators import (
    track_performance, handle_service_errors,
    with_caching, validate_inputs, with_rate_limiting
)


class BlackLittermanOptimizer(IAssetOptimizer):
    """Black-Litterman模型优化器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._bl_cache = {}
        
        # BL模型参数
        self.bl_config = {
            'tau': 0.025,              # 不确定性参数
            'default_risk_aversion': 3.0,  # 默认风险厌恶系数
            'confidence_scaling': True,    # 是否使用置信度缩放
            'shrinkage_intensity': 0.1,   # 收缩强度
            'min_confidence': 0.1,        # 最小置信度
            'max_confidence': 1.0         # 最大置信度
        }
    
    @track_performance
    @handle_service_errors
    @with_caching(ttl_seconds=600)
    @validate_inputs
    @with_rate_limiting(max_calls=30, window_seconds=60)
    async def optimize_allocation(self,
                                expected_returns: Dict[str, Decimal],
                                covariance_matrix: Dict[str, Dict[str, Decimal]],
                                constraints: Dict[str, Any],
                                optimization_type: OptimizationType) -> AssetAllocation:
        """Black-Litterman模型资产配置优化"""
        
        try:
            # 提取市场数据
            market_caps = constraints.get('market_caps', {})
            views = constraints.get('views', {})
            view_confidence = constraints.get('view_confidence', {})
            risk_aversion = float(constraints.get('risk_aversion', self.bl_config['default_risk_aversion']))
            
            if not market_caps:
                raise ValueError("Black-Litterman模型需要市场权重信息")
            
            # 执行BL优化
            allocation = await self.black_litterman_optimization(
                market_caps, views, view_confidence, 
                covariance_matrix, Decimal(str(risk_aversion))
            )
            
            return allocation
            
        except Exception as e:
            self.logger.error(f"Black-Litterman优化失败: {str(e)}")
            raise
    
    @track_performance
    @handle_service_errors
    async def black_litterman_optimization(self,
                                         market_caps: Dict[str, Decimal],
                                         views: Dict[str, Decimal],
                                         view_confidence: Dict[str, Decimal],
                                         covariance_matrix: Dict[str, Dict[str, Decimal]],
                                         risk_aversion: Decimal) -> AssetAllocation:
        """完整的Black-Litterman模型实现"""
        
        try:
            assets = list(market_caps.keys())
            n_assets = len(assets)
            
            # 1. 市场权重（基于市值）
            total_market_cap = sum(market_caps.values())
            w_market = np.array([float(market_caps[asset] / total_market_cap) 
                               for asset in assets])
            
            # 2. 先验协方差矩阵
            sigma = np.array([[float(covariance_matrix[assets[i]][assets[j]]) 
                             for j in range(n_assets)] for i in range(n_assets)])
            
            # 确保协方差矩阵正定
            sigma = await self._ensure_positive_definite(sigma)
            
            # 3. 隐含均衡收益率（CAPM）
            pi = float(risk_aversion) * np.dot(sigma, w_market)
            
            # 4. 参数设置
            tau = self.bl_config['tau']
            
            # 5. 处理投资者观点
            if views:
                P, Q, omega = await self._construct_view_matrices(views, view_confidence, assets, sigma, tau)
                
                # 6. Black-Litterman公式
                # 更新的期望收益率
                M1 = linalg.inv(tau * sigma)
                M2 = np.dot(P.T, np.dot(linalg.inv(omega), P))
                M3 = np.dot(linalg.inv(tau * sigma), pi)
                M4 = np.dot(P.T, np.dot(linalg.inv(omega), Q))
                
                mu_bl = np.dot(linalg.inv(M1 + M2), M3 + M4)
                
                # 更新的协方差矩阵
                sigma_bl = linalg.inv(M1 + M2)
                
            else:
                # 没有观点时，使用均衡收益率
                mu_bl = pi
                sigma_bl = tau * sigma
            
            # 7. 最优权重计算
            w_opt = np.dot(linalg.inv(float(risk_aversion) * sigma_bl), mu_bl)
            
            # 归一化权重
            w_opt = w_opt / np.sum(w_opt)
            
            # 8. 权重约束处理
            w_opt = await self._apply_weight_constraints(w_opt, assets)
            
            # 9. 计算组合指标
            portfolio_return = np.dot(mu_bl, w_opt)
            portfolio_risk = np.sqrt(np.dot(w_opt, np.dot(sigma_bl, w_opt)))
            
            # 10. 构建分配结果
            allocation_dict = {assets[i]: Decimal(str(max(0, w_opt[i]))) 
                             for i in range(n_assets)}
            
            # 确保权重和为1
            total_weight = sum(allocation_dict.values())
            if total_weight > 0:
                allocation_dict = {k: v / total_weight for k, v in allocation_dict.items()}
            
            # 11. 计算置信度指标
            confidence_metrics = await self._calculate_confidence_metrics(
                mu_bl, sigma_bl, pi, sigma, views, view_confidence
            )
            
            allocation = AssetAllocation(
                portfolio_id=f"bl_opt_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                asset_weights=allocation_dict,
                total_weight=Decimal('1.0'),
                optimization_method="black_litterman_full",
                expected_return=Decimal(str(portfolio_return)),
                expected_risk=Decimal(str(portfolio_risk)),
                optimization_date=datetime.now(),
                rebalance_frequency="quarterly",
                constraints={
                    'risk_aversion': float(risk_aversion),
                    'tau': tau,
                    'num_views': len(views)
                },
                optimization_metadata={
                    'implied_returns': {assets[i]: float(pi[i]) for i in range(n_assets)},
                    'bl_returns': {assets[i]: float(mu_bl[i]) for i in range(n_assets)},
                    'market_weights': {assets[i]: float(w_market[i]) for i in range(n_assets)},
                    'portfolio_sharpe': (portfolio_return - 0.03) / portfolio_risk if portfolio_risk > 0 else 0,
                    'confidence_metrics': confidence_metrics,
                    'view_impact': await self._calculate_view_impact(pi, mu_bl, w_market, w_opt)
                }
            )
            
            self.logger.info(f"Black-Litterman优化完成 - 观点数: {len(views)}, "
                           f"预期收益: {portfolio_return:.4f}, 风险: {portfolio_risk:.4f}")
            
            return allocation
            
        except Exception as e:
            self.logger.error(f"Black-Litterman优化失败: {str(e)}")
            raise
    
    async def _construct_view_matrices(self,
                                     views: Dict[str, Decimal],
                                     view_confidence: Dict[str, Decimal],
                                     assets: List[str],
                                     sigma: np.ndarray,
                                     tau: float) -> tuple:
        """构建观点矩阵P, Q, Omega"""
        
        n_assets = len(assets)
        n_views = len(views)
        
        P = np.zeros((n_views, n_assets))  # 观点矩阵
        Q = np.zeros(n_views)              # 观点收益率
        omega = np.zeros((n_views, n_views))  # 观点不确定性
        
        view_idx = 0
        for asset, view_return in views.items():
            if asset in assets:
                asset_idx = assets.index(asset)
                
                # 设置观点矩阵
                P[view_idx, asset_idx] = 1.0
                Q[view_idx] = float(view_return)
                
                # 计算观点不确定性
                confidence = float(view_confidence.get(asset, Decimal('0.5')))
                confidence = max(self.bl_config['min_confidence'], 
                               min(self.bl_config['max_confidence'], confidence))
                
                # Omega计算：观点的不确定性
                if self.bl_config['confidence_scaling']:
                    # 基于置信度的缩放
                    omega[view_idx, view_idx] = tau * sigma[asset_idx, asset_idx] / confidence
                else:
                    # 固定比例
                    omega[view_idx, view_idx] = tau * sigma[asset_idx, asset_idx]
                
                view_idx += 1
        
        return P[:view_idx], Q[:view_idx], omega[:view_idx, :view_idx]
    
    async def _ensure_positive_definite(self, matrix: np.ndarray) -> np.ndarray:
        """确保协方差矩阵正定"""
        
        try:
            # 检查是否正定
            eigenvals = np.linalg.eigvals(matrix)
            
            if np.min(eigenvals) <= 0:
                # 使用收缩方法修正
                shrinkage = self.bl_config['shrinkage_intensity']
                identity = np.eye(matrix.shape[0])
                
                # Ledoit-Wolf收缩
                corrected_matrix = (1 - shrinkage) * matrix + shrinkage * np.trace(matrix) / matrix.shape[0] * identity
                
                self.logger.warning(f"协方差矩阵非正定，已使用收缩方法修正，收缩强度: {shrinkage}")
                return corrected_matrix
            
            return matrix
            
        except Exception as e:
            self.logger.error(f"协方差矩阵修正失败: {str(e)}")
            return matrix + 1e-8 * np.eye(matrix.shape[0])  # 添加小的正则化项
    
    async def _apply_weight_constraints(self,
                                      weights: np.ndarray,
                                      assets: List[str]) -> np.ndarray:
        """应用权重约束"""
        
        try:
            # 处理负权重（做空约束）
            weights = np.maximum(weights, 0.001)  # 最小权重0.1%
            
            # 处理过大权重
            max_weight = 0.3  # 最大单一资产权重30%
            weights = np.minimum(weights, max_weight)
            
            # 重新归一化
            weights = weights / np.sum(weights)
            
            return weights
            
        except Exception as e:
            self.logger.error(f"权重约束应用失败: {str(e)}")
            return weights
    
    async def _calculate_confidence_metrics(self,
                                          mu_bl: np.ndarray,
                                          sigma_bl: np.ndarray,
                                          pi: np.ndarray,
                                          sigma: np.ndarray,
                                          views: Dict[str, Decimal],
                                          view_confidence: Dict[str, Decimal]) -> Dict[str, Any]:
        """计算置信度指标"""
        
        try:
            # 观点影响强度
            return_adjustment = np.linalg.norm(mu_bl - pi) / np.linalg.norm(pi) if np.linalg.norm(pi) > 0 else 0
            
            # 协方差调整强度
            sigma_adjustment = np.linalg.norm(sigma_bl - self.bl_config['tau'] * sigma, 'fro') / np.linalg.norm(sigma, 'fro')
            
            # 平均置信度
            avg_confidence = np.mean(list(view_confidence.values())) if view_confidence else 0
            
            # 观点一致性检查
            view_consistency = await self._check_view_consistency(views, mu_bl, list(views.keys()))
            
            return {
                'return_adjustment_magnitude': float(return_adjustment),
                'covariance_adjustment_magnitude': float(sigma_adjustment),
                'average_view_confidence': float(avg_confidence),
                'view_consistency_score': float(view_consistency),
                'num_views': len(views),
                'tau_parameter': self.bl_config['tau']
            }
            
        except Exception as e:
            self.logger.error(f"置信度指标计算失败: {str(e)}")
            return {}
    
    async def _check_view_consistency(self,
                                    views: Dict[str, Decimal],
                                    bl_returns: np.ndarray,
                                    assets: List[str]) -> float:
        """检查观点一致性"""
        
        try:
            if not views:
                return 1.0
            
            consistency_scores = []
            
            for asset, view_return in views.items():
                if asset in assets:
                    asset_idx = assets.index(asset)
                    bl_return = bl_returns[asset_idx]
                    
                    # 计算观点与BL结果的一致性
                    view_val = float(view_return)
                    consistency = 1 - abs(view_val - bl_return) / (abs(view_val) + 1e-6)
                    consistency_scores.append(max(0, consistency))
            
            return np.mean(consistency_scores) if consistency_scores else 1.0
            
        except Exception as e:
            return 0.5
    
    async def _calculate_view_impact(self,
                                   pi: np.ndarray,
                                   mu_bl: np.ndarray,
                                   w_market: np.ndarray,
                                   w_opt: np.ndarray) -> Dict[str, float]:
        """计算观点影响"""
        
        try:
            # 收益率变化
            return_shift = np.linalg.norm(mu_bl - pi)
            
            # 权重变化
            weight_shift = np.linalg.norm(w_opt - w_market)
            
            # 最大权重变化的资产
            weight_changes = np.abs(w_opt - w_market)
            max_change_idx = np.argmax(weight_changes)
            
            return {
                'total_return_shift': float(return_shift),
                'total_weight_shift': float(weight_shift),
                'max_weight_change': float(weight_changes[max_change_idx]),
                'max_change_asset_index': int(max_change_idx),
                'avg_weight_change': float(np.mean(weight_changes)),
                'weight_change_std': float(np.std(weight_changes))
            }
            
        except Exception as e:
            self.logger.error(f"观点影响计算失败: {str(e)}")
            return {}
    
    async def calculate_efficient_frontier(self,
                                         assets: List[str],
                                         expected_returns: Dict[str, Decimal],
                                         covariance_matrix: Dict[str, Dict[str, Decimal]],
                                         num_points: int = 100) -> List[Dict[str, Any]]:
        """计算Black-Litterman有效前沿"""
        
        try:
            # BL模型需要额外参数，这里提供默认值
            n_assets = len(assets)
            
            # 模拟市场权重（等权重作为基准）
            market_caps = {asset: Decimal('1.0') for asset in assets}
            
            # 模拟不同的风险厌恶系数
            risk_aversions = np.linspace(1.0, 10.0, num_points)
            frontier_points = []
            
            for risk_aversion in risk_aversions:
                try:
                    # 无观点的BL优化
                    allocation = await self.black_litterman_optimization(
                        market_caps, {}, {}, covariance_matrix, Decimal(str(risk_aversion))
                    )
                    
                    frontier_points.append({
                        'return': float(allocation.expected_return),
                        'risk': float(allocation.expected_risk),
                        'sharpe': (float(allocation.expected_return) - 0.03) / float(allocation.expected_risk) if float(allocation.expected_risk) > 0 else 0,
                        'weights': {k: float(v) for k, v in allocation.asset_weights.items()},
                        'risk_aversion': risk_aversion
                    })
                    
                except:
                    continue
            
            # 按风险排序
            frontier_points.sort(key=lambda x: x['risk'])
            
            self.logger.info(f"BL有效前沿计算完成 - 点数: {len(frontier_points)}")
            return frontier_points
            
        except Exception as e:
            self.logger.error(f"BL有效前沿计算失败: {str(e)}")
            return []
    
    async def optimize_risk_parity(self,
                                 assets: List[str],
                                 covariance_matrix: Dict[str, Dict[str, Decimal]],
                                 constraints: Optional[Dict[str, Any]] = None) -> AssetAllocation:
        """BL模型结合风险平价"""
        
        try:
            # 这个方法在risk_parity_optimizer中有更专业的实现
            # 这里提供一个简化的BL-RP结合版本
            
            constraints = constraints or {}
            market_caps = constraints.get('market_caps', {asset: Decimal('1.0') for asset in assets})
            
            # 使用均等观点进行BL优化
            equal_views = {asset: Decimal('0.08') for asset in assets}  # 8%预期收益
            equal_confidence = {asset: Decimal('0.3') for asset in assets}  # 低置信度
            
            allocation = await self.black_litterman_optimization(
                market_caps, equal_views, equal_confidence,
                covariance_matrix, Decimal('2.0')  # 中等风险厌恶
            )
            
            allocation.optimization_method = "black_litterman_risk_parity"
            
            return allocation
            
        except Exception as e:
            self.logger.error(f"BL风险平价优化失败: {str(e)}")
            raise
    
    async def scenario_optimization(self,
                                  scenarios: Dict[str, Dict[str, Any]],
                                  scenario_probabilities: Dict[str, Decimal],
                                  market_caps: Dict[str, Decimal],
                                  base_covariance: Dict[str, Dict[str, Decimal]]) -> AssetAllocation:
        """情景化Black-Litterman优化"""
        
        try:
            assets = list(market_caps.keys())
            n_assets = len(assets)
            
            # 加权平均观点（基于情景概率）
            weighted_views = {}
            weighted_confidence = {}
            
            for asset in assets:
                asset_expected_return = Decimal('0')
                confidence_sum = Decimal('0')
                
                for scenario_name, probability in scenario_probabilities.items():
                    if scenario_name in scenarios and asset in scenarios[scenario_name]:
                        scenario_data = scenarios[scenario_name][asset]
                        asset_return = scenario_data.get('expected_return', Decimal('0'))
                        asset_confidence = scenario_data.get('confidence', Decimal('0.5'))
                        
                        asset_expected_return += probability * asset_return
                        confidence_sum += probability * asset_confidence
                
                if confidence_sum > 0:
                    weighted_views[asset] = asset_expected_return
                    weighted_confidence[asset] = confidence_sum
            
            # 执行情景化BL优化
            allocation = await self.black_litterman_optimization(
                market_caps, weighted_views, weighted_confidence,
                base_covariance, Decimal('3.0')
            )
            
            allocation.optimization_method = "scenario_black_litterman"
            allocation.optimization_metadata.update({
                'num_scenarios': len(scenarios),
                'scenario_weights': {k: float(v) for k, v in scenario_probabilities.items()},
                'weighted_views': {k: float(v) for k, v in weighted_views.items()}
            })
            
            self.logger.info(f"情景化BL优化完成 - 情景数: {len(scenarios)}")
            
            return allocation
            
        except Exception as e:
            self.logger.error(f"情景化BL优化失败: {str(e)}")
            raise
    
    async def bayesian_update_views(self,
                                  prior_views: Dict[str, Decimal],
                                  prior_confidence: Dict[str, Decimal],
                                  new_information: Dict[str, Dict[str, Any]]) -> tuple:
        """贝叶斯更新观点"""
        
        try:
            updated_views = {}
            updated_confidence = {}
            
            for asset in prior_views:
                if asset in new_information:
                    # 先验信息
                    prior_return = float(prior_views[asset])
                    prior_conf = float(prior_confidence.get(asset, Decimal('0.5')))
                    
                    # 新信息
                    new_info = new_information[asset]
                    new_return = float(new_info.get('expected_return', prior_return))
                    new_conf = float(new_info.get('confidence', 0.5))
                    
                    # 贝叶斯更新
                    # 精度（置信度的倒数）
                    prior_precision = 1.0 / (1.0 - prior_conf + 1e-6)
                    new_precision = 1.0 / (1.0 - new_conf + 1e-6)
                    
                    # 后验精度
                    posterior_precision = prior_precision + new_precision
                    posterior_confidence = 1.0 - 1.0 / posterior_precision
                    
                    # 后验均值
                    posterior_return = (prior_precision * prior_return + new_precision * new_return) / posterior_precision
                    
                    updated_views[asset] = Decimal(str(posterior_return))
                    updated_confidence[asset] = Decimal(str(min(0.99, posterior_confidence)))
                else:
                    # 没有新信息，保持原观点
                    updated_views[asset] = prior_views[asset]
                    updated_confidence[asset] = prior_confidence.get(asset, Decimal('0.5'))
            
            return updated_views, updated_confidence
            
        except Exception as e:
            self.logger.error(f"贝叶斯观点更新失败: {str(e)}")
            return prior_views, prior_confidence