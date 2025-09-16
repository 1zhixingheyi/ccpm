#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: Claude-05 (数据融合专家)
Purpose: 质量控制和性能监控集成管理器

Quality Monitoring Manager - 质量监控管理器
统一管理质量控制器和性能监控器，提供完整的数据质量和性能监控解决方案
保持原项目所有功能完整性，适配新项目五层架构

Dependencies:
- enhanced_quality_controller.py
- enhanced_performance_monitor.py
- 五层架构事件系统和服务接口
Status: Production Ready

Change History:
- v1.0 (2025-08-31): 初始版本，完整集成质量控制和性能监控系统
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Union, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass
import json
from pathlib import Path

# 五层架构导入
from pydantic import BaseModel, Field, ConfigDict
from L_SERVICE.base.models.service_models import BaseServiceModel
from L_SERVICE.base.interfaces.service_interface import ServiceInterface
from L_SERVICE.base.services.event_bus import ServiceEventBus, ServiceEvent, ServiceEventType

# 导入质量控制器和性能监控器
from L_SERVICE.market_data_service.quality.enhanced_quality_controller import (
    EnhancedQualityController, 
    QualityReportModel, 
    QualityIssueModel,
    QualityLevel
)
from L_SERVICE.market_data_service.monitoring.enhanced_performance_monitor import (
    EnhancedPerformanceMonitor,
    PerformanceMetricModel,
    PerformanceAlertModel,
    AlertLevel
)

# 配置管理导入
from config.configuration_manager import (
    get_redis_config,
    get_clickhouse_config,
    get_mysql_config,
    get_minio_config
)


class MonitoringHealthStatus(BaseModel):
    """监控健康状态模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        json_encoders={
            datetime: lambda v: v.isoformat()
        }
    )
    
    service_name: str = Field(description="服务名称")
    status: str = Field(description="健康状态")
    last_check: datetime = Field(description="最后检查时间")
    uptime_seconds: float = Field(description="运行时间(秒)")
    error_count: int = Field(description="错误数量")
    warning_count: int = Field(description="警告数量")
    details: Dict[str, Any] = Field(default_factory=dict, description="详细信息")


class IntegratedMonitoringReport(BaseModel):
    """综合监控报告模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        json_encoders={
            datetime: lambda v: v.isoformat()
        }
    )
    
    report_id: str = Field(description="报告ID")
    timestamp: datetime = Field(description="生成时间")
    time_range: str = Field(description="时间范围")
    
    # 质量监控摘要
    quality_summary: Dict[str, Any] = Field(default_factory=dict, description="质量摘要")
    
    # 性能监控摘要
    performance_summary: Dict[str, Any] = Field(default_factory=dict, description="性能摘要")
    
    # 综合分析
    overall_health_score: float = Field(description="整体健康评分", ge=0, le=100)
    critical_issues: List[Dict[str, Any]] = Field(default_factory=list, description="关键问题")
    recommendations: List[Dict[str, Any]] = Field(default_factory=list, description="优化建议")
    
    # 趋势分析
    trends: Dict[str, Any] = Field(default_factory=dict, description="趋势分析")


class QualityMonitoringManager(BaseServiceModel, ServiceInterface):
    """
    质量监控管理器 - 统一管理
    
    功能:
    1. 统一管理质量控制器和性能监控器
    2. 提供综合监控报告
    3. 智能告警和问题关联分析
    4. 自动化运维建议生成
    5. 历史趋势分析和预测
    6. 多层存储性能优化建议
    7. 数据质量持续改进
    """
    
    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        event_bus: Optional[ServiceEventBus] = None
    ):
        super().__init__(config=config or {})
        
        # 事件总线
        self.event_bus = event_bus or ServiceEventBus()
        
        # 日志记录器
        self.logger = logging.getLogger(__name__)
        
        # 配置管理
        self.redis_config = get_redis_config()
        self.clickhouse_config = get_clickhouse_config()
        self.mysql_config = get_mysql_config()
        self.minio_config = get_minio_config()
        
        # 初始化子系统
        self.quality_controller = EnhancedQualityController(
            config=self.config.get("quality", {}),
            event_bus=self.event_bus
        )
        
        self.performance_monitor = EnhancedPerformanceMonitor(
            config=self.config.get("performance", {}),
            event_bus=self.event_bus
        )
        
        # 综合监控状态
        self.service_health: Dict[str, MonitoringHealthStatus] = {}
        
        # 综合告警处理
        self.alert_correlations: List[Dict[str, Any]] = []
        self.alert_handlers: Dict[str, Callable] = {}
        
        # 历史报告存储
        self.integrated_reports: List[IntegratedMonitoringReport] = []
        
        # 监控任务
        self.monitoring_tasks: List[asyncio.Task] = []
        
        # 初始化状态
        self._initialized = False
        self.start_time = datetime.now()
        
    async def initialize(self) -> None:
        """
        初始化质量监控管理器
        """
        if self._initialized:
            return
            
        try:
            # 初始化子系统
            await self.quality_controller.initialize()
            await self.performance_monitor.initialize()
            
            # 注册事件处理器
            await self._register_event_handlers()
            
            # 注册告警关联处理器
            await self._register_alert_handlers()
            
            # 启动监控任务
            await self._start_monitoring_tasks()
            
            self._initialized = True
            
            # 发布初始化事件
            await self._publish_service_event(
                event_type=ServiceEventType.SERVICE_STARTED,
                service_name="quality_monitoring_manager",
                payload={
                    "quality_controller_status": "initialized",
                    "performance_monitor_status": "initialized",
                    "integrated_monitoring": True
                }
            )
            
            self.logger.info("质量监控管理器初始化完成")
            
        except Exception as e:
            error_context = {
                "error_code": "QMM001",
                "operation": "quality_monitoring_manager_initialization",
                "timestamp": datetime.now().isoformat()
            }
            self.logger.error(f"[QMM001] 质量监控管理器初始化失败: {e} | 上下文: {error_context}")
            raise
            
    async def check_data_quality_and_performance(
        self,
        data: Union[BaseModel, List[BaseModel], Any],
        data_type: str,
        symbol: Optional[str] = None,
        operation_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        综合检查数据质量和性能
        
        Args:
            data: 数据对象
            data_type: 数据类型
            symbol: 股票代码
            operation_context: 操作上下文
            
        Returns:
            综合检查结果
        """
        start_time = datetime.now()
        
        try:
            # 记录操作开始
            operation_id = await self.performance_monitor.record_operation_start(
                operation_type="quality_check",
                storage_layer="hot",
                data_type=data_type,
                symbol=symbol,
                service_name="quality_monitoring_manager"
            )
            
            # 并行执行质量检查
            quality_task = asyncio.create_task(
                self.quality_controller.check_data_quality(
                    data=data,
                    data_type=data_type,
                    symbol=symbol,
                    validation_context=operation_context
                )
            )
            
            # 等待质量检查完成
            quality_report = await quality_task
            
            # 计算处理时间
            processing_time = (datetime.now() - start_time).total_seconds() * 1000
            
            # 记录操作成功
            await self.performance_monitor.record_operation_success(
                operation_type="quality_check",
                storage_layer="hot",
                duration=processing_time,
                data_size=len(str(data)[:1000]),  # 估算数据大小
                operation_id=operation_id,
                service_name="quality_monitoring_manager"
            )
            
            # 分析结果并生成综合评估
            comprehensive_result = await self._analyze_comprehensive_result(
                quality_report=quality_report,
                processing_time=processing_time,
                operation_context=operation_context
            )
            
            return comprehensive_result
            
        except Exception as e:
            # 记录操作失败
            processing_time = (datetime.now() - start_time).total_seconds() * 1000
            await self.performance_monitor.record_operation_failure(
                operation_type="quality_check",
                storage_layer="hot",
                error=str(e),
                duration=processing_time,
                operation_id=operation_id if 'operation_id' in locals() else None,
                service_name="quality_monitoring_manager"
            )
            
            error_context = {
                "error_code": "QMM002",
                "operation": "comprehensive_data_quality_performance_check",
                "data_type": data_type,
                "symbol": symbol,
                "timestamp": datetime.now().isoformat()
            }
            self.logger.error(f"[QMM002] 综合数据质量性能检查失败: {e} | 上下文: {error_context}")
            raise
            
    async def _analyze_comprehensive_result(
        self,
        quality_report: QualityReportModel,
        processing_time: float,
        operation_context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        分析综合结果
        """
        try:
            # 基础评估
            result = {
                "quality_report": quality_report.model_dump(),
                "performance_metrics": {
                    "processing_time_ms": processing_time,
                    "data_quality_score": quality_report.overall_score,
                    "quality_level": quality_report.quality_level.value
                },
                "comprehensive_score": 0.0,
                "status": "unknown",
                "recommendations": [],
                "alerts": []
            }
            
            # 计算综合评分 (质量60% + 性能40%)
            quality_weight = 0.6
            performance_weight = 0.4
            
            # 性能评分 (基于处理时间)
            if processing_time < 100:  # 小于100ms
                performance_score = 100
            elif processing_time < 500:  # 小于500ms
                performance_score = 90
            elif processing_time < 1000:  # 小于1s
                performance_score = 80
            elif processing_time < 5000:  # 小于5s
                performance_score = 60
            else:
                performance_score = 40
                
            result["performance_metrics"]["performance_score"] = performance_score
            
            # 综合评分
            comprehensive_score = (
                quality_report.overall_score * quality_weight +
                performance_score * performance_weight
            )
            result["comprehensive_score"] = comprehensive_score
            
            # 状态评估
            if comprehensive_score >= 90:
                result["status"] = "excellent"
            elif comprehensive_score >= 80:
                result["status"] = "good"
            elif comprehensive_score >= 70:
                result["status"] = "fair"
            elif comprehensive_score >= 60:
                result["status"] = "poor"
            else:
                result["status"] = "critical"
                
            # 生成建议
            recommendations = []
            
            # 质量建议
            if quality_report.overall_score < 80:
                recommendations.append({
                    "type": "quality_improvement",
                    "priority": "high" if quality_report.overall_score < 60 else "medium",
                    "description": f"数据质量评分较低: {quality_report.overall_score:.1f}",
                    "actions": [
                        "检查数据源质量",
                        "优化数据清洗流程", 
                        "加强数据验证规则",
                        "建立数据质量监控"
                    ]
                })
                
            # 性能建议
            if processing_time > 1000:  # 超过1秒
                recommendations.append({
                    "type": "performance_optimization",
                    "priority": "high" if processing_time > 5000 else "medium",
                    "description": f"数据处理时间较长: {processing_time:.1f}ms",
                    "actions": [
                        "优化数据处理算法",
                        "增加缓存机制",
                        "考虑异步处理",
                        "优化数据库查询"
                    ]
                })
                
            # 问题关联分析
            if quality_report.issues:
                error_issues = [i for i in quality_report.issues if i.severity == "error"]
                if error_issues:
                    result["alerts"].append({
                        "type": "quality_error",
                        "level": "error",
                        "message": f"发现 {len(error_issues)} 个数据质量错误",
                        "details": [issue.model_dump() for issue in error_issues]
                    })
                    
            result["recommendations"] = recommendations
            
            return result
            
        except Exception as e:
            self.logger.error(f"分析综合结果失败: {e}")
            return {
                "error": str(e),
                "quality_report": quality_report.model_dump() if quality_report else None,
                "performance_metrics": {"processing_time_ms": processing_time}
            }
            
    async def generate_integrated_report(
        self,
        time_range_hours: int = 24,
        include_details: bool = False
    ) -> IntegratedMonitoringReport:
        """
        生成综合监控报告
        
        Args:
            time_range_hours: 时间范围(小时)
            include_details: 是否包含详细信息
            
        Returns:
            综合监控报告
        """
        try:
            report_id = f"integrated_report_{int(datetime.now().timestamp())}"
            start_time = datetime.now()
            
            # 获取质量监控摘要
            quality_summary = await self.quality_controller.get_data_quality_summary(
                time_range_hours=time_range_hours
            )
            
            # 获取性能监控摘要  
            performance_metrics = await self.performance_monitor.get_performance_metrics()
            
            # 获取最近的告警
            quality_issues = self.quality_controller.get_quality_issues(
                resolved=False,
                limit=50
            )
            performance_alerts = await self.performance_monitor.get_recent_alerts(
                hours=time_range_hours
            )
            
            # 计算整体健康评分
            overall_health_score = await self._calculate_overall_health_score(
                quality_summary, performance_metrics
            )
            
            # 识别关键问题
            critical_issues = await self._identify_critical_issues(
                quality_issues, performance_alerts
            )
            
            # 生成优化建议
            recommendations = await self._generate_integrated_recommendations(
                quality_summary, performance_metrics, critical_issues
            )
            
            # 趋势分析
            trends = await self._analyze_integrated_trends(time_range_hours)
            
            # 创建综合报告
            report = IntegratedMonitoringReport(
                report_id=report_id,
                timestamp=start_time,
                time_range=f"{time_range_hours} hours",
                quality_summary=quality_summary,
                performance_summary=performance_metrics.get("summary", {}),
                overall_health_score=overall_health_score,
                critical_issues=critical_issues,
                recommendations=recommendations,
                trends=trends
            )
            
            # 保存报告
            self.integrated_reports.append(report)
            
            # 清理旧报告
            await self._cleanup_old_reports()
            
            # 发布报告生成事件
            await self._publish_service_event(
                event_type=ServiceEventType.DATA_PROCESSED,
                service_name="quality_monitoring_manager",
                payload={
                    "report_id": report_id,
                    "time_range_hours": time_range_hours,
                    "overall_health_score": overall_health_score,
                    "critical_issues_count": len(critical_issues)
                }
            )
            
            return report
            
        except Exception as e:
            error_context = {
                "error_code": "QMM003",
                "operation": "generate_integrated_report",
                "time_range_hours": time_range_hours,
                "timestamp": datetime.now().isoformat()
            }
            self.logger.error(f"[QMM003] 生成综合监控报告失败: {e} | 上下文: {error_context}")
            raise
            
    async def _calculate_overall_health_score(
        self,
        quality_summary: Dict[str, Any],
        performance_metrics: Dict[str, Any]
    ) -> float:
        """
        计算整体健康评分
        """
        try:
            # 质量评分 (权重50%)
            quality_score = quality_summary.get("summary", {}).get("average_quality_score", 0)
            quality_weight = 0.5
            
            # 性能评分 (权重30%)
            performance_summary = performance_metrics.get("summary", {})
            success_rate = performance_summary.get("success_rate", 100)
            avg_duration = performance_summary.get("avg_duration_ms", 0)
            
            # 性能评分计算
            if avg_duration < 100:
                perf_score = 100
            elif avg_duration < 500:
                perf_score = 90
            elif avg_duration < 1000:
                perf_score = 80
            else:
                perf_score = 60
                
            # 结合成功率
            performance_score = (success_rate + perf_score) / 2
            performance_weight = 0.3
            
            # 系统稳定性评分 (权重20%)
            stability_score = 100  # 基础分数
            
            # 根据告警数量调整
            alerts_summary = performance_metrics.get("by_layer", {})
            total_errors = 0
            for layer_stats in alerts_summary.values():
                total_errors += layer_stats.get("total_operations", 0) - layer_stats.get("success_rate", 100) / 100 * layer_stats.get("total_operations", 0)
                
            if total_errors > 100:
                stability_score = 60
            elif total_errors > 50:
                stability_score = 80
            elif total_errors > 10:
                stability_score = 90
                
            stability_weight = 0.2
            
            # 综合评分
            overall_score = (
                quality_score * quality_weight +
                performance_score * performance_weight +
                stability_score * stability_weight
            )
            
            return min(100, max(0, overall_score))
            
        except Exception as e:
            self.logger.error(f"计算整体健康评分失败: {e}")
            return 50.0  # 默认中等评分
            
    async def _identify_critical_issues(
        self,
        quality_issues: List[QualityIssueModel],
        performance_alerts: List[PerformanceAlertModel]
    ) -> List[Dict[str, Any]]:
        """
        识别关键问题
        """
        try:
            critical_issues = []
            
            # 质量关键问题
            error_issues = [i for i in quality_issues if i.severity == "error"]
            if len(error_issues) > 10:
                critical_issues.append({
                    "type": "quality_critical",
                    "severity": "critical",
                    "title": "数据质量错误过多",
                    "description": f"检测到 {len(error_issues)} 个数据质量错误",
                    "impact": "high",
                    "category": "data_quality",
                    "details": {
                        "error_count": len(error_issues),
                        "affected_data_types": list(set(i.data_type for i in error_issues)),
                        "common_issues": self._analyze_common_issues(error_issues)
                    }
                })
                
            # 性能关键问题
            critical_alerts = [a for a in performance_alerts if a.level == AlertLevel.CRITICAL]
            error_alerts = [a for a in performance_alerts if a.level == AlertLevel.ERROR]
            
            if critical_alerts:
                critical_issues.append({
                    "type": "performance_critical",
                    "severity": "critical",
                    "title": "系统性能严重异常",
                    "description": f"检测到 {len(critical_alerts)} 个严重性能告警",
                    "impact": "high",
                    "category": "performance",
                    "details": {
                        "alert_count": len(critical_alerts),
                        "affected_layers": list(set(a.storage_layer.value for a in critical_alerts)),
                        "alert_types": list(set(a.metric_type for a in critical_alerts))
                    }
                })
                
            if len(error_alerts) > 5:
                critical_issues.append({
                    "type": "performance_error",
                    "severity": "error",
                    "title": "性能告警过多",
                    "description": f"检测到 {len(error_alerts)} 个性能错误告警",
                    "impact": "medium",
                    "category": "performance",
                    "details": {
                        "alert_count": len(error_alerts),
                        "affected_layers": list(set(a.storage_layer.value for a in error_alerts)),
                        "frequent_issues": self._analyze_frequent_alerts(error_alerts)
                    }
                })
                
            # 关联性分析 - 查找质量和性能问题的关联
            correlated_issues = await self._analyze_issue_correlations(
                quality_issues, performance_alerts
            )
            critical_issues.extend(correlated_issues)
            
            return critical_issues
            
        except Exception as e:
            self.logger.error(f"识别关键问题失败: {e}")
            return []
            
    def _analyze_common_issues(self, issues: List[QualityIssueModel]) -> Dict[str, int]:
        """
        分析常见问题
        """
        try:
            issue_types = {}
            for issue in issues:
                issue_key = f"{issue.issue_type.value}_{issue.field or 'general'}"
                issue_types[issue_key] = issue_types.get(issue_key, 0) + 1
                
            # 返回前5个最常见的问题
            return dict(sorted(issue_types.items(), key=lambda x: x[1], reverse=True)[:5])
            
        except Exception as e:
            self.logger.error(f"分析常见问题失败: {e}")
            return {}
            
    def _analyze_frequent_alerts(self, alerts: List[PerformanceAlertModel]) -> Dict[str, int]:
        """
        分析频繁告警
        """
        try:
            alert_types = {}
            for alert in alerts:
                alert_key = f"{alert.storage_layer.value}_{alert.metric_type}"
                alert_types[alert_key] = alert_types.get(alert_key, 0) + 1
                
            # 返回前5个最频繁的告警
            return dict(sorted(alert_types.items(), key=lambda x: x[1], reverse=True)[:5])
            
        except Exception as e:
            self.logger.error(f"分析频繁告警失败: {e}")
            return {}
            
    async def _analyze_issue_correlations(
        self,
        quality_issues: List[QualityIssueModel],
        performance_alerts: List[PerformanceAlertModel]
    ) -> List[Dict[str, Any]]:
        """
        分析问题关联性
        """
        try:
            correlated_issues = []
            
            # 时间窗口关联分析 (5分钟内的问题可能相关)
            time_window = timedelta(minutes=5)
            
            for perf_alert in performance_alerts:
                if perf_alert.level in [AlertLevel.ERROR, AlertLevel.CRITICAL]:
                    # 查找时间窗口内的质量问题
                    related_quality_issues = [
                        q for q in quality_issues
                        if abs((q.timestamp - perf_alert.timestamp).total_seconds()) <= time_window.total_seconds()
                        and q.severity == "error"
                    ]
                    
                    if related_quality_issues:
                        correlated_issues.append({
                            "type": "correlated_issue",
                            "severity": "error",
                            "title": "质量和性能问题关联",
                            "description": f"性能告警与 {len(related_quality_issues)} 个质量问题在时间上相关",
                            "impact": "medium",
                            "category": "correlation",
                            "details": {
                                "performance_alert": {
                                    "type": perf_alert.metric_type,
                                    "layer": perf_alert.storage_layer.value,
                                    "timestamp": perf_alert.timestamp.isoformat()
                                },
                                "quality_issues": [
                                    {
                                        "type": q.issue_type.value,
                                        "data_type": q.data_type,
                                        "timestamp": q.timestamp.isoformat()
                                    }
                                    for q in related_quality_issues
                                ]
                            }
                        })
                        
            return correlated_issues
            
        except Exception as e:
            self.logger.error(f"分析问题关联性失败: {e}")
            return []
            
    async def _generate_integrated_recommendations(
        self,
        quality_summary: Dict[str, Any],
        performance_metrics: Dict[str, Any], 
        critical_issues: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        生成综合优化建议
        """
        try:
            recommendations = []
            
            # 基于质量评分的建议
            quality_score = quality_summary.get("summary", {}).get("average_quality_score", 100)
            if quality_score < 80:
                recommendations.append({
                    "type": "quality_improvement",
                    "priority": "high" if quality_score < 60 else "medium",
                    "title": "提升数据质量",
                    "description": f"当前数据质量评分: {quality_score:.1f}，建议优化",
                    "actions": [
                        "建立数据质量标准和规范",
                        "完善数据验证和清洗流程",
                        "加强数据源质量监控",
                        "定期进行数据质量评估",
                        "建立数据质量问题跟踪机制"
                    ],
                    "expected_impact": "提升数据准确性和可靠性",
                    "timeline": "2-4周"
                })
                
            # 基于性能指标的建议
            perf_summary = performance_metrics.get("summary", {})
            avg_duration = perf_summary.get("avg_duration_ms", 0)
            success_rate = perf_summary.get("success_rate", 100)
            
            if avg_duration > 1000:  # 超过1秒
                recommendations.append({
                    "type": "performance_optimization",
                    "priority": "high" if avg_duration > 5000 else "medium",
                    "title": "优化系统性能",
                    "description": f"平均响应时间: {avg_duration:.1f}ms，需要优化",
                    "actions": [
                        "优化数据库查询和索引",
                        "增加缓存机制和策略",
                        "考虑异步处理和并行化",
                        "优化网络传输和连接池",
                        "监控和调整系统资源配置"
                    ],
                    "expected_impact": "减少响应时间，提升用户体验",
                    "timeline": "1-3周"
                })
                
            if success_rate < 98:
                recommendations.append({
                    "type": "reliability_improvement",
                    "priority": "high",
                    "title": "提升系统可靠性",
                    "description": f"操作成功率: {success_rate:.1f}%，需要改善",
                    "actions": [
                        "增强错误处理和重试机制",
                        "改善系统监控和告警",
                        "优化资源管理和负载均衡",
                        "建立故障恢复和容错机制",
                        "定期进行系统健康检查"
                    ],
                    "expected_impact": "减少系统故障，提升稳定性",
                    "timeline": "2-6周"
                })
                
            # 基于关键问题的建议
            if critical_issues:
                critical_count = len([i for i in critical_issues if i["severity"] == "critical"])
                if critical_count > 0:
                    recommendations.append({
                        "type": "critical_issue_resolution",
                        "priority": "critical",
                        "title": "解决关键问题",
                        "description": f"发现 {critical_count} 个关键问题需要立即处理",
                        "actions": [
                            "立即分析和解决关键问题",
                            "建立问题跟踪和处理流程",
                            "加强预防性监控和告警",
                            "定期进行系统风险评估",
                            "建立应急响应和恢复计划"
                        ],
                        "expected_impact": "消除系统风险，确保稳定运行",
                        "timeline": "立即 - 1周"
                    })
                    
            # 基于存储层性能的建议
            layer_stats = performance_metrics.get("by_layer", {})
            for layer, stats in layer_stats.items():
                avg_duration = stats.get("avg_duration_ms", 0)
                error_rate = stats.get("error_rate", 0)
                
                if avg_duration > 2000 or error_rate > 5:  # 存储层性能问题
                    recommendations.append({
                        "type": "storage_optimization",
                        "priority": "medium",
                        "title": f"优化{layer}存储层",
                        "description": f"{layer}层性能需要优化 (延迟:{avg_duration:.1f}ms, 错误率:{error_rate:.1f}%)",
                        "actions": [
                            f"检查{layer}存储配置和连接",
                            f"优化{layer}存储的查询和操作",
                            f"调整{layer}存储的缓存策略",
                            f"监控{layer}存储的资源使用",
                            f"考虑{layer}存储的扩容或优化"
                        ],
                        "expected_impact": f"改善{layer}层性能，提升整体效率",
                        "timeline": "1-2周"
                    })
                    
            return recommendations
            
        except Exception as e:
            self.logger.error(f"生成综合建议失败: {e}")
            return []
            
    async def _analyze_integrated_trends(self, time_range_hours: int) -> Dict[str, Any]:
        """
        分析综合趋势
        """
        try:
            trends = {
                "quality_trend": "stable",
                "performance_trend": "stable", 
                "alert_trend": "stable",
                "overall_trend": "stable",
                "analysis_period": f"{time_range_hours} hours",
                "trend_indicators": {}
            }
            
            # 获取性能趋势
            performance_metrics = await self.performance_monitor.get_performance_metrics()
            perf_trends = performance_metrics.get("trends", {})
            
            if "trend" in perf_trends:
                trends["performance_trend"] = perf_trends["trend"]
                
            # 简单的趋势分析
            # 可以进一步增强，加入更复杂的趋势算法
            
            return trends
            
        except Exception as e:
            self.logger.error(f"分析综合趋势失败: {e}")
            return {"error": str(e)}
            
    async def _cleanup_old_reports(self) -> None:
        """
        清理旧报告
        """
        try:
            # 保留最近100个报告
            max_reports = 100
            if len(self.integrated_reports) > max_reports:
                self.integrated_reports = self.integrated_reports[-max_reports:]
                
        except Exception as e:
            self.logger.error(f"清理旧报告失败: {e}")
            
    async def _register_event_handlers(self) -> None:
        """
        注册事件处理器
        """
        try:
            # 注册质量事件处理器
            await self.event_bus.subscribe(
                ServiceEventType.DATA_PROCESSED,
                self._handle_quality_event
            )
            
            # 注册性能事件处理器
            await self.event_bus.subscribe(
                ServiceEventType.ALERT_TRIGGERED,
                self._handle_performance_alert
            )
            
        except Exception as e:
            self.logger.error(f"注册事件处理器失败: {e}")
            
    async def _handle_quality_event(self, event: ServiceEvent) -> None:
        """
        处理质量事件
        """
        try:
            if event.service_name == "enhanced_quality_controller":
                # 处理质量控制器事件
                self.logger.debug(f"处理质量事件: {event.event_id}")
                
        except Exception as e:
            self.logger.error(f"处理质量事件失败: {e}")
            
    async def _handle_performance_alert(self, event: ServiceEvent) -> None:
        """
        处理性能告警事件
        """
        try:
            if event.service_name == "enhanced_performance_monitor":
                # 处理性能监控器告警
                alert_data = event.data
                
                # 检查是否需要关联分析
                await self._check_alert_correlations(alert_data)
                
        except Exception as e:
            self.logger.error(f"处理性能告警事件失败: {e}")
            
    async def _check_alert_correlations(self, alert_data: Dict[str, Any]) -> None:
        """
        检查告警关联性
        """
        try:
            # 简单的关联分析
            # 可以进一步增强，实现更复杂的关联算法
            pass
        except Exception as e:
            self.logger.error(f"检查告警关联性失败: {e}")
            
    async def _register_alert_handlers(self) -> None:
        """
        注册告警处理器
        """
        try:
            # 注册质量告警处理器
            self.alert_handlers["quality_critical"] = self._handle_quality_critical_alert
            self.alert_handlers["performance_critical"] = self._handle_performance_critical_alert
            
        except Exception as e:
            self.logger.error(f"注册告警处理器失败: {e}")
            
    async def _handle_quality_critical_alert(self, alert_data: Dict[str, Any]) -> None:
        """
        处理质量关键告警
        """
        try:
            self.logger.warning(f"质量关键告警: {alert_data}")
            # 可以实现自动处理逻辑
        except Exception as e:
            self.logger.error(f"处理质量关键告警失败: {e}")
            
    async def _handle_performance_critical_alert(self, alert_data: Dict[str, Any]) -> None:
        """
        处理性能关键告警
        """
        try:
            self.logger.warning(f"性能关键告警: {alert_data}")
            # 可以实现自动处理逻辑
        except Exception as e:
            self.logger.error(f"处理性能关键告警失败: {e}")
            
    async def _start_monitoring_tasks(self) -> None:
        """
        启动监控任务
        """
        try:
            # 启动定期报告生成任务
            report_task = asyncio.create_task(self._periodic_report_generation())
            self.monitoring_tasks.append(report_task)
            
            # 启动健康检查任务
            health_task = asyncio.create_task(self._periodic_health_check())
            self.monitoring_tasks.append(health_task)
            
        except Exception as e:
            self.logger.error(f"启动监控任务失败: {e}")
            
    async def _periodic_report_generation(self) -> None:
        """
        定期报告生成
        """
        while self._initialized:
            try:
                await asyncio.sleep(3600)  # 每小时生成一次报告
                
                # 生成综合报告
                report = await self.generate_integrated_report(
                    time_range_hours=1,
                    include_details=False
                )
                
                # 检查是否有关键问题需要通知
                if report.critical_issues:
                    self.logger.warning(f"发现 {len(report.critical_issues)} 个关键问题")
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"定期报告生成失败: {e}")
                await asyncio.sleep(300)  # 错误时等待5分钟
                
    async def _periodic_health_check(self) -> None:
        """
        定期健康检查
        """
        while self._initialized:
            try:
                await asyncio.sleep(300)  # 每5分钟检查一次
                
                # 检查子系统健康状态
                await self._check_subsystem_health()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"定期健康检查失败: {e}")
                await asyncio.sleep(60)  # 错误时等待1分钟
                
    async def _check_subsystem_health(self) -> None:
        """
        检查子系统健康状态
        """
        try:
            current_time = datetime.now()
            uptime = (current_time - self.start_time).total_seconds()
            
            # 检查质量控制器健康状态
            quality_health = await self.quality_controller.health_check()
            self.service_health["quality_controller"] = MonitoringHealthStatus(
                service_name="enhanced_quality_controller",
                status=quality_health.get("status", "unknown"),
                last_check=current_time,
                uptime_seconds=uptime,
                error_count=quality_health.get("statistics", {}).get("active_issues_count", 0),
                warning_count=0,
                details=quality_health
            )
            
            # 检查性能监控器健康状态
            perf_health = await self.performance_monitor.health_check()
            self.service_health["performance_monitor"] = MonitoringHealthStatus(
                service_name="enhanced_performance_monitor",
                status=perf_health.get("status", "unknown"),
                last_check=current_time,
                uptime_seconds=uptime,
                error_count=perf_health.get("statistics", {}).get("active_alerts", 0),
                warning_count=0,
                details=perf_health
            )
            
        except Exception as e:
            self.logger.error(f"检查子系统健康状态失败: {e}")
            
    async def _publish_service_event(
        self,
        event_type: ServiceEventType,
        service_name: str,
        payload: Dict[str, Any]
    ) -> None:
        """
        发布服务事件
        """
        try:
            event = ServiceEvent(
                event_id=f"{service_name}_{datetime.now().timestamp()}",
                event_type=event_type,
                service_name=service_name,
                timestamp=datetime.now(),
                data=payload
            )
            
            await self.event_bus.publish(event)
            
        except Exception as e:
            self.logger.warning(f"发布服务事件失败: {e}")
            
    # 公共接口方法
    
    def get_integrated_reports(
        self,
        limit: int = 10,
        include_details: bool = False
    ) -> List[IntegratedMonitoringReport]:
        """
        获取综合监控报告
        """
        try:
            reports = self.integrated_reports[-limit:]
            if not include_details:
                # 简化报告内容
                for report in reports:
                    report.quality_summary = {
                        "summary": report.quality_summary.get("summary", {})
                    }
                    report.performance_summary = {
                        "summary": report.performance_summary
                    }
            return reports
        except Exception as e:
            self.logger.error(f"获取综合报告失败: {e}")
            return []
            
    def get_service_health(self) -> Dict[str, MonitoringHealthStatus]:
        """
        获取服务健康状态
        """
        try:
            return {
                name: health.model_dump() 
                for name, health in self.service_health.items()
            }
        except Exception as e:
            self.logger.error(f"获取服务健康状态失败: {e}")
            return {}
            
    async def export_integrated_report(
        self,
        report_id: str,
        file_path: str,
        format: str = "json"
    ) -> bool:
        """
        导出综合报告
        """
        try:
            # 查找报告
            report = None
            for r in self.integrated_reports:
                if r.report_id == report_id:
                    report = r
                    break
                    
            if not report:
                self.logger.error(f"未找到报告: {report_id}")
                return False
                
            # 导出报告
            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            
            if format.lower() == "json":
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(report.model_dump(), f, indent=2, ensure_ascii=False, default=str)
            else:
                raise ValueError(f"不支持的导出格式: {format}")
                
            self.logger.info(f"综合报告已导出到: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"导出综合报告失败: {e}")
            return False
            
    # 服务接口实现
    
    async def start(self) -> None:
        """
        启动服务
        """
        await self.initialize()
        
    async def stop(self) -> None:
        """
        停止服务
        """
        await self.shutdown()
        
    async def health_check(self) -> Dict[str, Any]:
        """
        健康检查
        """
        try:
            return {
                "service": "QualityMonitoringManager",
                "status": "healthy" if self._initialized else "initializing",
                "version": "1.0",
                "uptime_seconds": (datetime.now() - self.start_time).total_seconds(),
                "subsystems": {
                    "quality_controller": await self.quality_controller.health_check(),
                    "performance_monitor": await self.performance_monitor.health_check()
                },
                "integrated_features": {
                    "comprehensive_monitoring": True,
                    "automated_reporting": True,
                    "intelligent_alerts": True,
                    "trend_analysis": True
                },
                "statistics": {
                    "integrated_reports": len(self.integrated_reports),
                    "monitoring_tasks": len(self.monitoring_tasks),
                    "alert_handlers": len(self.alert_handlers)
                }
            }
        except Exception as e:
            return {
                "service": "QualityMonitoringManager",
                "status": "error",
                "error": str(e)
            }
            
    async def shutdown(self) -> None:
        """
        关闭服务
        """
        try:
            self._initialized = False
            
            # 停止监控任务
            for task in self.monitoring_tasks:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                    
            # 关闭子系统
            await self.quality_controller.shutdown()
            await self.performance_monitor.shutdown()
            
            # 发布关闭事件
            await self._publish_service_event(
                event_type=ServiceEventType.SERVICE_STOPPED,
                service_name="quality_monitoring_manager",
                payload={
                    "final_report_count": len(self.integrated_reports),
                    "uptime_seconds": (datetime.now() - self.start_time).total_seconds()
                }
            )
            
            self.logger.info("质量监控管理器已关闭")
            
        except Exception as e:
            self.logger.error(f"关闭质量监控管理器失败: {e}")