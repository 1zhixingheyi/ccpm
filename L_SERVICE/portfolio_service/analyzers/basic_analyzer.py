"""
基础绩效分析器

提供基本的组合绩效分析功能
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from decimal import Decimal
from datetime import datetime, date, timedelta
import pandas as pd
import numpy as np

from L_SERVICE.portfolio_service.interfaces.portfolio_interfaces import IPerformanceAnalyzer
from L_SERVICE.portfolio_service.models.portfolio_models import PortfolioPerformance, Attribution


class BasicAnalyzer(IPerformanceAnalyzer):
    """基础绩效分析器
    
    提供核心的绩效指标计算:
    1. 收益率计算 (日收益率、累计收益率)
    2. 风险指标 (波动率、最大回撤)
    3. 风险调整收益 (夏普比率、信息比率)
    4. 基准比较分析
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.BasicAnalyzer")
        
        # 配置参数
        self.risk_free_rate = Decimal(str(config.get('risk_free_rate', 0.03)))  # 3%无风险利率
        self.benchmark_symbol = config.get('benchmark_symbol', '000001.SH')
        self.analysis_window_days = config.get('analysis_window_days', 252)  # 252个交易日
        
    async def initialize(self) -> None:
        """初始化分析器"""
        self.logger.info("Basic analyzer initialized")
    
    async def calculate_performance(self, performance_data: Dict[str, Any]) -> PortfolioPerformance:
        """计算组合绩效"""
        try:
            portfolio_id = performance_data['portfolio_id']
            start_date = performance_data.get('start_date')
            end_date = performance_data.get('end_date', date.today())
            nav_data = performance_data.get('nav_data', [])  # 净值序列
            benchmark_data = performance_data.get('benchmark_data', [])
            
            if not nav_data:
                raise ValueError("No NAV data provided")
            
            # 计算收益率序列
            returns = await self._calculate_returns(nav_data)
            benchmark_returns = await self._calculate_returns(benchmark_data) if benchmark_data else []
            
            # 计算基础指标
            total_return = await self._calculate_total_return(nav_data)
            annualized_return = await self._calculate_annualized_return(returns)
            volatility = await self._calculate_volatility(returns)
            max_drawdown = await self._calculate_max_drawdown(nav_data)
            sharpe_ratio = await self._calculate_sharpe_ratio(returns, annualized_return, volatility)
            
            # 基准比较指标
            alpha, beta, information_ratio, tracking_error = await self._calculate_benchmark_metrics(
                returns, benchmark_returns, annualized_return
            )
            
            # 其他风险指标
            var_95 = await self._calculate_var(returns, 0.95)
            sortino_ratio = await self._calculate_sortino_ratio(returns, annualized_return)
            
            # 构建绩效对象
            performance = PortfolioPerformance(
                portfolio_id=portfolio_id,
                start_date=start_date or nav_data[0].get('date'),
                end_date=end_date,
                total_return=total_return,
                annualized_return=annualized_return,
                volatility=volatility,
                max_drawdown=max_drawdown,
                sharpe_ratio=sharpe_ratio,
                sortino_ratio=sortino_ratio,
                var_95=var_95,
                alpha=alpha,
                beta=beta,
                information_ratio=information_ratio,
                tracking_error=tracking_error,
                benchmark_symbol=self.benchmark_symbol,
                calculation_date=datetime.now().date(),
                metadata={
                    'analysis_window_days': len(nav_data),
                    'risk_free_rate': float(self.risk_free_rate),
                    'has_benchmark': len(benchmark_returns) > 0
                }
            )
            
            self.logger.info(f"Performance calculated for portfolio {portfolio_id}")
            return performance
            
        except Exception as e:
            self.logger.error(f"Performance calculation failed: {e}")
            raise
    
    async def _calculate_returns(self, nav_data: List[Dict]) -> List[float]:
        """计算收益率序列"""
        if len(nav_data) < 2:
            return []
        
        returns = []
        for i in range(1, len(nav_data)):
            prev_nav = float(nav_data[i-1]['nav'])
            curr_nav = float(nav_data[i]['nav'])
            if prev_nav > 0:
                daily_return = (curr_nav - prev_nav) / prev_nav
                returns.append(daily_return)
        
        return returns
    
    async def _calculate_total_return(self, nav_data: List[Dict]) -> Decimal:
        """计算总收益率"""
        if len(nav_data) < 2:
            return Decimal('0')
        
        initial_nav = Decimal(str(nav_data[0]['nav']))
        final_nav = Decimal(str(nav_data[-1]['nav']))
        
        if initial_nav > 0:
            return (final_nav - initial_nav) / initial_nav
        return Decimal('0')
    
    async def _calculate_annualized_return(self, returns: List[float]) -> Decimal:
        """计算年化收益率"""
        if not returns:
            return Decimal('0')
        
        # 几何平均收益率年化
        total_return = 1.0
        for ret in returns:
            total_return *= (1 + ret)
        
        trading_days = len(returns)
        if trading_days > 0:
            annualized = (total_return ** (252 / trading_days)) - 1
            return Decimal(str(annualized))
        
        return Decimal('0')
    
    async def _calculate_volatility(self, returns: List[float]) -> Decimal:
        """计算波动率 (年化)"""
        if len(returns) < 2:
            return Decimal('0')
        
        std_dev = np.std(returns, ddof=1)  # 样本标准差
        annualized_vol = std_dev * np.sqrt(252)  # 年化
        
        return Decimal(str(annualized_vol))
    
    async def _calculate_max_drawdown(self, nav_data: List[Dict]) -> Decimal:
        """计算最大回撤"""
        if len(nav_data) < 2:
            return Decimal('0')
        
        nav_values = [float(item['nav']) for item in nav_data]
        peak = nav_values[0]
        max_dd = 0.0
        
        for nav in nav_values[1:]:
            if nav > peak:
                peak = nav
            else:
                drawdown = (peak - nav) / peak
                max_dd = max(max_dd, drawdown)
        
        return Decimal(str(max_dd))
    
    async def _calculate_sharpe_ratio(self, returns: List[float], 
                                    annualized_return: Decimal, volatility: Decimal) -> Decimal:
        """计算夏普比率"""
        if volatility == 0:
            return Decimal('0')
        
        excess_return = annualized_return - self.risk_free_rate
        return excess_return / volatility
    
    async def _calculate_sortino_ratio(self, returns: List[float], 
                                     annualized_return: Decimal) -> Decimal:
        """计算索提诺比率"""
        if not returns:
            return Decimal('0')
        
        # 计算下行标准差
        negative_returns = [ret for ret in returns if ret < 0]
        if not negative_returns:
            return Decimal('999')  # 无负收益时返回很大的值
        
        downside_deviation = np.std(negative_returns, ddof=1) * np.sqrt(252)
        
        if downside_deviation > 0:
            excess_return = annualized_return - self.risk_free_rate
            return excess_return / Decimal(str(downside_deviation))
        
        return Decimal('0')
    
    async def _calculate_var(self, returns: List[float], confidence: float) -> Decimal:
        """计算风险价值 (VaR)"""
        if not returns:
            return Decimal('0')
        
        # 历史模拟法计算VaR
        percentile = (1 - confidence) * 100
        var = np.percentile(returns, percentile)
        
        return Decimal(str(abs(var)))
    
    async def _calculate_benchmark_metrics(self, returns: List[float], 
                                         benchmark_returns: List[float],
                                         portfolio_return: Decimal) -> tuple:
        """计算相对基准的指标"""
        if not returns or not benchmark_returns or len(returns) != len(benchmark_returns):
            return Decimal('0'), Decimal('0'), Decimal('0'), Decimal('0')
        
        try:
            # 计算alpha和beta
            portfolio_returns = np.array(returns)
            bench_returns = np.array(benchmark_returns)
            
            # Beta计算
            covariance = np.cov(portfolio_returns, bench_returns)[0][1]
            benchmark_variance = np.var(bench_returns, ddof=1)
            
            if benchmark_variance > 0:
                beta = Decimal(str(covariance / benchmark_variance))
            else:
                beta = Decimal('1')
            
            # Alpha计算 (年化)
            benchmark_annual_return = Decimal(str((np.mean(bench_returns) + 1) ** 252 - 1))
            alpha = portfolio_return - (self.risk_free_rate + beta * (benchmark_annual_return - self.risk_free_rate))
            
            # 跟踪误差
            tracking_returns = portfolio_returns - bench_returns
            tracking_error = Decimal(str(np.std(tracking_returns, ddof=1) * np.sqrt(252)))
            
            # 信息比率
            if tracking_error > 0:
                information_ratio = alpha / tracking_error
            else:
                information_ratio = Decimal('0')
            
            return alpha, beta, information_ratio, tracking_error
            
        except Exception as e:
            self.logger.warning(f"Failed to calculate benchmark metrics: {e}")
            return Decimal('0'), Decimal('0'), Decimal('0'), Decimal('0')


class PerformanceAnalyzer(BasicAnalyzer):
    """高级绩效分析器 (继承自BasicAnalyzer)"""
    
    async def calculate_performance(self, performance_data: Dict[str, Any]) -> PortfolioPerformance:
        """执行高级绩效分析"""
        # 当前使用基础分析器的功能
        # 实际可以扩展更多高级指标如Calmar比率、Burke比率等
        self.logger.info("Using advanced performance analysis")
        return await super().calculate_performance(performance_data)