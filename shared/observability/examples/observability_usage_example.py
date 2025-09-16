#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
🚀 统一可观测性平台使用示例

此文件展示了如何在量化交易系统中使用统一可观测性平台的各个组件：
- 统一仪表板集成
- 分布式链路追踪
- ELK日志聚合
- 智能告警系统
- 统一指标收集

使用场景覆盖：
- 交易执行全链路监控
- 策略性能监控
- 系统异常检测
- 业务指标收集

Author: Claude-31 (Observability Expert)
Created: 2025-08-30
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List
import random
import time

# 导入可观测性组件
from shared.observability import (
    UnifiedObservability, 
    initialize_observability,
    get_observability,
    get_unified_dashboard,
    start_trace,
    log_event,
    fire_alert
)
from shared.observability.observability_config import ObservabilityConfig
from shared.observability.distributed_tracing import (
    trace_async, 
    trace_sync,
    ArchitectureLayer as TracingLayer,
    SpanType
)
from shared.observability.log_aggregation import (
    LogLevel, 
    LogCategory,
    ArchitectureLayer as LoggingLayer,
    log_system_event,
    log_business_event,
    log_security_event
)
from shared.observability.intelligent_alerting import AlertSeverity, AlertCategory
from shared.observability.metrics_platform import (
    ArchitectureLayer as MetricsLayer,
    metrics_timer,
    metrics_counter
)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TradingSystemExample:
    """量化交易系统可观测性示例"""
    
    def __init__(self):
        self.observability = None
        self.is_running = False
    
    async def initialize(self) -> None:
        """初始化可观测性平台"""
        try:
            # 创建配置
            config = ObservabilityConfig(
                environment="development",
                debug=True
            )
            
            # 初始化可观测性平台
            self.observability = await initialize_observability(config)
            
            logger.info("量化交易系统可观测性平台初始化完成")
            self.is_running = True
            
        except Exception as e:
            logger.error(f"初始化失败: {e}")
            raise
    
    async def run_trading_simulation(self) -> None:
        """运行交易仿真，展示监控功能"""
        if not self.is_running:
            await self.initialize()
        
        logger.info("开始量化交易仿真...")
        
        # 模拟交易会话
        for session_id in range(1, 4):
            await self._simulate_trading_session(f"session_{session_id}")
            await asyncio.sleep(2)  # 会话间隔
        
        # 展示监控数据
        await self._display_monitoring_data()
    
    async def _simulate_trading_session(self, session_id: str) -> None:
        """模拟交易会话"""
        # 获取追踪器
        tracer = self.observability.get_tracer("trading-service")
        
        # 开始分布式追踪
        with tracer.start_as_current_span(
            f"trading_session_{session_id}",
            layer=TracingLayer.SERVICE_LAYER,
            span_type=SpanType.BUSINESS_OPERATION
        ) as span:
            
            span.set_attribute("session.id", session_id)
            span.set_attribute("trading.type", "quantitative")
            
            try:
                # UI层 - 用户操作
                await self._simulate_ui_interaction(session_id, tracer)
                
                # Gateway层 - API网关
                await self._simulate_gateway_processing(session_id, tracer)
                
                # Service层 - 业务逻辑
                await self._simulate_service_execution(session_id, tracer)
                
                # Adapter层 - 外部接口
                await self._simulate_adapter_calls(session_id, tracer)
                
                # Storage层 - 数据存储
                await self._simulate_storage_operations(session_id, tracer)
                
                # 记录成功
                span.set_attribute("session.status", "success")
                
            except Exception as e:
                # 记录异常
                span.record_exception(e)
                span.set_attribute("session.status", "error")
                
                # 触发告警
                await self._trigger_error_alert(session_id, str(e))
                
                raise
    
    @trace_async("ui_interaction", TracingLayer.UI_LAYER, SpanType.HTTP_REQUEST)
    async def _simulate_ui_interaction(self, session_id: str, tracer) -> None:
        """模拟UI层交互"""
        logger.info(f"[{session_id}] UI层 - 用户登录和界面操作")
        
        # 记录业务日志
        await self._log_structured_event({
            "level": LogLevel.INFO.value,
            "message": f"用户开始交易会话: {session_id}",
            "category": LogCategory.BUSINESS.value,
            "layer": LoggingLayer.UI_LAYER.value,
            "service": "web-dashboard",
            "metadata": {
                "session_id": session_id,
                "user_agent": "Chrome/91.0",
                "ip_address": "192.168.1.100"
            }
        })
        
        # 收集UI指标
        ui_collector = self.observability.metrics.get_layer_collector(MetricsLayer.UI_LAYER)
        ui_collector.record_request("GET", "200", "web-dashboard", 0.15)
        
        # 模拟处理时间
        await asyncio.sleep(random.uniform(0.1, 0.3))
    
    @trace_async("gateway_processing", TracingLayer.GATEWAY_LAYER, SpanType.HTTP_REQUEST)
    async def _simulate_gateway_processing(self, session_id: str, tracer) -> None:
        """模拟网关层处理"""
        logger.info(f"[{session_id}] Gateway层 - API认证和路由")
        
        # 记录系统日志
        await self._log_structured_event({
            "level": LogLevel.INFO.value,
            "message": f"API网关处理请求: {session_id}",
            "category": LogCategory.SYSTEM.value,
            "layer": LoggingLayer.GATEWAY_LAYER.value,
            "service": "api-gateway",
            "metadata": {
                "session_id": session_id,
                "endpoint": "/api/v1/trading/execute",
                "auth_type": "jwt"
            }
        })
        
        # 收集网关指标
        gateway_collector = self.observability.metrics.get_layer_collector(MetricsLayer.GATEWAY_LAYER)
        
        # 模拟认证检查
        auth_success = random.choice([True, True, True, False])  # 75%成功率
        if auth_success:
            gateway_collector.record_request("POST", "200", "api-gateway", 0.05)
        else:
            gateway_collector.record_request("POST", "401", "api-gateway", 0.02)
            gateway_collector.record_error("authentication_failed", "api-gateway")
            
            # 记录安全事件
            await self._log_structured_event({
                "level": LogLevel.WARNING.value,
                "message": f"认证失败: {session_id}",
                "category": LogCategory.SECURITY.value,
                "layer": LoggingLayer.GATEWAY_LAYER.value,
                "service": "api-gateway"
            })
            
            raise Exception("认证失败")
        
        await asyncio.sleep(random.uniform(0.02, 0.08))
    
    @metrics_timer("service_execution_duration")
    @trace_async("service_execution", TracingLayer.SERVICE_LAYER, SpanType.BUSINESS_OPERATION)
    async def _simulate_service_execution(self, session_id: str, tracer) -> None:
        """模拟服务层执行"""
        logger.info(f"[{session_id}] Service层 - 策略执行和风控检查")
        
        # 策略选择和执行
        strategies = ["MACD策略", "均线策略", "动量策略"]
        selected_strategy = random.choice(strategies)
        
        with tracer.start_as_current_span("strategy_execution") as strategy_span:
            strategy_span.set_attribute("strategy.name", selected_strategy)
            
            # 记录策略执行
            await self._log_structured_event({
                "level": LogLevel.INFO.value,
                "message": f"执行策略: {selected_strategy}",
                "category": LogCategory.BUSINESS.value,
                "layer": LoggingLayer.SERVICE_LAYER.value,
                "service": "strategy-service",
                "metadata": {
                    "session_id": session_id,
                    "strategy_name": selected_strategy,
                    "symbol": "000001.SZ"
                }
            })
            
            # 模拟策略计算时间
            calculation_time = random.uniform(0.1, 0.5)
            await asyncio.sleep(calculation_time)
            
            strategy_span.set_attribute("calculation.duration_ms", calculation_time * 1000)
            
            # 收集业务指标
            business_collector = self.observability.metrics.get_business_collector()
            business_collector.record_strategy_execution(selected_strategy, "success")
            
            # 模拟交易信号
            signal = random.choice(["buy", "sell", "hold"])
            strategy_span.set_attribute("trading.signal", signal)
            
            if signal != "hold":
                # 执行交易
                await self._execute_trade(session_id, signal, selected_strategy, tracer)
        
        # 收集服务层指标
        service_collector = self.observability.metrics.get_layer_collector(MetricsLayer.SERVICE_LAYER)
        service_collector.record_request("POST", "200", "strategy-service", calculation_time)
    
    async def _execute_trade(self, session_id: str, signal: str, strategy: str, tracer) -> None:
        """执行交易"""
        with tracer.start_as_current_span("trade_execution") as trade_span:
            trade_span.set_attribute("trade.signal", signal)
            trade_span.set_attribute("trade.strategy", strategy)
            
            # 模拟交易参数
            symbol = "000001.SZ"
            volume = random.randint(100, 1000) * 100  # 手数
            price = random.uniform(10.0, 15.0)
            trade_value = volume * price
            
            trade_span.set_attributes({
                "trade.symbol": symbol,
                "trade.volume": volume,
                "trade.price": price,
                "trade.value": trade_value
            })
            
            # 风控检查
            risk_check_passed = random.choice([True, True, True, False])  # 75%通过率
            
            if not risk_check_passed:
                await self._log_structured_event({
                    "level": LogLevel.WARNING.value,
                    "message": f"风控检查未通过: {session_id}",
                    "category": LogCategory.BUSINESS.value,
                    "layer": LoggingLayer.SERVICE_LAYER.value,
                    "service": "risk-service",
                    "metadata": {
                        "session_id": session_id,
                        "symbol": symbol,
                        "reason": "position_limit_exceeded"
                    }
                })
                
                trade_span.set_attribute("risk.check_result", "failed")
                return
            
            # 记录交易执行
            execution_time = random.uniform(0.05, 0.2)
            await asyncio.sleep(execution_time)
            
            # 收集交易指标
            business_collector = self.observability.metrics.get_business_collector()
            business_collector.record_trade(symbol, signal, "filled", trade_value, execution_time)
            
            await self._log_structured_event({
                "level": LogLevel.INFO.value,
                "message": f"交易执行成功: {signal} {volume}股 {symbol}",
                "category": LogCategory.BUSINESS.value,
                "layer": LoggingLayer.SERVICE_LAYER.value,
                "service": "trading-service",
                "metadata": {
                    "session_id": session_id,
                    "symbol": symbol,
                    "side": signal,
                    "volume": volume,
                    "price": price,
                    "value": trade_value
                }
            })
            
            trade_span.set_attribute("trade.status", "filled")
            trade_span.set_attribute("execution.duration_ms", execution_time * 1000)
    
    @trace_async("adapter_calls", TracingLayer.ADAPTER_LAYER, SpanType.EXTERNAL_CALL)
    async def _simulate_adapter_calls(self, session_id: str, tracer) -> None:
        """模拟适配器层调用"""
        logger.info(f"[{session_id}] Adapter层 - 外部API调用")
        
        # 模拟多个外部服务调用
        external_services = [
            {"name": "AKShare", "type": "market_data"},
            {"name": "QMT", "type": "trading"},
            {"name": "TuShare", "type": "fundamental_data"}
        ]
        
        for service in external_services:
            with tracer.start_as_current_span(f"external_{service['name'].lower()}") as ext_span:
                ext_span.set_attributes({
                    "external.service": service["name"],
                    "external.type": service["type"]
                })
                
                # 模拟外部调用
                call_duration = random.uniform(0.1, 0.8)
                await asyncio.sleep(call_duration)
                
                # 模拟调用成功/失败
                success = random.choice([True, True, True, False])  # 75%成功率
                
                adapter_collector = self.observability.metrics.get_layer_collector(MetricsLayer.ADAPTER_LAYER)
                
                if success:
                    adapter_collector.record_request("GET", "200", service["name"].lower(), call_duration)
                    ext_span.set_attribute("external.status", "success")
                    
                    await self._log_structured_event({
                        "level": LogLevel.INFO.value,
                        "message": f"外部服务调用成功: {service['name']}",
                        "category": LogCategory.SYSTEM.value,
                        "layer": LoggingLayer.ADAPTER_LAYER.value,
                        "service": service["name"].lower(),
                        "metadata": {
                            "session_id": session_id,
                            "service_type": service["type"],
                            "duration_ms": call_duration * 1000
                        }
                    })
                else:
                    adapter_collector.record_request("GET", "500", service["name"].lower(), call_duration)
                    adapter_collector.record_error("external_service_error", service["name"].lower())
                    ext_span.set_attribute("external.status", "error")
                    
                    await self._log_structured_event({
                        "level": LogLevel.ERROR.value,
                        "message": f"外部服务调用失败: {service['name']}",
                        "category": LogCategory.ERROR.value,
                        "layer": LoggingLayer.ADAPTER_LAYER.value,
                        "service": service["name"].lower(),
                        "metadata": {
                            "session_id": session_id,
                            "error_type": "connection_timeout"
                        }
                    })
    
    @trace_async("storage_operations", TracingLayer.STORAGE_LAYER, SpanType.DATABASE_QUERY)
    async def _simulate_storage_operations(self, session_id: str, tracer) -> None:
        """模拟存储层操作"""
        logger.info(f"[{session_id}] Storage层 - 四层存储操作")
        
        # 四层存储操作
        storage_layers = [
            {"name": "Redis", "type": "HOT", "operation": "cache_read"},
            {"name": "ClickHouse", "type": "WARM", "operation": "analytics_query"},
            {"name": "MySQL", "type": "COOL", "operation": "transaction_write"},
            {"name": "MinIO", "type": "COLD", "operation": "file_storage"}
        ]
        
        storage_collector = self.observability.metrics.get_layer_collector(MetricsLayer.STORAGE_LAYER)
        
        for storage in storage_layers:
            with tracer.start_as_current_span(f"storage_{storage['type'].lower()}") as storage_span:
                storage_span.set_attributes({
                    "storage.layer": storage["type"],
                    "storage.service": storage["name"],
                    "storage.operation": storage["operation"]
                })
                
                # 模拟不同存储的延迟
                latency_map = {"HOT": 0.005, "WARM": 0.05, "COOL": 0.15, "COLD": 0.8}
                base_latency = latency_map[storage["type"]]
                actual_latency = base_latency + random.uniform(-base_latency*0.3, base_latency*0.5)
                
                await asyncio.sleep(actual_latency)
                
                # 收集存储指标
                storage_collector.record_request(
                    storage["operation"], "200", storage["name"].lower(), actual_latency
                )
                
                storage_span.set_attribute("storage.latency_ms", actual_latency * 1000)
                
                await self._log_structured_event({
                    "level": LogLevel.DEBUG.value,
                    "message": f"存储操作完成: {storage['name']} - {storage['operation']}",
                    "category": LogCategory.PERFORMANCE.value,
                    "layer": LoggingLayer.STORAGE_LAYER.value,
                    "service": storage["name"].lower(),
                    "metadata": {
                        "session_id": session_id,
                        "storage_layer": storage["type"],
                        "operation": storage["operation"],
                        "latency_ms": actual_latency * 1000
                    }
                })
    
    async def _log_structured_event(self, event: Dict[str, Any]) -> None:
        """记录结构化日志事件"""
        try:
            await self.observability.log_structured_event(event)
        except Exception as e:
            logger.error(f"记录日志事件失败: {e}")
    
    async def _trigger_error_alert(self, session_id: str, error_message: str) -> None:
        """触发错误告警"""
        try:
            alert_id = await self.observability.fire_intelligent_alert(
                "session_error",
                {
                    "severity": AlertSeverity.HIGH.value,
                    "category": AlertCategory.BUSINESS.value,
                    "message": f"交易会话错误: {error_message}",
                    "labels": {
                        "session_id": session_id,
                        "component": "trading_system"
                    },
                    "annotations": {
                        "description": f"会话 {session_id} 执行过程中发生错误",
                        "remediation": "检查系统日志并联系技术团队"
                    }
                }
            )
            
            logger.warning(f"已触发告警 {alert_id}: {error_message}")
            
        except Exception as e:
            logger.error(f"触发告警失败: {e}")
    
    async def _display_monitoring_data(self) -> None:
        """展示监控数据"""
        logger.info("=== 监控数据展示 ===")
        
        try:
            # 获取统一仪表板数据
            dashboard_data = await self.observability.get_unified_dashboard("1h")
            
            print("\n📊 统一仪表板摘要:")
            summary = dashboard_data.get("summary", {})
            print(f"  系统状态: {summary.get('system_status', 'unknown')}")
            print(f"  总请求数: {summary.get('total_requests', 0)}")
            print(f"  平均响应时间: {summary.get('avg_response_time', 0)}ms")
            print(f"  错误率: {summary.get('error_rate', 0)}%")
            print(f"  活跃告警: {summary.get('active_alerts', 0)}")
            print(f"  性能评分: {summary.get('performance_score', 0)}")
            
            # 显示告警信息
            alerts = dashboard_data.get("alerts", [])
            if alerts:
                print(f"\n🚨 活跃告警 ({len(alerts)}个):")
                for alert in alerts[:3]:  # 显示前3个
                    print(f"  - [{alert.get('severity', 'unknown').upper()}] {alert.get('name', 'Unknown')}")
                    print(f"    描述: {alert.get('description', 'No description')}")
                    print(f"    时间: {alert.get('created_at', 'Unknown time')}")
            else:
                print("\n✅ 当前无活跃告警")
            
            # 显示各层级状态
            panels = dashboard_data.get("panels", {})
            if "system_health" in panels:
                health_data = panels["system_health"]
                print(f"\n🏥 系统健康状态:")
                print(f"  整体评分: {health_data.get('overall_score', 0)}/100")
                print(f"  系统状态: {health_data.get('status', 'unknown')}")
                
                layers = health_data.get("layers", {})
                for layer_name, layer_health in layers.items():
                    status_emoji = "✅" if layer_health.get("status") == "healthy" else "⚠️"
                    print(f"  {status_emoji} {layer_name}: {layer_health.get('score', 0):.1f}/100")
            
            # 显示性能指标
            if "business_metrics" in panels:
                business_data = panels["business_metrics"]["data"]
                print(f"\n📈 业务指标:")
                print(f"  交易总数: {business_data.get('total_trades', 0)}")
                print(f"  活跃用户: {business_data.get('active_users', 0)}")
                print(f"  交易金额: ¥{business_data.get('trading_volume', 0):,.2f}")
                print(f"  成功率: {business_data.get('success_rate', 0)}%")
            
        except Exception as e:
            logger.error(f"展示监控数据失败: {e}")
    
    async def run_monitoring_demo(self) -> None:
        """运行监控演示"""
        print("🚀 量化交易系统统一可观测性平台演示")
        print("=" * 60)
        
        try:
            # 初始化
            await self.initialize()
            
            print("\n✅ 可观测性平台初始化完成")
            print("📊 监控组件状态:")
            
            # 检查各组件状态
            platform_health = await self.observability.get_platform_health()
            components = platform_health.get("components", {})
            
            for component, status in components.items():
                status_emoji = "✅" if status.get("status") == "healthy" else "❌"
                print(f"  {status_emoji} {component}: {status.get('status', 'unknown')}")
            
            print(f"\n🎯 开始模拟量化交易系统运行...")
            
            # 运行交易仿真
            await self.run_trading_simulation()
            
            print(f"\n🎉 演示完成！")
            print(f"💡 你可以通过以下方式查看更多监控数据:")
            print(f"  - 指标数据: http://localhost:8000/metrics")
            print(f"  - Grafana仪表板: http://localhost:3001")
            print(f"  - Jaeger追踪: http://localhost:16686")
            print(f"  - Kibana日志: http://localhost:5601")
            
        except Exception as e:
            logger.error(f"监控演示失败: {e}")
        finally:
            # 清理资源
            if self.observability:
                await self.observability.shutdown()


async def main():
    """主函数"""
    # 创建并运行演示
    demo = TradingSystemExample()
    await demo.run_monitoring_demo()


if __name__ == "__main__":
    # 运行演示
    asyncio.run(main())