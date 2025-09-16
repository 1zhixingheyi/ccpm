"""
最大回撤计算器
实现各种回撤度量和分析方法
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Any, Tuple
from datetime import datetime, timedelta
import asyncio
from dataclasses import dataclass
from enum import Enum
import logging


class DrawdownMethod(Enum):
    """回撤计算方法"""
    SIMPLE = "simple"
    CALMAR = "calmar"
    STERLING = "sterling"
    BURKE = "burke"
    UNDERWATER = "underwater"
    RECOVERY = "recovery"


@dataclass
class DrawdownPeriod:
    """回撤期间详情"""
    start_date: datetime
    end_date: datetime
    recovery_date: Optional[datetime]
    peak_value: float
    trough_value: float
    drawdown_pct: float
    duration_days: int
    recovery_days: Optional[int]
    is_recovered: bool
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'start_date': self.start_date.isoformat(),
            'end_date': self.end_date.isoformat(),
            'recovery_date': self.recovery_date.isoformat() if self.recovery_date else None,
            'peak_value': self.peak_value,
            'trough_value': self.trough_value,
            'drawdown_pct': self.drawdown_pct,
            'duration_days': self.duration_days,
            'recovery_days': self.recovery_days,
            'is_recovered': self.is_recovered
        }


@dataclass
class DrawdownAnalysis:
    """回撤分析结果"""
    max_drawdown: float
    max_drawdown_duration: int
    max_recovery_time: int
    average_drawdown: float
    drawdown_frequency: float
    current_drawdown: float
    drawdown_periods: List[DrawdownPeriod]
    calmar_ratio: Optional[float] = None
    sterling_ratio: Optional[float] = None
    burke_ratio: Optional[float] = None
    pain_index: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'max_drawdown': self.max_drawdown,
            'max_drawdown_duration': self.max_drawdown_duration,
            'max_recovery_time': self.max_recovery_time,
            'average_drawdown': self.average_drawdown,
            'drawdown_frequency': self.drawdown_frequency,
            'current_drawdown': self.current_drawdown,
            'drawdown_periods': [period.to_dict() for period in self.drawdown_periods],
            'calmar_ratio': self.calmar_ratio,
            'sterling_ratio': self.sterling_ratio,
            'burke_ratio': self.burke_ratio,
            'pain_index': self.pain_index
        }


class DrawdownCalculator:
    """
    最大回撤计算器
    
    实现各种回撤度量方法，包括简单回撤、Calmar比率、Sterling比率等
    用于评估策略和投资组合的风险特征
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._cache = {}
        self._cache_ttl = 300  # 5分钟缓存
    
    async def calculate_drawdown_analysis(self,
                                        returns_or_prices: Union[np.ndarray, pd.Series],
                                        is_returns: bool = True,
                                        annual_return: Optional[float] = None) -> DrawdownAnalysis:
        """
        完整的回撤分析
        
        Args:
            returns_or_prices: 收益率序列或价格序列
            is_returns: 输入是否为收益率（True）还是价格（False）
            annual_return: 年化收益率（用于比率计算）
            
        Returns:
            DrawdownAnalysis: 完整回撤分析结果
        """
        try:
            # 数据预处理
            if isinstance(returns_or_prices, list):
                data = pd.Series(returns_or_prices)
            elif isinstance(returns_or_prices, np.ndarray):
                data = pd.Series(returns_or_prices)
            else:
                data = returns_or_prices.copy()
            
            # 生成缓存键
            cache_key = f"drawdown_{hash(str(data.values.tobytes()))}_{is_returns}_{annual_return}"
            
            # 检查缓存
            if cache_key in self._cache:
                cache_entry = self._cache[cache_key]
                if datetime.now() - cache_entry['timestamp'] < timedelta(seconds=self._cache_ttl):
                    return cache_entry['result']
            
            # 转换为累积净值
            if is_returns:
                cumulative_returns = (1 + data).cumprod()
            else:
                # 假设输入为价格序列
                cumulative_returns = data / data.iloc[0]
            
            # 计算回撤序列
            running_max = cumulative_returns.expanding().max()
            drawdown_series = (cumulative_returns - running_max) / running_max
            
            # 基本回撤指标
            max_drawdown = float(drawdown_series.min())
            current_drawdown = float(drawdown_series.iloc[-1])
            
            # 识别回撤期间
            drawdown_periods = self._identify_drawdown_periods(cumulative_returns, drawdown_series)
            
            # 计算回撤统计
            max_drawdown_duration = max([p.duration_days for p in drawdown_periods]) if drawdown_periods else 0
            max_recovery_time = max([p.recovery_days for p in drawdown_periods if p.recovery_days]) if drawdown_periods else 0
            
            # 平均回撤
            avg_drawdown = float(np.mean([p.drawdown_pct for p in drawdown_periods])) if drawdown_periods else 0
            
            # 回撤频率（每年回撤次数）
            total_periods = len(data)
            years = total_periods / 252  # 假设252个交易日为一年
            drawdown_frequency = len(drawdown_periods) / years if years > 0 else 0
            
            # 计算风险调整比率
            calmar_ratio = None
            sterling_ratio = None
            burke_ratio = None
            pain_index = None
            
            if annual_return is not None and max_drawdown != 0:
                # Calmar比率 = 年化收益率 / 最大回撤
                calmar_ratio = annual_return / abs(max_drawdown)
                
                # Sterling比率 = 年化收益率 / 平均回撤
                if avg_drawdown != 0:
                    sterling_ratio = annual_return / abs(avg_drawdown)
                
                # Burke比率 = 年化收益率 / sqrt(回撤平方和)
                drawdown_squares_sum = np.sum([p.drawdown_pct**2 for p in drawdown_periods])
                if drawdown_squares_sum > 0:
                    burke_ratio = annual_return / np.sqrt(drawdown_squares_sum / len(drawdown_periods))
            
            # Pain Index (痛苦指数)
            pain_index = float(np.mean(np.abs(drawdown_series)))
            
            result = DrawdownAnalysis(
                max_drawdown=max_drawdown,
                max_drawdown_duration=max_drawdown_duration,
                max_recovery_time=max_recovery_time,
                average_drawdown=avg_drawdown,
                drawdown_frequency=drawdown_frequency,
                current_drawdown=current_drawdown,
                drawdown_periods=drawdown_periods,
                calmar_ratio=calmar_ratio,
                sterling_ratio=sterling_ratio,
                burke_ratio=burke_ratio,
                pain_index=pain_index
            )
            
            # 缓存结果
            self._cache[cache_key] = {
                'result': result,
                'timestamp': datetime.now()
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"回撤分析失败: {e}")
            raise
    
    def _identify_drawdown_periods(self, cumulative_returns: pd.Series, 
                                 drawdown_series: pd.Series) -> List[DrawdownPeriod]:
        """识别回撤期间"""
        periods = []
        
        # 找到所有峰值和谷值
        running_max = cumulative_returns.expanding().max()
        is_new_peak = cumulative_returns == running_max
        
        current_period = None
        peak_idx = 0
        
        for i in range(len(cumulative_returns)):
            if is_new_peak.iloc[i]:
                # 新的峰值
                if current_period is not None:
                    # 结束当前回撤期间
                    current_period['recovery_date'] = cumulative_returns.index[i]
                    current_period['recovery_days'] = (
                        cumulative_returns.index[i] - current_period['end_date']
                    ).days if hasattr(cumulative_returns.index[i], 'days') else i - current_period['end_idx']
                    current_period['is_recovered'] = True
                    
                    periods.append(DrawdownPeriod(**current_period))
                    current_period = None
                
                peak_idx = i
            
            elif drawdown_series.iloc[i] < -0.001:  # 回撤超过0.1%才认为是回撤
                if current_period is None:
                    # 开始新的回撤期间
                    current_period = {
                        'start_date': cumulative_returns.index[peak_idx],
                        'peak_value': float(cumulative_returns.iloc[peak_idx]),
                        'start_idx': peak_idx
                    }
                
                # 更新回撤期间信息
                if current_period['peak_value'] > 0:  # 避免除零
                    current_drawdown = (cumulative_returns.iloc[i] - current_period['peak_value']) / current_period['peak_value']
                else:
                    current_drawdown = 0
                
                # 如果这是更深的回撤，更新谷底
                if 'trough_value' not in current_period or cumulative_returns.iloc[i] < current_period['trough_value']:
                    current_period.update({
                        'end_date': cumulative_returns.index[i],
                        'trough_value': float(cumulative_returns.iloc[i]),
                        'drawdown_pct': float(current_drawdown),
                        'end_idx': i
                    })
        
        # 处理最后一个未恢复的回撤期间
        if current_period is not None:
            current_period.update({
                'duration_days': (current_period['end_date'] - current_period['start_date']).days if hasattr(current_period['end_date'], 'days') else current_period['end_idx'] - current_period['start_idx'],
                'recovery_date': None,
                'recovery_days': None,
                'is_recovered': False
            })
            periods.append(DrawdownPeriod(**current_period))
        
        # 计算已完成期间的持续时间
        for period in periods:
            if period.is_recovered:
                period.duration_days = (period.end_date - period.start_date).days if hasattr(period.end_date, 'days') else 0
        
        return periods
    
    async def calculate_underwater_curve(self, 
                                       returns_or_prices: Union[np.ndarray, pd.Series],
                                       is_returns: bool = True) -> pd.DataFrame:
        """
        计算水下曲线
        
        水下曲线显示投资组合相对于历史最高点的回撤情况
        """
        try:
            if isinstance(returns_or_prices, np.ndarray):
                data = pd.Series(returns_or_prices)
            else:
                data = returns_or_prices.copy()
            
            # 转换为累积净值
            if is_returns:
                cumulative_value = (1 + data).cumprod()
            else:
                cumulative_value = data / data.iloc[0]
            
            # 计算历史最高值
            running_max = cumulative_value.expanding().max()
            
            # 计算回撤
            drawdown = (cumulative_value - running_max) / running_max
            
            # 水下天数（连续回撤天数）
            underwater_days = pd.Series(0, index=cumulative_value.index)
            current_underwater = 0
            
            for i in range(len(drawdown)):
                if drawdown.iloc[i] < 0:
                    current_underwater += 1
                else:
                    current_underwater = 0
                underwater_days.iloc[i] = current_underwater
            
            return pd.DataFrame({
                'cumulative_value': cumulative_value,
                'running_max': running_max,
                'drawdown_pct': drawdown * 100,
                'underwater_days': underwater_days
            })
            
        except Exception as e:
            self.logger.error(f"水下曲线计算失败: {e}")
            raise
    
    async def calculate_conditional_drawdown(self,
                                           returns: np.ndarray,
                                           confidence_level: float = 0.95) -> Dict[str, float]:
        """
        计算条件回撤 (Conditional Drawdown at Risk, CDaR)
        
        CDaR是回撤的VaR版本，度量在给定置信水平下的最大可能回撤
        """
        try:
            # 计算累积净值
            cumulative_returns = np.cumprod(1 + returns)
            
            # 计算所有可能的回撤
            all_drawdowns = []
            
            for i in range(len(cumulative_returns)):
                peak_value = np.max(cumulative_returns[:i+1])
                current_drawdown = (cumulative_returns[i] - peak_value) / peak_value
                if current_drawdown < 0:
                    all_drawdowns.append(abs(current_drawdown))
            
            if not all_drawdowns:
                return {
                    'conditional_drawdown': 0.0,
                    'drawdown_var': 0.0,
                    'average_tail_drawdown': 0.0,
                    'confidence_level': confidence_level
                }
            
            all_drawdowns = np.array(all_drawdowns)
            
            # 计算回撤VaR
            var_percentile = confidence_level * 100
            drawdown_var = np.percentile(all_drawdowns, var_percentile)
            
            # 计算条件回撤（超过VaR的平均回撤）
            tail_drawdowns = all_drawdowns[all_drawdowns >= drawdown_var]
            conditional_drawdown = np.mean(tail_drawdowns) if len(tail_drawdowns) > 0 else drawdown_var
            
            return {
                'conditional_drawdown': float(conditional_drawdown),
                'drawdown_var': float(drawdown_var),
                'average_tail_drawdown': float(np.mean(tail_drawdowns)) if len(tail_drawdowns) > 0 else 0.0,
                'confidence_level': confidence_level
            }
            
        except Exception as e:
            self.logger.error(f"条件回撤计算失败: {e}")
            raise
    
    async def calculate_recovery_analysis(self, 
                                        returns: Union[np.ndarray, pd.Series]) -> Dict[str, Any]:
        """
        回撤恢复分析
        
        分析历史回撤的恢复特征和模式
        """
        try:
            if isinstance(returns, np.ndarray):
                returns_series = pd.Series(returns)
            else:
                returns_series = returns.copy()
            
            cumulative_returns = (1 + returns_series).cumprod()
            
            # 获取回撤分析
            drawdown_analysis = await self.calculate_drawdown_analysis(returns_series, is_returns=True)
            
            # 分析恢复模式
            recovery_times = [p.recovery_days for p in drawdown_analysis.drawdown_periods 
                            if p.recovery_days is not None]
            
            drawdown_depths = [abs(p.drawdown_pct) for p in drawdown_analysis.drawdown_periods]
            
            # 恢复统计
            recovery_stats = {}
            if recovery_times:
                recovery_stats = {
                    'average_recovery_time': float(np.mean(recovery_times)),
                    'median_recovery_time': float(np.median(recovery_times)),
                    'max_recovery_time': max(recovery_times),
                    'min_recovery_time': min(recovery_times),
                    'recovery_time_std': float(np.std(recovery_times))
                }
            
            # 回撤深度统计
            depth_stats = {}
            if drawdown_depths:
                depth_stats = {
                    'average_drawdown_depth': float(np.mean(drawdown_depths)),
                    'median_drawdown_depth': float(np.median(drawdown_depths)),
                    'max_drawdown_depth': max(drawdown_depths),
                    'min_drawdown_depth': min(drawdown_depths),
                    'drawdown_depth_std': float(np.std(drawdown_depths))
                }
            
            # 回撤-恢复关系分析
            correlation_analysis = {}
            if len(recovery_times) == len(drawdown_depths) and len(recovery_times) > 1:
                # 回撤深度与恢复时间的相关性
                depth_recovery_corr = np.corrcoef(drawdown_depths[:len(recovery_times)], recovery_times)[0, 1]
                correlation_analysis['depth_recovery_correlation'] = float(depth_recovery_corr)
            
            return {
                'recovery_statistics': recovery_stats,
                'depth_statistics': depth_stats,
                'correlation_analysis': correlation_analysis,
                'total_drawdown_periods': len(drawdown_analysis.drawdown_periods),
                'recovered_periods': len([p for p in drawdown_analysis.drawdown_periods if p.is_recovered]),
                'ongoing_drawdowns': len([p for p in drawdown_analysis.drawdown_periods if not p.is_recovered])
            }
            
        except Exception as e:
            self.logger.error(f"回撤恢复分析失败: {e}")
            raise
    
    async def calculate_risk_adjusted_ratios(self,
                                           returns: Union[np.ndarray, pd.Series],
                                           risk_free_rate: float = 0.03,
                                           annual_return: Optional[float] = None) -> Dict[str, float]:
        """
        计算基于回撤的风险调整比率
        
        Args:
            returns: 收益率序列
            risk_free_rate: 无风险利率
            annual_return: 年化收益率
            
        Returns:
            各种风险调整比率字典
        """
        try:
            if isinstance(returns, np.ndarray):
                returns_series = pd.Series(returns)
            else:
                returns_series = returns.copy()
            
            # 如果没有提供年化收益率，则计算
            if annual_return is None:
                annual_return = float(returns_series.mean() * 252)
            
            # 获取回撤分析
            drawdown_analysis = await self.calculate_drawdown_analysis(returns_series, is_returns=True, annual_return=annual_return)
            
            ratios = {}
            
            # Calmar比率
            if drawdown_analysis.calmar_ratio is not None:
                ratios['calmar_ratio'] = drawdown_analysis.calmar_ratio
            
            # Sterling比率
            if drawdown_analysis.sterling_ratio is not None:
                ratios['sterling_ratio'] = drawdown_analysis.sterling_ratio
            
            # Burke比率
            if drawdown_analysis.burke_ratio is not None:
                ratios['burke_ratio'] = drawdown_analysis.burke_ratio
            
            # Pain Index
            if drawdown_analysis.pain_index is not None:
                ratios['pain_index'] = drawdown_analysis.pain_index
            
            # Martin比率 (类似Sharpe但使用回撤)
            if drawdown_analysis.max_drawdown != 0:
                martin_ratio = (annual_return - risk_free_rate) / abs(drawdown_analysis.max_drawdown)
                ratios['martin_ratio'] = martin_ratio
            
            # Ulcer指数和UPI
            ulcer_index = self._calculate_ulcer_index(returns_series)
            if ulcer_index > 0:
                upi = (annual_return - risk_free_rate) / ulcer_index
                ratios['ulcer_index'] = ulcer_index
                ratios['ulcer_performance_index'] = upi
            
            # Recovery Factor (恢复系数)
            if drawdown_analysis.max_drawdown != 0:
                recovery_factor = annual_return / abs(drawdown_analysis.max_drawdown)
                ratios['recovery_factor'] = recovery_factor
            
            return ratios
            
        except Exception as e:
            self.logger.error(f"风险调整比率计算失败: {e}")
            raise
    
    def _calculate_ulcer_index(self, returns: pd.Series) -> float:
        """计算Ulcer指数"""
        cumulative_returns = (1 + returns).cumprod()
        running_max = cumulative_returns.expanding().max()
        drawdown_series = (cumulative_returns - running_max) / running_max
        
        # Ulcer指数 = sqrt(回撤平方的平均值)
        ulcer_index = np.sqrt(np.mean(drawdown_series ** 2))
        return float(ulcer_index)
    
    async def calculate_tail_drawdown_analysis(self,
                                             returns: Union[np.ndarray, pd.Series],
                                             percentiles: List[float] = [0.99, 0.95, 0.90]) -> Dict[str, float]:
        """
        尾部回撤分析
        
        分析极端回撤情况的统计特征
        """
        try:
            if isinstance(returns, np.ndarray):
                returns_series = pd.Series(returns)
            else:
                returns_series = returns.copy()
            
            # 计算累积净值和回撤
            cumulative_returns = (1 + returns_series).cumprod()
            running_max = cumulative_returns.expanding().max()
            drawdown_series = (cumulative_returns - running_max) / running_max
            
            # 提取所有负回撤
            negative_drawdowns = drawdown_series[drawdown_series < 0]
            drawdown_magnitudes = np.abs(negative_drawdowns)
            
            if len(drawdown_magnitudes) == 0:
                return {'no_drawdowns': True}
            
            tail_analysis = {}
            
            # 计算各分位数的回撤
            for percentile in percentiles:
                percentile_value = np.percentile(drawdown_magnitudes, percentile * 100)
                tail_analysis[f'drawdown_{int(percentile*100)}th_percentile'] = float(percentile_value)
            
            # 极值统计
            tail_analysis.update({
                'worst_drawdown': float(np.max(drawdown_magnitudes)),
                'second_worst_drawdown': float(np.sort(drawdown_magnitudes)[-2]) if len(drawdown_magnitudes) > 1 else float(np.max(drawdown_magnitudes)),
                'average_tail_drawdown_99': float(np.mean(drawdown_magnitudes[drawdown_magnitudes >= np.percentile(drawdown_magnitudes, 99)])),
                'tail_drawdown_count_99': int(np.sum(drawdown_magnitudes >= np.percentile(drawdown_magnitudes, 99))),
                'tail_ratio_99_95': float(np.percentile(drawdown_magnitudes, 99) / np.percentile(drawdown_magnitudes, 95)) if np.percentile(drawdown_magnitudes, 95) > 0 else 0
            })
            
            return tail_analysis
            
        except Exception as e:
            self.logger.error(f"尾部回撤分析失败: {e}")
            raise
    
    async def calculate_rolling_drawdown_metrics(self,
                                               returns: Union[np.ndarray, pd.Series],
                                               window_size: int = 252) -> pd.DataFrame:
        """
        计算滚动回撤指标
        
        Args:
            returns: 收益率序列
            window_size: 滚动窗口大小（默认1年）
            
        Returns:
            滚动回撤指标DataFrame
        """
        try:
            if isinstance(returns, np.ndarray):
                returns_series = pd.Series(returns)
            else:
                returns_series = returns.copy()
            
            if len(returns_series) < window_size:
                raise ValueError(f"数据长度不足，需要至少{window_size}个观测值")
            
            rolling_metrics = []
            
            for i in range(window_size, len(returns_series) + 1):
                window_returns = returns_series.iloc[i-window_size:i]
                
                # 计算该窗口的回撤分析
                window_analysis = await self.calculate_drawdown_analysis(
                    window_returns, is_returns=True
                )
                
                # 计算年化收益率
                window_annual_return = window_returns.mean() * 252
                
                metrics = {
                    'period_end': i - 1,
                    'max_drawdown': window_analysis.max_drawdown,
                    'average_drawdown': window_analysis.average_drawdown,
                    'current_drawdown': window_analysis.current_drawdown,
                    'drawdown_frequency': window_analysis.drawdown_frequency,
                    'max_drawdown_duration': window_analysis.max_drawdown_duration,
                    'pain_index': window_analysis.pain_index,
                    'annual_return': window_annual_return
                }
                
                # 添加比率指标
                if window_analysis.max_drawdown != 0:
                    metrics['calmar_ratio'] = window_annual_return / abs(window_analysis.max_drawdown)
                
                if window_analysis.average_drawdown != 0:
                    metrics['sterling_ratio'] = window_annual_return / abs(window_analysis.average_drawdown)
                
                rolling_metrics.append(metrics)
            
            return pd.DataFrame(rolling_metrics)
            
        except Exception as e:
            self.logger.error(f"滚动回撤指标计算失败: {e}")
            raise
    
    async def analyze_drawdown_clustering(self, 
                                        returns: Union[np.ndarray, pd.Series]) -> Dict[str, Any]:
        """
        回撤聚类分析
        
        分析回撤是否存在聚类现象（风险传染）
        """
        try:
            if isinstance(returns, np.ndarray):
                returns_series = pd.Series(returns)
            else:
                returns_series = returns.copy()
            
            # 获取回撤期间
            drawdown_analysis = await self.calculate_drawdown_analysis(returns_series, is_returns=True)
            
            if len(drawdown_analysis.drawdown_periods) < 2:
                return {'insufficient_data': True, 'periods_count': len(drawdown_analysis.drawdown_periods)}
            
            # 分析回撤期间的间隔
            intervals = []
            for i in range(1, len(drawdown_analysis.drawdown_periods)):
                if drawdown_analysis.drawdown_periods[i-1].recovery_date:
                    interval_days = (drawdown_analysis.drawdown_periods[i].start_date - 
                                   drawdown_analysis.drawdown_periods[i-1].recovery_date).days
                    intervals.append(interval_days)
            
            clustering_metrics = {}
            
            if intervals:
                # 间隔统计
                intervals_array = np.array(intervals)
                clustering_metrics.update({
                    'average_interval': float(np.mean(intervals_array)),
                    'median_interval': float(np.median(intervals_array)),
                    'min_interval': min(intervals),
                    'max_interval': max(intervals),
                    'interval_std': float(np.std(intervals_array))
                })
                
                # 聚类检测（基于间隔分布）
                short_intervals = np.sum(intervals_array < np.mean(intervals_array) / 2)
                clustering_score = short_intervals / len(intervals_array)
                clustering_metrics['clustering_score'] = float(clustering_score)
                clustering_metrics['clustering_interpretation'] = self._interpret_clustering(clustering_score)
            
            # 回撤严重性分析
            severity_analysis = self._analyze_drawdown_severity(drawdown_analysis.drawdown_periods)
            clustering_metrics.update(severity_analysis)
            
            return clustering_metrics
            
        except Exception as e:
            self.logger.error(f"回撤聚类分析失败: {e}")
            raise
    
    def _interpret_clustering(self, clustering_score: float) -> str:
        """解释聚类得分"""
        if clustering_score > 0.6:
            return "高度聚类 - 回撤存在明显聚集现象"
        elif clustering_score > 0.4:
            return "中度聚类 - 回撤存在一定聚集趋势"
        elif clustering_score > 0.2:
            return "轻度聚类 - 回撤分布相对均匀"
        else:
            return "无聚类 - 回撤随机分布"
    
    def _analyze_drawdown_severity(self, drawdown_periods: List[DrawdownPeriod]) -> Dict[str, Any]:
        """分析回撤严重性分布"""
        if not drawdown_periods:
            return {}
        
        drawdown_depths = [abs(p.drawdown_pct) for p in drawdown_periods]
        durations = [p.duration_days for p in drawdown_periods]
        
        # 严重性分类
        severe_drawdowns = [d for d in drawdown_depths if d > 0.10]  # >10%
        moderate_drawdowns = [d for d in drawdown_depths if 0.05 < d <= 0.10]  # 5-10%
        mild_drawdowns = [d for d in drawdown_depths if d <= 0.05]  # <=5%
        
        return {
            'severe_drawdown_count': len(severe_drawdowns),
            'moderate_drawdown_count': len(moderate_drawdowns),
            'mild_drawdown_count': len(mild_drawdowns),
            'severe_drawdown_pct': len(severe_drawdowns) / len(drawdown_periods) * 100,
            'average_severe_drawdown': float(np.mean(severe_drawdowns)) if severe_drawdowns else 0,
            'average_duration': float(np.mean(durations)),
            'max_duration': max(durations),
            'duration_std': float(np.std(durations))
        }
    
    async def calculate_portfolio_drawdown_attribution(self,
                                                     portfolio_returns: pd.Series,
                                                     asset_returns: Dict[str, pd.Series],
                                                     weights: Dict[str, float]) -> Dict[str, Any]:
        """
        组合回撤归因分析
        
        分析各资产对组合回撤的贡献
        """
        try:
            # 计算组合回撤
            portfolio_analysis = await self.calculate_drawdown_analysis(portfolio_returns, is_returns=True)
            
            attribution_results = {}
            
            for asset_name, asset_return_series in asset_returns.items():
                weight = weights.get(asset_name, 0)
                
                # 计算资产回撤
                asset_analysis = await self.calculate_drawdown_analysis(asset_return_series, is_returns=True)
                
                # 简化的回撤贡献计算
                # 实际应该使用更复杂的归因模型
                contribution = weight * asset_analysis.max_drawdown
                
                attribution_results[asset_name] = {
                    'weight': weight,
                    'asset_max_drawdown': asset_analysis.max_drawdown,
                    'contribution_to_portfolio_drawdown': contribution,
                    'contribution_percentage': abs(contribution / portfolio_analysis.max_drawdown * 100) if portfolio_analysis.max_drawdown != 0 else 0,
                    'risk_contribution_ratio': abs(contribution) / (weight * abs(portfolio_analysis.max_drawdown)) if weight > 0 and portfolio_analysis.max_drawdown != 0 else 0
                }
            
            # 总结统计
            total_contribution = sum([attr['contribution_to_portfolio_drawdown'] for attr in attribution_results.values()])
            
            summary = {
                'portfolio_max_drawdown': portfolio_analysis.max_drawdown,
                'total_attributed_drawdown': total_contribution,
                'attribution_accuracy': abs(total_contribution / portfolio_analysis.max_drawdown) if portfolio_analysis.max_drawdown != 0 else 0,
                'largest_contributor': max(attribution_results.keys(), 
                                         key=lambda k: abs(attribution_results[k]['contribution_to_portfolio_drawdown'])) if attribution_results else None,
                'most_risky_asset': max(attribution_results.keys(), 
                                      key=lambda k: abs(attribution_results[k]['asset_max_drawdown'])) if attribution_results else None
            }
            
            return {
                'asset_attributions': attribution_results,
                'summary': summary
            }
            
        except Exception as e:
            self.logger.error(f"组合回撤归因分析失败: {e}")
            raise
    
    def _validate_and_convert_data(self, data: Union[pd.DataFrame, Dict[str, np.ndarray]]) -> pd.DataFrame:
        """验证和转换数据格式"""
        if isinstance(data, dict):
            df = pd.DataFrame(data)
        elif isinstance(data, pd.DataFrame):
            df = data.copy()
        else:
            raise ValueError("不支持的数据格式")
        
        df = df.dropna()
        
        if len(df) < 30:
            raise ValueError("数据不足，至少需要30个观测值")
        
        return df
    
    async def get_health_status(self) -> Dict[str, Any]:
        """获取计算器健康状态"""
        return {
            'status': 'healthy',
            'cache_size': len(self._cache),
            'cache_ttl': self._cache_ttl,
            'supported_methods': [method.value for method in DrawdownMethod],
            'last_calculation': max([entry['timestamp'] for entry in self._cache.values()]) if self._cache else None
        }
    
    async def clear_cache(self):
        """清空缓存"""
        self._cache.clear()
        self.logger.info("回撤计算器缓存已清空")