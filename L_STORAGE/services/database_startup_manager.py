#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lianghuakaifa_v2 数据库启动管理器
==================================

基于多专家决策系统和第三方量化库最佳实践设计
集成ClickHouse+QMT自启动到五层架构系统

设计理念:
- 参考VeighNa模块化设计，实现可插拔启动模块
- 采用QUANTAXIS企业级ClickHouse集成方案
- 融合qteasy的多后端容错机制
- 集成到lianghuakaifa_v2五层架构

核心功能:
1. ClickHouse WSL2自启动集成
2. QMT实盘交易服务自启动
3. 四层存储架构统一管理
4. 企业级健康检查和故障恢复
5. 异步启动和依赖管理

作者: 多专家决策系统
版本: v1.0 - 基于量化库最佳实践
创建时间: 2025-08-30
"""

import asyncio
import json
import logging
import os
import socket
import subprocess
import sys
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import requests

# 添加项目路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from config.configuration_manager import (
    get_clickhouse_config,
    get_minio_config,
    get_mysql_config,
    get_redis_config,
    validate_storage_configs,
)


class DatabaseType(Enum):
    """数据库类型 - 基于四层存储架构"""

    HOT = "redis"  # 热数据层
    WARM = "clickhouse"  # 温数据层
    COOL = "mysql"  # 冷数据层
    COLD = "minio"  # 归档层


class ServiceStatus(Enum):
    """服务状态"""

    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    FAILED = "failed"
    DEGRADED = "degraded"


@dataclass
class DatabaseService:
    """数据库服务信息 - 参考VeighNa抽象设计"""

    name: str
    db_type: DatabaseType
    status: ServiceStatus = ServiceStatus.STOPPED
    host: str = "localhost"
    port: int = 0
    health_check_url: Optional[str] = None
    start_command: Optional[List[str]] = None
    dependencies: List[str] = field(default_factory=list)
    retry_count: int = 0
    max_retries: int = 3
    startup_timeout: int = 30
    config: Dict[str, Any] = field(default_factory=dict)


class IDatabaseStartupHandler(ABC):
    """数据库启动处理器接口 - VeighNa模式"""

    @abstractmethod
    async def start(self, service: DatabaseService) -> Dict[str, Any]:
        """启动数据库服务"""
        pass

    @abstractmethod
    async def health_check(self, service: DatabaseService) -> bool:
        """健康检查"""
        pass

    @abstractmethod
    async def stop(self, service: DatabaseService) -> Dict[str, Any]:
        """停止服务"""
        pass


class ClickHouseStartupHandler(IDatabaseStartupHandler):
    """ClickHouse启动处理器 - 基于QUANTAXIS最佳实践"""

    async def start(self, service: DatabaseService) -> Dict[str, Any]:
        """启动ClickHouse服务"""
        try:
            logger.info("🔧 启动ClickHouse WSL2服务...")

            # 1. 确保WSL2运行
            await self._ensure_wsl_running()

            # 2. 启动ClickHouse服务
            result = await self._execute_wsl_command(
                "sudo systemctl start clickhouse-server"
            )

            if result["success"]:
                # 3. 设置开机自启
                await self._execute_wsl_command(
                    "sudo systemctl enable clickhouse-server"
                )

                # 4. 等待服务就绪
                await asyncio.sleep(5)

                # 5. 验证健康状态
                if await self.health_check(service):
                    logger.info("✅ ClickHouse启动成功")
                    return {"success": True, "message": "ClickHouse启动成功"}
                else:
                    return {"success": False, "error": "健康检查失败"}
            else:
                return {"success": False, "error": result["error"]}

        except Exception as e:
            logger.error(f"ClickHouse启动失败: {e}")
            return {"success": False, "error": str(e)}

    async def health_check(self, service: DatabaseService) -> bool:
        """ClickHouse健康检查 - 三层验证"""
        try:
            # 第1层: HTTP接口检查
            response = requests.get("http://127.0.0.1:8123/ping", timeout=3)
            if response.status_code != 200:
                return False

            # 第2层: TCP连接检查
            import socket

            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(2)
                if s.connect_ex(("127.0.0.1", 9000)) != 0:
                    return False

            # 第3层: 数据库查询检查
            query_result = await self._execute_wsl_command(
                'echo "SELECT 1" | clickhouse-client --host=127.0.0.1 --port=9000 --user=default --password=860721'
            )

            return query_result["success"] and "1" in query_result.get("output", "")

        except Exception:
            return False

    async def stop(self, service: DatabaseService) -> Dict[str, Any]:
        """停止ClickHouse服务"""
        try:
            result = await self._execute_wsl_command(
                "sudo systemctl stop clickhouse-server"
            )
            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _ensure_wsl_running(self):
        """确保WSL2运行"""
        try:
            # 检查WSL状态
            result = subprocess.run(
                ["wsl", "--list", "--running"],
                capture_output=True,
                text=True,
                check=False,
            )

            if "Ubuntu-22.04" not in result.stdout:
                logger.info("🔄 启动WSL2 Ubuntu-22.04...")
                subprocess.run(
                    ["wsl", "--distribution", "Ubuntu-22.04", "echo", "WSL启动中..."],
                    check=False,
                )
                await asyncio.sleep(3)

        except Exception as e:
            logger.warning(f"WSL2启动检查失败: {e}")

    async def _execute_wsl_command(self, command: str) -> Dict[str, Any]:
        """执行WSL命令"""
        try:
            process = await asyncio.create_subprocess_exec(
                "wsl",
                "--distribution",
                "Ubuntu-22.04",
                "bash",
                "-c",
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await process.communicate()

            return {
                "success": process.returncode == 0,
                "output": stdout.decode("utf-8", errors="ignore"),
                "error": stderr.decode("utf-8", errors="ignore") if stderr else None,
            }

        except Exception as e:
            return {"success": False, "error": str(e)}


class QMTStartupHandler(IDatabaseStartupHandler):
    """QMT启动处理器 - 集成实盘交易服务"""

    async def start(self, service: DatabaseService) -> Dict[str, Any]:
        """启动QMT API服务"""
        try:
            logger.info("💹 启动QMT实盘交易服务...")

            # 检查QMT API是否已运行
            if await self.health_check(service):
                logger.info("✅ QMT API服务已运行")
                return {"success": True, "message": "QMT API服务已运行"}

            # 启动QMT API服务器
            qmt_script = (
                project_root.parent / "scripts/database_startup/start_qmt_api_server.py"
            )

            if qmt_script.exists():
                process = subprocess.Popen(
                    [sys.executable, str(qmt_script)],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )

                service.config["process_id"] = process.pid

                # 等待启动
                await asyncio.sleep(8)

                if await self.health_check(service):
                    logger.info("✅ QMT API服务启动成功")
                    return {"success": True, "message": "QMT API服务启动成功"}
                else:
                    return {"success": False, "error": "QMT服务健康检查失败"}
            else:
                return {"success": False, "error": "QMT启动脚本不存在"}

        except Exception as e:
            logger.error(f"QMT启动失败: {e}")
            return {"success": False, "error": str(e)}

    async def health_check(self, service: DatabaseService) -> bool:
        """QMT健康检查"""
        try:
            response = requests.get("http://127.0.0.1:8000/health", timeout=3)
            return response.status_code == 200
        except Exception:
            return False

    async def stop(self, service: DatabaseService) -> Dict[str, Any]:
        """停止QMT服务"""
        try:
            process_id = service.config.get("process_id")
            if process_id:
                import psutil

                process = psutil.Process(process_id)
                process.terminate()
                process.wait(timeout=10)

            return {"success": True, "message": "QMT服务已停止"}
        except Exception as e:
            return {"success": False, "error": str(e)}


class DatabaseStartupManager:
    """数据库启动管理器 - 企业级服务编排"""

    def __init__(self):
        self.services: Dict[str, DatabaseService] = {}
        self.handlers: Dict[DatabaseType, IDatabaseStartupHandler] = {}
        self.logger = logging.getLogger(__name__)
        self._init_services()
        self._init_handlers()

    def _init_services(self):
        """初始化服务定义"""
        # 获取数据库配置
        try:
            db_configs = get_database_configs()
        except Exception:
            # 使用默认配置
            db_configs = {
                "mysql": {"host": "127.0.0.1", "port": 3306},
                "clickhouse": {"host": "127.0.0.1", "port": 8123, "tcp_port": 9000},
                "redis": {"host": "127.0.0.1", "port": 6379},
                "minio": {"host": "127.0.0.1", "port": 9001},
            }

        # ClickHouse服务
        self.services["clickhouse"] = DatabaseService(
            name="ClickHouse",
            db_type=DatabaseType.WARM,
            host="127.0.0.1",
            port=8123,
            health_check_url="http://127.0.0.1:8123/ping",
            startup_timeout=30,
            config=db_configs.get("clickhouse", {}),
        )

        # QMT API服务
        self.services["qmt_api"] = DatabaseService(
            name="QMT实盘交易API",
            db_type=DatabaseType.WARM,  # 作为数据服务
            host="127.0.0.1",
            port=8000,
            health_check_url="http://127.0.0.1:8000/health",
            dependencies=["clickhouse"],  # 依赖ClickHouse
            startup_timeout=45,
            config={"service_type": "trading_api"},
        )

    def _init_handlers(self):
        """初始化处理器"""
        self.handlers[DatabaseType.WARM] = ClickHouseStartupHandler()
        # QMT使用专用处理器
        self.qmt_handler = QMTStartupHandler()

    async def start_all_services(self) -> Dict[str, Any]:
        """启动所有数据库和交易服务"""
        self.logger.info("🚀 启动lianghuakaifa_v2数据库和交易服务...")

        start_time = time.time()
        results = {}

        # 启动顺序: ClickHouse → QMT API
        startup_order = ["clickhouse", "qmt_api"]

        for service_name in startup_order:
            self.logger.info(f"启动服务: {service_name}")
            service = self.services[service_name]

            try:
                # 选择处理器
                if service_name == "qmt_api":
                    handler = self.qmt_handler
                else:
                    handler = self.handlers[service.db_type]

                # 启动服务
                service.status = ServiceStatus.STARTING
                result = await handler.start(service)

                if result["success"]:
                    service.status = ServiceStatus.RUNNING
                    service.retry_count = 0
                else:
                    service.status = ServiceStatus.FAILED
                    service.retry_count += 1

                results[service_name] = result

                # 服务间等待
                if result["success"]:
                    await asyncio.sleep(2)

            except Exception as e:
                service.status = ServiceStatus.FAILED
                results[service_name] = {"success": False, "error": str(e)}
                self.logger.error(f"服务 {service_name} 启动异常: {e}")

        # 计算启动结果
        successful = sum(1 for r in results.values() if r.get("success", False))
        total = len(results)
        duration = time.time() - start_time

        summary = {
            "success": successful == total,
            "services_started": successful,
            "total_services": total,
            "duration_seconds": duration,
            "results": results,
            "timestamp": datetime.now().isoformat(),
        }

        if summary["success"]:
            self.logger.info(f"✅ 所有服务启动成功，耗时{duration:.1f}秒")
        else:
            failed = [name for name, r in results.items() if not r.get("success")]
            self.logger.error(f"❌ 部分服务启动失败: {failed}")

        return summary

    async def get_service_status(self) -> Dict[str, Any]:
        """获取所有服务状态"""
        status_info = {}

        for name, service in self.services.items():
            # 实时健康检查
            try:
                if name == "qmt_api":
                    is_healthy = await self.qmt_handler.health_check(service)
                else:
                    handler = self.handlers[service.db_type]
                    is_healthy = await handler.health_check(service)
            except Exception:
                is_healthy = False

            status_info[name] = {
                "name": service.name,
                "type": service.db_type.value,
                "status": (
                    ServiceStatus.RUNNING.value
                    if is_healthy
                    else ServiceStatus.STOPPED.value
                ),
                "host": service.host,
                "port": service.port,
                "dependencies": service.dependencies,
                "retry_count": service.retry_count,
                "last_check": datetime.now().isoformat(),
            }

        return status_info

    async def stop_all_services(self) -> Dict[str, Any]:
        """停止所有服务"""
        self.logger.info("⏹️ 停止所有数据库和交易服务...")

        results = {}
        # 反向停止
        stop_order = ["qmt_api", "clickhouse"]

        for service_name in stop_order:
            service = self.services[service_name]

            try:
                if service_name == "qmt_api":
                    handler = self.qmt_handler
                else:
                    handler = self.handlers[service.db_type]

                result = await handler.stop(service)
                results[service_name] = result
                service.status = ServiceStatus.STOPPED

            except Exception as e:
                results[service_name] = {"success": False, "error": str(e)}

        return results

    async def get_database_service_status(self) -> Dict[str, Any]:
        """获取数据库服务状态 - API兼容方法"""
        status_dict = await self.check_all_services()

        # 计算整体健康度
        total_services = len(status_dict)
        healthy_services = sum(
            1
            for s in status_dict.values()
            if s.get("status") == ServiceStatus.RUNNING.value
        )

        if healthy_services == total_services:
            overall_health = "healthy"
        elif healthy_services >= total_services * 0.75:
            overall_health = "degraded"
        else:
            overall_health = "unhealthy"

        return {
            "services": status_dict,
            "overall_health": overall_health,
            "healthy_count": healthy_services,
            "total_count": total_services,
            "health_percentage": (
                (healthy_services / total_services * 100) if total_services > 0 else 0
            ),
        }


# 全局管理器实例
_startup_manager = None


def get_database_startup_manager() -> DatabaseStartupManager:
    """获取数据库启动管理器实例 - 单例模式"""
    global _startup_manager
    if _startup_manager is None:
        _startup_manager = DatabaseStartupManager()
    return _startup_manager


# 集成到main.py的接口函数
async def start_database_services() -> Dict[str, Any]:
    """启动数据库服务 - main.py集成接口"""
    manager = get_database_startup_manager()
    return await manager.start_all_services()


async def stop_database_services() -> Dict[str, Any]:
    """停止数据库服务 - main.py集成接口"""
    manager = get_database_startup_manager()
    return await manager.stop_all_services()


async def get_database_service_status() -> Dict[str, Any]:
    """获取数据库服务状态 - main.py集成接口"""
    manager = get_database_startup_manager()
    return await manager.get_service_status()


# 设置日志
logger = logging.getLogger(__name__)


async def main():
    """测试主函数"""
    print("🧪 lianghuakaifa_v2数据库启动管理器测试")
    print("=" * 60)

    manager = DatabaseStartupManager()

    # 启动服务
    result = await manager.start_all_services()

    print(f"\n📊 启动结果:")
    print(f"成功: {'✅' if result['success'] else '❌'}")
    print(f"启动服务: {result['services_started']}/{result['total_services']}")
    print(f"耗时: {result['duration_seconds']:.1f}秒")

    # 显示状态
    status = await manager.get_service_status()
    print(f"\n📋 服务状态:")
    for name, info in status.items():
        status_emoji = "✅" if info["status"] == "running" else "❌"
        print(f"  {status_emoji} {info['name']}: {info['status']} (:{info['port']})")


if __name__ == "__main__":
    asyncio.run(main())
