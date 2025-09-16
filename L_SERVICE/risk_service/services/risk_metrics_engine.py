"""
风险指标计算引擎
整合所有风险计算器，提供统一的风险度量服务
"""

import asyncio
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import logging

from L_SERVICE.risk_service.calculators.var_calculator import VarCalculator
from L_SERVICE.risk_service.calculators.cvar_calculator import CVarCalculator, CVarMethod
from L_SERVICE.risk_service.calculators.volatility_calculator import VolatilityCalculator
from L_SERVICE.risk_service.calculators.correlation_calculator import CorrelationCalculator, CorrelationMethod
from L_SERVICE.risk_service.calculators.drawdown_calculator import DrawdownCalculator
from L_SERVICE.risk_service.models.risk_models import RiskMetrics, PortfolioRisk
from L_SERVICE.risk_service.interfaces.risk_interface import IRiskService, RiskCheckResult


class RiskMetricType(Enum):
    """风险指标类型"""
    VAR = "var"
    CVAR = "cvar"
    VOLATILITY = "volatility"
    CORRELATION = "correlation"
    DRAWDOWN = "drawdown"
    COMPREHENSIVE = "comprehensive"


@dataclass
class RiskEngineConfig:
    """风险引擎配置"""
    enable_caching: bool = True
    cache_ttl: int = 300
    max_concurrent_calculations: int = 10
    default_confidence_level: float = 0.95
    default_window_size: int = 252
    enable_stress_testing: bool = True
    
    # 计算器特定配置
    var_methods: List[str] = None
    cvar_methods: List[str] = None
    volatility_methods: List[str] = None
    
    def __post_init__(self):
        if self.var_methods is None:
            self.var_methods = ['historical', 'parametric', 'monte_carlo']
        if self.cvar_methods is None:
            self.cvar_methods = ['historical', 'parametric']
        if self.volatility_methods is None:
            self.volatility_methods = ['historical', 'ewma', 'garch']


class RiskMetricsEngine:
    """
    风险指标计算引擎
    
    统一管理所有风险计算器，提供高级风险分析功能
    支持并发计算、结果缓存、自动化报告生成
    """
    
    def __init__(self, config: Optional[RiskEngineConfig] = None):
        self.config = config or RiskEngineConfig()
        self.logger = logging.getLogger(__name__)
        
        # 初始化计算器
        self.var_calculator = VarCalculator()
        self.cvar_calculator = CVarCalculator()
        self.volatility_calculator = VolatilityCalculator()
        self.correlation_calculator = CorrelationCalculator()
        self.drawdown_calculator = DrawdownCalculator()
        
        # 计算任务管理
        self._calculation_semaphore = asyncio.Semaphore(self.config.max_concurrent_calculations)
        self._calculation_cache = {}
        self._calculation_history = []
    
    async def calculate_comprehensive_risk(self,
                                         portfolio_id: str,
                                         returns_data: Union[pd.DataFrame, pd.Series],
                                         weights: Optional[Dict[str, float]] = None,
                                         confidence_levels: List[float] = None) -> Dict[str, Any]:
        """
        计算综合风险指标
        
        Args:
            portfolio_id: 组合ID
            returns_data: 收益率数据
            weights: 资产权重字典
            confidence_levels: 置信水平列表
            
        Returns:
            综合风险指标结果
        """
        async with self._calculation_semaphore:
            try:
                start_time = datetime.now()
                
                if confidence_levels is None:
                    confidence_levels = [0.95, 0.99]
                
                # 数据预处理
                if isinstance(returns_data, pd.Series):
                    portfolio_returns = returns_data
                    asset_returns = None
                elif isinstance(returns_data, pd.DataFrame):
                    if weights:
                        # 计算组合收益率
                        portfolio_returns = self._calculate_weighted_portfolio_returns(returns_data, weights)
                    else:
                        # 使用等权重
                        portfolio_returns = returns_data.mean(axis=1)
                    asset_returns = returns_data
                else:
                    raise ValueError("不支持的收益率数据格式")
                
                # 并行计算各种风险指标
                calculation_tasks = []
                
                # VaR计算任务
                for confidence_level in confidence_levels:
                    for method in self.config.var_methods:
                        task = self._calculate_var_with_error_handling(
                            portfolio_returns, confidence_level, method
                        )
                        calculation_tasks.append(('var', confidence_level, method, task))
                
                # CVaR计算任务  
                for confidence_level in confidence_levels:
                    for method in self.config.cvar_methods:
                        cvar_method = CVarMethod(method)
                        task = self._calculate_cvar_with_error_handling(
                            portfolio_returns, confidence_level, cvar_method
                        )
                        calculation_tasks.append(('cvar', confidence_level, method, task))
                
                # 波动率计算任务
                for method in self.config.volatility_methods:
                    task = self._calculate_volatility_with_error_handling(
                        portfolio_returns, method
                    )
                    calculation_tasks.append(('volatility', None, method, task))
                
                # 回撤分析任务
                task = self._calculate_drawdown_with_error_handling(portfolio_returns)
                calculation_tasks.append(('drawdown', None, 'comprehensive', task))
                
                # 相关性分析任务（如果有多资产数据）
                if asset_returns is not None:
                    for method in ['pearson', 'spearman']:
                        corr_method = CorrelationMethod(method)
                        task = self._calculate_correlation_with_error_handling(
                            asset_returns, corr_method
                        )
                        calculation_tasks.append(('correlation', None, method, task))
                
                # 执行所有计算任务
                results = await asyncio.gather(*[task[3] for task in calculation_tasks], return_exceptions=True)
                
                # 整理计算结果
                comprehensive_results = {
                    'portfolio_id': portfolio_id,
                    'calculation_timestamp': start_time,
                    'var_results': {},
                    'cvar_results': {},
                    'volatility_results': {},
                    'correlation_results': {},
                    'drawdown_results': {},
                    'summary_metrics': {}
                }
                
                # 处理结果
                for i, (metric_type, confidence_level, method, _) in enumerate(calculation_tasks):
                    result = results[i]
                    
                    if isinstance(result, Exception):
                        self.logger.warning(f"{metric_type}计算失败 ({method}): {result}")
                        continue
                    
                    # 根据指标类型存储结果
                    if metric_type == 'var':
                        key = f'{method}_{confidence_level}'
                        comprehensive_results['var_results'][key] = result
                    elif metric_type == 'cvar':
                        key = f'{method}_{confidence_level}'
                        comprehensive_results['cvar_results'][key] = result
                    elif metric_type == 'volatility':
                        comprehensive_results['volatility_results'][method] = result
                    elif metric_type == 'correlation':
                        comprehensive_results['correlation_results'][method] = result
                    elif metric_type == 'drawdown':
                        comprehensive_results['drawdown_results'] = result
                
                # 生成汇总指标
                summary_metrics = await self._generate_summary_metrics(comprehensive_results)
                comprehensive_results['summary_metrics'] = summary_metrics
                
                # 计算耗时
                calculation_time = (datetime.now() - start_time).total_seconds()
                comprehensive_results['calculation_time_seconds'] = calculation_time
                
                # 记录计算历史
                self._calculation_history.append({
                    'portfolio_id': portfolio_id,
                    'timestamp': start_time,
                    'calculation_time': calculation_time,
                    'metrics_calculated': len([r for r in results if not isinstance(r, Exception)])
                })
                
                return comprehensive_results
                
            except Exception as e:
                self.logger.error(f"综合风险计算失败: {e}")
                raise
    
    def _calculate_weighted_portfolio_returns(self, returns_df: pd.DataFrame, weights: Dict[str, float]) -> pd.Series:
        """计算加权组合收益率"""
        weighted_returns = pd.Series(0, index=returns_df.index)
        
        for asset, weight in weights.items():
            if asset in returns_df.columns:
                weighted_returns += returns_df[asset] * weight
            else:
                self.logger.warning(f"资产 {asset} 不在收益率数据中")
        
        return weighted_returns
    
    async def _calculate_var_with_error_handling(self, returns: pd.Series, confidence_level: float, method: str):
        """带错误处理的VaR计算"""
        try:
            return await self.var_calculator.calculate_var(returns, confidence_level, method)
        except Exception as e:
            self.logger.warning(f"VaR计算失败 ({method}, {confidence_level}): {e}")
            return None
    
    async def _calculate_cvar_with_error_handling(self, returns: pd.Series, confidence_level: float, method: CVarMethod):
        """带错误处理的CVaR计算"""
        try:
            return await self.cvar_calculator.calculate_cvar(returns, confidence_level, method)
        except Exception as e:
            self.logger.warning(f"CVaR计算失败 ({method.value}, {confidence_level}): {e}")
            return None
    
    async def _calculate_volatility_with_error_handling(self, returns: pd.Series, method: str):
        """带错误处理的波动率计算"""
        try:
            return await self.volatility_calculator.calculate_volatility(returns, method)
        except Exception as e:
            self.logger.warning(f"波动率计算失败 ({method}): {e}")
            return None
    
    async def _calculate_correlation_with_error_handling(self, returns_df: pd.DataFrame, method: CorrelationMethod):
        """带错误处理的相关性计算"""
        try:
            return await self.correlation_calculator.calculate_correlation_matrix(returns_df, method)
        except Exception as e:
            self.logger.warning(f"相关性计算失败 ({method.value}): {e}")
            return None
    
    async def _calculate_drawdown_with_error_handling(self, returns: pd.Series):
        """带错误处理的回撤计算"""
        try:
            annual_return = returns.mean() * 252
            return await self.drawdown_calculator.calculate_drawdown_analysis(returns, is_returns=True, annual_return=annual_return)
        except Exception as e:
            self.logger.warning(f"回撤计算失败: {e}")
            return None
    
    async def _generate_summary_metrics(self, comprehensive_results: Dict[str, Any]) -> Dict[str, Any]:
        """生成汇总风险指标"""
        try:
            summary = {}
            
            # VaR汇总
            var_results = comprehensive_results.get('var_results', {})
            if var_results:
                var_95_values = [r for k, r in var_results.items() if '0.95' in k and r is not None]
                if var_95_values:
                    summary['average_var_95'] = float(np.mean(var_95_values))
                    summary['max_var_95'] = float(max(var_95_values))
                    summary['min_var_95'] = float(min(var_95_values))
            
            # CVaR汇总
            cvar_results = comprehensive_results.get('cvar_results', {})
            if cvar_results:
                cvar_95_values = [r.cvar_value for k, r in cvar_results.items() if '0.95' in k and r is not None]
                if cvar_95_values:
                    summary['average_cvar_95'] = float(np.mean(cvar_95_values))
                    summary['max_cvar_95'] = float(max(cvar_95_values))
                    summary['min_cvar_95'] = float(min(cvar_95_values))
            
            # 波动率汇总
            vol_results = comprehensive_results.get('volatility_results', {})
            if vol_results:
                vol_values = [r for r in vol_results.values() if r is not None]
                if vol_values:
                    summary['average_volatility'] = float(np.mean(vol_values))
                    summary['volatility_range'] = float(max(vol_values) - min(vol_values))
            
            # 回撤汇总
            drawdown_results = comprehensive_results.get('drawdown_results')
            if drawdown_results and drawdown_results is not None:
                summary.update({
                    'max_drawdown': drawdown_results.max_drawdown,
                    'current_drawdown': drawdown_results.current_drawdown,
                    'drawdown_frequency': drawdown_results.drawdown_frequency,
                    'pain_index': drawdown_results.pain_index
                })
                
                if drawdown_results.calmar_ratio:
                    summary['calmar_ratio'] = drawdown_results.calmar_ratio
            
            # 相关性汇总
            corr_results = comprehensive_results.get('correlation_results', {})
            if corr_results:
                for method, result in corr_results.items():
                    if result and result is not None:
                        # 计算平均相关性（排除对角线）
                        corr_matrix = result.correlation_matrix
                        n = corr_matrix.shape[0]
                        if n > 1:
                            upper_tri = corr_matrix[np.triu_indices(n, k=1)]
                            summary[f'average_correlation_{method}'] = float(np.mean(upper_tri))
                            summary[f'max_correlation_{method}'] = float(np.max(upper_tri))
            
            # 风险评级
            risk_score = self._calculate_risk_score(summary)
            summary['overall_risk_score'] = risk_score
            summary['risk_level'] = self._interpret_risk_score(risk_score)
            
            return summary
            
        except Exception as e:
            self.logger.error(f"汇总指标生成失败: {e}")
            return {}
    
    def _calculate_risk_score(self, summary_metrics: Dict[str, Any]) -> float:
        """计算综合风险评分 (0-100分，分数越高风险越大)"""
        score = 0
        weights = {
            'var_component': 0.25,
            'volatility_component': 0.20,
            'drawdown_component': 0.30,
            'correlation_component': 0.15,
            'frequency_component': 0.10
        }
        
        # VaR成分评分
        if 'max_var_95' in summary_metrics:
            var_score = min(abs(summary_metrics['max_var_95']) * 100, 100)  # VaR转换为百分比评分
            score += var_score * weights['var_component']
        
        # 波动率成分评分
        if 'average_volatility' in summary_metrics:
            vol_score = min(summary_metrics['average_volatility'] * 100, 100)
            score += vol_score * weights['volatility_component']
        
        # 回撤成分评分
        if 'max_drawdown' in summary_metrics:
            drawdown_score = min(abs(summary_metrics['max_drawdown']) * 100, 100)
            score += drawdown_score * weights['drawdown_component']
        
        # 相关性成分评分
        if 'average_correlation_pearson' in summary_metrics:
            corr_score = abs(summary_metrics['average_correlation_pearson']) * 50  # 高相关性增加系统风险
            score += corr_score * weights['correlation_component']
        
        # 频率成分评分
        if 'drawdown_frequency' in summary_metrics:
            freq_score = min(summary_metrics['drawdown_frequency'] * 10, 100)  # 频繁回撤增加风险
            score += freq_score * weights['frequency_component']
        
        return min(score, 100)  # 确保评分不超过100
    
    def _interpret_risk_score(self, risk_score: float) -> str:
        """解释风险评分"""
        if risk_score >= 80:
            return "极高风险"
        elif risk_score >= 60:
            return "高风险"
        elif risk_score >= 40:
            return "中等风险"
        elif risk_score >= 20:
            return "低风险"
        else:
            return "极低风险"
    
    async def calculate_stress_test_metrics(self,
                                          returns: pd.Series,
                                          stress_scenarios: List[Dict[str, float]]) -> Dict[str, Any]:
        """
        压力测试风险指标计算
        
        Args:
            returns: 基准收益率序列
            stress_scenarios: 压力情景列表
            
        Returns:
            压力测试结果
        """
        try:
            if not self.config.enable_stress_testing:
                return {'stress_testing_disabled': True}
            
            stress_results = {}
            
            # 基准情况
            baseline_analysis = await self.calculate_comprehensive_risk(
                'stress_baseline', returns
            )
            stress_results['baseline'] = baseline_analysis
            
            # 压力情景测试
            for i, scenario in enumerate(stress_scenarios):
                scenario_name = scenario.get('name', f'stress_scenario_{i+1}')
                
                # 应用压力情景
                stressed_returns = self._apply_stress_to_returns(returns, scenario)
                
                # 计算压力情景下的风险指标
                scenario_analysis = await self.calculate_comprehensive_risk(
                    f'stress_{scenario_name}', stressed_returns
                )
                
                # 计算与基准的差异
                scenario_diff = self._calculate_stress_impact(
                    baseline_analysis['summary_metrics'],
                    scenario_analysis['summary_metrics']
                )
                
                stress_results[scenario_name] = {
                    'scenario_parameters': scenario,
                    'risk_metrics': scenario_analysis,
                    'impact_vs_baseline': scenario_diff
                }
            
            # 生成压力测试汇总报告
            stress_summary = await self._generate_stress_test_summary(stress_results)
            stress_results['summary'] = stress_summary
            
            return stress_results
            
        except Exception as e:
            self.logger.error(f"压力测试失败: {e}")
            raise
    
    def _apply_stress_to_returns(self, returns: pd.Series, scenario: Dict[str, float]) -> pd.Series:
        """对收益率应用压力情景"""
        stressed_returns = returns.copy()
        
        # 市场冲击
        if 'market_shock' in scenario:
            # 在第一天应用一次性冲击
            stressed_returns.iloc[0] += scenario['market_shock']
        
        # 波动率冲击
        if 'volatility_shock' in scenario:
            vol_multiplier = scenario['volatility_shock']
            mean_return = returns.mean()
            excess_returns = returns - mean_return
            stressed_returns = mean_return + excess_returns * vol_multiplier
        
        # 相关性冲击（简化处理）
        if 'correlation_shock' in scenario:
            # 这里应该与其他资产的收益率数据结合处理
            # 简化为增加系统性风险
            systematic_shock = scenario['correlation_shock']
            stressed_returns += np.random.normal(0, abs(systematic_shock) * 0.01, len(returns))
        
        return stressed_returns
    
    def _calculate_stress_impact(self, baseline_metrics: Dict[str, Any], 
                               scenario_metrics: Dict[str, Any]) -> Dict[str, float]:
        """计算压力情景对风险指标的影响"""
        impact = {}
        
        # 关键风险指标的变化
        key_metrics = ['max_var_95', 'max_cvar_95', 'average_volatility', 'max_drawdown', 'overall_risk_score']
        
        for metric in key_metrics:
            if metric in baseline_metrics and metric in scenario_metrics:
                baseline_val = baseline_metrics[metric]
                scenario_val = scenario_metrics[metric]
                
                if baseline_val != 0:
                    change_pct = (scenario_val - baseline_val) / abs(baseline_val) * 100
                    impact[f'{metric}_change_pct'] = change_pct
                    impact[f'{metric}_absolute_change'] = scenario_val - baseline_val
        
        return impact
    
    async def _generate_stress_test_summary(self, stress_results: Dict[str, Any]) -> Dict[str, Any]:
        """生成压力测试汇总报告"""
        try:
            if 'baseline' not in stress_results:
                return {}
            
            baseline_score = stress_results['baseline']['summary_metrics'].get('overall_risk_score', 0)
            
            scenario_scores = []
            worst_scenario = None
            best_scenario = None
            
            for scenario_name, scenario_data in stress_results.items():
                if scenario_name in ['baseline', 'summary']:
                    continue
                
                scenario_score = scenario_data['risk_metrics']['summary_metrics'].get('overall_risk_score', 0)
                scenario_scores.append(scenario_score)
                
                if worst_scenario is None or scenario_score > worst_scenario['score']:
                    worst_scenario = {'name': scenario_name, 'score': scenario_score}
                
                if best_scenario is None or scenario_score < best_scenario['score']:
                    best_scenario = {'name': scenario_name, 'score': scenario_score}
            
            summary = {
                'baseline_risk_score': baseline_score,
                'stress_test_count': len(scenario_scores),
                'worst_case_scenario': worst_scenario,
                'best_case_scenario': best_scenario
            }
            
            if scenario_scores:
                summary.update({
                    'average_stress_score': float(np.mean(scenario_scores)),
                    'max_stress_impact': float(max(scenario_scores) - baseline_score),
                    'stress_score_volatility': float(np.std(scenario_scores)),
                    'scenarios_worse_than_baseline': sum(1 for score in scenario_scores if score > baseline_score)
                })
            
            return summary
            
        except Exception as e:
            self.logger.error(f"压力测试汇总生成失败: {e}")
            return {}
    
    async def generate_risk_report(self,
                                 portfolio_id: str,
                                 returns_data: Union[pd.DataFrame, pd.Series],
                                 report_type: str = "comprehensive") -> Dict[str, Any]:
        """
        生成风险报告
        
        Args:
            portfolio_id: 组合ID
            returns_data: 收益率数据
            report_type: 报告类型 (comprehensive/summary/executive)
            
        Returns:
            结构化风险报告
        """
        try:
            # 计算综合风险指标
            risk_metrics = await self.calculate_comprehensive_risk(portfolio_id, returns_data)
            
            # 根据报告类型生成不同详细程度的报告
            if report_type == "executive":
                return self._generate_executive_summary(risk_metrics)
            elif report_type == "summary":
                return self._generate_summary_report(risk_metrics)
            else:  # comprehensive
                return self._generate_comprehensive_report(risk_metrics)
                
        except Exception as e:
            self.logger.error(f"风险报告生成失败: {e}")
            raise
    
    def _generate_executive_summary(self, risk_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """生成高管摘要报告"""
        summary = risk_metrics.get('summary_metrics', {})
        
        return {
            'portfolio_id': risk_metrics.get('portfolio_id'),
            'report_date': datetime.now().isoformat(),
            'overall_risk_level': summary.get('risk_level', '未知'),
            'risk_score': summary.get('overall_risk_score', 0),
            'key_indicators': {
                'maximum_potential_loss_95': summary.get('max_var_95'),
                'expected_shortfall_95': summary.get('max_cvar_95'),
                'maximum_historical_drawdown': summary.get('max_drawdown'),
                'current_drawdown_status': summary.get('current_drawdown', 0)
            },
            'risk_assessment': self._generate_risk_assessment(summary),
            'recommendations': self._generate_risk_recommendations(summary)
        }
    
    def _generate_summary_report(self, risk_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """生成汇总报告"""
        return {
            'portfolio_id': risk_metrics.get('portfolio_id'),
            'calculation_timestamp': risk_metrics.get('calculation_timestamp'),
            'summary_metrics': risk_metrics.get('summary_metrics', {}),
            'var_summary': self._summarize_var_results(risk_metrics.get('var_results', {})),
            'cvar_summary': self._summarize_cvar_results(risk_metrics.get('cvar_results', {})),
            'drawdown_summary': self._summarize_drawdown_results(risk_metrics.get('drawdown_results')),
            'volatility_summary': self._summarize_volatility_results(risk_metrics.get('volatility_results', {}))
        }
    
    def _generate_comprehensive_report(self, risk_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """生成详细报告"""
        # 返回完整的风险指标结果
        return risk_metrics
    
    def _generate_risk_assessment(self, summary_metrics: Dict[str, Any]) -> List[str]:
        """生成风险评估意见"""
        assessments = []
        
        risk_score = summary_metrics.get('overall_risk_score', 0)
        max_drawdown = summary_metrics.get('max_drawdown', 0)
        current_drawdown = summary_metrics.get('current_drawdown', 0)
        
        # 综合风险评估
        if risk_score > 80:
            assessments.append("组合面临极高风险，需要立即采取风控措施")
        elif risk_score > 60:
            assessments.append("组合风险较高，建议加强风险监控")
        elif risk_score > 40:
            assessments.append("组合风险处于中等水平，保持适当监控")
        else:
            assessments.append("组合风险相对较低，可适当提升风险敞口")
        
        # 回撤风险评估
        if abs(max_drawdown) > 0.20:
            assessments.append("历史最大回撤超过20%，需要关注下行风险控制")
        
        if abs(current_drawdown) > 0.10:
            assessments.append("当前处于回撤状态，建议密切监控")
        
        # 波动率评估
        if 'average_volatility' in summary_metrics and summary_metrics['average_volatility'] > 0.30:
            assessments.append("组合波动率较高，收益稳定性需要关注")
        
        return assessments
    
    def _generate_risk_recommendations(self, summary_metrics: Dict[str, Any]) -> List[str]:
        """生成风险管理建议"""
        recommendations = []
        
        risk_score = summary_metrics.get('overall_risk_score', 0)
        
        if risk_score > 70:
            recommendations.extend([
                "建议降低组合整体仓位",
                "增加防御性资产配置",
                "设置更严格的止损机制",
                "提高现金比例"
            ])
        elif risk_score > 50:
            recommendations.extend([
                "适当调整高风险资产权重",
                "加强组合分散化",
                "设置动态止损位"
            ])
        
        if 'max_correlation_pearson' in summary_metrics and summary_metrics['max_correlation_pearson'] > 0.8:
            recommendations.append("资产间相关性过高，建议增加不相关资产")
        
        if 'drawdown_frequency' in summary_metrics and summary_metrics['drawdown_frequency'] > 5:
            recommendations.append("回撤频率较高，建议优化策略参数")
        
        return recommendations
    
    def _summarize_var_results(self, var_results: Dict[str, Any]) -> Dict[str, Any]:
        """汇总VaR结果"""
        if not var_results:
            return {}
        
        valid_results = {k: v for k, v in var_results.items() if v is not None}
        
        if not valid_results:
            return {'no_valid_results': True}
        
        return {
            'methods_calculated': list(valid_results.keys()),
            'var_range_95': {
                'min': min([v for k, v in valid_results.items() if '0.95' in k]),
                'max': max([v for k, v in valid_results.items() if '0.95' in k])
            } if any('0.95' in k for k in valid_results.keys()) else {},
            'method_consistency': self._calculate_method_consistency([v for v in valid_results.values()])
        }
    
    def _summarize_cvar_results(self, cvar_results: Dict[str, Any]) -> Dict[str, Any]:
        """汇总CVaR结果"""
        if not cvar_results:
            return {}
        
        valid_results = {k: v for k, v in cvar_results.items() if v is not None}
        
        if not valid_results:
            return {'no_valid_results': True}
        
        cvar_values = [r.cvar_value for r in valid_results.values()]
        
        return {
            'methods_calculated': list(valid_results.keys()),
            'cvar_statistics': {
                'mean': float(np.mean(cvar_values)),
                'std': float(np.std(cvar_values)),
                'min': float(min(cvar_values)),
                'max': float(max(cvar_values))
            },
            'method_consistency': self._calculate_method_consistency(cvar_values)
        }
    
    def _summarize_drawdown_results(self, drawdown_results: Any) -> Dict[str, Any]:
        """汇总回撤结果"""
        if not drawdown_results:
            return {}
        
        return {
            'max_drawdown': drawdown_results.max_drawdown,
            'average_drawdown': drawdown_results.average_drawdown,
            'drawdown_frequency': drawdown_results.drawdown_frequency,
            'max_recovery_time': drawdown_results.max_recovery_time,
            'current_status': 'in_drawdown' if drawdown_results.current_drawdown < -0.01 else 'recovered',
            'pain_index': drawdown_results.pain_index,
            'calmar_ratio': drawdown_results.calmar_ratio
        }
    
    def _summarize_volatility_results(self, vol_results: Dict[str, Any]) -> Dict[str, Any]:
        """汇总波动率结果"""
        if not vol_results:
            return {}
        
        valid_results = {k: v for k, v in vol_results.items() if v is not None}
        
        if not valid_results:
            return {'no_valid_results': True}
        
        vol_values = list(valid_results.values())
        
        return {
            'methods_calculated': list(valid_results.keys()),
            'volatility_statistics': {
                'mean': float(np.mean(vol_values)),
                'range': float(max(vol_values) - min(vol_values)),
                'coefficient_of_variation': float(np.std(vol_values) / np.mean(vol_values)) if np.mean(vol_values) > 0 else 0
            },
            'method_consistency': self._calculate_method_consistency(vol_values)
        }
    
    def _calculate_method_consistency(self, values: List[float]) -> float:
        """计算不同方法结果的一致性"""
        if len(values) < 2:
            return 1.0
        
        # 使用变异系数衡量一致性
        mean_val = np.mean(values)
        std_val = np.std(values)
        
        if mean_val == 0:
            return 1.0 if std_val == 0 else 0.0
        
        cv = std_val / abs(mean_val)
        consistency = max(0, 1 - cv)  # 变异系数越小，一致性越高
        
        return float(consistency)
    
    async def get_calculation_statistics(self) -> Dict[str, Any]:
        """获取计算引擎统计信息"""
        return {
            'total_calculations': len(self._calculation_history),
            'cache_size': len(self._calculation_cache),
            'recent_calculations': self._calculation_history[-10:] if self._calculation_history else [],
            'average_calculation_time': float(np.mean([calc['calculation_time'] for calc in self._calculation_history])) if self._calculation_history else 0,
            'calculator_health': {
                'var_calculator': await self.var_calculator.get_health_status(),
                'cvar_calculator': await self.cvar_calculator.get_health_status(),
                'volatility_calculator': await self.volatility_calculator.get_health_status(),
                'correlation_calculator': await self.correlation_calculator.get_health_status(),
                'drawdown_calculator': await self.drawdown_calculator.get_health_status()
            }
        }
    
    async def clear_all_caches(self):
        """清空所有计算器缓存"""
        await asyncio.gather(
            self.var_calculator.clear_cache(),
            self.cvar_calculator.clear_cache(),
            self.volatility_calculator.clear_cache(),
            self.correlation_calculator.clear_cache(),
            self.drawdown_calculator.clear_cache()
        )
        self._calculation_cache.clear()
        self.logger.info("所有风险计算器缓存已清空")
    
    async def get_health_status(self) -> Dict[str, Any]:
        """获取引擎健康状态"""
        try:
            calculator_statuses = await asyncio.gather(
                self.var_calculator.get_health_status(),
                self.cvar_calculator.get_health_status(),
                self.volatility_calculator.get_health_status(),
                self.correlation_calculator.get_health_status(),
                self.drawdown_calculator.get_health_status(),
                return_exceptions=True
            )
            
            all_healthy = all(
                not isinstance(status, Exception) and status.get('status') == 'healthy' 
                for status in calculator_statuses
            )
            
            return {
                'engine_status': 'healthy' if all_healthy else 'degraded',
                'active_calculations': self.config.max_concurrent_calculations - self._calculation_semaphore._value,
                'cache_size': len(self._calculation_cache),
                'config': {
                    'caching_enabled': self.config.enable_caching,
                    'stress_testing_enabled': self.config.enable_stress_testing,
                    'max_concurrent': self.config.max_concurrent_calculations
                },
                'calculators': {
                    'var_calculator': calculator_statuses[0] if not isinstance(calculator_statuses[0], Exception) else 'error',
                    'cvar_calculator': calculator_statuses[1] if not isinstance(calculator_statuses[1], Exception) else 'error',
                    'volatility_calculator': calculator_statuses[2] if not isinstance(calculator_statuses[2], Exception) else 'error',
                    'correlation_calculator': calculator_statuses[3] if not isinstance(calculator_statuses[3], Exception) else 'error',
                    'drawdown_calculator': calculator_statuses[4] if not isinstance(calculator_statuses[4], Exception) else 'error'
                }
            }
            
        except Exception as e:
            self.logger.error(f"健康状态检查失败: {e}")
            return {'engine_status': 'error', 'error': str(e)}