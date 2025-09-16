"""
Performance Analysis Implementation

Version: 1.0.0
Last Update: 2025-08-28
Author: Portfolio Service Team
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any, Tuple
from decimal import Decimal
import asyncio
import logging
from datetime import datetime, timedelta
from scipy import stats

from L_SERVICE.portfolio_service.interfaces.portfolio_interfaces import IPerformanceAnalyzer
from L_SERVICE.portfolio_service.models.portfolio_models import PortfolioPerformance
from L_SERVICE.base.decorators.service_decorators import (
    track_performance, handle_service_errors,
    with_caching, validate_inputs, with_rate_limiting
)


class PerformanceAnalyzer(IPerformanceAnalyzer):
    """组合绩效分析器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._performance_cache = {}
        self._benchmark_data = {}
    
    @track_performance
    @handle_service_errors
    @with_caching(ttl_seconds=600)
    @validate_inputs
    @with_rate_limiting(max_calls=50, window_seconds=60)
    async def calculate_performance_metrics(self,
                                          portfolio_id: str,
                                          returns: List[Decimal],
                                          benchmark_returns: Optional[List[Decimal]] = None,
                                          risk_free_rate: Optional[Decimal] = None) -> PortfolioPerformance:
        """计算完整绩效指标"""
        
        try:
            if not returns:
                raise ValueError("收益率数据为空")
            
            returns_array = np.array([float(r) for r in returns])
            risk_free = float(risk_free_rate or Decimal('0.03'))  # 默认3%无风险利率
            
            # 基础统计指标
            total_return = float((np.prod(1 + returns_array) - 1))
            annualized_return = float((1 + total_return) ** (252 / len(returns_array)) - 1)
            volatility = float(np.std(returns_array) * np.sqrt(252))
            
            # 夏普比率
            sharpe_ratio = (annualized_return - risk_free) / volatility if volatility > 0 else 0
            
            # 最大回撤
            cumulative_returns = np.cumprod(1 + returns_array)
            running_max = np.maximum.accumulate(cumulative_returns)
            drawdowns = (cumulative_returns - running_max) / running_max
            max_drawdown = float(np.min(drawdowns))
            
            # 找到最大回撤的开始和结束日期
            max_dd_idx = np.argmin(drawdowns)
            max_dd_start_idx = np.argmax(running_max[:max_dd_idx+1])
            
            # Calmar比率
            calmar_ratio = annualized_return / abs(max_drawdown) if max_drawdown != 0 else 0
            
            # Sortino比率
            downside_returns = returns_array[returns_array < 0]
            downside_volatility = float(np.std(downside_returns) * np.sqrt(252)) if len(downside_returns) > 0 else 0
            sortino_ratio = (annualized_return - risk_free) / downside_volatility if downside_volatility > 0 else 0
            
            # VaR和CVaR (95%置信度)
            var_95 = float(np.percentile(returns_array, 5))
            cvar_95 = float(np.mean(returns_array[returns_array <= var_95]))
            
            # 偏度和峰度
            skewness = float(stats.skew(returns_array))
            kurtosis = float(stats.kurtosis(returns_array))
            
            # 基准相关指标
            beta, alpha, tracking_error, information_ratio = 0.0, 0.0, 0.0, 0.0
            if benchmark_returns and len(benchmark_returns) == len(returns):
                benchmark_array = np.array([float(r) for r in benchmark_returns])
                
                # 贝塔系数
                covariance = np.cov(returns_array, benchmark_array)[0, 1]
                benchmark_variance = np.var(benchmark_array)
                beta = covariance / benchmark_variance if benchmark_variance > 0 else 0
                
                # 阿尔法
                benchmark_annualized = float((np.prod(1 + benchmark_array) - 1) * (252 / len(benchmark_array)))
                alpha = annualized_return - (risk_free + beta * (benchmark_annualized - risk_free))
                
                # 跟踪误差
                active_returns = returns_array - benchmark_array
                tracking_error = float(np.std(active_returns) * np.sqrt(252))
                
                # 信息比率
                information_ratio = float(np.mean(active_returns)) / np.std(active_returns) if np.std(active_returns) > 0 else 0
                information_ratio *= np.sqrt(252)  # 年化
            
            # 胜率统计
            win_rate = float(np.mean(returns_array > 0))
            positive_periods = len(returns_array[returns_array > 0])
            negative_periods = len(returns_array[returns_array < 0])
            
            # 创建绩效对象
            performance = PortfolioPerformance(
                portfolio_id=portfolio_id,
                start_date=datetime.now() - timedelta(days=len(returns_array)),
                end_date=datetime.now(),
                total_return=Decimal(str(total_return)),
                annualized_return=Decimal(str(annualized_return)),
                volatility=Decimal(str(volatility)),
                sharpe_ratio=Decimal(str(sharpe_ratio)),
                max_drawdown=Decimal(str(max_drawdown)),
                calmar_ratio=Decimal(str(calmar_ratio)),
                sortino_ratio=Decimal(str(sortino_ratio)),
                beta=Decimal(str(beta)),
                alpha=Decimal(str(alpha)),
                tracking_error=Decimal(str(tracking_error)),
                information_ratio=Decimal(str(information_ratio)),
                var_95=Decimal(str(var_95)),
                cvar_95=Decimal(str(cvar_95)),
                skewness=Decimal(str(skewness)),
                kurtosis=Decimal(str(kurtosis)),
                win_rate=Decimal(str(win_rate)),
                profit_loss_ratio=Decimal(str(abs(np.mean(returns_array[returns_array > 0])) / abs(np.mean(returns_array[returns_array < 0])) if negative_periods > 0 else 0)),
                performance_metadata={
                    'periods': len(returns_array),
                    'positive_periods': int(positive_periods),
                    'negative_periods': int(negative_periods),
                    'max_single_gain': float(np.max(returns_array)),
                    'max_single_loss': float(np.min(returns_array)),
                    'avg_gain': float(np.mean(returns_array[returns_array > 0])) if positive_periods > 0 else 0,
                    'avg_loss': float(np.mean(returns_array[returns_array < 0])) if negative_periods > 0 else 0,
                    'max_dd_start_date': str(datetime.now() - timedelta(days=len(returns_array) - max_dd_start_idx)),
                    'max_dd_end_date': str(datetime.now() - timedelta(days=len(returns_array) - max_dd_idx))
                }
            )
            
            self.logger.info(f"绩效分析完成 - 组合: {portfolio_id}, 年化收益: {annualized_return:.4f}, "
                           f"夏普比率: {sharpe_ratio:.4f}, 最大回撤: {max_drawdown:.4f}")
            
            return performance
            
        except Exception as e:
            self.logger.error(f"绩效分析失败: {str(e)}")
            raise
    
    async def calculate_sharpe_ratio(self,
                                   returns: List[Decimal],
                                   risk_free_rate: Decimal) -> Decimal:
        """计算夏普比率"""
        
        try:
            if not returns:
                return Decimal('0')
            
            returns_array = np.array([float(r) for r in returns])
            excess_returns = returns_array - float(risk_free_rate) / 252  # 日化无风险利率
            
            if len(excess_returns) > 1 and np.std(excess_returns) > 0:
                sharpe = float(np.mean(excess_returns) / np.std(excess_returns) * np.sqrt(252))
                return Decimal(str(sharpe))
            else:
                return Decimal('0')
                
        except Exception as e:
            self.logger.error(f"夏普比率计算失败: {str(e)}")
            return Decimal('0')
    
    async def calculate_max_drawdown(self, values: List[Decimal]) -> Tuple[Decimal, datetime, datetime]:
        """计算最大回撤及其时间区间"""
        
        try:
            if not values:
                return Decimal('0'), datetime.now(), datetime.now()
            
            values_array = np.array([float(v) for v in values])
            
            # 计算累计最高点
            running_max = np.maximum.accumulate(values_array)
            
            # 计算回撤
            drawdowns = (values_array - running_max) / running_max
            
            # 找到最大回撤
            max_drawdown = float(np.min(drawdowns))
            max_dd_idx = np.argmin(drawdowns)
            
            # 找到回撤开始点（之前的最高点）
            max_dd_start_idx = np.argmax(running_max[:max_dd_idx+1])
            
            # 计算日期
            base_date = datetime.now()
            start_date = base_date - timedelta(days=len(values) - max_dd_start_idx)
            end_date = base_date - timedelta(days=len(values) - max_dd_idx)
            
            return Decimal(str(max_drawdown)), start_date, end_date
            
        except Exception as e:
            self.logger.error(f"最大回撤计算失败: {str(e)}")
            return Decimal('0'), datetime.now(), datetime.now()
    
    async def calculate_value_at_risk(self,
                                    returns: List[Decimal],
                                    confidence: Decimal = Decimal('0.95')) -> Decimal:
        """计算VaR"""
        
        try:
            if not returns:
                return Decimal('0')
            
            returns_array = np.array([float(r) for r in returns])
            percentile = (1 - float(confidence)) * 100
            var = float(np.percentile(returns_array, percentile))
            
            return Decimal(str(abs(var)))
            
        except Exception as e:
            self.logger.error(f"VaR计算失败: {str(e)}")
            return Decimal('0')
    
    async def calculate_beta(self,
                           portfolio_returns: List[Decimal],
                           benchmark_returns: List[Decimal]) -> Decimal:
        """计算贝塔系数"""
        
        try:
            if not portfolio_returns or not benchmark_returns or len(portfolio_returns) != len(benchmark_returns):
                return Decimal('1.0')  # 默认贝塔为1
            
            port_array = np.array([float(r) for r in portfolio_returns])
            bench_array = np.array([float(r) for r in benchmark_returns])
            
            # 协方差和基准方差
            covariance = np.cov(port_array, bench_array)[0, 1]
            benchmark_variance = np.var(bench_array)
            
            beta = covariance / benchmark_variance if benchmark_variance > 0 else 1.0
            
            return Decimal(str(beta))
            
        except Exception as e:
            self.logger.error(f"贝塔系数计算失败: {str(e)}")
            return Decimal('1.0')
    
    async def calculate_rolling_metrics(self,
                                      returns: List[Decimal],
                                      window: int = 252) -> Dict[str, List[Decimal]]:
        """计算滚动绩效指标"""
        
        try:
            if len(returns) < window:
                return {}
            
            returns_array = np.array([float(r) for r in returns])
            rolling_metrics = {
                'sharpe_ratio': [],
                'volatility': [],
                'max_drawdown': []
            }
            
            for i in range(window, len(returns_array) + 1):
                window_returns = returns_array[i-window:i]
                
                # 滚动夏普比率
                excess_returns = window_returns - 0.03/252
                sharpe = float(np.mean(excess_returns) / np.std(excess_returns) * np.sqrt(252)) if np.std(excess_returns) > 0 else 0
                rolling_metrics['sharpe_ratio'].append(Decimal(str(sharpe)))
                
                # 滚动波动率
                volatility = float(np.std(window_returns) * np.sqrt(252))
                rolling_metrics['volatility'].append(Decimal(str(volatility)))
                
                # 滚动最大回撤
                cumulative = np.cumprod(1 + window_returns)
                running_max = np.maximum.accumulate(cumulative)
                drawdowns = (cumulative - running_max) / running_max
                max_dd = float(np.min(drawdowns))
                rolling_metrics['max_drawdown'].append(Decimal(str(abs(max_dd))))
            
            return rolling_metrics
            
        except Exception as e:
            self.logger.error(f"滚动指标计算失败: {str(e)}")
            return {}
    
    async def calculate_risk_adjusted_returns(self,
                                            returns: List[Decimal],
                                            benchmark_returns: Optional[List[Decimal]] = None,
                                            risk_free_rate: Decimal = Decimal('0.03')) -> Dict[str, Decimal]:
        """计算风险调整收益指标"""
        
        try:
            returns_array = np.array([float(r) for r in returns])
            rf_rate = float(risk_free_rate)
            
            # 基础指标
            total_return = float(np.prod(1 + returns_array) - 1)
            annualized_return = float((1 + total_return) ** (252 / len(returns_array)) - 1)
            volatility = float(np.std(returns_array) * np.sqrt(252))
            
            # 夏普比率
            sharpe = (annualized_return - rf_rate) / volatility if volatility > 0 else 0
            
            # 下行波动率和Sortino比率
            negative_returns = returns_array[returns_array < 0]
            downside_volatility = float(np.std(negative_returns) * np.sqrt(252)) if len(negative_returns) > 0 else 0
            sortino = (annualized_return - rf_rate) / downside_volatility if downside_volatility > 0 else 0
            
            # 最大回撤和Calmar比率
            cumulative_returns = np.cumprod(1 + returns_array)
            running_max = np.maximum.accumulate(cumulative_returns)
            drawdowns = (cumulative_returns - running_max) / running_max
            max_drawdown = float(abs(np.min(drawdowns)))
            calmar = annualized_return / max_drawdown if max_drawdown > 0 else 0
            
            # Omega比率
            threshold = rf_rate / 252
            gains = np.sum(np.maximum(returns_array - threshold, 0))
            losses = np.sum(np.maximum(threshold - returns_array, 0))
            omega = gains / losses if losses > 0 else float('inf')
            
            risk_adjusted_metrics = {
                'sharpe_ratio': Decimal(str(sharpe)),
                'sortino_ratio': Decimal(str(sortino)),
                'calmar_ratio': Decimal(str(calmar)),
                'omega_ratio': Decimal(str(min(omega, 999.99))),  # 限制极值
                'downside_volatility': Decimal(str(downside_volatility)),
                'upside_capture': Decimal('0'),
                'downside_capture': Decimal('0')
            }
            
            # 如果有基准，计算相对指标
            if benchmark_returns and len(benchmark_returns) == len(returns):
                benchmark_array = np.array([float(r) for r in benchmark_returns])
                
                # 上行和下行捕获率
                up_periods = benchmark_array > 0
                down_periods = benchmark_array < 0
                
                if np.sum(up_periods) > 0:
                    upside_capture = np.sum(returns_array[up_periods]) / np.sum(benchmark_array[up_periods])
                    risk_adjusted_metrics['upside_capture'] = Decimal(str(upside_capture))
                
                if np.sum(down_periods) > 0:
                    downside_capture = np.sum(returns_array[down_periods]) / np.sum(benchmark_array[down_periods])
                    risk_adjusted_metrics['downside_capture'] = Decimal(str(downside_capture))
            
            return risk_adjusted_metrics
            
        except Exception as e:
            self.logger.error(f"风险调整收益计算失败: {str(e)}")
            return {}
    
    async def calculate_attribution_analysis(self,
                                           portfolio_weights: Dict[str, Decimal],
                                           portfolio_returns: Dict[str, List[Decimal]],
                                           benchmark_weights: Dict[str, Decimal],
                                           benchmark_returns: Dict[str, List[Decimal]]) -> Dict[str, Any]:
        """归因分析"""
        
        try:
            assets = list(portfolio_weights.keys())
            
            allocation_effect = {}
            selection_effect = {}
            interaction_effect = {}
            total_effect = {}
            
            for asset in assets:
                # 权重差异
                weight_diff = float(portfolio_weights.get(asset, Decimal('0')) - 
                                  benchmark_weights.get(asset, Decimal('0')))
                
                # 收益率差异
                if asset in portfolio_returns and asset in benchmark_returns:
                    port_ret = np.mean([float(r) for r in portfolio_returns[asset]])
                    bench_ret = np.mean([float(r) for r in benchmark_returns[asset]])
                    return_diff = port_ret - bench_ret
                    
                    # 配置效应
                    allocation_effect[asset] = weight_diff * bench_ret
                    
                    # 选择效应
                    selection_effect[asset] = float(benchmark_weights.get(asset, Decimal('0'))) * return_diff
                    
                    # 交互效应
                    interaction_effect[asset] = weight_diff * return_diff
                    
                    # 总效应
                    total_effect[asset] = allocation_effect[asset] + selection_effect[asset] + interaction_effect[asset]
            
            return {
                'allocation_effect': {k: Decimal(str(v)) for k, v in allocation_effect.items()},
                'selection_effect': {k: Decimal(str(v)) for k, v in selection_effect.items()},
                'interaction_effect': {k: Decimal(str(v)) for k, v in interaction_effect.items()},
                'total_effect': {k: Decimal(str(v)) for k, v in total_effect.items()},
                'summary': {
                    'total_allocation_effect': Decimal(str(sum(allocation_effect.values()))),
                    'total_selection_effect': Decimal(str(sum(selection_effect.values()))),
                    'total_interaction_effect': Decimal(str(sum(interaction_effect.values()))),
                    'total_active_return': Decimal(str(sum(total_effect.values())))
                }
            }
            
        except Exception as e:
            self.logger.error(f"归因分析失败: {str(e)}")
            return {}
    
    async def stress_test_analysis(self,
                                 portfolio_weights: Dict[str, Decimal],
                                 historical_scenarios: Dict[str, Dict[str, List[Decimal]]]) -> Dict[str, Any]:
        """压力测试分析"""
        
        try:
            stress_results = {}
            
            for scenario_name, scenario_returns in historical_scenarios.items():
                scenario_portfolio_return = Decimal('0')
                
                for asset, weight in portfolio_weights.items():
                    if asset in scenario_returns:
                        asset_returns = scenario_returns[asset]
                        if asset_returns:
                            # 使用场景中的平均收益
                            avg_scenario_return = np.mean([float(r) for r in asset_returns])
                            scenario_portfolio_return += weight * Decimal(str(avg_scenario_return))
                
                stress_results[scenario_name] = {
                    'portfolio_return': scenario_portfolio_return,
                    'impact': scenario_portfolio_return * Decimal('100')  # 百分比
                }
            
            # 排序找出最坏情况
            worst_scenario = min(stress_results.items(), 
                               key=lambda x: float(x[1]['portfolio_return']))
            
            return {
                'scenarios': stress_results,
                'worst_case': {
                    'scenario': worst_scenario[0],
                    'return': worst_scenario[1]['portfolio_return']
                },
                'stress_summary': {
                    'num_scenarios': len(stress_results),
                    'avg_stress_return': Decimal(str(np.mean([float(r['portfolio_return']) for r in stress_results.values()]))),
                    'stress_volatility': Decimal(str(np.std([float(r['portfolio_return']) for r in stress_results.values()])))
                }
            }
            
        except Exception as e:
            self.logger.error(f"压力测试分析失败: {str(e)}")
            return {}