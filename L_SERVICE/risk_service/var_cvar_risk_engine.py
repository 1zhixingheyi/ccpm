"""
VaR/CVaR风险测量引擎

Author: lianghuakaifa_v2 开发团队
Created: 2025-08-31
Version: v1.0

功能说明:
- 历史模拟法VaR计算
- 蒙特卡洛模拟VaR
- 参数化方法VaR
- CVaR (条件风险价值) 计算
- 压力测试和情景分析
- 风险限额监控和预警

依赖:
- scipy: 统计分布和数值计算
- numpy: 数值计算
- pandas: 数据处理
- numba: 高性能计算优化
"""

import asyncio
import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import json

# 科学计算库
from scipy import stats
from scipy.optimize import minimize
import numba as nb
from numba import jit, prange

# 项目内部依赖
from shared.models.base import DataResponse, ErrorResponse
from shared.models.risk_models import (
    VaRRequest, VaRResult, CVaRResult, StressTestRequest, 
    StressTestResult, RiskMetrics, PortfolioVaR
)
from shared.utils.async_cache import cached
from shared.utils.performance import performance_monitor


class VaRMethod(Enum):
    """VaR计算方法枚举"""
    HISTORICAL_SIMULATION = "历史模拟法"
    MONTE_CARLO = "蒙特卡洛模拟"
    PARAMETRIC = "参数化方法"
    FILTERED_HISTORICAL = "过滤历史模拟法"


class DistributionType(Enum):
    """分布类型枚举"""
    NORMAL = "正态分布"
    T_DISTRIBUTION = "T分布"
    SKEWED_T = "偏斜T分布"
    GENERALIZED_ERROR = "广义误差分布"


@dataclass
class RiskConfiguration:
    """风险计算配置"""
    confidence_levels: List[float] = field(default_factory=lambda: [0.95, 0.99, 0.995])
    holding_periods: List[int] = field(default_factory=lambda: [1, 5, 10])  # 持有期(天)
    lookback_periods: List[int] = field(default_factory=lambda: [252, 500, 1000])  # 回望期(天)
    monte_carlo_simulations: int = 10000
    stress_scenarios: List[str] = field(default_factory=lambda: [
        "2008金融危机", "2015股灾", "2018贸易战", "2020疫情冲击", "2022俄乌冲突"
    ])
    
    # 风险限额配置
    portfolio_var_limit: float = 0.02  # 组合VaR限额 (2%)
    single_asset_var_limit: float = 0.005  # 单一资产VaR限额 (0.5%)
    sector_var_limit: float = 0.01  # 行业VaR限额 (1%)


@dataclass
class StressScenario:
    """压力测试场景"""
    name: str
    description: str
    market_shocks: Dict[str, float]  # 资产类别 -> 冲击幅度
    correlation_shocks: Dict[Tuple[str, str], float]  # 相关性冲击
    volatility_multiplier: float = 1.5  # 波动率放大倍数


class VaRCVaRRiskEngine:
    """VaR/CVaR风险测量引擎"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.config = RiskConfiguration()
        
        # 性能监控器
        self.performance_monitor = performance_monitor
        
        # 缓存管理
        self._var_cache = {}
        self._cvar_cache = {}
        
        # 预定义压力测试场景
        self.stress_scenarios = self._initialize_stress_scenarios()
        
        self.logger.info("VaR/CVaR风险测量引擎初始化完成")
    
    def _initialize_stress_scenarios(self) -> Dict[str, StressScenario]:
        """初始化压力测试场景"""
        scenarios = {
            "2008金融危机": StressScenario(
                name="2008金融危机",
                description="次贷危机引发的全球金融危机",
                market_shocks={
                    "股票": -0.40,  # 股票下跌40%
                    "债券": 0.15,   # 债券上涨15%
                    "商品": -0.30,  # 商品下跌30%
                    "外汇": 0.20    # 美元升值20%
                },
                correlation_shocks={
                    ("股票", "债券"): -0.1,  # 股债相关性下降
                    ("股票", "商品"): 0.3     # 股商相关性增强
                },
                volatility_multiplier=2.0
            ),
            
            "2015股灾": StressScenario(
                name="2015股灾",
                description="中国A股市场异常波动",
                market_shocks={
                    "股票": -0.45,  # A股暴跌45%
                    "债券": 0.05,   # 债券微涨
                    "商品": -0.20,  # 商品下跌20%
                },
                correlation_shocks={
                    ("股票", "债券"): -0.2
                },
                volatility_multiplier=3.0
            ),
            
            "2020疫情冲击": StressScenario(
                name="2020疫情冲击",
                description="新冠疫情引发的市场恐慌",
                market_shocks={
                    "股票": -0.35,  # 股票下跌35%
                    "债券": 0.10,   # 债券上涨10%
                    "商品": -0.40,  # 原油等商品暴跌
                },
                correlation_shocks={
                    ("股票", "债券"): -0.15
                },
                volatility_multiplier=2.5
            )
        }
        return scenarios
    
    @performance_monitor.monitor_execution
    async def calculate_historical_var(
        self, 
        returns: pd.DataFrame, 
        confidence_level: float = 0.95,
        holding_period: int = 1
    ) -> DataResponse:
        """
        历史模拟法计算VaR
        
        Args:
            returns: 收益率数据 (DataFrame)
            confidence_level: 置信水平
            holding_period: 持有期
        """
        try:
            self.logger.info(f"开始历史模拟法VaR计算 - 置信水平: {confidence_level}, 持有期: {holding_period}天")
            
            # 数据验证
            if returns.empty:
                return ErrorResponse(error="收益率数据为空")
            
            # 计算组合收益率(如果是多资产)
            if returns.shape[1] > 1:
                portfolio_returns = returns.mean(axis=1)  # 简单平均权重
            else:
                portfolio_returns = returns.iloc[:, 0]
            
            # 调整持有期
            if holding_period > 1:
                portfolio_returns = portfolio_returns * np.sqrt(holding_period)
            
            # 计算VaR
            var_value = np.percentile(portfolio_returns, (1 - confidence_level) * 100)
            
            # 计算CVaR
            cvar_returns = portfolio_returns[portfolio_returns <= var_value]
            cvar_value = cvar_returns.mean() if len(cvar_returns) > 0 else var_value
            
            # 统计信息
            stats_info = {
                "样本数量": len(portfolio_returns),
                "平均收益率": float(portfolio_returns.mean()),
                "收益率标准差": float(portfolio_returns.std()),
                "偏度": float(portfolio_returns.skew()),
                "峰度": float(portfolio_returns.kurtosis()),
                "最小值": float(portfolio_returns.min()),
                "最大值": float(portfolio_returns.max())
            }
            
            result = VaRResult(
                method=VaRMethod.HISTORICAL_SIMULATION.value,
                confidence_level=confidence_level,
                holding_period=holding_period,
                var_value=float(var_value),
                cvar_value=float(cvar_value),
                statistics=stats_info,
                calculation_date=datetime.now()
            )
            
            self.logger.info(f"历史模拟法VaR计算完成 - VaR: {var_value:.4f}, CVaR: {cvar_value:.4f}")
            return DataResponse(data=result)
            
        except Exception as e:
            self.logger.error(f"历史模拟法VaR计算失败: {str(e)}")
            return ErrorResponse(error=f"历史模拟法VaR计算失败: {str(e)}")
    
    @performance_monitor.monitor_execution
    async def calculate_monte_carlo_var(
        self, 
        returns: pd.DataFrame, 
        confidence_level: float = 0.95,
        holding_period: int = 1,
        num_simulations: int = 10000
    ) -> DataResponse:
        """
        蒙特卡洛模拟法计算VaR
        
        Args:
            returns: 历史收益率数据
            confidence_level: 置信水平
            holding_period: 持有期
            num_simulations: 模拟次数
        """
        try:
            self.logger.info(f"开始蒙特卡洛VaR计算 - 模拟次数: {num_simulations}")
            
            if returns.empty:
                return ErrorResponse(error="收益率数据为空")
            
            # 计算历史统计参数
            if returns.shape[1] > 1:
                portfolio_returns = returns.mean(axis=1)
            else:
                portfolio_returns = returns.iloc[:, 0]
            
            mean_return = portfolio_returns.mean()
            std_return = portfolio_returns.std()
            
            # 蒙特卡洛模拟
            simulated_returns = await self._monte_carlo_simulation(
                mean_return, std_return, holding_period, num_simulations
            )
            
            # 计算VaR和CVaR
            var_value = np.percentile(simulated_returns, (1 - confidence_level) * 100)
            cvar_returns = simulated_returns[simulated_returns <= var_value]
            cvar_value = cvar_returns.mean() if len(cvar_returns) > 0 else var_value
            
            # 统计信息
            stats_info = {
                "模拟次数": num_simulations,
                "历史平均收益率": float(mean_return),
                "历史收益率标准差": float(std_return),
                "模拟平均收益率": float(simulated_returns.mean()),
                "模拟收益率标准差": float(simulated_returns.std()),
                "模拟最小值": float(simulated_returns.min()),
                "模拟最大值": float(simulated_returns.max())
            }
            
            result = VaRResult(
                method=VaRMethod.MONTE_CARLO.value,
                confidence_level=confidence_level,
                holding_period=holding_period,
                var_value=float(var_value),
                cvar_value=float(cvar_value),
                statistics=stats_info,
                calculation_date=datetime.now()
            )
            
            self.logger.info(f"蒙特卡洛VaR计算完成 - VaR: {var_value:.4f}, CVaR: {cvar_value:.4f}")
            return DataResponse(data=result)
            
        except Exception as e:
            self.logger.error(f"蒙特卡洛VaR计算失败: {str(e)}")
            return ErrorResponse(error=f"蒙特卡洛VaR计算失败: {str(e)}")
    
    @jit(nopython=True)
    def _monte_carlo_simulation_numba(
        self, 
        mean: float, 
        std: float, 
        holding_period: int, 
        num_simulations: int
    ) -> np.ndarray:
        """
        Numba优化的蒙特卡洛模拟
        """
        # 生成随机数
        random_shocks = np.random.normal(0, 1, num_simulations)
        
        # 计算模拟收益率
        simulated_returns = mean * holding_period + std * np.sqrt(holding_period) * random_shocks
        
        return simulated_returns
    
    async def _monte_carlo_simulation(
        self, 
        mean: float, 
        std: float, 
        holding_period: int, 
        num_simulations: int
    ) -> np.ndarray:
        """蒙特卡洛模拟"""
        return await asyncio.get_event_loop().run_in_executor(
            None, 
            self._monte_carlo_simulation_numba,
            mean, std, holding_period, num_simulations
        )
    
    @performance_monitor.monitor_execution
    async def calculate_parametric_var(
        self, 
        returns: pd.DataFrame, 
        confidence_level: float = 0.95,
        holding_period: int = 1,
        distribution: DistributionType = DistributionType.NORMAL
    ) -> DataResponse:
        """
        参数化方法计算VaR
        
        Args:
            returns: 收益率数据
            confidence_level: 置信水平
            holding_period: 持有期
            distribution: 分布类型
        """
        try:
            self.logger.info(f"开始参数化VaR计算 - 分布: {distribution.value}")
            
            if returns.empty:
                return ErrorResponse(error="收益率数据为空")
            
            # 计算组合收益率
            if returns.shape[1] > 1:
                portfolio_returns = returns.mean(axis=1)
            else:
                portfolio_returns = returns.iloc[:, 0]
            
            # 估计分布参数
            dist_params = await self._estimate_distribution_parameters(
                portfolio_returns, distribution
            )
            
            # 计算VaR
            if distribution == DistributionType.NORMAL:
                var_value = await self._normal_var(
                    dist_params, confidence_level, holding_period
                )
            elif distribution == DistributionType.T_DISTRIBUTION:
                var_value = await self._t_distribution_var(
                    dist_params, confidence_level, holding_period
                )
            else:
                # 其他分布的实现
                var_value = await self._normal_var(
                    dist_params, confidence_level, holding_period
                )
            
            # 计算CVaR
            cvar_value = await self._parametric_cvar(
                dist_params, confidence_level, holding_period, distribution
            )
            
            # 统计信息
            stats_info = {
                "分布类型": distribution.value,
                "分布参数": dist_params,
                "样本数量": len(portfolio_returns),
                "拟合优度": await self._goodness_of_fit_test(portfolio_returns, distribution, dist_params)
            }
            
            result = VaRResult(
                method=VaRMethod.PARAMETRIC.value,
                confidence_level=confidence_level,
                holding_period=holding_period,
                var_value=float(var_value),
                cvar_value=float(cvar_value),
                statistics=stats_info,
                calculation_date=datetime.now()
            )
            
            self.logger.info(f"参数化VaR计算完成 - VaR: {var_value:.4f}, CVaR: {cvar_value:.4f}")
            return DataResponse(data=result)
            
        except Exception as e:
            self.logger.error(f"参数化VaR计算失败: {str(e)}")
            return ErrorResponse(error=f"参数化VaR计算失败: {str(e)}")
    
    async def _estimate_distribution_parameters(
        self, 
        returns: pd.Series, 
        distribution: DistributionType
    ) -> Dict[str, float]:
        """估计分布参数"""
        if distribution == DistributionType.NORMAL:
            return {
                "mean": float(returns.mean()),
                "std": float(returns.std())
            }
        elif distribution == DistributionType.T_DISTRIBUTION:
            # 使用最大似然估计
            params = stats.t.fit(returns)
            return {
                "df": float(params[0]),      # 自由度
                "loc": float(params[1]),     # 位置参数
                "scale": float(params[2])    # 尺度参数
            }
        else:
            # 默认正态分布
            return {
                "mean": float(returns.mean()),
                "std": float(returns.std())
            }
    
    async def _normal_var(
        self, 
        params: Dict[str, float], 
        confidence_level: float, 
        holding_period: int
    ) -> float:
        """正态分布VaR计算"""
        mean = params["mean"]
        std = params["std"]
        
        # 标准正态分布的分位数
        z_score = stats.norm.ppf(1 - confidence_level)
        
        # 调整持有期
        period_mean = mean * holding_period
        period_std = std * np.sqrt(holding_period)
        
        # VaR = μ + σ * z
        var_value = period_mean + period_std * z_score
        
        return var_value
    
    async def _t_distribution_var(
        self, 
        params: Dict[str, float], 
        confidence_level: float, 
        holding_period: int
    ) -> float:
        """T分布VaR计算"""
        df = params["df"]
        loc = params["loc"]
        scale = params["scale"]
        
        # T分布的分位数
        t_score = stats.t.ppf(1 - confidence_level, df)
        
        # 调整持有期
        period_loc = loc * holding_period
        period_scale = scale * np.sqrt(holding_period)
        
        # VaR计算
        var_value = period_loc + period_scale * t_score
        
        return var_value
    
    async def _parametric_cvar(
        self, 
        params: Dict[str, float], 
        confidence_level: float, 
        holding_period: int,
        distribution: DistributionType
    ) -> float:
        """参数化CVaR计算"""
        if distribution == DistributionType.NORMAL:
            mean = params["mean"] * holding_period
            std = params["std"] * np.sqrt(holding_period)
            z_score = stats.norm.ppf(1 - confidence_level)
            
            # 正态分布的CVaR公式
            cvar_value = mean - std * stats.norm.pdf(z_score) / (1 - confidence_level)
            
        elif distribution == DistributionType.T_DISTRIBUTION:
            # T分布CVaR的近似计算
            df = params["df"]
            loc = params["loc"] * holding_period
            scale = params["scale"] * np.sqrt(holding_period)
            t_score = stats.t.ppf(1 - confidence_level, df)
            
            # 近似公式
            cvar_value = loc + scale * stats.t.pdf(t_score, df) / (1 - confidence_level)
        else:
            # 默认使用正态分布公式
            mean = params.get("mean", 0) * holding_period
            std = params.get("std", 1) * np.sqrt(holding_period)
            z_score = stats.norm.ppf(1 - confidence_level)
            cvar_value = mean - std * stats.norm.pdf(z_score) / (1 - confidence_level)
        
        return cvar_value
    
    async def _goodness_of_fit_test(
        self, 
        returns: pd.Series, 
        distribution: DistributionType, 
        params: Dict[str, float]
    ) -> Dict[str, float]:
        """拟合优度检验"""
        try:
            if distribution == DistributionType.NORMAL:
                # Kolmogorov-Smirnov检验
                ks_stat, ks_pvalue = stats.kstest(
                    returns, 
                    lambda x: stats.norm.cdf(x, params["mean"], params["std"])
                )
                
                # Shapiro-Wilk检验
                sw_stat, sw_pvalue = stats.shapiro(returns[:5000])  # 限制样本数量
                
                return {
                    "ks_statistic": float(ks_stat),
                    "ks_pvalue": float(ks_pvalue),
                    "sw_statistic": float(sw_stat),
                    "sw_pvalue": float(sw_pvalue)
                }
                
            elif distribution == DistributionType.T_DISTRIBUTION:
                # T分布的KS检验
                df, loc, scale = params["df"], params["loc"], params["scale"]
                ks_stat, ks_pvalue = stats.kstest(
                    returns,
                    lambda x: stats.t.cdf(x, df, loc, scale)
                )
                
                return {
                    "ks_statistic": float(ks_stat),
                    "ks_pvalue": float(ks_pvalue)
                }
            
            return {"message": "不支持的分布类型拟合优度检验"}
            
        except Exception as e:
            self.logger.warning(f"拟合优度检验失败: {str(e)}")
            return {"error": str(e)}
    
    @performance_monitor.monitor_execution
    async def stress_test(
        self, 
        portfolio_data: pd.DataFrame,
        scenario_name: str,
        confidence_levels: List[float] = None
    ) -> DataResponse:
        """
        压力测试
        
        Args:
            portfolio_data: 组合数据
            scenario_name: 压力场景名称
            confidence_levels: 置信水平列表
        """
        try:
            self.logger.info(f"开始压力测试 - 场景: {scenario_name}")
            
            if scenario_name not in self.stress_scenarios:
                return ErrorResponse(error=f"未找到压力场景: {scenario_name}")
            
            scenario = self.stress_scenarios[scenario_name]
            confidence_levels = confidence_levels or self.config.confidence_levels
            
            # 应用压力冲击
            stressed_data = await self._apply_stress_shocks(portfolio_data, scenario)
            
            # 计算压力情况下的VaR/CVaR
            stress_results = {}
            
            for confidence_level in confidence_levels:
                # 历史模拟法VaR
                hist_var_response = await self.calculate_historical_var(
                    stressed_data, confidence_level
                )
                
                if hist_var_response.success:
                    stress_results[f"VaR_{confidence_level}"] = hist_var_response.data.var_value
                    stress_results[f"CVaR_{confidence_level}"] = hist_var_response.data.cvar_value
            
            # 计算正常情况下的VaR进行对比
            normal_results = {}
            for confidence_level in confidence_levels:
                normal_var_response = await self.calculate_historical_var(
                    portfolio_data, confidence_level
                )
                if normal_var_response.success:
                    normal_results[f"VaR_{confidence_level}"] = normal_var_response.data.var_value
                    normal_results[f"CVaR_{confidence_level}"] = normal_var_response.data.cvar_value
            
            result = StressTestResult(
                scenario_name=scenario_name,
                scenario_description=scenario.description,
                normal_var=normal_results,
                stressed_var=stress_results,
                stress_impact={
                    f"VaR_impact_{cl}": stress_results.get(f"VaR_{cl}", 0) - normal_results.get(f"VaR_{cl}", 0)
                    for cl in confidence_levels
                },
                test_date=datetime.now()
            )
            
            self.logger.info(f"压力测试完成 - 场景: {scenario_name}")
            return DataResponse(data=result)
            
        except Exception as e:
            self.logger.error(f"压力测试失败: {str(e)}")
            return ErrorResponse(error=f"压力测试失败: {str(e)}")
    
    async def _apply_stress_shocks(
        self, 
        portfolio_data: pd.DataFrame, 
        scenario: StressScenario
    ) -> pd.DataFrame:
        """应用压力冲击到组合数据"""
        stressed_data = portfolio_data.copy()
        
        # 应用市场冲击
        for asset_class, shock in scenario.market_shocks.items():
            # 这里简化处理，实际应该根据资产类别映射到具体标的
            if asset_class == "股票":
                # 假设所有列都是股票收益率
                stressed_data = stressed_data + shock / 252  # 日收益率冲击
        
        # 应用波动率冲击
        stressed_data = stressed_data * scenario.volatility_multiplier
        
        return stressed_data
    
    @performance_monitor.monitor_execution
    async def portfolio_var_decomposition(
        self, 
        returns: pd.DataFrame,
        weights: np.ndarray,
        confidence_level: float = 0.95
    ) -> DataResponse:
        """
        组合VaR分解
        
        Args:
            returns: 各资产收益率矩阵
            weights: 资产权重
            confidence_level: 置信水平
        """
        try:
            self.logger.info(f"开始组合VaR分解分析")
            
            # 计算组合收益率
            portfolio_returns = (returns * weights).sum(axis=1)
            
            # 组合VaR
            portfolio_var = np.percentile(portfolio_returns, (1 - confidence_level) * 100)
            
            # 计算边际VaR
            marginal_vars = []
            component_vars = []
            
            for i in range(len(weights)):
                # 边际VaR：权重微小变化对组合VaR的影响
                epsilon = 0.0001
                weights_plus = weights.copy()
                weights_plus[i] += epsilon
                weights_plus = weights_plus / weights_plus.sum()  # 重新标准化
                
                portfolio_returns_plus = (returns * weights_plus).sum(axis=1)
                portfolio_var_plus = np.percentile(portfolio_returns_plus, (1 - confidence_level) * 100)
                
                marginal_var = (portfolio_var_plus - portfolio_var) / epsilon
                marginal_vars.append(marginal_var)
                
                # 成分VaR
                component_var = marginal_var * weights[i]
                component_vars.append(component_var)
            
            # 计算风险贡献度
            total_component_var = sum(component_vars)
            risk_contributions = [cv / total_component_var for cv in component_vars] if total_component_var != 0 else [0] * len(weights)
            
            result = {
                "portfolio_var": float(portfolio_var),
                "marginal_vars": [float(mv) for mv in marginal_vars],
                "component_vars": [float(cv) for cv in component_vars],
                "risk_contributions": [float(rc) for rc in risk_contributions],
                "weights": weights.tolist(),
                "confidence_level": confidence_level,
                "decomposition_date": datetime.now().isoformat()
            }
            
            self.logger.info(f"组合VaR分解完成 - 组合VaR: {portfolio_var:.4f}")
            return DataResponse(data=result)
            
        except Exception as e:
            self.logger.error(f"组合VaR分解失败: {str(e)}")
            return ErrorResponse(error=f"组合VaR分解失败: {str(e)}")
    
    @cached(ttl=3600)  # 缓存1小时
    async def calculate_comprehensive_risk_metrics(
        self, 
        returns: pd.DataFrame,
        confidence_levels: List[float] = None
    ) -> DataResponse:
        """
        计算综合风险指标
        
        Args:
            returns: 收益率数据
            confidence_levels: 置信水平列表
        """
        try:
            self.logger.info("开始综合风险指标计算")
            
            confidence_levels = confidence_levels or self.config.confidence_levels
            
            # 并行计算多种VaR方法
            tasks = []
            
            for confidence_level in confidence_levels:
                # 历史模拟法
                tasks.append(self.calculate_historical_var(returns, confidence_level))
                # 蒙特卡洛法
                tasks.append(self.calculate_monte_carlo_var(returns, confidence_level))
                # 参数化方法
                tasks.append(self.calculate_parametric_var(returns, confidence_level))
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 整理结果
            comprehensive_metrics = {
                "calculation_date": datetime.now().isoformat(),
                "confidence_levels": confidence_levels,
                "methods": {},
                "summary": {}
            }
            
            method_names = [
                VaRMethod.HISTORICAL_SIMULATION.value,
                VaRMethod.MONTE_CARLO.value,
                VaRMethod.PARAMETRIC.value
            ]
            
            idx = 0
            for confidence_level in confidence_levels:
                comprehensive_metrics["methods"][f"confidence_{confidence_level}"] = {}
                
                for method in method_names:
                    if idx < len(results) and isinstance(results[idx], DataResponse) and results[idx].success:
                        result_data = results[idx].data
                        comprehensive_metrics["methods"][f"confidence_{confidence_level}"][method] = {
                            "var": result_data.var_value,
                            "cvar": result_data.cvar_value
                        }
                    else:
                        comprehensive_metrics["methods"][f"confidence_{confidence_level}"][method] = {
                            "var": None,
                            "cvar": None,
                            "error": str(results[idx]) if idx < len(results) else "计算失败"
                        }
                    idx += 1
            
            # 计算汇总统计
            portfolio_returns = returns.mean(axis=1) if returns.shape[1] > 1 else returns.iloc[:, 0]
            comprehensive_metrics["summary"] = {
                "样本数量": len(portfolio_returns),
                "平均日收益率": float(portfolio_returns.mean()),
                "收益率标准差": float(portfolio_returns.std()),
                "年化收益率": float(portfolio_returns.mean() * 252),
                "年化波动率": float(portfolio_returns.std() * np.sqrt(252)),
                "夏普比率": float(portfolio_returns.mean() / portfolio_returns.std() * np.sqrt(252)) if portfolio_returns.std() > 0 else 0,
                "最大回撤": float((portfolio_returns.cumsum() - portfolio_returns.cumsum().expanding().max()).min()),
                "偏度": float(portfolio_returns.skew()),
                "峰度": float(portfolio_returns.kurtosis())
            }
            
            self.logger.info("综合风险指标计算完成")
            return DataResponse(data=comprehensive_metrics)
            
        except Exception as e:
            self.logger.error(f"综合风险指标计算失败: {str(e)}")
            return ErrorResponse(error=f"综合风险指标计算失败: {str(e)}")
    
    async def risk_limit_monitoring(
        self, 
        portfolio_data: Dict[str, Any]
    ) -> DataResponse:
        """
        风险限额监控
        
        Args:
            portfolio_data: 组合数据，包含持仓、权重等信息
        """
        try:
            self.logger.info("开始风险限额监控")
            
            alerts = []
            risk_status = "正常"
            
            # 组合整体VaR检查
            if "portfolio_var" in portfolio_data:
                portfolio_var = abs(portfolio_data["portfolio_var"])
                if portfolio_var > self.config.portfolio_var_limit:
                    alerts.append({
                        "级别": "高风险",
                        "类型": "组合VaR超限",
                        "当前值": portfolio_var,
                        "限额": self.config.portfolio_var_limit,
                        "超限幅度": (portfolio_var - self.config.portfolio_var_limit) / self.config.portfolio_var_limit
                    })
                    risk_status = "超限"
            
            # 单一资产VaR检查
            if "asset_vars" in portfolio_data:
                for asset, var_value in portfolio_data["asset_vars"].items():
                    var_value = abs(var_value)
                    if var_value > self.config.single_asset_var_limit:
                        alerts.append({
                            "级别": "中风险",
                            "类型": "单一资产VaR超限",
                            "资产": asset,
                            "当前值": var_value,
                            "限额": self.config.single_asset_var_limit,
                            "超限幅度": (var_value - self.config.single_asset_var_limit) / self.config.single_asset_var_limit
                        })
                        if risk_status == "正常":
                            risk_status = "警告"
            
            # 行业集中度检查
            if "sector_vars" in portfolio_data:
                for sector, var_value in portfolio_data["sector_vars"].items():
                    var_value = abs(var_value)
                    if var_value > self.config.sector_var_limit:
                        alerts.append({
                            "级别": "中风险",
                            "类型": "行业VaR超限",
                            "行业": sector,
                            "当前值": var_value,
                            "限额": self.config.sector_var_limit,
                            "超限幅度": (var_value - self.config.sector_var_limit) / self.config.sector_var_limit
                        })
                        if risk_status == "正常":
                            risk_status = "警告"
            
            result = {
                "监控时间": datetime.now().isoformat(),
                "风险状态": risk_status,
                "预警数量": len(alerts),
                "预警详情": alerts,
                "风险限额配置": {
                    "组合VaR限额": self.config.portfolio_var_limit,
                    "单一资产VaR限额": self.config.single_asset_var_limit,
                    "行业VaR限额": self.config.sector_var_limit
                }
            }
            
            self.logger.info(f"风险限额监控完成 - 状态: {risk_status}, 预警: {len(alerts)}个")
            return DataResponse(data=result)
            
        except Exception as e:
            self.logger.error(f"风险限额监控失败: {str(e)}")
            return ErrorResponse(error=f"风险限额监控失败: {str(e)}")


# 全局引擎实例
var_cvar_engine = VaRCVaRRiskEngine()


async def main():
    """测试VaR/CVaR风险测量引擎"""
    # 生成测试数据
    np.random.seed(42)
    dates = pd.date_range('2023-01-01', periods=500, freq='D')
    returns = pd.DataFrame({
        'asset1': np.random.normal(0.0008, 0.02, 500),
        'asset2': np.random.normal(0.0006, 0.018, 500),
        'asset3': np.random.normal(0.0004, 0.015, 500)
    }, index=dates)
    
    # 测试历史模拟法VaR
    print("=== 历史模拟法VaR测试 ===")
    hist_result = await var_cvar_engine.calculate_historical_var(returns, 0.95, 1)
    if hist_result.success:
        print(f"VaR (95%): {hist_result.data.var_value:.4f}")
        print(f"CVaR (95%): {hist_result.data.cvar_value:.4f}")
    
    # 测试蒙特卡洛VaR
    print("\n=== 蒙特卡洛VaR测试 ===")
    mc_result = await var_cvar_engine.calculate_monte_carlo_var(returns, 0.95, 1, 5000)
    if mc_result.success:
        print(f"VaR (95%): {mc_result.data.var_value:.4f}")
        print(f"CVaR (95%): {mc_result.data.cvar_value:.4f}")
    
    # 测试参数化VaR
    print("\n=== 参数化VaR测试 ===")
    param_result = await var_cvar_engine.calculate_parametric_var(returns, 0.95, 1)
    if param_result.success:
        print(f"VaR (95%): {param_result.data.var_value:.4f}")
        print(f"CVaR (95%): {param_result.data.cvar_value:.4f}")
    
    # 测试压力测试
    print("\n=== 压力测试 ===")
    stress_result = await var_cvar_engine.stress_test(returns, "2008金融危机")
    if stress_result.success:
        print(f"压力场景: {stress_result.data.scenario_name}")
        print(f"正常VaR vs 压力VaR: {stress_result.data.normal_var} vs {stress_result.data.stressed_var}")


if __name__ == "__main__":
    asyncio.run(main())