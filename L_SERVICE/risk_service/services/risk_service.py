"""
风险管理核心服务
实现三层风险控制体系：事前风控、实时监控、事后分析
"""

import asyncio
import uuid
from typing import List, Dict, Optional, Any, AsyncIterator
from datetime import datetime, date, timedelta
from decimal import Decimal
from contextlib import asynccontextmanager

try:
    from ...base.services.base_service import BaseService
except ImportError:
    import sys
    import os
    sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'base', 'services'))
    from base_service import BaseService
from L_SERVICE.risk_service.interfaces.risk_interface import IRiskService, RiskCheckResult, RiskLevel, CheckStatus
from L_SERVICE.risk_service.interfaces.alert_interface import IAlertService, Alert, AlertLevel
from L_SERVICE.risk_service.models.risk_models import (
    RiskCheck, RiskLimit, RiskMetrics, RiskAlert, PortfolioRisk
)
from L_SERVICE.risk_service.models.limit_models import (
    PositionLimit, CapitalLimit, ConcentrationLimit, LimitViolation
)


class RiskService(BaseService, IRiskService):
    """
    风险管理核心服务
    
    负责整合三层风险控制体系：
    1. 事前风控：订单前置检查、限额验证
    2. 实时风控：持续监控、动态告警  
    3. 事后风控：风险分析、报告生成
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        
        # 核心组件
        self.pre_trade_service = None      # 事前风控服务
        self.realtime_service = None       # 实时风控服务  
        self.post_trade_service = None     # 事后分析服务
        self.var_calculator = None         # VaR计算器
        self.limit_manager = None          # 限额管理器
        self.alert_manager = None          # 告警管理器
        
        # 新增组件
        self.risk_metrics_engine = None    # 风险指标计算引擎
        self.intelligent_alert_system = None  # 智能预警系统
        
        # 缓存管理
        self.risk_cache = {}               # 风险指标缓存
        self.limit_cache = {}              # 限额缓存
        self.monitoring_tasks = {}         # 监控任务
        
        # 配置参数
        self.default_confidence = config.get('default_confidence', 0.95)
        self.cache_ttl = config.get('cache_ttl', 300)  # 5分钟缓存
        self.monitoring_interval = config.get('monitoring_interval', 10)  # 10秒监控间隔
    
    async def initialize(self) -> None:
        """初始化风险服务"""
        try:
            # 初始化子服务
            from L_SERVICE.risk_service.services.pre_trade_risk import PreTradeRiskService
            from L_SERVICE.risk_service.services.realtime_risk import RealtimeRiskService
            from L_SERVICE.risk_service.services.post_trade_risk import PostTradeRiskService
            from L_SERVICE.risk_service.services.var_calculator import VarCalculatorService
            from L_SERVICE.risk_service.services.limit_manager import LimitManagerService
            from L_SERVICE.risk_service.services.alert_manager import AlertManagerService
            from L_SERVICE.risk_service.services.risk_metrics_engine import RiskMetricsEngine
            from L_SERVICE.risk_service.services.intelligent_alert_system import IntelligentAlertSystem
            
            self.pre_trade_service = PreTradeRiskService(self.config)
            self.realtime_service = RealtimeRiskService(self.config)
            self.post_trade_service = PostTradeRiskService(self.config)
            self.var_calculator = VarCalculatorService(self.config)
            self.limit_manager = LimitManagerService(self.config)
            self.alert_manager = AlertManagerService(self.config)
            self.risk_metrics_engine = RiskMetricsEngine()
            self.intelligent_alert_system = IntelligentAlertSystem()
            
            # 初始化所有子服务
            await asyncio.gather(
                self.pre_trade_service.initialize(),
                self.realtime_service.initialize(),
                self.post_trade_service.initialize(),
                self.var_calculator.initialize(),
                self.limit_manager.initialize(),
                self.alert_manager.initialize(),
            )
            
            # 加载风险限额
            await self._load_risk_limits()
            
            # 启动后台监控任务
            asyncio.create_task(self._start_background_monitoring())
            
            self.logger.info("风险管理服务初始化完成")
            
        except Exception as e:
            self.logger.error(f"风险服务初始化失败: {e}")
            raise
    
    async def pre_trade_check(self, order_data: Dict[str, Any]) -> List[RiskCheckResult]:
        """
        事前风险检查
        
        对订单进行全面的风险检查，包括：
        - 持仓限额检查
        - 资金限额检查
        - 集中度检查
        - 流动性检查
        - 风险预算检查
        """
        try:
            check_id = str(uuid.uuid4())
            self.logger.info(f"开始事前风险检查: {check_id}, 订单: {order_data.get('symbol', 'N/A')}")
            
            # 委托给事前风控服务
            check_results = await self.pre_trade_service.comprehensive_check(
                order_data, check_id
            )
            
            # 检查结果统计
            failed_checks = [r for r in check_results if r.status == CheckStatus.FAILED]
            warning_checks = [r for r in check_results if r.status == CheckStatus.WARNING]
            
            # 记录检查日志
            await self._log_risk_check(check_id, order_data, check_results)
            
            # 如果有失败检查，创建告警
            if failed_checks:
                await self._create_pre_trade_alerts(order_data, failed_checks)
            
            self.logger.info(
                f"事前风险检查完成: {check_id}, "
                f"总检查项: {len(check_results)}, "
                f"失败: {len(failed_checks)}, "
                f"警告: {len(warning_checks)}"
            )
            
            return check_results
            
        except Exception as e:
            self.logger.error(f"事前风险检查异常: {e}")
            # 返回阻塞结果以确保安全
            return [RiskCheckResult(
                check_type="emergency_block",
                status=CheckStatus.FAILED,
                risk_level=RiskLevel.CRITICAL,
                message=f"风险检查系统异常，阻塞交易: {str(e)}",
                details={"error": str(e), "order_data": order_data}
            )]
    
    async def real_time_monitor(self, portfolio_id: str) -> AsyncIterator[RiskCheckResult]:
        """
        实时风险监控
        
        持续监控组合的风险状态，产生实时风险检查结果流
        """
        try:
            self.logger.info(f"启动实时风险监控: {portfolio_id}")
            
            # 委托给实时风控服务
            async for risk_result in self.realtime_service.start_monitoring(portfolio_id):
                # 检查是否需要告警
                if risk_result.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
                    await self._handle_high_risk_event(portfolio_id, risk_result)
                
                yield risk_result
                
        except Exception as e:
            self.logger.error(f"实时风险监控异常: {e}")
            # 产生异常告警
            yield RiskCheckResult(
                check_type="monitoring_error",
                status=CheckStatus.FAILED,
                risk_level=RiskLevel.CRITICAL,
                message=f"实时监控系统异常: {str(e)}",
                details={"error": str(e), "portfolio_id": portfolio_id}
            )
    
    async def calculate_var(self, portfolio_id: str, confidence: float = 0.95, 
                          horizon: int = 1) -> Dict[str, float]:
        """计算组合VaR"""
        try:
            # 检查缓存
            cache_key = f"var_{portfolio_id}_{confidence}_{horizon}"
            cached_result = await self._get_cached_result(cache_key)
            if cached_result:
                return cached_result
            
            # 委托给VaR计算器
            var_result = await self.var_calculator.calculate_portfolio_var(
                portfolio_id, confidence, horizon
            )
            
            # 缓存结果
            await self._cache_result(cache_key, var_result, ttl=self.cache_ttl)
            
            return var_result
            
        except Exception as e:
            self.logger.error(f"VaR计算失败: {e}")
            raise
    
    async def calculate_cvar(self, portfolio_id: str, confidence: float = 0.95,
                           horizon: int = 1) -> Dict[str, float]:
        """计算组合CVaR"""
        try:
            # 委托给VaR计算器的CVaR方法
            cvar_result = await self.var_calculator.calculate_portfolio_cvar(
                portfolio_id, confidence, horizon
            )
            
            return cvar_result
            
        except Exception as e:
            self.logger.error(f"CVaR计算失败: {e}")
            raise
    
    async def get_risk_metrics(self, portfolio_id: str) -> Dict[str, Any]:
        """获取组合风险指标"""
        try:
            # 检查缓存
            cache_key = f"risk_metrics_{portfolio_id}"
            cached_metrics = await self._get_cached_result(cache_key)
            if cached_metrics:
                return cached_metrics
            
            # 并行计算各类风险指标
            tasks = [
                self.calculate_var(portfolio_id, 0.95, 1),
                self.calculate_var(portfolio_id, 0.99, 1), 
                self.calculate_cvar(portfolio_id, 0.95, 1),
                self._calculate_volatility_metrics(portfolio_id),
                self._calculate_concentration_metrics(portfolio_id),
                self._calculate_liquidity_metrics(portfolio_id),
                self._calculate_drawdown_metrics(portfolio_id),
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 组装完整风险指标
            risk_metrics = {
                'portfolio_id': portfolio_id,
                'calculation_time': datetime.now().isoformat(),
                'var_95_1d': results[0] if not isinstance(results[0], Exception) else None,
                'var_99_1d': results[1] if not isinstance(results[1], Exception) else None,
                'cvar_95_1d': results[2] if not isinstance(results[2], Exception) else None,
                'volatility_metrics': results[3] if not isinstance(results[3], Exception) else {},
                'concentration_metrics': results[4] if not isinstance(results[4], Exception) else {},
                'liquidity_metrics': results[5] if not isinstance(results[5], Exception) else {},
                'drawdown_metrics': results[6] if not isinstance(results[6], Exception) else {},
            }
            
            # 计算综合风险评分
            risk_metrics['overall_risk_score'] = self._calculate_overall_risk_score(risk_metrics)
            
            # 缓存结果
            await self._cache_result(cache_key, risk_metrics, ttl=self.cache_ttl)
            
            return risk_metrics
            
        except Exception as e:
            self.logger.error(f"获取风险指标失败: {e}")
            raise
    
    async def set_risk_limit(self, limit_type: str, limit_value: float, 
                           scope: str = "global") -> bool:
        """设置风险限额"""
        try:
            # 委托给限额管理器
            success = await self.limit_manager.set_limit(
                limit_type, Decimal(str(limit_value)), scope
            )
            
            if success:
                # 清除相关缓存
                await self._clear_limit_cache(limit_type, scope)
                
                # 触发限额更新事件
                await self.event_bus.publish('risk.limit.updated', {
                    'limit_type': limit_type,
                    'limit_value': limit_value,
                    'scope': scope,
                    'timestamp': datetime.now().isoformat()
                })
            
            return success
            
        except Exception as e:
            self.logger.error(f"设置风险限额失败: {e}")
            raise
    
    async def emergency_stop(self, portfolio_id: str, reason: str) -> bool:
        """紧急停止交易"""
        try:
            self.logger.critical(f"执行紧急停止: {portfolio_id}, 原因: {reason}")
            
            # 1. 立即停止所有新订单
            await self._halt_new_orders(portfolio_id)
            
            # 2. 取消所有未成交订单  
            await self._cancel_pending_orders(portfolio_id)
            
            # 3. 记录紧急停止事件
            emergency_event = {
                'event_type': 'emergency_stop',
                'portfolio_id': portfolio_id,
                'reason': reason,
                'timestamp': datetime.now().isoformat(),
                'triggered_by': 'risk_service'
            }
            
            await self.event_bus.publish('risk.emergency_stop', emergency_event)
            
            # 4. 创建严重告警
            await self.alert_manager.create_alert(
                alert_type="emergency_stop",
                level=AlertLevel.CRITICAL,
                title=f"紧急停止交易 - {portfolio_id}",
                message=f"风险管理系统触发紧急停止: {reason}",
                portfolio_id=portfolio_id,
                metadata={'reason': reason, 'triggered_at': datetime.now().isoformat()}
            )
            
            # 5. 通知相关人员
            await self._notify_emergency_stop(portfolio_id, reason)
            
            self.logger.critical(f"紧急停止执行完成: {portfolio_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"紧急停止执行失败: {e}")
            return False
    
    async def get_alert_history(self, portfolio_id: str, 
                              start_time: datetime, 
                              end_time: datetime) -> List[Dict[str, Any]]:
        """获取风险告警历史"""
        try:
            # 委托给告警管理器
            alerts = await self.alert_manager.get_alert_history(
                portfolio_id, start_time, end_time
            )
            
            return [alert.dict() for alert in alerts]
            
        except Exception as e:
            self.logger.error(f"获取告警历史失败: {e}")
            raise
    
    async def generate_risk_report(self, portfolio_id: str, 
                                 report_type: str = "daily") -> Dict[str, Any]:
        """生成风险报告"""
        try:
            self.logger.info(f"生成风险报告: {portfolio_id}, 类型: {report_type}")
            
            # 委托给事后分析服务
            report = await self.post_trade_service.generate_comprehensive_report(
                portfolio_id, report_type
            )
            
            return report
            
        except Exception as e:
            self.logger.error(f"生成风险报告失败: {e}")
            raise
    
    # ==================== 高级风险计算方法 ====================
    
    async def calculate_comprehensive_risk_metrics(self,
                                                 portfolio_id: str,
                                                 confidence_levels: List[float] = None) -> Dict[str, Any]:
        """
        计算综合风险指标
        使用风险计算引擎进行全面的风险度量
        """
        try:
            if confidence_levels is None:
                confidence_levels = [0.95, 0.99]
            
            # 获取组合收益率数据
            returns_data = await self._get_portfolio_returns_dataframe(portfolio_id, days=252)
            
            if returns_data is None or returns_data.empty:
                return {'error': '无法获取组合收益率数据'}
            
            # 使用风险计算引擎
            comprehensive_results = await self.risk_metrics_engine.calculate_comprehensive_risk(
                portfolio_id=portfolio_id,
                returns_data=returns_data,
                confidence_levels=confidence_levels
            )
            
            # 检查预警
            if self.intelligent_alert_system:
                summary_metrics = comprehensive_results.get('summary_metrics', {})
                triggered_alerts = await self.intelligent_alert_system.check_risk_alerts(
                    portfolio_id=portfolio_id,
                    risk_metrics=summary_metrics
                )
                
                comprehensive_results['triggered_alerts'] = [alert.to_dict() for alert in triggered_alerts]
                comprehensive_results['alert_count'] = len(triggered_alerts)
            
            return comprehensive_results
            
        except Exception as e:
            self.logger.error(f"综合风险指标计算失败: {e}")
            raise
    
    async def run_stress_test(self,
                            portfolio_id: str,
                            stress_scenarios: Optional[List[Dict[str, float]]] = None) -> Dict[str, Any]:
        """
        运行压力测试
        """
        try:
            # 获取组合收益率数据
            returns_data = await self._get_portfolio_returns_series(portfolio_id, days=252)
            
            if returns_data is None or returns_data.empty:
                return {'error': '无法获取组合收益率数据'}
            
            # 使用默认压力情景
            if stress_scenarios is None:
                stress_scenarios = [
                    {'name': '市场大跌', 'market_shock': -0.20, 'volatility_shock': 2.0},
                    {'name': '极端波动', 'volatility_shock': 3.0, 'correlation_shock': 0.8},
                    {'name': '流动性枯竭', 'market_shock': -0.15, 'correlation_shock': 0.9},
                    {'name': '历史重现2008', 'market_shock': -0.30, 'volatility_shock': 2.5}
                ]
            
            # 执行压力测试
            stress_results = await self.risk_metrics_engine.calculate_stress_test_metrics(
                returns=returns_data,
                stress_scenarios=stress_scenarios
            )
            
            # 分析压力测试结果并生成预警
            await self._analyze_stress_test_results(portfolio_id, stress_results)
            
            return stress_results
            
        except Exception as e:
            self.logger.error(f"压力测试执行失败: {e}")
            raise
    
    async def generate_advanced_risk_report(self,
                                          portfolio_id: str,
                                          report_type: str = "comprehensive") -> Dict[str, Any]:
        """
        生成高级风险报告
        使用风险计算引擎生成详细的风险分析报告
        """
        try:
            # 获取组合收益率数据
            returns_data = await self._get_portfolio_returns_dataframe(portfolio_id, days=252)
            
            if returns_data is None or returns_data.empty:
                return {'error': '无法获取组合数据'}
            
            # 生成风险报告
            risk_report = await self.risk_metrics_engine.generate_risk_report(
                portfolio_id=portfolio_id,
                returns_data=returns_data,
                report_type=report_type
            )
            
            # 添加预警系统统计
            if self.intelligent_alert_system:
                alert_stats = await self.intelligent_alert_system.get_alert_statistics(
                    portfolio_id=portfolio_id,
                    days=30
                )
                risk_report['alert_statistics'] = alert_stats
            
            return risk_report
            
        except Exception as e:
            self.logger.error(f"高级风险报告生成失败: {e}")
            raise
    
    async def update_dynamic_risk_thresholds(self, portfolio_id: str) -> Dict[str, Any]:
        """
        更新动态风险阈值
        基于历史数据和市场条件自动调整风险阈值
        """
        try:
            # 获取历史风险指标数据
            historical_metrics = await self._get_historical_risk_metrics(portfolio_id, days=90)
            
            if not historical_metrics:
                return {'error': '无历史风险数据，无法更新动态阈值'}
            
            # 更新智能预警系统的动态阈值
            await self.intelligent_alert_system.update_dynamic_thresholds(
                portfolio_id=portfolio_id,
                learning_data=historical_metrics
            )
            
            # 获取更新后的阈值
            updated_thresholds = self.intelligent_alert_system.dynamic_thresholds
            
            return {
                'portfolio_id': portfolio_id,
                'update_timestamp': datetime.now().isoformat(),
                'updated_metrics_count': len(historical_metrics),
                'threshold_summary': {
                    metric: thresholds for metric, thresholds in updated_thresholds.items()
                    if portfolio_id in metric
                }
            }
            
        except Exception as e:
            self.logger.error(f"动态阈值更新失败: {e}")
            raise
    
    async def get_intelligent_alert_summary(self, portfolio_id: Optional[str] = None) -> Dict[str, Any]:
        """
        获取智能预警系统汇总信息
        """
        try:
            if not self.intelligent_alert_system:
                return {'error': '智能预警系统未初始化'}
            
            # 获取活跃预警
            active_alerts = await self.intelligent_alert_system.get_active_alerts(portfolio_id)
            
            # 获取预警统计
            alert_stats = await self.intelligent_alert_system.get_alert_statistics(
                portfolio_id=portfolio_id,
                days=7
            )
            
            # 获取系统健康状态
            system_health = await self.intelligent_alert_system.get_health_status()
            
            return {
                'active_alerts': [alert.to_dict() for alert in active_alerts],
                'alert_statistics': alert_stats,
                'system_health': system_health,
                'summary': {
                    'total_active_alerts': len(active_alerts),
                    'critical_alerts': len([a for a in active_alerts if a.alert_level.value == 'critical']),
                    'high_alerts': len([a for a in active_alerts if a.alert_level.value == 'high']),
                    'portfolio_filter': portfolio_id
                }
            }
            
        except Exception as e:
            self.logger.error(f"智能预警汇总获取失败: {e}")
            raise
    
    # ==================== 私有方法 ====================
    
    async def _load_risk_limits(self) -> None:
        """加载风险限额配置"""
        try:
            # 从数据库加载限额配置
            limits = await self.limit_manager.load_all_limits()
            
            # 缓存限额数据
            for limit in limits:
                cache_key = f"limit_{limit.limit_type}_{limit.scope}_{limit.target_id or 'global'}"
                self.limit_cache[cache_key] = limit
            
            self.logger.info(f"已加载 {len(limits)} 个风险限额配置")
            
        except Exception as e:
            self.logger.error(f"加载风险限额失败: {e}")
            raise
    
    async def _start_background_monitoring(self) -> None:
        """启动后台监控任务"""
        while True:
            try:
                # 获取需要监控的组合列表
                active_portfolios = await self._get_active_portfolios()
                
                # 为每个组合启动监控
                for portfolio_id in active_portfolios:
                    if portfolio_id not in self.monitoring_tasks:
                        task = asyncio.create_task(
                            self._monitor_portfolio_background(portfolio_id)
                        )
                        self.monitoring_tasks[portfolio_id] = task
                
                # 等待下次检查
                await asyncio.sleep(60)  # 每分钟检查一次
                
            except Exception as e:
                self.logger.error(f"后台监控任务异常: {e}")
                await asyncio.sleep(30)  # 异常时等待30秒
    
    async def _monitor_portfolio_background(self, portfolio_id: str) -> None:
        """后台组合监控"""
        try:
            self.logger.info(f"启动组合后台监控: {portfolio_id}")
            
            while True:
                # 检查组合是否仍然活跃
                if not await self._is_portfolio_active(portfolio_id):
                    break
                
                # 执行监控检查
                async for risk_result in self.realtime_service.start_monitoring(portfolio_id):
                    if risk_result.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
                        await self._handle_background_risk_event(portfolio_id, risk_result)
                
                # 监控间隔
                await asyncio.sleep(self.monitoring_interval)
                
        except Exception as e:
            self.logger.error(f"组合后台监控异常: {portfolio_id}, {e}")
        finally:
            # 清理监控任务
            if portfolio_id in self.monitoring_tasks:
                del self.monitoring_tasks[portfolio_id]
            self.logger.info(f"组合监控任务结束: {portfolio_id}")
    
    async def _handle_high_risk_event(self, portfolio_id: str, 
                                    risk_result: RiskCheckResult) -> None:
        """处理高风险事件"""
        try:
            # 创建风险告警
            alert_level = AlertLevel.CRITICAL if risk_result.risk_level == RiskLevel.CRITICAL else AlertLevel.HIGH
            
            alert = await self.alert_manager.create_alert(
                alert_type=f"high_risk_{risk_result.check_type}",
                level=alert_level,
                title=f"高风险告警 - {risk_result.check_type}",
                message=risk_result.message,
                portfolio_id=portfolio_id,
                metadata={
                    'risk_level': risk_result.risk_level.value,
                    'current_value': risk_result.current_value,
                    'threshold': risk_result.threshold,
                    'details': risk_result.details
                }
            )
            
            # 根据风险级别采取行动
            if risk_result.risk_level == RiskLevel.CRITICAL:
                # 严重风险：考虑紧急停止
                await self._evaluate_emergency_stop(portfolio_id, risk_result)
            elif risk_result.risk_level == RiskLevel.HIGH:
                # 高风险：限制新增头寸
                await self._restrict_new_positions(portfolio_id, risk_result)
            
            # 发送通知
            await self._send_risk_notification(alert)
            
        except Exception as e:
            self.logger.error(f"处理高风险事件失败: {e}")
    
    async def _calculate_volatility_metrics(self, portfolio_id: str) -> Dict[str, float]:
        """计算波动率指标"""
        try:
            # 获取组合历史收益数据
            returns_data = await self._get_portfolio_returns(portfolio_id, days=252)
            
            if not returns_data:
                return {}
            
            import numpy as np
            returns = np.array([float(r) for r in returns_data])
            
            # 计算各期波动率
            volatility_1d = float(np.std(returns[-1:]) * np.sqrt(1)) if len(returns) >= 1 else 0.0
            volatility_5d = float(np.std(returns[-5:]) * np.sqrt(5)) if len(returns) >= 5 else 0.0
            volatility_22d = float(np.std(returns[-22:]) * np.sqrt(22)) if len(returns) >= 22 else 0.0
            volatility_252d = float(np.std(returns) * np.sqrt(252)) if len(returns) >= 22 else 0.0
            
            return {
                'volatility_1d': volatility_1d,
                'volatility_5d': volatility_5d,
                'volatility_22d': volatility_22d,
                'volatility_annual': volatility_252d,
            }
            
        except Exception as e:
            self.logger.error(f"计算波动率指标失败: {e}")
            return {}
    
    async def _calculate_concentration_metrics(self, portfolio_id: str) -> Dict[str, float]:
        """计算集中度指标"""
        try:
            # 获取持仓数据
            positions = await self._get_portfolio_positions(portfolio_id)
            
            if not positions:
                return {}
            
            # 按市值排序
            positions_sorted = sorted(positions, key=lambda x: x.market_value, reverse=True)
            total_value = sum(p.market_value for p in positions)
            
            if total_value <= 0:
                return {}
            
            # 计算集中度指标
            top1_pct = float(positions_sorted[0].market_value / total_value) if len(positions_sorted) >= 1 else 0.0
            top5_pct = float(sum(p.market_value for p in positions_sorted[:5]) / total_value) if len(positions_sorted) >= 5 else 0.0
            top10_pct = float(sum(p.market_value for p in positions_sorted[:10]) / total_value) if len(positions_sorted) >= 10 else 0.0
            
            # 计算行业集中度
            industry_concentration = {}
            industry_values = {}
            
            for position in positions:
                industry = getattr(position, 'industry', 'Unknown')
                if industry not in industry_values:
                    industry_values[industry] = 0
                industry_values[industry] += position.market_value
            
            for industry, value in industry_values.items():
                industry_concentration[industry] = float(value / total_value)
            
            max_industry_pct = max(industry_concentration.values()) if industry_concentration else 0.0
            
            return {
                'largest_position_pct': top1_pct,
                'top5_concentration': top5_pct,
                'top10_concentration': top10_pct,
                'max_industry_concentration': max_industry_pct,
                'industry_breakdown': industry_concentration,
                'total_positions': len(positions),
            }
            
        except Exception as e:
            self.logger.error(f"计算集中度指标失败: {e}")
            return {}
    
    async def _calculate_liquidity_metrics(self, portfolio_id: str) -> Dict[str, float]:
        """计算流动性指标"""
        try:
            positions = await self._get_portfolio_positions(portfolio_id)
            
            if not positions:
                return {}
            
            total_value = sum(p.market_value for p in positions)
            
            # 获取流动性数据
            liquidity_data = []
            for position in positions:
                liquidity = await self._get_symbol_liquidity(position.symbol)
                liquidity_data.append({
                    'symbol': position.symbol,
                    'value': position.market_value,
                    'daily_volume': liquidity.get('avg_daily_volume', 0),
                    'turnover_rate': liquidity.get('turnover_rate', 0),
                    'bid_ask_spread': liquidity.get('bid_ask_spread', 0),
                })
            
            # 计算流动性指标
            illiquid_value = sum(
                d['value'] for d in liquidity_data 
                if d['daily_volume'] < 1000000 or d['turnover_rate'] < 0.01  # 流动性阈值
            )
            
            illiquid_pct = float(illiquid_value / total_value) if total_value > 0 else 0.0
            
            avg_turnover = sum(d['turnover_rate'] for d in liquidity_data) / len(liquidity_data) if liquidity_data else 0.0
            avg_spread = sum(d['bid_ask_spread'] for d in liquidity_data) / len(liquidity_data) if liquidity_data else 0.0
            
            return {
                'illiquid_position_pct': illiquid_pct,
                'avg_turnover_rate': avg_turnover,
                'avg_bid_ask_spread': avg_spread,
                'liquidity_score': max(0.0, 10.0 - illiquid_pct * 50 - avg_spread * 1000),  # 0-10评分
            }
            
        except Exception as e:
            self.logger.error(f"计算流动性指标失败: {e}")
            return {}
    
    async def _calculate_drawdown_metrics(self, portfolio_id: str) -> Dict[str, float]:
        """计算回撤指标"""
        try:
            # 获取组合净值历史
            nav_history = await self._get_portfolio_nav_history(portfolio_id, days=252)
            
            if len(nav_history) < 2:
                return {}
            
            import numpy as np
            navs = np.array([float(nav) for nav in nav_history])
            
            # 计算累计最大值
            cummax = np.maximum.accumulate(navs)
            
            # 计算回撤序列
            drawdowns = (cummax - navs) / cummax
            
            # 计算关键指标
            max_drawdown = float(np.max(drawdowns))
            current_drawdown = float(drawdowns[-1])
            
            # 计算回撤持续时间
            current_dd_duration = 0
            for i in range(len(drawdowns) - 1, -1, -1):
                if drawdowns[i] > 0:
                    current_dd_duration += 1
                else:
                    break
            
            return {
                'max_drawdown': max_drawdown,
                'current_drawdown': current_drawdown,
                'avg_drawdown': float(np.mean(drawdowns[drawdowns > 0])) if np.any(drawdowns > 0) else 0.0,
                'drawdown_duration_days': current_dd_duration,
                'recovery_factor': float(navs[-1] / np.max(navs)) if np.max(navs) > 0 else 1.0,
            }
            
        except Exception as e:
            self.logger.error(f"计算回撤指标失败: {e}")
            return {}
    
    def _calculate_overall_risk_score(self, metrics: Dict[str, Any]) -> float:
        """计算综合风险评分 (0-100)"""
        try:
            scores = []
            weights = []
            
            # VaR评分 (权重30%)
            if metrics.get('var_95_1d'):
                var_pct = abs(metrics['var_95_1d'].get('var_pct', 0))
                var_score = min(var_pct * 2000, 100)  # VaR 5% = 100分
                scores.append(var_score)
                weights.append(0.3)
            
            # 波动率评分 (权重25%)
            vol_metrics = metrics.get('volatility_metrics', {})
            if vol_metrics.get('volatility_annual'):
                vol_score = min(vol_metrics['volatility_annual'] * 200, 100)  # 50%波动率 = 100分
                scores.append(vol_score)
                weights.append(0.25)
            
            # 集中度评分 (权重20%)
            conc_metrics = metrics.get('concentration_metrics', {})
            if conc_metrics.get('top10_concentration'):
                conc_score = conc_metrics['top10_concentration'] * 100  # 100%集中度 = 100分
                scores.append(conc_score)
                weights.append(0.2)
            
            # 回撤评分 (权重15%)
            dd_metrics = metrics.get('drawdown_metrics', {})
            if dd_metrics.get('max_drawdown'):
                dd_score = dd_metrics['max_drawdown'] * 500  # 20%回撤 = 100分
                scores.append(min(dd_score, 100))
                weights.append(0.15)
            
            # 流动性评分 (权重10%)
            liq_metrics = metrics.get('liquidity_metrics', {})
            if liq_metrics.get('illiquid_position_pct'):
                liq_score = liq_metrics['illiquid_position_pct'] * 200  # 50%非流动性 = 100分
                scores.append(min(liq_score, 100))
                weights.append(0.1)
            
            # 加权平均
            if scores and weights:
                total_weight = sum(weights)
                weighted_scores = [score * weight for score, weight in zip(scores, weights)]
                return sum(weighted_scores) / total_weight
            
            return 0.0
            
        except Exception as e:
            self.logger.error(f"计算综合风险评分失败: {e}")
            return 50.0  # 默认中等风险
    
    async def _halt_new_orders(self, portfolio_id: str) -> None:
        """暂停新订单"""
        # 发布暂停事件
        await self.event_bus.publish('trading.halt', {
            'portfolio_id': portfolio_id,
            'action': 'halt_new_orders',
            'timestamp': datetime.now().isoformat()
        })
    
    async def _cancel_pending_orders(self, portfolio_id: str) -> None:
        """取消未成交订单"""
        # 发布取消事件
        await self.event_bus.publish('trading.cancel_all', {
            'portfolio_id': portfolio_id,
            'action': 'cancel_pending_orders', 
            'timestamp': datetime.now().isoformat()
        })
    
    async def _notify_emergency_stop(self, portfolio_id: str, reason: str) -> None:
        """紧急停止通知"""
        # 发布紧急通知事件
        await self.event_bus.publish('notification.emergency', {
            'type': 'emergency_stop',
            'portfolio_id': portfolio_id,
            'reason': reason,
            'timestamp': datetime.now().isoformat(),
            'channels': ['email', 'sms', 'dingtalk']  # 多渠道通知
        })
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            health_status = {
                'service': 'risk_service',
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'components': {}
            }
            
            # 检查子服务健康状态
            components = [
                ('pre_trade_service', self.pre_trade_service),
                ('realtime_service', self.realtime_service),
                ('post_trade_service', self.post_trade_service),
                ('var_calculator', self.var_calculator),
                ('limit_manager', self.limit_manager),
                ('alert_manager', self.alert_manager),
                ('risk_metrics_engine', self.risk_metrics_engine),
                ('intelligent_alert_system', self.intelligent_alert_system),
            ]
            
            for name, service in components:
                if service:
                    try:
                        component_health = await service.health_check()
                        health_status['components'][name] = component_health
                    except Exception as e:
                        health_status['components'][name] = {'status': 'unhealthy', 'error': str(e)}
                        health_status['status'] = 'degraded'
            
            # 检查监控任务状态
            health_status['monitoring_tasks'] = len(self.monitoring_tasks)
            health_status['cache_size'] = len(self.risk_cache)
            
            return health_status
            
        except Exception as e:
            return {
                'service': 'risk_service',
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    async def shutdown(self) -> None:
        """优雅关闭"""
        try:
            self.logger.info("开始关闭风险管理服务")
            
            # 停止所有监控任务
            for portfolio_id, task in self.monitoring_tasks.items():
                self.logger.info(f"停止组合监控: {portfolio_id}")
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            
            # 关闭子服务
            if self.pre_trade_service:
                await self.pre_trade_service.shutdown()
            if self.realtime_service:
                await self.realtime_service.shutdown()
            if self.post_trade_service:
                await self.post_trade_service.shutdown()
            
            # 清理缓存
            self.risk_cache.clear()
            self.limit_cache.clear()
            
            self.logger.info("风险管理服务已关闭")
            
        except Exception as e:
            self.logger.error(f"关闭风险服务失败: {e}")
    
    # ==================== 辅助方法 ====================
    
    async def _get_cached_result(self, cache_key: str) -> Optional[Any]:
        """获取缓存结果"""
        if cache_key in self.risk_cache:
            cache_entry = self.risk_cache[cache_key]
            if datetime.now() - cache_entry['timestamp'] < timedelta(seconds=self.cache_ttl):
                return cache_entry['data']
        return None
    
    async def _cache_result(self, cache_key: str, data: Any, ttl: int) -> None:
        """缓存结果"""
        self.risk_cache[cache_key] = {
            'data': data,
            'timestamp': datetime.now(),
            'ttl': ttl
        }
    
    async def _get_active_portfolios(self) -> List[str]:
        """获取活跃组合列表"""
        # TODO: 从数据库获取活跃组合
        return []
    
    async def _is_portfolio_active(self, portfolio_id: str) -> bool:
        """检查组合是否活跃"""
        # TODO: 检查组合状态
        return True
    
    async def _get_portfolio_returns(self, portfolio_id: str, days: int) -> List[float]:
        """获取组合收益率历史"""
        # TODO: 从数据库获取组合收益率数据
        return []
    
    async def _get_portfolio_positions(self, portfolio_id: str) -> List[Any]:
        """获取组合持仓"""
        # TODO: 从持仓服务获取数据
        return []
    
    async def _get_portfolio_nav_history(self, portfolio_id: str, days: int) -> List[float]:
        """获取组合净值历史"""
        # TODO: 从数据库获取净值数据
        return []
    
    async def _get_symbol_liquidity(self, symbol: str) -> Dict[str, float]:
        """获取股票流动性数据"""
        # TODO: 从市场数据服务获取流动性数据
        return {}
    
    # ==================== 新增辅助方法 ====================
    
    async def _get_portfolio_returns_dataframe(self, portfolio_id: str, days: int) -> Optional[pd.DataFrame]:
        """获取组合收益率DataFrame（支持多资产）"""
        try:
            # TODO: 从数据服务获取多资产收益率数据
            # 这里返回模拟数据用于测试
            dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
            
            # 模拟多资产收益率数据
            np.random.seed(42)  # 确保可重复性
            assets = ['asset_1', 'asset_2', 'asset_3', 'asset_4', 'asset_5']
            returns_data = {}
            
            for asset in assets:
                # 生成相关的收益率数据
                returns_data[asset] = np.random.normal(0.0008, 0.02, days)  # 年化收益约20%，波动率约32%
            
            df = pd.DataFrame(returns_data, index=dates)
            return df
            
        except Exception as e:
            self.logger.error(f"获取组合收益率DataFrame失败: {e}")
            return None
    
    async def _get_portfolio_returns_series(self, portfolio_id: str, days: int) -> Optional[pd.Series]:
        """获取组合收益率Series（单一时间序列）"""
        try:
            # 获取多资产数据
            returns_df = await self._get_portfolio_returns_dataframe(portfolio_id, days)
            
            if returns_df is None or returns_df.empty:
                return None
            
            # 计算等权重组合收益率
            portfolio_returns = returns_df.mean(axis=1)
            return portfolio_returns
            
        except Exception as e:
            self.logger.error(f"获取组合收益率Series失败: {e}")
            return None
    
    async def _get_historical_risk_metrics(self, portfolio_id: str, days: int) -> Dict[str, List[float]]:
        """获取历史风险指标数据"""
        try:
            # TODO: 从风险指标历史数据库获取
            # 这里返回模拟历史数据用于测试
            
            # 生成模拟的历史风险指标
            np.random.seed(42)
            
            historical_metrics = {
                'max_var_95': np.random.normal(-0.03, 0.01, days).tolist(),
                'average_volatility': np.random.normal(0.25, 0.05, days).tolist(),
                'max_drawdown': np.random.uniform(-0.15, 0, days).tolist(),
                'current_drawdown': np.random.uniform(-0.10, 0, days).tolist(),
                'overall_risk_score': np.random.uniform(20, 80, days).tolist()
            }
            
            return historical_metrics
            
        except Exception as e:
            self.logger.error(f"获取历史风险指标失败: {e}")
            return {}
    
    async def _analyze_stress_test_results(self, portfolio_id: str, stress_results: Dict[str, Any]):
        """分析压力测试结果并生成必要预警"""
        try:
            if not self.intelligent_alert_system:
                return
            
            # 检查压力测试汇总
            summary = stress_results.get('summary', {})
            
            # 如果最大压力影响超过阈值，生成预警
            max_stress_impact = summary.get('max_stress_impact', 0)
            if max_stress_impact > 2.0:  # 风险评分增加超过2倍
                
                # 创建压力测试预警
                from L_SERVICE.risk_service.models.risk_models import RiskAlert, AlertLevel, AlertStatus
                
                stress_alert = RiskAlert(
                    alert_id=f"stress_test_{portfolio_id}_{int(datetime.now().timestamp())}",
                    rule_id="stress_test_high_impact",
                    portfolio_id=portfolio_id,
                    alert_level=AlertLevel.HIGH,
                    message=f"压力测试显示组合在极端情况下风险显著增加，最大风险评分增加 {max_stress_impact:.1f}倍",
                    triggered_at=datetime.now(),
                    metric_name="stress_test_impact",
                    current_value=max_stress_impact,
                    threshold_value=2.0,
                    status=AlertStatus.ACTIVE,
                    metadata={
                        'stress_test_results': summary,
                        'worst_scenario': summary.get('worst_case_scenario'),
                        'recommendation': '建议降低组合风险敞口或增加对冲措施'
                    }
                )
                
                await self.intelligent_alert_system.create_alert(stress_alert)
            
        except Exception as e:
            self.logger.error(f"压力测试结果分析失败: {e}")