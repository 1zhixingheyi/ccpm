"""
风险告警管理服务
提供统一的风险告警创建、管理、升级和通知功能
"""

import asyncio
import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from collections import defaultdict, deque
from enum import Enum
import logging

from L_SERVICE.base.services.base_service import BaseService
from L_SERVICE.risk_service.interfaces.alert_interface import IAlertService, Alert, AlertLevel, AlertStatus, AlertConfig
from L_SERVICE.risk_service.models.risk_models import RiskAlert


class AlertPriority(Enum):
    """告警优先级"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class AlertManagerService(BaseService, IAlertService):
    """
    风险告警管理服务
    
    核心功能：
    1. 告警生命周期管理(创建/确认/解决/抑制)
    2. 告警级别升级和降级
    3. 告警通知和分发
    4. 告警统计和分析
    5. 告警配置管理
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        
        # 告警存储
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: deque = deque(maxlen=10000)  # 保留最近1万条告警
        self.alert_configs: Dict[str, AlertConfig] = {}
        
        # 告警统计
        self.alert_stats = defaultdict(int)
        self.alert_rates = defaultdict(deque)  # 告警频率统计
        
        # 配置参数
        self.auto_resolve_timeout = int(config.get('auto_resolve_timeout_minutes', 60))  # 1小时自动解决
        self.escalation_timeout = int(config.get('escalation_timeout_minutes', 30))      # 30分钟升级
        self.max_alerts_per_minute = int(config.get('max_alerts_per_minute', 10))       # 每分钟最大告警数
        
        # 通知配置
        self.notification_service = None
        self.notification_channels = {
            AlertLevel.INFO: ['email'],
            AlertLevel.WARNING: ['email', 'webhook'],
            AlertLevel.HIGH: ['email', 'sms', 'webhook'],
            AlertLevel.CRITICAL: ['email', 'sms', 'webhook', 'phone']
        }
        
        self.logger = logging.getLogger(__name__)
    
    async def initialize(self) -> None:
        """初始化告警管理服务"""
        try:
            # 加载告警配置
            await self._load_alert_configurations()
            
            # 启动后台任务
            asyncio.create_task(self._background_alert_processor())
            asyncio.create_task(self._background_escalation_processor())
            asyncio.create_task(self._background_cleanup_processor())
            
            self.logger.info("告警管理服务初始化完成")
            
        except Exception as e:
            self.logger.error(f"告警管理服务初始化失败: {e}")
            raise
    
    async def create_alert(self, alert_type: str, level: AlertLevel, 
                         title: str, message: str, **kwargs) -> Alert:
        """
        创建风险告警
        
        支持告警合并、频率控制、自动升级等高级功能
        """
        try:
            # 检查告警频率限制
            if not await self._check_alert_rate_limit(alert_type):
                self.logger.warning(f"告警频率过高，跳过创建: {alert_type}")
                raise ValueError(f"告警频率超限: {alert_type}")
            
            # 检查是否存在相同的活跃告警
            existing_alert = await self._find_similar_active_alert(alert_type, kwargs)
            if existing_alert:
                # 合并告警而不是创建新的
                return await self._merge_alert(existing_alert, level, message, **kwargs)
            
            # 创建新告警
            alert_id = str(uuid.uuid4())
            alert = Alert(
                alert_id=alert_id,
                alert_type=alert_type,
                level=level,
                status=AlertStatus.ACTIVE,
                title=title,
                message=message,
                portfolio_id=kwargs.get('portfolio_id'),
                symbol=kwargs.get('symbol'),
                current_value=kwargs.get('current_value'),
                threshold_value=kwargs.get('threshold_value'),
                metadata=kwargs.get('metadata', {}),
                created_at=datetime.now()
            )
            
            # 存储告警
            self.active_alerts[alert_id] = alert
            self.alert_history.append(alert)
            
            # 更新统计
            self.alert_stats[f"{alert_type}_{level.value}"] += 1
            self._update_alert_rate_stats(alert_type)
            
            # 发送通知
            await self._send_alert_notification(alert)
            
            # 触发告警创建事件
            await self.event_bus.publish('alert.created', {
                'alert_id': alert_id,
                'alert_type': alert_type,
                'level': level.value,
                'portfolio_id': alert.portfolio_id,
                'timestamp': alert.created_at.isoformat()
            })
            
            self.logger.info(
                f"创建告警: {alert_id}, "
                f"类型: {alert_type}, "
                f"级别: {level.value}, "
                f"组合: {alert.portfolio_id}"
            )
            
            return alert
            
        except Exception as e:
            self.logger.error(f"创建告警失败: {e}")
            raise
    
    async def acknowledge_alert(self, alert_id: str, user_id: str, 
                              comment: Optional[str] = None) -> bool:
        """确认告警"""
        try:
            if alert_id not in self.active_alerts:
                self.logger.warning(f"告警不存在: {alert_id}")
                return False
            
            alert = self.active_alerts[alert_id]
            
            # 检查告警状态
            if alert.status != AlertStatus.ACTIVE:
                self.logger.warning(f"告警状态不允许确认: {alert_id}, 当前状态: {alert.status}")
                return False
            
            # 更新告警状态
            alert.status = AlertStatus.ACKNOWLEDGED
            alert.updated_at = datetime.now()
            
            # 添加确认信息到元数据
            alert.metadata.update({
                'acknowledged_by': user_id,
                'acknowledged_at': datetime.now().isoformat(),
                'acknowledge_comment': comment
            })
            
            # 触发确认事件
            await self.event_bus.publish('alert.acknowledged', {
                'alert_id': alert_id,
                'acknowledged_by': user_id,
                'comment': comment,
                'timestamp': datetime.now().isoformat()
            })
            
            self.logger.info(f"告警已确认: {alert_id}, 确认人: {user_id}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"确认告警失败: {e}")
            return False
    
    async def resolve_alert(self, alert_id: str, user_id: str,
                          resolution: Optional[str] = None) -> bool:
        """解决告警"""
        try:
            if alert_id not in self.active_alerts:
                self.logger.warning(f"告警不存在: {alert_id}")
                return False
            
            alert = self.active_alerts[alert_id]
            
            # 更新告警状态
            alert.status = AlertStatus.RESOLVED
            alert.resolved_at = datetime.now()
            alert.updated_at = alert.resolved_at
            
            # 添加解决信息到元数据
            alert.metadata.update({
                'resolved_by': user_id,
                'resolved_at': alert.resolved_at.isoformat(),
                'resolution': resolution
            })
            
            # 从活跃告警中移除
            del self.active_alerts[alert_id]
            
            # 触发解决事件
            await self.event_bus.publish('alert.resolved', {
                'alert_id': alert_id,
                'resolved_by': user_id,
                'resolution': resolution,
                'duration_minutes': alert.duration_minutes,
                'timestamp': datetime.now().isoformat()
            })
            
            self.logger.info(
                f"告警已解决: {alert_id}, "
                f"解决人: {user_id}, "
                f"持续时间: {alert.duration_minutes:.1f}分钟"
            )
            
            return True
            
        except Exception as e:
            self.logger.error(f"解决告警失败: {e}")
            return False
    
    async def suppress_alert(self, alert_id: str, duration_minutes: int,
                           reason: Optional[str] = None) -> bool:
        """抑制告警"""
        try:
            if alert_id not in self.active_alerts:
                self.logger.warning(f"告警不存在: {alert_id}")
                return False
            
            alert = self.active_alerts[alert_id]
            
            # 更新告警状态
            alert.status = AlertStatus.SUPPRESSED
            alert.updated_at = datetime.now()
            
            # 计算抑制结束时间
            suppress_until = datetime.now() + timedelta(minutes=duration_minutes)
            
            # 添加抑制信息到元数据
            alert.metadata.update({
                'suppressed_at': datetime.now().isoformat(),
                'suppress_duration_minutes': duration_minutes,
                'suppress_until': suppress_until.isoformat(),
                'suppress_reason': reason
            })
            
            # 设置自动恢复任务
            asyncio.create_task(
                self._auto_unsuppress_alert(alert_id, duration_minutes)
            )
            
            # 触发抑制事件
            await self.event_bus.publish('alert.suppressed', {
                'alert_id': alert_id,
                'duration_minutes': duration_minutes,
                'reason': reason,
                'timestamp': datetime.now().isoformat()
            })
            
            self.logger.info(
                f"告警已抑制: {alert_id}, "
                f"时长: {duration_minutes}分钟, "
                f"原因: {reason or 'N/A'}"
            )
            
            return True
            
        except Exception as e:
            self.logger.error(f"抑制告警失败: {e}")
            return False
    
    async def get_active_alerts(self, portfolio_id: Optional[str] = None, 
                              level: Optional[AlertLevel] = None) -> List[Alert]:
        """获取活跃告警"""
        try:
            alerts = list(self.active_alerts.values())
            
            # 按组合ID过滤
            if portfolio_id:
                alerts = [alert for alert in alerts if alert.portfolio_id == portfolio_id]
            
            # 按级别过滤
            if level:
                alerts = [alert for alert in alerts if alert.level == level]
            
            # 按创建时间排序(最新的在前)
            alerts.sort(key=lambda x: x.created_at, reverse=True)
            
            return alerts
            
        except Exception as e:
            self.logger.error(f"获取活跃告警失败: {e}")
            return []
    
    async def get_alert_statistics(self, start_time: datetime,
                                 end_time: datetime) -> Dict[str, Any]:
        """获取告警统计"""
        try:
            # 过滤时间范围内的告警
            alerts_in_range = [
                alert for alert in self.alert_history
                if start_time <= alert.created_at <= end_time
            ]
            
            if not alerts_in_range:
                return {
                    'total_alerts': 0,
                    'period': f"{start_time.date()} to {end_time.date()}",
                    'statistics': {}
                }
            
            # 统计分析
            total_alerts = len(alerts_in_range)
            
            # 按级别统计
            level_stats = defaultdict(int)
            for alert in alerts_in_range:
                level_stats[alert.level.value] += 1
            
            # 按类型统计
            type_stats = defaultdict(int)
            for alert in alerts_in_range:
                type_stats[alert.alert_type] += 1
            
            # 按组合统计
            portfolio_stats = defaultdict(int)
            for alert in alerts_in_range:
                if alert.portfolio_id:
                    portfolio_stats[alert.portfolio_id] += 1
            
            # 按状态统计
            status_stats = defaultdict(int)
            for alert in alerts_in_range:
                status_stats[alert.status.value] += 1
            
            # 解决时间统计
            resolved_alerts = [alert for alert in alerts_in_range if alert.status == AlertStatus.RESOLVED]
            avg_resolution_time = 0
            if resolved_alerts:
                resolution_times = [alert.duration_minutes for alert in resolved_alerts if alert.duration_minutes]
                avg_resolution_time = sum(resolution_times) / len(resolution_times) if resolution_times else 0
            
            # 告警频率分析
            days_in_period = (end_time - start_time).days
            alerts_per_day = total_alerts / days_in_period if days_in_period > 0 else total_alerts
            
            return {
                'total_alerts': total_alerts,
                'period': f"{start_time.date()} to {end_time.date()}",
                'alerts_per_day': round(alerts_per_day, 2),
                'statistics': {
                    'by_level': dict(level_stats),
                    'by_type': dict(type_stats),
                    'by_portfolio': dict(portfolio_stats),
                    'by_status': dict(status_stats)
                },
                'resolution_metrics': {
                    'total_resolved': len(resolved_alerts),
                    'avg_resolution_time_minutes': round(avg_resolution_time, 2),
                    'resolution_rate': len(resolved_alerts) / total_alerts if total_alerts > 0 else 0
                },
                'top_alert_types': sorted(type_stats.items(), key=lambda x: x[1], reverse=True)[:5],
                'most_affected_portfolios': sorted(portfolio_stats.items(), key=lambda x: x[1], reverse=True)[:5]
            }
            
        except Exception as e:
            self.logger.error(f"获取告警统计失败: {e}")
            return {'error': str(e)}
    
    async def configure_alert(self, alert_type: str, config: AlertConfig) -> bool:
        """配置告警规则"""
        try:
            # 验证配置
            await self._validate_alert_config(alert_type, config)
            
            # 存储配置
            self.alert_configs[alert_type] = config
            
            # 触发配置更新事件
            await self.event_bus.publish('alert.config_updated', {
                'alert_type': alert_type,
                'config': config.__dict__,
                'timestamp': datetime.now().isoformat()
            })
            
            self.logger.info(f"告警配置已更新: {alert_type}")
            return True
            
        except Exception as e:
            self.logger.error(f"配置告警规则失败: {e}")
            return False
    
    async def test_alert(self, alert_type: str, test_data: Dict[str, Any]) -> Alert:
        """测试告警规则"""
        try:
            # 创建测试告警(不保存到活跃告警中)
            test_alert = Alert(
                alert_id=f"test_{uuid.uuid4()}",
                alert_type=alert_type,
                level=AlertLevel.INFO,
                status=AlertStatus.ACTIVE,
                title=f"测试告警 - {alert_type}",
                message=f"这是一个测试告警: {test_data}",
                metadata={'test_mode': True, 'test_data': test_data},
                created_at=datetime.now()
            )
            
            # 应用告警配置
            if alert_type in self.alert_configs:
                config = self.alert_configs[alert_type]
                test_alert.level = config.level
                
                # 模拟通知发送(不实际发送)
                channels = config.notification_channels or self.notification_channels.get(config.level, [])
                test_alert.metadata['notification_channels'] = channels
            
            self.logger.info(f"测试告警创建成功: {alert_type}")
            return test_alert
            
        except Exception as e:
            self.logger.error(f"测试告警失败: {e}")
            raise
    
    # ==================== 后台处理任务 ====================
    
    async def _background_alert_processor(self) -> None:
        """后台告警处理器"""
        while True:
            try:
                # 处理待处理的告警
                await self._process_pending_alerts()
                
                # 等待下次处理
                await asyncio.sleep(30)  # 30秒处理间隔
                
            except asyncio.CancelledError:
                self.logger.info("后台告警处理器被取消")
                break
            except Exception as e:
                self.logger.error(f"后台告警处理异常: {e}")
                await asyncio.sleep(60)  # 异常时等待1分钟
    
    async def _background_escalation_processor(self) -> None:
        """后台告警升级处理器"""
        while True:
            try:
                # 检查需要升级的告警
                await self._process_alert_escalations()
                
                # 等待下次检查
                await asyncio.sleep(300)  # 5分钟检查间隔
                
            except asyncio.CancelledError:
                self.logger.info("后台升级处理器被取消")
                break
            except Exception as e:
                self.logger.error(f"后台升级处理异常: {e}")
                await asyncio.sleep(300)
    
    async def _background_cleanup_processor(self) -> None:
        """后台清理处理器"""
        while True:
            try:
                # 清理过期数据
                await self._cleanup_expired_data()
                
                # 自动解决超时告警
                await self._auto_resolve_timeout_alerts()
                
                # 等待下次清理
                await asyncio.sleep(3600)  # 1小时清理间隔
                
            except asyncio.CancelledError:
                self.logger.info("后台清理处理器被取消")
                break
            except Exception as e:
                self.logger.error(f"后台清理处理异常: {e}")
                await asyncio.sleep(1800)  # 异常时等待30分钟
    
    # ==================== 告警处理逻辑 ====================
    
    async def _check_alert_rate_limit(self, alert_type: str) -> bool:
        """检查告警频率限制"""
        try:
            current_minute = datetime.now().replace(second=0, microsecond=0)
            
            # 统计当前分钟的告警数
            if alert_type not in self.alert_rates:
                self.alert_rates[alert_type] = deque(maxlen=60)  # 保留最近60分钟
            
            # 清理旧数据
            rate_queue = self.alert_rates[alert_type]
            while rate_queue and rate_queue[0] < current_minute - timedelta(minutes=1):
                rate_queue.popleft()
            
            # 检查当前分钟告警数
            current_minute_count = sum(1 for timestamp in rate_queue if timestamp >= current_minute)
            
            if current_minute_count >= self.max_alerts_per_minute:
                return False
            
            # 记录当前告警
            rate_queue.append(datetime.now())
            return True
            
        except Exception as e:
            self.logger.error(f"告警频率检查失败: {e}")
            return True  # 异常时允许告警
    
    async def _find_similar_active_alert(self, alert_type: str, 
                                       kwargs: Dict[str, Any]) -> Optional[Alert]:
        """查找相似的活跃告警"""
        try:
            for alert in self.active_alerts.values():
                if (alert.alert_type == alert_type and
                    alert.portfolio_id == kwargs.get('portfolio_id') and
                    alert.symbol == kwargs.get('symbol') and
                    alert.status == AlertStatus.ACTIVE):
                    
                    # 检查创建时间间隔
                    time_diff = (datetime.now() - alert.created_at).seconds
                    if time_diff < 300:  # 5分钟内认为是相似告警
                        return alert
            
            return None
            
        except Exception as e:
            self.logger.error(f"查找相似告警失败: {e}")
            return None
    
    async def _merge_alert(self, existing_alert: Alert, new_level: AlertLevel,
                         new_message: str, **kwargs) -> Alert:
        """合并告警"""
        try:
            # 升级告警级别
            if new_level.value in ['high', 'critical'] and existing_alert.level.value in ['info', 'warning']:
                existing_alert.level = new_level
                
                # 重新发送通知
                await self._send_alert_notification(existing_alert)
            
            # 更新消息和元数据
            existing_alert.message = f"{existing_alert.message} | {new_message}"
            existing_alert.updated_at = datetime.now()
            
            # 增加重复计数
            repeat_count = existing_alert.metadata.get('repeat_count', 0) + 1
            existing_alert.metadata.update({
                'repeat_count': repeat_count,
                'last_occurrence': datetime.now().isoformat(),
                'merged_data': kwargs
            })
            
            self.logger.info(f"告警已合并: {existing_alert.alert_id}, 重复次数: {repeat_count}")
            
            return existing_alert
            
        except Exception as e:
            self.logger.error(f"合并告警失败: {e}")
            return existing_alert
    
    async def _send_alert_notification(self, alert: Alert) -> None:
        """发送告警通知"""
        try:
            # 获取通知渠道
            channels = self.notification_channels.get(alert.level, ['email'])
            
            # 构建通知内容
            notification_content = {
                'alert_id': alert.alert_id,
                'title': alert.title,
                'message': alert.message,
                'level': alert.level.value,
                'portfolio_id': alert.portfolio_id,
                'symbol': alert.symbol,
                'created_at': alert.created_at.isoformat(),
                'metadata': alert.metadata
            }
            
            # 发送到各通知渠道
            # TODO: 集成通知服务
            for channel in channels:
                await self._send_notification_to_channel(channel, notification_content)
            
            self.logger.info(f"告警通知已发送: {alert.alert_id}, 渠道: {channels}")
            
        except Exception as e:
            self.logger.error(f"发送告警通知失败: {e}")
    
    async def _process_alert_escalations(self) -> None:
        """处理告警升级"""
        try:
            current_time = datetime.now()
            
            for alert in self.active_alerts.values():
                # 检查是否需要升级
                if (alert.status == AlertStatus.ACTIVE and
                    (current_time - alert.created_at).seconds > self.escalation_timeout * 60):
                    
                    await self._escalate_alert(alert)
                    
        except Exception as e:
            self.logger.error(f"处理告警升级失败: {e}")
    
    async def _escalate_alert(self, alert: Alert) -> None:
        """升级告警"""
        try:
            # 升级级别
            if alert.level == AlertLevel.INFO:
                alert.level = AlertLevel.WARNING
            elif alert.level == AlertLevel.WARNING:
                alert.level = AlertLevel.HIGH
            elif alert.level == AlertLevel.HIGH:
                alert.level = AlertLevel.CRITICAL
            # CRITICAL级别无需进一步升级
            
            alert.updated_at = datetime.now()
            alert.metadata['escalated_at'] = datetime.now().isoformat()
            alert.metadata['escalation_count'] = alert.metadata.get('escalation_count', 0) + 1
            
            # 重新发送通知
            await self._send_alert_notification(alert)
            
            # 触发升级事件
            await self.event_bus.publish('alert.escalated', {
                'alert_id': alert.alert_id,
                'new_level': alert.level.value,
                'escalation_count': alert.metadata['escalation_count'],
                'timestamp': datetime.now().isoformat()
            })
            
            self.logger.warning(f"告警已升级: {alert.alert_id}, 新级别: {alert.level.value}")
            
        except Exception as e:
            self.logger.error(f"升级告警失败: {e}")
    
    async def _auto_resolve_timeout_alerts(self) -> None:
        """自动解决超时告警"""
        try:
            current_time = datetime.now()
            timeout_alerts = []
            
            for alert in self.active_alerts.values():
                # 查找超时的非关键告警
                if (alert.level != AlertLevel.CRITICAL and
                    alert.status == AlertStatus.ACKNOWLEDGED and
                    (current_time - alert.created_at).seconds > self.auto_resolve_timeout * 60):
                    timeout_alerts.append(alert)
            
            # 自动解决超时告警
            for alert in timeout_alerts:
                await self.resolve_alert(
                    alert.alert_id, 
                    'system_auto',
                    f'自动解决：超时{self.auto_resolve_timeout}分钟'
                )
            
            if timeout_alerts:
                self.logger.info(f"自动解决 {len(timeout_alerts)} 个超时告警")
                
        except Exception as e:
            self.logger.error(f"自动解决超时告警失败: {e}")
    
    async def _auto_unsuppress_alert(self, alert_id: str, delay_minutes: int) -> None:
        """自动取消告警抑制"""
        try:
            await asyncio.sleep(delay_minutes * 60)
            
            if alert_id in self.active_alerts:
                alert = self.active_alerts[alert_id]
                if alert.status == AlertStatus.SUPPRESSED:
                    alert.status = AlertStatus.ACTIVE
                    alert.updated_at = datetime.now()
                    alert.metadata['unsuppressed_at'] = datetime.now().isoformat()
                    
                    self.logger.info(f"告警抑制已自动取消: {alert_id}")
                    
        except asyncio.CancelledError:
            pass
        except Exception as e:
            self.logger.error(f"自动取消抑制失败: {e}")
    
    def _update_alert_rate_stats(self, alert_type: str) -> None:
        """更新告警频率统计"""
        current_time = datetime.now()
        if alert_type not in self.alert_rates:
            self.alert_rates[alert_type] = deque(maxlen=60)
        
        self.alert_rates[alert_type].append(current_time)
    
    # ==================== 数据获取方法 ====================
    
    async def _load_alert_configurations(self) -> None:
        """加载告警配置"""
        # TODO: 从配置服务或数据库加载告警配置
        # 当前使用默认配置
        default_configs = {
            'var_threshold': AlertConfig(
                alert_type='var_threshold',
                threshold=0.02,
                level=AlertLevel.HIGH,
                cooldown_seconds=300,
                notification_channels=['email', 'sms']
            ),
            'concentration_risk': AlertConfig(
                alert_type='concentration_risk',
                threshold=0.3,
                level=AlertLevel.WARNING,
                cooldown_seconds=600,
                notification_channels=['email']
            )
        }
        
        for alert_type, config in default_configs.items():
            self.alert_configs[alert_type] = config
    
    async def _send_notification_to_channel(self, channel: str, 
                                          content: Dict[str, Any]) -> None:
        """发送通知到指定渠道"""
        try:
            # TODO: 集成实际的通知服务
            self.logger.info(f"模拟发送通知到 {channel}: {content['title']}")
            
            # 触发通知事件
            await self.event_bus.publish('notification.sent', {
                'channel': channel,
                'alert_id': content['alert_id'],
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            self.logger.error(f"发送通知失败: {channel}, {e}")
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            return {
                'service': 'alert_manager',
                'status': 'healthy',
                'active_alerts_count': len(self.active_alerts),
                'alert_history_size': len(self.alert_history),
                'configured_alert_types': len(self.alert_configs),
                'alert_rate_trackers': len(self.alert_rates),
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            return {
                'service': 'alert_manager',
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    async def shutdown(self) -> None:
        """优雅关闭"""
        try:
            self.logger.info("正在关闭告警管理服务")
            
            # 保存活跃告警状态
            await self._persist_active_alerts()
            
            # 清理内存数据
            self.active_alerts.clear()
            self.alert_configs.clear()
            self.alert_stats.clear()
            
            self.logger.info("告警管理服务已关闭")
            
        except Exception as e:
            self.logger.error(f"关闭告警管理服务失败: {e}")
    
    async def _persist_active_alerts(self) -> None:
        """持久化活跃告警"""
        # TODO: 将活跃告警保存到数据库，以便服务重启后恢复
        pass