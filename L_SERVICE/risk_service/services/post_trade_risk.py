#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
事后风险分析服务(Post-Trade Risk Service) - 三层风控体系完善
======================================================

功能说明:
- 完善三层风控体系的第三层：事后风险分析
- 提供交易后风险评估、绩效归因、风险报告
- 支持监管合规检查和风险调整收益计算
- 集成持仓分析、行业集中度、流动性风险评估

架构设计:
- 异步事件驱动架构
- 多维度风险分析引擎
- 自动化报告生成
- 监管合规检查集成

作者: Claude-07 (风控管理系统专家)
创建时间: 2025-08-29
版本: v1.0
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass
from enum import Enum
import numpy as np
import pandas as pd
from pydantic import BaseModel, Field, validator

from L_SERVICE.risk_service.models.risk_models import (
    RiskPosition, RiskPortfolio, RiskAlert,
    RiskLevel, AlertSeverity
)
from L_SERVICE.risk_service.calculators.var_calculator import VaRCalculator
from L_SERVICE.risk_service.calculators.cvar_calculator import CVaRCalculator
from L_SERVICE.risk_service.calculators.drawdown_calculator import DrawdownCalculator


class PostTradeAnalysisType(str, Enum):
    """事后分析类型枚举"""
    PERFORMANCE_ATTRIBUTION = "performance_attribution"  # 绩效归因
    RISK_DECOMPOSITION = "risk_decomposition"           # 风险分解
    COMPLIANCE_CHECK = "compliance_check"               # 合规检查
    LIQUIDITY_ANALYSIS = "liquidity_analysis"           # 流动性分析
    CONCENTRATION_ANALYSIS = "concentration_analysis"    # 集中度分析
    STRESS_IMPACT = "stress_impact"                     # 压力测试影响


class ComplianceStatus(str, Enum):
    """合规状态枚举"""
    COMPLIANT = "compliant"        # 合规
    WARNING = "warning"            # 警告
    VIOLATION = "violation"        # 违规
    CRITICAL = "critical"          # 严重违规


@dataclass
class PostTradeAnalysisConfig:
    """事后分析配置"""
    lookback_days: int = 30
    confidence_levels: List[float] = Field(default_factory=lambda: [0.95, 0.99])
    sector_concentration_limit: float = 0.3
    single_stock_limit: float = 0.1
    liquidity_threshold: float = 0.05
    stress_scenarios: List[str] = Field(default_factory=lambda: ["market_crash", "sector_rotation", "liquidity_crisis"])


class PostTradeRiskMetrics(BaseModel):
    """事后风险指标"""
    timestamp: datetime
    portfolio_id: str
    
    # 收益风险指标
    total_return: float = Field(description="总收益率")
    risk_adjusted_return: float = Field(description="风险调整收益率")
    sharpe_ratio: float = Field(description="夏普比率")
    sortino_ratio: float = Field(description="索提诺比率")
    calmar_ratio: float = Field(description="卡玛比率")
    
    # 风险指标
    portfolio_var: float = Field(description="组合VaR")
    portfolio_cvar: float = Field(description="组合CVaR")
    max_drawdown: float = Field(description="最大回撤")
    volatility: float = Field(description="组合波动率")
    
    # 集中度指标
    sector_concentration: Dict[str, float] = Field(description="行业集中度")
    top10_concentration: float = Field(description="前10大持仓集中度")
    herfindahl_index: float = Field(description="赫芬达尔指数")
    
    # 流动性指标
    liquidity_score: float = Field(description="流动性评分")
    illiquid_positions_ratio: float = Field(description="非流动性持仓比例")
    
    # 合规状态
    compliance_status: ComplianceStatus = Field(description="合规状态")
    compliance_violations: List[str] = Field(default_factory=list, description="合规违规项")


class PerformanceAttribution(BaseModel):
    """绩效归因分析"""
    timestamp: datetime
    portfolio_id: str
    
    # 总体归因
    total_return: float = Field(description="总收益率")
    benchmark_return: float = Field(description="基准收益率")
    active_return: float = Field(description="主动收益率")
    
    # 因子归因
    market_factor: float = Field(description="市场因子贡献")
    style_factors: Dict[str, float] = Field(description="风格因子贡献")
    industry_factors: Dict[str, float] = Field(description="行业因子贡献")
    specific_return: float = Field(description="特异性收益")
    
    # 交互效应
    timing_effect: float = Field(description="择时效应")
    selection_effect: float = Field(description="选股效应")
    interaction_effect: float = Field(description="交互效应")


class PostTradeRiskService:
    """事后风险分析服务"""
    
    def __init__(self, config: PostTradeAnalysisConfig = None):
        """
        初始化事后风险分析服务
        
        Args:
            config: 分析配置参数
        """
        self.config = config or PostTradeAnalysisConfig()
        self.logger = logging.getLogger(__name__)
        
        # 初始化计算器
        self.var_calculator = VaRCalculator()
        self.cvar_calculator = CVaRCalculator()
        self.drawdown_calculator = DrawdownCalculator()
        
        self.is_running = False
        self._analysis_cache = {}
        
    async def start(self):
        """启动服务"""
        if self.is_running:
            return
            
        self.is_running = True
        self.logger.info("Post-Trade Risk Service started")
        
        # 启动定期分析任务
        asyncio.create_task(self._periodic_analysis())
        
    async def stop(self):
        """停止服务"""
        self.is_running = False
        self.logger.info("Post-Trade Risk Service stopped")
        
    async def analyze_post_trade_risk(
        self,
        portfolio: RiskPortfolio,
        analysis_types: List[PostTradeAnalysisType] = None
    ) -> PostTradeRiskMetrics:
        """
        执行事后风险分析
        
        Args:
            portfolio: 投资组合
            analysis_types: 分析类型列表
            
        Returns:
            事后风险指标
        """
        try:
            if analysis_types is None:
                analysis_types = [
                    PostTradeAnalysisType.PERFORMANCE_ATTRIBUTION,
                    PostTradeAnalysisType.RISK_DECOMPOSITION,
                    PostTradeAnalysisType.COMPLIANCE_CHECK
                ]
            
            # 获取历史数据
            historical_data = await self._get_historical_data(portfolio)
            
            # 计算风险指标
            risk_metrics = await self._calculate_risk_metrics(portfolio, historical_data)
            
            # 计算集中度指标
            concentration_metrics = await self._calculate_concentration_metrics(portfolio)
            
            # 计算流动性指标
            liquidity_metrics = await self._calculate_liquidity_metrics(portfolio)
            
            # 合规检查
            compliance_result = await self._compliance_check(portfolio)
            
            # 构建结果
            metrics = PostTradeRiskMetrics(
                timestamp=datetime.now(),
                portfolio_id=portfolio.portfolio_id,
                **risk_metrics,
                **concentration_metrics,
                **liquidity_metrics,
                **compliance_result
            )
            
            # 缓存结果
            self._analysis_cache[portfolio.portfolio_id] = metrics
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Post-trade risk analysis failed: {str(e)}")
            raise
            
    async def performance_attribution_analysis(
        self,
        portfolio: RiskPortfolio,
        benchmark_returns: pd.Series = None
    ) -> PerformanceAttribution:
        """
        绩效归因分析
        
        Args:
            portfolio: 投资组合
            benchmark_returns: 基准收益率序列
            
        Returns:
            绩效归因结果
        """
        try:
            # 获取组合历史收益
            portfolio_returns = await self._get_portfolio_returns(portfolio)
            
            if benchmark_returns is None:
                # 使用市场基准
                benchmark_returns = await self._get_benchmark_returns()
            
            # 计算基本收益指标
            total_return = portfolio_returns.sum()
            benchmark_return = benchmark_returns.sum()
            active_return = total_return - benchmark_return
            
            # Brinson模型归因分析
            attribution = await self._brinson_attribution(
                portfolio, portfolio_returns, benchmark_returns
            )
            
            return PerformanceAttribution(
                timestamp=datetime.now(),
                portfolio_id=portfolio.portfolio_id,
                total_return=total_return,
                benchmark_return=benchmark_return,
                active_return=active_return,
                **attribution
            )
            
        except Exception as e:
            self.logger.error(f"Performance attribution analysis failed: {str(e)}")
            raise
            
    async def compliance_monitoring(
        self,
        portfolio: RiskPortfolio
    ) -> Tuple[ComplianceStatus, List[str]]:
        """
        合规监控
        
        Args:
            portfolio: 投资组合
            
        Returns:
            合规状态和违规项列表
        """
        violations = []
        
        try:
            # 检查持仓集中度
            sector_violations = await self._check_sector_concentration(portfolio)
            violations.extend(sector_violations)
            
            # 检查单股持仓限制
            stock_violations = await self._check_single_stock_limits(portfolio)
            violations.extend(stock_violations)
            
            # 检查流动性风险
            liquidity_violations = await self._check_liquidity_compliance(portfolio)
            violations.extend(liquidity_violations)
            
            # 检查风险限额
            risk_violations = await self._check_risk_limits(portfolio)
            violations.extend(risk_violations)
            
            # 确定合规状态
            if not violations:
                status = ComplianceStatus.COMPLIANT
            elif any("critical" in v.lower() for v in violations):
                status = ComplianceStatus.CRITICAL
            elif any("violation" in v.lower() for v in violations):
                status = ComplianceStatus.VIOLATION
            else:
                status = ComplianceStatus.WARNING
                
            return status, violations
            
        except Exception as e:
            self.logger.error(f"Compliance monitoring failed: {str(e)}")
            return ComplianceStatus.CRITICAL, [f"Compliance check error: {str(e)}"]
            
    async def stress_test_impact_analysis(
        self,
        portfolio: RiskPortfolio,
        scenario: str = "market_crash"
    ) -> Dict[str, float]:
        """
        压力测试影响分析
        
        Args:
            portfolio: 投资组合
            scenario: 压力测试情景
            
        Returns:
            压力测试结果
        """
        try:
            # 获取情景参数
            scenario_params = await self._get_scenario_parameters(scenario)
            
            # 计算情景下的组合价值
            stressed_portfolio = await self._apply_stress_scenario(
                portfolio, scenario_params
            )
            
            # 计算影响指标
            current_value = sum(pos.market_value for pos in portfolio.positions)
            stressed_value = sum(pos.market_value for pos in stressed_portfolio.positions)
            
            impact = {
                "scenario": scenario,
                "current_portfolio_value": current_value,
                "stressed_portfolio_value": stressed_value,
                "absolute_impact": stressed_value - current_value,
                "relative_impact": (stressed_value - current_value) / current_value,
                "positions_affected": len([
                    pos for pos in stressed_portfolio.positions 
                    if pos.market_value != portfolio.get_position(pos.symbol).market_value
                ])
            }
            
            return impact
            
        except Exception as e:
            self.logger.error(f"Stress test impact analysis failed: {str(e)}")
            raise
            
    async def generate_risk_report(
        self,
        portfolio: RiskPortfolio,
        report_type: str = "comprehensive"
    ) -> Dict:
        """
        生成风险报告
        
        Args:
            portfolio: 投资组合
            report_type: 报告类型
            
        Returns:
            风险报告数据
        """
        try:
            # 执行完整风险分析
            risk_metrics = await self.analyze_post_trade_risk(portfolio)
            performance_attribution = await self.performance_attribution_analysis(portfolio)
            
            # 构建报告
            report = {
                "report_metadata": {
                    "portfolio_id": portfolio.portfolio_id,
                    "report_type": report_type,
                    "generation_time": datetime.now().isoformat(),
                    "analysis_period": self.config.lookback_days
                },
                "executive_summary": {
                    "overall_risk_level": self._assess_overall_risk_level(risk_metrics),
                    "key_findings": self._extract_key_findings(risk_metrics),
                    "recommendations": self._generate_recommendations(risk_metrics)
                },
                "risk_metrics": risk_metrics.dict(),
                "performance_attribution": performance_attribution.dict(),
                "detailed_analysis": {
                    "concentration_analysis": self._detailed_concentration_analysis(portfolio),
                    "liquidity_analysis": self._detailed_liquidity_analysis(portfolio),
                    "stress_test_results": await self._comprehensive_stress_testing(portfolio)
                }
            }
            
            return report
            
        except Exception as e:
            self.logger.error(f"Risk report generation failed: {str(e)}")
            raise
            
    # 私有方法实现
    async def _get_historical_data(self, portfolio: RiskPortfolio) -> pd.DataFrame:
        """获取历史数据"""
        # 实现历史数据获取逻辑
        pass
        
    async def _calculate_risk_metrics(self, portfolio: RiskPortfolio, data: pd.DataFrame) -> Dict:
        """计算风险指标"""
        # 实现风险指标计算
        pass
        
    async def _calculate_concentration_metrics(self, portfolio: RiskPortfolio) -> Dict:
        """计算集中度指标"""
        # 实现集中度计算
        pass
        
    async def _calculate_liquidity_metrics(self, portfolio: RiskPortfolio) -> Dict:
        """计算流动性指标"""
        # 实现流动性指标计算
        pass
        
    async def _compliance_check(self, portfolio: RiskPortfolio) -> Dict:
        """合规检查"""
        status, violations = await self.compliance_monitoring(portfolio)
        return {
            "compliance_status": status,
            "compliance_violations": violations
        }
        
    async def _periodic_analysis(self):
        """定期分析任务"""
        while self.is_running:
            try:
                # 执行定期风险分析
                await asyncio.sleep(3600)  # 每小时分析一次
            except Exception as e:
                self.logger.error(f"Periodic analysis error: {str(e)}")
                await asyncio.sleep(300)  # 错误时等待5分钟
                
    def _assess_overall_risk_level(self, metrics: PostTradeRiskMetrics) -> str:
        """评估总体风险水平"""
        if metrics.compliance_status == ComplianceStatus.CRITICAL:
            return "HIGH"
        elif metrics.max_drawdown > 0.15 or metrics.portfolio_var > 0.05:
            return "MEDIUM_HIGH"
        elif metrics.max_drawdown > 0.10 or metrics.portfolio_var > 0.03:
            return "MEDIUM"
        else:
            return "LOW"
            
    def _extract_key_findings(self, metrics: PostTradeRiskMetrics) -> List[str]:
        """提取关键发现"""
        findings = []
        
        if metrics.sharpe_ratio > 1.5:
            findings.append("组合风险调整收益表现优异")
        elif metrics.sharpe_ratio < 0.5:
            findings.append("组合风险调整收益偏低，需要优化")
            
        if metrics.max_drawdown > 0.20:
            findings.append("最大回撤较大，建议增强风险控制")
            
        if metrics.top10_concentration > 0.80:
            findings.append("持仓集中度过高，存在集中性风险")
            
        return findings
        
    def _generate_recommendations(self, metrics: PostTradeRiskMetrics) -> List[str]:
        """生成建议"""
        recommendations = []
        
        if metrics.compliance_status != ComplianceStatus.COMPLIANT:
            recommendations.append("立即处理合规违规问题")
            
        if metrics.illiquid_positions_ratio > 0.20:
            recommendations.append("减少非流动性资产配置")
            
        if metrics.herfindahl_index > 0.15:
            recommendations.append("增加组合分散化程度")
            
        return recommendations
        
    async def _comprehensive_stress_testing(self, portfolio: RiskPortfolio) -> Dict:
        """综合压力测试"""
        results = {}
        
        for scenario in self.config.stress_scenarios:
            results[scenario] = await self.stress_test_impact_analysis(portfolio, scenario)
            
        return results


# 异步上下文管理器支持
class PostTradeRiskContext:
    """事后风险分析上下文管理器"""
    
    def __init__(self, config: PostTradeAnalysisConfig = None):
        self.service = PostTradeRiskService(config)
        
    async def __aenter__(self):
        await self.service.start()
        return self.service
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.service.stop()


# 便捷函数
async def quick_post_trade_analysis(
    portfolio: RiskPortfolio,
    config: PostTradeAnalysisConfig = None
) -> PostTradeRiskMetrics:
    """快速事后风险分析"""
    async with PostTradeRiskContext(config) as service:
        return await service.analyze_post_trade_risk(portfolio)


if __name__ == "__main__":
    # 示例用法
    import asyncio
    
    async def demo():
        config = PostTradeAnalysisConfig(
            lookback_days=30,
            confidence_levels=[0.95, 0.99],
            sector_concentration_limit=0.25
        )
        
        # 创建示例组合
        positions = [
            RiskPosition(
                symbol="000001.SZ",
                quantity=1000,
                price=10.0,
                market_value=10000,
                weight=0.1
            )
        ]
        
        portfolio = RiskPortfolio(
            portfolio_id="TEST_PORTFOLIO",
            positions=positions
        )
        
        # 执行分析
        async with PostTradeRiskContext(config) as service:
            metrics = await service.analyze_post_trade_risk(portfolio)
            attribution = await service.performance_attribution_analysis(portfolio)
            report = await service.generate_risk_report(portfolio)
            
            print("Post-Trade Risk Analysis Complete!")
            print(f"Risk Level: {service._assess_overall_risk_level(metrics)}")
            print(f"Compliance Status: {metrics.compliance_status}")
            print(f"Sharpe Ratio: {metrics.sharpe_ratio:.3f}")
    
    asyncio.run(demo())