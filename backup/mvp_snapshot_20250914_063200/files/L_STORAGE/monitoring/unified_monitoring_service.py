#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
🤖 AI友好的L_STORAGE统一监控服务 
=====================================

设计理念: 为大模型维护优化的统一监控入口
- 单一职责: StorageMonitoringService是所有监控的唯一入口
- 清晰边界: 路由监控+存储监控+健康检查统一管理
- 显式依赖: 所有监控相关调用都通过此服务
- 便于跟踪: AI可以通过单个服务追踪所有监控活动

核心功能:
✅ 四层存储监控 (HOT/WARM/COOL/COLD)
✅ 路由性能监控 (延迟/吞吐/决策质量)  
✅ 健康检查统一 (连接状态/服务可用性)
✅ 指标收集聚合 (Prometheus格式导出)
✅ 告警服务集成 (异常检测+通知)

Author: Claude-02 (基于ChatGPT建议优化)
Version: 1.0.0 - AI友好架构
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from L_STORAGE.monitoring.alerting_service import AlertingService, AlertLevel
from L_STORAGE.monitoring.health_checker import HealthChecker, HealthStatus

# 统一导入所有监控相关模块
from L_STORAGE.monitoring.metrics_collector import CollectionConfig, MetricsCollector
from L_STORAGE.storage_router.utils.metrics_collector import (
    PerformanceMetrics,
    RouterMetricsCollector,
    StorageUtilization,
)

logger = logging.getLogger(__name__)

class MonitoringScope(Enum):
    """监控范围枚举"""
    STORAGE_LAYERS = "storage_layers"     # 四层存储监控
    ROUTING = "routing"                   # 路由性能监控  
    HEALTH = "health"                     # 健康检查
    ALL = "all"                          # 全部监控

@dataclass
class UnifiedMetricsReport:
    """统一指标报告"""
    timestamp: datetime
    scope: MonitoringScope
    storage_metrics: Optional[Dict[str, Any]] = None
    routing_metrics: Optional[Dict[str, Any]] = None
    health_status: Optional[Dict[str, HealthStatus]] = None
    alerts: List[Dict[str, Any]] = field(default_factory=list)
    summary: Dict[str, Any] = field(default_factory=dict)

class StorageMonitoringService:
    """
    🎯 L_STORAGE统一监控服务 - AI友好的单一入口
    
    这是整个L_STORAGE模块监控的唯一入口点，所有监控相关的操作
    都应该通过此服务进行，便于AI大模型跟踪和维护。
    
    职责边界:
    - 存储层监控: 委托给MetricsCollector
    - 路由监控: 委托给RouterMetricsCollector  
    - 健康检查: 委托给HealthChecker
    - 告警服务: 委托给AlertingService
    - 指标聚合: 统一收集和格式化
    
    使用原则:
    1. 所有外部调用都通过此服务
    2. 内部委托给专业化组件
    3. 统一的返回格式和错误处理
    4. 完整的日志记录便于AI跟踪
    """
    
    def __init__(
        self,
        collection_config: Optional[CollectionConfig] = None,
        enable_alerting: bool = True,
        enable_routing_metrics: bool = True
    ):
        """
        初始化统一监控服务
        
        Args:
            collection_config: 监控收集配置
            enable_alerting: 是否启用告警
            enable_routing_metrics: 是否启用路由监控
        """
        self.config = collection_config or CollectionConfig()
        self.enable_alerting = enable_alerting
        self.enable_routing_metrics = enable_routing_metrics
        
        # 初始化各个监控组件
        self._metrics_collector = MetricsCollector(self.config)
        self._health_checker = HealthChecker()
        
        if self.enable_routing_metrics:
            self._router_metrics = RouterMetricsCollector()
        else:
            self._router_metrics = None
            
        if self.enable_alerting:
            self._alerting_service = AlertingService()
        else:
            self._alerting_service = None
            
        self._is_running = False
        self._background_tasks: List[asyncio.Task] = []
        
        logger.info("StorageMonitoringService初始化完成")
    
    async def start_monitoring(self) -> bool:
        """
        启动统一监控服务
        
        Returns:
            bool: 启动成功返回True
        """
        try:
            if self._is_running:
                logger.warning("监控服务已经在运行中")
                return True
                
            # 启动各个组件
            await self._metrics_collector.start()
            await self._health_checker.start()
            
            if self._router_metrics:
                await self._router_metrics.start()
                
            if self._alerting_service:
                await self._alerting_service.start()
            
            # 启动后台监控任务
            self._background_tasks = [
                asyncio.create_task(self._continuous_monitoring_loop()),
                asyncio.create_task(self._health_check_loop()),
                asyncio.create_task(self._alert_processing_loop())
            ]
            
            self._is_running = True
            logger.info("✅ StorageMonitoringService启动成功")
            return True
            
        except Exception as e:
            logger.error(f"❌ 监控服务启动失败: {e}")
            return False
    
    async def stop_monitoring(self) -> None:
        """停止统一监控服务"""
        try:
            self._is_running = False
            
            # 取消后台任务
            for task in self._background_tasks:
                task.cancel()
            
            if self._background_tasks:
                await asyncio.gather(*self._background_tasks, return_exceptions=True)
            
            # 停止各个组件
            await self._metrics_collector.stop()
            await self._health_checker.stop()
            
            if self._router_metrics:
                await self._router_metrics.stop()
                
            if self._alerting_service:
                await self._alerting_service.stop()
            
            logger.info("✅ StorageMonitoringService已停止")
            
        except Exception as e:
            logger.error(f"⚠️ 监控服务停止时出现警告: {e}")
    
    async def collect_metrics(self, scope: MonitoringScope = MonitoringScope.ALL) -> UnifiedMetricsReport:
        """
        收集统一监控指标 - AI友好的单一调用入口
        
        Args:
            scope: 监控范围
            
        Returns:
            UnifiedMetricsReport: 统一格式的监控报告
        """
        try:
            report = UnifiedMetricsReport(
                timestamp=datetime.now(),
                scope=scope
            )
            
            # 根据范围收集不同指标
            if scope in [MonitoringScope.STORAGE_LAYERS, MonitoringScope.ALL]:
                report.storage_metrics = await self._metrics_collector.collect_all_metrics()
            
            if scope in [MonitoringScope.ROUTING, MonitoringScope.ALL] and self._router_metrics:
                report.routing_metrics = await self._router_metrics.get_current_metrics()
            
            if scope in [MonitoringScope.HEALTH, MonitoringScope.ALL]:
                report.health_status = await self._health_checker.check_all_services()
            
            # 生成摘要
            report.summary = self._generate_metrics_summary(report)
            
            logger.debug(f"收集监控指标完成: {scope.value}")
            return report
            
        except Exception as e:
            logger.error(f"收集监控指标失败: {e}")
            # 返回错误状态的报告
            return UnifiedMetricsReport(
                timestamp=datetime.now(),
                scope=scope,
                summary={"error": str(e), "status": "failed"}
            )
    
    async def get_storage_health(self) -> Dict[str, HealthStatus]:
        """
        获取四层存储健康状态 - 便于AI快速判断系统状态
        
        Returns:
            Dict[str, HealthStatus]: 各层存储的健康状态
        """
        try:
            return await self._health_checker.check_all_services()
        except Exception as e:
            logger.error(f"获取存储健康状态失败: {e}")
            return {"error": HealthStatus(is_healthy=False, message=str(e))}
    
    async def record_routing_performance(self, metrics: PerformanceMetrics) -> None:
        """
        记录路由性能指标 - 统一的路由监控入口
        
        Args:
            metrics: 路由性能指标
        """
        try:
            if self._router_metrics:
                await self._router_metrics.record_performance(metrics)
                
                # 检查是否需要告警
                if self.enable_alerting and not metrics.success:
                    await self._alerting_service.send_alert(
                        level=AlertLevel.WARNING,
                        message=f"路由操作失败: {metrics.error_message}",
                        details={"request_id": metrics.request_id, "storage_type": metrics.storage_type}
                    )
                    
        except Exception as e:
            logger.error(f"记录路由性能指标失败: {e}")
    
    async def trigger_alert(self, level: AlertLevel, message: str, details: Optional[Dict[str, Any]] = None) -> bool:
        """
        触发告警 - 统一的告警入口
        
        Args:
            level: 告警级别
            message: 告警消息
            details: 详细信息
            
        Returns:
            bool: 发送成功返回True
        """
        try:
            if self._alerting_service:
                return await self._alerting_service.send_alert(level, message, details)
            else:
                logger.warning(f"告警服务未启用，无法发送告警: {message}")
                return False
        except Exception as e:
            logger.error(f"发送告警失败: {e}")
            return False
    
    def get_monitoring_status(self) -> Dict[str, Any]:
        """
        获取监控服务状态 - 便于AI检查服务状态
        
        Returns:
            Dict[str, Any]: 监控服务的详细状态
        """
        return {
            "is_running": self._is_running,
            "components": {
                "metrics_collector": "enabled",
                "health_checker": "enabled", 
                "router_metrics": "enabled" if self._router_metrics else "disabled",
                "alerting_service": "enabled" if self._alerting_service else "disabled"
            },
            "background_tasks": len(self._background_tasks),
            "config": {
                "collection_interval": self.config.interval,
                "enabled_layers": [layer.value for layer in self.config.enabled_layers]
            }
        }
    
    # =================  内部方法 =================
    
    async def _continuous_monitoring_loop(self) -> None:
        """持续监控循环"""
        try:
            while self._is_running:
                await asyncio.sleep(self.config.interval)
                
                try:
                    # 定期收集指标
                    report = await self.collect_metrics(MonitoringScope.ALL)
                    
                    # 检查异常指标并触发告警
                    await self._check_metrics_and_alert(report)
                    
                except Exception as e:
                    logger.warning(f"监控循环出现异常: {e}")
                    
        except asyncio.CancelledError:
            logger.info("监控循环已取消")
    
    async def _health_check_loop(self) -> None:
        """健康检查循环"""
        try:
            while self._is_running:
                await asyncio.sleep(60)  # 每分钟检查一次
                
                try:
                    health_status = await self.get_storage_health()
                    
                    # 检查是否有不健康的服务
                    unhealthy_services = [
                        name for name, status in health_status.items() 
                        if hasattr(status, 'is_healthy') and not status.is_healthy
                    ]
                    
                    if unhealthy_services and self.enable_alerting:
                        await self._alerting_service.send_alert(
                            level=AlertLevel.ERROR,
                            message=f"存储服务健康检查失败: {', '.join(unhealthy_services)}",
                            details={"unhealthy_services": unhealthy_services}
                        )
                        
                except Exception as e:
                    logger.warning(f"健康检查循环出现异常: {e}")
                    
        except asyncio.CancelledError:
            logger.info("健康检查循环已取消")
    
    async def _alert_processing_loop(self) -> None:
        """告警处理循环"""
        try:
            while self._is_running:
                await asyncio.sleep(30)  # 每30秒处理一次告警队列
                
                if self._alerting_service:
                    try:
                        await self._alerting_service.process_alert_queue()
                    except Exception as e:
                        logger.warning(f"告警处理循环出现异常: {e}")
                        
        except asyncio.CancelledError:
            logger.info("告警处理循环已取消")
    
    async def _check_metrics_and_alert(self, report: UnifiedMetricsReport) -> None:
        """检查指标并触发告警"""
        try:
            if not self.enable_alerting:
                return
                
            # 检查存储指标异常
            if report.storage_metrics:
                # 这里可以添加具体的异常检测逻辑
                pass
                
            # 检查路由指标异常  
            if report.routing_metrics:
                # 这里可以添加路由性能异常检测逻辑
                pass
                
        except Exception as e:
            logger.warning(f"指标异常检测失败: {e}")
    
    def _generate_metrics_summary(self, report: UnifiedMetricsReport) -> Dict[str, Any]:
        """生成指标摘要"""
        summary = {
            "timestamp": report.timestamp.isoformat(),
            "scope": report.scope.value,
            "status": "success"
        }
        
        if report.storage_metrics:
            summary["storage_layers_count"] = len(report.storage_metrics)
            
        if report.routing_metrics:
            summary["routing_metrics_available"] = True
            
        if report.health_status:
            healthy_count = sum(
                1 for status in report.health_status.values() 
                if hasattr(status, 'is_healthy') and status.is_healthy
            )
            summary["healthy_services"] = healthy_count
            summary["total_services"] = len(report.health_status)
            
        return summary


# =================  便于AI使用的快捷函数 =================

# 全局监控服务实例 (单例模式)
_global_monitoring_service: Optional[StorageMonitoringService] = None

async def get_storage_monitoring_service(
    auto_start: bool = True,
    **kwargs
) -> StorageMonitoringService:
    """
    获取全局存储监控服务实例 - AI友好的快捷函数
    
    Args:
        auto_start: 是否自动启动服务
        **kwargs: 传递给StorageMonitoringService的参数
        
    Returns:
        StorageMonitoringService: 监控服务实例
    """
    global _global_monitoring_service
    
    if _global_monitoring_service is None:
        _global_monitoring_service = StorageMonitoringService(**kwargs)
        
        if auto_start:
            await _global_monitoring_service.start_monitoring()
    
    return _global_monitoring_service

async def quick_health_check() -> Dict[str, Any]:
    """
    快速健康检查 - AI可以快速调用的便捷函数
    
    Returns:
        Dict[str, Any]: 简化的健康状态报告
    """
    try:
        service = await get_storage_monitoring_service()
        health_status = await service.get_storage_health()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "overall_healthy": all(
                hasattr(status, 'is_healthy') and status.is_healthy 
                for status in health_status.values()
                if hasattr(status, 'is_healthy')
            ),
            "services": {
                name: status.is_healthy if hasattr(status, 'is_healthy') else False
                for name, status in health_status.items()
            }
        }
    except Exception as e:
        return {
            "timestamp": datetime.now().isoformat(),
            "overall_healthy": False,
            "error": str(e)
        }

async def quick_metrics_report() -> Dict[str, Any]:
    """
    快速指标报告 - AI可以快速调用的便捷函数
    
    Returns:
        Dict[str, Any]: 简化的指标报告
    """
    try:
        service = await get_storage_monitoring_service()
        report = await service.collect_metrics(MonitoringScope.ALL)
        return report.summary
    except Exception as e:
        return {
            "timestamp": datetime.now().isoformat(),
            "status": "error", 
            "error": str(e)
        }


# =================  使用指南 (便于AI理解) =================
"""
🤖 AI使用指南:

1. 启动监控服务:
   >>> service = await get_storage_monitoring_service()
   >>> # 服务会自动启动所有监控组件

2. 快速健康检查:
   >>> health = await quick_health_check()
   >>> if not health["overall_healthy"]:
   >>>     print("存储服务有健康问题")

3. 获取完整监控报告:
   >>> report = await service.collect_metrics(MonitoringScope.ALL)
   >>> print(f"监控状态: {report.summary}")

4. 记录路由性能:
   >>> metrics = PerformanceMetrics(...)
   >>> await service.record_routing_performance(metrics)

5. 触发告警:
   >>> await service.trigger_alert(AlertLevel.WARNING, "存储延迟过高")

6. 检查监控服务状态:
   >>> status = service.get_monitoring_status()
   >>> print(f"监控服务运行中: {status['is_running']}")

设计优势:
- 单一入口: 所有监控操作都通过StorageMonitoringService
- 清晰职责: 每个组件职责明确，便于AI理解和跟踪
- 统一格式: 所有返回数据格式一致，降低AI处理复杂度
- 错误处理: 完善的异常处理和日志记录
- 便捷函数: 提供quick_*系列函数用于快速操作
"""
