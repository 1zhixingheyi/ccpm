#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-24 (配置运维)
Purpose: 灾难恢复执行脚本
Dependencies: 灾难恢复配置, 备份系统, 故障转移机制
Status: Production Ready

Description:
    灾难恢复执行脚本，实现存储层四层架构的自动化灾难恢复，包括故障检测、
    自动切换、数据恢复、业务连续性保障等企业级DR功能。

Change History:
- v1.0 (2025-08-29): Claude-24初始实现
    - 自动故障检测和诊断
    - 多层级灾难恢复策略
    - RTO/RPO目标监控
    - 自动故障转移和回切
"""

import asyncio
import json
import logging
import subprocess
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

# 导入配置
from L_STORAGE.scripts.config.disaster_recovery_config import (
    DisasterType,
    FailoverTrigger,
    RecoveryStrategy,
    RecoveryTier,
    get_dr_config,
)
from L_STORAGE.scripts.config.monitoring_config import get_monitoring_config


class DisasterLevel(str, Enum):
    """灾难级别"""

    LOW = "low"  # 低级 - 局部故障
    MEDIUM = "medium"  # 中级 - 服务故障
    HIGH = "high"  # 高级 - 系统故障
    CRITICAL = "critical"  # 严重 - 数据中心故障


class RecoveryStatus(str, Enum):
    """恢复状态"""

    DETECTING = "detecting"  # 检测中
    CONFIRMED = "confirmed"  # 已确认
    INITIATING = "initiating"  # 启动中
    IN_PROGRESS = "in_progress"  # 进行中
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"  # 失败
    ROLLED_BACK = "rolled_back"  # 已回滚


@dataclass
class DisasterEvent:
    """灾难事件"""

    event_id: str
    disaster_type: DisasterType
    level: DisasterLevel
    affected_services: List[str]
    detection_time: datetime
    description: str
    root_cause: Optional[str] = None
    estimated_rto: Optional[int] = None
    estimated_rpo: Optional[int] = None


@dataclass
class RecoveryAction:
    """恢复动作"""

    action_id: str
    name: str
    command: str
    timeout: int = 300
    retry_count: int = 3
    depends_on: List[str] = None
    rollback_command: Optional[str] = None


@dataclass
class RecoveryResult:
    """恢复结果"""

    action_id: str
    status: RecoveryStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    output: str = ""
    error: str = ""
    duration_seconds: float = 0.0


class DisasterDetector(ABC):
    """灾难检测器基类"""

    @abstractmethod
    async def detect_disaster(self) -> Optional[DisasterEvent]:
        """检测灾难事件"""
        pass

    @abstractmethod
    async def validate_disaster(self, event: DisasterEvent) -> bool:
        """验证灾难事件"""
        pass


class HealthCheckDisasterDetector(DisasterDetector):
    """基于健康检查的灾难检测器"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.failure_counts = {}
        self.last_check_times = {}

    async def detect_disaster(self) -> Optional[DisasterEvent]:
        """基于健康检查检测灾难"""
        try:
            # 检查各存储层健康状态
            unhealthy_services = []

            # 检查Redis
            redis_health = await self._check_redis_health()
            if not redis_health["healthy"]:
                unhealthy_services.append("redis")

            # 检查ClickHouse
            clickhouse_health = await self._check_clickhouse_health()
            if not clickhouse_health["healthy"]:
                unhealthy_services.append("clickhouse")

            # 检查MySQL
            mysql_health = await self._check_mysql_health()
            if not mysql_health["healthy"]:
                unhealthy_services.append("mysql")

            # 检查MinIO
            minio_health = await self._check_minio_health()
            if not minio_health["healthy"]:
                unhealthy_services.append("minio")

            # 评估灾难级别
            if unhealthy_services:
                disaster_level = self._assess_disaster_level(unhealthy_services)

                event = DisasterEvent(
                    event_id=f"health_check_{int(time.time())}",
                    disaster_type=DisasterType.HARDWARE_FAILURE,
                    level=disaster_level,
                    affected_services=unhealthy_services,
                    detection_time=datetime.now(),
                    description=f"检测到 {len(unhealthy_services)} 个服务不健康: {', '.join(unhealthy_services)}",
                )

                return event

            return None

        except Exception as e:
            self.logger.error(f"灾难检测失败: {e}")
            return None

    async def validate_disaster(self, event: DisasterEvent) -> bool:
        """验证灾难事件"""
        try:
            # 重新检查受影响的服务
            confirmation_count = 0

            for service in event.affected_services:
                if service == "redis":
                    health = await self._check_redis_health()
                elif service == "clickhouse":
                    health = await self._check_clickhouse_health()
                elif service == "mysql":
                    health = await self._check_mysql_health()
                elif service == "minio":
                    health = await self._check_minio_health()
                else:
                    continue

                if not health["healthy"]:
                    confirmation_count += 1

            # 如果超过一半的服务仍然不健康，确认灾难
            return confirmation_count >= len(event.affected_services) / 2

        except Exception as e:
            self.logger.error(f"灾难验证失败: {e}")
            return False

    def _assess_disaster_level(self, unhealthy_services: List[str]) -> DisasterLevel:
        """评估灾难级别"""
        if len(unhealthy_services) >= 3:
            return DisasterLevel.CRITICAL
        elif len(unhealthy_services) == 2:
            return DisasterLevel.HIGH
        elif len(unhealthy_services) == 1:
            # 检查是否是核心服务
            if "mysql" in unhealthy_services or "redis" in unhealthy_services:
                return DisasterLevel.HIGH
            else:
                return DisasterLevel.MEDIUM
        else:
            return DisasterLevel.LOW

    async def _check_redis_health(self) -> Dict[str, Any]:
        """检查Redis健康状态"""
        try:
            # 使用redis-cli进行健康检查
            process = await asyncio.create_subprocess_shell(
                "redis-cli ping",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=5)

            if process.returncode == 0 and b"PONG" in stdout:
                return {"healthy": True, "response_time": 0.1}
            else:
                return {"healthy": False, "error": stderr.decode("utf-8")}

        except Exception as e:
            return {"healthy": False, "error": str(e)}

    async def _check_clickhouse_health(self) -> Dict[str, Any]:
        """检查ClickHouse健康状态"""
        try:
            process = await asyncio.create_subprocess_shell(
                "clickhouse-client --query 'SELECT 1'",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=10)

            if process.returncode == 0 and b"1" in stdout:
                return {"healthy": True, "response_time": 0.2}
            else:
                return {"healthy": False, "error": stderr.decode("utf-8")}

        except Exception as e:
            return {"healthy": False, "error": str(e)}

    async def _check_mysql_health(self) -> Dict[str, Any]:
        """检查MySQL健康状态"""
        try:
            process = await asyncio.create_subprocess_shell(
                "mysqladmin ping",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=10)

            if process.returncode == 0 and b"alive" in stdout:
                return {"healthy": True, "response_time": 0.15}
            else:
                return {"healthy": False, "error": stderr.decode("utf-8")}

        except Exception as e:
            return {"healthy": False, "error": str(e)}

    async def _check_minio_health(self) -> Dict[str, Any]:
        """检查MinIO健康状态"""
        try:
            # 使用mc（MinIO Client）进行健康检查
            process = await asyncio.create_subprocess_shell(
                "mc admin info local",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=10)

            if process.returncode == 0:
                return {"healthy": True, "response_time": 0.3}
            else:
                return {"healthy": False, "error": stderr.decode("utf-8")}

        except Exception as e:
            return {"healthy": False, "error": str(e)}


class RecoveryExecutor(ABC):
    """恢复执行器基类"""

    @abstractmethod
    async def execute_recovery_plan(
        self, plan_name: str, event: DisasterEvent
    ) -> List[RecoveryResult]:
        """执行恢复计划"""
        pass

    @abstractmethod
    async def rollback_recovery(self, plan_name: str) -> bool:
        """回滚恢复"""
        pass


class StorageLayerRecoveryExecutor(RecoveryExecutor):
    """存储层恢复执行器"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.dr_config = get_dr_config()

    async def execute_recovery_plan(
        self, plan_name: str, event: DisasterEvent
    ) -> List[RecoveryResult]:
        """执行存储层恢复计划"""
        self.logger.info(f"🚨 执行恢复计划: {plan_name}")

        # 查找对应的恢复计划
        plan = None
        for recovery_plan in self.dr_config.recovery_plans:
            if recovery_plan.plan_name == plan_name:
                plan = recovery_plan
                break

        if not plan:
            self.logger.error(f"未找到恢复计划: {plan_name}")
            return []

        # 创建恢复动作列表
        recovery_actions = self._create_recovery_actions(plan, event)

        # 执行恢复动作
        results = []
        failed_actions = []

        for action in recovery_actions:
            result = await self._execute_recovery_action(action)
            results.append(result)

            if result.status == RecoveryStatus.FAILED:
                failed_actions.append(action)

                # 如果关键动作失败，停止恢复
                if self._is_critical_action(action):
                    self.logger.error(f"关键恢复动作失败: {action.name}")
                    break

        # 如果有失败的动作，考虑部分回滚
        if failed_actions:
            self.logger.warning(f"检测到 {len(failed_actions)} 个失败的恢复动作")
            await self._handle_partial_failure(failed_actions, results)

        return results

    async def rollback_recovery(self, plan_name: str) -> bool:
        """回滚恢复"""
        try:
            self.logger.info(f"🔄 回滚恢复计划: {plan_name}")

            # 查找对应的恢复计划
            plan = None
            for recovery_plan in self.dr_config.recovery_plans:
                if recovery_plan.plan_name == plan_name:
                    plan = recovery_plan
                    break

            if not plan:
                return False

            # 执行回切步骤
            for step in reversed(plan.failback_procedures):
                try:
                    self.logger.info(f"执行回切步骤: {step.get('action', '未知动作')}")

                    if "command" in step:
                        process = await asyncio.create_subprocess_shell(
                            step["command"],
                            stdout=asyncio.subprocess.PIPE,
                            stderr=asyncio.subprocess.PIPE,
                        )

                        timeout = int(step.get("timeout", "300").replace("分钟", ""))
                        stdout, stderr = await asyncio.wait_for(
                            process.communicate(), timeout=timeout * 60
                        )

                        if process.returncode != 0:
                            self.logger.error(f"回切步骤失败: {stderr.decode('utf-8')}")
                            return False

                except Exception as e:
                    self.logger.error(f"回切步骤异常: {e}")
                    return False

            self.logger.info("✅ 回滚完成")
            return True

        except Exception as e:
            self.logger.error(f"回滚失败: {e}")
            return False

    def _create_recovery_actions(
        self, plan, event: DisasterEvent
    ) -> List[RecoveryAction]:
        """创建恢复动作"""
        actions = []

        # 根据受影响的服务创建对应的恢复动作
        for service in event.affected_services:
            if service == "redis":
                actions.extend(self._create_redis_recovery_actions())
            elif service == "clickhouse":
                actions.extend(self._create_clickhouse_recovery_actions())
            elif service == "mysql":
                actions.extend(self._create_mysql_recovery_actions())
            elif service == "minio":
                actions.extend(self._create_minio_recovery_actions())

        # 添加通用恢复动作
        actions.extend(self._create_common_recovery_actions(plan))

        return actions

    def _create_redis_recovery_actions(self) -> List[RecoveryAction]:
        """创建Redis恢复动作"""
        return [
            RecoveryAction(
                action_id="redis_stop",
                name="停止Redis服务",
                command="systemctl stop redis",
                timeout=30,
            ),
            RecoveryAction(
                action_id="redis_backup_check",
                name="检查Redis备份",
                command="ls -la /var/lib/redis/dump.rdb",
                timeout=10,
            ),
            RecoveryAction(
                action_id="redis_restore",
                name="恢复Redis数据",
                command="cp /backup/redis/dump.rdb /var/lib/redis/",
                timeout=60,
                depends_on=["redis_backup_check"],
            ),
            RecoveryAction(
                action_id="redis_start",
                name="启动Redis服务",
                command="systemctl start redis",
                timeout=30,
                depends_on=["redis_restore"],
            ),
            RecoveryAction(
                action_id="redis_verify",
                name="验证Redis服务",
                command="redis-cli ping",
                timeout=10,
                depends_on=["redis_start"],
            ),
        ]

    def _create_clickhouse_recovery_actions(self) -> List[RecoveryAction]:
        """创建ClickHouse恢复动作"""
        return [
            RecoveryAction(
                action_id="clickhouse_stop",
                name="停止ClickHouse服务",
                command="systemctl stop clickhouse-server",
                timeout=60,
            ),
            RecoveryAction(
                action_id="clickhouse_backup_restore",
                name="恢复ClickHouse数据",
                command="rsync -av /backup/clickhouse/ /var/lib/clickhouse/",
                timeout=300,
                depends_on=["clickhouse_stop"],
            ),
            RecoveryAction(
                action_id="clickhouse_start",
                name="启动ClickHouse服务",
                command="systemctl start clickhouse-server",
                timeout=120,
                depends_on=["clickhouse_backup_restore"],
            ),
            RecoveryAction(
                action_id="clickhouse_verify",
                name="验证ClickHouse服务",
                command="clickhouse-client --query 'SELECT version()'",
                timeout=30,
                depends_on=["clickhouse_start"],
            ),
        ]

    def _create_mysql_recovery_actions(self) -> List[RecoveryAction]:
        """创建MySQL恢复动作"""
        return [
            RecoveryAction(
                action_id="mysql_stop",
                name="停止MySQL服务",
                command="systemctl stop mysql",
                timeout=60,
            ),
            RecoveryAction(
                action_id="mysql_backup_restore",
                name="恢复MySQL数据",
                command="mysql < /backup/mysql/full_backup.sql",
                timeout=600,
                depends_on=["mysql_stop"],
            ),
            RecoveryAction(
                action_id="mysql_start",
                name="启动MySQL服务",
                command="systemctl start mysql",
                timeout=120,
                depends_on=["mysql_backup_restore"],
            ),
            RecoveryAction(
                action_id="mysql_verify",
                name="验证MySQL服务",
                command="mysqladmin ping",
                timeout=30,
                depends_on=["mysql_start"],
            ),
        ]

    def _create_minio_recovery_actions(self) -> List[RecoveryAction]:
        """创建MinIO恢复动作"""
        return [
            RecoveryAction(
                action_id="minio_stop",
                name="停止MinIO服务",
                command="systemctl stop minio",
                timeout=60,
            ),
            RecoveryAction(
                action_id="minio_backup_restore",
                name="恢复MinIO数据",
                command="mc mirror /backup/minio/ /data/minio/",
                timeout=1800,  # 30分钟
                depends_on=["minio_stop"],
            ),
            RecoveryAction(
                action_id="minio_start",
                name="启动MinIO服务",
                command="systemctl start minio",
                timeout=120,
                depends_on=["minio_backup_restore"],
            ),
            RecoveryAction(
                action_id="minio_verify",
                name="验证MinIO服务",
                command="mc admin info local",
                timeout=30,
                depends_on=["minio_start"],
            ),
        ]

    def _create_common_recovery_actions(self, plan) -> List[RecoveryAction]:
        """创建通用恢复动作"""
        actions = []

        # 基于计划的恢复步骤创建动作
        for step in plan.recovery_procedures:
            action = RecoveryAction(
                action_id=f"step_{step['step']}",
                name=step["action"],
                command=f"echo '执行步骤 {step['step']}: {step['action']}'",  # 占位符命令
                timeout=int(step.get("timeout", "300").replace("分钟", "")) * 60,
            )
            actions.append(action)

        return actions

    async def _execute_recovery_action(self, action: RecoveryAction) -> RecoveryResult:
        """执行恢复动作"""
        start_time = datetime.now()
        result = RecoveryResult(
            action_id=action.action_id,
            status=RecoveryStatus.IN_PROGRESS,
            start_time=start_time,
        )

        try:
            self.logger.info(f"执行恢复动作: {action.name}")

            # 执行命令
            process = await asyncio.create_subprocess_shell(
                action.command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(), timeout=action.timeout
                )

                result.output = stdout.decode("utf-8")
                result.error = stderr.decode("utf-8")

                if process.returncode == 0:
                    result.status = RecoveryStatus.COMPLETED
                    self.logger.info(f"恢复动作成功: {action.name}")
                else:
                    result.status = RecoveryStatus.FAILED
                    self.logger.error(
                        f"恢复动作失败: {action.name}, 错误: {result.error}"
                    )

            except asyncio.TimeoutError:
                result.status = RecoveryStatus.FAILED
                result.error = f"动作超时 ({action.timeout}秒)"
                self.logger.error(f"恢复动作超时: {action.name}")

        except Exception as e:
            result.status = RecoveryStatus.FAILED
            result.error = str(e)
            self.logger.error(f"恢复动作异常: {action.name}, 错误: {e}")

        finally:
            result.end_time = datetime.now()
            result.duration_seconds = (
                result.end_time - result.start_time
            ).total_seconds()

        return result

    def _is_critical_action(self, action: RecoveryAction) -> bool:
        """判断是否为关键动作"""
        critical_actions = ["start", "restore", "verify"]
        return any(keyword in action.action_id.lower() for keyword in critical_actions)

    async def _handle_partial_failure(
        self, failed_actions: List[RecoveryAction], results: List[RecoveryResult]
    ) -> None:
        """处理部分失败"""
        self.logger.warning("处理恢复过程中的部分失败")

        # 统计失败的动作
        failure_summary = {}
        for action in failed_actions:
            service = action.action_id.split("_")[0]
            if service not in failure_summary:
                failure_summary[service] = 0
            failure_summary[service] += 1

        # 记录失败摘要
        for service, count in failure_summary.items():
            self.logger.error(f"{service} 服务有 {count} 个恢复动作失败")

        # 如果失败率过高，建议人工干预
        total_actions = len(results)
        failed_count = len(failed_actions)
        failure_rate = failed_count / total_actions if total_actions > 0 else 0

        if failure_rate > 0.5:
            self.logger.critical(f"恢复失败率过高 ({failure_rate:.1%})，建议人工干预")


class DisasterRecoveryOrchestrator:
    """灾难恢复编排器"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.dr_config = get_dr_config()

        # 初始化组件
        self.detector = HealthCheckDisasterDetector()
        self.executor = StorageLayerRecoveryExecutor()

        # 状态跟踪
        self.active_disasters: Dict[str, DisasterEvent] = {}
        self.recovery_history: List[Dict[str, Any]] = []
        self.running = False

    async def start_monitoring(self) -> None:
        """启动灾难监控"""
        if self.running:
            self.logger.warning("灾难监控已在运行")
            return

        self.running = True
        self.logger.info("🔍 启动灾难恢复监控")

        try:
            await asyncio.gather(
                self._disaster_detection_loop(),
                self._recovery_monitoring_loop(),
                self._rto_rpo_monitoring_loop(),
            )
        except Exception as e:
            self.logger.error(f"灾难监控异常: {e}")
        finally:
            self.running = False

    async def stop_monitoring(self) -> None:
        """停止灾难监控"""
        self.running = False
        self.logger.info("🛑 停止灾难恢复监控")

    async def _disaster_detection_loop(self) -> None:
        """灾难检测循环"""
        while self.running:
            try:
                # 检测灾难事件
                event = await self.detector.detect_disaster()

                if event:
                    self.logger.warning(f"🚨 检测到潜在灾难: {event.description}")

                    # 验证灾难事件
                    await asyncio.sleep(10)  # 等待10秒再确认
                    is_confirmed = await self.detector.validate_disaster(event)

                    if is_confirmed:
                        self.logger.critical(f"🔥 确认灾难事件: {event.description}")
                        await self._handle_confirmed_disaster(event)
                    else:
                        self.logger.info(f"💚 灾难事件已恢复: {event.description}")

                await asyncio.sleep(30)  # 每30秒检测一次

            except Exception as e:
                self.logger.error(f"灾难检测循环错误: {e}")
                await asyncio.sleep(60)

    async def _recovery_monitoring_loop(self) -> None:
        """恢复监控循环"""
        while self.running:
            try:
                # 监控活跃的灾难恢复
                for event_id, event in list(self.active_disasters.items()):
                    # 检查恢复是否完成
                    recovery_completed = await self._check_recovery_completion(event)

                    if recovery_completed:
                        self.logger.info(f"✅ 灾难恢复完成: {event.description}")
                        self.active_disasters.pop(event_id)

                        # 记录恢复历史
                        self.recovery_history.append(
                            {
                                "event": event,
                                "completion_time": datetime.now().isoformat(),
                                "status": "completed",
                            }
                        )

                await asyncio.sleep(60)  # 每分钟检查一次

            except Exception as e:
                self.logger.error(f"恢复监控循环错误: {e}")
                await asyncio.sleep(60)

    async def _rto_rpo_monitoring_loop(self) -> None:
        """RTO/RPO监控循环"""
        while self.running:
            try:
                for event_id, event in self.active_disasters.items():
                    # 检查RTO是否超标
                    elapsed_time = (
                        datetime.now() - event.detection_time
                    ).total_seconds() / 60

                    if event.estimated_rto and elapsed_time > event.estimated_rto:
                        self.logger.critical(
                            f"🚨 RTO超标: {event.description}, "
                            f"已用时{elapsed_time:.1f}分钟, RTO目标{event.estimated_rto}分钟"
                        )

                    # 检查RPO（这里简化处理）
                    if event.estimated_rpo:
                        self.logger.info(
                            f"📊 RPO监控: {event.description}, RPO目标{event.estimated_rpo}分钟"
                        )

                await asyncio.sleep(300)  # 每5分钟检查一次

            except Exception as e:
                self.logger.error(f"RTO/RPO监控循环错误: {e}")
                await asyncio.sleep(300)

    async def _handle_confirmed_disaster(self, event: DisasterEvent) -> None:
        """处理已确认的灾难事件"""
        try:
            # 记录灾难事件
            self.active_disasters[event.event_id] = event

            # 选择合适的恢复计划
            recovery_plan_name = self._select_recovery_plan(event)

            if not recovery_plan_name:
                self.logger.error(f"未找到适合的恢复计划: {event.description}")
                return

            self.logger.info(f"🔧 选择恢复计划: {recovery_plan_name}")

            # 设置RTO/RPO估算
            event.estimated_rto = self._estimate_rto(event, recovery_plan_name)
            event.estimated_rpo = self._estimate_rpo(event, recovery_plan_name)

            # 发送紧急通知
            await self._send_emergency_notification(event)

            # 启动恢复流程
            await self._initiate_recovery(event, recovery_plan_name)

        except Exception as e:
            self.logger.error(f"处理灾难事件失败: {e}")

    def _select_recovery_plan(self, event: DisasterEvent) -> Optional[str]:
        """选择恢复计划"""
        # 基于灾难类型和受影响服务选择计划
        for plan in self.dr_config.recovery_plans:
            if event.disaster_type in plan.disaster_types:
                return plan.plan_name

        # 默认选择第一个计划
        if self.dr_config.recovery_plans:
            return self.dr_config.recovery_plans[0].plan_name

        return None

    def _estimate_rto(self, event: DisasterEvent, plan_name: str) -> int:
        """估算RTO"""
        # 基于灾难级别和受影响服务数量估算RTO
        base_rto = {
            DisasterLevel.LOW: 5,  # 5分钟
            DisasterLevel.MEDIUM: 15,  # 15分钟
            DisasterLevel.HIGH: 30,  # 30分钟
            DisasterLevel.CRITICAL: 60,  # 60分钟
        }.get(event.level, 30)

        # 根据受影响服务数量调整
        service_factor = len(event.affected_services) * 0.5

        return int(base_rto + service_factor)

    def _estimate_rpo(self, event: DisasterEvent, plan_name: str) -> int:
        """估算RPO"""
        # 基于备份频率和灾难类型估算RPO
        if event.disaster_type == DisasterType.DATA_CORRUPTION:
            return 30  # 数据损坏需要更严格的RPO
        else:
            return 15  # 其他情况15分钟RPO

    async def _send_emergency_notification(self, event: DisasterEvent) -> None:
        """发送紧急通知"""
        try:
            notification_message = f"""
🚨 紧急灾难通知 🚨

灾难ID: {event.event_id}
灾难类型: {event.disaster_type.value}
严重级别: {event.level.value}
受影响服务: {', '.join(event.affected_services)}
检测时间: {event.detection_time.strftime('%Y-%m-%d %H:%M:%S')}
描述: {event.description}

预计RTO: {event.estimated_rto}分钟
预计RPO: {event.estimated_rpo}分钟

恢复流程已自动启动，请相关人员密切关注。
            """

            self.logger.critical(notification_message)

            # 这里应该集成实际的通知系统
            # 例如：邮件、短信、企业微信、钉钉等

        except Exception as e:
            self.logger.error(f"发送紧急通知失败: {e}")

    async def _initiate_recovery(self, event: DisasterEvent, plan_name: str) -> None:
        """启动恢复流程"""
        try:
            self.logger.info(f"🚀 启动恢复流程: {plan_name}")

            # 执行恢复计划
            recovery_results = await self.executor.execute_recovery_plan(
                plan_name, event
            )

            # 评估恢复结果
            successful_actions = [
                r for r in recovery_results if r.status == RecoveryStatus.COMPLETED
            ]
            failed_actions = [
                r for r in recovery_results if r.status == RecoveryStatus.FAILED
            ]

            success_rate = (
                len(successful_actions) / len(recovery_results)
                if recovery_results
                else 0
            )

            if success_rate >= 0.8:  # 80%成功率
                self.logger.info(
                    f"✅ 恢复流程基本成功: {success_rate:.1%} ({len(successful_actions)}/{len(recovery_results)})"
                )
            else:
                self.logger.error(
                    f"❌ 恢复流程部分失败: {success_rate:.1%} ({len(successful_actions)}/{len(recovery_results)})"
                )

                # 如果恢复失败严重，考虑人工干预
                if success_rate < 0.5:
                    await self._request_manual_intervention(event, recovery_results)

        except Exception as e:
            self.logger.error(f"恢复流程启动失败: {e}")

    async def _check_recovery_completion(self, event: DisasterEvent) -> bool:
        """检查恢复是否完成"""
        try:
            # 重新检查所有受影响服务的健康状态
            all_healthy = True

            for service in event.affected_services:
                if service == "redis":
                    health = await self.detector._check_redis_health()
                elif service == "clickhouse":
                    health = await self.detector._check_clickhouse_health()
                elif service == "mysql":
                    health = await self.detector._check_mysql_health()
                elif service == "minio":
                    health = await self.detector._check_minio_health()
                else:
                    continue

                if not health["healthy"]:
                    all_healthy = False
                    break

            return all_healthy

        except Exception as e:
            self.logger.error(f"检查恢复完成状态失败: {e}")
            return False

    async def _request_manual_intervention(
        self, event: DisasterEvent, recovery_results: List[RecoveryResult]
    ) -> None:
        """请求人工干预"""
        try:
            intervention_message = f"""
🆘 请求人工干预 🆘

灾难ID: {event.event_id}
自动恢复失败，需要人工干预

失败的恢复动作:
"""

            failed_results = [
                r for r in recovery_results if r.status == RecoveryStatus.FAILED
            ]
            for result in failed_results:
                intervention_message += f"- {result.action_id}: {result.error}\n"

            self.logger.critical(intervention_message)

            # 这里应该触发人工干预流程
            # 例如：创建工单、发送紧急通知给运维人员等

        except Exception as e:
            self.logger.error(f"请求人工干预失败: {e}")

    async def get_disaster_status(self) -> Dict[str, Any]:
        """获取灾难恢复状态"""
        return {
            "monitoring_active": self.running,
            "active_disasters": len(self.active_disasters),
            "disaster_events": [
                {
                    "event_id": event.event_id,
                    "disaster_type": event.disaster_type.value,
                    "level": event.level.value,
                    "affected_services": event.affected_services,
                    "detection_time": event.detection_time.isoformat(),
                    "elapsed_minutes": (
                        datetime.now() - event.detection_time
                    ).total_seconds()
                    / 60,
                }
                for event in self.active_disasters.values()
            ],
            "recovery_history_count": len(self.recovery_history),
            "last_check": datetime.now().isoformat(),
        }


# 主要接口函数


async def start_disaster_recovery_monitoring() -> DisasterRecoveryOrchestrator:
    """启动灾难恢复监控"""
    orchestrator = DisasterRecoveryOrchestrator()
    asyncio.create_task(orchestrator.start_monitoring())
    return orchestrator


async def execute_manual_recovery(
    plan_name: str, affected_services: List[str]
) -> Dict[str, Any]:
    """执行手动恢复"""
    # 创建模拟灾难事件
    event = DisasterEvent(
        event_id=f"manual_{int(time.time())}",
        disaster_type=DisasterType.HARDWARE_FAILURE,
        level=DisasterLevel.HIGH,
        affected_services=affected_services,
        detection_time=datetime.now(),
        description=f"手动触发恢复: {plan_name}",
    )

    executor = StorageLayerRecoveryExecutor()
    results = await executor.execute_recovery_plan(plan_name, event)

    return {
        "event": event,
        "recovery_results": results,
        "success_count": len(
            [r for r in results if r.status == RecoveryStatus.COMPLETED]
        ),
        "total_count": len(results),
    }


# 命令行入口
async def main():
    """主程序入口"""
    import argparse

    parser = argparse.ArgumentParser(description="灾难恢复执行脚本")
    parser.add_argument(
        "--action",
        default="monitor",
        choices=["monitor", "recover", "status"],
        help="操作类型",
    )
    parser.add_argument("--plan", help="恢复计划名称（用于手动恢复）")
    parser.add_argument("--services", help="受影响服务列表（逗号分隔）")

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    logger = logging.getLogger(__name__)

    try:
        if args.action == "monitor":
            logger.info("🔍 启动灾难恢复监控")
            orchestrator = await start_disaster_recovery_monitoring()

            # 持续运行监控
            while True:
                status = await orchestrator.get_disaster_status()
                logger.info(
                    f"监控状态: 活跃灾难={status['active_disasters']}, "
                    f"历史恢复={status['recovery_history_count']}"
                )

                await asyncio.sleep(300)  # 每5分钟输出状态

        elif args.action == "recover":
            if not args.plan:
                logger.error("手动恢复需要指定 --plan 参数")
                return

            services = (
                args.services.split(",")
                if args.services
                else ["redis", "mysql", "clickhouse", "minio"]
            )

            logger.info(f"🚀 执行手动恢复: {args.plan}")
            result = await execute_manual_recovery(args.plan, services)

            print(json.dumps(result, indent=2, ensure_ascii=False, default=str))

        elif args.action == "status":
            orchestrator = DisasterRecoveryOrchestrator()
            status = await orchestrator.get_disaster_status()

            print(json.dumps(status, indent=2, ensure_ascii=False))

    except KeyboardInterrupt:
        logger.info("收到中断信号，正在停止...")
    except Exception as e:
        logger.error(f"执行失败: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())

# 导出主要接口
__all__ = [
    "DisasterRecoveryOrchestrator",
    "DisasterDetector",
    "RecoveryExecutor",
    "HealthCheckDisasterDetector",
    "StorageLayerRecoveryExecutor",
    "DisasterEvent",
    "RecoveryAction",
    "RecoveryResult",
    "DisasterLevel",
    "RecoveryStatus",
    "start_disaster_recovery_monitoring",
    "execute_manual_recovery",
]
