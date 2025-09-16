"""
CVaR计算器
实现条件风险价值计算的各种方法
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Any
from datetime import datetime, timedelta
import asyncio
from dataclasses import dataclass
from enum import Enum
import logging
from scipy import stats
from scipy.optimize import minimize

from L_SERVICE.risk_service.interfaces.risk_interface import RiskMetrics
from L_SERVICE.risk_service.models.risk_models import PortfolioRisk


class CVarMethod(Enum):
    """CVaR计算方法"""
    HISTORICAL = "historical"
    PARAMETRIC = "parametric"
    MONTE_CARLO = "monte_carlo"
    CORNISH_FISHER = "cornish_fisher"
    KERNEL_DENSITY = "kernel_density"


@dataclass
class CVarResult:
    """CVaR计算结果"""
    cvar_value: float
    var_value: float  # 对应的VaR值
    expected_shortfall: float  # 预期损失
    confidence_level: float
    method: str
    calculation_date: datetime
    tail_expectation: float  # 尾部期望
    spectral_risk: Optional[float] = None  # 光谱风险测度
    coherent_risk_measure: bool = True  # CVaR是一致性风险测度
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'cvar_value': self.cvar_value,
            'var_value': self.var_value,
            'expected_shortfall': self.expected_shortfall,
            'confidence_level': self.confidence_level,
            'method': self.method,
            'calculation_date': self.calculation_date.isoformat(),
            'tail_expectation': self.tail_expectation,
            'spectral_risk': self.spectral_risk,
            'coherent_risk_measure': self.coherent_risk_measure
        }


class CVarCalculator:
    """
    CVaR(条件风险价值)计算器
    
    CVaR是VaR的改进版本，度量在VaR水平之外的平均损失
    具有子加性、单调性、平移不变性和正齐次性等优良性质
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._cache = {}
        self._cache_ttl = 300  # 5分钟缓存
    
    async def calculate_cvar(self, 
                           returns: Union[np.ndarray, pd.Series, List[float]],
                           confidence_level: float = 0.95,
                           method: CVarMethod = CVarMethod.HISTORICAL) -> CVarResult:
        """
        计算CVaR
        
        Args:
            returns: 收益率序列
            confidence_level: 置信水平
            method: 计算方法
            
        Returns:
            CVarResult: CVaR计算结果
        """
        try:
            # 数据预处理
            returns_array = self._validate_and_convert_returns(returns)
            
            # 生成缓存键
            cache_key = f"cvar_{hash(str(returns_array))}_{confidence_level}_{method.value}"
            
            # 检查缓存
            if cache_key in self._cache:
                cache_entry = self._cache[cache_key]
                if datetime.now() - cache_entry['timestamp'] < timedelta(seconds=self._cache_ttl):
                    return cache_entry['result']
            
            # 根据方法计算CVaR
            if method == CVarMethod.HISTORICAL:
                result = await self._calculate_historical_cvar(returns_array, confidence_level)
            elif method == CVarMethod.PARAMETRIC:
                result = await self._calculate_parametric_cvar(returns_array, confidence_level)
            elif method == CVarMethod.MONTE_CARLO:
                result = await self._calculate_monte_carlo_cvar(returns_array, confidence_level)
            elif method == CVarMethod.CORNISH_FISHER:
                result = await self._calculate_cornish_fisher_cvar(returns_array, confidence_level)
            elif method == CVarMethod.KERNEL_DENSITY:
                result = await self._calculate_kernel_density_cvar(returns_array, confidence_level)
            else:
                raise ValueError(f"不支持的CVaR计算方法: {method}")
            
            # 缓存结果
            self._cache[cache_key] = {
                'result': result,
                'timestamp': datetime.now()
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"CVaR计算失败: {e}")
            raise
    
    async def _calculate_historical_cvar(self, returns: np.ndarray, confidence_level: float) -> CVarResult:
        """历史模拟法计算CVaR"""
        # 计算VaR
        var_percentile = (1 - confidence_level) * 100
        var_value = np.percentile(returns, var_percentile)
        
        # 计算CVaR：损失超过VaR的平均值
        tail_losses = returns[returns <= var_value]
        cvar_value = np.mean(tail_losses) if len(tail_losses) > 0 else var_value
        
        # 计算预期损失和尾部期望
        expected_shortfall = -cvar_value  # CVaR的绝对值
        tail_expectation = np.mean(tail_losses) if len(tail_losses) > 0 else 0
        
        return CVarResult(
            cvar_value=cvar_value,
            var_value=var_value,
            expected_shortfall=expected_shortfall,
            confidence_level=confidence_level,
            method="historical",
            calculation_date=datetime.now(),
            tail_expectation=tail_expectation
        )
    
    async def _calculate_parametric_cvar(self, returns: np.ndarray, confidence_level: float) -> CVarResult:
        """参数法计算CVaR（假设正态分布）"""
        # 计算收益率的均值和标准差
        mu = np.mean(returns)
        sigma = np.std(returns, ddof=1)
        
        # 计算VaR和CVaR
        alpha = 1 - confidence_level
        var_z_score = stats.norm.ppf(alpha)
        var_value = mu + sigma * var_z_score
        
        # CVaR公式：mu - sigma * φ(Φ^(-1)(α)) / α
        # 其中φ是标准正态密度函数，Φ是标准正态累积分布函数
        phi_value = stats.norm.pdf(var_z_score)
        cvar_value = mu - sigma * phi_value / alpha
        
        expected_shortfall = -cvar_value
        tail_expectation = cvar_value
        
        return CVarResult(
            cvar_value=cvar_value,
            var_value=var_value,
            expected_shortfall=expected_shortfall,
            confidence_level=confidence_level,
            method="parametric",
            calculation_date=datetime.now(),
            tail_expectation=tail_expectation
        )
    
    async def _calculate_monte_carlo_cvar(self, returns: np.ndarray, 
                                        confidence_level: float,
                                        n_simulations: int = 10000) -> CVarResult:
        """蒙特卡罗模拟法计算CVaR"""
        # 估计收益率分布参数
        mu = np.mean(returns)
        sigma = np.std(returns, ddof=1)
        
        # 检验分布类型（正态性测试）
        _, p_value = stats.jarque_bera(returns)
        is_normal = p_value > 0.05
        
        if is_normal:
            # 正态分布模拟
            simulated_returns = np.random.normal(mu, sigma, n_simulations)
        else:
            # 使用历史分布进行重采样
            simulated_returns = np.random.choice(returns, n_simulations, replace=True)
        
        # 计算模拟的VaR和CVaR
        var_percentile = (1 - confidence_level) * 100
        var_value = np.percentile(simulated_returns, var_percentile)
        
        tail_losses = simulated_returns[simulated_returns <= var_value]
        cvar_value = np.mean(tail_losses) if len(tail_losses) > 0 else var_value
        
        expected_shortfall = -cvar_value
        tail_expectation = np.mean(tail_losses) if len(tail_losses) > 0 else 0
        
        return CVarResult(
            cvar_value=cvar_value,
            var_value=var_value,
            expected_shortfall=expected_shortfall,
            confidence_level=confidence_level,
            method="monte_carlo",
            calculation_date=datetime.now(),
            tail_expectation=tail_expectation
        )
    
    async def _calculate_cornish_fisher_cvar(self, returns: np.ndarray, confidence_level: float) -> CVarResult:
        """Cornish-Fisher展开修正的CVaR计算"""
        # 计算前四阶矩
        mu = np.mean(returns)
        sigma = np.std(returns, ddof=1)
        skewness = stats.skew(returns)
        excess_kurtosis = stats.kurtosis(returns, fisher=True)
        
        # Cornish-Fisher展开修正
        alpha = 1 - confidence_level
        z = stats.norm.ppf(alpha)
        
        # 修正后的分位数
        z_cf = (z + 
                (z**2 - 1) * skewness / 6 +
                (z**3 - 3*z) * excess_kurtosis / 24 -
                (2*z**3 - 5*z) * (skewness**2) / 36)
        
        var_value = mu + sigma * z_cf
        
        # CVaR的Cornish-Fisher修正
        phi_z = stats.norm.pdf(z)
        cvar_correction = (
            phi_z * (
                skewness * (z**2 + 1) / 6 +
                excess_kurtosis * z * (z**2 + 3) / 24 +
                (skewness**2) * z * (2*z**2 + 3) / 36
            )
        )
        
        cvar_value = mu - sigma * (phi_z / alpha + cvar_correction)
        
        expected_shortfall = -cvar_value
        tail_expectation = cvar_value
        
        return CVarResult(
            cvar_value=cvar_value,
            var_value=var_value,
            expected_shortfall=expected_shortfall,
            confidence_level=confidence_level,
            method="cornish_fisher",
            calculation_date=datetime.now(),
            tail_expectation=tail_expectation
        )
    
    async def _calculate_kernel_density_cvar(self, returns: np.ndarray, confidence_level: float) -> CVarResult:
        """核密度估计法计算CVaR"""
        from scipy.stats import gaussian_kde
        
        # 核密度估计
        kde = gaussian_kde(returns)
        
        # 生成评估点
        x_min, x_max = np.min(returns) * 1.2, np.max(returns) * 1.2
        x_points = np.linspace(x_min, x_max, 1000)
        density = kde(x_points)
        
        # 计算累积分布
        dx = x_points[1] - x_points[0]
        cumulative = np.cumsum(density) * dx
        
        # 找到VaR
        var_index = np.searchsorted(cumulative, 1 - confidence_level)
        var_value = x_points[var_index] if var_index < len(x_points) else x_points[-1]
        
        # 计算CVaR：尾部的条件期望
        tail_indices = x_points <= var_value
        tail_x = x_points[tail_indices]
        tail_density = density[tail_indices]
        
        if len(tail_x) > 0 and np.sum(tail_density) > 0:
            # 归一化尾部密度
            tail_density_norm = tail_density / (np.sum(tail_density) * dx)
            cvar_value = np.sum(tail_x * tail_density_norm * dx)
        else:
            cvar_value = var_value
        
        expected_shortfall = -cvar_value
        tail_expectation = cvar_value
        
        return CVarResult(
            cvar_value=cvar_value,
            var_value=var_value,
            expected_shortfall=expected_shortfall,
            confidence_level=confidence_level,
            method="kernel_density",
            calculation_date=datetime.now(),
            tail_expectation=tail_expectation
        )
    
    async def calculate_component_cvar(self, 
                                     portfolio_returns: np.ndarray,
                                     individual_returns: Dict[str, np.ndarray],
                                     confidence_level: float = 0.95) -> Dict[str, CVarResult]:
        """
        计算组合中各资产的成分CVaR
        
        Args:
            portfolio_returns: 组合收益率序列
            individual_returns: 各资产收益率字典
            confidence_level: 置信水平
            
        Returns:
            各资产的成分CVaR字典
        """
        try:
            # 计算组合CVaR
            portfolio_cvar = await self.calculate_cvar(
                portfolio_returns, confidence_level, CVarMethod.HISTORICAL
            )
            
            component_cvars = {}
            
            for asset_id, asset_returns in individual_returns.items():
                # 计算边际CVaR贡献
                marginal_cvar = await self._calculate_marginal_cvar(
                    portfolio_returns, asset_returns, confidence_level
                )
                
                # 假设等权重计算成分CVaR
                weight = 1.0 / len(individual_returns)  # 简化假设
                component_cvar_value = marginal_cvar * weight
                
                component_cvars[asset_id] = CVarResult(
                    cvar_value=component_cvar_value,
                    var_value=portfolio_cvar.var_value * weight,
                    expected_shortfall=abs(component_cvar_value),
                    confidence_level=confidence_level,
                    method="component",
                    calculation_date=datetime.now(),
                    tail_expectation=component_cvar_value
                )
            
            return component_cvars
            
        except Exception as e:
            self.logger.error(f"成分CVaR计算失败: {e}")
            raise
    
    async def _calculate_marginal_cvar(self, 
                                     portfolio_returns: np.ndarray,
                                     asset_returns: np.ndarray,
                                     confidence_level: float) -> float:
        """计算边际CVaR"""
        # 扰动法计算边际贡献
        epsilon = 0.001
        
        # 原始CVaR
        base_cvar = await self.calculate_cvar(
            portfolio_returns, confidence_level, CVarMethod.HISTORICAL
        )
        
        # 增加资产权重后的CVaR
        perturbed_returns = portfolio_returns + epsilon * asset_returns
        perturbed_cvar = await self.calculate_cvar(
            perturbed_returns, confidence_level, CVarMethod.HISTORICAL
        )
        
        # 边际CVaR
        marginal_cvar = (perturbed_cvar.cvar_value - base_cvar.cvar_value) / epsilon
        
        return marginal_cvar
    
    async def calculate_dynamic_cvar(self,
                                   returns: np.ndarray,
                                   confidence_level: float = 0.95,
                                   window_size: int = 250,
                                   step_size: int = 1) -> pd.DataFrame:
        """
        计算动态CVaR（滚动窗口）
        
        Args:
            returns: 收益率序列
            confidence_level: 置信水平
            window_size: 滚动窗口大小
            step_size: 滚动步长
            
        Returns:
            动态CVaR时间序列DataFrame
        """
        try:
            if len(returns) < window_size:
                raise ValueError(f"数据长度不足，需要至少{window_size}个观测值")
            
            results = []
            
            for i in range(window_size, len(returns), step_size):
                window_returns = returns[i-window_size:i]
                
                # 计算该窗口的CVaR
                cvar_result = await self.calculate_cvar(
                    window_returns, confidence_level, CVarMethod.HISTORICAL
                )
                
                results.append({
                    'date_index': i,
                    'cvar': cvar_result.cvar_value,
                    'var': cvar_result.var_value,
                    'expected_shortfall': cvar_result.expected_shortfall,
                    'tail_expectation': cvar_result.tail_expectation
                })
            
            return pd.DataFrame(results)
            
        except Exception as e:
            self.logger.error(f"动态CVaR计算失败: {e}")
            raise
    
    async def calculate_stressed_cvar(self,
                                    returns: np.ndarray,
                                    stress_scenarios: List[Dict[str, float]],
                                    confidence_level: float = 0.95) -> Dict[str, CVarResult]:
        """
        压力测试下的CVaR计算
        
        Args:
            returns: 基准收益率序列
            stress_scenarios: 压力情景列表
            confidence_level: 置信水平
            
        Returns:
            各压力情景下的CVaR结果
        """
        try:
            stressed_cvars = {}
            
            for i, scenario in enumerate(stress_scenarios):
                scenario_name = scenario.get('name', f'stress_scenario_{i+1}')
                
                # 应用压力情景
                stressed_returns = self._apply_stress_scenario(returns, scenario)
                
                # 计算压力CVaR
                stressed_cvar = await self.calculate_cvar(
                    stressed_returns, confidence_level, CVarMethod.HISTORICAL
                )
                
                stressed_cvars[scenario_name] = stressed_cvar
            
            return stressed_cvars
            
        except Exception as e:
            self.logger.error(f"压力CVaR计算失败: {e}")
            raise
    
    def _apply_stress_scenario(self, returns: np.ndarray, scenario: Dict[str, float]) -> np.ndarray:
        """应用压力情景到收益率序列"""
        stressed_returns = returns.copy()
        
        # 应用均值漂移
        if 'mean_shift' in scenario:
            stressed_returns += scenario['mean_shift']
        
        # 应用波动率调整
        if 'volatility_multiplier' in scenario:
            mean_return = np.mean(returns)
            excess_returns = returns - mean_return
            stressed_returns = mean_return + excess_returns * scenario['volatility_multiplier']
        
        # 应用分布偏度调整
        if 'skew_adjustment' in scenario:
            # 简化的偏度调整
            percentile_95 = np.percentile(returns, 95)
            percentile_5 = np.percentile(returns, 5)
            adjustment = (stressed_returns - np.mean(stressed_returns)) * scenario['skew_adjustment']
            stressed_returns += adjustment
        
        return stressed_returns
    
    async def calculate_portfolio_cvar(self,
                                     portfolio_id: str,
                                     confidence_level: float = 0.95,
                                     lookback_days: int = 250) -> PortfolioRisk:
        """
        计算组合CVaR风险指标
        
        Args:
            portfolio_id: 组合ID
            confidence_level: 置信水平
            lookback_days: 历史数据天数
            
        Returns:
            PortfolioRisk对象
        """
        try:
            # 这里应该从数据服务获取组合数据
            # 模拟实现，实际应该调用数据服务
            portfolio_returns = np.random.normal(-0.001, 0.02, lookback_days)
            
            # 计算CVaR
            cvar_result = await self.calculate_cvar(
                portfolio_returns, confidence_level, CVarMethod.HISTORICAL
            )
            
            # 计算其他风险指标
            volatility = np.std(portfolio_returns, ddof=1) * np.sqrt(252)
            sharpe_ratio = np.mean(portfolio_returns) / np.std(portfolio_returns, ddof=1) * np.sqrt(252)
            max_drawdown = self._calculate_max_drawdown(portfolio_returns)
            
            return PortfolioRisk(
                portfolio_id=portfolio_id,
                var_1d=cvar_result.var_value,
                cvar_1d=cvar_result.cvar_value,
                volatility=volatility,
                sharpe_ratio=sharpe_ratio,
                max_drawdown=max_drawdown,
                beta=1.0,  # 简化假设
                tracking_error=0.02,  # 简化假设
                information_ratio=0.5,  # 简化假设
                calculation_time=datetime.now()
            )
            
        except Exception as e:
            self.logger.error(f"组合CVaR计算失败: {e}")
            raise
    
    def _calculate_max_drawdown(self, returns: np.ndarray) -> float:
        """计算最大回撤"""
        cumulative_returns = np.cumprod(1 + returns)
        running_max = np.maximum.accumulate(cumulative_returns)
        drawdown = (cumulative_returns - running_max) / running_max
        return float(np.min(drawdown))
    
    async def calculate_spectral_risk(self,
                                    returns: np.ndarray,
                                    risk_aversion: float = 2.0) -> float:
        """
        计算光谱风险测度
        
        光谱风险测度是CVaR的一般化形式
        使用指数权重函数
        """
        try:
            # 排序收益率
            sorted_returns = np.sort(returns)
            n = len(sorted_returns)
            
            # 指数权重函数
            weights = np.exp(-risk_aversion * np.arange(1, n+1) / n)
            weights = weights / np.sum(weights)  # 归一化
            
            # 计算光谱风险测度
            spectral_risk = np.sum(weights * sorted_returns)
            
            return float(spectral_risk)
            
        except Exception as e:
            self.logger.error(f"光谱风险计算失败: {e}")
            raise
    
    async def optimize_cvar(self,
                          expected_returns: np.ndarray,
                          covariance_matrix: np.ndarray,
                          confidence_level: float = 0.95,
                          max_weight: float = 0.1) -> Dict[str, Any]:
        """
        CVaR优化组合
        
        最小化组合CVaR的资产权重优化
        """
        try:
            n_assets = len(expected_returns)
            
            def objective(weights):
                """目标函数：最小化CVaR"""
                portfolio_return = np.dot(weights, expected_returns)
                portfolio_vol = np.sqrt(np.dot(weights, np.dot(covariance_matrix, weights)))
                
                # 假设正态分布计算CVaR
                alpha = 1 - confidence_level
                z_score = stats.norm.ppf(alpha)
                var = portfolio_return + portfolio_vol * z_score
                cvar = portfolio_return - portfolio_vol * stats.norm.pdf(z_score) / alpha
                
                return -cvar  # 最小化负CVaR等于最大化CVaR
            
            # 约束条件
            constraints = [
                {'type': 'eq', 'fun': lambda w: np.sum(w) - 1},  # 权重和为1
                {'type': 'ineq', 'fun': lambda w: max_weight - np.max(w)}  # 最大权重限制
            ]
            
            # 权重边界
            bounds = [(0, max_weight) for _ in range(n_assets)]
            
            # 初始权重
            initial_weights = np.ones(n_assets) / n_assets
            
            # 优化求解
            result = minimize(
                objective,
                initial_weights,
                method='SLSQP',
                bounds=bounds,
                constraints=constraints
            )
            
            optimal_weights = result.x
            optimal_cvar = -result.fun
            
            return {
                'optimal_weights': optimal_weights.tolist(),
                'optimal_cvar': optimal_cvar,
                'optimization_success': result.success,
                'optimization_message': result.message
            }
            
        except Exception as e:
            self.logger.error(f"CVaR优化失败: {e}")
            raise
    
    def _validate_and_convert_returns(self, returns: Union[np.ndarray, pd.Series, List[float]]) -> np.ndarray:
        """验证和转换收益率数据"""
        if isinstance(returns, list):
            returns_array = np.array(returns)
        elif isinstance(returns, pd.Series):
            returns_array = returns.values
        elif isinstance(returns, np.ndarray):
            returns_array = returns
        else:
            raise ValueError("收益率数据格式不支持")
        
        # 移除NaN值
        returns_array = returns_array[~np.isnan(returns_array)]
        
        if len(returns_array) < 30:
            raise ValueError("收益率数据不足，至少需要30个观测值")
        
        return returns_array
    
    async def get_health_status(self) -> Dict[str, Any]:
        """获取计算器健康状态"""
        return {
            'status': 'healthy',
            'cache_size': len(self._cache),
            'cache_ttl': self._cache_ttl,
            'supported_methods': [method.value for method in CVarMethod],
            'last_calculation': max([entry['timestamp'] for entry in self._cache.values()]) if self._cache else None
        }
    
    async def clear_cache(self):
        """清空缓存"""
        self._cache.clear()
        self.logger.info("CVaR计算器缓存已清空")