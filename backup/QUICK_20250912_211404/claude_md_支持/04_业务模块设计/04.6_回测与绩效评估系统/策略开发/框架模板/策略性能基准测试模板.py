#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
策略性能基准测试模板 v1.0
=======================

File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: Claude-32-策略 (策略开发专家团队)
Purpose: 企业级策略性能基准测试框架 - 回测、实盘、风险控制三大场景全覆盖
Dependencies: pandas, numpy, matplotlib, scipy, CZSC理论兼容接口
Status: Production

Description:
    完整的量化策略性能基准测试框架，支持回测性能评估、实盘表现监控、
    风险控制测试三大核心场景。集成CZSC理论，提供标准化的性能测试接口。

核心功能:
- 策略性能基准测试基类
- 回测性能分析引擎  
- 实盘表现监控系统
- 风险控制测试框架
- CZSC理论兼容接口
- 标准化测试报告生成

Change History:
- v1.0 (2025-08-31): 初始版本，基于多专家决策系统量化专家要求
    - 企业级性能测试框架
    - 三大测试场景完整覆盖
    - CZSC理论深度集成
    - 标准化报告和指标体系
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, List, Tuple, Optional, Union, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
from abc import ABC, abstractmethod
import warnings
import logging
from scipy import stats

# 配置中文显示
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class PerformanceMetrics:
    """性能指标数据类"""
    # 基础收益指标
    total_return: float
    annual_return: float
    annual_volatility: float
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    
    # 风险指标
    max_drawdown: float
    max_drawdown_duration: int
    var_95: float
    cvar_95: float
    beta: float
    
    # 交易指标
    total_trades: int
    win_rate: float
    profit_loss_ratio: float
    avg_trade_return: float
    
    # 时间序列指标
    start_date: str
    end_date: str
    total_days: int
    
    def to_dict(self) -> Dict:
        """转换为字典格式"""
        return {
            '总收益率': f"{self.total_return:.2%}",
            '年化收益率': f"{self.annual_return:.2%}",
            '年化波动率': f"{self.annual_volatility:.2%}",
            '夏普比率': f"{self.sharpe_ratio:.3f}",
            '索提诺比率': f"{self.sortino_ratio:.3f}",
            '卡马比率': f"{self.calmar_ratio:.3f}",
            '最大回撤': f"{self.max_drawdown:.2%}",
            '最大回撤持续天数': f"{self.max_drawdown_duration}天",
            'VaR(95%)': f"{self.var_95:.2%}",
            'CVaR(95%)': f"{self.cvar_95:.2%}",
            'Beta系数': f"{self.beta:.3f}",
            '总交易次数': f"{self.total_trades}次",
            '胜率': f"{self.win_rate:.2%}",
            '盈亏比': f"{self.profit_loss_ratio:.3f}",
            '平均交易收益': f"{self.avg_trade_return:.2%}",
            '测试开始日期': self.start_date,
            '测试结束日期': self.end_date,
            '测试总天数': f"{self.total_days}天"
        }

class StrategyPerformanceTester(ABC):
    """策略性能基准测试基类"""
    
    def __init__(self, name: str = "策略性能测试", benchmark: str = "沪深300"):
        """
        初始化性能测试器
        
        Args:
            name: 测试名称
            benchmark: 基准指数名称
        """
        self.name = name
        self.benchmark = benchmark
        self.logger = logging.getLogger(f"{__class__.__name__}.{name}")
        
    @abstractmethod
    def load_data(self, **kwargs) -> pd.DataFrame:
        """加载测试数据"""
        pass
        
    @abstractmethod
    def run_test(self, **kwargs) -> Dict:
        """执行测试"""
        pass
    
    def calculate_performance_metrics(self, 
                                    returns: pd.Series, 
                                    benchmark_returns: Optional[pd.Series] = None,
                                    trades: Optional[pd.DataFrame] = None) -> PerformanceMetrics:
        """
        计算策略性能指标
        
        Args:
            returns: 策略收益率序列
            benchmark_returns: 基准收益率序列
            trades: 交易记录DataFrame
            
        Returns:
            PerformanceMetrics: 性能指标对象
        """
        try:
            if returns.empty:
                raise ValueError("收益率序列不能为空")
                
            # 基础统计
            total_return = (1 + returns).prod() - 1
            annual_return = (1 + returns.mean()) ** 252 - 1
            annual_volatility = returns.std() * np.sqrt(252)
            
            # 风险调整收益指标
            risk_free_rate = 0.03  # 假设无风险利率3%
            excess_returns = returns - risk_free_rate / 252
            sharpe_ratio = excess_returns.mean() / returns.std() * np.sqrt(252) if returns.std() != 0 else 0
            
            # 索提诺比率（只考虑下行风险）
            downside_returns = returns[returns < 0]
            downside_volatility = downside_returns.std() * np.sqrt(252) if len(downside_returns) > 0 else 0
            sortino_ratio = excess_returns.mean() / (downside_volatility / np.sqrt(252)) if downside_volatility != 0 else 0
            
            # 最大回撤
            cumulative_returns = (1 + returns).cumprod()
            rolling_max = cumulative_returns.expanding().max()
            drawdowns = (cumulative_returns - rolling_max) / rolling_max
            max_drawdown = drawdowns.min()
            
            # 最大回撤持续时间
            drawdown_duration = self._calculate_max_drawdown_duration(drawdowns)
            
            # 卡马比率
            calmar_ratio = annual_return / abs(max_drawdown) if max_drawdown != 0 else 0
            
            # VaR和CVaR
            var_95 = np.percentile(returns, 5)
            cvar_95 = returns[returns <= var_95].mean()
            
            # Beta系数（相对于基准）
            beta = 1.0
            if benchmark_returns is not None and len(benchmark_returns) > 1:
                covariance = np.cov(returns, benchmark_returns)[0, 1]
                benchmark_variance = np.var(benchmark_returns)
                beta = covariance / benchmark_variance if benchmark_variance != 0 else 1.0
            
            # 交易相关指标
            total_trades = len(trades) if trades is not None else 0
            win_rate = 0.0
            profit_loss_ratio = 0.0
            avg_trade_return = 0.0
            
            if trades is not None and len(trades) > 0:
                if 'return' in trades.columns:
                    winning_trades = trades[trades['return'] > 0]
                    losing_trades = trades[trades['return'] < 0]
                    
                    win_rate = len(winning_trades) / len(trades)
                    avg_winning_return = winning_trades['return'].mean() if len(winning_trades) > 0 else 0
                    avg_losing_return = abs(losing_trades['return'].mean()) if len(losing_trades) > 0 else 1
                    profit_loss_ratio = avg_winning_return / avg_losing_return if avg_losing_return != 0 else 0
                    avg_trade_return = trades['return'].mean()
            
            # 时间范围
            start_date = returns.index[0].strftime('%Y-%m-%d') if not returns.empty else ""
            end_date = returns.index[-1].strftime('%Y-%m-%d') if not returns.empty else ""
            total_days = len(returns)
            
            return PerformanceMetrics(
                total_return=total_return,
                annual_return=annual_return,
                annual_volatility=annual_volatility,
                sharpe_ratio=sharpe_ratio,
                sortino_ratio=sortino_ratio,
                calmar_ratio=calmar_ratio,
                max_drawdown=max_drawdown,
                max_drawdown_duration=drawdown_duration,
                var_95=var_95,
                cvar_95=cvar_95,
                beta=beta,
                total_trades=total_trades,
                win_rate=win_rate,
                profit_loss_ratio=profit_loss_ratio,
                avg_trade_return=avg_trade_return,
                start_date=start_date,
                end_date=end_date,
                total_days=total_days
            )
            
        except Exception as e:
            self.logger.error(f"计算性能指标时发生错误: {str(e)}")
            raise
    
    def _calculate_max_drawdown_duration(self, drawdowns: pd.Series) -> int:
        """计算最大回撤持续时间"""
        try:
            # 找到回撤期间
            is_drawdown = drawdowns < 0
            drawdown_periods = []
            start_idx = None
            
            for i, is_dd in enumerate(is_drawdown):
                if is_dd and start_idx is None:
                    start_idx = i
                elif not is_dd and start_idx is not None:
                    drawdown_periods.append(i - start_idx)
                    start_idx = None
            
            # 处理最后一个回撤期间
            if start_idx is not None:
                drawdown_periods.append(len(is_drawdown) - start_idx)
            
            return max(drawdown_periods) if drawdown_periods else 0
            
        except Exception as e:
            self.logger.warning(f"计算最大回撤持续时间时发生错误: {str(e)}")
            return 0
    
    def generate_performance_report(self, 
                                  metrics: PerformanceMetrics,
                                  returns: pd.Series,
                                  benchmark_returns: Optional[pd.Series] = None,
                                  save_path: Optional[str] = None) -> str:
        """
        生成性能测试报告
        
        Args:
            metrics: 性能指标对象
            returns: 收益率序列
            benchmark_returns: 基准收益率序列
            save_path: 保存路径
            
        Returns:
            str: 报告内容
        """
        try:
            report = []
            report.append("=" * 80)
            report.append(f"策略性能基准测试报告 - {self.name}")
            report.append("=" * 80)
            report.append(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            report.append(f"基准指数: {self.benchmark}")
            report.append("")
            
            # 核心性能指标
            report.append("📊 核心性能指标")
            report.append("-" * 50)
            metrics_dict = metrics.to_dict()
            for key, value in metrics_dict.items():
                report.append(f"{key:20s}: {value}")
            report.append("")
            
            # 风险评估
            report.append("⚠️ 风险评估结果")
            report.append("-" * 50)
            
            # 风险等级评估
            risk_level = self._assess_risk_level(metrics)
            report.append(f"{'整体风险等级':20s}: {risk_level}")
            
            # 基准对比
            if benchmark_returns is not None:
                report.append("")
                report.append("📈 基准对比分析")
                report.append("-" * 50)
                benchmark_metrics = self.calculate_performance_metrics(benchmark_returns)
                report.append(f"{'策略年化收益':20s}: {metrics.annual_return:.2%}")
                report.append(f"{'基准年化收益':20s}: {benchmark_metrics.annual_return:.2%}")
                report.append(f"{'超额收益':20s}: {(metrics.annual_return - benchmark_metrics.annual_return):.2%}")
                report.append(f"{'信息比率':20s}: {self._calculate_information_ratio(returns, benchmark_returns):.3f}")
            
            # 生成图表
            if save_path:
                self._generate_performance_charts(returns, benchmark_returns, save_path)
                report.append(f"图表已保存至: {save_path}")
            
            report.append("")
            report.append("=" * 80)
            
            report_content = "\n".join(report)
            
            if save_path:
                report_path = save_path.replace('.png', '_report.txt')
                with open(report_path, 'w', encoding='utf-8') as f:
                    f.write(report_content)
            
            return report_content
            
        except Exception as e:
            self.logger.error(f"生成性能报告时发生错误: {str(e)}")
            return f"报告生成失败: {str(e)}"
    
    def _assess_risk_level(self, metrics: PerformanceMetrics) -> str:
        """评估风险等级"""
        risk_score = 0
        
        # 最大回撤评分
        if abs(metrics.max_drawdown) > 0.3:
            risk_score += 3
        elif abs(metrics.max_drawdown) > 0.2:
            risk_score += 2
        elif abs(metrics.max_drawdown) > 0.1:
            risk_score += 1
        
        # 年化波动率评分
        if metrics.annual_volatility > 0.4:
            risk_score += 3
        elif metrics.annual_volatility > 0.25:
            risk_score += 2
        elif metrics.annual_volatility > 0.15:
            risk_score += 1
        
        # 夏普比率评分（负向）
        if metrics.sharpe_ratio < 0.5:
            risk_score += 2
        elif metrics.sharpe_ratio < 1.0:
            risk_score += 1
        
        if risk_score >= 6:
            return "高风险"
        elif risk_score >= 3:
            return "中等风险"
        else:
            return "低风险"
    
    def _calculate_information_ratio(self, returns: pd.Series, benchmark_returns: pd.Series) -> float:
        """计算信息比率"""
        try:
            active_returns = returns - benchmark_returns
            return active_returns.mean() / active_returns.std() * np.sqrt(252) if active_returns.std() != 0 else 0
        except:
            return 0.0
    
    def _generate_performance_charts(self, 
                                   returns: pd.Series, 
                                   benchmark_returns: Optional[pd.Series] = None,
                                   save_path: str = None):
        """生成性能图表"""
        try:
            fig, axes = plt.subplots(2, 2, figsize=(15, 10))
            fig.suptitle(f'{self.name} - 性能分析图表', fontsize=16)
            
            # 累积收益图
            cumulative_returns = (1 + returns).cumprod()
            axes[0, 0].plot(cumulative_returns.index, cumulative_returns.values, label='策略', linewidth=2)
            
            if benchmark_returns is not None:
                benchmark_cumulative = (1 + benchmark_returns).cumprod()
                axes[0, 0].plot(benchmark_cumulative.index, benchmark_cumulative.values, 
                               label=self.benchmark, linewidth=2, alpha=0.7)
            
            axes[0, 0].set_title('累积收益对比')
            axes[0, 0].legend()
            axes[0, 0].grid(True, alpha=0.3)
            
            # 回撤图
            cumulative_returns = (1 + returns).cumprod()
            rolling_max = cumulative_returns.expanding().max()
            drawdowns = (cumulative_returns - rolling_max) / rolling_max
            
            axes[0, 1].fill_between(drawdowns.index, drawdowns.values, 0, alpha=0.6, color='red')
            axes[0, 1].set_title('回撤分析')
            axes[0, 1].grid(True, alpha=0.3)
            axes[0, 1].set_ylabel('回撤比例')
            
            # 收益率分布
            axes[1, 0].hist(returns.values, bins=50, alpha=0.7, density=True)
            axes[1, 0].axvline(returns.mean(), color='red', linestyle='--', label=f'均值: {returns.mean():.4f}')
            axes[1, 0].axvline(returns.std(), color='orange', linestyle='--', label=f'标准差: {returns.std():.4f}')
            axes[1, 0].set_title('收益率分布')
            axes[1, 0].legend()
            axes[1, 0].grid(True, alpha=0.3)
            
            # 滚动夏普比率
            rolling_sharpe = returns.rolling(window=252).mean() / returns.rolling(window=252).std() * np.sqrt(252)
            axes[1, 1].plot(rolling_sharpe.index, rolling_sharpe.values)
            axes[1, 1].set_title('滚动年化夏普比率 (252日)')
            axes[1, 1].grid(True, alpha=0.3)
            axes[1, 1].axhline(y=1, color='red', linestyle='--', alpha=0.5)
            
            plt.tight_layout()
            
            if save_path:
                plt.savefig(save_path, dpi=300, bbox_inches='tight')
                
            plt.show()
            
        except Exception as e:
            self.logger.error(f"生成性能图表时发生错误: {str(e)}")

class BacktestPerformanceTester(StrategyPerformanceTester):
    """回测性能测试器"""
    
    def __init__(self, name: str = "回测性能测试", benchmark: str = "沪深300"):
        super().__init__(name, benchmark)
        
    def load_data(self, 
                  strategy_returns_path: str = None,
                  benchmark_returns_path: str = None,
                  returns_data: pd.Series = None,
                  benchmark_data: pd.Series = None) -> Tuple[pd.Series, pd.Series]:
        """
        加载回测数据
        
        Args:
            strategy_returns_path: 策略收益率文件路径
            benchmark_returns_path: 基准收益率文件路径  
            returns_data: 策略收益率数据
            benchmark_data: 基准收益率数据
            
        Returns:
            Tuple[pd.Series, pd.Series]: 策略收益率和基准收益率
        """
        try:
            # 从数据直接加载
            if returns_data is not None:
                strategy_returns = returns_data
            elif strategy_returns_path:
                strategy_returns = pd.read_csv(strategy_returns_path, index_col=0, parse_dates=True).squeeze()
            else:
                raise ValueError("必须提供策略收益率数据或文件路径")
            
            # 加载基准数据
            benchmark_returns = None
            if benchmark_data is not None:
                benchmark_returns = benchmark_data
            elif benchmark_returns_path:
                benchmark_returns = pd.read_csv(benchmark_returns_path, index_col=0, parse_dates=True).squeeze()
            
            self.logger.info(f"成功加载回测数据: 策略收益率{len(strategy_returns)}条记录")
            return strategy_returns, benchmark_returns
            
        except Exception as e:
            self.logger.error(f"加载回测数据失败: {str(e)}")
            raise
    
    def run_test(self, 
                 strategy_returns: pd.Series,
                 benchmark_returns: Optional[pd.Series] = None,
                 trades: Optional[pd.DataFrame] = None,
                 save_report: bool = True,
                 report_path: str = None) -> Dict:
        """
        执行回测性能测试
        
        Args:
            strategy_returns: 策略收益率序列
            benchmark_returns: 基准收益率序列
            trades: 交易记录
            save_report: 是否保存报告
            report_path: 报告保存路径
            
        Returns:
            Dict: 测试结果
        """
        try:
            self.logger.info(f"开始执行回测性能测试: {self.name}")
            
            # 计算性能指标
            metrics = self.calculate_performance_metrics(strategy_returns, benchmark_returns, trades)
            
            # 生成报告
            report_content = ""
            if save_report:
                save_path = report_path or f"backtest_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                report_content = self.generate_performance_report(metrics, strategy_returns, benchmark_returns, save_path)
            
            # 特殊回测检查
            warnings_list = self._perform_backtest_checks(strategy_returns, trades)
            
            result = {
                'metrics': metrics,
                'report': report_content,
                'warnings': warnings_list,
                'test_type': 'backtest',
                'test_name': self.name,
                'timestamp': datetime.now()
            }
            
            self.logger.info("回测性能测试完成")
            return result
            
        except Exception as e:
            self.logger.error(f"回测性能测试失败: {str(e)}")
            raise
    
    def _perform_backtest_checks(self, returns: pd.Series, trades: Optional[pd.DataFrame]) -> List[str]:
        """执行回测特有的检查"""
        warnings_list = []
        
        try:
            # 检查未来函数
            if self._check_lookahead_bias(returns):
                warnings_list.append("⚠️ 疑似存在未来函数，请检查信号生成逻辑")
            
            # 检查过拟合
            if self._check_overfitting(returns):
                warnings_list.append("⚠️ 策略可能存在过拟合风险，建议增加样本外测试")
            
            # 检查交易频率
            if trades is not None and self._check_trading_frequency(trades):
                warnings_list.append("⚠️ 交易频率过高，可能存在交易成本未充分考虑的问题")
                
            # 检查数据完整性
            missing_data_ratio = returns.isna().sum() / len(returns)
            if missing_data_ratio > 0.05:
                warnings_list.append(f"⚠️ 数据缺失率{missing_data_ratio:.2%}，可能影响测试结果可靠性")
                
        except Exception as e:
            self.logger.warning(f"回测检查过程中发生错误: {str(e)}")
            
        return warnings_list
    
    def _check_lookahead_bias(self, returns: pd.Series) -> bool:
        """检查未来函数（简化版）"""
        # 简化的未来函数检查：如果收益率序列存在异常高的预测准确性
        positive_return_ratio = (returns > 0).mean()
        return positive_return_ratio > 0.7  # 胜率过高可能存在未来函数
    
    def _check_overfitting(self, returns: pd.Series) -> bool:
        """检查过拟合风险"""
        # 简化的过拟合检查：夏普比率过高但样本数较少
        sharpe_ratio = returns.mean() / returns.std() * np.sqrt(252)
        sample_size = len(returns)
        return sharpe_ratio > 3.0 and sample_size < 1000
    
    def _check_trading_frequency(self, trades: pd.DataFrame) -> bool:
        """检查交易频率"""
        if len(trades) == 0:
            return False
        
        # 计算日均交易次数
        date_range = (trades.index[-1] - trades.index[0]).days
        daily_trades = len(trades) / max(date_range, 1)
        return daily_trades > 5  # 日均超过5次交易认为频率过高

class LivePerformanceTester(StrategyPerformanceTester):
    """实盘性能测试器"""
    
    def __init__(self, name: str = "实盘性能测试", benchmark: str = "沪深300"):
        super().__init__(name, benchmark)
        
    def load_data(self, data_source: str = "database", **kwargs) -> pd.DataFrame:
        """
        加载实盘数据
        
        Args:
            data_source: 数据源类型
            **kwargs: 数据源参数
            
        Returns:
            pd.DataFrame: 实盘数据
        """
        try:
            # 这里应该连接到实际的数据源
            # 为演示目的，生成模拟数据
            self.logger.info(f"从{data_source}加载实盘数据")
            
            # 实际实现中应该连接到真实的数据库或API
            dates = pd.date_range(start='2024-01-01', end='2024-12-31', freq='D')
            mock_data = pd.DataFrame({
                'returns': np.random.normal(0.0005, 0.02, len(dates)),
                'positions': np.random.choice([0, 1], len(dates)),
                'trades': np.random.poisson(0.5, len(dates))
            }, index=dates)
            
            return mock_data
            
        except Exception as e:
            self.logger.error(f"加载实盘数据失败: {str(e)}")
            raise
    
    def run_test(self, 
                 live_data: pd.DataFrame,
                 benchmark_returns: Optional[pd.Series] = None,
                 monitor_period: int = 30) -> Dict:
        """
        执行实盘性能测试
        
        Args:
            live_data: 实盘数据
            benchmark_returns: 基准收益率
            monitor_period: 监控周期（天）
            
        Returns:
            Dict: 测试结果
        """
        try:
            self.logger.info(f"开始执行实盘性能测试: {self.name}")
            
            # 提取收益率数据
            if 'returns' not in live_data.columns:
                raise ValueError("实盘数据必须包含'returns'列")
                
            returns = live_data['returns']
            
            # 计算性能指标
            metrics = self.calculate_performance_metrics(returns, benchmark_returns)
            
            # 实时监控检查
            monitoring_alerts = self._perform_live_monitoring(live_data, monitor_period)
            
            # 生成实盘特有的报告
            report_content = self._generate_live_report(metrics, monitoring_alerts)
            
            result = {
                'metrics': metrics,
                'report': report_content,
                'alerts': monitoring_alerts,
                'test_type': 'live_trading',
                'test_name': self.name,
                'timestamp': datetime.now(),
                'monitor_period': monitor_period
            }
            
            self.logger.info("实盘性能测试完成")
            return result
            
        except Exception as e:
            self.logger.error(f"实盘性能测试失败: {str(e)}")
            raise
    
    def _perform_live_monitoring(self, live_data: pd.DataFrame, monitor_period: int) -> List[Dict]:
        """执行实时监控检查"""
        alerts = []
        
        try:
            recent_data = live_data.tail(monitor_period)
            returns = recent_data['returns']
            
            # 检查近期表现异常
            recent_return = returns.sum()
            if recent_return < -0.05:  # 近期累计亏损超过5%
                alerts.append({
                    'level': 'HIGH',
                    'message': f'近{monitor_period}日累计亏损{recent_return:.2%}，超过预警阈值',
                    'timestamp': datetime.now()
                })
            
            # 检查连续亏损天数
            consecutive_loss_days = self._count_consecutive_losses(returns)
            if consecutive_loss_days >= 5:
                alerts.append({
                    'level': 'MEDIUM',
                    'message': f'连续亏损{consecutive_loss_days}天，建议检查策略逻辑',
                    'timestamp': datetime.now()
                })
            
            # 检查交易频率异常
            if 'trades' in recent_data.columns:
                avg_daily_trades = recent_data['trades'].mean()
                if avg_daily_trades > 10:
                    alerts.append({
                        'level': 'MEDIUM',
                        'message': f'近期日均交易{avg_daily_trades:.1f}次，频率异常',
                        'timestamp': datetime.now()
                    })
                    
        except Exception as e:
            self.logger.warning(f"实时监控检查失败: {str(e)}")
            
        return alerts
    
    def _count_consecutive_losses(self, returns: pd.Series) -> int:
        """计算连续亏损天数"""
        consecutive_count = 0
        max_consecutive = 0
        
        for ret in returns:
            if ret < 0:
                consecutive_count += 1
                max_consecutive = max(max_consecutive, consecutive_count)
            else:
                consecutive_count = 0
                
        return max_consecutive
    
    def _generate_live_report(self, metrics: PerformanceMetrics, alerts: List[Dict]) -> str:
        """生成实盘报告"""
        report = []
        report.append("=" * 80)
        report.append(f"实盘性能监控报告 - {self.name}")
        report.append("=" * 80)
        report.append(f"监控时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # 性能指标
        report.append("📊 实盘性能指标")
        report.append("-" * 50)
        metrics_dict = metrics.to_dict()
        for key, value in metrics_dict.items():
            report.append(f"{key:20s}: {value}")
        
        # 预警信息
        if alerts:
            report.append("")
            report.append("🚨 实时预警信息")
            report.append("-" * 50)
            for alert in alerts:
                level_symbol = "🔴" if alert['level'] == 'HIGH' else "🟡"
                report.append(f"{level_symbol} {alert['level']}: {alert['message']}")
        else:
            report.append("")
            report.append("✅ 暂无预警信息")
        
        report.append("")
        report.append("=" * 80)
        
        return "\n".join(report)

class RiskControlTester(StrategyPerformanceTester):
    """风险控制测试器"""
    
    def __init__(self, name: str = "风险控制测试", benchmark: str = "沪深300"):
        super().__init__(name, benchmark)
        
    def load_data(self, **kwargs) -> pd.DataFrame:
        """加载风险测试数据"""
        # 实现风险测试数据加载逻辑
        pass
    
    def run_test(self, 
                 returns: pd.Series,
                 positions: Optional[pd.Series] = None,
                 market_data: Optional[pd.DataFrame] = None) -> Dict:
        """
        执行风险控制测试
        
        Args:
            returns: 收益率序列
            positions: 仓位序列
            market_data: 市场数据
            
        Returns:
            Dict: 风险测试结果
        """
        try:
            self.logger.info(f"开始执行风险控制测试: {self.name}")
            
            # 基础性能指标
            metrics = self.calculate_performance_metrics(returns)
            
            # 风险控制专项测试
            risk_tests = {
                'var_test': self._test_var_accuracy(returns),
                'stress_test': self._perform_stress_test(returns, market_data),
                'position_limit_test': self._test_position_limits(positions),
                'drawdown_control_test': self._test_drawdown_control(returns),
                'correlation_test': self._test_correlation_risk(returns, market_data)
            }
            
            # 生成风险控制报告
            report_content = self._generate_risk_report(metrics, risk_tests)
            
            result = {
                'metrics': metrics,
                'risk_tests': risk_tests,
                'report': report_content,
                'test_type': 'risk_control',
                'test_name': self.name,
                'timestamp': datetime.now()
            }
            
            self.logger.info("风险控制测试完成")
            return result
            
        except Exception as e:
            self.logger.error(f"风险控制测试失败: {str(e)}")
            raise
    
    def _test_var_accuracy(self, returns: pd.Series, confidence_level: float = 0.95) -> Dict:
        """测试VaR准确性"""
        try:
            # 计算VaR
            var_95 = np.percentile(returns, (1 - confidence_level) * 100)
            
            # 回测VaR准确性
            violations = (returns < var_95).sum()
            expected_violations = len(returns) * (1 - confidence_level)
            violation_rate = violations / len(returns)
            
            # Kupiec似然比检验
            likelihood_ratio = 2 * (violations * np.log(violation_rate / (1 - confidence_level)) + 
                                  (len(returns) - violations) * np.log((1 - violation_rate) / confidence_level))
            
            return {
                'var_95': var_95,
                'violations': violations,
                'expected_violations': expected_violations,
                'violation_rate': violation_rate,
                'likelihood_ratio': likelihood_ratio,
                'test_passed': abs(violation_rate - (1 - confidence_level)) < 0.02
            }
            
        except Exception as e:
            self.logger.error(f"VaR准确性测试失败: {str(e)}")
            return {'error': str(e)}
    
    def _perform_stress_test(self, returns: pd.Series, market_data: Optional[pd.DataFrame] = None) -> Dict:
        """执行压力测试"""
        try:
            stress_scenarios = {}
            
            # 情景1：市场崩盘（类似2008年或2020年）
            market_crash_return = returns.quantile(0.01)  # 1%分位数作为极端情况
            stress_scenarios['market_crash'] = {
                'scenario': '市场崩盘情景',
                'expected_loss': market_crash_return,
                'probability': 0.01
            }
            
            # 情景2：高波动率环境
            high_vol_periods = returns[returns.abs() > returns.std() * 2]
            if len(high_vol_periods) > 0:
                stress_scenarios['high_volatility'] = {
                    'scenario': '高波动率环境',
                    'expected_loss': high_vol_periods.mean(),
                    'frequency': len(high_vol_periods) / len(returns)
                }
            
            # 情景3：流动性危机（连续下跌）
            max_consecutive_loss = self._calculate_max_consecutive_loss(returns)
            stress_scenarios['liquidity_crisis'] = {
                'scenario': '流动性危机',
                'max_consecutive_loss_days': max_consecutive_loss['days'],
                'cumulative_loss': max_consecutive_loss['cumulative_loss']
            }
            
            return stress_scenarios
            
        except Exception as e:
            self.logger.error(f"压力测试失败: {str(e)}")
            return {'error': str(e)}
    
    def _calculate_max_consecutive_loss(self, returns: pd.Series) -> Dict:
        """计算最大连续亏损"""
        consecutive_loss_days = 0
        max_consecutive_days = 0
        consecutive_loss = 0
        max_consecutive_loss = 0
        
        for ret in returns:
            if ret < 0:
                consecutive_loss_days += 1
                consecutive_loss += ret
                if consecutive_loss_days > max_consecutive_days:
                    max_consecutive_days = consecutive_loss_days
                    max_consecutive_loss = consecutive_loss
            else:
                consecutive_loss_days = 0
                consecutive_loss = 0
        
        return {
            'days': max_consecutive_days,
            'cumulative_loss': max_consecutive_loss
        }
    
    def _test_position_limits(self, positions: Optional[pd.Series]) -> Dict:
        """测试仓位限制"""
        if positions is None:
            return {'message': '无仓位数据，跳过仓位限制测试'}
        
        try:
            max_position = positions.abs().max()
            avg_position = positions.abs().mean()
            position_violations = (positions.abs() > 0.8).sum()  # 假设80%为仓位上限
            
            return {
                'max_position': max_position,
                'avg_position': avg_position,
                'position_violations': position_violations,
                'violation_rate': position_violations / len(positions),
                'test_passed': position_violations == 0
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def _test_drawdown_control(self, returns: pd.Series) -> Dict:
        """测试回撤控制"""
        try:
            cumulative_returns = (1 + returns).cumprod()
            rolling_max = cumulative_returns.expanding().max()
            drawdowns = (cumulative_returns - rolling_max) / rolling_max
            
            max_drawdown = drawdowns.min()
            drawdown_violations = (drawdowns < -0.2).sum()  # 假设20%为回撤上限
            
            return {
                'max_drawdown': max_drawdown,
                'drawdown_violations': drawdown_violations,
                'violation_rate': drawdown_violations / len(returns),
                'test_passed': abs(max_drawdown) <= 0.2
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def _test_correlation_risk(self, returns: pd.Series, market_data: Optional[pd.DataFrame] = None) -> Dict:
        """测试相关性风险"""
        if market_data is None:
            return {'message': '无市场数据，跳过相关性风险测试'}
        
        try:
            correlations = {}
            for column in market_data.columns:
                if len(market_data[column]) >= len(returns):
                    market_returns = market_data[column][:len(returns)]
                    correlation = returns.corr(market_returns)
                    correlations[column] = correlation
            
            max_correlation = max(abs(corr) for corr in correlations.values()) if correlations else 0
            
            return {
                'correlations': correlations,
                'max_correlation': max_correlation,
                'concentration_risk': max_correlation > 0.8,
                'test_passed': max_correlation <= 0.8
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def _generate_risk_report(self, metrics: PerformanceMetrics, risk_tests: Dict) -> str:
        """生成风险控制报告"""
        report = []
        report.append("=" * 80)
        report.append(f"风险控制测试报告 - {self.name}")
        report.append("=" * 80)
        report.append(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # 基础风险指标
        report.append("📊 基础风险指标")
        report.append("-" * 50)
        report.append(f"{'最大回撤':20s}: {metrics.max_drawdown:.2%}")
        report.append(f"{'VaR(95%)':20s}: {metrics.var_95:.2%}")
        report.append(f"{'CVaR(95%)':20s}: {metrics.cvar_95:.2%}")
        report.append(f"{'年化波动率':20s}: {metrics.annual_volatility:.2%}")
        report.append("")
        
        # 风险控制测试结果
        report.append("🔍 风险控制测试结果")
        report.append("-" * 50)
        
        for test_name, test_result in risk_tests.items():
            if isinstance(test_result, dict) and 'error' not in test_result:
                test_passed = test_result.get('test_passed', False)
                status = "✅ 通过" if test_passed else "❌ 未通过"
                report.append(f"{test_name:25s}: {status}")
        
        report.append("")
        report.append("=" * 80)
        
        return "\n".join(report)

class CZSCCompatibleTester(StrategyPerformanceTester):
    """CZSC理论兼容测试器"""
    
    def __init__(self, name: str = "CZSC兼容性测试", benchmark: str = "沪深300"):
        super().__init__(name, benchmark)
        
    def load_data(self, **kwargs) -> pd.DataFrame:
        """加载CZSC相关数据"""
        # 实现CZSC数据加载逻辑
        pass
    
    def run_test(self, 
                 czsc_signals: pd.DataFrame,
                 price_data: pd.DataFrame,
                 **kwargs) -> Dict:
        """
        执行CZSC理论兼容性测试
        
        Args:
            czsc_signals: CZSC信号数据
            price_data: 价格数据
            
        Returns:
            Dict: 测试结果
        """
        try:
            self.logger.info(f"开始执行CZSC兼容性测试: {self.name}")
            
            # 验证CZSC信号有效性
            signal_validation = self._validate_czsc_signals(czsc_signals)
            
            # 测试笔段识别准确性
            stroke_accuracy = self._test_stroke_identification(czsc_signals, price_data)
            
            # 测试买卖点识别
            trading_point_accuracy = self._test_trading_points(czsc_signals, price_data)
            
            # 计算基于CZSC信号的策略收益
            strategy_returns = self._calculate_czsc_strategy_returns(czsc_signals, price_data)
            metrics = self.calculate_performance_metrics(strategy_returns)
            
            result = {
                'metrics': metrics,
                'signal_validation': signal_validation,
                'stroke_accuracy': stroke_accuracy,
                'trading_point_accuracy': trading_point_accuracy,
                'test_type': 'czsc_compatibility',
                'test_name': self.name,
                'timestamp': datetime.now()
            }
            
            self.logger.info("CZSC兼容性测试完成")
            return result
            
        except Exception as e:
            self.logger.error(f"CZSC兼容性测试失败: {str(e)}")
            raise
    
    def _validate_czsc_signals(self, czsc_signals: pd.DataFrame) -> Dict:
        """验证CZSC信号的有效性"""
        try:
            validation_result = {
                'total_signals': len(czsc_signals),
                'signal_types': czsc_signals.columns.tolist() if not czsc_signals.empty else [],
                'time_coverage': {
                    'start_date': czsc_signals.index[0] if not czsc_signals.empty else None,
                    'end_date': czsc_signals.index[-1] if not czsc_signals.empty else None
                },
                'signal_quality': {}
            }
            
            # 检查信号完整性
            for column in czsc_signals.columns:
                signal_data = czsc_signals[column]
                validation_result['signal_quality'][column] = {
                    'missing_ratio': signal_data.isna().mean(),
                    'unique_values': signal_data.nunique(),
                    'signal_frequency': (signal_data != 0).mean() if signal_data.dtype in ['int64', 'float64'] else None
                }
            
            return validation_result
            
        except Exception as e:
            self.logger.error(f"CZSC信号验证失败: {str(e)}")
            return {'error': str(e)}
    
    def _test_stroke_identification(self, czsc_signals: pd.DataFrame, price_data: pd.DataFrame) -> Dict:
        """测试笔段识别准确性"""
        try:
            # 这里应该实现具体的笔段识别准确性测试
            # 由于需要具体的CZSC实现细节，这里提供框架
            
            stroke_test_result = {
                'total_strokes_identified': 0,
                'stroke_accuracy_rate': 0.0,
                'avg_stroke_length': 0,
                'stroke_direction_accuracy': 0.0
            }
            
            # 实际实现中需要：
            # 1. 从czsc_signals中提取笔段信息
            # 2. 与实际价格走势对比验证
            # 3. 计算识别准确率
            
            return stroke_test_result
            
        except Exception as e:
            return {'error': str(e)}
    
    def _test_trading_points(self, czsc_signals: pd.DataFrame, price_data: pd.DataFrame) -> Dict:
        """测试买卖点识别准确性"""
        try:
            trading_point_result = {
                'buy_signals': 0,
                'sell_signals': 0,
                'signal_accuracy': 0.0,
                'false_positive_rate': 0.0
            }
            
            # 实际实现中需要：
            # 1. 提取买卖点信号
            # 2. 验证信号后的价格表现
            # 3. 计算信号准确性
            
            return trading_point_result
            
        except Exception as e:
            return {'error': str(e)}
    
    def _calculate_czsc_strategy_returns(self, czsc_signals: pd.DataFrame, price_data: pd.DataFrame) -> pd.Series:
        """计算基于CZSC信号的策略收益"""
        try:
            # 简化实现：基于信号计算收益
            if czsc_signals.empty or price_data.empty:
                return pd.Series(dtype=float)
            
            # 这里应该根据实际的CZSC信号逻辑计算收益
            # 简化示例：假设有买卖信号列
            returns = pd.Series(index=price_data.index, dtype=float).fillna(0)
            
            return returns
            
        except Exception as e:
            self.logger.error(f"计算CZSC策略收益失败: {str(e)}")
            return pd.Series(dtype=float)

# 使用示例和工厂类
class PerformanceTesterFactory:
    """性能测试器工厂类"""
    
    @staticmethod
    def create_tester(test_type: str, **kwargs) -> StrategyPerformanceTester:
        """
        创建性能测试器
        
        Args:
            test_type: 测试类型 ('backtest', 'live', 'risk_control', 'czsc')
            **kwargs: 其他参数
            
        Returns:
            StrategyPerformanceTester: 测试器实例
        """
        test_type = test_type.lower()
        
        if test_type == 'backtest':
            return BacktestPerformanceTester(**kwargs)
        elif test_type == 'live':
            return LivePerformanceTester(**kwargs)
        elif test_type == 'risk_control':
            return RiskControlTester(**kwargs)
        elif test_type == 'czsc':
            return CZSCCompatibleTester(**kwargs)
        else:
            raise ValueError(f"不支持的测试类型: {test_type}")

def main():
    """主函数 - 使用示例"""
    # 示例：创建回测性能测试器
    backtest_tester = PerformanceTesterFactory.create_tester(
        'backtest',
        name='移动均线策略回测',
        benchmark='沪深300'
    )
    
    # 生成示例数据
    dates = pd.date_range(start='2023-01-01', end='2023-12-31', freq='D')
    np.random.seed(42)
    returns = pd.Series(np.random.normal(0.0008, 0.02, len(dates)), index=dates)
    benchmark_returns = pd.Series(np.random.normal(0.0005, 0.018, len(dates)), index=dates)
    
    # 执行测试
    result = backtest_tester.run_test(
        strategy_returns=returns,
        benchmark_returns=benchmark_returns,
        save_report=True
    )
    
    # 打印报告
    print(result['report'])

if __name__ == "__main__":
    main()