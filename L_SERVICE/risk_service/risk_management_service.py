"""
风险管理服务统一接口

Author: lianghuakaifa_v2 开发团队
Created: 2025-08-31
Version: v1.0

功能说明:
- 整合VaR/CVaR风险测量引擎
- 整合风险归因分析引擎
- 提供统一的风险管理API接口
- 实时风险监控和预警
- 压力测试管理
- 风险报告生成

架构特点:
- 基于异步架构，支持高并发风险计算
- 多级缓存机制，提升计算性能
- 模块化设计，支持灵活扩展
- 与Phase 4-5 QMT实盘交易系统深度集成

依赖:
- var_cvar_risk_engine: VaR/CVaR风险测量
- risk_attribution_engine: 风险归因分析
- 四层存储架构: 风险数据持久化
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
import json

# 项目内部依赖
from shared.models.base import DataResponse, ErrorResponse
from shared.models.risk_models import (
    VaRRequest, VaRResult, StressTestRequest, StressTestResult,
    RiskMetrics, RiskAlert, RiskMonitoringResult, RiskReport,
    RiskLevel
)
from shared.utils.async_cache import cached
from shared.utils.performance import performance_monitor

# 风险引擎导入
from L_SERVICE.risk_service.var_cvar_risk_engine import var_cvar_engine
from L_SERVICE.risk_service.risk_attribution_engine import risk_attribution_engine

# 数据服务导入
from L_SERVICE.risk_service.market_data_service.market_data_manager import market_data_manager
from L_SERVICE.risk_service.portfolio_service.portfolio_manager import portfolio_manager


@dataclass 
class RiskServiceConfig:
    """风险服务配置"""
    # VaR计算配置
    default_confidence_levels: List[float] = None
    default_holding_periods: List[int] = None
    default_lookback_period: int = 252
    
    # 风险限额配置
    portfolio_var_limit_95: float = 0.02  # 组合95% VaR限额
    portfolio_var_limit_99: float = 0.04  # 组合99% VaR限额
    single_asset_var_limit: float = 0.005  # 单资产VaR限额
    sector_concentration_limit: float = 0.3  # 行业集中度限额
    
    # 监控配置
    monitoring_frequency: int = 300  # 监控频率(秒)
    alert_cooldown_period: int = 3600  # 预警冷却期(秒)
    
    # 缓存配置
    cache_ttl_seconds: int = 600  # 缓存有效期
    
    def __post_init__(self):
        if self.default_confidence_levels is None:
            self.default_confidence_levels = [0.95, 0.99, 0.995]
        if self.default_holding_periods is None:
            self.default_holding_periods = [1, 5, 10]


class RiskManagementService:
    """风险管理服务主类"""
    
    def __init__(self, config: RiskServiceConfig = None):
        self.logger = logging.getLogger(__name__)
        self.config = config or RiskServiceConfig()
        
        # 风险引擎
        self.var_engine = var_cvar_engine
        self.attribution_engine = risk_attribution_engine
        
        # 外部服务
        self.market_data_manager = market_data_manager
        self.portfolio_manager = portfolio_manager
        
        # 性能监控
        self.performance_monitor = performance_monitor
        
        # 风险监控状态
        self._monitoring_active = False
        self._last_alerts: Dict[str, datetime] = {}
        
        # 风险计算结果缓存
        self._risk_cache: Dict[str, Any] = {}
        
        self.logger.info("风险管理服务初始化完成")
    
    # ================ VaR/CVaR风险计算接口 ================
    
    @performance_monitor.monitor_execution
    async def calculate_portfolio_var(
        self, 
        portfolio_id: str,
        request: VaRRequest = None
    ) -> DataResponse:
        """
        计算组合VaR
        
        Args:
            portfolio_id: 组合ID
            request: VaR计算请求参数
        """
        try:
            self.logger.info(f"开始计算组合VaR - 组合ID: {portfolio_id}")
            
            # 默认参数
            if request is None:
                request = VaRRequest(
                    symbol=portfolio_id,
                    confidence_level=0.95,
                    holding_period=1
                )
            
            # 获取组合收益率数据
            returns_response = await self._get_portfolio_returns(
                portfolio_id, request.lookback_period
            )
            
            if not returns_response.success:
                return returns_response
            
            returns_data = returns_response.data
            
            # 根据方法计算VaR
            if request.method.value == "历史模拟法":
                var_result = await self.var_engine.calculate_historical_var(
                    returns_data, request.confidence_level, request.holding_period
                )
            elif request.method.value == "蒙特卡洛模拟":
                var_result = await self.var_engine.calculate_monte_carlo_var(
                    returns_data, request.confidence_level, request.holding_period,
                    request.monte_carlo_simulations
                )
            elif request.method.value == "参数化方法":
                var_result = await self.var_engine.calculate_parametric_var(
                    returns_data, request.confidence_level, request.holding_period,
                    request.distribution
                )
            else:
                return ErrorResponse(error=f"不支持的VaR计算方法: {request.method}")
            
            if var_result.success:
                # 缓存结果
                cache_key = f"var_{portfolio_id}_{request.confidence_level}_{request.holding_period}"
                self._risk_cache[cache_key] = {
                    "result": var_result.data,
                    "timestamp": datetime.now()
                }
                
                self.logger.info(f"组合VaR计算完成 - VaR: {var_result.data.var_value:.4f}")
            
            return var_result
            
        except Exception as e:
            self.logger.error(f"组合VaR计算失败: {str(e)}")
            return ErrorResponse(error=f"组合VaR计算失败: {str(e)}")
    
    @performance_monitor.monitor_execution
    async def batch_calculate_var(
        self, 
        portfolio_ids: List[str],
        confidence_levels: List[float] = None
    ) -> DataResponse:
        """
        批量计算多个组合的VaR
        
        Args:
            portfolio_ids: 组合ID列表
            confidence_levels: 置信水平列表
        """
        try:
            self.logger.info(f"开始批量VaR计算 - 组合数量: {len(portfolio_ids)}")
            
            confidence_levels = confidence_levels or self.config.default_confidence_levels
            
            # 构建批量任务
            tasks = []
            for portfolio_id in portfolio_ids:
                for confidence_level in confidence_levels:
                    request = VaRRequest(
                        symbol=portfolio_id,
                        confidence_level=confidence_level
                    )
                    task = self.calculate_portfolio_var(portfolio_id, request)
                    tasks.append((portfolio_id, confidence_level, task))
            
            # 并行执行
            results = []
            batch_results = await asyncio.gather(
                *[task for _, _, task in tasks], 
                return_exceptions=True
            )
            
            # 整理结果
            batch_summary = {}
            for i, (portfolio_id, confidence_level, _) in enumerate(tasks):
                result = batch_results[i]
                
                if portfolio_id not in batch_summary:
                    batch_summary[portfolio_id] = {}
                
                if isinstance(result, DataResponse) and result.success:
                    batch_summary[portfolio_id][f"VaR_{confidence_level}"] = result.data.var_value
                    batch_summary[portfolio_id][f"CVaR_{confidence_level}"] = result.data.cvar_value
                else:
                    batch_summary[portfolio_id][f"VaR_{confidence_level}"] = None
                    batch_summary[portfolio_id][f"error_{confidence_level}"] = str(result)
            
            result_data = {
                "calculation_date": datetime.now().isoformat(),
                "portfolio_count": len(portfolio_ids),
                "confidence_levels": confidence_levels,
                "results": batch_summary,
                "success_rate": sum(
                    1 for portfolio_data in batch_summary.values()
                    for key, value in portfolio_data.items()
                    if key.startswith("VaR_") and value is not None
                ) / (len(portfolio_ids) * len(confidence_levels))
            }
            
            self.logger.info(f"批量VaR计算完成 - 成功率: {result_data['success_rate']:.2%}")
            return DataResponse(data=result_data)
            
        except Exception as e:
            self.logger.error(f"批量VaR计算失败: {str(e)}")
            return ErrorResponse(error=f"批量VaR计算失败: {str(e)}")
    
    # ================ 压力测试接口 ================
    
    @performance_monitor.monitor_execution
    async def run_stress_test(
        self, 
        request: StressTestRequest
    ) -> DataResponse:
        """
        执行压力测试
        
        Args:
            request: 压力测试请求
        """
        try:
            self.logger.info(f"开始压力测试 - 组合数量: {len(request.portfolio_symbols)}")
            
            stress_results = []
            
            for portfolio_id in request.portfolio_symbols:
                # 获取组合数据
                portfolio_data_response = await self._get_portfolio_returns(portfolio_id, 252)
                if not portfolio_data_response.success:
                    continue
                
                portfolio_data = portfolio_data_response.data
                
                # 对每个场景运行压力测试
                for scenario_name in request.scenario_names:
                    scenario_result = await self.var_engine.stress_test(
                        portfolio_data, scenario_name, request.confidence_levels
                    )
                    
                    if scenario_result.success:
                        # 添加组合标识
                        scenario_data = scenario_result.data
                        scenario_data.portfolio_id = portfolio_id
                        stress_results.append(scenario_data)
            
            # 汇总压力测试结果
            stress_summary = {
                "test_date": datetime.now().isoformat(),
                "portfolios_tested": len(request.portfolio_symbols),
                "scenarios_tested": len(request.scenario_names), 
                "confidence_levels": request.confidence_levels,
                "individual_results": stress_results,
                "aggregate_analysis": await self._analyze_stress_results(stress_results)
            }
            
            self.logger.info(f"压力测试完成 - 测试场景: {len(request.scenario_names)}个")
            return DataResponse(data=stress_summary)
            
        except Exception as e:
            self.logger.error(f"压力测试失败: {str(e)}")
            return ErrorResponse(error=f"压力测试失败: {str(e)}")
    
    async def _analyze_stress_results(self, results: List[StressTestResult]) -> Dict[str, Any]:
        """分析压力测试结果"""
        
        if not results:
            return {"error": "没有有效的压力测试结果"}
        
        # 按场景聚合结果
        scenario_analysis = {}
        
        for result in results:
            scenario = result.scenario_name
            if scenario not in scenario_analysis:
                scenario_analysis[scenario] = {
                    "portfolio_count": 0,
                    "avg_stress_impact": {},
                    "max_stress_impact": {},
                    "portfolios_at_risk": 0
                }
            
            scenario_data = scenario_analysis[scenario]
            scenario_data["portfolio_count"] += 1
            
            # 分析压力冲击影响
            for impact_key, impact_value in result.stress_impact.items():
                if impact_key not in scenario_data["avg_stress_impact"]:
                    scenario_data["avg_stress_impact"][impact_key] = []
                    scenario_data["max_stress_impact"][impact_key] = impact_value
                
                scenario_data["avg_stress_impact"][impact_key].append(impact_value)
                scenario_data["max_stress_impact"][impact_key] = max(
                    scenario_data["max_stress_impact"][impact_key], 
                    abs(impact_value)
                )
                
                # 判断是否为高风险
                if abs(impact_value) > 0.05:  # 5%阈值
                    scenario_data["portfolios_at_risk"] += 1
        
        # 计算平均值
        for scenario, data in scenario_analysis.items():
            for impact_key, impact_list in data["avg_stress_impact"].items():
                data["avg_stress_impact"][impact_key] = np.mean(impact_list)
        
        return scenario_analysis
    
    # ================ 风险归因接口 ================
    
    @performance_monitor.monitor_execution
    async def analyze_risk_attribution(
        self, 
        portfolio_id: str,
        attribution_type: str = "comprehensive"
    ) -> DataResponse:
        """
        风险归因分析
        
        Args:
            portfolio_id: 组合ID
            attribution_type: 归因类型 (factor/sector/pca/comprehensive)
        """
        try:
            self.logger.info(f"开始风险归因分析 - 组合: {portfolio_id}, 类型: {attribution_type}")
            
            # 获取归因分析所需数据
            portfolio_data = await self._prepare_attribution_data(portfolio_id)
            if not portfolio_data:
                return ErrorResponse(error="无法获取风险归因所需数据")
            
            # 根据类型执行归因分析
            if attribution_type == "factor":
                result = await self.attribution_engine.factor_risk_attribution(
                    portfolio_data["portfolio_returns"],
                    portfolio_data["benchmark_returns"], 
                    portfolio_data["factor_returns"]
                )
            elif attribution_type == "sector":
                result = await self.attribution_engine.industry_sector_attribution(
                    portfolio_data["portfolio_returns"],
                    portfolio_data["sector_returns"],
                    portfolio_data["portfolio_sector_weights"],
                    portfolio_data["benchmark_sector_weights"]
                )
            elif attribution_type == "pca":
                result = await self.attribution_engine.pca_risk_attribution(
                    portfolio_data["returns_matrix"]
                )
            elif attribution_type == "comprehensive":
                result = await self.attribution_engine.comprehensive_risk_attribution(
                    portfolio_data
                )
            else:
                return ErrorResponse(error=f"不支持的归因分析类型: {attribution_type}")
            
            if result.success:
                self.logger.info(f"风险归因分析完成 - 类型: {attribution_type}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"风险归因分析失败: {str(e)}")
            return ErrorResponse(error=f"风险归因分析失败: {str(e)}")
    
    # ================ 实时风险监控接口 ================
    
    async def start_risk_monitoring(self) -> DataResponse:
        """启动实时风险监控"""
        try:
            self.logger.info("启动实时风险监控")
            
            if self._monitoring_active:
                return ErrorResponse(error="风险监控已在运行中")
            
            self._monitoring_active = True
            
            # 启动监控任务
            asyncio.create_task(self._risk_monitoring_loop())
            
            return DataResponse(data={"message": "风险监控已启动", "start_time": datetime.now().isoformat()})
            
        except Exception as e:
            self.logger.error(f"启动风险监控失败: {str(e)}")
            return ErrorResponse(error=f"启动风险监控失败: {str(e)}")
    
    async def stop_risk_monitoring(self) -> DataResponse:
        """停止实时风险监控"""
        try:
            self.logger.info("停止实时风险监控")
            self._monitoring_active = False
            return DataResponse(data={"message": "风险监控已停止", "stop_time": datetime.now().isoformat()})
            
        except Exception as e:
            self.logger.error(f"停止风险监控失败: {str(e)}")
            return ErrorResponse(error=f"停止风险监控失败: {str(e)}")
    
    async def _risk_monitoring_loop(self):
        """风险监控循环"""
        while self._monitoring_active:
            try:
                # 获取所有活跃组合
                active_portfolios = await self._get_active_portfolios()
                
                # 检查每个组合的风险状况
                for portfolio_id in active_portfolios:
                    await self._check_portfolio_risks(portfolio_id)
                
                # 等待下次监控
                await asyncio.sleep(self.config.monitoring_frequency)
                
            except Exception as e:
                self.logger.error(f"风险监控循环错误: {str(e)}")
                await asyncio.sleep(60)  # 错误时等待1分钟再继续
    
    async def _check_portfolio_risks(self, portfolio_id: str):
        """检查单个组合的风险状况"""
        try:
            # 计算当前VaR
            current_var_95 = await self.calculate_portfolio_var(
                portfolio_id, VaRRequest(symbol=portfolio_id, confidence_level=0.95)
            )
            
            current_var_99 = await self.calculate_portfolio_var(
                portfolio_id, VaRRequest(symbol=portfolio_id, confidence_level=0.99)
            )
            
            alerts = []
            
            # 检查VaR限额
            if current_var_95.success:
                var_95_value = abs(current_var_95.data.var_value)
                if var_95_value > self.config.portfolio_var_limit_95:
                    alert = RiskAlert(
                        alert_id=f"VaR95_{portfolio_id}_{datetime.now().timestamp()}",
                        alert_type="VaR超限",
                        risk_level=RiskLevel.HIGH,
                        asset_symbol=portfolio_id,
                        current_value=var_95_value,
                        limit_value=self.config.portfolio_var_limit_95,
                        breach_ratio=(var_95_value - self.config.portfolio_var_limit_95) / self.config.portfolio_var_limit_95,
                        alert_message=f"组合{portfolio_id} 95% VaR超限: {var_95_value:.4f} > {self.config.portfolio_var_limit_95:.4f}",
                        alert_time=datetime.now()
                    )
                    alerts.append(alert)
            
            if current_var_99.success:
                var_99_value = abs(current_var_99.data.var_value)
                if var_99_value > self.config.portfolio_var_limit_99:
                    alert = RiskAlert(
                        alert_id=f"VaR99_{portfolio_id}_{datetime.now().timestamp()}",
                        alert_type="VaR超限",
                        risk_level=RiskLevel.EXTREME,
                        asset_symbol=portfolio_id,
                        current_value=var_99_value,
                        limit_value=self.config.portfolio_var_limit_99,
                        breach_ratio=(var_99_value - self.config.portfolio_var_limit_99) / self.config.portfolio_var_limit_99,
                        alert_message=f"组合{portfolio_id} 99% VaR超限: {var_99_value:.4f} > {self.config.portfolio_var_limit_99:.4f}",
                        alert_time=datetime.now()
                    )
                    alerts.append(alert)
            
            # 发送预警
            for alert in alerts:
                await self._send_risk_alert(alert)
                
        except Exception as e:
            self.logger.error(f"检查组合{portfolio_id}风险状况失败: {str(e)}")
    
    async def _send_risk_alert(self, alert: RiskAlert):
        """发送风险预警"""
        try:
            # 检查冷却期
            alert_key = f"{alert.alert_type}_{alert.asset_symbol}"
            if alert_key in self._last_alerts:
                last_alert_time = self._last_alerts[alert_key]
                if (datetime.now() - last_alert_time).total_seconds() < self.config.alert_cooldown_period:
                    return  # 在冷却期内，跳过预警
            
            # 记录预警时间
            self._last_alerts[alert_key] = datetime.now()
            
            # 发送预警 (这里简化为日志记录)
            self.logger.warning(f"风险预警 - {alert.alert_message}")
            
            # TODO: 集成邮件、短信、微信等通知渠道
            # await self._send_email_alert(alert)
            # await self._send_sms_alert(alert)
            
        except Exception as e:
            self.logger.error(f"发送风险预警失败: {str(e)}")
    
    # ================ 辅助方法 ================
    
    async def _get_portfolio_returns(self, portfolio_id: str, lookback_days: int) -> DataResponse:
        """获取组合收益率数据"""
        try:
            # 这里应该调用组合管理服务获取真实数据
            # 临时生成模拟数据
            import numpy as np
            import pandas as pd
            
            dates = pd.date_range(end=datetime.now(), periods=lookback_days, freq='D')
            returns = pd.DataFrame({
                'returns': np.random.normal(0.0005, 0.015, lookback_days)
            }, index=dates)
            
            return DataResponse(data=returns)
            
        except Exception as e:
            return ErrorResponse(error=f"获取组合收益率失败: {str(e)}")
    
    async def _prepare_attribution_data(self, portfolio_id: str) -> Optional[Dict[str, Any]]:
        """准备风险归因分析所需数据"""
        try:
            # 这里应该整合各种数据源
            # 临时生成模拟数据
            import numpy as np
            import pandas as pd
            
            dates = pd.date_range(end=datetime.now(), periods=252, freq='D')
            
            data = {
                "portfolio_returns": pd.Series(np.random.normal(0.0008, 0.018, 252), index=dates),
                "benchmark_returns": pd.Series(np.random.normal(0.0006, 0.015, 252), index=dates),
                "factor_returns": pd.DataFrame({
                    'Market': np.random.normal(0.0005, 0.015, 252),
                    'SMB': np.random.normal(0.0002, 0.008, 252),
                    'HML': np.random.normal(0.0001, 0.006, 252)
                }, index=dates),
                "returns_matrix": pd.DataFrame({
                    'Asset1': np.random.normal(0.0008, 0.02, 252),
                    'Asset2': np.random.normal(0.0006, 0.018, 252),
                    'Asset3': np.random.normal(0.0004, 0.015, 252)
                }, index=dates)
            }
            
            return data
            
        except Exception as e:
            self.logger.error(f"准备风险归因数据失败: {str(e)}")
            return None
    
    async def _get_active_portfolios(self) -> List[str]:
        """获取活跃组合列表"""
        # 这里应该调用组合管理服务
        # 临时返回模拟数据
        return ["portfolio_001", "portfolio_002", "portfolio_003"]
    
    @cached(ttl=3600)
    async def get_risk_report(self, portfolio_id: str, report_date: datetime = None) -> DataResponse:
        """
        生成综合风险报告
        
        Args:
            portfolio_id: 组合ID
            report_date: 报告日期
        """
        try:
            self.logger.info(f"生成风险报告 - 组合: {portfolio_id}")
            
            report_date = report_date or datetime.now()
            
            # 计算多个置信水平的VaR
            var_results = {}
            for confidence_level in self.config.default_confidence_levels:
                var_result = await self.calculate_portfolio_var(
                    portfolio_id, 
                    VaRRequest(symbol=portfolio_id, confidence_level=confidence_level)
                )
                if var_result.success:
                    var_results[f"VaR_{confidence_level}"] = var_result.data
            
            # 执行风险归因分析
            attribution_result = await self.analyze_risk_attribution(
                portfolio_id, "comprehensive"
            )
            
            # 执行压力测试
            stress_request = StressTestRequest(
                portfolio_symbols=[portfolio_id],
                scenario_names=["2008金融危机", "2020疫情冲击"],
                confidence_levels=[0.95, 0.99]
            )
            stress_result = await self.run_stress_test(stress_request)
            
            # 构建风险报告
            risk_report = {
                "report_id": f"risk_report_{portfolio_id}_{report_date.strftime('%Y%m%d')}",
                "report_date": report_date.isoformat(),
                "portfolio_name": portfolio_id,
                "var_analysis": var_results,
                "risk_attribution": attribution_result.data if attribution_result.success else None,
                "stress_test_results": stress_result.data if stress_result.success else None,
                "executive_summary": await self._generate_executive_summary(
                    var_results, attribution_result, stress_result
                )
            }
            
            self.logger.info(f"风险报告生成完成 - 组合: {portfolio_id}")
            return DataResponse(data=risk_report)
            
        except Exception as e:
            self.logger.error(f"生成风险报告失败: {str(e)}")
            return ErrorResponse(error=f"生成风险报告失败: {str(e)}")
    
    async def _generate_executive_summary(
        self, 
        var_results: Dict[str, Any],
        attribution_result: DataResponse,
        stress_result: DataResponse
    ) -> str:
        """生成执行摘要"""
        
        summary_points = []
        
        # VaR摘要
        if var_results:
            var_95 = var_results.get("VaR_0.95")
            if var_95:
                summary_points.append(
                    f"在95%置信水平下，组合日VaR为{abs(var_95.var_value):.2%}，"
                    f"CVaR为{abs(var_95.cvar_value):.2%}"
                )
        
        # 归因摘要
        if attribution_result.success and "comprehensive_summary" in attribution_result.data:
            summary = attribution_result.data["comprehensive_summary"]
            if "key_findings" in summary:
                summary_points.extend(summary["key_findings"][:2])
        
        # 压力测试摘要
        if stress_result.success and "aggregate_analysis" in stress_result.data:
            stress_analysis = stress_result.data["aggregate_analysis"]
            if stress_analysis:
                worst_scenario = max(
                    stress_analysis.items(),
                    key=lambda x: max(x[1].get("max_stress_impact", {}).values(), default=0)
                )
                summary_points.append(
                    f"在{worst_scenario[0]}压力情景下，组合面临最大风险冲击"
                )
        
        return "; ".join(summary_points) if summary_points else "风险报告生成完成，详细分析请查看各模块结果。"


# 全局服务实例
risk_management_service = RiskManagementService()


async def main():
    """测试风险管理服务"""
    
    print("=== 风险管理服务测试 ===")
    
    # 测试组合VaR计算
    print("\n1. 组合VaR计算测试")
    var_request = VaRRequest(
        symbol="test_portfolio",
        confidence_level=0.95,
        holding_period=1
    )
    var_result = await risk_management_service.calculate_portfolio_var("test_portfolio", var_request)
    if var_result.success:
        print(f"VaR计算成功 - VaR: {var_result.data.var_value:.4f}, CVaR: {var_result.data.cvar_value:.4f}")
    
    # 测试批量VaR计算
    print("\n2. 批量VaR计算测试")
    batch_result = await risk_management_service.batch_calculate_var(
        ["portfolio_001", "portfolio_002"], 
        [0.95, 0.99]
    )
    if batch_result.success:
        print(f"批量计算成功 - 成功率: {batch_result.data['success_rate']:.2%}")
    
    # 测试风险归因
    print("\n3. 风险归因分析测试")
    attribution_result = await risk_management_service.analyze_risk_attribution(
        "test_portfolio", "factor"
    )
    if attribution_result.success:
        print("风险归因分析成功")
    
    # 测试压力测试
    print("\n4. 压力测试")
    stress_request = StressTestRequest(
        portfolio_symbols=["test_portfolio"],
        scenario_names=["2008金融危机"],
        confidence_levels=[0.95]
    )
    stress_result = await risk_management_service.run_stress_test(stress_request)
    if stress_result.success:
        print(f"压力测试成功 - 测试场景: {stress_result.data['scenarios_tested']}个")
    
    # 测试风险报告
    print("\n5. 风险报告生成测试")
    report_result = await risk_management_service.get_risk_report("test_portfolio")
    if report_result.success:
        print(f"风险报告生成成功 - 报告ID: {report_result.data['report_id']}")


if __name__ == "__main__":
    asyncio.run(main())