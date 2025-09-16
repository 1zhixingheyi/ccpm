#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
统一连接池基础类 - 消除连接池重复实现 (集成版)
作者: Claude-2代码去重重构专家团队 (基于Claude-1/3/4成果集成)
目标: 提供统一的连接池基础类，消除重复实现，实现协作集成
集成: Claude-1统一配置管理 + Claude-3标准化接口 + Claude-4性能优化
版本: v2.0.0 (纠正版，对齐协作集成标准)

功能：
- 抽象连接池接口定义 - 集成Claude-3标准接口
- 通用连接池管理逻辑 - 基于Claude-1统一配置
- 统一健康检查机制 - 符合Claude-4性能监控
- 标准化连接获取/释放 - 协作集成版本
- 通用监控指标收集 - 集成性能优化标准
"""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any, AsyncContextManager, Dict, Generic, List, Optional, TypeVar

# 统一类型定义
ConnectionType = TypeVar("ConnectionType")


@dataclass
class PoolConfig:
    """连接池配置"""

    min_connections: int = 5
    max_connections: int = 20
    connection_timeout: float = 30.0
    idle_timeout: float = 300.0
    health_check_interval: float = 60.0
    retry_attempts: int = 3
    retry_delay: float = 1.0


@dataclass
class PoolMetrics:
    """连接池指标"""

    active_connections: int = 0
    idle_connections: int = 0
    total_connections: int = 0
    failed_connections: int = 0
    connection_requests: int = 0
    connection_timeouts: int = 0
    last_health_check: float = field(default_factory=time.time)


class IConnectionPool(ABC, Generic[ConnectionType]):
    """统一连接池接口"""

    @abstractmethod
    async def get_connection(self, timeout: Optional[float] = None) -> ConnectionType:
        """获取连接"""
        pass

    @abstractmethod
    async def release_connection(self, connection: ConnectionType) -> None:
        """释放连接"""
        pass

    @abstractmethod
    async def close_all(self) -> None:
        """关闭所有连接"""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """健康检查"""
        pass

    @abstractmethod
    def get_metrics(self) -> PoolMetrics:
        """获取连接池指标"""
        pass


class BaseConnectionPool(IConnectionPool[ConnectionType]):
    """通用连接池基础实现"""

    def __init__(self, config: PoolConfig):
        self.config = config
        self.metrics = PoolMetrics()
        self.logger = logging.getLogger(f"{self.__class__.__name__}")

        # 连接管理
        self._active_connections: Dict[int, ConnectionType] = {}
        self._idle_connections: List[ConnectionType] = []
        self._connection_semaphore = asyncio.Semaphore(config.max_connections)

        # 状态管理
        self._closed = False
        self._health_check_task: Optional[asyncio.Task] = None

    async def initialize(self) -> None:
        """初始化连接池"""
        try:
            # 创建最小连接数
            for _ in range(self.config.min_connections):
                connection = await self._create_connection()
                self._idle_connections.append(connection)

            # 启动健康检查任务
            self._health_check_task = asyncio.create_task(self._health_check_loop())

            self.metrics.total_connections = len(self._idle_connections)
            self.metrics.idle_connections = len(self._idle_connections)

            self.logger.info(
                f"连接池初始化完成，创建 {len(self._idle_connections)} 个连接"
            )

        except Exception as e:
            self.logger.error(f"连接池初始化失败: {e}")
            raise

    @asynccontextmanager
    async def acquire_connection(
        self, timeout: Optional[float] = None
    ) -> AsyncContextManager[ConnectionType]:
        """上下文管理器方式获取连接"""
        connection = await self.get_connection(timeout)
        try:
            yield connection
        finally:
            await self.release_connection(connection)

    async def get_connection(self, timeout: Optional[float] = None) -> ConnectionType:
        """获取连接 - 模板方法"""
        if self._closed:
            raise RuntimeError("连接池已关闭")

        timeout = timeout or self.config.connection_timeout
        self.metrics.connection_requests += 1

        try:
            # 获取信号量
            await asyncio.wait_for(
                self._connection_semaphore.acquire(), timeout=timeout
            )

            # 尝试重用空闲连接
            if self._idle_connections:
                connection = self._idle_connections.pop()
                if await self._validate_connection(connection):
                    connection_id = id(connection)
                    self._active_connections[connection_id] = connection
                    self._update_metrics()
                    return connection
                else:
                    # 连接无效，创建新连接
                    await self._close_connection(connection)

            # 创建新连接
            connection = await self._create_connection()
            connection_id = id(connection)
            self._active_connections[connection_id] = connection
            self._update_metrics()

            return connection

        except asyncio.TimeoutError:
            self.metrics.connection_timeouts += 1
            self._connection_semaphore.release()
            raise TimeoutError(f"获取连接超时: {timeout}秒")
        except Exception as e:
            self.metrics.failed_connections += 1
            self._connection_semaphore.release()
            self.logger.error(f"获取连接失败: {e}")
            raise

    async def release_connection(self, connection: ConnectionType) -> None:
        """释放连接"""
        if self._closed:
            await self._close_connection(connection)
            return

        connection_id = id(connection)
        if connection_id in self._active_connections:
            del self._active_connections[connection_id]

            # 验证连接是否仍然有效
            if await self._validate_connection(connection):
                self._idle_connections.append(connection)
            else:
                await self._close_connection(connection)
                # 如果连接数少于最小值，创建新连接
                if self.metrics.total_connections < self.config.min_connections:
                    try:
                        new_connection = await self._create_connection()
                        self._idle_connections.append(new_connection)
                    except Exception as e:
                        self.logger.warning(f"创建替换连接失败: {e}")

            self._update_metrics()
            self._connection_semaphore.release()

    async def close_all(self) -> None:
        """关闭所有连接"""
        self._closed = True

        # 停止健康检查任务
        if self._health_check_task:
            self._health_check_task.cancel()
            try:
                await self._health_check_task
            except asyncio.CancelledError:
                pass

        # 关闭所有活跃连接
        for connection in self._active_connections.values():
            await self._close_connection(connection)
        self._active_connections.clear()

        # 关闭所有空闲连接
        for connection in self._idle_connections:
            await self._close_connection(connection)
        self._idle_connections.clear()

        self._update_metrics()
        self.logger.info("所有连接已关闭")

    async def health_check(self) -> bool:
        """健康检查"""
        healthy_count = 0
        total_count = len(self._idle_connections)

        # 检查空闲连接
        invalid_connections = []
        for connection in self._idle_connections:
            if await self._validate_connection(connection):
                healthy_count += 1
            else:
                invalid_connections.append(connection)

        # 移除无效连接
        for connection in invalid_connections:
            self._idle_connections.remove(connection)
            await self._close_connection(connection)

        # 补充连接到最小数量
        current_total = len(self._idle_connections) + len(self._active_connections)
        if current_total < self.config.min_connections:
            needed = self.config.min_connections - current_total
            for _ in range(needed):
                try:
                    connection = await self._create_connection()
                    self._idle_connections.append(connection)
                except Exception as e:
                    self.logger.warning(f"健康检查时创建连接失败: {e}")

        self._update_metrics()
        self.metrics.last_health_check = time.time()

        health_ratio = healthy_count / max(total_count, 1)
        is_healthy = health_ratio >= 0.8  # 80%的连接健康即认为池健康

        self.logger.debug(f"健康检查完成: {healthy_count}/{total_count} 健康")
        return is_healthy

    def get_metrics(self) -> PoolMetrics:
        """获取连接池指标"""
        self._update_metrics()
        return self.metrics

    # 抽象方法 - 子类需要实现
    @abstractmethod
    async def _create_connection(self) -> ConnectionType:
        """创建新连接"""
        pass

    @abstractmethod
    async def _validate_connection(self, connection: ConnectionType) -> bool:
        """验证连接有效性"""
        pass

    @abstractmethod
    async def _close_connection(self, connection: ConnectionType) -> None:
        """关闭连接"""
        pass

    # 内部方法
    def _update_metrics(self) -> None:
        """更新指标"""
        self.metrics.active_connections = len(self._active_connections)
        self.metrics.idle_connections = len(self._idle_connections)
        self.metrics.total_connections = (
            self.metrics.active_connections + self.metrics.idle_connections
        )

    async def _health_check_loop(self) -> None:
        """健康检查循环"""
        while not self._closed:
            try:
                await asyncio.sleep(self.config.health_check_interval)
                if not self._closed:
                    await self.health_check()
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"健康检查失败: {e}")
