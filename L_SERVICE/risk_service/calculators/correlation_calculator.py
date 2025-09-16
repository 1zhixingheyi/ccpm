"""
相关性计算器
实现各种相关性度量和分析方法
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Any, Tuple
from datetime import datetime, timedelta
import asyncio
from dataclasses import dataclass
from enum import Enum
import logging
from scipy import stats
from scipy.stats import spearmanr, kendalltau
from sklearn.feature_selection import mutual_info_regression
import warnings
warnings.filterwarnings('ignore')


class CorrelationMethod(Enum):
    """相关性计算方法"""
    PEARSON = "pearson"
    SPEARMAN = "spearman"
    KENDALL = "kendall"
    PARTIAL = "partial"
    ROLLING = "rolling"
    DYNAMIC = "dynamic"
    MUTUAL_INFO = "mutual_info"
    DISTANCE = "distance"


@dataclass
class CorrelationResult:
    """相关性计算结果"""
    correlation_matrix: np.ndarray
    method: str
    significance_matrix: Optional[np.ndarray] = None
    p_values_matrix: Optional[np.ndarray] = None
    confidence_intervals: Optional[Dict[str, np.ndarray]] = None
    calculation_date: datetime = None
    asset_names: Optional[List[str]] = None
    
    def __post_init__(self):
        if self.calculation_date is None:
            self.calculation_date = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'correlation_matrix': self.correlation_matrix.tolist(),
            'method': self.method,
            'significance_matrix': self.significance_matrix.tolist() if self.significance_matrix is not None else None,
            'p_values_matrix': self.p_values_matrix.tolist() if self.p_values_matrix is not None else None,
            'calculation_date': self.calculation_date.isoformat(),
            'asset_names': self.asset_names
        }
    
    def get_correlation(self, asset1: str, asset2: str) -> float:
        """获取两个资产间的相关性"""
        if self.asset_names is None:
            raise ValueError("资产名称未设置，无法查询特定资产相关性")
        
        idx1 = self.asset_names.index(asset1)
        idx2 = self.asset_names.index(asset2)
        return float(self.correlation_matrix[idx1, idx2])


@dataclass
class CorrelationBreakdown:
    """相关性结构分解"""
    systematic_correlation: float  # 系统性相关性
    idiosyncratic_correlation: float  # 特质相关性
    time_varying_correlation: np.ndarray  # 时变相关性
    regime_correlations: Dict[str, float]  # 不同市场状态下的相关性


class CorrelationCalculator:
    """
    相关性计算器
    
    实现多种相关性度量方法，支持静态和动态相关性分析
    用于投资组合风险管理和资产配置优化
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._cache = {}
        self._cache_ttl = 600  # 10分钟缓存
    
    async def calculate_correlation_matrix(self,
                                         returns_data: Union[pd.DataFrame, Dict[str, np.ndarray]],
                                         method: CorrelationMethod = CorrelationMethod.PEARSON,
                                         **kwargs) -> CorrelationResult:
        """
        计算相关性矩阵
        
        Args:
            returns_data: 收益率数据，DataFrame或字典格式
            method: 相关性计算方法
            **kwargs: 方法特定参数
            
        Returns:
            CorrelationResult: 相关性计算结果
        """
        try:
            # 数据预处理
            returns_df = self._validate_and_convert_data(returns_data)
            
            # 生成缓存键
            cache_key = f"corr_{hash(str(returns_df.values.tobytes()))}_{method.value}_{str(kwargs)}"
            
            # 检查缓存
            if cache_key in self._cache:
                cache_entry = self._cache[cache_key]
                if datetime.now() - cache_entry['timestamp'] < timedelta(seconds=self._cache_ttl):
                    return cache_entry['result']
            
            # 根据方法计算相关性
            if method == CorrelationMethod.PEARSON:
                result = await self._calculate_pearson_correlation(returns_df, **kwargs)
            elif method == CorrelationMethod.SPEARMAN:
                result = await self._calculate_spearman_correlation(returns_df, **kwargs)
            elif method == CorrelationMethod.KENDALL:
                result = await self._calculate_kendall_correlation(returns_df, **kwargs)
            elif method == CorrelationMethod.PARTIAL:
                result = await self._calculate_partial_correlation(returns_df, **kwargs)
            elif method == CorrelationMethod.ROLLING:
                result = await self._calculate_rolling_correlation(returns_df, **kwargs)
            elif method == CorrelationMethod.DYNAMIC:
                result = await self._calculate_dynamic_correlation(returns_df, **kwargs)
            elif method == CorrelationMethod.MUTUAL_INFO:
                result = await self._calculate_mutual_info_correlation(returns_df, **kwargs)
            elif method == CorrelationMethod.DISTANCE:
                result = await self._calculate_distance_correlation(returns_df, **kwargs)
            else:
                raise ValueError(f"不支持的相关性计算方法: {method}")
            
            # 设置资产名称
            result.asset_names = list(returns_df.columns)
            
            # 缓存结果
            self._cache[cache_key] = {
                'result': result,
                'timestamp': datetime.now()
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"相关性计算失败: {e}")
            raise
    
    async def _calculate_pearson_correlation(self, returns_df: pd.DataFrame, **kwargs) -> CorrelationResult:
        """计算皮尔逊相关系数"""
        # 计算相关性矩阵
        corr_matrix = returns_df.corr(method='pearson').values
        
        # 计算显著性检验
        n_obs = len(returns_df)
        p_values = np.zeros_like(corr_matrix)
        
        for i in range(corr_matrix.shape[0]):
            for j in range(corr_matrix.shape[1]):
                if i != j:
                    r = corr_matrix[i, j]
                    # t统计量
                    t_stat = r * np.sqrt((n_obs - 2) / (1 - r**2))
                    p_values[i, j] = 2 * (1 - stats.t.cdf(abs(t_stat), n_obs - 2))
                else:
                    p_values[i, j] = 0
        
        # 显著性矩阵（p < 0.05为显著）
        significance_matrix = (p_values < 0.05).astype(int)
        
        return CorrelationResult(
            correlation_matrix=corr_matrix,
            method="pearson",
            significance_matrix=significance_matrix,
            p_values_matrix=p_values
        )
    
    async def _calculate_spearman_correlation(self, returns_df: pd.DataFrame, **kwargs) -> CorrelationResult:
        """计算斯皮尔曼等级相关系数"""
        corr_matrix = returns_df.corr(method='spearman').values
        
        # 计算p值
        n_assets = returns_df.shape[1]
        p_values = np.zeros((n_assets, n_assets))
        
        for i in range(n_assets):
            for j in range(i+1, n_assets):
                _, p_val = spearmanr(returns_df.iloc[:, i], returns_df.iloc[:, j])
                p_values[i, j] = p_values[j, i] = p_val
        
        significance_matrix = (p_values < 0.05).astype(int)
        
        return CorrelationResult(
            correlation_matrix=corr_matrix,
            method="spearman",
            significance_matrix=significance_matrix,
            p_values_matrix=p_values
        )
    
    async def _calculate_kendall_correlation(self, returns_df: pd.DataFrame, **kwargs) -> CorrelationResult:
        """计算肯德尔τ相关系数"""
        n_assets = returns_df.shape[1]
        corr_matrix = np.zeros((n_assets, n_assets))
        p_values = np.zeros((n_assets, n_assets))
        
        for i in range(n_assets):
            for j in range(n_assets):
                if i == j:
                    corr_matrix[i, j] = 1.0
                else:
                    tau, p_val = kendalltau(returns_df.iloc[:, i], returns_df.iloc[:, j])
                    corr_matrix[i, j] = tau
                    p_values[i, j] = p_val
        
        significance_matrix = (p_values < 0.05).astype(int)
        
        return CorrelationResult(
            correlation_matrix=corr_matrix,
            method="kendall",
            significance_matrix=significance_matrix,
            p_values_matrix=p_values
        )
    
    async def _calculate_partial_correlation(self, returns_df: pd.DataFrame, **kwargs) -> CorrelationResult:
        """计算偏相关系数"""
        # 使用逆协方差矩阵计算偏相关
        cov_matrix = returns_df.cov().values
        
        # 添加小量避免奇异矩阵
        regularization = kwargs.get('regularization', 1e-6)
        cov_matrix += np.eye(cov_matrix.shape[0]) * regularization
        
        # 计算精度矩阵（协方差矩阵的逆）
        precision_matrix = np.linalg.inv(cov_matrix)
        
        # 从精度矩阵计算偏相关
        n_assets = precision_matrix.shape[0]
        partial_corr = np.zeros((n_assets, n_assets))
        
        for i in range(n_assets):
            for j in range(n_assets):
                if i == j:
                    partial_corr[i, j] = 1.0
                else:
                    partial_corr[i, j] = -precision_matrix[i, j] / np.sqrt(
                        precision_matrix[i, i] * precision_matrix[j, j]
                    )
        
        return CorrelationResult(
            correlation_matrix=partial_corr,
            method="partial"
        )
    
    async def _calculate_rolling_correlation(self, returns_df: pd.DataFrame, **kwargs) -> CorrelationResult:
        """计算滚动相关性"""
        window = kwargs.get('window', 60)
        
        # 对于多资产，计算第一资产与其他资产的滚动相关性
        base_asset = returns_df.columns[0]
        n_assets = len(returns_df.columns)
        n_periods = len(returns_df) - window + 1
        
        rolling_correlations = np.zeros((n_periods, n_assets))
        
        for i in range(n_periods):
            window_data = returns_df.iloc[i:i+window]
            for j, asset in enumerate(returns_df.columns):
                if asset == base_asset:
                    rolling_correlations[i, j] = 1.0
                else:
                    rolling_correlations[i, j] = window_data[base_asset].corr(window_data[asset])
        
        # 返回最后一期的相关性作为当前相关性
        latest_correlations = np.zeros((n_assets, n_assets))
        for i in range(n_assets):
            for j in range(n_assets):
                if i == j:
                    latest_correlations[i, j] = 1.0
                elif j == 0:  # 基准资产
                    latest_correlations[i, j] = rolling_correlations[-1, i]
                elif i == 0:  # 基准资产
                    latest_correlations[i, j] = rolling_correlations[-1, j]
                else:
                    # 其他资产间的相关性使用当前窗口计算
                    window_data = returns_df.iloc[-window:]
                    latest_correlations[i, j] = window_data.iloc[:, i].corr(window_data.iloc[:, j])
        
        return CorrelationResult(
            correlation_matrix=latest_correlations,
            method="rolling"
        )
    
    async def _calculate_dynamic_correlation(self, returns_df: pd.DataFrame, **kwargs) -> CorrelationResult:
        """计算动态条件相关性 (DCC-GARCH模型)"""
        # 简化的DCC实现
        # 实际应用中应该使用专业的GARCH库如arch
        
        # 第一步：单变量GARCH建模（简化）
        standardized_returns = (returns_df - returns_df.mean()) / returns_df.std()
        
        # 第二步：计算动态相关性（简化为指数加权）
        lambda_param = kwargs.get('lambda', 0.94)
        
        # 初始相关性矩阵
        initial_corr = standardized_returns.corr().values
        
        # 简化的动态相关性更新（实际应该使用DCC方程）
        n_obs = len(standardized_returns)
        weights = np.array([(lambda_param ** i) for i in range(n_obs-1, -1, -1)])
        weights = weights / np.sum(weights)
        
        # 加权相关性
        n_assets = standardized_returns.shape[1]
        dynamic_corr = np.zeros((n_assets, n_assets))
        
        for i in range(n_assets):
            for j in range(n_assets):
                if i == j:
                    dynamic_corr[i, j] = 1.0
                else:
                    # 指数加权协方差
                    weighted_cov = np.sum(weights * standardized_returns.iloc[:, i] * standardized_returns.iloc[:, j])
                    weighted_var_i = np.sum(weights * standardized_returns.iloc[:, i] ** 2)
                    weighted_var_j = np.sum(weights * standardized_returns.iloc[:, j] ** 2)
                    dynamic_corr[i, j] = weighted_cov / np.sqrt(weighted_var_i * weighted_var_j)
        
        return CorrelationResult(
            correlation_matrix=dynamic_corr,
            method="dynamic"
        )
    
    async def _calculate_mutual_info_correlation(self, returns_df: pd.DataFrame, **kwargs) -> CorrelationResult:
        """计算互信息相关性"""
        n_assets = returns_df.shape[1]
        mi_matrix = np.zeros((n_assets, n_assets))
        
        for i in range(n_assets):
            for j in range(n_assets):
                if i == j:
                    mi_matrix[i, j] = 1.0
                else:
                    # 计算互信息
                    mi_score = mutual_info_regression(
                        returns_df.iloc[:, i].values.reshape(-1, 1),
                        returns_df.iloc[:, j].values
                    )[0]
                    
                    # 归一化互信息
                    h_i = self._calculate_entropy(returns_df.iloc[:, i])
                    h_j = self._calculate_entropy(returns_df.iloc[:, j])
                    normalized_mi = 2 * mi_score / (h_i + h_j) if (h_i + h_j) > 0 else 0
                    
                    mi_matrix[i, j] = normalized_mi
        
        return CorrelationResult(
            correlation_matrix=mi_matrix,
            method="mutual_info"
        )
    
    async def _calculate_distance_correlation(self, returns_df: pd.DataFrame, **kwargs) -> CorrelationResult:
        """计算距离相关性"""
        n_assets = returns_df.shape[1]
        distance_corr_matrix = np.zeros((n_assets, n_assets))
        
        for i in range(n_assets):
            for j in range(n_assets):
                if i == j:
                    distance_corr_matrix[i, j] = 1.0
                else:
                    # 计算距离相关性
                    dc = self._distance_correlation(
                        returns_df.iloc[:, i].values,
                        returns_df.iloc[:, j].values
                    )
                    distance_corr_matrix[i, j] = dc
        
        return CorrelationResult(
            correlation_matrix=distance_corr_matrix,
            method="distance"
        )
    
    def _distance_correlation(self, x: np.ndarray, y: np.ndarray) -> float:
        """计算两个变量的距离相关性"""
        def _distance_matrix(z):
            """计算距离矩阵"""
            z = z.reshape(-1, 1) if z.ndim == 1 else z
            n = len(z)
            dist_matrix = np.zeros((n, n))
            for i in range(n):
                for j in range(n):
                    dist_matrix[i, j] = np.linalg.norm(z[i] - z[j])
            return dist_matrix
        
        def _double_center(matrix):
            """双中心化矩阵"""
            n = matrix.shape[0]
            row_means = np.mean(matrix, axis=1, keepdims=True)
            col_means = np.mean(matrix, axis=0, keepdims=True)
            total_mean = np.mean(matrix)
            return matrix - row_means - col_means + total_mean
        
        # 计算距离矩阵
        dist_x = _distance_matrix(x)
        dist_y = _distance_matrix(y)
        
        # 双中心化
        a = _double_center(dist_x)
        b = _double_center(dist_y)
        
        # 计算距离协方差和距离方差
        n = len(x)
        dcov_xy = np.sqrt(np.sum(a * b) / (n * n))
        dcov_xx = np.sqrt(np.sum(a * a) / (n * n))
        dcov_yy = np.sqrt(np.sum(b * b) / (n * n))
        
        # 距离相关性
        if dcov_xx > 0 and dcov_yy > 0:
            dcorr = dcov_xy / np.sqrt(dcov_xx * dcov_yy)
        else:
            dcorr = 0
        
        return float(dcorr)
    
    def _calculate_entropy(self, data: pd.Series, bins: int = 10) -> float:
        """计算信息熵"""
        # 离散化数据
        hist, _ = np.histogram(data, bins=bins)
        hist = hist / np.sum(hist)  # 归一化
        
        # 计算熵
        entropy = -np.sum(hist * np.log2(hist + 1e-10))  # 避免log(0)
        return float(entropy)
    
    async def calculate_regime_correlation(self,
                                         returns_df: pd.DataFrame,
                                         regime_indicator: Optional[pd.Series] = None) -> Dict[str, CorrelationResult]:
        """
        计算不同市场状态下的相关性
        
        Args:
            returns_df: 收益率数据
            regime_indicator: 市场状态指标，如果为None则自动识别
            
        Returns:
            各市场状态下的相关性结果字典
        """
        try:
            if regime_indicator is None:
                # 自动识别市场状态（基于波动率）
                volatility = returns_df.std(axis=1)
                vol_quantiles = volatility.quantile([0.33, 0.67])
                
                regime_indicator = pd.Series(index=returns_df.index)
                regime_indicator[volatility <= vol_quantiles.iloc[0]] = 'low_vol'
                regime_indicator[(volatility > vol_quantiles.iloc[0]) & 
                               (volatility <= vol_quantiles.iloc[1])] = 'medium_vol'
                regime_indicator[volatility > vol_quantiles.iloc[1]] = 'high_vol'
            
            regime_correlations = {}
            
            for regime in regime_indicator.unique():
                if pd.isna(regime):
                    continue
                    
                regime_mask = regime_indicator == regime
                regime_returns = returns_df[regime_mask]
                
                if len(regime_returns) >= 30:  # 确保有足够数据
                    corr_result = await self._calculate_pearson_correlation(regime_returns)
                    regime_correlations[str(regime)] = corr_result
            
            return regime_correlations
            
        except Exception as e:
            self.logger.error(f"市场状态相关性计算失败: {e}")
            raise
    
    async def calculate_correlation_breakdown(self,
                                            returns_df: pd.DataFrame,
                                            market_returns: Optional[pd.Series] = None) -> CorrelationBreakdown:
        """
        相关性结构分解
        
        将相关性分解为系统性和特质性成分
        """
        try:
            if market_returns is None:
                # 使用等权重指数作为市场代理
                market_returns = returns_df.mean(axis=1)
            
            n_assets = returns_df.shape[1]
            
            # 计算与市场的相关性（系统性成分）
            systematic_correlations = []
            for col in returns_df.columns:
                sys_corr = returns_df[col].corr(market_returns)
                systematic_correlations.append(sys_corr)
            
            # 计算残差相关性（特质性成分）
            residual_returns = pd.DataFrame(index=returns_df.index)
            for col in returns_df.columns:
                # 简单线性回归去除系统性成分
                beta = np.cov(returns_df[col], market_returns)[0, 1] / np.var(market_returns)
                residual_returns[col] = returns_df[col] - beta * market_returns
            
            idiosyncratic_corr_matrix = residual_returns.corr().values
            
            # 时变相关性（简化实现）
            window = 60
            time_varying_corr = []
            for i in range(window, len(returns_df)):
                window_data = returns_df.iloc[i-window:i]
                avg_corr = window_data.corr().values[np.triu_indices(n_assets, k=1)].mean()
                time_varying_corr.append(avg_corr)
            
            return CorrelationBreakdown(
                systematic_correlation=np.mean(systematic_correlations),
                idiosyncratic_correlation=np.mean(idiosyncratic_corr_matrix[np.triu_indices(n_assets, k=1)]),
                time_varying_correlation=np.array(time_varying_corr),
                regime_correlations={}  # 简化实现
            )
            
        except Exception as e:
            self.logger.error(f"相关性分解失败: {e}")
            raise
    
    async def detect_correlation_changes(self,
                                       returns_df: pd.DataFrame,
                                       window_size: int = 60,
                                       threshold: float = 0.1) -> Dict[str, Any]:
        """
        检测相关性结构变化
        
        Args:
            returns_df: 收益率数据
            window_size: 滚动窗口大小
            threshold: 变化阈值
            
        Returns:
            相关性变化检测结果
        """
        try:
            n_periods = len(returns_df) - window_size + 1
            correlation_changes = []
            
            # 计算滚动相关性
            for i in range(1, n_periods):
                # 前一窗口相关性
                prev_window = returns_df.iloc[i-1:i-1+window_size]
                prev_corr = prev_window.corr().values
                
                # 当前窗口相关性
                curr_window = returns_df.iloc[i:i+window_size]
                curr_corr = curr_window.corr().values
                
                # 计算相关性变化
                corr_change = np.abs(curr_corr - prev_corr)
                max_change = np.max(corr_change[np.triu_indices(len(curr_corr), k=1)])
                
                if max_change > threshold:
                    correlation_changes.append({
                        'date_index': i + window_size - 1,
                        'max_correlation_change': max_change,
                        'correlation_matrix': curr_corr,
                        'change_matrix': corr_change
                    })
            
            return {
                'correlation_changes': correlation_changes,
                'change_count': len(correlation_changes),
                'detection_threshold': threshold,
                'analysis_period': f"{window_size}天滚动窗口"
            }
            
        except Exception as e:
            self.logger.error(f"相关性变化检测失败: {e}")
            raise
    
    async def calculate_portfolio_correlation_risk(self,
                                                 portfolio_weights: np.ndarray,
                                                 correlation_matrix: np.ndarray) -> Dict[str, float]:
        """
        计算组合的相关性风险指标
        
        Args:
            portfolio_weights: 组合权重向量
            correlation_matrix: 相关性矩阵
            
        Returns:
            相关性风险指标字典
        """
        try:
            # 平均相关性
            n_assets = len(portfolio_weights)
            off_diagonal_corr = correlation_matrix[np.triu_indices(n_assets, k=1)]
            average_correlation = np.mean(off_diagonal_corr)
            
            # 加权平均相关性
            weighted_corr_sum = 0
            weight_sum = 0
            for i in range(n_assets):
                for j in range(i+1, n_assets):
                    weight_ij = portfolio_weights[i] * portfolio_weights[j]
                    weighted_corr_sum += weight_ij * correlation_matrix[i, j]
                    weight_sum += weight_ij
            
            weighted_average_correlation = weighted_corr_sum / weight_sum if weight_sum > 0 else 0
            
            # 最大相关性
            max_correlation = np.max(off_diagonal_corr)
            
            # 最小相关性
            min_correlation = np.min(off_diagonal_corr)
            
            # 相关性集中度（类似赫芬达尔指数）
            correlation_concentration = np.sum(off_diagonal_corr ** 2) / len(off_diagonal_corr)
            
            # 系统性风险度量
            portfolio_corr_vector = correlation_matrix @ portfolio_weights
            systematic_risk = np.dot(portfolio_weights, portfolio_corr_vector)
            
            return {
                'average_correlation': float(average_correlation),
                'weighted_average_correlation': float(weighted_average_correlation),
                'max_correlation': float(max_correlation),
                'min_correlation': float(min_correlation),
                'correlation_concentration': float(correlation_concentration),
                'systematic_risk_measure': float(systematic_risk)
            }
            
        except Exception as e:
            self.logger.error(f"组合相关性风险计算失败: {e}")
            raise
    
    async def optimize_correlation_structure(self,
                                           target_correlation: float = 0.3,
                                           returns_df: pd.DataFrame = None) -> Dict[str, Any]:
        """
        优化相关性结构
        
        寻找满足目标平均相关性的资产组合
        """
        try:
            if returns_df is None:
                raise ValueError("需要提供收益率数据")
            
            # 计算当前相关性矩阵
            current_corr = returns_df.corr().values
            n_assets = current_corr.shape[0]
            
            # 相关性优化算法（简化版本）
            from scipy.optimize import minimize
            
            def objective(weights):
                """目标函数：使平均相关性接近目标值"""
                weights = weights / np.sum(weights)  # 归一化
                
                # 计算加权平均相关性
                weighted_corr_sum = 0
                weight_sum = 0
                for i in range(n_assets):
                    for j in range(i+1, n_assets):
                        weight_ij = weights[i] * weights[j]
                        weighted_corr_sum += weight_ij * current_corr[i, j]
                        weight_sum += weight_ij
                
                avg_corr = weighted_corr_sum / weight_sum if weight_sum > 0 else 0
                return (avg_corr - target_correlation) ** 2
            
            # 约束条件
            constraints = [
                {'type': 'eq', 'fun': lambda w: np.sum(w) - 1},  # 权重和为1
                {'type': 'ineq', 'fun': lambda w: w}  # 权重非负
            ]
            
            # 初始权重
            initial_weights = np.ones(n_assets) / n_assets
            bounds = [(0, 1) for _ in range(n_assets)]
            
            # 优化
            result = minimize(
                objective,
                initial_weights,
                method='SLSQP',
                bounds=bounds,
                constraints=constraints
            )
            
            optimal_weights = result.x / np.sum(result.x)
            
            return {
                'optimal_weights': optimal_weights.tolist(),
                'achieved_correlation': self._calculate_weighted_correlation(optimal_weights, current_corr),
                'target_correlation': target_correlation,
                'optimization_success': result.success
            }
            
        except Exception as e:
            self.logger.error(f"相关性结构优化失败: {e}")
            raise
    
    def _calculate_weighted_correlation(self, weights: np.ndarray, corr_matrix: np.ndarray) -> float:
        """计算加权平均相关性"""
        n_assets = len(weights)
        weighted_corr_sum = 0
        weight_sum = 0
        
        for i in range(n_assets):
            for j in range(i+1, n_assets):
                weight_ij = weights[i] * weights[j]
                weighted_corr_sum += weight_ij * corr_matrix[i, j]
                weight_sum += weight_ij
        
        return weighted_corr_sum / weight_sum if weight_sum > 0 else 0
    
    def _validate_and_convert_data(self, data: Union[pd.DataFrame, Dict[str, np.ndarray]]) -> pd.DataFrame:
        """验证和转换数据格式"""
        if isinstance(data, dict):
            # 转换字典为DataFrame
            df = pd.DataFrame(data)
        elif isinstance(data, pd.DataFrame):
            df = data.copy()
        else:
            raise ValueError("不支持的数据格式，请使用DataFrame或字典")
        
        # 移除包含NaN的行
        df = df.dropna()
        
        if len(df) < 30:
            raise ValueError("数据不足，至少需要30个观测值")
        
        if df.shape[1] < 2:
            raise ValueError("至少需要2个资产的数据计算相关性")
        
        return df
    
    async def get_correlation_statistics(self, correlation_matrix: np.ndarray) -> Dict[str, float]:
        """获取相关性矩阵的统计特性"""
        try:
            # 提取上三角相关系数（排除对角线）
            n_assets = correlation_matrix.shape[0]
            upper_tri_indices = np.triu_indices(n_assets, k=1)
            correlations = correlation_matrix[upper_tri_indices]
            
            return {
                'mean_correlation': float(np.mean(correlations)),
                'median_correlation': float(np.median(correlations)),
                'std_correlation': float(np.std(correlations)),
                'max_correlation': float(np.max(correlations)),
                'min_correlation': float(np.min(correlations)),
                'q25_correlation': float(np.percentile(correlations, 25)),
                'q75_correlation': float(np.percentile(correlations, 75)),
                'positive_correlation_pct': float(np.mean(correlations > 0) * 100),
                'high_correlation_pct': float(np.mean(correlations > 0.7) * 100)
            }
            
        except Exception as e:
            self.logger.error(f"相关性统计计算失败: {e}")
            raise
    
    async def get_health_status(self) -> Dict[str, Any]:
        """获取计算器健康状态"""
        return {
            'status': 'healthy',
            'cache_size': len(self._cache),
            'cache_ttl': self._cache_ttl,
            'supported_methods': [method.value for method in CorrelationMethod],
            'last_calculation': max([entry['timestamp'] for entry in self._cache.values()]) if self._cache else None
        }
    
    async def clear_cache(self):
        """清空缓存"""
        self._cache.clear()
        self.logger.info("相关性计算器缓存已清空")