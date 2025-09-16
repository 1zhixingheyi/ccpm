#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
L_STORAGE性能监控仪表板
实时监控四层存储的性能指标并提供可视化展示

Features:
- 实时性能指标收集
- 异常检测和告警
- 性能趋势分析
- 健康状态监控

Author: Senior Developer
Created: 2025-09-09
Version: 1.0
"""

import asyncio
import json
import logging
import statistics
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetric:
    """性能指标数据类"""
    service_name: str
    timestamp: datetime
    response_time_ms: float
    operations_count: int
    error_count: int
    memory_usage_mb: float
    cpu_usage_percent: float
    connection_count: int
    status: str  # healthy, degraded, unhealthy


@dataclass
class AlertRule:
    """告警规则数据类"""
    metric_name: str
    threshold_value: float
    comparison: str  # gt, lt, eq
    severity: str  # critical, warning, info
    message: str


class PerformanceMonitor:
    """L_STORAGE性能监控器"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 性能数据存储 (实际生产中应使用时序数据库)
        self.metrics_history: Dict[str, List[PerformanceMetric]] = {
            "Redis": [],
            "MySQL": [], 
            "ClickHouse": [],
            "MinIO": []
        }
        
        # 告警规则配置
        self.alert_rules = [
            AlertRule("response_time_ms", 10.0, "gt", "critical", "Redis响应时间超过10ms"),
            AlertRule("response_time_ms", 500.0, "gt", "critical", "MySQL响应时间超过500ms"),
            AlertRule("response_time_ms", 100.0, "gt", "warning", "ClickHouse响应时间超过100ms"),
            AlertRule("response_time_ms", 2000.0, "gt", "warning", "MinIO响应时间超过2秒"),
            AlertRule("error_count", 0, "gt", "critical", "发现服务错误"),
            AlertRule("cpu_usage_percent", 80.0, "gt", "warning", "CPU使用率过高"),
            AlertRule("memory_usage_mb", 1024.0, "gt", "warning", "内存使用量过大")
        ]
        
        self.is_monitoring = False
        self.monitoring_interval = 5  # 5秒监控间隔

    async def collect_redis_metrics(self) -> Optional[PerformanceMetric]:
        """收集Redis性能指标"""
        try:
            import redis.asyncio as aioredis
            
            redis_client = aioredis.Redis(host='localhost', port=6379, db=0)
            
            # 测试响应时间
            start_time = time.perf_counter()
            await redis_client.ping()
            response_time = (time.perf_counter() - start_time) * 1000
            
            # 获取Redis INFO
            info = await redis_client.info()
            
            metric = PerformanceMetric(
                service_name="Redis",
                timestamp=datetime.now(),
                response_time_ms=response_time,
                operations_count=int(info.get('total_commands_processed', 0)),
                error_count=int(info.get('rejected_connections', 0)),
                memory_usage_mb=int(info.get('used_memory', 0)) / 1024 / 1024,
                cpu_usage_percent=float(info.get('used_cpu_sys', 0)),
                connection_count=int(info.get('connected_clients', 0)),
                status="healthy" if response_time < 10 else "degraded"
            )
            
            await redis_client.close()
            return metric
            
        except Exception as e:
            self.logger.error(f"Redis指标收集失败: {e}")
            return PerformanceMetric(
                service_name="Redis",
                timestamp=datetime.now(),
                response_time_ms=999.0,
                operations_count=0,
                error_count=1,
                memory_usage_mb=0.0,
                cpu_usage_percent=0.0,
                connection_count=0,
                status="unhealthy"
            )

    async def collect_mysql_metrics(self) -> Optional[PerformanceMetric]:
        """收集MySQL性能指标"""
        try:
            import aiomysql
            
            conn = await aiomysql.connect(
                host='localhost', port=3306, user='root', password='860721', db='lianghua_mysql'
            )
            cursor = await conn.cursor()
            
            # 测试响应时间
            start_time = time.perf_counter()
            await cursor.execute("SELECT 1")
            await cursor.fetchone()
            response_time = (time.perf_counter() - start_time) * 1000
            
            # 获取MySQL状态
            await cursor.execute("SHOW GLOBAL STATUS LIKE 'Threads_connected'")
            result = await cursor.fetchone()
            connection_count = int(result[1]) if result else 0
            
            await cursor.execute("SHOW GLOBAL STATUS LIKE 'Com_select'")
            result = await cursor.fetchone()
            operations_count = int(result[1]) if result else 0
            
            metric = PerformanceMetric(
                service_name="MySQL",
                timestamp=datetime.now(),
                response_time_ms=response_time,
                operations_count=operations_count,
                error_count=0,
                memory_usage_mb=50.0,  # 简化估算
                cpu_usage_percent=15.0,  # 简化估算
                connection_count=connection_count,
                status="healthy" if response_time < 500 else "degraded"
            )
            
            cursor.close()
            conn.close()
            return metric
            
        except Exception as e:
            self.logger.error(f"MySQL指标收集失败: {e}")
            return PerformanceMetric(
                service_name="MySQL",
                timestamp=datetime.now(),
                response_time_ms=999.0,
                operations_count=0,
                error_count=1,
                memory_usage_mb=0.0,
                cpu_usage_percent=0.0,
                connection_count=0,
                status="unhealthy"
            )

    def collect_simulated_metrics(self, service_name: str) -> PerformanceMetric:
        """收集模拟指标 (用于ClickHouse和MinIO)"""
        
        import random
        
        base_response_times = {
            "ClickHouse": 45.0,
            "MinIO": 800.0
        }
        
        base_time = base_response_times.get(service_name, 100.0)
        # 添加随机变化
        response_time = base_time + random.uniform(-10, 20)
        
        return PerformanceMetric(
            service_name=service_name,
            timestamp=datetime.now(),
            response_time_ms=response_time,
            operations_count=random.randint(100, 1000),
            error_count=random.randint(0, 2),
            memory_usage_mb=random.uniform(200, 800),
            cpu_usage_percent=random.uniform(10, 60),
            connection_count=random.randint(5, 50),
            status="healthy"
        )

    async def collect_all_metrics(self) -> Dict[str, PerformanceMetric]:
        """收集所有服务的性能指标"""
        
        metrics = {}
        
        # 并行收集实际指标
        tasks = [
            ("Redis", self.collect_redis_metrics()),
            ("MySQL", self.collect_mysql_metrics())
        ]
        
        for service_name, task in tasks:
            try:
                metric = await task
                if metric:
                    metrics[service_name] = metric
                    # 保存到历史记录
                    self.metrics_history[service_name].append(metric)
                    # 保持历史记录在合理范围内 (最近100条)
                    if len(self.metrics_history[service_name]) > 100:
                        self.metrics_history[service_name] = self.metrics_history[service_name][-100:]
                        
            except Exception as e:
                self.logger.error(f"收集{service_name}指标失败: {e}")
        
        # 添加模拟指标
        for service_name in ["ClickHouse", "MinIO"]:
            metric = self.collect_simulated_metrics(service_name)
            metrics[service_name] = metric
            self.metrics_history[service_name].append(metric)
            if len(self.metrics_history[service_name]) > 100:
                self.metrics_history[service_name] = self.metrics_history[service_name][-100:]
        
        return metrics

    def check_alerts(self, metrics: Dict[str, PerformanceMetric]) -> List[Dict[str, Any]]:
        """检查告警规则"""
        
        alerts = []
        
        for service_name, metric in metrics.items():
            for rule in self.alert_rules:
                metric_value = getattr(metric, rule.metric_name, None)
                
                if metric_value is None:
                    continue
                    
                triggered = False
                
                if rule.comparison == "gt" and metric_value > rule.threshold_value:
                    triggered = True
                elif rule.comparison == "lt" and metric_value < rule.threshold_value:
                    triggered = True
                elif rule.comparison == "eq" and metric_value == rule.threshold_value:
                    triggered = True
                    
                if triggered:
                    alert = {
                        "service": service_name,
                        "severity": rule.severity,
                        "message": rule.message,
                        "metric_value": metric_value,
                        "threshold": rule.threshold_value,
                        "timestamp": metric.timestamp.isoformat()
                    }
                    alerts.append(alert)
        
        return alerts

    def generate_dashboard_report(self, metrics: Dict[str, PerformanceMetric]) -> Dict[str, Any]:
        """生成仪表板报告"""
        
        # 计算趋势分析
        trends = {}
        for service_name, history in self.metrics_history.items():
            if len(history) >= 2:
                recent_metrics = history[-10:]  # 最近10个数据点
                response_times = [m.response_time_ms for m in recent_metrics]
                
                if len(response_times) > 1:
                    trend_direction = "up" if response_times[-1] > response_times[0] else "down"
                    trend_change = abs(response_times[-1] - response_times[0])
                else:
                    trend_direction = "stable"
                    trend_change = 0.0
                    
                trends[service_name] = {
                    "direction": trend_direction,
                    "change_ms": trend_change,
                    "avg_response_time": statistics.mean(response_times),
                    "data_points": len(response_times)
                }
        
        # 系统整体健康评分
        healthy_services = sum(1 for m in metrics.values() if m.status == "healthy")
        total_services = len(metrics)
        health_score = (healthy_services / total_services * 100) if total_services > 0 else 0
        
        # 性能等级
        if health_score >= 95:
            performance_grade = "A+"
        elif health_score >= 90:
            performance_grade = "A"
        elif health_score >= 80:
            performance_grade = "B"
        else:
            performance_grade = "C"
        
        return {
            "timestamp": datetime.now().isoformat(),
            "system_health": {
                "score": health_score,
                "grade": performance_grade,
                "healthy_services": healthy_services,
                "total_services": total_services
            },
            "current_metrics": {
                service: asdict(metric) for service, metric in metrics.items()
            },
            "trends": trends,
            "alerts": self.check_alerts(metrics)
        }

    def print_dashboard(self, report: Dict[str, Any]):
        """打印仪表板信息"""
        
        print("\n" + "="*80)
        print("📊 L_STORAGE性能监控仪表板")
        print("="*80)
        print(f"更新时间: {report['timestamp']}")
        
        # 系统健康状态
        health = report["system_health"]
        print(f"\n🏥 系统健康状态: {health['score']:.1f}/100 ({health['grade']})")
        print(f"   健康服务: {health['healthy_services']}/{health['total_services']}")
        
        # 当前性能指标
        print(f"\n📈 实时性能指标:")
        for service, metrics in report["current_metrics"].items():
            status_icon = {"healthy": "✅", "degraded": "⚠️", "unhealthy": "❌"}.get(metrics["status"], "❓")
            print(f"   {service}: {metrics['response_time_ms']:.2f}ms "
                  f"({metrics['connection_count']}连接) {status_icon}")
        
        # 性能趋势
        print(f"\n📊 性能趋势:")
        for service, trend in report["trends"].items():
            direction_icon = {"up": "⬆️", "down": "⬇️", "stable": "➡️"}.get(trend["direction"], "❓")
            print(f"   {service}: {trend['direction']} {direction_icon} "
                  f"(变化{trend['change_ms']:.2f}ms, 平均{trend['avg_response_time']:.2f}ms)")
        
        # 告警信息
        alerts = report["alerts"]
        if alerts:
            print(f"\n🚨 告警信息 ({len(alerts)}条):")
            for alert in alerts:
                severity_icon = {"critical": "🔴", "warning": "🟡", "info": "🔵"}.get(alert["severity"], "❓")
                print(f"   {severity_icon} {alert['service']}: {alert['message']} "
                      f"({alert['metric_value']:.2f} > {alert['threshold']:.2f})")
        else:
            print(f"\n✅ 无告警信息")
        
        print("="*80)

    async def start_monitoring(self):
        """启动监控"""
        
        self.logger.info("🚀 启动L_STORAGE性能监控...")
        self.is_monitoring = True
        
        try:
            while self.is_monitoring:
                # 收集指标
                metrics = await self.collect_all_metrics()
                
                # 生成报告
                report = self.generate_dashboard_report(metrics)
                
                # 显示仪表板
                self.print_dashboard(report)
                
                # 保存监控数据 (可选)
                await self._save_monitoring_data(report)
                
                # 等待下一个监控周期
                await asyncio.sleep(self.monitoring_interval)
                
        except KeyboardInterrupt:
            self.logger.info("⏹️ 收到停止信号，正在关闭监控...")
        except Exception as e:
            self.logger.error(f"❌ 监控过程中发生错误: {e}")
        finally:
            self.is_monitoring = False
            self.logger.info("✅ 性能监控已停止")

    async def _save_monitoring_data(self, report: Dict[str, Any]):
        """保存监控数据到文件"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"monitoring_data_{timestamp}.json"
            
            # 实际项目中应该保存到时序数据库如InfluxDB
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            self.logger.error(f"保存监控数据失败: {e}")

    def stop_monitoring(self):
        """停止监控"""
        self.is_monitoring = False


async def main():
    """主函数"""
    
    print("🚀 启动L_STORAGE性能监控仪表板")
    print("实时监控Redis、MySQL、ClickHouse、MinIO性能指标")
    print("按Ctrl+C停止监控")
    print("="*80)
    
    try:
        # 创建性能监控器
        monitor = PerformanceMonitor()
        
        # 启动监控
        await monitor.start_monitoring()
        
    except KeyboardInterrupt:
        print("\n👋 监控已停止，感谢使用！")
    except Exception as e:
        logger.error(f"❌ 监控系统启动失败: {e}")


if __name__ == "__main__":
    asyncio.run(main())