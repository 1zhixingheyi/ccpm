"""
QMT连接监控器 - Phase 4-5稳定性增强组件

Version: v1.0 - 多专家审核改进版  
Created: 2025-08-31
Purpose: 加强QMT连接稳定性和异常恢复机制

Description:
    QMT连接监控器，提供以下功能：
    - 实时连接状态监控
    - 智能重连机制（指数退避）
    - 连接健康度评估
    - 异常情况自动恢复
    - 连接质量统计分析
    - 告警通知机制

Architecture: 五层架构 - L_SERVICE/monitoring
Dependencies: 
    - QMT实时交易客户端 (L_ADAPTER)
    - 缓存管理器 (L_SERVICE)
    - 风险控制系统 (L_SERVICE)
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from enum import Enum
from dataclasses import dataclass, field
import time
import random
from collections import deque, defaultdict

from pydantic import BaseModel

# 连接状态枚举
class ConnectionStatus(str, Enum):
    """连接状态"""
    CONNECTED = "connected"         # 已连接
    DISCONNECTED = "disconnected"   # 已断开
    CONNECTING = "connecting"       # 连接中
    RECONNECTING = "reconnecting"   # 重连中
    FAILED = "failed"              # 连接失败
    DEGRADED = "degraded"          # 连接降级

class HealthLevel(str, Enum):
    """健康等级"""
    EXCELLENT = "excellent"    # 优秀 (>95%)
    GOOD = "good"             # 良好 (85-95%)
    FAIR = "fair"             # 一般 (70-85%)
    POOR = "poor"             # 较差 (50-70%)
    CRITICAL = "critical"     # 严重 (<50%)

class AlertSeverity(str, Enum):
    """告警严重程度"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

@dataclass
class ConnectionMetrics:
    """连接指标"""
    total_connections: int = 0
    successful_connections: int = 0
    failed_connections: int = 0
    reconnection_attempts: int = 0
    total_uptime_seconds: float = 0
    total_downtime_seconds: float = 0
    avg_response_time_ms: float = 0
    max_response_time_ms: float = 0
    last_successful_ping: Optional[datetime] = None
    
    @property
    def success_rate(self) -> float:
        """连接成功率"""
        if self.total_connections == 0:
            return 0.0
        return self.successful_connections / self.total_connections
    
    @property
    def uptime_percentage(self) -> float:
        """在线时间百分比"""
        total_time = self.total_uptime_seconds + self.total_downtime_seconds
        if total_time == 0:
            return 0.0
        return (self.total_uptime_seconds / total_time) * 100

@dataclass
class ConnectionEvent:
    """连接事件"""
    timestamp: datetime
    event_type: str  # connect, disconnect, reconnect, ping_success, ping_fail
    status: ConnectionStatus
    details: str
    response_time_ms: Optional[float] = None

class ConnectionAlert(BaseModel):
    """连接告警"""
    alert_id: str
    severity: AlertSeverity
    title: str
    message: str
    timestamp: datetime
    resolved: bool = False
    
class ReconnectionStrategy:
    """重连策略"""
    
    def __init__(
        self,
        initial_delay: float = 1.0,
        max_delay: float = 300.0,
        backoff_multiplier: float = 2.0,
        max_attempts: int = 20,
        jitter: bool = True
    ):
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.backoff_multiplier = backoff_multiplier
        self.max_attempts = max_attempts
        self.jitter = jitter
        self.current_attempt = 0
    
    def get_next_delay(self) -> float:
        """获取下次重连延迟时间"""
        if self.current_attempt >= self.max_attempts:
            return -1  # 达到最大重试次数
        
        # 指数退避算法
        delay = min(
            self.initial_delay * (self.backoff_multiplier ** self.current_attempt),
            self.max_delay
        )
        
        # 添加抖动避免雷群效应
        if self.jitter:
            delay = delay * (0.5 + random.random() * 0.5)
        
        self.current_attempt += 1
        return delay
    
    def reset(self):
        """重置重连策略"""
        self.current_attempt = 0

class QMTConnectionMonitor:
    """QMT连接监控器"""
    
    def __init__(self, qmt_client, account_id: str = "8886163456"):
        """初始化连接监控器"""
        self.qmt_client = qmt_client
        self.account_id = account_id
        self.logger = logging.getLogger(f"{__name__}.QMTConnectionMonitor")
        
        # 连接状态
        self.current_status = ConnectionStatus.DISCONNECTED
        self.last_status_change = datetime.now()
        self.connection_start_time: Optional[datetime] = None
        
        # 监控配置
        self.ping_interval = 30.0  # 心跳间隔30秒
        self.ping_timeout = 10.0   # 心跳超时10秒
        self.health_check_interval = 60.0  # 健康检查间隔1分钟
        
        # 重连策略
        self.reconnection_strategy = ReconnectionStrategy()
        
        # 统计数据
        self.metrics = ConnectionMetrics()
        self.event_history: deque = deque(maxlen=1000)  # 保留最近1000个事件
        self.response_times: deque = deque(maxlen=100)  # 保留最近100次响应时间
        
        # 告警系统
        self.active_alerts: Dict[str, ConnectionAlert] = {}
        self.alert_callbacks: List[Callable] = []
        
        # 监控任务
        self.monitoring_tasks: List[asyncio.Task] = []
        self.is_monitoring = False
        
        self.logger.info(f"QMT连接监控器初始化完成 - 账户: {account_id}")
    
    async def start_monitoring(self) -> bool:
        """启动连接监控"""
        try:
            if self.is_monitoring:
                self.logger.warning("监控已经在运行中")
                return True
            
            self.is_monitoring = True
            
            # 启动监控任务
            tasks = [
                asyncio.create_task(self._ping_monitor()),
                asyncio.create_task(self._health_monitor()),
                asyncio.create_task(self._connection_recovery_monitor())
            ]
            
            self.monitoring_tasks.extend(tasks)
            
            self.logger.info("QMT连接监控已启动")
            return True
            
        except Exception as e:
            self.logger.error(f"启动连接监控失败: {e}")
            self.is_monitoring = False
            return False
    
    async def stop_monitoring(self):
        """停止连接监控"""
        try:
            self.is_monitoring = False
            
            # 取消所有监控任务
            for task in self.monitoring_tasks:
                if not task.done():
                    task.cancel()
            
            await asyncio.gather(*self.monitoring_tasks, return_exceptions=True)
            self.monitoring_tasks.clear()
            
            self.logger.info("QMT连接监控已停止")
            
        except Exception as e:
            self.logger.error(f"停止连接监控失败: {e}")
    
    async def _ping_monitor(self):
        """心跳监控任务"""
        while self.is_monitoring:
            try:
                await self._perform_ping()
                await asyncio.sleep(self.ping_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"心跳监控异常: {e}")
                await asyncio.sleep(5.0)  # 异常时短暂等待
    
    async def _perform_ping(self):
        """执行心跳检查"""
        start_time = time.time()
        
        try:
            # 尝试调用QMT健康检查
            result = await asyncio.wait_for(
                self.qmt_client.health_check(),
                timeout=self.ping_timeout
            )
            
            end_time = time.time()
            response_time_ms = (end_time - start_time) * 1000
            
            if result.success:
                await self._handle_ping_success(response_time_ms)
            else:
                await self._handle_ping_failure("健康检查返回失败")
                
        except asyncio.TimeoutError:
            await self._handle_ping_failure("心跳超时")
        except Exception as e:
            await self._handle_ping_failure(f"心跳异常: {e}")
    
    async def _handle_ping_success(self, response_time_ms: float):
        """处理心跳成功"""
        self.metrics.last_successful_ping = datetime.now()
        self.response_times.append(response_time_ms)
        
        # 更新响应时间统计
        if response_time_ms > self.metrics.max_response_time_ms:
            self.metrics.max_response_time_ms = response_time_ms
        
        if len(self.response_times) > 0:
            self.metrics.avg_response_time_ms = sum(self.response_times) / len(self.response_times)
        
        # 如果之前是断开状态，现在恢复连接
        if self.current_status != ConnectionStatus.CONNECTED:
            await self._update_connection_status(ConnectionStatus.CONNECTED)
            
            # 重置重连策略
            self.reconnection_strategy.reset()
            
            # 解决连接相关告警
            await self._resolve_connection_alerts()
        
        # 记录事件
        await self._record_event("ping_success", "心跳检查成功", response_time_ms)
    
    async def _handle_ping_failure(self, reason: str):
        """处理心跳失败"""
        self.logger.warning(f"心跳检查失败: {reason}")
        
        # 更新连接状态
        if self.current_status == ConnectionStatus.CONNECTED:
            await self._update_connection_status(ConnectionStatus.DISCONNECTED)
        
        # 记录事件
        await self._record_event("ping_fail", reason)
        
        # 创建告警
        await self._create_alert(
            AlertSeverity.WARNING,
            "QMT连接心跳失败",
            f"QMT连接心跳检查失败: {reason}"
        )
    
    async def _health_monitor(self):
        """健康状态监控任务"""
        while self.is_monitoring:
            try:
                await self._assess_connection_health()
                await asyncio.sleep(self.health_check_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"健康监控异常: {e}")
                await asyncio.sleep(10.0)
    
    async def _assess_connection_health(self):
        """评估连接健康状态"""
        now = datetime.now()
        
        # 计算在线时间百分比
        uptime_pct = self.metrics.uptime_percentage
        
        # 计算最近响应时间
        recent_avg_response = 0
        if len(self.response_times) > 0:
            recent_avg_response = sum(list(self.response_times)[-10:]) / min(10, len(self.response_times))
        
        # 确定健康等级
        health_level = self._calculate_health_level(uptime_pct, recent_avg_response)
        
        # 根据健康等级创建告警
        if health_level == HealthLevel.CRITICAL:
            await self._create_alert(
                AlertSeverity.CRITICAL,
                "QMT连接健康状况严重",
                f"连接在线率: {uptime_pct:.1f}%, 平均响应时间: {recent_avg_response:.1f}ms"
            )
        elif health_level == HealthLevel.POOR:
            await self._create_alert(
                AlertSeverity.ERROR,
                "QMT连接健康状况较差",
                f"连接在线率: {uptime_pct:.1f}%, 平均响应时间: {recent_avg_response:.1f}ms"
            )
        elif health_level == HealthLevel.FAIR:
            await self._create_alert(
                AlertSeverity.WARNING,
                "QMT连接健康状况一般",
                f"连接在线率: {uptime_pct:.1f}%, 平均响应时间: {recent_avg_response:.1f}ms"
            )
    
    def _calculate_health_level(self, uptime_pct: float, avg_response_ms: float) -> HealthLevel:
        """计算健康等级"""
        # 在线时间权重70%，响应时间权重30%
        uptime_score = min(uptime_pct / 100, 1.0)
        
        # 响应时间评分（越低越好）
        if avg_response_ms <= 100:
            response_score = 1.0
        elif avg_response_ms <= 500:
            response_score = 0.8
        elif avg_response_ms <= 1000:
            response_score = 0.6
        elif avg_response_ms <= 2000:
            response_score = 0.4
        else:
            response_score = 0.2
        
        overall_score = uptime_score * 0.7 + response_score * 0.3
        
        if overall_score >= 0.95:
            return HealthLevel.EXCELLENT
        elif overall_score >= 0.85:
            return HealthLevel.GOOD
        elif overall_score >= 0.70:
            return HealthLevel.FAIR
        elif overall_score >= 0.50:
            return HealthLevel.POOR
        else:
            return HealthLevel.CRITICAL
    
    async def _connection_recovery_monitor(self):
        """连接恢复监控任务"""
        while self.is_monitoring:
            try:
                # 如果连接断开且不在重连中，启动重连
                if (self.current_status == ConnectionStatus.DISCONNECTED and 
                    not self._is_reconnecting()):
                    await self._attempt_reconnection()
                
                await asyncio.sleep(5.0)  # 每5秒检查一次
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"连接恢复监控异常: {e}")
                await asyncio.sleep(10.0)
    
    def _is_reconnecting(self) -> bool:
        """检查是否正在重连"""
        return self.current_status in [ConnectionStatus.CONNECTING, ConnectionStatus.RECONNECTING]
    
    async def _attempt_reconnection(self):
        """尝试重新连接"""
        delay = self.reconnection_strategy.get_next_delay()
        
        if delay < 0:
            self.logger.error("已达到最大重连次数，停止重连尝试")
            await self._update_connection_status(ConnectionStatus.FAILED)
            await self._create_alert(
                AlertSeverity.CRITICAL,
                "QMT连接重连失败",
                "已达到最大重连次数，请检查网络连接和QMT服务状态"
            )
            return
        
        self.logger.info(f"开始第 {self.reconnection_strategy.current_attempt} 次重连，延迟 {delay:.1f}秒")
        await asyncio.sleep(delay)
        
        await self._update_connection_status(ConnectionStatus.RECONNECTING)
        self.metrics.reconnection_attempts += 1
        
        try:
            # 尝试重新初始化QMT客户端
            result = await self.qmt_client.initialize()
            
            if result.success:
                await self._update_connection_status(ConnectionStatus.CONNECTED)
                self.reconnection_strategy.reset()
                self.metrics.successful_connections += 1
                
                await self._record_event("reconnect_success", "重连成功")
                self.logger.info("QMT重连成功")
                
                # 解决重连告警
                await self._resolve_alert_by_type("reconnection")
            else:
                await self._record_event("reconnect_fail", f"重连失败: {result.message}")
                self.logger.warning(f"QMT重连失败: {result.message}")
                
        except Exception as e:
            await self._record_event("reconnect_error", f"重连异常: {e}")
            self.logger.error(f"QMT重连异常: {e}")
    
    async def _update_connection_status(self, new_status: ConnectionStatus):
        """更新连接状态"""
        if self.current_status == new_status:
            return
        
        old_status = self.current_status
        old_time = self.last_status_change
        now = datetime.now()
        
        # 更新统计数据
        duration = (now - old_time).total_seconds()
        
        if old_status == ConnectionStatus.CONNECTED:
            self.metrics.total_uptime_seconds += duration
        elif old_status == ConnectionStatus.DISCONNECTED:
            self.metrics.total_downtime_seconds += duration
        
        # 更新状态
        self.current_status = new_status
        self.last_status_change = now
        
        if new_status == ConnectionStatus.CONNECTED:
            self.connection_start_time = now
        
        self.logger.info(f"连接状态变更: {old_status} → {new_status}")
        
        # 记录状态变更事件
        await self._record_event(
            "status_change", 
            f"状态变更: {old_status} → {new_status}"
        )
        
        # 通知状态变更
        await self._notify_status_change(old_status, new_status)
    
    async def _record_event(
        self, 
        event_type: str, 
        details: str, 
        response_time_ms: Optional[float] = None
    ):
        """记录连接事件"""
        event = ConnectionEvent(
            timestamp=datetime.now(),
            event_type=event_type,
            status=self.current_status,
            details=details,
            response_time_ms=response_time_ms
        )
        
        self.event_history.append(event)
        self.logger.debug(f"记录事件: {event_type} - {details}")
    
    async def _create_alert(self, severity: AlertSeverity, title: str, message: str):
        """创建告警"""
        alert_id = f"qmt_conn_{severity}_{int(time.time())}"
        
        alert = ConnectionAlert(
            alert_id=alert_id,
            severity=severity,
            title=title,
            message=message,
            timestamp=datetime.now()
        )
        
        self.active_alerts[alert_id] = alert
        
        # 调用告警回调
        for callback in self.alert_callbacks:
            try:
                await callback(alert)
            except Exception as e:
                self.logger.error(f"告警回调执行失败: {e}")
        
        self.logger.warning(f"创建告警: {title} - {message}")
    
    async def _resolve_connection_alerts(self):
        """解决连接相关告警"""
        resolved_alerts = []
        
        for alert_id, alert in self.active_alerts.items():
            if not alert.resolved and "连接" in alert.title:
                alert.resolved = True
                resolved_alerts.append(alert_id)
        
        for alert_id in resolved_alerts:
            self.logger.info(f"解决告警: {alert_id}")
    
    async def _resolve_alert_by_type(self, alert_type: str):
        """根据类型解决告警"""
        resolved_alerts = []
        
        for alert_id, alert in self.active_alerts.items():
            if not alert.resolved and alert_type in alert.title.lower():
                alert.resolved = True
                resolved_alerts.append(alert_id)
        
        for alert_id in resolved_alerts:
            self.logger.info(f"解决告警: {alert_id}")
    
    async def _notify_status_change(self, old_status: ConnectionStatus, new_status: ConnectionStatus):
        """通知状态变更"""
        # 这里可以集成通知系统，如邮件、短信、企业微信等
        notification_message = f"QMT连接状态变更: {old_status} → {new_status}"
        self.logger.info(f"状态变更通知: {notification_message}")
    
    def add_alert_callback(self, callback: Callable):
        """添加告警回调函数"""
        self.alert_callbacks.append(callback)
    
    def remove_alert_callback(self, callback: Callable):
        """移除告警回调函数"""
        if callback in self.alert_callbacks:
            self.alert_callbacks.remove(callback)
    
    async def get_connection_status(self) -> Dict[str, Any]:
        """获取连接状态信息"""
        now = datetime.now()
        
        # 计算当前连接持续时间
        current_duration = 0
        if self.connection_start_time:
            current_duration = (now - self.last_status_change).total_seconds()
        
        return {
            "status": self.current_status,
            "last_status_change": self.last_status_change.isoformat(),
            "current_duration_seconds": current_duration,
            "health_level": self._calculate_health_level(
                self.metrics.uptime_percentage,
                self.metrics.avg_response_time_ms
            ),
            "is_monitoring": self.is_monitoring
        }
    
    async def get_metrics(self) -> Dict[str, Any]:
        """获取连接指标"""
        return {
            "connection_metrics": {
                "total_connections": self.metrics.total_connections,
                "successful_connections": self.metrics.successful_connections,
                "failed_connections": self.metrics.failed_connections,
                "success_rate": self.metrics.success_rate,
                "reconnection_attempts": self.metrics.reconnection_attempts,
                "uptime_percentage": self.metrics.uptime_percentage,
                "avg_response_time_ms": self.metrics.avg_response_time_ms,
                "max_response_time_ms": self.metrics.max_response_time_ms,
                "last_successful_ping": self.metrics.last_successful_ping.isoformat() if self.metrics.last_successful_ping else None
            },
            "recent_events": [
                {
                    "timestamp": event.timestamp.isoformat(),
                    "type": event.event_type,
                    "status": event.status,
                    "details": event.details,
                    "response_time_ms": event.response_time_ms
                }
                for event in list(self.event_history)[-20:]  # 最近20个事件
            ],
            "active_alerts": [
                {
                    "alert_id": alert.alert_id,
                    "severity": alert.severity,
                    "title": alert.title,
                    "message": alert.message,
                    "timestamp": alert.timestamp.isoformat(),
                    "resolved": alert.resolved
                }
                for alert in self.active_alerts.values()
                if not alert.resolved
            ]
        }
    
    async def get_health_report(self) -> Dict[str, Any]:
        """获取健康报告"""
        uptime_pct = self.metrics.uptime_percentage
        avg_response = self.metrics.avg_response_time_ms
        health_level = self._calculate_health_level(uptime_pct, avg_response)
        
        # 生成建议
        recommendations = []
        
        if uptime_pct < 90:
            recommendations.append("连接在线率偏低，建议检查网络稳定性")
        
        if avg_response > 1000:
            recommendations.append("响应时间较长，建议检查网络延迟和QMT服务性能")
        
        if self.metrics.reconnection_attempts > 10:
            recommendations.append("重连次数过多，建议检查QMT服务稳定性")
        
        if len(self.active_alerts) > 5:
            recommendations.append("活跃告警过多，建议及时处理连接问题")
        
        return {
            "health_level": health_level,
            "uptime_percentage": uptime_pct,
            "avg_response_time_ms": avg_response,
            "total_events": len(self.event_history),
            "active_alerts_count": len([a for a in self.active_alerts.values() if not a.resolved]),
            "recommendations": recommendations,
            "report_time": datetime.now().isoformat()
        }
    
    async def force_reconnect(self) -> bool:
        """强制重连"""
        self.logger.info("执行强制重连")
        
        # 重置重连策略
        self.reconnection_strategy.reset()
        
        # 更新状态并尝试重连
        await self._update_connection_status(ConnectionStatus.RECONNECTING)
        
        try:
            result = await self.qmt_client.initialize()
            
            if result.success:
                await self._update_connection_status(ConnectionStatus.CONNECTED)
                self.metrics.successful_connections += 1
                await self._record_event("force_reconnect_success", "强制重连成功")
                return True
            else:
                await self._record_event("force_reconnect_fail", f"强制重连失败: {result.message}")
                return False
                
        except Exception as e:
            await self._record_event("force_reconnect_error", f"强制重连异常: {e}")
            return False