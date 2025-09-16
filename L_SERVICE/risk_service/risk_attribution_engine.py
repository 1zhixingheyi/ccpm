"""
风险归因分析引擎

Author: lianghuakaifa_v2 开发团队
Created: 2025-08-31
Version: v1.0

功能说明:
- 因子风险分解
- 行业/风格风险暴露分析
- 主成分分析(PCA)风险归因
- 风险贡献度计算
- Brinson业绩归因模型
- 多因子风险模型构建

技术特色:
- 基于现代投资组合理论的风险归因方法
- 支持Fama-French三因子和五因子模型
- 实现BARRA风险模型框架
- 提供行业、风格、规模等多维度风险分解

依赖:
- scikit-learn: 机器学习和统计分析
- statsmodels: 统计建模
- pandas: 数据处理
- numpy: 数值计算
"""

import asyncio
import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import json

# 科学计算和机器学习库
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score
import statsmodels.api as sm
from statsmodels.stats.diagnostic import het_white
from scipy import stats

# 项目内部依赖
from shared.models.base import DataResponse, ErrorResponse
from shared.models.risk_models import (
    RiskAttribution, RiskFactor, MultiFactorRiskModel, 
    RiskLevel, PortfolioVaR
)
from shared.utils.async_cache import cached
from shared.utils.performance import performance_monitor


@dataclass
class AttributionConfig:
    """风险归因配置"""
    # 时间窗口设置
    lookback_period: int = 252  # 一年交易日
    factor_window: int = 60     # 因子计算窗口
    
    # 因子模型配置
    use_fama_french: bool = True
    use_momentum_factor: bool = True
    use_quality_factor: bool = True
    use_volatility_factor: bool = True
    
    # 行业分类设置
    industry_classification: str = "申万一级"  # 申万一级/二级, 中信行业等
    
    # 风格因子设置
    style_factors: List[str] = None
    
    def __post_init__(self):
        if self.style_factors is None:
            self.style_factors = [
                "Market", "SMB", "HML", "RMW", "CMA",  # Fama-French五因子
                "Momentum", "Reversal",                  # 动量和反转
                "Quality", "Profitability",             # 质量和盈利能力
                "Volatility", "Beta",                   # 波动率和Beta
                "Growth", "Value"                       # 成长和价值
            ]


class RiskAttributionEngine:
    """风险归因分析引擎"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.config = AttributionConfig()
        
        # 性能监控
        self.performance_monitor = performance_monitor
        
        # 缓存系统
        self._factor_cache = {}
        self._attribution_cache = {}
        
        # 标准化处理器
        self.scaler = StandardScaler()
        
        # 预定义风险因子
        self.risk_factors_definition = self._initialize_risk_factors()
        
        self.logger.info("风险归因分析引擎初始化完成")
    
    def _initialize_risk_factors(self) -> Dict[str, Dict[str, Any]]:
        """初始化风险因子定义"""
        factors = {
            # 市场因子
            "Market": {
                "name": "市场因子",
                "type": "Market",
                "description": "整体市场风险暴露",
                "calculation": "market_return - risk_free_rate"
            },
            
            # Fama-French因子
            "SMB": {
                "name": "规模因子",
                "type": "Style", 
                "description": "小市值减大市值 (Small Minus Big)",
                "calculation": "small_cap_return - large_cap_return"
            },
            
            "HML": {
                "name": "价值因子",
                "type": "Style",
                "description": "高账面市值比减低账面市值比",
                "calculation": "high_bm_return - low_bm_return"
            },
            
            "RMW": {
                "name": "盈利能力因子", 
                "type": "Style",
                "description": "高盈利能力减低盈利能力",
                "calculation": "robust_profit_return - weak_profit_return"
            },
            
            "CMA": {
                "name": "投资风格因子",
                "type": "Style", 
                "description": "保守投资减激进投资",
                "calculation": "conservative_inv_return - aggressive_inv_return"
            },
            
            # 动量因子
            "Momentum": {
                "name": "动量因子",
                "type": "Style",
                "description": "过去收益率动量效应",
                "calculation": "winner_return - loser_return"
            },
            
            "Reversal": {
                "name": "反转因子", 
                "type": "Style",
                "description": "短期价格反转效应",
                "calculation": "short_term_loser_return - short_term_winner_return"
            },
            
            # 质量因子
            "Quality": {
                "name": "质量因子",
                "type": "Style",
                "description": "公司质量和财务健康度",
                "calculation": "high_quality_return - low_quality_return"
            },
            
            "Profitability": {
                "name": "盈利质量因子",
                "type": "Style", 
                "description": "盈利质量和稳定性",
                "calculation": "high_profit_quality_return - low_profit_quality_return"
            },
            
            # 风险因子
            "Volatility": {
                "name": "波动率因子",
                "type": "Risk",
                "description": "低波动率异象",
                "calculation": "low_vol_return - high_vol_return"
            },
            
            "Beta": {
                "name": "Beta因子",
                "type": "Risk", 
                "description": "系统性风险暴露",
                "calculation": "low_beta_return - high_beta_return"
            }
        }
        
        return factors
    
    @performance_monitor.monitor_execution
    async def factor_risk_attribution(
        self, 
        portfolio_returns: pd.Series,
        benchmark_returns: pd.Series,
        factor_returns: pd.DataFrame,
        portfolio_weights: pd.DataFrame = None
    ) -> DataResponse:
        """
        因子风险分解分析
        
        Args:
            portfolio_returns: 组合收益率序列
            benchmark_returns: 基准收益率序列
            factor_returns: 因子收益率矩阵
            portfolio_weights: 组合权重(可选)
        """
        try:
            self.logger.info("开始因子风险归因分析")
            
            # 数据对齐
            aligned_data = pd.concat([
                portfolio_returns, 
                benchmark_returns, 
                factor_returns
            ], axis=1, join='inner')
            
            aligned_data.columns = ['Portfolio', 'Benchmark'] + list(factor_returns.columns)
            
            if aligned_data.empty:
                return ErrorResponse(error="数据对齐后为空")
            
            # 计算超额收益
            excess_returns = aligned_data['Portfolio'] - aligned_data['Benchmark']
            
            # 多因子模型回归
            factor_exposure, regression_stats = await self._multi_factor_regression(
                excess_returns, aligned_data[factor_returns.columns]
            )
            
            # 计算因子风险贡献
            factor_risks = await self._calculate_factor_risks(
                factor_exposure, factor_returns
            )
            
            # 计算特质风险
            idiosyncratic_risk = await self._calculate_idiosyncratic_risk(
                excess_returns, aligned_data[factor_returns.columns], factor_exposure
            )
            
            # 风险分解
            total_risk = excess_returns.std() * np.sqrt(252)  # 年化
            systematic_risk = np.sqrt(sum(factor_risks.values()))
            
            # 构建结果
            risk_attribution = RiskAttribution(
                attribution_date=datetime.now(),
                total_risk=float(total_risk),
                systematic_risk=float(systematic_risk),
                idiosyncratic_risk=float(idiosyncratic_risk),
                factor_risks=factor_risks,
                asset_risks={},  # 将在其他方法中填充
                sector_risks={}, # 将在其他方法中填充
                attribution_method="多因子模型回归"
            )
            
            # 添加详细统计信息
            attribution_details = {
                "risk_attribution": risk_attribution,
                "factor_exposures": factor_exposure,
                "regression_stats": regression_stats,
                "risk_contribution_pct": {
                    "systematic_risk_pct": systematic_risk / total_risk * 100,
                    "idiosyncratic_risk_pct": idiosyncratic_risk / total_risk * 100
                },
                "factor_significance": await self._test_factor_significance(
                    excess_returns, aligned_data[factor_returns.columns]
                )
            }
            
            self.logger.info(f"因子风险归因完成 - 总风险: {total_risk:.4f}, 系统性风险: {systematic_risk:.4f}")
            return DataResponse(data=attribution_details)
            
        except Exception as e:
            self.logger.error(f"因子风险归因分析失败: {str(e)}")
            return ErrorResponse(error=f"因子风险归因分析失败: {str(e)}")
    
    async def _multi_factor_regression(
        self, 
        returns: pd.Series, 
        factors: pd.DataFrame
    ) -> Tuple[Dict[str, float], Dict[str, Any]]:
        """多因子模型回归"""
        
        # 添加常数项
        X = sm.add_constant(factors)
        y = returns
        
        # OLS回归
        model = sm.OLS(y, X).fit()
        
        # 提取因子暴露(回归系数)
        factor_exposure = {
            factor: float(model.params[factor]) 
            for factor in factors.columns
        }
        
        # 回归统计信息
        regression_stats = {
            "r_squared": float(model.rsquared),
            "adjusted_r_squared": float(model.rsquared_adj),
            "f_statistic": float(model.fvalue),
            "f_pvalue": float(model.f_pvalue),
            "durbin_watson": float(sm.stats.durbin_watson(model.resid)),
            "jarque_bera": float(sm.stats.jarque_bera(model.resid)[0]),
            "jarque_bera_pvalue": float(sm.stats.jarque_bera(model.resid)[1])
        }
        
        # 异方差检验
        try:
            white_test = het_white(model.resid, model.model.exog)
            regression_stats["white_test_statistic"] = float(white_test[0])
            regression_stats["white_test_pvalue"] = float(white_test[1])
        except:
            regression_stats["white_test_statistic"] = None
            regression_stats["white_test_pvalue"] = None
        
        return factor_exposure, regression_stats
    
    async def _calculate_factor_risks(
        self, 
        factor_exposure: Dict[str, float], 
        factor_returns: pd.DataFrame
    ) -> Dict[str, float]:
        """计算各因子的风险贡献"""
        
        # 计算因子协方差矩阵
        factor_cov = factor_returns.cov() * 252  # 年化
        
        # 因子风险贡献 = β² * σ²(因子)
        factor_risks = {}
        
        for factor in factor_exposure.keys():
            if factor in factor_cov.index:
                beta = factor_exposure[factor]
                factor_var = factor_cov.loc[factor, factor]
                factor_risks[factor] = float(beta ** 2 * factor_var)
        
        # 计算因子间的交叉项风险贡献
        factors = list(factor_exposure.keys())
        cross_risks = {}
        
        for i, factor1 in enumerate(factors):
            for j, factor2 in enumerate(factors[i+1:], i+1):
                if factor1 in factor_cov.index and factor2 in factor_cov.index:
                    beta1 = factor_exposure[factor1]
                    beta2 = factor_exposure[factor2]
                    factor_cov_ij = factor_cov.loc[factor1, factor2]
                    cross_risk = 2 * beta1 * beta2 * factor_cov_ij
                    cross_risks[f"{factor1}_x_{factor2}"] = float(cross_risk)
        
        # 合并结果
        factor_risks.update(cross_risks)
        
        return factor_risks
    
    async def _calculate_idiosyncratic_risk(
        self, 
        returns: pd.Series, 
        factors: pd.DataFrame, 
        factor_exposure: Dict[str, float]
    ) -> float:
        """计算特质风险"""
        
        # 计算回归残差
        X = sm.add_constant(factors)
        model = sm.OLS(returns, X).fit()
        residuals = model.resid
        
        # 特质风险 = 残差标准差的年化值
        idiosyncratic_risk = residuals.std() * np.sqrt(252)
        
        return float(idiosyncratic_risk)
    
    async def _test_factor_significance(
        self, 
        returns: pd.Series, 
        factors: pd.DataFrame
    ) -> Dict[str, Dict[str, float]]:
        """检验因子显著性"""
        
        X = sm.add_constant(factors)
        model = sm.OLS(returns, X).fit()
        
        significance_tests = {}
        
        for factor in factors.columns:
            significance_tests[factor] = {
                "coefficient": float(model.params[factor]),
                "std_error": float(model.bse[factor]),
                "t_statistic": float(model.tvalues[factor]),
                "p_value": float(model.pvalues[factor]),
                "confidence_interval_lower": float(model.conf_int().loc[factor, 0]),
                "confidence_interval_upper": float(model.conf_int().loc[factor, 1]),
                "is_significant_5pct": float(model.pvalues[factor]) < 0.05,
                "is_significant_1pct": float(model.pvalues[factor]) < 0.01
            }
        
        return significance_tests
    
    @performance_monitor.monitor_execution
    async def industry_sector_attribution(
        self, 
        portfolio_returns: pd.Series,
        sector_returns: pd.DataFrame,
        portfolio_sector_weights: pd.DataFrame,
        benchmark_sector_weights: pd.DataFrame
    ) -> DataResponse:
        """
        行业/板块风险归因分析
        
        Args:
            portfolio_returns: 组合收益率
            sector_returns: 行业收益率矩阵
            portfolio_sector_weights: 组合行业权重
            benchmark_sector_weights: 基准行业权重
        """
        try:
            self.logger.info("开始行业风险归因分析")
            
            # 数据对齐
            aligned_returns = sector_returns.reindex(portfolio_returns.index).dropna()
            
            if aligned_returns.empty:
                return ErrorResponse(error="行业收益率数据为空")
            
            # 计算权重差异
            weight_diff = portfolio_sector_weights.subtract(
                benchmark_sector_weights, fill_value=0
            )
            
            # Brinson归因模型
            brinson_attribution = await self._brinson_attribution(
                aligned_returns, 
                portfolio_sector_weights, 
                benchmark_sector_weights,
                weight_diff
            )
            
            # 行业风险贡献
            sector_risks = await self._calculate_sector_risks(
                aligned_returns, weight_diff
            )
            
            # 构建结果
            result = {
                "attribution_date": datetime.now().isoformat(),
                "brinson_attribution": brinson_attribution,
                "sector_risks": sector_risks,
                "sector_exposures": {
                    "portfolio_weights": portfolio_sector_weights.to_dict(),
                    "benchmark_weights": benchmark_sector_weights.to_dict(),
                    "active_weights": weight_diff.to_dict()
                },
                "risk_concentration": await self._analyze_risk_concentration(sector_risks)
            }
            
            self.logger.info("行业风险归因分析完成")
            return DataResponse(data=result)
            
        except Exception as e:
            self.logger.error(f"行业风险归因分析失败: {str(e)}")
            return ErrorResponse(error=f"行业风险归因分析失败: {str(e)}")
    
    async def _brinson_attribution(
        self, 
        sector_returns: pd.DataFrame,
        portfolio_weights: pd.DataFrame,
        benchmark_weights: pd.DataFrame,
        weight_diff: pd.DataFrame
    ) -> Dict[str, Any]:
        """Brinson业绩归因模型"""
        
        # 计算各行业相对基准的超额收益
        benchmark_return = (sector_returns * benchmark_weights).sum(axis=1).mean()
        
        attribution_results = {}
        
        for sector in sector_returns.columns:
            sector_return = sector_returns[sector].mean()
            portfolio_weight = portfolio_weights.get(sector, 0)
            benchmark_weight = benchmark_weights.get(sector, 0)
            active_weight = weight_diff.get(sector, 0)
            
            # 资产配置效应
            allocation_effect = active_weight * (sector_return - benchmark_return)
            
            # 个股选择效应 (简化处理)
            selection_effect = benchmark_weight * (sector_return - benchmark_return)
            
            # 交互效应
            interaction_effect = active_weight * (sector_return - benchmark_return)
            
            attribution_results[sector] = {
                "allocation_effect": float(allocation_effect),
                "selection_effect": float(selection_effect),
                "interaction_effect": float(interaction_effect),
                "total_effect": float(allocation_effect + selection_effect),
                "sector_return": float(sector_return),
                "relative_return": float(sector_return - benchmark_return),
                "active_weight": float(active_weight)
            }
        
        # 总归因效应
        total_allocation = sum(attr["allocation_effect"] for attr in attribution_results.values())
        total_selection = sum(attr["selection_effect"] for attr in attribution_results.values())
        
        attribution_results["summary"] = {
            "total_allocation_effect": float(total_allocation),
            "total_selection_effect": float(total_selection), 
            "total_active_return": float(total_allocation + total_selection),
            "benchmark_return": float(benchmark_return)
        }
        
        return attribution_results
    
    async def _calculate_sector_risks(
        self, 
        sector_returns: pd.DataFrame, 
        weight_diff: pd.DataFrame
    ) -> Dict[str, float]:
        """计算行业风险贡献"""
        
        # 计算行业协方差矩阵
        sector_cov = sector_returns.cov() * 252  # 年化
        
        sector_risks = {}
        
        # 各行业独立风险贡献
        for sector in sector_returns.columns:
            weight = weight_diff.get(sector, 0)
            sector_var = sector_cov.loc[sector, sector]
            sector_risk = weight ** 2 * sector_var
            sector_risks[sector] = float(sector_risk)
        
        # 行业间交叉风险
        sectors = list(sector_returns.columns)
        for i, sector1 in enumerate(sectors):
            for j, sector2 in enumerate(sectors[i+1:], i+1):
                weight1 = weight_diff.get(sector1, 0)
                weight2 = weight_diff.get(sector2, 0)
                sector_cov_ij = sector_cov.loc[sector1, sector2]
                cross_risk = 2 * weight1 * weight2 * sector_cov_ij
                sector_risks[f"{sector1}_x_{sector2}"] = float(cross_risk)
        
        return sector_risks
    
    async def _analyze_risk_concentration(
        self, 
        sector_risks: Dict[str, float]
    ) -> Dict[str, Any]:
        """分析风险集中度"""
        
        # 过滤掉交叉项，只看主要行业
        main_risks = {k: v for k, v in sector_risks.items() if '_x_' not in k}
        
        if not main_risks:
            return {"error": "没有有效的行业风险数据"}
        
        total_risk = sum(abs(v) for v in main_risks.values())
        
        if total_risk == 0:
            return {"error": "总风险为零"}
        
        # 计算风险集中度指标
        risk_contributions = {k: abs(v)/total_risk for k, v in main_risks.items()}
        
        # 计算HHI指数 (Herfindahl-Hirschman Index)
        hhi = sum(contrib**2 for contrib in risk_contributions.values())
        
        # 识别主要风险行业
        top_risks = sorted(risk_contributions.items(), key=lambda x: x[1], reverse=True)[:5]
        
        concentration_analysis = {
            "hhi_index": float(hhi),
            "concentration_level": "高集中" if hhi > 0.25 else "中集中" if hhi > 0.15 else "低集中",
            "top_risk_sectors": [
                {"sector": sector, "risk_contribution_pct": contrib * 100}
                for sector, contrib in top_risks
            ],
            "risk_diversification_score": float(1 - hhi),  # 多样化评分
            "effective_sectors": float(1 / hhi) if hhi > 0 else 0  # 有效行业数
        }
        
        return concentration_analysis
    
    @performance_monitor.monitor_execution
    async def pca_risk_attribution(
        self, 
        returns_matrix: pd.DataFrame, 
        n_components: int = None
    ) -> DataResponse:
        """
        主成分分析(PCA)风险归因
        
        Args:
            returns_matrix: 收益率矩阵 (时间 x 资产)
            n_components: 主成分数量
        """
        try:
            self.logger.info("开始PCA风险归因分析")
            
            if returns_matrix.empty:
                return ErrorResponse(error="收益率矩阵为空")
            
            # 数据标准化
            returns_scaled = self.scaler.fit_transform(returns_matrix.fillna(0))
            
            # 确定主成分数量
            if n_components is None:
                n_components = min(10, returns_matrix.shape[1])
            
            # PCA分析
            pca = PCA(n_components=n_components)
            principal_components = pca.fit_transform(returns_scaled)
            
            # 计算解释方差比例
            explained_variance_ratio = pca.explained_variance_ratio_
            cumulative_variance = np.cumsum(explained_variance_ratio)
            
            # 主成分载荷矩阵
            component_loadings = pd.DataFrame(
                pca.components_.T,
                columns=[f"PC{i+1}" for i in range(n_components)],
                index=returns_matrix.columns
            )
            
            # 计算各资产在主成分上的风险贡献
            asset_pc_risks = await self._calculate_asset_pc_risks(
                component_loadings, explained_variance_ratio, returns_matrix
            )
            
            # 主成分解释
            pc_interpretation = await self._interpret_principal_components(
                component_loadings, returns_matrix.columns
            )
            
            result = {
                "pca_date": datetime.now().isoformat(),
                "n_components": n_components,
                "explained_variance_ratio": explained_variance_ratio.tolist(),
                "cumulative_explained_variance": cumulative_variance.tolist(),
                "component_loadings": component_loadings.to_dict(),
                "asset_pc_risks": asset_pc_risks,
                "pc_interpretation": pc_interpretation,
                "total_variance_explained": float(cumulative_variance[-1]),
                "pca_statistics": {
                    "first_pc_variance": float(explained_variance_ratio[0]),
                    "top3_pcs_variance": float(cumulative_variance[min(2, n_components-1)]),
                    "diversification_ratio": float(1 - explained_variance_ratio[0])  # 多样化比率
                }
            }
            
            self.logger.info(f"PCA风险归因完成 - 解释方差: {cumulative_variance[-1]:.2%}")
            return DataResponse(data=result)
            
        except Exception as e:
            self.logger.error(f"PCA风险归因分析失败: {str(e)}")
            return ErrorResponse(error=f"PCA风险归因分析失败: {str(e)}")
    
    async def _calculate_asset_pc_risks(
        self, 
        loadings: pd.DataFrame, 
        explained_variance: np.ndarray,
        returns_matrix: pd.DataFrame
    ) -> Dict[str, Dict[str, float]]:
        """计算各资产在主成分上的风险贡献"""
        
        asset_pc_risks = {}
        
        for asset in returns_matrix.columns:
            asset_risks = {}
            total_asset_risk = 0
            
            for i, pc in enumerate(loadings.columns):
                loading = loadings.loc[asset, pc]
                pc_variance = explained_variance[i]
                pc_risk = loading ** 2 * pc_variance
                asset_risks[pc] = float(pc_risk)
                total_asset_risk += pc_risk
            
            asset_risks["total_systematic_risk"] = float(total_asset_risk)
            asset_risks["idiosyncratic_risk"] = float(1 - total_asset_risk)
            
            asset_pc_risks[asset] = asset_risks
        
        return asset_pc_risks
    
    async def _interpret_principal_components(
        self, 
        loadings: pd.DataFrame,
        asset_names: pd.Index
    ) -> Dict[str, Dict[str, Any]]:
        """主成分经济意义解释"""
        
        pc_interpretations = {}
        
        for pc in loadings.columns:
            pc_loadings = loadings[pc].abs().sort_values(ascending=False)
            top_loadings = pc_loadings.head(5)
            
            # 分析主成分特征
            interpretation = {
                "top_contributing_assets": [
                    {"asset": asset, "loading": float(loadings.loc[asset, pc]), 
                     "abs_loading": float(pc_loadings[asset])}
                    for asset in top_loadings.index
                ],
                "loading_concentration": float(top_loadings.sum() / pc_loadings.sum()),
                "interpretation": await self._guess_pc_meaning(loadings[pc], asset_names)
            }
            
            pc_interpretations[pc] = interpretation
        
        return pc_interpretations
    
    async def _guess_pc_meaning(self, loadings: pd.Series, asset_names: pd.Index) -> str:
        """推测主成分的经济含义"""
        
        # 简化的启发式规则
        abs_loadings = loadings.abs().sort_values(ascending=False)
        top_assets = abs_loadings.head(3).index.tolist()
        
        # 基于资产名称的模式识别
        if any("银行" in asset or "金融" in asset for asset in top_assets):
            return "金融板块因子"
        elif any("科技" in asset or "电子" in asset or "计算机" in asset for asset in top_assets):
            return "科技板块因子"
        elif any("地产" in asset or "房地产" in asset for asset in top_assets):
            return "地产板块因子"
        elif abs_loadings.std() < 0.1:  # 载荷分布均匀
            return "市场整体因子"
        else:
            return f"特定因子(主要影响: {', '.join(top_assets[:2])})"
    
    @performance_monitor.monitor_execution
    async def comprehensive_risk_attribution(
        self, 
        portfolio_data: Dict[str, Any]
    ) -> DataResponse:
        """
        综合风险归因分析
        
        Args:
            portfolio_data: 包含收益率、权重、因子数据的综合数据
        """
        try:
            self.logger.info("开始综合风险归因分析")
            
            results = {}
            
            # 1. 因子风险归因
            if all(k in portfolio_data for k in ["portfolio_returns", "benchmark_returns", "factor_returns"]):
                factor_attribution = await self.factor_risk_attribution(
                    portfolio_data["portfolio_returns"],
                    portfolio_data["benchmark_returns"], 
                    portfolio_data["factor_returns"]
                )
                if factor_attribution.success:
                    results["factor_attribution"] = factor_attribution.data
            
            # 2. 行业风险归因
            if all(k in portfolio_data for k in ["sector_returns", "portfolio_sector_weights", "benchmark_sector_weights"]):
                sector_attribution = await self.industry_sector_attribution(
                    portfolio_data["portfolio_returns"],
                    portfolio_data["sector_returns"],
                    portfolio_data["portfolio_sector_weights"],
                    portfolio_data["benchmark_sector_weights"]
                )
                if sector_attribution.success:
                    results["sector_attribution"] = sector_attribution.data
            
            # 3. PCA风险归因
            if "returns_matrix" in portfolio_data:
                pca_attribution = await self.pca_risk_attribution(
                    portfolio_data["returns_matrix"]
                )
                if pca_attribution.success:
                    results["pca_attribution"] = pca_attribution.data
            
            # 4. 综合风险摘要
            comprehensive_summary = await self._generate_comprehensive_summary(results)
            results["comprehensive_summary"] = comprehensive_summary
            
            self.logger.info("综合风险归因分析完成")
            return DataResponse(data=results)
            
        except Exception as e:
            self.logger.error(f"综合风险归因分析失败: {str(e)}")
            return ErrorResponse(error=f"综合风险归因分析失败: {str(e)}")
    
    async def _generate_comprehensive_summary(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """生成综合风险归因摘要"""
        
        summary = {
            "analysis_date": datetime.now().isoformat(),
            "analysis_methods": list(results.keys()),
            "key_findings": [],
            "risk_concentration": {},
            "primary_risk_sources": [],
            "recommendations": []
        }
        
        # 分析因子归因结果
        if "factor_attribution" in results:
            factor_data = results["factor_attribution"]
            if "risk_attribution" in factor_data:
                ra = factor_data["risk_attribution"]
                systematic_pct = (ra.systematic_risk / ra.total_risk) * 100
                
                summary["key_findings"].append(
                    f"系统性风险占总风险的{systematic_pct:.1f}%，特质风险占{100-systematic_pct:.1f}%"
                )
                
                # 识别主要风险因子
                top_factors = sorted(
                    ra.factor_risks.items(), 
                    key=lambda x: abs(x[1]), 
                    reverse=True
                )[:3]
                
                for factor, risk in top_factors:
                    if '_x_' not in factor:  # 排除交叉项
                        summary["primary_risk_sources"].append({
                            "source": factor,
                            "type": "factor",
                            "risk_contribution": float(risk),
                            "contribution_pct": float(abs(risk) / ra.total_risk * 100)
                        })
        
        # 分析行业归因结果
        if "sector_attribution" in results:
            sector_data = results["sector_attribution"]
            if "risk_concentration" in sector_data:
                conc = sector_data["risk_concentration"]
                summary["risk_concentration"]["sector_hhi"] = conc.get("hhi_index", 0)
                summary["risk_concentration"]["sector_concentration"] = conc.get("concentration_level", "未知")
                
                if "top_risk_sectors" in conc:
                    for sector_info in conc["top_risk_sectors"][:3]:
                        summary["primary_risk_sources"].append({
                            "source": sector_info["sector"],
                            "type": "sector", 
                            "contribution_pct": sector_info["risk_contribution_pct"]
                        })
        
        # 分析PCA结果
        if "pca_attribution" in results:
            pca_data = results["pca_attribution"]
            if "pca_statistics" in pca_data:
                first_pc_var = pca_data["pca_statistics"]["first_pc_variance"] * 100
                summary["key_findings"].append(
                    f"第一主成分解释了{first_pc_var:.1f}%的总方差"
                )
                
                diversification = pca_data["pca_statistics"]["diversification_ratio"]
                if diversification < 0.3:
                    summary["recommendations"].append("组合风险高度集中，建议增强多样化")
                elif diversification > 0.7:
                    summary["recommendations"].append("组合具有良好的风险分散效果")
        
        # 生成总体建议
        if len(summary["primary_risk_sources"]) > 0:
            max_risk_source = max(
                summary["primary_risk_sources"], 
                key=lambda x: x.get("contribution_pct", 0)
            )
            summary["recommendations"].append(
                f"主要风险源为{max_risk_source['source']}，建议重点监控"
            )
        
        return summary


# 全局引擎实例
risk_attribution_engine = RiskAttributionEngine()


async def main():
    """测试风险归因引擎"""
    # 生成测试数据
    np.random.seed(42)
    dates = pd.date_range('2023-01-01', periods=252, freq='D')
    
    # 模拟因子收益率
    factor_returns = pd.DataFrame({
        'Market': np.random.normal(0.0005, 0.015, 252),
        'SMB': np.random.normal(0.0002, 0.008, 252), 
        'HML': np.random.normal(0.0001, 0.006, 252),
        'Momentum': np.random.normal(0, 0.004, 252)
    }, index=dates)
    
    # 模拟组合和基准收益率
    portfolio_returns = pd.Series(np.random.normal(0.0008, 0.018, 252), index=dates)
    benchmark_returns = pd.Series(np.random.normal(0.0006, 0.015, 252), index=dates)
    
    # 测试因子风险归因
    print("=== 因子风险归因测试 ===")
    factor_result = await risk_attribution_engine.factor_risk_attribution(
        portfolio_returns, benchmark_returns, factor_returns
    )
    
    if factor_result.success:
        ra = factor_result.data["risk_attribution"]
        print(f"总风险: {ra.total_risk:.4f}")
        print(f"系统性风险: {ra.systematic_risk:.4f}")
        print(f"特质风险: {ra.idiosyncratic_risk:.4f}")
        print(f"主要因子风险: {ra.factor_risks}")
    
    # 测试PCA风险归因
    print("\n=== PCA风险归因测试 ===")
    returns_matrix = pd.DataFrame({
        'Asset1': np.random.normal(0.0008, 0.02, 252),
        'Asset2': np.random.normal(0.0006, 0.018, 252),
        'Asset3': np.random.normal(0.0004, 0.015, 252),
        'Asset4': np.random.normal(0.0007, 0.022, 252)
    }, index=dates)
    
    pca_result = await risk_attribution_engine.pca_risk_attribution(returns_matrix)
    
    if pca_result.success:
        pca_data = pca_result.data
        print(f"解释方差比例: {pca_data['explained_variance_ratio']}")
        print(f"累积解释方差: {pca_data['total_variance_explained']:.2%}")


if __name__ == "__main__":
    asyncio.run(main())