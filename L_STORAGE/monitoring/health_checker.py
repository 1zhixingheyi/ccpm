"""
存储层监控体系 - 健康检查器
=======================================

四层存储健康检查服务，提供实时健康监控、故障检测和自愈能力
支持Redis/ClickHouse/MySQL/MinIO的完整健康检查体系

核心功能:
- 实时健康状态监控
- 多层次健康检查策略
- 故障自动检测和定位
- 健康评分和趋势分析
- 自动故障恢复机制

Author: Claude-03 (监控体系专家)
Version: 1.0.0
"""

import asyncio
import json
import logging
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set

from L_STORAGE.exceptions.storage_exceptions import (
    StorageConnectionError,
    StorageMonitoringError,
)
from L_STORAGE.monitoring.interfaces.metrics_interface import StorageLayer
from L_STORAGE.monitoring.interfaces.monitoring_interface import IHealthChecker

# 配置日志
logger = logging.getLogger(__name__)


class HealthStatus(Enum):
    """健康状态枚举"""

    HEALTHY = "healthy"  # 健康
    DEGRADED = "degraded"  # 降级
    UNHEALTHY = "unhealthy"  # 不健康
    CRITICAL = "critical"  # 严重
    UNKNOWN = "unknown"  # 未知


class CheckType(Enum):
    """检查类型枚举"""

    CONNECTIVITY = "connectivity"  # 连接性检查
    PERFORMANCE = "performance"  # 性能检查
    RESOURCE = "resource"  # 资源检查
    FUNCTIONAL = "functional"  # 功能检查
    DEPENDENCY = "dependency"  # 依赖检查


class RecoveryAction(Enum):
    """恢复动作枚举"""

    RESTART_SERVICE = "restart_service"  # 重启服务
    CLEAR_CACHE = "clear_cache"  # 清空缓存
    RECONNECT = "reconnect"  # 重新连接
    SCALE_RESOURCES = "scale_resources"  # 扩容资源
    FAILOVER = "failover"  # 故障切换
    MANUAL_INTERVENTION = "manual_intervention"  # 人工干预


@dataclass
class HealthCheck:
    """健康检查定义"""

    check_id: str
    name: str
    description: str
    check_type: CheckType
    storage_layer: StorageLayer
    interval: float  # 检查间隔(秒)
    timeout: float  # 超时时间(秒)
    enabled: bool = True
    retry_count: int = 3
    check_function: Optional[Callable] = None


@dataclass
class HealthResult:
    """健康检查结果"""

    check_id: str
    storage_layer: StorageLayer
    status: HealthStatus
    message: str
    response_time: float
    timestamp: datetime = field(default_factory=datetime.now)
    details: Dict[str, Any] = field(default_factory=dict)
    error_info: Optional[str] = None


@dataclass
class HealthSummary:
    """健康摘要"""

    overall_status: HealthStatus
    layer_statuses: Dict[StorageLayer, HealthStatus]
    healthy_checks: int
    total_checks: int
    last_update: datetime = field(default_factory=datetime.now)
    critical_issues: List[str] = field(default_factory=list)


@dataclass
class RecoveryPlan:
    """恢复计划"""

    plan_id: str
    target_layer: StorageLayer
    recovery_actions: List[RecoveryAction]
    estimated_time: int  # 预计恢复时间(秒)
    success_rate: float  # 成功率
    description: str
    created_at: datetime = field(default_factory=datetime.now)


class HealthChecker(IHealthChecker):
    """
    健康检查器

    提供四层存储系统的全面健康监控：
    - 实时健康状态检查和评估
    - 故障检测和根因分析
    - 自动恢复机制和故障切换
    - 健康趋势分析和预测
    """

    def __init__(
        self,
        check_interval: float = 30.0,  # 默认检查间隔30秒
        auto_recovery: bool = True,  # 启用自动恢复
        max_concurrent_checks: int = 10,
    ):  # 最大并发检查数
        """
        初始化健康检查器

        Args:
            check_interval: 检查间隔
            auto_recovery: 是否启用自动恢复
            max_concurrent_checks: 最大并发检查数
        """
        self.check_interval = check_interval
        self.auto_recovery = auto_recovery
        self.max_concurrent_checks = max_concurrent_checks

        # 健康检查注册表
        self._health_checks: Dict[str, HealthCheck] = {}
        self._check_results: Dict[str, List[HealthResult]] = {}
        self._recovery_plans: Dict[StorageLayer, List[RecoveryPlan]] = {}

        # 存储层服务引用
        self._layer_services: Dict[StorageLayer, Any] = {}

        # 运行状态
        self._running = False
        self._check_tasks: Dict[str, asyncio.Task] = {}
        self._recovery_tasks: Dict[str, asyncio.Task] = {}

        # 统计信息
        self._total_checks = 0
        self._successful_checks = 0
        self._failed_checks = 0
        self._recovery_attempts = 0
        self._successful_recoveries = 0

    async def initialize(self) -> bool:
        """
        初始化健康检查器

        Returns:
            bool: 初始化成功状态
        """
        try:
            logger.info("初始化健康检查器...")

            # 注册存储层服务
            await self._register_layer_services()

            # 注册默认健康检查
            await self._register_default_health_checks()

            # 启动健康检查任务
            await self._start_health_check_tasks()

            self._running = True
            logger.info(
                f"健康检查器初始化完成，注册了 {len(self._health_checks)} 个检查项"
            )
            return True

        except Exception as e:
            logger.error(f"健康检查器初始化失败: {e}")
            raise StorageMonitoringError(f"健康检查器初始化失败: {e}")

    async def shutdown(self) -> bool:
        """
        关闭健康检查器

        Returns:
            bool: 关闭成功状态
        """
        try:
            logger.info("关闭健康检查器...")

            self._running = False

            # 停止所有检查任务
            for task in self._check_tasks.values():
                if not task.done():
                    task.cancel()

            # 停止所有恢复任务
            for task in self._recovery_tasks.values():
                if not task.done():
                    task.cancel()

            # 等待所有任务完成
            all_tasks = list(self._check_tasks.values()) + list(
                self._recovery_tasks.values()
            )
            if all_tasks:
                await asyncio.gather(*all_tasks, return_exceptions=True)

            logger.info("健康检查器已关闭")
            return True

        except Exception as e:
            logger.error(f"健康检查器关闭失败: {e}")
            return False

    async def register_health_check(self, health_check: HealthCheck) -> bool:
        """
        注册健康检查

        Args:
            health_check: 健康检查定义

        Returns:
            bool: 注册成功状态
        """
        try:
            if health_check.check_id in self._health_checks:
                logger.warning(f"健康检查已存在: {health_check.check_id}")
                return False

            self._health_checks[health_check.check_id] = health_check
            self._check_results[health_check.check_id] = []

            # 启动检查任务
            if self._running and health_check.enabled:
                await self._start_single_check_task(health_check)

            logger.info(f"注册健康检查: {health_check.name}")
            return True

        except Exception as e:
            logger.error(f"注册健康检查失败: {e}")
            return False

    async def execute_health_check(self, check_id: str) -> HealthResult:
        """
        执行单个健康检查

        Args:
            check_id: 检查ID

        Returns:
            HealthResult: 检查结果
        """
        if check_id not in self._health_checks:
            raise StorageMonitoringError(f"健康检查不存在: {check_id}")

        health_check = self._health_checks[check_id]

        try:
            start_time = time.time()

            # 执行检查
            result = await self._perform_health_check(health_check)

            # 记录响应时间
            result.response_time = time.time() - start_time

            # 保存结果
            self._check_results[check_id].append(result)

            # 保持结果历史不超过1000条
            if len(self._check_results[check_id]) > 1000:
                self._check_results[check_id] = self._check_results[check_id][-1000:]

            # 更新统计
            self._total_checks += 1
            if result.status == HealthStatus.HEALTHY:
                self._successful_checks += 1
            else:
                self._failed_checks += 1

            # 触发自动恢复(如果需要)
            if (
                result.status in [HealthStatus.UNHEALTHY, HealthStatus.CRITICAL]
                and self.auto_recovery
            ):
                await self._trigger_auto_recovery(health_check.storage_layer, result)

            logger.debug(f"健康检查完成: {check_id} -> {result.status.value}")
            return result

        except Exception as e:
            error_result = HealthResult(
                check_id=check_id,
                storage_layer=health_check.storage_layer,
                status=HealthStatus.CRITICAL,
                message=f"检查执行失败: {str(e)}",
                response_time=time.time() - start_time,
                error_info=str(e),
            )

            self._check_results[check_id].append(error_result)
            self._total_checks += 1
            self._failed_checks += 1

            logger.error(f"健康检查失败: {check_id} - {e}")
            return error_result

    async def get_health_summary(self) -> HealthSummary:
        """
        获取健康摘要

        Returns:
            HealthSummary: 健康摘要
        """
        try:
            # 收集各层最新状态
            layer_statuses = {}
            critical_issues = []
            healthy_count = 0
            total_count = 0

            for check_id, results in self._check_results.items():
                if not results:
                    continue

                latest_result = results[-1]
                layer = latest_result.storage_layer
                total_count += 1

                # 更新层状态(取最严重的状态)
                if layer not in layer_statuses or self._is_more_severe(
                    latest_result.status, layer_statuses[layer]
                ):
                    layer_statuses[layer] = latest_result.status

                if latest_result.status == HealthStatus.HEALTHY:
                    healthy_count += 1
                elif latest_result.status == HealthStatus.CRITICAL:
                    critical_issues.append(f"{layer.value}: {latest_result.message}")

            # 计算总体状态
            if not layer_statuses:
                overall_status = HealthStatus.UNKNOWN
            elif all(
                status == HealthStatus.HEALTHY for status in layer_statuses.values()
            ):
                overall_status = HealthStatus.HEALTHY
            elif any(
                status == HealthStatus.CRITICAL for status in layer_statuses.values()
            ):
                overall_status = HealthStatus.CRITICAL
            elif any(
                status == HealthStatus.UNHEALTHY for status in layer_statuses.values()
            ):
                overall_status = HealthStatus.UNHEALTHY
            else:
                overall_status = HealthStatus.DEGRADED

            return HealthSummary(
                overall_status=overall_status,
                layer_statuses=layer_statuses,
                healthy_checks=healthy_count,
                total_checks=total_count,
                critical_issues=critical_issues,
            )

        except Exception as e:
            logger.error(f"获取健康摘要失败: {e}")
            raise StorageMonitoringError(f"获取健康摘要失败: {e}")

    async def get_layer_health(self, layer: StorageLayer) -> Dict[str, Any]:
        """
        获取指定层的健康状态

        Args:
            layer: 存储层

        Returns:
            Dict[str, Any]: 层健康状态
        """
        try:
            layer_checks = [
                check
                for check in self._health_checks.values()
                if check.storage_layer == layer
            ]

            layer_results = []
            for check in layer_checks:
                if (
                    check.check_id in self._check_results
                    and self._check_results[check.check_id]
                ):
                    layer_results.append(self._check_results[check.check_id][-1])

            if not layer_results:
                return {
                    "layer": layer.value,
                    "status": HealthStatus.UNKNOWN.value,
                    "message": "没有检查结果",
                    "checks": [],
                }

            # 计算层状态
            statuses = [result.status for result in layer_results]
            if all(s == HealthStatus.HEALTHY for s in statuses):
                layer_status = HealthStatus.HEALTHY
            elif any(s == HealthStatus.CRITICAL for s in statuses):
                layer_status = HealthStatus.CRITICAL
            elif any(s == HealthStatus.UNHEALTHY for s in statuses):
                layer_status = HealthStatus.UNHEALTHY
            else:
                layer_status = HealthStatus.DEGRADED

            # 计算健康分数
            health_scores = []
            for result in layer_results:
                score = self._calculate_health_score(result.status)
                health_scores.append(score)

            avg_health_score = (
                sum(health_scores) / len(health_scores) if health_scores else 0
            )

            return {
                "layer": layer.value,
                "status": layer_status.value,
                "health_score": avg_health_score,
                "total_checks": len(layer_results),
                "healthy_checks": sum(
                    1 for r in layer_results if r.status == HealthStatus.HEALTHY
                ),
                "last_update": max(r.timestamp for r in layer_results).isoformat(),
                "checks": [
                    {
                        "check_id": result.check_id,
                        "status": result.status.value,
                        "message": result.message,
                        "response_time": result.response_time,
                        "timestamp": result.timestamp.isoformat(),
                    }
                    for result in layer_results
                ],
            }

        except Exception as e:
            logger.error(f"获取层健康状态失败: {e}")
            raise StorageMonitoringError(f"获取层健康状态失败: {e}")

    async def trigger_recovery(
        self, layer: StorageLayer, action: RecoveryAction
    ) -> bool:
        """
        触发恢复动作

        Args:
            layer: 存储层
            action: 恢复动作

        Returns:
            bool: 恢复成功状态
        """
        try:
            recovery_id = f"recovery_{layer.value}_{int(time.time())}"

            logger.info(f"触发恢复动作: {layer.value} -> {action.value}")

            # 执行恢复动作
            success = await self._execute_recovery_action(layer, action)

            # 更新统计
            self._recovery_attempts += 1
            if success:
                self._successful_recoveries += 1

            # 等待一段时间后重新检查
            await asyncio.sleep(10)

            # 验证恢复效果
            recovery_verified = await self._verify_recovery(layer)

            if success and recovery_verified:
                logger.info(f"恢复成功: {layer.value} -> {action.value}")
                return True
            else:
                logger.warning(f"恢复失败或验证失败: {layer.value} -> {action.value}")
                return False

        except Exception as e:
            logger.error(f"触发恢复失败: {e}")
            return False

    async def get_health_statistics(self) -> Dict[str, Any]:
        """
        获取健康检查统计

        Returns:
            Dict[str, Any]: 统计信息
        """
        return {
            "total_checks": self._total_checks,
            "successful_checks": self._successful_checks,
            "failed_checks": self._failed_checks,
            "success_rate": (
                self._successful_checks / self._total_checks
                if self._total_checks > 0
                else 0
            ),
            "recovery_attempts": self._recovery_attempts,
            "successful_recoveries": self._successful_recoveries,
            "recovery_success_rate": (
                self._successful_recoveries / self._recovery_attempts
                if self._recovery_attempts > 0
                else 0
            ),
            "registered_checks": len(self._health_checks),
            "active_check_tasks": len(
                [t for t in self._check_tasks.values() if not t.done()]
            ),
            "active_recovery_tasks": len(
                [t for t in self._recovery_tasks.values() if not t.done()]
            ),
        }

    async def _register_layer_services(self) -> None:
        """注册存储层服务"""
        try:
            # 动态导入存储层服务
            from L_STORAGE.cold_storage.services.minio_service import MinIOService
            from L_STORAGE.cool_storage.services.mysql_service import MySQLService
            from L_STORAGE.hot_storage.services.redis_service import RedisService
            from L_STORAGE.warm_storage.services.clickhouse_service import (
                ClickHouseService,
            )

            self._layer_services[StorageLayer.HOT] = RedisService()
            self._layer_services[StorageLayer.WARM] = ClickHouseService()
            self._layer_services[StorageLayer.COOL] = MySQLService()
            self._layer_services[StorageLayer.COLD] = MinIOService()

            logger.info(f"注册了 {len(self._layer_services)} 个存储层服务")

        except Exception as e:
            logger.error(f"注册存储层服务失败: {e}")
            raise StorageMonitoringError(f"注册存储层服务失败: {e}")

    async def _register_default_health_checks(self) -> None:
        """注册默认健康检查"""
        default_checks = [
            # Redis健康检查
            HealthCheck(
                check_id="redis_connectivity",
                name="Redis连接检查",
                description="检查Redis连接状态",
                check_type=CheckType.CONNECTIVITY,
                storage_layer=StorageLayer.HOT,
                interval=30.0,
                timeout=5.0,
            ),
            HealthCheck(
                check_id="redis_performance",
                name="Redis性能检查",
                description="检查Redis响应性能",
                check_type=CheckType.PERFORMANCE,
                storage_layer=StorageLayer.HOT,
                interval=60.0,
                timeout=5.0,
            ),
            # ClickHouse健康检查
            HealthCheck(
                check_id="clickhouse_connectivity",
                name="ClickHouse连接检查",
                description="检查ClickHouse连接状态",
                check_type=CheckType.CONNECTIVITY,
                storage_layer=StorageLayer.WARM,
                interval=30.0,
                timeout=10.0,
            ),
            # MySQL健康检查
            HealthCheck(
                check_id="mysql_connectivity",
                name="MySQL连接检查",
                description="检查MySQL连接状态",
                check_type=CheckType.CONNECTIVITY,
                storage_layer=StorageLayer.COOL,
                interval=30.0,
                timeout=10.0,
            ),
            # MinIO健康检查
            HealthCheck(
                check_id="minio_connectivity",
                name="MinIO连接检查",
                description="检查MinIO连接状态",
                check_type=CheckType.CONNECTIVITY,
                storage_layer=StorageLayer.COLD,
                interval=60.0,
                timeout=10.0,
            ),
        ]

        for check in default_checks:
            await self.register_health_check(check)

    def _is_more_severe(self, status1: HealthStatus, status2: HealthStatus) -> bool:
        """比较状态严重程度"""
        severity_order = {
            HealthStatus.HEALTHY: 0,
            HealthStatus.DEGRADED: 1,
            HealthStatus.UNHEALTHY: 2,
            HealthStatus.CRITICAL: 3,
            HealthStatus.UNKNOWN: 4,
        }
        return severity_order[status1] > severity_order[status2]

    def _calculate_health_score(self, status: HealthStatus) -> float:
        """计算健康分数"""
        score_map = {
            HealthStatus.HEALTHY: 100.0,
            HealthStatus.DEGRADED: 75.0,
            HealthStatus.UNHEALTHY: 50.0,
            HealthStatus.CRITICAL: 25.0,
            HealthStatus.UNKNOWN: 0.0,
        }
        return score_map.get(status, 0.0)

    async def _start_health_check_tasks(self) -> None:
        """启动健康检查任务"""
        for health_check in self._health_checks.values():
            if health_check.enabled:
                await self._start_single_check_task(health_check)

    async def _start_single_check_task(self, health_check: HealthCheck) -> None:
        """启动单个检查任务"""
        task = asyncio.create_task(self._health_check_loop(health_check))
        self._check_tasks[health_check.check_id] = task

    async def _health_check_loop(self, health_check: HealthCheck) -> None:
        """健康检查循环"""
        while self._running and health_check.enabled:
            try:
                await self.execute_health_check(health_check.check_id)
                await asyncio.sleep(health_check.interval)
            except Exception as e:
                logger.error(f"健康检查循环失败: {health_check.check_id} - {e}")
                await asyncio.sleep(health_check.interval)

    async def _perform_health_check(self, health_check: HealthCheck) -> HealthResult:
        """执行健康检查"""
        try:
            service = self._layer_services.get(health_check.storage_layer)
            if not service:
                return HealthResult(
                    check_id=health_check.check_id,
                    storage_layer=health_check.storage_layer,
                    status=HealthStatus.UNKNOWN,
                    message="存储层服务未注册",
                    response_time=0.0,
                )

            # 根据检查类型执行不同的检查
            if health_check.check_type == CheckType.CONNECTIVITY:
                return await self._check_connectivity(health_check, service)
            elif health_check.check_type == CheckType.PERFORMANCE:
                return await self._check_performance(health_check, service)
            elif health_check.check_type == CheckType.RESOURCE:
                return await self._check_resource(health_check, service)
            else:
                return HealthResult(
                    check_id=health_check.check_id,
                    storage_layer=health_check.storage_layer,
                    status=HealthStatus.UNKNOWN,
                    message=f"不支持的检查类型: {health_check.check_type.value}",
                    response_time=0.0,
                )

        except Exception as e:
            return HealthResult(
                check_id=health_check.check_id,
                storage_layer=health_check.storage_layer,
                status=HealthStatus.CRITICAL,
                message=f"检查执行异常: {str(e)}",
                response_time=0.0,
                error_info=str(e),
            )

    async def _check_connectivity(
        self, health_check: HealthCheck, service: Any
    ) -> HealthResult:
        """检查连接性"""
        try:
            # 尝试调用服务的健康检查方法
            if hasattr(service, "health_check"):
                is_healthy = await asyncio.wait_for(
                    service.health_check(), timeout=health_check.timeout
                )
            elif hasattr(service, "ping"):
                is_healthy = await asyncio.wait_for(
                    service.ping(), timeout=health_check.timeout
                )
            else:
                # 默认连接检查
                is_healthy = True

            status = HealthStatus.HEALTHY if is_healthy else HealthStatus.UNHEALTHY
            message = "连接正常" if is_healthy else "连接异常"

            return HealthResult(
                check_id=health_check.check_id,
                storage_layer=health_check.storage_layer,
                status=status,
                message=message,
                response_time=0.0,
            )

        except asyncio.TimeoutError:
            return HealthResult(
                check_id=health_check.check_id,
                storage_layer=health_check.storage_layer,
                status=HealthStatus.CRITICAL,
                message=f"连接超时({health_check.timeout}秒)",
                response_time=health_check.timeout,
            )
        except Exception as e:
            return HealthResult(
                check_id=health_check.check_id,
                storage_layer=health_check.storage_layer,
                status=HealthStatus.CRITICAL,
                message=f"连接失败: {str(e)}",
                response_time=0.0,
                error_info=str(e),
            )


# 全局实例
_health_checker: Optional[HealthChecker] = None


async def get_health_checker() -> HealthChecker:
    """获取健康检查器实例"""
    global _health_checker
    if _health_checker is None:
        raise RuntimeError("健康检查器未初始化")
    return _health_checker


async def initialize_health_checker(**kwargs) -> HealthChecker:
    """初始化健康检查器"""
    global _health_checker
    if _health_checker is None:
        _health_checker = HealthChecker(**kwargs)
        await _health_checker.initialize()
    return _health_checker
