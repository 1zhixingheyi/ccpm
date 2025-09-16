"""
智能预警系统
基于机器学习的风险预警和异常检测
"""

import asyncio
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Any, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import defaultdict, deque
import json

from L_SERVICE.risk_service.models.risk_models import RiskAlert, AlertLevel, AlertStatus
from L_SERVICE.risk_service.interfaces.alert_interface import IAlertService


class AlertType(Enum):
    """预警类型"""
    THRESHOLD_BREACH = "threshold_breach"
    TREND_ANOMALY = "trend_anomaly"
    VOLATILITY_SPIKE = "volatility_spike"
    CORRELATION_BREAK = "correlation_break"
    DRAWDOWN_ALERT = "drawdown_alert"
    LIQUIDITY_RISK = "liquidity_risk"
    CONCENTRATION_RISK = "concentration_risk"
    MODEL_DRIFT = "model_drift"
    SYSTEM_ANOMALY = "system_anomaly"


class AlertSeverity(Enum):
    """预警严重程度"""
    CRITICAL = "critical"     # 需要立即行动
    HIGH = "high"            # 需要快速响应  
    MEDIUM = "medium"        # 需要关注
    LOW = "low"              # 信息性预警
    INFO = "info"            # 一般信息


@dataclass
class AlertRule:
    """预警规则定义"""
    rule_id: str
    name: str
    description: str
    alert_type: AlertType
    severity: AlertSeverity
    condition: str  # 预警条件表达式
    threshold_value: Optional[float] = None
    window_size: int = 60  # 检查窗口大小
    cooldown_period: int = 300  # 冷却期（秒）
    enabled: bool = True
    auto_resolve: bool = False
    escalation_rules: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'rule_id': self.rule_id,
            'name': self.name,
            'description': self.description,
            'alert_type': self.alert_type.value,
            'severity': self.severity.value,
            'condition': self.condition,
            'threshold_value': self.threshold_value,
            'window_size': self.window_size,
            'cooldown_period': self.cooldown_period,
            'enabled': self.enabled,
            'auto_resolve': self.auto_resolve
        }


@dataclass
class AlertContext:
    """预警上下文信息"""
    portfolio_id: str
    metric_name: str
    current_value: float
    threshold_value: Optional[float]
    historical_values: List[float]
    related_metrics: Dict[str, float]
    market_conditions: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)


class IntelligentAlertSystem(IAlertService):
    """
    智能预警系统
    
    基于机器学习的风险预警系统，支持：
    - 动态阈值调整
    - 异常检测和模式识别
    - 智能预警聚合和去重
    - 自适应预警规则
    - 多维度风险评估
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 预警规则管理
        self.alert_rules: Dict[str, AlertRule] = {}
        self.active_alerts: Dict[str, RiskAlert] = {}
        
        # 历史数据和模式识别
        self.metric_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.alert_history: List[RiskAlert] = []
        
        # 动态阈值管理
        self.dynamic_thresholds: Dict[str, Dict[str, float]] = defaultdict(dict)
        self.threshold_adjustment_history: List[Dict[str, Any]] = []
        
        # 预警聚合和去重
        self.alert_clusters: Dict[str, List[str]] = {}
        self.suppressed_alerts: Dict[str, datetime] = {}
        
        # 机器学习模型（简化实现）
        self.anomaly_detectors: Dict[str, Any] = {}
        self.pattern_models: Dict[str, Any] = {}
        
        # 系统配置
        self.config = {
            'max_active_alerts': 100,
            'history_retention_days': 30,
            'dynamic_threshold_learning_period': 60,
            'anomaly_detection_sensitivity': 0.95,
            'alert_suppression_window': 300,  # 5分钟
            'escalation_check_interval': 60   # 1分钟
        }
        
        # 初始化默认预警规则
        self._initialize_default_rules()
    
    def _initialize_default_rules(self):
        """初始化默认预警规则"""
        default_rules = [
            AlertRule(
                rule_id="var_breach_critical",
                name="VaR临界突破",
                description="VaR值超过临界阈值",
                alert_type=AlertType.THRESHOLD_BREACH,
                severity=AlertSeverity.CRITICAL,
                condition="var_95 > -0.05",  # VaR超过5%
                threshold_value=-0.05,
                window_size=1,
                cooldown_period=600
            ),
            AlertRule(
                rule_id="volatility_spike",
                name="波动率异常飙升",
                description="波动率突然大幅上升",
                alert_type=AlertType.VOLATILITY_SPIKE,
                severity=AlertSeverity.HIGH,
                condition="volatility > historical_mean + 2 * historical_std",
                window_size=20,
                cooldown_period=300
            ),
            AlertRule(
                rule_id="drawdown_warning",
                name="回撤预警",
                description="当前回撤超过历史分位数",
                alert_type=AlertType.DRAWDOWN_ALERT,
                severity=AlertSeverity.MEDIUM,
                condition="current_drawdown < -0.10",  # 回撤超过10%
                threshold_value=-0.10,
                window_size=1,
                cooldown_period=1800
            ),
            AlertRule(
                rule_id="correlation_break",
                name="相关性结构突变",
                description="资产间相关性结构发生异常变化",
                alert_type=AlertType.CORRELATION_BREAK,
                severity=AlertSeverity.MEDIUM,
                condition="correlation_change > 0.3",
                threshold_value=0.3,
                window_size=5,
                cooldown_period=600
            )
        ]
        
        for rule in default_rules:
            self.alert_rules[rule.rule_id] = rule
    
    async def check_risk_alerts(self,
                              portfolio_id: str,
                              risk_metrics: Dict[str, Any],
                              market_data: Optional[Dict[str, Any]] = None) -> List[RiskAlert]:
        """
        检查风险预警
        
        Args:
            portfolio_id: 组合ID
            risk_metrics: 当前风险指标
            market_data: 市场数据上下文
            
        Returns:
            触发的预警列表
        """
        try:
            triggered_alerts = []
            current_time = datetime.now()
            
            # 更新指标历史
            self._update_metric_history(portfolio_id, risk_metrics)
            
            # 遍历所有启用的预警规则
            for rule_id, rule in self.alert_rules.items():
                if not rule.enabled:
                    continue
                
                # 检查冷却期
                if self._is_in_cooldown(rule_id, current_time):
                    continue
                
                # 准备预警上下文
                alert_context = self._prepare_alert_context(
                    portfolio_id, rule, risk_metrics, market_data
                )
                
                # 检查预警条件
                if await self._evaluate_alert_condition(rule, alert_context):
                    alert = await self._create_alert(rule, alert_context)
                    
                    # 检查是否需要聚合或去重
                    if not self._should_suppress_alert(alert):
                        triggered_alerts.append(alert)
                        
                        # 添加到活跃预警
                        self.active_alerts[alert.alert_id] = alert
                        
                        # 记录到历史
                        self.alert_history.append(alert)
                        
                        # 更新冷却期
                        self.suppressed_alerts[rule_id] = current_time
            
            # 检查预警升级
            await self._check_alert_escalation()
            
            # 清理过期预警
            await self._cleanup_expired_alerts()
            
            return triggered_alerts
            
        except Exception as e:
            self.logger.error(f"风险预警检查失败: {e}")
            raise
    
    def _update_metric_history(self, portfolio_id: str, metrics: Dict[str, Any]):
        """更新指标历史数据"""
        timestamp = datetime.now()
        
        for metric_name, value in metrics.items():
            if isinstance(value, (int, float)):
                key = f"{portfolio_id}_{metric_name}"
                self.metric_history[key].append({
                    'timestamp': timestamp,
                    'value': value
                })
    
    def _prepare_alert_context(self,
                             portfolio_id: str,
                             rule: AlertRule,
                             current_metrics: Dict[str, Any],
                             market_data: Optional[Dict[str, Any]]) -> AlertContext:
        """准备预警上下文"""
        # 获取相关指标的当前值
        metric_name = self._extract_metric_name(rule.condition)
        current_value = current_metrics.get(metric_name, 0)
        
        # 获取历史值
        history_key = f"{portfolio_id}_{metric_name}"
        historical_data = list(self.metric_history.get(history_key, []))
        historical_values = [h['value'] for h in historical_data[-rule.window_size:]]
        
        return AlertContext(
            portfolio_id=portfolio_id,
            metric_name=metric_name,
            current_value=current_value,
            threshold_value=rule.threshold_value,
            historical_values=historical_values,
            related_metrics=current_metrics,
            market_conditions=market_data or {}
        )
    
    def _extract_metric_name(self, condition: str) -> str:
        """从条件表达式中提取主要指标名"""
        # 简化实现，实际应该使用更sophisticated的解析
        if 'var_95' in condition:
            return 'max_var_95'
        elif 'volatility' in condition:
            return 'average_volatility'
        elif 'drawdown' in condition:
            return 'current_drawdown'
        elif 'correlation' in condition:
            return 'max_correlation_pearson'
        else:
            # 尝试从condition中提取第一个单词
            words = condition.split()
            return words[0] if words else 'unknown_metric'
    
    async def _evaluate_alert_condition(self, rule: AlertRule, context: AlertContext) -> bool:
        """评估预警条件"""
        try:
            # 根据预警类型进行不同的条件检查
            if rule.alert_type == AlertType.THRESHOLD_BREACH:
                return self._check_threshold_condition(rule, context)
            elif rule.alert_type == AlertType.TREND_ANOMALY:
                return await self._check_trend_anomaly(rule, context)
            elif rule.alert_type == AlertType.VOLATILITY_SPIKE:
                return self._check_volatility_spike(rule, context)
            elif rule.alert_type == AlertType.CORRELATION_BREAK:
                return self._check_correlation_break(rule, context)
            elif rule.alert_type == AlertType.DRAWDOWN_ALERT:
                return self._check_drawdown_condition(rule, context)
            else:
                # 通用条件评估
                return self._evaluate_generic_condition(rule.condition, context)
                
        except Exception as e:
            self.logger.error(f"预警条件评估失败 ({rule.rule_id}): {e}")
            return False
    
    def _check_threshold_condition(self, rule: AlertRule, context: AlertContext) -> bool:
        """检查阈值突破条件"""
        if rule.threshold_value is None:
            return False
        
        current_value = context.current_value
        threshold = rule.threshold_value
        
        # 根据条件类型检查
        if '>' in rule.condition:
            return current_value > threshold
        elif '<' in rule.condition:
            return current_value < threshold
        elif '>=' in rule.condition:
            return current_value >= threshold
        elif '<=' in rule.condition:
            return current_value <= threshold
        
        return False
    
    def _check_volatility_spike(self, rule: AlertRule, context: AlertContext) -> bool:
        """检查波动率异常飙升"""
        if not context.historical_values or len(context.historical_values) < 20:
            return False
        
        historical_array = np.array(context.historical_values)
        historical_mean = np.mean(historical_array)
        historical_std = np.std(historical_array)
        
        # 检查当前值是否超过历史均值+2倍标准差
        spike_threshold = historical_mean + 2 * historical_std
        return context.current_value > spike_threshold
    
    def _check_correlation_break(self, rule: AlertRule, context: AlertContext) -> bool:
        """检查相关性结构突变"""
        if not context.historical_values or len(context.historical_values) < 10:
            return False
        
        # 计算相关性变化
        if len(context.historical_values) >= 2:
            recent_avg = np.mean(context.historical_values[-5:])
            older_avg = np.mean(context.historical_values[-10:-5]) if len(context.historical_values) >= 10 else recent_avg
            
            correlation_change = abs(recent_avg - older_avg)
            return correlation_change > (rule.threshold_value or 0.3)
        
        return False
    
    def _check_drawdown_condition(self, rule: AlertRule, context: AlertContext) -> bool:
        """检查回撤预警条件"""
        current_drawdown = context.current_value
        threshold = rule.threshold_value or -0.10
        
        return current_drawdown < threshold
    
    async def _check_trend_anomaly(self, rule: AlertRule, context: AlertContext) -> bool:
        """检查趋势异常（使用简化的异常检测）"""
        if not context.historical_values or len(context.historical_values) < 30:
            return False
        
        try:
            # 简化的异常检测：使用IQR方法
            historical_array = np.array(context.historical_values)
            q25, q75 = np.percentile(historical_array, [25, 75])
            iqr = q75 - q25
            
            # 异常值定义：超出1.5*IQR的范围
            lower_bound = q25 - 1.5 * iqr
            upper_bound = q75 + 1.5 * iqr
            
            return context.current_value < lower_bound or context.current_value > upper_bound
            
        except Exception as e:
            self.logger.error(f"趋势异常检测失败: {e}")
            return False
    
    def _evaluate_generic_condition(self, condition: str, context: AlertContext) -> bool:
        """评估通用条件表达式"""
        try:
            # 构建安全的评估环境
            safe_dict = {
                'current_value': context.current_value,
                'threshold_value': context.threshold_value,
                'historical_mean': np.mean(context.historical_values) if context.historical_values else 0,
                'historical_std': np.std(context.historical_values) if context.historical_values else 0,
                'min': min(context.historical_values) if context.historical_values else 0,
                'max': max(context.historical_values) if context.historical_values else 0,
                'abs': abs,
                'np': np
            }
            
            # 添加相关指标
            safe_dict.update(context.related_metrics)
            
            # 安全评估条件
            return eval(condition, {"__builtins__": {}}, safe_dict)
            
        except Exception as e:
            self.logger.warning(f"条件评估失败 ({condition}): {e}")
            return False
    
    async def _create_alert(self, rule: AlertRule, context: AlertContext) -> RiskAlert:
        """创建预警对象"""
        alert_id = f"{rule.rule_id}_{context.portfolio_id}_{int(datetime.now().timestamp())}"
        
        # 生成详细描述
        description = await self._generate_alert_description(rule, context)
        
        # 计算预警级别
        alert_level = self._map_severity_to_level(rule.severity)
        
        # 创建预警
        alert = RiskAlert(
            alert_id=alert_id,
            rule_id=rule.rule_id,
            portfolio_id=context.portfolio_id,
            alert_level=alert_level,
            message=f"{rule.name}: {description}",
            triggered_at=datetime.now(),
            metric_name=context.metric_name,
            current_value=context.current_value,
            threshold_value=context.threshold_value,
            status=AlertStatus.ACTIVE,
            metadata={
                'rule_name': rule.name,
                'alert_type': rule.alert_type.value,
                'severity': rule.severity.value,
                'context': {
                    'historical_values_count': len(context.historical_values),
                    'related_metrics': context.related_metrics,
                    'market_conditions': context.market_conditions
                }
            }
        )
        
        return alert
    
    async def _generate_alert_description(self, rule: AlertRule, context: AlertContext) -> str:
        """生成预警详细描述"""
        try:
            # 基础描述
            base_desc = f"指标 {context.metric_name} 当前值为 {context.current_value:.4f}"
            
            # 添加阈值信息
            if context.threshold_value is not None:
                base_desc += f"，超过阈值 {context.threshold_value:.4f}"
            
            # 添加历史上下文
            if context.historical_values:
                historical_mean = np.mean(context.historical_values)
                historical_std = np.std(context.historical_values)
                z_score = (context.current_value - historical_mean) / historical_std if historical_std > 0 else 0
                base_desc += f"，相对历史均值的Z分数为 {z_score:.2f}"
            
            # 添加预警类型特定信息
            if rule.alert_type == AlertType.VOLATILITY_SPIKE:
                base_desc += "，波动率出现异常飙升"
            elif rule.alert_type == AlertType.DRAWDOWN_ALERT:
                base_desc += "，组合处于显著回撤状态"
            elif rule.alert_type == AlertType.CORRELATION_BREAK:
                base_desc += "，资产相关性结构发生突变"
            
            return base_desc
            
        except Exception as e:
            self.logger.error(f"预警描述生成失败: {e}")
            return f"{rule.name} 触发"
    
    def _map_severity_to_level(self, severity: AlertSeverity) -> AlertLevel:
        """将严重程度映射到预警级别"""
        mapping = {
            AlertSeverity.CRITICAL: AlertLevel.CRITICAL,
            AlertSeverity.HIGH: AlertLevel.HIGH,
            AlertSeverity.MEDIUM: AlertLevel.MEDIUM,
            AlertSeverity.LOW: AlertLevel.LOW,
            AlertSeverity.INFO: AlertLevel.INFO
        }
        return mapping.get(severity, AlertLevel.MEDIUM)
    
    def _is_in_cooldown(self, rule_id: str, current_time: datetime) -> bool:
        """检查预警规则是否在冷却期"""
        if rule_id not in self.suppressed_alerts:
            return False
        
        last_alert_time = self.suppressed_alerts[rule_id]
        rule = self.alert_rules.get(rule_id)
        if rule is None:
            return False
        
        cooldown_duration = timedelta(seconds=rule.cooldown_period)
        return current_time - last_alert_time < cooldown_duration
    
    def _should_suppress_alert(self, alert: RiskAlert) -> bool:
        """检查是否应该抑制预警（去重逻辑）"""
        # 检查相似的活跃预警
        for active_alert in self.active_alerts.values():
            if (active_alert.portfolio_id == alert.portfolio_id and
                active_alert.metric_name == alert.metric_name and
                active_alert.alert_level == alert.alert_level and
                active_alert.status == AlertStatus.ACTIVE):
                
                # 如果存在相似的活跃预警，抑制新预警
                time_diff = alert.triggered_at - active_alert.triggered_at
                if time_diff.total_seconds() < self.config['alert_suppression_window']:
                    return True
        
        return False
    
    async def _check_alert_escalation(self):
        """检查预警升级"""
        current_time = datetime.now()
        
        for alert in self.active_alerts.values():
            if alert.status != AlertStatus.ACTIVE:
                continue
            
            # 检查是否需要升级
            time_since_trigger = current_time - alert.triggered_at
            
            # 查找预警规则的升级配置
            rule = self.alert_rules.get(alert.rule_id)
            if rule and rule.escalation_rules:
                for escalation_rule in rule.escalation_rules:
                    escalation_time = escalation_rule.get('time_threshold', 1800)  # 默认30分钟
                    
                    if time_since_trigger.total_seconds() > escalation_time:
                        await self._escalate_alert(alert, escalation_rule)
    
    async def _escalate_alert(self, alert: RiskAlert, escalation_rule: Dict[str, Any]):
        """升级预警"""
        try:
            # 更新预警级别
            new_level = AlertLevel(escalation_rule.get('new_level', alert.alert_level.value))
            alert.alert_level = new_level
            
            # 更新消息
            escalation_message = escalation_rule.get('message', '预警已升级')
            alert.message += f" [升级: {escalation_message}]"
            
            # 记录升级
            if 'escalation_history' not in alert.metadata:
                alert.metadata['escalation_history'] = []
            
            alert.metadata['escalation_history'].append({
                'timestamp': datetime.now().isoformat(),
                'previous_level': alert.alert_level.value,
                'new_level': new_level.value,
                'escalation_reason': escalation_message
            })
            
            self.logger.warning(f"预警升级: {alert.alert_id} -> {new_level.value}")
            
        except Exception as e:
            self.logger.error(f"预警升级失败: {e}")
    
    async def _cleanup_expired_alerts(self):
        """清理过期预警"""
        current_time = datetime.now()
        expired_threshold = timedelta(days=self.config['history_retention_days'])
        
        # 清理活跃预警中的过期项
        expired_alerts = []
        for alert_id, alert in self.active_alerts.items():
            if current_time - alert.triggered_at > expired_threshold:
                expired_alerts.append(alert_id)
        
        for alert_id in expired_alerts:
            del self.active_alerts[alert_id]
        
        # 清理历史记录（保留最近的记录）
        if len(self.alert_history) > 1000:  # 保留最近1000条记录
            self.alert_history = self.alert_history[-1000:]
        
        # 清理冷却期记录
        expired_suppressions = []
        for rule_id, suppress_time in self.suppressed_alerts.items():
            rule = self.alert_rules.get(rule_id)
            if rule and current_time - suppress_time > timedelta(seconds=rule.cooldown_period * 2):
                expired_suppressions.append(rule_id)
        
        for rule_id in expired_suppressions:
            del self.suppressed_alerts[rule_id]
    
    async def update_dynamic_thresholds(self, portfolio_id: str, learning_data: Dict[str, List[float]]):
        """更新动态阈值"""
        try:
            for metric_name, values in learning_data.items():
                if len(values) < 30:  # 需要足够的数据进行学习
                    continue
                
                values_array = np.array(values)
                
                # 计算统计特征
                mean_val = np.mean(values_array)
                std_val = np.std(values_array)
                
                # 计算动态阈值（基于分位数）
                percentiles = np.percentile(values_array, [5, 25, 75, 95])
                
                threshold_key = f"{portfolio_id}_{metric_name}"
                self.dynamic_thresholds[threshold_key] = {
                    'mean': mean_val,
                    'std': std_val,
                    'lower_critical': percentiles[0],  # 5%分位数
                    'lower_warning': percentiles[1],   # 25%分位数
                    'upper_warning': percentiles[2],   # 75%分位数
                    'upper_critical': percentiles[3],  # 95%分位数
                    'last_updated': datetime.now(),
                    'sample_size': len(values)
                }
                
                # 记录调整历史
                self.threshold_adjustment_history.append({
                    'timestamp': datetime.now(),
                    'portfolio_id': portfolio_id,
                    'metric_name': metric_name,
                    'previous_thresholds': self.dynamic_thresholds.get(threshold_key, {}),
                    'new_thresholds': self.dynamic_thresholds[threshold_key]
                })
            
            self.logger.info(f"已更新组合 {portfolio_id} 的动态阈值")
            
        except Exception as e:
            self.logger.error(f"动态阈值更新失败: {e}")
            raise
    
    # 实现IAlertService接口方法
    
    async def create_alert(self, alert: RiskAlert) -> str:
        """创建预警"""
        alert_id = alert.alert_id or f"manual_{int(datetime.now().timestamp())}"
        alert.alert_id = alert_id
        
        self.active_alerts[alert_id] = alert
        self.alert_history.append(alert)
        
        self.logger.info(f"手动创建预警: {alert_id}")
        return alert_id
    
    async def get_alert(self, alert_id: str) -> Optional[RiskAlert]:
        """获取预警详情"""
        return self.active_alerts.get(alert_id)
    
    async def update_alert_status(self, alert_id: str, status: AlertStatus) -> bool:
        """更新预警状态"""
        if alert_id not in self.active_alerts:
            return False
        
        alert = self.active_alerts[alert_id]
        old_status = alert.status
        alert.status = status
        
        if status == AlertStatus.RESOLVED:
            alert.resolved_at = datetime.now()
        
        # 记录状态变更
        if 'status_history' not in alert.metadata:
            alert.metadata['status_history'] = []
        
        alert.metadata['status_history'].append({
            'timestamp': datetime.now().isoformat(),
            'from_status': old_status.value,
            'to_status': status.value
        })
        
        self.logger.info(f"预警状态更新: {alert_id} {old_status.value} -> {status.value}")
        return True
    
    async def get_active_alerts(self, 
                              portfolio_id: Optional[str] = None,
                              alert_level: Optional[AlertLevel] = None) -> List[RiskAlert]:
        """获取活跃预警列表"""
        alerts = list(self.active_alerts.values())
        
        # 过滤条件
        if portfolio_id:
            alerts = [a for a in alerts if a.portfolio_id == portfolio_id]
        
        if alert_level:
            alerts = [a for a in alerts if a.alert_level == alert_level]
        
        # 只返回活跃状态的预警
        alerts = [a for a in alerts if a.status == AlertStatus.ACTIVE]
        
        # 按时间倒序排列
        alerts.sort(key=lambda x: x.triggered_at, reverse=True)
        
        return alerts
    
    async def resolve_alert(self, alert_id: str, resolution_note: Optional[str] = None) -> bool:
        """解决预警"""
        success = await self.update_alert_status(alert_id, AlertStatus.RESOLVED)
        
        if success and resolution_note:
            alert = self.active_alerts[alert_id]
            if 'resolution_notes' not in alert.metadata:
                alert.metadata['resolution_notes'] = []
            alert.metadata['resolution_notes'].append({
                'timestamp': datetime.now().isoformat(),
                'note': resolution_note
            })
        
        return success
    
    async def acknowledge_alert(self, alert_id: str, acknowledged_by: str) -> bool:
        """确认预警"""
        if alert_id not in self.active_alerts:
            return False
        
        alert = self.active_alerts[alert_id]
        alert.acknowledged_at = datetime.now()
        
        # 记录确认信息
        alert.metadata['acknowledged_by'] = acknowledged_by
        alert.metadata['acknowledgment_time'] = datetime.now().isoformat()
        
        return True
    
    # 高级功能方法
    
    async def add_custom_rule(self, rule: AlertRule):
        """添加自定义预警规则"""
        self.alert_rules[rule.rule_id] = rule
        self.logger.info(f"添加自定义预警规则: {rule.rule_id}")
    
    async def remove_rule(self, rule_id: str) -> bool:
        """删除预警规则"""
        if rule_id in self.alert_rules:
            del self.alert_rules[rule_id]
            self.logger.info(f"删除预警规则: {rule_id}")
            return True
        return False
    
    async def enable_rule(self, rule_id: str) -> bool:
        """启用预警规则"""
        if rule_id in self.alert_rules:
            self.alert_rules[rule_id].enabled = True
            return True
        return False
    
    async def disable_rule(self, rule_id: str) -> bool:
        """禁用预警规则"""
        if rule_id in self.alert_rules:
            self.alert_rules[rule_id].enabled = False
            return True
        return False
    
    async def get_alert_statistics(self, 
                                 portfolio_id: Optional[str] = None,
                                 days: int = 7) -> Dict[str, Any]:
        """获取预警统计信息"""
        try:
            cutoff_time = datetime.now() - timedelta(days=days)
            
            # 过滤最近的预警
            recent_alerts = [
                a for a in self.alert_history 
                if a.triggered_at > cutoff_time and (portfolio_id is None or a.portfolio_id == portfolio_id)
            ]
            
            if not recent_alerts:
                return {
                    'period_days': days,
                    'total_alerts': 0,
                    'portfolio_filter': portfolio_id
                }
            
            # 统计分析
            alert_counts_by_level = defaultdict(int)
            alert_counts_by_type = defaultdict(int)
            resolution_times = []
            
            for alert in recent_alerts:
                alert_counts_by_level[alert.alert_level.value] += 1
                
                # 从元数据获取预警类型
                alert_type = alert.metadata.get('alert_type', 'unknown')
                alert_counts_by_type[alert_type] += 1
                
                # 计算解决时间
                if alert.status == AlertStatus.RESOLVED and alert.resolved_at:
                    resolution_time = (alert.resolved_at - alert.triggered_at).total_seconds()
                    resolution_times.append(resolution_time)
            
            stats = {
                'period_days': days,
                'total_alerts': len(recent_alerts),
                'portfolio_filter': portfolio_id,
                'alerts_by_level': dict(alert_counts_by_level),
                'alerts_by_type': dict(alert_counts_by_type),
                'resolution_statistics': {}
            }
            
            if resolution_times:
                stats['resolution_statistics'] = {
                    'average_resolution_time_seconds': float(np.mean(resolution_times)),
                    'median_resolution_time_seconds': float(np.median(resolution_times)),
                    'resolved_alerts_count': len(resolution_times),
                    'resolution_rate_pct': len(resolution_times) / len(recent_alerts) * 100
                }
            
            return stats
            
        except Exception as e:
            self.logger.error(f"预警统计计算失败: {e}")
            raise
    
    async def export_alert_report(self, 
                                portfolio_id: Optional[str] = None,
                                start_date: Optional[datetime] = None,
                                end_date: Optional[datetime] = None) -> Dict[str, Any]:
        """导出预警报告"""
        try:
            # 设置时间范围
            if end_date is None:
                end_date = datetime.now()
            if start_date is None:
                start_date = end_date - timedelta(days=30)
            
            # 过滤预警
            filtered_alerts = [
                a for a in self.alert_history
                if (start_date <= a.triggered_at <= end_date and
                    (portfolio_id is None or a.portfolio_id == portfolio_id))
            ]
            
            # 生成报告
            report = {
                'report_metadata': {
                    'generation_time': datetime.now().isoformat(),
                    'period_start': start_date.isoformat(),
                    'period_end': end_date.isoformat(),
                    'portfolio_filter': portfolio_id,
                    'total_alerts': len(filtered_alerts)
                },
                'alert_summary': await self._generate_alert_summary(filtered_alerts),
                'alert_details': [alert.to_dict() for alert in filtered_alerts],
                'rule_performance': await self._analyze_rule_performance(filtered_alerts),
                'recommendations': await self._generate_system_recommendations(filtered_alerts)
            }
            
            return report
            
        except Exception as e:
            self.logger.error(f"预警报告导出失败: {e}")
            raise
    
    async def _generate_alert_summary(self, alerts: List[RiskAlert]) -> Dict[str, Any]:
        """生成预警汇总"""
        if not alerts:
            return {'no_alerts': True}
        
        # 按级别统计
        level_counts = defaultdict(int)
        for alert in alerts:
            level_counts[alert.alert_level.value] += 1
        
        # 按状态统计
        status_counts = defaultdict(int)
        for alert in alerts:
            status_counts[alert.status.value] += 1
        
        # 解决率统计
        resolved_count = len([a for a in alerts if a.status == AlertStatus.RESOLVED])
        resolution_rate = resolved_count / len(alerts) * 100 if alerts else 0
        
        return {
            'alerts_by_level': dict(level_counts),
            'alerts_by_status': dict(status_counts),
            'resolution_rate_pct': resolution_rate,
            'most_common_alert_type': max(
                [alert.metadata.get('alert_type', 'unknown') for alert in alerts],
                key=lambda x: [alert.metadata.get('alert_type', 'unknown') for alert in alerts].count(x)
            ) if alerts else None
        }
    
    async def _analyze_rule_performance(self, alerts: List[RiskAlert]) -> Dict[str, Any]:
        """分析预警规则性能"""
        rule_stats = defaultdict(lambda: {'triggered': 0, 'resolved': 0, 'false_positives': 0})
        
        for alert in alerts:
            rule_id = alert.rule_id
            rule_stats[rule_id]['triggered'] += 1
            
            if alert.status == AlertStatus.RESOLVED:
                rule_stats[rule_id]['resolved'] += 1
            elif alert.status == AlertStatus.FALSE_POSITIVE:
                rule_stats[rule_id]['false_positives'] += 1
        
        # 计算规则效率指标
        rule_performance = {}
        for rule_id, stats in rule_stats.items():
            total = stats['triggered']
            if total > 0:
                rule_performance[rule_id] = {
                    'trigger_count': total,
                    'resolution_rate': stats['resolved'] / total,
                    'false_positive_rate': stats['false_positives'] / total,
                    'effectiveness_score': (stats['resolved'] - stats['false_positives']) / total
                }
        
        return rule_performance
    
    async def _generate_system_recommendations(self, alerts: List[RiskAlert]) -> List[str]:
        """生成系统改进建议"""
        recommendations = []
        
        if not alerts:
            recommendations.append("预警系统运行正常，无异常预警")
            return recommendations
        
        # 分析预警模式
        critical_count = len([a for a in alerts if a.alert_level == AlertLevel.CRITICAL])
        high_count = len([a for a in alerts if a.alert_level == AlertLevel.HIGH])
        total_count = len(alerts)
        
        if critical_count / total_count > 0.3:
            recommendations.append("临界预警比例较高，建议检查系统风险管理参数")
        
        if high_count / total_count > 0.5:
            recommendations.append("高级预警频繁，建议优化预警阈值设置")
        
        # 检查解决率
        resolved_count = len([a for a in alerts if a.status == AlertStatus.RESOLVED])
        if resolved_count / total_count < 0.7:
            recommendations.append("预警解决率偏低，建议加强预警处理流程")
        
        return recommendations
    
    async def get_health_status(self) -> Dict[str, Any]:
        """获取系统健康状态"""
        return {
            'status': 'healthy',
            'active_alerts_count': len(self.active_alerts),
            'total_rules_count': len(self.alert_rules),
            'enabled_rules_count': len([r for r in self.alert_rules.values() if r.enabled]),
            'recent_alert_rate': len([a for a in self.alert_history[-100:] 
                                    if datetime.now() - a.triggered_at < timedelta(hours=24)]),
            'cache_statistics': {
                'metric_history_size': sum(len(h) for h in self.metric_history.values()),
                'dynamic_thresholds_count': len(self.dynamic_thresholds),
                'threshold_adjustment_count': len(self.threshold_adjustment_history)
            }
        }