"""
波动率计算器
支持多种波动率计算方法和动态波动率预测
"""

import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import logging

from L_SERVICE.base.services.base_service import BaseService
from L_SERVICE.risk_service.interfaces.risk_interface import IRiskCalculator


class VolatilityCalculator(BaseService, IRiskCalculator):
    """
    波动率计算器
    
    支持的计算方法：
    1. 历史波动率 - 基于历史收益率的标准差
    2. EWMA波动率 - 指数加权移动平均
    3. GARCH波动率 - 广义自回归条件异方差模型
    4. 隐含波动率 - 基于期权价格的隐含波动率
    5. 实现波动率 - 基于高频数据的实现波动率
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        
        # 计算参数配置
        self.default_window = int(config.get('volatility_window', 22))  # 22个交易日
        self.ewma_lambda = float(config.get('ewma_lambda', 0.94))       # EWMA衰减因子
        self.garch_params = config.get('garch_params', {'p': 1, 'q': 1})
        
        # 缓存配置
        self.vol_cache: Dict[str, Any] = {}
        self.cache_ttl = int(config.get('cache_ttl_seconds', 900))  # 15分钟缓存
        
        self.logger = logging.getLogger(__name__)
    
    async def initialize(self) -> None:
        """初始化波动率计算器"""
        try:
            # 预加载市场基准数据
            await self._preload_market_benchmarks()
            
            self.logger.info("波动率计算器初始化完成")
            
        except Exception as e:
            self.logger.error(f"波动率计算器初始化失败: {e}")
            raise
    
    async def calculate_portfolio_volatility(self, portfolio_id: str,
                                           method: str = "historical",
                                           window: Optional[int] = None) -> Dict[str, float]:
        """
        计算组合波动率
        
        Args:
            portfolio_id: 组合ID
            method: 计算方法 (historical/ewma/garch/realized)
            window: 计算窗口(交易日)
            
        Returns:
            Dict包含各时期波动率结果
        """
        try:
            window = window or self.default_window
            
            # 检查缓存
            cache_key = f"portfolio_vol_{portfolio_id}_{method}_{window}"
            cached_result = await self._get_cached_result(cache_key)
            if cached_result:
                return cached_result
            
            self.logger.info(f"计算组合波动率: {portfolio_id}, 方法: {method}")
            
            # 获取组合收益率数据
            returns_data = await self._get_portfolio_returns(portfolio_id, days=window*2)  # 获取更多数据以确保准确性
            
            if len(returns_data) < window:
                raise ValueError(f"历史数据不足，需要至少{window}个数据点，实际{len(returns_data)}个")
            
            # 根据方法计算波动率
            if method == "historical":
                vol_result = await self._calculate_historical_volatility(returns_data, window)
            elif method == "ewma":
                vol_result = await self._calculate_ewma_volatility(returns_data, window)
            elif method == "garch":
                vol_result = await self._calculate_garch_volatility(returns_data, window)
            elif method == "realized":
                vol_result = await self._calculate_realized_volatility(portfolio_id, window)
            else:
                raise ValueError(f"不支持的波动率计算方法: {method}")
            
            # 添加元数据
            vol_result.update({
                'portfolio_id': portfolio_id,
                'calculation_method': method,
                'window_days': window,
                'data_points': len(returns_data),
                'calculation_time': datetime.now().isoformat()
            })
            
            # 缓存结果
            await self._cache_result(cache_key, vol_result)
            
            self.logger.info(f"波动率计算完成: {portfolio_id}, 年化波动率: {vol_result.get('annualized_volatility', 0):.2%}")
            
            return vol_result
            
        except Exception as e:
            self.logger.error(f"组合波动率计算失败: {e}")
            raise
    
    async def calculate_asset_volatility(self, symbol: str, 
                                       method: str = "historical",
                                       window: Optional[int] = None) -> Dict[str, float]:
        """计算单个资产波动率"""
        try:
            window = window or self.default_window
            
            # 检查缓存
            cache_key = f"asset_vol_{symbol}_{method}_{window}"
            cached_result = await self._get_cached_result(cache_key)
            if cached_result:
                return cached_result
            
            # 获取资产收益率数据
            returns_data = await self._get_asset_returns(symbol, days=window*2)
            
            if len(returns_data) < window:
                raise ValueError(f"资产{symbol}历史数据不足")
            
            # 计算波动率
            if method == "historical":
                vol_result = await self._calculate_historical_volatility(returns_data, window)
            elif method == "ewma":
                vol_result = await self._calculate_ewma_volatility(returns_data, window)
            elif method == "garch":
                vol_result = await self._calculate_garch_volatility(returns_data, window)
            else:
                raise ValueError(f"不支持的计算方法: {method}")
            
            vol_result.update({
                'symbol': symbol,
                'calculation_method': method,
                'window_days': window
            })
            
            await self._cache_result(cache_key, vol_result)
            
            return vol_result
            
        except Exception as e:
            self.logger.error(f"资产波动率计算失败: {symbol}, {e}")
            raise
    
    async def _calculate_historical_volatility(self, returns_data: List[float], 
                                             window: int) -> Dict[str, float]:
        """计算历史波动率"""
        try:
            returns = np.array(returns_data[-window:])  # 使用最近window个数据
            
            # 计算日波动率
            daily_volatility = float(np.std(returns, ddof=1))
            
            # 年化波动率(假设252个交易日)
            annualized_volatility = daily_volatility * np.sqrt(252)
            
            # 其他时期波动率
            weekly_volatility = daily_volatility * np.sqrt(5)
            monthly_volatility = daily_volatility * np.sqrt(22)
            
            return {
                'daily_volatility': daily_volatility,
                'weekly_volatility': float(weekly_volatility),
                'monthly_volatility': float(monthly_volatility),
                'annualized_volatility': float(annualized_volatility),
                'method': 'historical_standard_deviation',
                'sample_size': len(returns),
                'mean_return': float(np.mean(returns)),
            }
            
        except Exception as e:
            self.logger.error(f"历史波动率计算失败: {e}")
            raise
    
    async def _calculate_ewma_volatility(self, returns_data: List[float],
                                       window: int) -> Dict[str, float]:
        """计算EWMA波动率"""
        try:
            returns = np.array(returns_data[-window:])
            
            # 计算EWMA方差
            ewma_variance = self._ewma_variance(returns, self.ewma_lambda)
            
            # EWMA波动率
            ewma_volatility = float(np.sqrt(ewma_variance))
            annualized_ewma_vol = ewma_volatility * np.sqrt(252)
            
            # 对比历史波动率
            historical_vol = float(np.std(returns, ddof=1)) * np.sqrt(252)
            vol_ratio = annualized_ewma_vol / historical_vol if historical_vol > 0 else 1.0
            
            return {
                'daily_volatility': ewma_volatility,
                'annualized_volatility': float(annualized_ewma_vol),
                'ewma_lambda': self.ewma_lambda,
                'ewma_variance': float(ewma_variance),
                'historical_vol_comparison': float(historical_vol),
                'volatility_ratio': float(vol_ratio),
                'method': 'exponentially_weighted_moving_average',
                'sample_size': len(returns)
            }
            
        except Exception as e:
            self.logger.error(f"EWMA波动率计算失败: {e}")
            raise
    
    def _ewma_variance(self, returns: np.ndarray, lambda_param: float) -> float:
        """计算EWMA方差"""
        if len(returns) == 0:
            return 0.0
        
        # 初始化
        variance = float(returns[0] ** 2)
        
        # EWMA递归计算
        for i in range(1, len(returns)):
            variance = lambda_param * variance + (1 - lambda_param) * (returns[i] ** 2)
        
        return variance
    
    async def _calculate_garch_volatility(self, returns_data: List[float],
                                        window: int) -> Dict[str, float]:
        """计算GARCH波动率"""
        try:
            returns = np.array(returns_data[-window:])
            
            # 简化的GARCH(1,1)实现
            # 在实际应用中应使用专业的GARCH库如arch
            
            # 计算收益率的平方(代理波动率)
            squared_returns = returns ** 2
            
            # 估计GARCH参数(简化版本)
            omega = 0.000001  # 常数项
            alpha = 0.1       # ARCH项系数
            beta = 0.85       # GARCH项系数
            
            # GARCH方差预测
            conditional_variances = []
            long_run_variance = np.var(returns)
            
            variance = long_run_variance
            for i, sq_return in enumerate(squared_returns):
                if i == 0:
                    variance = long_run_variance
                else:
                    variance = omega + alpha * squared_returns[i-1] + beta * variance
                conditional_variances.append(variance)
            
            # 当前条件波动率
            current_garch_vol = float(np.sqrt(conditional_variances[-1]))
            annualized_garch_vol = current_garch_vol * np.sqrt(252)
            
            return {
                'daily_volatility': current_garch_vol,
                'annualized_volatility': float(annualized_garch_vol),
                'garch_params': {'omega': omega, 'alpha': alpha, 'beta': beta},
                'conditional_variances': [float(v) for v in conditional_variances[-5:]],  # 最近5个方差
                'long_run_variance': float(long_run_variance),
                'persistence': float(alpha + beta),
                'method': 'garch_1_1_simplified',
                'sample_size': len(returns)
            }
            
        except Exception as e:
            self.logger.error(f"GARCH波动率计算失败: {e}")
            raise
    
    async def _calculate_realized_volatility(self, portfolio_id: str, 
                                           window: int) -> Dict[str, float]:
        """计算实现波动率(基于高频数据)"""
        try:
            # 获取高频价格数据
            high_freq_data = await self._get_intraday_data(portfolio_id, days=window)
            
            if not high_freq_data:
                # 如果没有高频数据，回退到日数据
                return await self._calculate_historical_volatility(
                    await self._get_portfolio_returns(portfolio_id, days=window), 
                    window
                )
            
            realized_variances = []
            
            # 按日计算实现波动率
            for date, daily_prices in high_freq_data.items():
                if len(daily_prices) < 10:  # 至少需要10个价格点
                    continue
                
                # 计算对数收益率
                prices = np.array(daily_prices)
                log_returns = np.diff(np.log(prices))
                
                # 日实现方差
                daily_realized_variance = np.sum(log_returns ** 2)
                realized_variances.append(daily_realized_variance)
            
            if not realized_variances:
                raise ValueError("无法计算实现波动率，高频数据不足")
            
            # 计算平均实现波动率
            avg_realized_variance = np.mean(realized_variances)
            realized_volatility = float(np.sqrt(avg_realized_variance))
            annualized_realized_vol = realized_volatility * np.sqrt(252)
            
            return {
                'daily_volatility': realized_volatility,
                'annualized_volatility': float(annualized_realized_vol),
                'avg_realized_variance': float(avg_realized_variance),
                'daily_realized_variances': [float(v) for v in realized_variances[-5:]],  # 最近5天
                'method': 'realized_volatility',
                'high_freq_data_days': len(realized_variances),
                'avg_intraday_observations': np.mean([len(prices) for prices in high_freq_data.values()])
            }
            
        except Exception as e:
            self.logger.error(f"实现波动率计算失败: {e}")
            raise
    
    async def calculate_volatility_surface(self, symbols: List[str],
                                         tenors: List[int] = None) -> Dict[str, Dict[int, float]]:
        """
        计算波动率曲面
        
        Args:
            symbols: 股票代码列表
            tenors: 期限列表(天数)
            
        Returns:
            波动率曲面数据
        """
        try:
            tenors = tenors or [1, 5, 22, 66, 252]  # 1天, 1周, 1月, 3月, 1年
            
            volatility_surface = {}
            
            for symbol in symbols:
                symbol_vols = {}
                
                for tenor in tenors:
                    # 计算不同期限的波动率
                    returns_data = await self._get_asset_returns(symbol, days=max(tenor*3, 100))
                    
                    if len(returns_data) >= tenor:
                        vol_data = await self._calculate_historical_volatility(returns_data, tenor)
                        symbol_vols[tenor] = vol_data['annualized_volatility']
                    else:
                        symbol_vols[tenor] = 0.0
                
                volatility_surface[symbol] = symbol_vols
            
            return volatility_surface
            
        except Exception as e:
            self.logger.error(f"波动率曲面计算失败: {e}")
            raise
    
    async def calculate_volatility_smile(self, symbol: str, 
                                       expiry_date: datetime) -> Dict[str, float]:
        """
        计算波动率微笑
        
        基于期权数据计算隐含波动率曲线
        """
        try:
            # 获取期权链数据
            options_data = await self._get_options_chain(symbol, expiry_date)
            
            if not options_data:
                self.logger.warning(f"无期权数据，无法计算波动率微笑: {symbol}")
                return {}
            
            volatility_smile = {}
            
            for option in options_data:
                strike = option['strike_price']
                option_price = option['price']
                option_type = option['type']  # 'call' or 'put'
                
                # 计算隐含波动率
                try:
                    implied_vol = await self._calculate_implied_volatility(
                        symbol, strike, expiry_date, option_price, option_type
                    )
                    volatility_smile[strike] = implied_vol
                except Exception:
                    continue
            
            return volatility_smile
            
        except Exception as e:
            self.logger.error(f"波动率微笑计算失败: {e}")
            raise
    
    async def _calculate_implied_volatility(self, symbol: str, strike: float,
                                          expiry: datetime, option_price: float,
                                          option_type: str) -> float:
        """计算隐含波动率"""
        try:
            # Black-Scholes隐含波动率计算
            # 这里使用简化的二分法求解
            
            # 获取基础数据
            spot_price = await self._get_current_price(symbol)
            risk_free_rate = await self._get_risk_free_rate()
            time_to_expiry = (expiry - datetime.now()).days / 365.25
            
            if time_to_expiry <= 0:
                return 0.0
            
            # 二分法求解隐含波动率
            vol_low = 0.01   # 1%
            vol_high = 3.0   # 300%
            tolerance = 1e-6
            max_iterations = 100
            
            for _ in range(max_iterations):
                vol_mid = (vol_low + vol_high) / 2
                
                # 计算期权理论价格
                theoretical_price = self._black_scholes_price(
                    spot_price, strike, time_to_expiry, risk_free_rate, vol_mid, option_type
                )
                
                # 检查收敛
                if abs(theoretical_price - option_price) < tolerance:
                    return vol_mid
                
                # 调整搜索区间
                if theoretical_price > option_price:
                    vol_high = vol_mid
                else:
                    vol_low = vol_mid
            
            # 返回中位数作为近似解
            return (vol_low + vol_high) / 2
            
        except Exception as e:
            self.logger.error(f"隐含波动率计算失败: {e}")
            return 0.0
    
    def _black_scholes_price(self, S: float, K: float, T: float, r: float, 
                           sigma: float, option_type: str) -> float:
        """Black-Scholes期权定价公式"""
        try:
            import math
            from scipy.stats import norm
            
            if T <= 0 or sigma <= 0:
                return 0.0
            
            # 计算d1和d2
            d1 = (math.log(S/K) + (r + 0.5*sigma**2)*T) / (sigma*math.sqrt(T))
            d2 = d1 - sigma*math.sqrt(T)
            
            # 计算期权价格
            if option_type.lower() == 'call':
                price = S * norm.cdf(d1) - K * math.exp(-r*T) * norm.cdf(d2)
            else:  # put
                price = K * math.exp(-r*T) * norm.cdf(-d2) - S * norm.cdf(-d1)
            
            return max(price, 0.0)  # 期权价格不能为负
            
        except Exception as e:
            self.logger.error(f"Black-Scholes计算失败: {e}")
            return 0.0
    
    async def calculate_volatility_forecast(self, portfolio_id: str,
                                          forecast_days: int = 22) -> Dict[str, List[float]]:
        """
        波动率预测
        
        使用GARCH模型预测未来波动率
        """
        try:
            # 获取历史数据用于模型拟合
            returns_data = await self._get_portfolio_returns(portfolio_id, days=252)
            
            if len(returns_data) < 100:
                raise ValueError("历史数据不足，无法进行波动率预测")
            
            returns = np.array(returns_data)
            
            # 拟合GARCH模型参数
            garch_params = await self._fit_garch_model(returns)
            
            # 生成波动率预测
            forecast_variances = []
            current_variance = garch_params['current_variance']
            
            omega = garch_params['omega']
            alpha = garch_params['alpha']  
            beta = garch_params['beta']
            long_run_var = garch_params['long_run_variance']
            
            for day in range(forecast_days):
                # GARCH方差预测公式
                if day == 0:
                    forecast_var = current_variance
                else:
                    # 收敛到长期方差
                    forecast_var = long_run_var + (alpha + beta) ** day * (current_variance - long_run_var)
                
                forecast_variances.append(forecast_var)
            
            # 转换为波动率
            forecast_volatilities = [float(np.sqrt(var * 252)) for var in forecast_variances]  # 年化
            
            # 计算置信区间
            vol_std = np.std(forecast_volatilities)
            upper_bound = [vol + 1.96 * vol_std for vol in forecast_volatilities]
            lower_bound = [max(0, vol - 1.96 * vol_std) for vol in forecast_volatilities]
            
            return {
                'forecast_volatilities': forecast_volatilities,
                'upper_confidence_bound': upper_bound,
                'lower_confidence_bound': lower_bound,
                'forecast_horizon_days': forecast_days,
                'garch_parameters': garch_params,
                'forecast_accuracy_expected': self._estimate_forecast_accuracy(returns)
            }
            
        except Exception as e:
            self.logger.error(f"波动率预测失败: {e}")
            raise
    
    async def _fit_garch_model(self, returns: np.ndarray) -> Dict[str, float]:
        """拟合GARCH模型参数"""
        try:
            # 简化的GARCH参数估计
            # 实际应用中应使用Maximum Likelihood Estimation
            
            squared_returns = returns ** 2
            long_run_var = float(np.var(returns))
            
            # 简化参数估计
            omega = long_run_var * 0.05
            alpha = 0.1
            beta = 0.85
            
            # 验证参数约束
            if alpha + beta >= 1.0:
                alpha = 0.08
                beta = 0.9
            
            return {
                'omega': omega,
                'alpha': alpha,
                'beta': beta,
                'long_run_variance': long_run_var,
                'current_variance': float(squared_returns[-1]),
                'persistence': alpha + beta
            }
            
        except Exception as e:
            self.logger.error(f"GARCH模型拟合失败: {e}")
            return {
                'omega': 0.000001,
                'alpha': 0.1,
                'beta': 0.85,
                'long_run_variance': 0.0004,
                'current_variance': 0.0004,
                'persistence': 0.95
            }
    
    def _estimate_forecast_accuracy(self, returns: np.ndarray) -> float:
        """估计预测准确性"""
        try:
            # 基于历史数据稳定性估计预测准确性
            vol_22d = np.std(returns[-22:]) if len(returns) >= 22 else np.std(returns)
            vol_66d = np.std(returns[-66:]) if len(returns) >= 66 else vol_22d
            vol_252d = np.std(returns) if len(returns) >= 252 else vol_66d
            
            # 计算波动率稳定性
            vol_stability = 1.0 - abs(vol_22d - vol_252d) / vol_252d if vol_252d > 0 else 0.5
            
            return max(0.3, min(0.95, vol_stability))  # 准确性在30%-95%之间
            
        except Exception:
            return 0.7  # 默认70%准确性
    
    async def calculate(self, data: Dict[str, Any]) -> Dict[str, float]:
        """IRiskCalculator接口实现"""
        portfolio_id = data.get('portfolio_id')
        method = data.get('method', 'historical')
        window = data.get('window')
        
        return await self.calculate_portfolio_volatility(portfolio_id, method, window)
    
    def get_required_data(self) -> List[str]:
        """获取计算所需数据字段"""
        return [
            'portfolio_id',
            'returns_data',
            'method',
            'window',
            'high_frequency_data'  # 可选，用于实现波动率
        ]
    
    # ==================== 数据获取方法 ====================
    
    async def _get_portfolio_returns(self, portfolio_id: str, days: int) -> List[float]:
        """获取组合收益率"""
        # TODO: 从数据服务获取真实收益率
        import random
        random.seed(42)
        return [random.normalvariate(0.001, 0.02) for _ in range(days)]
    
    async def _get_asset_returns(self, symbol: str, days: int) -> List[float]:
        """获取资产收益率"""
        # TODO: 从数据服务获取真实资产收益率
        import random
        random.seed(hash(symbol))
        return [random.normalvariate(0.0005, 0.03) for _ in range(days)]
    
    async def _get_intraday_data(self, portfolio_id: str, days: int) -> Dict[str, List[float]]:
        """获取日内高频数据"""
        # TODO: 从数据服务获取高频价格数据
        return {}  # 暂时返回空数据
    
    async def _get_options_chain(self, symbol: str, expiry: datetime) -> List[Dict[str, Any]]:
        """获取期权链数据"""
        # TODO: 从期权数据源获取期权链
        return []
    
    async def _get_current_price(self, symbol: str) -> float:
        """获取当前价格"""
        # TODO: 从市场数据服务获取实时价格
        return 10.0  # 模拟价格
    
    async def _get_risk_free_rate(self) -> float:
        """获取无风险利率"""
        # TODO: 从宏观数据获取当前无风险利率
        return 0.025  # 2.5%年利率
    
    async def _preload_market_benchmarks(self) -> None:
        """预加载市场基准数据"""
        try:
            # 预计算主要指数的波动率
            major_indices = ['000001.SH', '399001.SZ', '399006.SZ']  # 上证指数、深证成指、创业板指
            
            for index in major_indices:
                try:
                    vol_data = await self.calculate_asset_volatility(index)
                    cache_key = f"benchmark_vol_{index}"
                    await self._cache_result(cache_key, vol_data)
                except Exception as e:
                    self.logger.warning(f"预加载指数波动率失败: {index}, {e}")
            
            self.logger.info("市场基准波动率预加载完成")
            
        except Exception as e:
            self.logger.error(f"预加载市场基准失败: {e}")
    
    async def _get_cached_result(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """获取缓存结果"""
        if cache_key in self.vol_cache:
            cache_entry = self.vol_cache[cache_key]
            if (datetime.now() - cache_entry['timestamp']).seconds < self.cache_ttl:
                return cache_entry['data']
        return None
    
    async def _cache_result(self, cache_key: str, data: Dict[str, Any]) -> None:
        """缓存计算结果"""
        self.vol_cache[cache_key] = {
            'data': data,
            'timestamp': datetime.now()
        }
        
        # 限制缓存大小
        if len(self.vol_cache) > 200:
            await self._cleanup_cache()
    
    async def _cleanup_cache(self) -> None:
        """清理过期缓存"""
        current_time = datetime.now()
        expired_keys = [
            key for key, value in self.vol_cache.items()
            if (current_time - value['timestamp']).seconds > self.cache_ttl
        ]
        
        for key in expired_keys:
            del self.vol_cache[key]
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            # 执行简单计算测试
            test_returns = [0.001, -0.002, 0.0015, -0.001, 0.0005]
            test_result = await self._calculate_historical_volatility(test_returns, len(test_returns))
            
            return {
                'service': 'volatility_calculator',
                'status': 'healthy',
                'cache_size': len(self.vol_cache),
                'supported_methods': ['historical', 'ewma', 'garch', 'realized'],
                'test_calculation_success': bool(test_result),
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'service': 'volatility_calculator',
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    async def shutdown(self) -> None:
        """优雅关闭"""
        try:
            self.logger.info("正在关闭波动率计算器")
            
            # 清理缓存
            self.vol_cache.clear()
            
            self.logger.info("波动率计算器已关闭")
            
        except Exception as e:
            self.logger.error(f"关闭波动率计算器失败: {e}")