"""
实时监控协调器
整合实时风险监控和自动熔断机制
"""

import asyncio
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any, Set, AsyncIterator
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import logging
from collections import defaultdict, deque

from L_SERVICE.risk_service.services.circuit_breaker import RiskCircuitBreakerManager, CircuitState
from L_SERVICE.risk_service.services.risk_metrics_engine import RiskMetricsEngine
from L_SERVICE.risk_service.services.intelligent_alert_system import IntelligentAlertSystem
from L_SERVICE.risk_service.interfaces.risk_interface import RiskCheckResult, RiskLevel, CheckStatus
from L_SERVICE.risk_service.models.risk_models import RiskAlert, AlertLevel, AlertStatus


class MonitoringMode(Enum):
    """监控模式"""
    NORMAL = "normal"           # 正常监控
    ENHANCED = "enhanced"       # 增强监控
    EMERGENCY = "emergency"     # 应急监控
    MAINTENANCE = "maintenance" # 维护模式


@dataclass
class MonitoringConfig:
    """监控配置"""
    mode: MonitoringMode = MonitoringMode.NORMAL
    check_interval_seconds: int = 10
    batch_size: int = 50
    max_concurrent_portfolios: int = 20
    
    # 风险阈值配置
    critical_risk_threshold: float = 85.0
    high_risk_threshold: float = 70.0
    medium_risk_threshold: float = 50.0
    
    # 熔断配置
    enable_circuit_breakers: bool = True
    auto_recovery: bool = True
    escalation_enabled: bool = True
    
    # 性能配置
    max_memory_usage_mb: int = 1024
    max_cpu_usage_pct: float = 80.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'mode': self.mode.value,
            'check_interval_seconds': self.check_interval_seconds,
            'batch_size': self.batch_size,
            'max_concurrent_portfolios': self.max_concurrent_portfolios,
            'critical_risk_threshold': self.critical_risk_threshold,
            'high_risk_threshold': self.high_risk_threshold,
            'medium_risk_threshold': self.medium_risk_threshold,
            'enable_circuit_breakers': self.enable_circuit_breakers,
            'auto_recovery': self.auto_recovery,
            'escalation_enabled': self.escalation_enabled
        }


@dataclass
class PortfolioMonitoringState:
    """组合监控状态"""
    portfolio_id: str
    monitoring_start_time: datetime
    last_check_time: datetime
    consecutive_failures: int = 0
    last_risk_score: float = 0.0
    risk_trend: List[float] = None
    alert_count_24h: int = 0
    is_healthy: bool = True
    
    def __post_init__(self):
        if self.risk_trend is None:
            self.risk_trend = []


class RealtimeMonitorCoordinator:
    """
    实时监控协调器
    
    负责协调和管理实时风险监控系统的各个组件：
    - 风险指标实时计算
    - 智能预警系统
    - 多级熔断保护
    - 系统性能监控
    - 自动恢复机制
    """
    
    def __init__(self, config: Optional[MonitoringConfig] = None):
        self.config = config or MonitoringConfig()
        self.logger = logging.getLogger(__name__)
        
        # 核心组件
        self.risk_metrics_engine = RiskMetricsEngine()
        self.alert_system = IntelligentAlertSystem()
        self.circuit_breaker_manager = RiskCircuitBreakerManager()
        
        # 监控状态管理
        self.monitoring_portfolios: Dict[str, PortfolioMonitoringState] = {}
        self.monitoring_tasks: Dict[str, asyncio.Task] = {}
        self.is_running = False
        
        # 系统指标
        self.system_metrics = {
            'start_time': None,
            'total_checks_performed': 0,
            'total_alerts_generated': 0,
            'total_circuit_breaks': 0,
            'average_check_time': 0.0,
            'memory_usage_mb': 0.0,
            'cpu_usage_pct': 0.0
        }
        
        # 性能监控
        self.performance_history = deque(maxlen=1000)
        self.check_time_history = deque(maxlen=100)
        
        # 协调器任务
        self.coordinator_task: Optional[asyncio.Task] = None
        self.health_check_task: Optional[asyncio.Task] = None
    
    async def start_monitoring(self, portfolio_ids: List[str]) -> None:
        """
        启动实时监控
        
        Args:
            portfolio_ids: 需要监控的组合ID列表
        """
        try:
            if self.is_running:
                self.logger.warning("监控系统已在运行")
                return
            
            self.logger.info(f"启动实时监控系统，监控 {len(portfolio_ids)} 个组合")
            self.is_running = True
            self.system_metrics['start_time'] = datetime.now()
            
            # 启动熔断器监控
            if self.config.enable_circuit_breakers:
                await self.circuit_breaker_manager.start_monitoring()
            
            # 初始化组合监控状态
            for portfolio_id in portfolio_ids:
                if portfolio_id not in self.monitoring_portfolios:
                    self.monitoring_portfolios[portfolio_id] = PortfolioMonitoringState(
                        portfolio_id=portfolio_id,
                        monitoring_start_time=datetime.now(),
                        last_check_time=datetime.now()
                    )
            
            # 启动监控任务
            await self._start_monitoring_tasks(portfolio_ids)
            
            # 启动协调器主循环
            self.coordinator_task = asyncio.create_task(self._coordinator_main_loop())
            
            # 启动系统健康检查
            self.health_check_task = asyncio.create_task(self._system_health_check_loop())
            
            self.logger.info("实时监控系统启动完成")
            
        except Exception as e:
            self.logger.error(f"启动实时监控失败: {e}")
            await self.stop_monitoring()
            raise
    
    async def stop_monitoring(self) -> None:
        """停止实时监控"""
        try:
            self.logger.info("停止实时监控系统")
            self.is_running = False
            
            # 停止所有监控任务
            for portfolio_id, task in self.monitoring_tasks.items():
                self.logger.info(f"停止组合监控: {portfolio_id}")
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            
            # 停止协调器任务
            if self.coordinator_task:
                self.coordinator_task.cancel()
                try:
                    await self.coordinator_task
                except asyncio.CancelledError:
                    pass
            
            # 停止健康检查任务
            if self.health_check_task:
                self.health_check_task.cancel()
                try:
                    await self.health_check_task
                except asyncio.CancelledError:
                    pass
            
            # 停止熔断器监控
            await self.circuit_breaker_manager.stop_monitoring()
            
            # 清理状态
            self.monitoring_tasks.clear()
            
            self.logger.info("实时监控系统已停止")
            
        except Exception as e:
            self.logger.error(f"停止实时监控失败: {e}")
    
    async def _start_monitoring_tasks(self, portfolio_ids: List[str]):
        """启动组合监控任务"""
        # 控制并发数量
        semaphore = asyncio.Semaphore(self.config.max_concurrent_portfolios)
        
        for portfolio_id in portfolio_ids:
            task = asyncio.create_task(
                self._monitor_portfolio_with_semaphore(semaphore, portfolio_id)
            )
            self.monitoring_tasks[portfolio_id] = task
    
    async def _monitor_portfolio_with_semaphore(self, semaphore: asyncio.Semaphore, portfolio_id: str):
        """带信号量的组合监控"""
        async with semaphore:
            await self._monitor_portfolio(portfolio_id)
    
    async def _monitor_portfolio(self, portfolio_id: str):
        """监控单个组合"""
        try:
            self.logger.info(f"开始监控组合: {portfolio_id}")
            
            while self.is_running:
                monitoring_state = self.monitoring_portfolios.get(portfolio_id)
                if not monitoring_state:
                    break
                
                try:
                    # 执行风险检查
                    risk_check_result = await self._perform_risk_check(portfolio_id)
                    
                    # 更新监控状态
                    await self._update_monitoring_state(portfolio_id, risk_check_result)
                    
                    # 检查是否需要采取行动
                    await self._evaluate_actions(portfolio_id, risk_check_result)
                    
                    # 更新统计指标
                    self.system_metrics['total_checks_performed'] += 1
                    
                    # 重置连续失败计数
                    monitoring_state.consecutive_failures = 0
                    monitoring_state.is_healthy = True
                    
                except Exception as e:
                    # 处理监控异常
                    await self._handle_monitoring_error(portfolio_id, e)
                
                # 等待下次检查
                await asyncio.sleep(self._get_dynamic_interval(portfolio_id))
                
        except asyncio.CancelledError:
            self.logger.info(f"组合监控任务已取消: {portfolio_id}")
        except Exception as e:
            self.logger.error(f"组合监控任务异常: {portfolio_id}, {e}")
        finally:
            self.logger.info(f"组合监控结束: {portfolio_id}")
    
    async def _perform_risk_check(self, portfolio_id: str) -> RiskCheckResult:
        """执行风险检查"""
        start_time = time.time()
        
        try:
            # 使用熔断器保护风险计算
            risk_breaker = self.circuit_breaker_manager.get_breaker("risk_calculation_breaker")
            
            if risk_breaker:
                # 通过熔断器执行风险计算
                comprehensive_metrics = await risk_breaker.call(
                    self._calculate_portfolio_risk_metrics, portfolio_id
                )
            else:
                # 直接执行风险计算
                comprehensive_metrics = await self._calculate_portfolio_risk_metrics(portfolio_id)
            
            # 分析风险级别
            risk_level = self._assess_risk_level(comprehensive_metrics['summary_metrics'])
            
            # 检查熔断条件
            circuit_break_triggered = False
            if self.config.enable_circuit_breakers:
                triggered_breakers = await self.circuit_breaker_manager.check_all_risk_thresholds(
                    comprehensive_metrics['summary_metrics']
                )
                circuit_break_triggered = any(triggered_breakers.values())
            
            # 创建检查结果
            result = RiskCheckResult(
                check_type="realtime_comprehensive",
                status=CheckStatus.PASSED if not circuit_break_triggered else CheckStatus.BLOCKED,
                risk_level=risk_level,
                message=f"组合风险评分: {comprehensive_metrics['summary_metrics'].get('overall_risk_score', 0):.1f}",
                current_value=comprehensive_metrics['summary_metrics'].get('overall_risk_score', 0),
                threshold=self.config.critical_risk_threshold,
                details={
                    'comprehensive_metrics': comprehensive_metrics,
                    'circuit_break_triggered': circuit_break_triggered,
                    'triggered_breakers': triggered_breakers if circuit_break_triggered else {}
                }
            )
            
            return result
            
        except Exception as e:
            # 风险检查失败，返回失败结果
            return RiskCheckResult(
                check_type="realtime_comprehensive",
                status=CheckStatus.FAILED,
                risk_level=RiskLevel.CRITICAL,
                message=f"风险检查失败: {str(e)}",
                details={'error': str(e), 'portfolio_id': portfolio_id}
            )
        finally:
            # 记录检查时间
            check_time = time.time() - start_time
            self.check_time_history.append(check_time)
            
            # 更新平均检查时间
            if self.check_time_history:
                self.system_metrics['average_check_time'] = sum(self.check_time_history) / len(self.check_time_history)
    
    async def _calculate_portfolio_risk_metrics(self, portfolio_id: str) -> Dict[str, Any]:
        """计算组合风险指标"""
        # 获取组合收益率数据
        returns_data = await self._get_portfolio_returns_for_monitoring(portfolio_id)
        
        if returns_data is None or returns_data.empty:
            # 返回默认安全指标
            return {
                'summary_metrics': {
                    'overall_risk_score': 0.0,
                    'max_var_95': 0.0,
                    'average_volatility': 0.0,
                    'current_drawdown': 0.0
                }
            }
        
        # 使用风险计算引擎
        return await self.risk_metrics_engine.calculate_comprehensive_risk(
            portfolio_id=portfolio_id,
            returns_data=returns_data,
            confidence_levels=[0.95]
        )
    
    def _assess_risk_level(self, summary_metrics: Dict[str, Any]) -> RiskLevel:
        """评估风险级别"""
        risk_score = summary_metrics.get('overall_risk_score', 0)
        
        if risk_score >= self.config.critical_risk_threshold:
            return RiskLevel.CRITICAL
        elif risk_score >= self.config.high_risk_threshold:
            return RiskLevel.HIGH
        elif risk_score >= self.config.medium_risk_threshold:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW
    
    async def _update_monitoring_state(self, portfolio_id: str, risk_check_result: RiskCheckResult):
        """更新监控状态"""
        monitoring_state = self.monitoring_portfolios.get(portfolio_id)
        if not monitoring_state:
            return
        
        # 更新基础状态
        monitoring_state.last_check_time = datetime.now()
        
        # 更新风险评分
        if 'comprehensive_metrics' in risk_check_result.details:
            summary_metrics = risk_check_result.details['comprehensive_metrics'].get('summary_metrics', {})
            new_risk_score = summary_metrics.get('overall_risk_score', 0)
            
            monitoring_state.last_risk_score = new_risk_score
            monitoring_state.risk_trend.append(new_risk_score)
            
            # 保持趋势数据长度
            if len(monitoring_state.risk_trend) > 100:
                monitoring_state.risk_trend = monitoring_state.risk_trend[-50:]
    
    async def _evaluate_actions(self, portfolio_id: str, risk_check_result: RiskCheckResult):
        """评估是否需要采取行动"""
        try:
            # 检查预警
            if 'comprehensive_metrics' in risk_check_result.details:
                summary_metrics = risk_check_result.details['comprehensive_metrics'].get('summary_metrics', {})
                
                # 触发智能预警系统检查
                triggered_alerts = await self.alert_system.check_risk_alerts(
                    portfolio_id=portfolio_id,
                    risk_metrics=summary_metrics
                )
                
                if triggered_alerts:
                    self.system_metrics['total_alerts_generated'] += len(triggered_alerts)
                    
                    # 更新组合预警计数
                    monitoring_state = self.monitoring_portfolios.get(portfolio_id)
                    if monitoring_state:
                        monitoring_state.alert_count_24h += len(triggered_alerts)
            
            # 检查是否需要升级处理
            if risk_check_result.risk_level == RiskLevel.CRITICAL:
                await self._handle_critical_risk(portfolio_id, risk_check_result)
            elif risk_check_result.risk_level == RiskLevel.HIGH:
                await self._handle_high_risk(portfolio_id, risk_check_result)
            
            # 检查熔断恢复
            if self.config.auto_recovery:
                await self._check_circuit_breaker_recovery(portfolio_id, risk_check_result)
            
        except Exception as e:
            self.logger.error(f"评估行动失败: {portfolio_id}, {e}")
    
    async def _handle_critical_risk(self, portfolio_id: str, risk_check_result: RiskCheckResult):
        """处理临界风险"""
        try:
            self.logger.critical(f"组合 {portfolio_id} 出现临界风险")
            
            # 强制开启交易熔断器
            trading_breaker = self.circuit_breaker_manager.get_breaker("trading_breaker")
            if trading_breaker and trading_breaker.state != CircuitState.OPEN:
                await trading_breaker.force_open("临界风险触发")
            
            # 创建紧急预警
            emergency_alert = RiskAlert(
                alert_id=f"emergency_{portfolio_id}_{int(datetime.now().timestamp())}",
                rule_id="critical_risk_emergency",
                portfolio_id=portfolio_id,
                alert_level=AlertLevel.CRITICAL,
                message=f"组合出现临界风险，已触发紧急保护措施",
                triggered_at=datetime.now(),
                metric_name="overall_risk_score",
                current_value=risk_check_result.current_value,
                threshold_value=self.config.critical_risk_threshold,
                status=AlertStatus.ACTIVE,
                metadata={
                    'risk_check_details': risk_check_result.details,
                    'emergency_actions': ['强制开启交易熔断器'],
                    'escalation_required': True
                }
            )
            
            await self.alert_system.create_alert(emergency_alert)
            
            # 切换到应急监控模式
            if self.config.mode != MonitoringMode.EMERGENCY:
                await self._switch_monitoring_mode(MonitoringMode.EMERGENCY)
            
        except Exception as e:
            self.logger.error(f"处理临界风险失败: {e}")
    
    async def _handle_high_risk(self, portfolio_id: str, risk_check_result: RiskCheckResult):
        """处理高风险"""
        try:
            self.logger.warning(f"组合 {portfolio_id} 出现高风险")
            
            # 开启风险计算熔断器（降低系统负载）
            risk_breaker = self.circuit_breaker_manager.get_breaker("risk_calculation_breaker")
            if risk_breaker and risk_breaker.state == CircuitState.CLOSED:
                # 检查是否满足开启条件
                await risk_breaker.check_risk_thresholds(risk_check_result.details.get('comprehensive_metrics', {}).get('summary_metrics', {}))
            
            # 切换到增强监控模式
            if self.config.mode == MonitoringMode.NORMAL:
                await self._switch_monitoring_mode(MonitoringMode.ENHANCED)
            
        except Exception as e:
            self.logger.error(f"处理高风险失败: {e}")
    
    async def _check_circuit_breaker_recovery(self, portfolio_id: str, risk_check_result: RiskCheckResult):
        """检查熔断器恢复条件"""
        try:
            # 如果风险级别降低，考虑恢复熔断器
            if risk_check_result.risk_level in [RiskLevel.LOW, RiskLevel.MEDIUM]:
                
                # 检查风险趋势
                monitoring_state = self.monitoring_portfolios.get(portfolio_id)
                if monitoring_state and len(monitoring_state.risk_trend) >= 5:
                    recent_trend = monitoring_state.risk_trend[-5:]
                    trend_improving = all(
                        recent_trend[i] >= recent_trend[i+1] 
                        for i in range(len(recent_trend)-1)
                    )
                    
                    if trend_improving:
                        # 风险趋势改善，尝试恢复较宽松的熔断器
                        data_breaker = self.circuit_breaker_manager.get_breaker("data_access_breaker")
                        if data_breaker and data_breaker.state == CircuitState.OPEN:
                            await data_breaker.force_close("风险趋势改善")
                        
                        risk_breaker = self.circuit_breaker_manager.get_breaker("risk_calculation_breaker")
                        if (risk_breaker and risk_breaker.state == CircuitState.OPEN and 
                            risk_check_result.risk_level == RiskLevel.LOW):
                            await risk_breaker.force_close("风险已降至低风险级别")
            
        except Exception as e:
            self.logger.error(f"熔断器恢复检查失败: {e}")
    
    def _get_dynamic_interval(self, portfolio_id: str) -> int:
        """获取动态检查间隔"""
        base_interval = self.config.check_interval_seconds
        
        # 根据监控模式调整间隔
        if self.config.mode == MonitoringMode.EMERGENCY:
            return max(base_interval // 4, 2)  # 应急模式：更频繁检查
        elif self.config.mode == MonitoringMode.ENHANCED:
            return max(base_interval // 2, 5)  # 增强模式：较频繁检查
        elif self.config.mode == MonitoringMode.MAINTENANCE:
            return base_interval * 3           # 维护模式：降低频率
        else:
            return base_interval               # 正常模式
    
    async def _switch_monitoring_mode(self, new_mode: MonitoringMode):
        """切换监控模式"""
        try:
            old_mode = self.config.mode
            self.config.mode = new_mode
            
            self.logger.info(f"监控模式切换: {old_mode.value} -> {new_mode.value}")
            
            # 根据新模式调整配置
            if new_mode == MonitoringMode.EMERGENCY:
                # 应急模式：提高检查频率，降低阈值
                self.config.critical_risk_threshold = 80.0
                self.config.high_risk_threshold = 60.0
                self.config.check_interval_seconds = 5
                
            elif new_mode == MonitoringMode.ENHANCED:
                # 增强模式：适中的检查频率
                self.config.critical_risk_threshold = 85.0
                self.config.high_risk_threshold = 70.0
                self.config.check_interval_seconds = 10
                
            elif new_mode == MonitoringMode.MAINTENANCE:
                # 维护模式：降低检查频率
                self.config.check_interval_seconds = 60
                
            # 通知模式变更
            await self._notify_mode_change(old_mode, new_mode)
            
        except Exception as e:
            self.logger.error(f"监控模式切换失败: {e}")
    
    async def _notify_mode_change(self, old_mode: MonitoringMode, new_mode: MonitoringMode):
        """通知监控模式变更"""
        try:
            # 创建模式变更预警
            mode_change_alert = RiskAlert(
                alert_id=f"mode_change_{int(datetime.now().timestamp())}",
                rule_id="monitoring_mode_change",
                portfolio_id="SYSTEM",
                alert_level=AlertLevel.HIGH if new_mode == MonitoringMode.EMERGENCY else AlertLevel.MEDIUM,
                message=f"监控系统模式变更: {old_mode.value} -> {new_mode.value}",
                triggered_at=datetime.now(),
                metric_name="monitoring_mode",
                current_value=hash(new_mode.value),  # 使用哈希作为数值
                threshold_value=hash(old_mode.value),
                status=AlertStatus.ACTIVE,
                metadata={
                    'old_mode': old_mode.value,
                    'new_mode': new_mode.value,
                    'change_reason': '系统风险状态变化',
                    'config_adjustments': self.config.to_dict()
                }
            )
            
            await self.alert_system.create_alert(mode_change_alert)
            
        except Exception as e:
            self.logger.error(f"模式变更通知失败: {e}")
    
    async def _handle_monitoring_error(self, portfolio_id: str, error: Exception):
        """处理监控错误"""
        monitoring_state = self.monitoring_portfolios.get(portfolio_id)
        if monitoring_state:
            monitoring_state.consecutive_failures += 1
            monitoring_state.is_healthy = False
        
        self.logger.error(f"组合 {portfolio_id} 监控异常: {error}")
        
        # 连续失败过多时，降低该组合的监控优先级
        if monitoring_state and monitoring_state.consecutive_failures >= 5:
            self.logger.warning(f"组合 {portfolio_id} 连续监控失败，切换到降级监控")
            # 可以考虑暂停该组合的监控或降低频率
    
    async def _coordinator_main_loop(self):
        """协调器主循环"""
        try:
            while self.is_running:
                # 系统级监控和协调
                await self._perform_system_level_checks()
                
                # 清理过期数据
                await self._cleanup_expired_monitoring_data()
                
                # 性能优化检查
                await self._optimize_system_performance()
                
                # 等待下次循环
                await asyncio.sleep(30)  # 每30秒执行一次系统级检查
                
        except asyncio.CancelledError:
            self.logger.info("协调器主循环已取消")
        except Exception as e:
            self.logger.error(f"协调器主循环异常: {e}")
    
    async def _perform_system_level_checks(self):
        """执行系统级检查"""
        try:
            # 检查系统资源使用情况
            await self._check_system_resources()
            
            # 检查所有组合的整体风险状态
            await self._check_portfolio_risk_distribution()
            
            # 检查熔断器系统状态
            await self._check_circuit_breaker_system()
            
            # 自动模式切换检查
            await self._evaluate_mode_switch()
            
        except Exception as e:
            self.logger.error(f"系统级检查失败: {e}")
    
    async def _check_system_resources(self):
        """检查系统资源"""
        try:
            import psutil
            
            # 获取内存使用情况
            memory_info = psutil.virtual_memory()
            memory_usage_mb = (memory_info.total - memory_info.available) / 1024 / 1024
            self.system_metrics['memory_usage_mb'] = memory_usage_mb
            
            # 获取CPU使用情况
            cpu_percent = psutil.cpu_percent(interval=1)
            self.system_metrics['cpu_usage_pct'] = cpu_percent
            
            # 检查资源告警
            if memory_usage_mb > self.config.max_memory_usage_mb:
                self.logger.warning(f"系统内存使用过高: {memory_usage_mb:.1f}MB")
                
                # 可能需要开启系统保护熔断器
                system_breaker = self.circuit_breaker_manager.get_breaker("system_protection_breaker")
                if system_breaker:
                    await system_breaker.check_risk_thresholds({'memory_usage': memory_usage_mb})
            
            if cpu_percent > self.config.max_cpu_usage_pct:
                self.logger.warning(f"系统CPU使用过高: {cpu_percent:.1f}%")
            
        except ImportError:
            self.logger.warning("psutil未安装，无法监控系统资源")
        except Exception as e:
            self.logger.error(f"系统资源检查失败: {e}")
    
    async def _check_portfolio_risk_distribution(self):
        """检查组合风险分布"""
        try:
            if not self.monitoring_portfolios:
                return
            
            # 统计各风险级别的组合数量
            risk_distribution = defaultdict(int)
            total_risk_score = 0
            healthy_portfolios = 0
            
            for monitoring_state in self.monitoring_portfolios.values():
                if monitoring_state.is_healthy:
                    healthy_portfolios += 1
                    total_risk_score += monitoring_state.last_risk_score
                    
                    # 分类风险级别
                    if monitoring_state.last_risk_score >= self.config.critical_risk_threshold:
                        risk_distribution['critical'] += 1
                    elif monitoring_state.last_risk_score >= self.config.high_risk_threshold:
                        risk_distribution['high'] += 1
                    elif monitoring_state.last_risk_score >= self.config.medium_risk_threshold:
                        risk_distribution['medium'] += 1
                    else:
                        risk_distribution['low'] += 1
            
            # 计算系统级风险指标
            if healthy_portfolios > 0:
                average_risk_score = total_risk_score / healthy_portfolios
                
                # 系统性风险检查
                high_risk_ratio = (risk_distribution['critical'] + risk_distribution['high']) / healthy_portfolios
                
                if high_risk_ratio > 0.5:  # 超过50%的组合处于高风险
                    self.logger.warning(f"系统性风险警告: {high_risk_ratio:.1%} 的组合处于高风险状态")
                    
                    # 考虑切换到应急监控模式
                    if self.config.mode != MonitoringMode.EMERGENCY:
                        await self._switch_monitoring_mode(MonitoringMode.EMERGENCY)
            
        except Exception as e:
            self.logger.error(f"组合风险分布检查失败: {e}")
    
    async def _check_circuit_breaker_system(self):
        """检查熔断器系统状态"""
        try:
            system_status = await self.circuit_breaker_manager.get_system_status()
            
            # 更新全局指标
            open_breakers = system_status['state_summary'].get('open', 0)
            self.system_metrics['total_circuit_breaks'] = self.circuit_breaker_manager.global_metrics.get('total_circuit_breaks', 0)
            
            # 检查系统保护级别
            protection_level = system_status.get('system_protection_level', 'normal')
            
            if protection_level == 'critical':
                self.logger.critical("系统处于临界保护状态，大多数熔断器已开启")
                # 可能需要进入维护模式
                if self.config.mode != MonitoringMode.MAINTENANCE:
                    await self._switch_monitoring_mode(MonitoringMode.MAINTENANCE)
                    
        except Exception as e:
            self.logger.error(f"熔断器系统检查失败: {e}")
    
    async def _evaluate_mode_switch(self):
        """评估是否需要切换监控模式"""
        try:
            current_time = datetime.now()
            
            # 检查是否可以从应急模式恢复
            if self.config.mode == MonitoringMode.EMERGENCY:
                # 检查最近30分钟的风险状态
                recent_alerts = [
                    alert for alert in self.alert_system.alert_history[-20:]
                    if current_time - alert.triggered_at < timedelta(minutes=30)
                    and alert.alert_level in [AlertLevel.CRITICAL, AlertLevel.HIGH]
                ]
                
                if len(recent_alerts) == 0:  # 最近30分钟无高级别预警
                    await self._switch_monitoring_mode(MonitoringMode.ENHANCED)
            
            # 检查是否可以从增强模式恢复到正常模式
            elif self.config.mode == MonitoringMode.ENHANCED:
                # 检查最近60分钟的风险状态
                recent_high_risk_alerts = [
                    alert for alert in self.alert_system.alert_history[-50:]
                    if current_time - alert.triggered_at < timedelta(hours=1)
                    and alert.alert_level == AlertLevel.HIGH
                ]
                
                if len(recent_high_risk_alerts) == 0:  # 最近1小时无高风险预警
                    await self._switch_monitoring_mode(MonitoringMode.NORMAL)
            
        except Exception as e:
            self.logger.error(f"模式切换评估失败: {e}")
    
    async def _system_health_check_loop(self):
        """系统健康检查循环"""
        try:
            while self.is_running:
                # 执行健康检查
                health_status = await self._perform_health_check()
                
                # 记录性能指标
                self.performance_history.append({
                    'timestamp': datetime.now(),
                    'health_status': health_status,
                    'active_portfolios': len(self.monitoring_portfolios),
                    'active_tasks': len(self.monitoring_tasks),
                    'system_metrics': self.system_metrics.copy()
                })
                
                # 等待下次健康检查
                await asyncio.sleep(60)  # 每分钟一次健康检查
                
        except asyncio.CancelledError:
            self.logger.info("健康检查循环已取消")
        except Exception as e:
            self.logger.error(f"健康检查循环异常: {e}")
    
    async def _perform_health_check(self) -> Dict[str, Any]:
        """执行健康检查"""
        try:
            health_status = {
                'coordinator_status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'monitoring_mode': self.config.mode.value,
                'active_portfolios': len(self.monitoring_portfolios),
                'healthy_portfolios': len([s for s in self.monitoring_portfolios.values() if s.is_healthy])
            }
            
            # 检查各组件健康状态
            component_health = await asyncio.gather(
                self.risk_metrics_engine.get_health_status(),
                self.alert_system.get_health_status(),
                return_exceptions=True
            )
            
            health_status['components'] = {
                'risk_metrics_engine': component_health[0] if not isinstance(component_health[0], Exception) else 'error',
                'alert_system': component_health[1] if not isinstance(component_health[1], Exception) else 'error',
                'circuit_breaker_manager': await self.circuit_breaker_manager.get_system_status()
            }
            
            # 评估整体健康状态
            unhealthy_components = sum(1 for comp in health_status['components'].values() 
                                     if isinstance(comp, str) and comp == 'error')
            
            if unhealthy_components > 0:
                health_status['coordinator_status'] = 'degraded'
                
                if unhealthy_components >= 2:
                    health_status['coordinator_status'] = 'unhealthy'
            
            return health_status
            
        except Exception as e:
            self.logger.error(f"健康检查执行失败: {e}")
            return {
                'coordinator_status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    async def _cleanup_expired_monitoring_data(self):
        """清理过期监控数据"""
        try:
            current_time = datetime.now()
            
            # 清理24小时前的预警计数
            for monitoring_state in self.monitoring_portfolios.values():
                if current_time - monitoring_state.last_check_time > timedelta(hours=24):
                    monitoring_state.alert_count_24h = 0
            
            # 清理过期的性能历史
            while (self.performance_history and 
                   current_time - self.performance_history[0]['timestamp'] > timedelta(days=7)):
                self.performance_history.popleft()
            
        except Exception as e:
            self.logger.error(f"清理过期监控数据失败: {e}")
    
    async def _optimize_system_performance(self):
        """优化系统性能"""
        try:
            # 检查是否需要清理缓存
            engine_stats = await self.risk_metrics_engine.get_calculation_statistics()
            
            if engine_stats['cache_size'] > 1000:  # 缓存过大
                await self.risk_metrics_engine.clear_all_caches()
                self.logger.info("风险计算引擎缓存已清理")
            
            # 检查是否需要调整并发数
            if len(self.monitoring_tasks) > self.config.max_concurrent_portfolios:
                self.logger.warning(f"监控任务数量 ({len(self.monitoring_tasks)}) 超过限制 ({self.config.max_concurrent_portfolios})")
                # 可以考虑动态调整或暂停一些任务
            
        except Exception as e:
            self.logger.error(f"系统性能优化失败: {e}")
    
    # 外部接口方法
    
    async def add_portfolio_monitoring(self, portfolio_id: str):
        """添加组合监控"""
        if portfolio_id in self.monitoring_portfolios:
            self.logger.warning(f"组合 {portfolio_id} 已在监控中")
            return
        
        # 创建监控状态
        self.monitoring_portfolios[portfolio_id] = PortfolioMonitoringState(
            portfolio_id=portfolio_id,
            monitoring_start_time=datetime.now(),
            last_check_time=datetime.now()
        )
        
        # 启动监控任务
        if self.is_running:
            semaphore = asyncio.Semaphore(self.config.max_concurrent_portfolios)
            task = asyncio.create_task(
                self._monitor_portfolio_with_semaphore(semaphore, portfolio_id)
            )
            self.monitoring_tasks[portfolio_id] = task
        
        self.logger.info(f"已添加组合监控: {portfolio_id}")
    
    async def remove_portfolio_monitoring(self, portfolio_id: str):
        """移除组合监控"""
        # 停止监控任务
        if portfolio_id in self.monitoring_tasks:
            task = self.monitoring_tasks[portfolio_id]
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            del self.monitoring_tasks[portfolio_id]
        
        # 移除监控状态
        if portfolio_id in self.monitoring_portfolios:
            del self.monitoring_portfolios[portfolio_id]
        
        self.logger.info(f"已移除组合监控: {portfolio_id}")
    
    async def get_monitoring_status(self) -> Dict[str, Any]:
        """获取监控系统状态"""
        try:
            return {
                'system_status': {
                    'is_running': self.is_running,
                    'monitoring_mode': self.config.mode.value,
                    'start_time': self.system_metrics.get('start_time'),
                    'uptime_seconds': (datetime.now() - self.system_metrics['start_time']).total_seconds() if self.system_metrics.get('start_time') else 0
                },
                'portfolio_monitoring': {
                    'total_portfolios': len(self.monitoring_portfolios),
                    'healthy_portfolios': len([s for s in self.monitoring_portfolios.values() if s.is_healthy]),
                    'active_tasks': len(self.monitoring_tasks)
                },
                'system_metrics': self.system_metrics,
                'performance_summary': await self._get_performance_summary(),
                'config': self.config.to_dict()
            }
            
        except Exception as e:
            self.logger.error(f"获取监控状态失败: {e}")
            return {'error': str(e)}
    
    async def _get_performance_summary(self) -> Dict[str, Any]:
        """获取性能汇总"""
        if not self.performance_history:
            return {}
        
        recent_performance = list(self.performance_history)[-20:]  # 最近20条记录
        
        return {
            'average_check_time': self.system_metrics['average_check_time'],
            'total_checks': self.system_metrics['total_checks_performed'],
            'recent_memory_usage': [p['system_metrics']['memory_usage_mb'] for p in recent_performance if 'memory_usage_mb' in p['system_metrics']],
            'recent_cpu_usage': [p['system_metrics']['cpu_usage_pct'] for p in recent_performance if 'cpu_usage_pct' in p['system_metrics']]
        }
    
    async def _get_portfolio_returns_for_monitoring(self, portfolio_id: str) -> Optional[pd.Series]:
        """获取用于监控的组合收益率数据"""
        try:
            # TODO: 从数据服务获取实时收益率数据
            # 这里返回模拟数据用于测试
            
            # 生成最近60天的模拟收益率数据
            np.random.seed(hash(portfolio_id) % 2**32)  # 基于组合ID的可重复随机数
            returns = np.random.normal(0.0008, 0.02, 60)  # 60天数据
            
            dates = pd.date_range(end=datetime.now(), periods=60, freq='D')
            return pd.Series(returns, index=dates)
            
        except Exception as e:
            self.logger.error(f"获取组合收益率失败: {portfolio_id}, {e}")
            return None
    
    async def emergency_shutdown(self, reason: str = "紧急关闭"):
        """紧急关闭监控系统"""
        try:
            self.logger.critical(f"执行监控系统紧急关闭: {reason}")
            
            # 强制开启所有熔断器
            await self.circuit_breaker_manager.force_open_all(reason)
            
            # 切换到维护模式
            await self._switch_monitoring_mode(MonitoringMode.MAINTENANCE)
            
            # 停止监控
            await self.stop_monitoring()
            
            # 创建紧急关闭预警
            emergency_alert = RiskAlert(
                alert_id=f"emergency_shutdown_{int(datetime.now().timestamp())}",
                rule_id="system_emergency_shutdown",
                portfolio_id="SYSTEM",
                alert_level=AlertLevel.CRITICAL,
                message=f"监控系统紧急关闭: {reason}",
                triggered_at=datetime.now(),
                metric_name="system_status",
                current_value=0,  # 系统关闭
                threshold_value=1,  # 正常运行
                status=AlertStatus.ACTIVE,
                metadata={
                    'shutdown_reason': reason,
                    'all_breakers_opened': True,
                    'requires_manual_recovery': True
                }
            )
            
            await self.alert_system.create_alert(emergency_alert)
            
        except Exception as e:
            self.logger.error(f"紧急关闭失败: {e}")
            raise