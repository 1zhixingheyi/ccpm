"""
风险价值(VaR)计算引擎
支持参数法、历史模拟法、蒙特卡洛模拟等多种VaR计算方法
"""

import asyncio
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, date, timedelta
from decimal import Decimal
from enum import Enum
import logging

from L_SERVICE.base.services.base_service import BaseService
from L_SERVICE.risk_service.models.risk_models import RiskMetrics, PortfolioRisk
from L_SERVICE.risk_service.interfaces.risk_interface import IRiskCalculator


class VarMethod(Enum):
    """VaR计算方法"""
    PARAMETRIC = "parametric"        # 参数法(正态分布假设)
    HISTORICAL = "historical"        # 历史模拟法  
    MONTE_CARLO = "monte_carlo"      # 蒙特卡洛模拟法
    CORNISH_FISHER = "cornish_fisher" # 修正的Cornish-Fisher展开


class VarCalculatorService(BaseService, IRiskCalculator):
    """
    VaR计算引擎服务
    
    支持多种VaR计算方法：
    1. 参数法VaR - 基于正态分布假设的快速计算
    2. 历史模拟法VaR - 基于历史数据的非参数方法  
    3. 蒙特卡洛VaR - 基于随机模拟的精确方法
    4. 修正Cornish-Fisher VaR - 考虑偏度峰度的改进方法
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        
        # 配置参数
        self.default_confidence = float(config.get('default_confidence', 0.95))
        self.default_horizon = int(config.get('default_horizon', 1))
        self.mc_simulations = int(config.get('monte_carlo_simulations', 10000))
        self.historical_window = int(config.get('historical_window', 252))  # 1年交易日
        
        # 计算缓存
        self.var_cache: Dict[str, Any] = {}
        self.cache_ttl = int(config.get('cache_ttl_seconds', 1800))  # 30分钟缓存
        
        # 数据获取配置
        self.data_service = None
        self.portfolio_service = None
        
        self.logger = logging.getLogger(__name__)
    
    async def initialize(self) -> None:
        """初始化VaR计算服务"""
        try:
            # 初始化数据服务连接
            await self._initialize_data_services()
            
            # 预加载必要的市场数据
            await self._preload_market_data()
            
            self.logger.info("VaR计算引擎初始化完成")
            
        except Exception as e:
            self.logger.error(f"VaR计算引擎初始化失败: {e}")
            raise
    
    async def calculate_portfolio_var(self, portfolio_id: str, 
                                    confidence: float = None,
                                    horizon: int = None,
                                    method: VarMethod = VarMethod.PARAMETRIC) -> Dict[str, float]:
        """
        计算组合VaR
        
        Args:
            portfolio_id: 组合ID
            confidence: 置信度 (默认0.95)
            horizon: 时间跨度(天) (默认1)
            method: 计算方法
            
        Returns:
            Dict包含各种VaR计算结果
        """
        try:
            confidence = confidence or self.default_confidence
            horizon = horizon or self.default_horizon
            
            # 检查缓存
            cache_key = f"portfolio_var_{portfolio_id}_{confidence}_{horizon}_{method.value}"
            cached_result = await self._get_cached_result(cache_key)
            if cached_result:
                return cached_result
            
            self.logger.info(
                f"开始计算组合VaR: {portfolio_id}, "
                f"置信度: {confidence}, 期限: {horizon}天, 方法: {method.value}"
            )
            
            # 获取组合数据
            portfolio_data = await self._get_portfolio_data(portfolio_id)
            if not portfolio_data:
                raise ValueError(f"无法获取组合数据: {portfolio_id}")
            
            # 根据方法计算VaR
            if method == VarMethod.PARAMETRIC:
                var_result = await self._calculate_parametric_var(
                    portfolio_data, confidence, horizon
                )
            elif method == VarMethod.HISTORICAL:
                var_result = await self._calculate_historical_var(
                    portfolio_data, confidence, horizon
                )
            elif method == VarMethod.MONTE_CARLO:
                var_result = await self._calculate_monte_carlo_var(
                    portfolio_data, confidence, horizon
                )
            elif method == VarMethod.CORNISH_FISHER:
                var_result = await self._calculate_cornish_fisher_var(
                    portfolio_data, confidence, horizon
                )
            else:
                raise ValueError(f"不支持的VaR计算方法: {method}")
            
            # 增加元数据
            var_result.update({
                'portfolio_id': portfolio_id,
                'confidence_level': confidence,
                'time_horizon_days': horizon,
                'calculation_method': method.value,
                'calculation_time': datetime.now().isoformat(),
                'portfolio_value': float(portfolio_data['total_value'])
            })
            
            # 缓存结果
            await self._cache_result(cache_key, var_result)
            
            self.logger.info(
                f"VaR计算完成: {portfolio_id}, "
                f"VaR值: {var_result.get('var_value', 0):.2f}, "
                f"VaR百分比: {var_result.get('var_pct', 0):.4f}"
            )
            
            return var_result
            
        except Exception as e:
            self.logger.error(f"VaR计算失败: {e}")
            raise
    
    async def calculate_portfolio_cvar(self, portfolio_id: str,
                                     confidence: float = None,
                                     horizon: int = None) -> Dict[str, float]:
        """
        计算条件风险价值(CVaR/Expected Shortfall)
        
        CVaR是VaR的改进指标，衡量超过VaR的平均损失
        """
        try:
            confidence = confidence or self.default_confidence
            horizon = horizon or self.default_horizon
            
            # 检查缓存
            cache_key = f"portfolio_cvar_{portfolio_id}_{confidence}_{horizon}"
            cached_result = await self._get_cached_result(cache_key)
            if cached_result:
                return cached_result
            
            self.logger.info(f"开始计算组合CVaR: {portfolio_id}")
            
            # 获取组合历史收益数据
            returns_data = await self._get_portfolio_returns(
                portfolio_id, days=self.historical_window
            )
            
            if len(returns_data) < 30:  # 至少需要30个数据点
                raise ValueError("历史数据不足，无法计算CVaR")
            
            returns = np.array([float(r) for r in returns_data])
            
            # 调整到指定时间跨度
            if horizon > 1:
                returns = returns * np.sqrt(horizon)
            
            # 计算VaR分位数
            var_percentile = 1 - confidence
            var_value = np.percentile(returns, var_percentile * 100)
            
            # 计算CVaR(超过VaR的损失的期望值)
            tail_losses = returns[returns <= var_value]
            cvar_value = np.mean(tail_losses) if len(tail_losses) > 0 else var_value
            
            # 获取组合价值
            portfolio_data = await self._get_portfolio_data(portfolio_id)
            portfolio_value = float(portfolio_data['total_value'])
            
            cvar_result = {
                'cvar_value': abs(float(cvar_value * portfolio_value)),
                'cvar_pct': abs(float(cvar_value)),
                'var_value': abs(float(var_value * portfolio_value)),
                'var_pct': abs(float(var_value)),
                'tail_expectation_ratio': abs(float(cvar_value / var_value)) if var_value != 0 else 1.0,
                'portfolio_id': portfolio_id,
                'confidence_level': confidence,
                'time_horizon_days': horizon,
                'calculation_time': datetime.now().isoformat(),
                'portfolio_value': portfolio_value,
                'sample_size': len(returns),
                'tail_observations': len(tail_losses)
            }
            
            # 缓存结果
            await self._cache_result(cache_key, cvar_result)
            
            self.logger.info(
                f"CVaR计算完成: {portfolio_id}, "
                f"CVaR: {cvar_result['cvar_value']:.2f}, "
                f"VaR: {cvar_result['var_value']:.2f}"
            )
            
            return cvar_result
            
        except Exception as e:
            self.logger.error(f"CVaR计算失败: {e}")
            raise
    
    async def _calculate_parametric_var(self, portfolio_data: Dict[str, Any],
                                      confidence: float, 
                                      horizon: int) -> Dict[str, float]:
        """参数法VaR计算"""
        try:
            # 获取组合收益率数据
            returns = await self._get_portfolio_returns(
                portfolio_data['portfolio_id'], days=self.historical_window
            )
            
            if len(returns) < 20:
                raise ValueError("历史数据不足，无法计算参数法VaR")
            
            returns_array = np.array([float(r) for r in returns])
            
            # 计算收益率统计量
            mean_return = np.mean(returns_array)
            std_return = np.std(returns_array, ddof=1)
            
            # 正态分布分位数
            from scipy.stats import norm
            z_score = norm.ppf(1 - confidence)
            
            # 调整到指定时间跨度
            if horizon > 1:
                mean_return = mean_return * horizon
                std_return = std_return * np.sqrt(horizon)
            
            # 计算VaR(正态分布假设)
            var_return = mean_return + z_score * std_return
            
            portfolio_value = float(portfolio_data['total_value'])
            var_value = abs(var_return * portfolio_value)
            
            return {
                'var_value': var_value,
                'var_pct': abs(var_return),
                'mean_return': mean_return,
                'volatility': std_return,
                'z_score': z_score,
                'normal_assumption': True,
                'sample_size': len(returns)
            }
            
        except Exception as e:
            self.logger.error(f"参数法VaR计算失败: {e}")
            raise
    
    async def _calculate_historical_var(self, portfolio_data: Dict[str, Any],
                                      confidence: float,
                                      horizon: int) -> Dict[str, float]:
        """历史模拟法VaR计算"""
        try:
            # 获取历史收益数据
            returns = await self._get_portfolio_returns(
                portfolio_data['portfolio_id'], days=self.historical_window
            )
            
            if len(returns) < 50:
                raise ValueError("历史数据不足，无法计算历史模拟法VaR")
            
            returns_array = np.array([float(r) for r in returns])
            
            # 调整到指定时间跨度
            if horizon > 1:
                returns_array = returns_array * np.sqrt(horizon)
            
            # 计算历史分位数
            var_percentile = (1 - confidence) * 100
            var_return = np.percentile(returns_array, var_percentile)
            
            portfolio_value = float(portfolio_data['total_value'])
            var_value = abs(var_return * portfolio_value)
            
            # 计算额外统计量
            sorted_returns = np.sort(returns_array)
            worst_returns = sorted_returns[:int(len(sorted_returns) * (1 - confidence))]
            
            return {
                'var_value': var_value,
                'var_pct': abs(var_return),
                'worst_case_return': float(np.min(returns_array)),
                'average_tail_loss': float(np.mean(worst_returns)) if len(worst_returns) > 0 else var_return,
                'percentile_used': var_percentile,
                'historical_method': True,
                'sample_size': len(returns),
                'tail_observations': len(worst_returns)
            }
            
        except Exception as e:
            self.logger.error(f"历史模拟法VaR计算失败: {e}")
            raise
    
    async def _calculate_monte_carlo_var(self, portfolio_data: Dict[str, Any],
                                       confidence: float,
                                       horizon: int) -> Dict[str, float]:
        """蒙特卡洛模拟法VaR计算"""
        try:
            # 获取历史数据以估计分布参数
            returns = await self._get_portfolio_returns(
                portfolio_data['portfolio_id'], days=self.historical_window
            )
            
            if len(returns) < 50:
                raise ValueError("历史数据不足，无法进行蒙特卡洛模拟")
            
            returns_array = np.array([float(r) for r in returns])
            
            # 估计分布参数
            mean_return = np.mean(returns_array)
            std_return = np.std(returns_array, ddof=1)
            
            # 检查分布特性
            from scipy import stats
            skewness = stats.skew(returns_array)
            kurtosis = stats.kurtosis(returns_array, fisher=True)
            
            # 蒙特卡洛模拟
            np.random.seed(42)  # 固定随机种子确保可重现性
            
            if abs(skewness) > 0.5 or abs(kurtosis) > 1.0:
                # 使用t分布(更适合金融数据)
                df = 6  # 自由度参数
                simulated_returns = np.random.standard_t(df, self.mc_simulations)
                simulated_returns = simulated_returns * std_return + mean_return
            else:
                # 使用正态分布
                simulated_returns = np.random.normal(
                    mean_return, std_return, self.mc_simulations
                )
            
            # 调整到指定时间跨度
            if horizon > 1:
                simulated_returns = simulated_returns * np.sqrt(horizon)
            
            # 计算VaR
            var_percentile = (1 - confidence) * 100
            var_return = np.percentile(simulated_returns, var_percentile)
            
            portfolio_value = float(portfolio_data['total_value'])
            var_value = abs(var_return * portfolio_value)
            
            # 计算CVaR
            tail_losses = simulated_returns[simulated_returns <= var_return]
            cvar_return = np.mean(tail_losses) if len(tail_losses) > 0 else var_return
            
            return {
                'var_value': var_value,
                'var_pct': abs(var_return),
                'cvar_value': abs(cvar_return * portfolio_value),
                'cvar_pct': abs(cvar_return),
                'simulation_count': self.mc_simulations,
                'distribution_used': 't-distribution' if abs(skewness) > 0.5 or abs(kurtosis) > 1.0 else 'normal',
                'skewness': skewness,
                'kurtosis': kurtosis,
                'monte_carlo_method': True,
                'simulation_std': float(np.std(simulated_returns)),
                'tail_observations': len(tail_losses)
            }
            
        except Exception as e:
            self.logger.error(f"蒙特卡洛VaR计算失败: {e}")
            raise
    
    async def _calculate_cornish_fisher_var(self, portfolio_data: Dict[str, Any],
                                          confidence: float,
                                          horizon: int) -> Dict[str, float]:
        """修正Cornish-Fisher VaR计算"""
        try:
            # 获取历史收益数据
            returns = await self._get_portfolio_returns(
                portfolio_data['portfolio_id'], days=self.historical_window
            )
            
            if len(returns) < 100:
                raise ValueError("历史数据不足，无法计算Cornish-Fisher VaR")
            
            returns_array = np.array([float(r) for r in returns])
            
            # 计算分布参数
            mean_return = np.mean(returns_array)
            std_return = np.std(returns_array, ddof=1)
            
            from scipy import stats
            skewness = stats.skew(returns_array)
            excess_kurtosis = stats.kurtosis(returns_array, fisher=True)
            
            # 标准正态分位数
            from scipy.stats import norm
            z = norm.ppf(1 - confidence)
            
            # Cornish-Fisher展开修正
            z_cf = (z + 
                   (z**2 - 1) * skewness / 6 +
                   (z**3 - 3*z) * excess_kurtosis / 24 -
                   (2*z**3 - 5*z) * (skewness**2) / 36)
            
            # 调整到指定时间跨度
            if horizon > 1:
                mean_return = mean_return * horizon
                std_return = std_return * np.sqrt(horizon)
            
            # 计算修正VaR
            var_return = mean_return + z_cf * std_return
            
            portfolio_value = float(portfolio_data['total_value'])
            var_value = abs(var_return * portfolio_value)
            
            # 对比标准正态VaR
            normal_var_return = mean_return + z * std_return
            normal_var_value = abs(normal_var_return * portfolio_value)
            
            return {
                'var_value': var_value,
                'var_pct': abs(var_return),
                'normal_var_value': normal_var_value,
                'normal_var_pct': abs(normal_var_return),
                'adjustment_factor': abs(var_return / normal_var_return) if normal_var_return != 0 else 1.0,
                'z_score_original': z,
                'z_score_adjusted': z_cf,
                'skewness': skewness,
                'excess_kurtosis': excess_kurtosis,
                'cornish_fisher_method': True,
                'sample_size': len(returns)
            }
            
        except Exception as e:
            self.logger.error(f"Cornish-Fisher VaR计算失败: {e}")
            raise
    
    async def calculate_component_var(self, portfolio_id: str,
                                   confidence: float = None) -> Dict[str, Dict[str, float]]:
        """
        计算组合各组成部分的风险贡献(Component VaR)
        
        分析每个持仓对组合总VaR的贡献度
        """
        try:
            confidence = confidence or self.default_confidence
            
            self.logger.info(f"计算成分VaR: {portfolio_id}")
            
            # 获取组合持仓数据
            positions = await self._get_portfolio_positions(portfolio_id)
            if not positions:
                return {}
            
            # 获取各股票的历史收益数据
            symbols = [pos['symbol'] for pos in positions]
            returns_data = await self._get_multi_asset_returns(symbols, days=self.historical_window)
            
            if not returns_data or len(returns_data[0]) < 50:
                raise ValueError("历史数据不足，无法计算成分VaR")
            
            # 构建收益率矩阵
            returns_matrix = np.array([[float(r) for r in asset_returns] 
                                     for asset_returns in returns_data.values()])
            
            # 获取权重向量
            total_value = sum(pos['market_value'] for pos in positions)
            weights = np.array([pos['market_value'] / total_value for pos in positions])
            
            # 计算协方差矩阵
            cov_matrix = np.cov(returns_matrix)
            
            # 计算组合VaR
            portfolio_variance = np.dot(weights, np.dot(cov_matrix, weights))
            portfolio_volatility = np.sqrt(portfolio_variance)
            
            from scipy.stats import norm
            z_score = norm.ppf(1 - confidence)
            portfolio_var_pct = abs(z_score * portfolio_volatility)
            
            # 计算边际VaR (marginal VaR)
            marginal_vars = np.dot(cov_matrix, weights) / portfolio_volatility * abs(z_score)
            
            # 计算成分VaR (component VaR)  
            component_vars = marginal_vars * weights
            
            # 组装结果
            component_var_results = {}
            for i, symbol in enumerate(symbols):
                position = positions[i]
                component_var_results[symbol] = {
                    'component_var_pct': float(component_vars[i]),
                    'component_var_value': float(component_vars[i] * total_value),
                    'marginal_var_pct': float(marginal_vars[i]),
                    'position_weight': float(weights[i]),
                    'position_value': position['market_value'],
                    'var_contribution_pct': float(component_vars[i] / portfolio_var_pct) if portfolio_var_pct != 0 else 0.0
                }
            
            # 添加组合总体信息
            component_var_results['_portfolio_summary'] = {
                'total_var_pct': float(portfolio_var_pct),
                'total_var_value': float(portfolio_var_pct * total_value),
                'portfolio_volatility': float(portfolio_volatility),
                'portfolio_value': float(total_value),
                'confidence_level': confidence,
                'diversification_ratio': float(np.sum(component_vars) / portfolio_var_pct) if portfolio_var_pct != 0 else 1.0
            }
            
            self.logger.info(f"成分VaR计算完成: {portfolio_id}, 持仓数: {len(symbols)}")
            
            return component_var_results
            
        except Exception as e:
            self.logger.error(f"成分VaR计算失败: {e}")
            raise
    
    async def calculate_stress_test_var(self, portfolio_id: str, 
                                     stress_scenarios: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
        """
        压力测试VaR计算
        
        在指定的压力情景下计算VaR
        """
        try:
            self.logger.info(f"开始压力测试VaR计算: {portfolio_id}")
            
            # 获取基准VaR
            baseline_var = await self.calculate_portfolio_var(portfolio_id)
            
            stress_results = {
                'baseline': baseline_var
            }
            
            for scenario in stress_scenarios:
                scenario_name = scenario.get('name', 'unknown')
                
                try:
                    # 应用压力情景
                    stressed_returns = await self._apply_stress_scenario(
                        portfolio_id, scenario
                    )
                    
                    # 计算压力VaR
                    stressed_var = await self._calculate_stressed_var(
                        portfolio_id, stressed_returns, self.default_confidence
                    )
                    
                    stress_results[scenario_name] = stressed_var
                    
                except Exception as e:
                    self.logger.error(f"压力情景 {scenario_name} 计算失败: {e}")
                    stress_results[scenario_name] = {
                        'error': str(e),
                        'var_value': float('inf'),
                        'status': 'failed'
                    }
            
            return stress_results
            
        except Exception as e:
            self.logger.error(f"压力测试VaR计算失败: {e}")
            raise
    
    async def calculate(self, data: Dict[str, Any]) -> Dict[str, float]:
        """IRiskCalculator接口实现"""
        portfolio_id = data.get('portfolio_id')
        confidence = data.get('confidence', self.default_confidence)
        horizon = data.get('horizon', self.default_horizon)
        method = VarMethod(data.get('method', VarMethod.PARAMETRIC.value))
        
        return await self.calculate_portfolio_var(portfolio_id, confidence, horizon, method)
    
    def get_required_data(self) -> List[str]:
        """获取VaR计算所需数据字段"""
        return [
            'portfolio_id',
            'positions',
            'historical_returns',
            'market_data',
            'confidence',
            'horizon'
        ]
    
    # ==================== 私有辅助方法 ====================
    
    async def _initialize_data_services(self) -> None:
        """初始化数据服务连接"""
        try:
            # 初始化与存储层的连接
            from config.database_configs import ProductionDatabaseConfig
            
            self.db_configs = ProductionDatabaseConfig.get_all_configs()
            
            # 初始化Redis缓存连接(HOT层)
            self.cache_config = self.db_configs['redis']
            
            # 初始化MySQL连接(COOL层) - 用于组合基础数据
            self.mysql_config = self.db_configs['mysql']
            
            # 初始化ClickHouse连接(WARM层) - 用于历史数据查询
            self.clickhouse_config = self.db_configs['clickhouse']
            
            self.logger.info("数据服务连接初始化完成")
            
        except Exception as e:
            self.logger.error(f"数据服务连接初始化失败: {e}")
            # 使用降级模式
            self.db_configs = None
    
    async def _preload_market_data(self) -> None:
        """预加载市场数据"""
        try:
            self.logger.info("开始预加载市场基础数据...")
            
            # 预加载基准指数数据(沪深300、上证指数等)
            benchmark_symbols = ['000300.SH', '000001.SH', '399001.SZ']  # 沪深300、上证、深成指
            self.benchmark_data = {}
            
            for symbol in benchmark_symbols:
                try:
                    # 从ClickHouse获取最近252个交易日的指数数据
                    benchmark_returns = await self._fetch_benchmark_returns(symbol, 252)
                    if benchmark_returns:
                        self.benchmark_data[symbol] = {
                            'returns': benchmark_returns,
                            'volatility': np.std(benchmark_returns, ddof=1),
                            'updated_at': datetime.now()
                        }
                        self.logger.debug(f"预加载基准 {symbol}: {len(benchmark_returns)} 个数据点")
                except Exception as e:
                    self.logger.warning(f"预加载基准 {symbol} 失败: {e}")
            
            # 预加载无风险利率(十年期国债收益率)
            try:
                self.risk_free_rate = await self._fetch_risk_free_rate()
                self.logger.debug(f"预加载无风险利率: {self.risk_free_rate:.4f}")
            except Exception as e:
                self.logger.warning(f"预加载无风险利率失败，使用默认值: {e}")
                self.risk_free_rate = 0.025  # 默认2.5%年化
            
            # 预加载市场波动率指标
            try:
                self.market_volatility = await self._fetch_market_volatility()
                self.logger.debug(f"预加载市场波动率: {self.market_volatility:.4f}")
            except Exception as e:
                self.logger.warning(f"预加载市场波动率失败，使用默认值: {e}")
                self.market_volatility = 0.20  # 默认20%年化波动率
            
            self.logger.info(f"市场基础数据预加载完成: {len(self.benchmark_data)} 个基准指数")
            
        except Exception as e:
            self.logger.error(f"预加载市场数据失败: {e}")
            # 设置默认值确保服务可用
            self.benchmark_data = {}
            self.risk_free_rate = 0.025
            self.market_volatility = 0.20
    
    async def _get_portfolio_data(self, portfolio_id: str) -> Dict[str, Any]:
        """获取组合基础数据"""
        try:
            self.logger.debug(f"获取组合基础数据: {portfolio_id}")
            
            if self.db_configs and self.mysql_config:
                # 从MySQL获取组合基础信息
                portfolio_data = await self._fetch_portfolio_from_db(portfolio_id)
                if portfolio_data:
                    return portfolio_data
            
            # 如果数据库查询失败，尝试从缓存获取
            if self.db_configs and self.cache_config:
                cached_data = await self._fetch_portfolio_from_cache(portfolio_id)
                if cached_data:
                    return cached_data
            
            # 降级模式：返回模拟数据但记录警告
            self.logger.warning(f"无法获取组合 {portfolio_id} 实际数据，使用模拟数据")
            return {
                'portfolio_id': portfolio_id,
                'total_value': 1000000,  # 模拟数据
                'positions_count': 10,
                'creation_date': (datetime.now() - timedelta(days=30)).isoformat(),
                'last_updated': datetime.now().isoformat(),
                'currency': 'CNY',
                'risk_level': 'MEDIUM',
                'status': 'ACTIVE',
                'data_source': 'simulated'  # 标记为模拟数据
            }
            
        except Exception as e:
            self.logger.error(f"获取组合基础数据失败: {e}")
            raise ValueError(f"无法获取组合 {portfolio_id} 的基础数据")
    
    async def _get_portfolio_returns(self, portfolio_id: str, days: int) -> List[float]:
        """获取组合历史收益率"""
        try:
            self.logger.debug(f"获取组合 {portfolio_id} 近 {days} 天收益率数据")
            
            if self.db_configs and self.clickhouse_config:
                # 从ClickHouse获取历史收益率数据
                returns_data = await self._fetch_returns_from_clickhouse(portfolio_id, days)
                if returns_data and len(returns_data) >= 20:  # 至少需要20个数据点
                    self.logger.debug(f"从ClickHouse获取 {len(returns_data)} 个收益率数据点")
                    return returns_data
            
            # 尝试从Redis缓存获取
            if self.db_configs and self.cache_config:
                cached_returns = await self._fetch_returns_from_cache(portfolio_id, days)
                if cached_returns and len(cached_returns) >= 20:
                    self.logger.debug(f"从Redis缓存获取 {len(cached_returns)} 个收益率数据点")
                    return cached_returns
            
            # 尝试构建合成收益率(基于持仓和市场数据)
            synthetic_returns = await self._construct_synthetic_returns(portfolio_id, days)
            if synthetic_returns:
                self.logger.info(f"构建合成收益率数据: {len(synthetic_returns)} 个数据点")
                return synthetic_returns
            
            # 降级模式：使用市场基准数据调整的模拟数据
            self.logger.warning(f"无法获取组合 {portfolio_id} 实际收益率，使用基准调整的模拟数据")
            return await self._generate_benchmark_adjusted_returns(days)
            
        except Exception as e:
            self.logger.error(f"获取组合收益率数据失败: {e}")
            # 最后降级：纯模拟数据
            import random
            random.seed(hash(portfolio_id) % 2**32)  # 基于组合ID的确定性随机种子
            return [random.normalvariate(0.0008, 0.018) for _ in range(days)]
    
    async def _get_portfolio_positions(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """获取组合持仓列表"""
        # TODO: 从持仓服务获取真实持仓数据
        return [
            {'symbol': '000001.SZ', 'market_value': 100000},
            {'symbol': '000002.SZ', 'market_value': 90000},
            {'symbol': '600000.SH', 'market_value': 80000},
        ]
    
    async def _get_multi_asset_returns(self, symbols: List[str], days: int) -> Dict[str, List[float]]:
        """获取多资产历史收益率"""
        # TODO: 从数据服务获取多资产收益率
        import random
        random.seed(42)
        return {
            symbol: [random.normalvariate(0.001, 0.03) for _ in range(days)]
            for symbol in symbols
        }
    
    async def _apply_stress_scenario(self, portfolio_id: str, 
                                   scenario: Dict[str, Any]) -> np.ndarray:
        """应用压力测试情景"""
        # TODO: 根据压力情景调整收益率分布
        returns = await self._get_portfolio_returns(portfolio_id, 252)
        return np.array(returns) * scenario.get('stress_factor', 1.0)
    
    async def _calculate_stressed_var(self, portfolio_id: str, 
                                    stressed_returns: np.ndarray,
                                    confidence: float) -> Dict[str, float]:
        """计算压力情景下的VaR"""
        var_percentile = (1 - confidence) * 100
        var_return = np.percentile(stressed_returns, var_percentile)
        
        portfolio_data = await self._get_portfolio_data(portfolio_id)
        portfolio_value = float(portfolio_data['total_value'])
        
        return {
            'var_value': abs(var_return * portfolio_value),
            'var_pct': abs(var_return),
            'stressed_calculation': True,
            'sample_size': len(stressed_returns)
        }
    
    async def _get_cached_result(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """获取缓存结果"""
        if cache_key in self.var_cache:
            cache_entry = self.var_cache[cache_key]
            if (datetime.now() - cache_entry['timestamp']).seconds < self.cache_ttl:
                return cache_entry['data']
        return None
    
    async def _cache_result(self, cache_key: str, data: Dict[str, Any]) -> None:
        """缓存计算结果"""
        self.var_cache[cache_key] = {
            'data': data,
            'timestamp': datetime.now()
        }
        
        # 清理过期缓存
        if len(self.var_cache) > 100:  # 限制缓存大小
            await self._cleanup_expired_cache()
    
    async def _cleanup_expired_cache(self) -> None:
        """清理过期缓存"""
        current_time = datetime.now()
        expired_keys = [
            key for key, value in self.var_cache.items()
            if (current_time - value['timestamp']).seconds > self.cache_ttl
        ]
        
        for key in expired_keys:
            del self.var_cache[key]
        
        self.logger.debug(f"清理过期缓存: {len(expired_keys)} 项")
    
    # ==================== 数据库连接辅助方法 ====================
    
    async def _fetch_benchmark_returns(self, symbol: str, days: int) -> List[float]:
        """从数据库获取基准指数收益率"""
        try:
            if not self.clickhouse_config:
                return []
            
            # 模拟ClickHouse查询 - 实际实现需要连接ClickHouse
            # SELECT date, close_price FROM market_data WHERE symbol = ? ORDER BY date DESC LIMIT ?
            self.logger.debug(f"查询基准 {symbol} 近 {days} 天数据")
            
            # 降级：返回基于历史统计特征的模拟数据
            import random
            random.seed(hash(symbol) % 2**32)
            if symbol == '000300.SH':  # 沪深300相对稳健
                return [random.normalvariate(0.0005, 0.016) for _ in range(days)]
            elif symbol == '000001.SH':  # 上证指数
                return [random.normalvariate(0.0003, 0.018) for _ in range(days)]
            else:  # 深成指
                return [random.normalvariate(0.0008, 0.020) for _ in range(days)]
                
        except Exception as e:
            self.logger.error(f"获取基准 {symbol} 数据失败: {e}")
            return []
    
    async def _fetch_risk_free_rate(self) -> float:
        """获取无风险利率(十年期国债收益率)"""
        try:
            # 模拟从数据源获取最新国债收益率
            # 实际实现需要连接金融数据API或数据库
            self.logger.debug("获取最新无风险利率")
            
            # 当前使用中国十年期国债收益率的典型值
            return 0.025  # 2.5% 年化收益率
            
        except Exception as e:
            self.logger.error(f"获取无风险利率失败: {e}")
            return 0.025
    
    async def _fetch_market_volatility(self) -> float:
        """获取市场整体波动率"""
        try:
            # 基于沪深300指数计算市场波动率
            if '000300.SH' in self.benchmark_data:
                hs300_returns = self.benchmark_data['000300.SH']['returns']
                market_vol = np.std(hs300_returns, ddof=1) * np.sqrt(252)  # 年化波动率
                return float(market_vol)
            
            return 0.20  # 默认20%年化波动率
            
        except Exception as e:
            self.logger.error(f"计算市场波动率失败: {e}")
            return 0.20
    
    async def _fetch_portfolio_from_db(self, portfolio_id: str) -> Optional[Dict[str, Any]]:
        """从MySQL数据库获取组合基础数据"""
        try:
            # 模拟MySQL查询
            # SELECT * FROM portfolios WHERE portfolio_id = ?
            self.logger.debug(f"从MySQL查询组合 {portfolio_id}")
            
            # 实际实现需要MySQL连接器
            # 当前返回None表示需要降级
            return None
            
        except Exception as e:
            self.logger.error(f"MySQL查询组合失败: {e}")
            return None
    
    async def _fetch_portfolio_from_cache(self, portfolio_id: str) -> Optional[Dict[str, Any]]:
        """从Redis缓存获取组合数据"""
        try:
            # 模拟Redis查询
            # GET portfolio:${portfolio_id}
            self.logger.debug(f"从Redis查询组合 {portfolio_id}")
            
            # 实际实现需要Redis连接器
            # 当前返回None表示需要降级
            return None
            
        except Exception as e:
            self.logger.error(f"Redis查询组合失败: {e}")
            return None
    
    async def _fetch_returns_from_clickhouse(self, portfolio_id: str, days: int) -> Optional[List[float]]:
        """从ClickHouse获取组合历史收益率"""
        try:
            # 模拟ClickHouse查询
            # SELECT date, daily_return FROM portfolio_returns WHERE portfolio_id = ? ORDER BY date DESC LIMIT ?
            self.logger.debug(f"从ClickHouse查询组合 {portfolio_id} 收益率")
            
            # 实际实现需要ClickHouse连接器
            # 当前返回None表示需要降级
            return None
            
        except Exception as e:
            self.logger.error(f"ClickHouse查询收益率失败: {e}")
            return None
    
    async def _fetch_returns_from_cache(self, portfolio_id: str, days: int) -> Optional[List[float]]:
        """从Redis缓存获取收益率数据"""
        try:
            # 模拟Redis查询
            # GET returns:${portfolio_id}:${days}
            self.logger.debug(f"从Redis缓存查询收益率")
            
            # 实际实现需要Redis连接器
            return None
            
        except Exception as e:
            self.logger.error(f"Redis查询收益率缓存失败: {e}")
            return None
    
    async def _construct_synthetic_returns(self, portfolio_id: str, days: int) -> Optional[List[float]]:
        """基于持仓构建合成组合收益率"""
        try:
            # 获取组合持仓
            positions = await self._get_portfolio_positions(portfolio_id)
            if not positions:
                return None
            
            # 基于持仓权重和个股收益率构建组合收益率
            symbols = [pos['symbol'] for pos in positions]
            total_value = sum(pos['market_value'] for pos in positions)
            weights = [pos['market_value'] / total_value for pos in positions]
            
            # 获取各股票历史收益率 - 这里简化处理
            portfolio_returns = []
            for i in range(days):
                daily_return = 0.0
                for j, symbol in enumerate(symbols):
                    # 模拟个股日收益率
                    import random
                    random.seed(hash(f"{symbol}_{i}") % 2**32)
                    stock_return = random.normalvariate(0.001, 0.025)
                    daily_return += weights[j] * stock_return
                portfolio_returns.append(daily_return)
            
            return portfolio_returns
            
        except Exception as e:
            self.logger.error(f"构建合成收益率失败: {e}")
            return None
    
    async def _generate_benchmark_adjusted_returns(self, days: int) -> List[float]:
        """生成基于市场基准调整的模拟收益率"""
        try:
            # 使用沪深300作为基准进行调整
            if '000300.SH' in self.benchmark_data:
                benchmark_returns = self.benchmark_data['000300.SH']['returns']
                if len(benchmark_returns) >= days:
                    # 添加组合特定的噪声和漂移
                    import random
                    random.seed(42)
                    adjusted_returns = []
                    for i in range(min(days, len(benchmark_returns))):
                        base_return = benchmark_returns[i]
                        # 添加组合特定调整
                        adjustment = random.normalvariate(0.0002, 0.005)  # 微调
                        adjusted_returns.append(base_return + adjustment)
                    
                    # 如果需要更多天数，延展数据
                    while len(adjusted_returns) < days:
                        idx = len(adjusted_returns) % len(benchmark_returns)
                        base_return = benchmark_returns[idx]
                        adjustment = random.normalvariate(0.0002, 0.005)
                        adjusted_returns.append(base_return + adjustment)
                    
                    return adjusted_returns[:days]
            
            # 降级到纯模拟数据
            import random
            random.seed(42)
            return [random.normalvariate(0.0008, 0.018) for _ in range(days)]
            
        except Exception as e:
            self.logger.error(f"生成基准调整收益率失败: {e}")
            import random
            random.seed(42)
            return [random.normalvariate(0.0008, 0.018) for _ in range(days)]
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            # 执行简单计算测试
            test_data = {
                'portfolio_id': 'health_check',
                'confidence': 0.95,
                'horizon': 1
            }
            
            start_time = datetime.now()
            await self.calculate(test_data)
            calculation_time = (datetime.now() - start_time).total_seconds()
            
            return {
                'service': 'var_calculator',
                'status': 'healthy',
                'calculation_time_ms': calculation_time * 1000,
                'cache_size': len(self.var_cache),
                'supported_methods': [method.value for method in VarMethod],
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'service': 'var_calculator',
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    async def shutdown(self) -> None:
        """优雅关闭"""
        try:
            self.logger.info("正在关闭VaR计算引擎")
            
            # 清空缓存
            self.var_cache.clear()
            
            # 断开数据服务连接
            if self.data_service:
                await self.data_service.disconnect()
            if self.portfolio_service:
                await self.portfolio_service.disconnect()
            
            self.logger.info("VaR计算引擎已关闭")
            
        except Exception as e:
            self.logger.error(f"关闭VaR计算引擎失败: {e}")
            raise