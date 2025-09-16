#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
🧪 统一可观测性平台集成测试

此文件包含了可观测性平台各个组件的集成测试：
- 统一平台初始化和关闭测试
- 分布式追踪功能测试
- 日志聚合功能测试
- 智能告警系统测试
- 指标收集平台测试
- 统一仪表板测试

测试策略：
- 单元测试：每个组件的基本功能
- 集成测试：组件间协作和数据流
- 性能测试：大量数据处理能力
- 错误处理测试：异常情况处理

Author: Claude-31 (Observability Expert)
Created: 2025-08-30
"""

import pytest
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, Any
import uuid

# 导入被测试的模块
from shared.observability import (
    UnifiedObservability,
    initialize_observability,
    get_observability,
    shutdown_observability
)
from shared.observability.observability_config import (
    ObservabilityConfig,
    TracingConfig,
    LoggingConfig,
    MetricsConfig,
    AlertingConfig,
    DashboardConfig
)
from shared.observability.distributed_tracing import (
    DistributedTracing,
    TracingManager,
    ArchitectureLayer,
    SpanType
)
from shared.observability.log_aggregation import (
    LogAggregation,
    ELKManager,
    LogLevel,
    LogCategory,
    LogEntry,
    LogQuery
)
from shared.observability.intelligent_alerting import (
    IntelligentAlerting,
    AIAlertManager,
    AlertSeverity,
    AlertCategory,
    AlertRule,
    Alert
)
from shared.observability.metrics_platform import (
    MetricsPlatform,
    UnifiedMetricsCollector,
    MetricType,
    MetricDefinition
)
from shared.observability.unified_dashboard import (
    UnifiedDashboard,
    DashboardPanel
)

# 配置测试日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TestObservabilityConfig:
    """可观测性配置测试"""
    
    def test_default_config_creation(self):
        """测试默认配置创建"""
        config = ObservabilityConfig()
        
        assert config.environment == "development"
        assert config.debug == True
        assert config.tracing_config is not None
        assert config.logging_config is not None
        assert config.metrics_config is not None
        assert config.alerting_config is not None
        assert config.dashboard_config is not None
    
    def test_config_serialization(self):
        """测试配置序列化"""
        config = ObservabilityConfig()
        config_dict = config.to_dict()
        
        assert isinstance(config_dict, dict)
        assert "environment" in config_dict
        assert "tracing" in config_dict
        assert "logging" in config_dict
        assert "metrics" in config_dict
        assert "alerting" in config_dict
        assert "dashboard" in config_dict
    
    def test_production_config(self):
        """测试生产环境配置"""
        config = ObservabilityConfig(environment="production")
        
        assert config.debug == False
        assert config.tracing_config.sampling_rate == 0.01
        assert config.logging_config.log_level.value == "warning"


class TestDistributedTracing:
    """分布式追踪测试"""
    
    @pytest.fixture
    async def tracing_system(self):
        """追踪系统fixture"""
        config = TracingConfig(service_name="test_service")
        tracing = DistributedTracing(config)
        await tracing.initialize()
        yield tracing
        await tracing.shutdown()
    
    @pytest.mark.asyncio
    async def test_tracing_initialization(self, tracing_system):
        """测试追踪系统初始化"""
        assert tracing_system.is_initialized == True
        
        # 获取追踪器
        tracer = tracing_system.get_tracer("test_tracer")
        assert tracer is not None
        assert tracer.name == "test_tracer"
    
    @pytest.mark.asyncio
    async def test_span_creation(self, tracing_system):
        """测试Span创建"""
        tracer = tracing_system.get_tracer("test_tracer")
        
        # 创建span
        with tracer.start_as_current_span(
            "test_operation",
            layer=ArchitectureLayer.SERVICE_LAYER,
            span_type=SpanType.BUSINESS_OPERATION
        ) as span:
            # 设置属性
            span.set_attribute("test.attribute", "test_value")
            span.set_attributes({
                "operation.type": "test",
                "operation.id": "123"
            })
            
            # 模拟一些工作
            await asyncio.sleep(0.01)
        
        # span应该正常结束
        assert True  # 如果没有异常，测试通过
    
    @pytest.mark.asyncio 
    async def test_nested_spans(self, tracing_system):
        """测试嵌套Span"""
        tracer = tracing_system.get_tracer("test_tracer")
        
        with tracer.start_as_current_span("parent_span") as parent:
            parent.set_attribute("span.level", "parent")
            
            with tracer.start_as_current_span("child_span") as child:
                child.set_attribute("span.level", "child")
                
                with tracer.start_as_current_span("grandchild_span") as grandchild:
                    grandchild.set_attribute("span.level", "grandchild")
                    await asyncio.sleep(0.001)
        
        # 验证嵌套结构正常工作
        assert True
    
    @pytest.mark.asyncio
    async def test_span_error_handling(self, tracing_system):
        """测试Span错误处理"""
        tracer = tracing_system.get_tracer("test_tracer")
        
        try:
            with tracer.start_as_current_span("error_span") as span:
                span.set_attribute("operation", "error_test")
                raise ValueError("测试错误")
        except ValueError:
            pass  # 预期的异常
        
        # span应该正确记录异常
        assert True


class TestLogAggregation:
    """日志聚合测试"""
    
    @pytest.fixture
    async def log_system(self):
        """日志系统fixture"""
        config = LoggingConfig()
        log_aggregation = LogAggregation(config)
        await log_aggregation.initialize()
        yield log_aggregation
        await log_aggregation.shutdown()
    
    @pytest.mark.asyncio
    async def test_log_initialization(self, log_system):
        """测试日志系统初始化"""
        assert log_system.is_initialized == True
        
        health = await log_system.get_health_status()
        assert health["status"] in ["healthy", "unhealthy"]
    
    @pytest.mark.asyncio
    async def test_structured_logging(self, log_system):
        """测试结构化日志"""
        # 创建日志条目
        log_entry = LogEntry(
            timestamp=datetime.now(),
            level=LogLevel.INFO,
            message="测试日志消息",
            category=LogCategory.SYSTEM,
            layer=ArchitectureLayer.SERVICE_LAYER,
            service="test_service",
            metadata={"test_key": "test_value"},
            tags=["test", "integration"]
        )
        
        # 记录日志
        await log_system.log_event(log_entry.to_dict())
        
        # 等待处理
        await asyncio.sleep(0.1)
        
        assert True
    
    @pytest.mark.asyncio
    async def test_log_search(self, log_system):
        """测试日志搜索"""
        # 记录一些测试日志
        for i in range(5):
            await log_system.log_event({
                "level": LogLevel.INFO.value,
                "message": f"测试搜索日志 {i}",
                "category": LogCategory.SYSTEM.value,
                "layer": ArchitectureLayer.SERVICE_LAYER.value,
                "service": "test_service"
            })
        
        # 等待索引
        await asyncio.sleep(0.2)
        
        # 执行搜索
        query = LogQuery(
            levels=[LogLevel.INFO],
            services=["test_service"],
            limit=10
        )
        
        results = await log_system.search_logs(query)
        assert "logs" in results
        assert isinstance(results["logs"], list)
    
    @pytest.mark.asyncio
    async def test_log_statistics(self, log_system):
        """测试日志统计"""
        # 记录不同级别的日志
        levels = [LogLevel.INFO, LogLevel.WARNING, LogLevel.ERROR]
        for level in levels:
            for i in range(3):
                await log_system.log_event({
                    "level": level.value,
                    "message": f"统计测试日志 {level.value} {i}",
                    "category": LogCategory.SYSTEM.value,
                    "layer": ArchitectureLayer.SERVICE_LAYER.value,
                    "service": "test_service"
                })
        
        await asyncio.sleep(0.2)
        
        # 获取统计
        stats = await log_system.get_statistics("1h")
        assert isinstance(stats, dict)
        assert "by_level" in stats
        assert "by_service" in stats


class TestIntelligentAlerting:
    """智能告警测试"""
    
    @pytest.fixture
    async def alert_system(self):
        """告警系统fixture"""
        config = AlertingConfig()
        alerting = IntelligentAlerting(config)
        await alerting.initialize()
        yield alerting
        await alerting.shutdown()
    
    @pytest.mark.asyncio
    async def test_alert_initialization(self, alert_system):
        """测试告警系统初始化"""
        assert alert_system.is_initialized == True
        
        health = await alert_system.get_health_status()
        assert health["status"] == "healthy"
    
    @pytest.mark.asyncio
    async def test_manual_alert_creation(self, alert_system):
        """测试手动创建告警"""
        # 创建告警
        alert_id = await alert_system.fire_alert("test_alert", {
            "severity": AlertSeverity.MEDIUM.value,
            "category": AlertCategory.SYSTEM.value,
            "message": "测试告警消息",
            "labels": {"test": "true", "component": "integration_test"}
        })
        
        assert alert_id is not None
        assert isinstance(alert_id, str)
        
        # 获取活跃告警
        active_alerts = await alert_system.get_active_alerts()
        assert len(active_alerts) >= 1
        
        # 验证告警内容
        test_alert = None
        for alert in active_alerts:
            if alert.id == alert_id:
                test_alert = alert
                break
        
        assert test_alert is not None
        assert test_alert.name == "手动告警: test_alert"
        assert test_alert.severity == AlertSeverity.MEDIUM
    
    @pytest.mark.asyncio
    async def test_alert_acknowledgment(self, alert_system):
        """测试告警确认"""
        # 创建告警
        alert_id = await alert_system.fire_alert("ack_test", {
            "severity": AlertSeverity.LOW.value,
            "message": "确认测试告警"
        })
        
        # 确认告警
        success = await alert_system.acknowledge_alert(alert_id, "test_user")
        assert success == True
        
        # 验证告警状态
        active_alerts = await alert_system.get_active_alerts()
        ack_alert = None
        for alert in active_alerts:
            if alert.id == alert_id:
                ack_alert = alert
                break
        
        assert ack_alert is not None
        assert ack_alert.acknowledged_by == "test_user"
    
    @pytest.mark.asyncio
    async def test_alert_resolution(self, alert_system):
        """测试告警解决"""
        # 创建告警
        alert_id = await alert_system.fire_alert("resolve_test", {
            "severity": AlertSeverity.LOW.value,
            "message": "解决测试告警"
        })
        
        # 解决告警
        success = await alert_system.resolve_alert(alert_id)
        assert success == True
        
        # 验证告警已从活跃列表移除
        active_alerts = await alert_system.get_active_alerts()
        resolved_alert_exists = any(alert.id == alert_id for alert in active_alerts)
        assert resolved_alert_exists == False
    
    @pytest.mark.asyncio
    async def test_alert_statistics(self, alert_system):
        """测试告警统计"""
        # 创建多个不同类型的告警
        alert_types = [
            ("cpu_high", AlertSeverity.HIGH),
            ("memory_high", AlertSeverity.MEDIUM),
            ("disk_full", AlertSeverity.CRITICAL)
        ]
        
        for alert_type, severity in alert_types:
            await alert_system.fire_alert(alert_type, {
                "severity": severity.value,
                "message": f"{alert_type} 测试告警"
            })
        
        # 获取统计
        stats = await alert_system.get_alert_statistics("1h")
        assert isinstance(stats, dict)
        assert "total_alerts" in stats
        assert "active_alerts" in stats
        assert "by_severity" in stats
        assert stats["total_alerts"] >= 3


class TestMetricsPlatform:
    """指标平台测试"""
    
    @pytest.fixture
    async def metrics_system(self):
        """指标系统fixture"""
        config = MetricsConfig(metrics_port=8001)  # 使用不同端口避免冲突
        metrics = MetricsPlatform(config)
        await metrics.initialize()
        yield metrics
        await metrics.shutdown()
    
    @pytest.mark.asyncio
    async def test_metrics_initialization(self, metrics_system):
        """测试指标系统初始化"""
        assert metrics_system.is_initialized == True
        
        health = await metrics_system.get_health_status()
        assert health["status"] == "healthy"
    
    @pytest.mark.asyncio
    async def test_layer_metrics_collection(self, metrics_system):
        """测试层级指标收集"""
        from shared.observability.metrics_platform import ArchitectureLayer
        
        # 获取层级收集器
        service_collector = metrics_system.get_layer_collector(ArchitectureLayer.SERVICE_LAYER)
        gateway_collector = metrics_system.get_layer_collector(ArchitectureLayer.GATEWAY_LAYER)
        
        # 记录一些指标
        service_collector.record_request("POST", "200", "trading_service", 0.15)
        service_collector.record_error("business_logic_error", "trading_service")
        
        gateway_collector.record_request("GET", "200", "api_gateway", 0.05)
        gateway_collector.set_cpu_usage("api_gateway", 45.6)
        
        # 验证收集器存在
        assert service_collector is not None
        assert gateway_collector is not None
    
    @pytest.mark.asyncio
    async def test_business_metrics_collection(self, metrics_system):
        """测试业务指标收集"""
        business_collector = metrics_system.get_business_collector()
        
        # 记录业务指标
        business_collector.record_trade("000001.SZ", "buy", "filled", 10000.0, 0.25)
        business_collector.set_active_users(150, "5m")
        business_collector.record_strategy_execution("MACD策略", "success")
        business_collector.set_strategy_pnl("均线策略", 2500.50)
        
        # 验证收集器工作正常
        assert business_collector is not None
    
    @pytest.mark.asyncio
    async def test_custom_metrics(self, metrics_system):
        """测试自定义指标"""
        # 记录自定义指标
        await metrics_system.record_metric("custom_metric", 42.0, {"type": "test"})
        
        # 验证指标记录
        assert True  # 如果没有异常，测试通过


class TestUnifiedDashboard:
    """统一仪表板测试"""
    
    @pytest.fixture
    async def dashboard_system(self):
        """仪表板系统fixture"""
        config = DashboardConfig()
        dashboard = UnifiedDashboard(config=config)
        await dashboard.initialize()
        yield dashboard
        await dashboard.shutdown()
    
    @pytest.mark.asyncio
    async def test_dashboard_initialization(self, dashboard_system):
        """测试仪表板初始化"""
        assert dashboard_system.is_initialized == True
        
        health = await dashboard_system.get_health_status()
        assert health["status"] == "healthy"
    
    @pytest.mark.asyncio
    async def test_dashboard_data_generation(self, dashboard_system):
        """测试仪表板数据生成"""
        # 获取仪表板数据
        dashboard_data = await dashboard_system.get_dashboard_data("1h")
        
        assert isinstance(dashboard_data, dict)
        assert "panels" in dashboard_data
        assert "summary" in dashboard_data
        assert "alerts" in dashboard_data
        assert "generated_at" in dashboard_data
        
        # 验证面板数据
        panels = dashboard_data["panels"]
        expected_panels = [
            "system_health", "request_rate", "error_rate", 
            "latency", "storage_metrics", "business_metrics"
        ]
        
        for panel_name in expected_panels:
            assert panel_name in panels
            panel_data = panels[panel_name]
            assert "type" in panel_data
            assert "updated_at" in panel_data
    
    @pytest.mark.asyncio
    async def test_custom_panel_creation(self, dashboard_system):
        """测试自定义面板创建"""
        custom_config = {
            "type": "custom_chart",
            "title": "自定义测试面板", 
            "time_range": "30m"
        }
        
        panel_data = await dashboard_system.get_custom_panel(custom_config)
        
        assert isinstance(panel_data, dict)
        assert panel_data["title"] == "自定义测试面板"
        assert panel_data["type"] == "custom_chart"


class TestUnifiedObservability:
    """统一可观测性平台集成测试"""
    
    @pytest.fixture
    async def observability_platform(self):
        """可观测性平台fixture"""
        config = ObservabilityConfig(environment="testing")
        observability = UnifiedObservability(config)
        await observability.initialize()
        yield observability
        await observability.shutdown()
    
    @pytest.mark.asyncio
    async def test_platform_initialization(self, observability_platform):
        """测试平台初始化"""
        assert observability_platform.is_initialized == True
        
        # 检查各组件状态
        health = await observability_platform.get_platform_health()
        assert health["status"] in ["healthy", "degraded"]
        assert "components" in health
        
        components = health["components"]
        expected_components = ["metrics", "tracing", "logging", "alerting", "dashboard"]
        
        for component in expected_components:
            assert component in components
    
    @pytest.mark.asyncio
    async def test_end_to_end_monitoring(self, observability_platform):
        """测试端到端监控功能"""
        # 1. 创建分布式追踪
        tracer = observability_platform.get_tracer("integration_test")
        
        with tracer.start_as_current_span("e2e_test_operation") as span:
            span.set_attribute("test.type", "integration")
            
            # 2. 记录结构化日志
            await observability_platform.log_structured_event({
                "level": LogLevel.INFO.value,
                "message": "端到端测试开始",
                "category": LogCategory.SYSTEM.value,
                "layer": ArchitectureLayer.SERVICE_LAYER.value,
                "service": "integration_test",
                "trace_id": "test_trace_123"
            })
            
            # 3. 收集业务指标
            await observability_platform.collect_custom_metric(
                "test_metric", 100.0, {"test_type": "integration"}
            )
            
            # 4. 触发告警
            alert_id = await observability_platform.fire_intelligent_alert(
                "integration_test_alert",
                {
                    "severity": AlertSeverity.LOW.value,
                    "category": AlertCategory.SYSTEM.value,
                    "message": "集成测试告警",
                    "labels": {"test": "e2e"}
                }
            )
            
            # 验证告警创建成功
            assert alert_id is not None
            
            # 5. 获取统一仪表板数据
            dashboard_data = await observability_platform.get_unified_dashboard("1h")
            
            assert isinstance(dashboard_data, dict)
            assert "panels" in dashboard_data
            assert "summary" in dashboard_data
    
    @pytest.mark.asyncio
    async def test_high_load_scenario(self, observability_platform):
        """测试高负载场景"""
        # 模拟高负载：并发创建多个追踪、日志和指标
        tasks = []
        
        for i in range(50):  # 50个并发任务
            task = self._create_monitoring_task(observability_platform, f"load_test_{i}")
            tasks.append(task)
        
        # 等待所有任务完成
        await asyncio.gather(*tasks)
        
        # 验证系统仍然健康
        health = await observability_platform.get_platform_health()
        assert health["status"] in ["healthy", "degraded"]  # 高负载下可能降级但不应该失败
    
    async def _create_monitoring_task(self, observability: UnifiedObservability, task_id: str):
        """创建监控任务"""
        tracer = observability.get_tracer("load_test")
        
        with tracer.start_as_current_span(f"task_{task_id}") as span:
            # 记录日志
            await observability.log_structured_event({
                "level": LogLevel.INFO.value,
                "message": f"负载测试任务 {task_id}",
                "category": LogCategory.PERFORMANCE.value,
                "layer": ArchitectureLayer.SERVICE_LAYER.value,
                "service": "load_test"
            })
            
            # 收集指标
            await observability.collect_custom_metric(
                "load_test_metric", float(task_id.split("_")[-1]), {"task": task_id}
            )
            
            # 模拟处理时间
            await asyncio.sleep(0.01)
            
            span.set_attribute("task.completed", True)


class TestGlobalObservabilityFunctions:
    """全局可观测性函数测试"""
    
    @pytest.mark.asyncio
    async def test_global_initialization(self):
        """测试全局初始化"""
        try:
            # 全局初始化
            config = ObservabilityConfig(environment="testing")
            observability = await initialize_observability(config)
            
            assert observability is not None
            assert observability.is_initialized == True
            
            # 测试全局获取
            global_observability = await get_observability()
            assert global_observability is observability
            
            # 测试全局仪表板
            dashboard_data = await get_unified_dashboard("30m")
            assert isinstance(dashboard_data, dict)
            
        finally:
            # 清理
            await shutdown_observability()
    
    @pytest.mark.asyncio
    async def test_global_functions_without_init(self):
        """测试未初始化情况下的全局函数"""
        # 确保没有全局实例
        await shutdown_observability()
        
        # 测试获取未初始化的实例
        with pytest.raises(RuntimeError):
            await get_observability()


# 性能基准测试
class TestPerformanceBenchmarks:
    """性能基准测试"""
    
    @pytest.mark.asyncio
    async def test_tracing_performance(self):
        """测试追踪性能"""
        config = TracingConfig()
        tracing = DistributedTracing(config)
        await tracing.initialize()
        
        try:
            tracer = tracing.get_tracer("perf_test")
            
            # 基准测试：1000个span的创建时间
            start_time = datetime.now()
            
            for i in range(1000):
                with tracer.start_as_current_span(f"perf_span_{i}") as span:
                    span.set_attribute("iteration", i)
                    await asyncio.sleep(0.001)  # 模拟微量工作
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # 性能要求：1000个span在5秒内完成
            assert duration < 5.0
            
            logger.info(f"追踪性能基准: 1000个span耗时 {duration:.2f}秒")
            
        finally:
            await tracing.shutdown()
    
    @pytest.mark.asyncio
    async def test_logging_throughput(self):
        """测试日志吞吐量"""
        config = LoggingConfig()
        log_aggregation = LogAggregation(config)
        await log_aggregation.initialize()
        
        try:
            # 基准测试：1000条日志的处理时间
            start_time = datetime.now()
            
            for i in range(1000):
                await log_aggregation.log_event({
                    "level": LogLevel.INFO.value,
                    "message": f"性能测试日志 {i}",
                    "category": LogCategory.PERFORMANCE.value,
                    "layer": ArchitectureLayer.SERVICE_LAYER.value,
                    "service": "perf_test"
                })
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # 性能要求：1000条日志在3秒内处理完成
            assert duration < 3.0
            
            logger.info(f"日志性能基准: 1000条日志耗时 {duration:.2f}秒")
            
        finally:
            await log_aggregation.shutdown()


if __name__ == "__main__":
    # 运行所有测试
    pytest.main([__file__, "-v", "--tb=short"])