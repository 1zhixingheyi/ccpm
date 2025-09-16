#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
COOL层MySQL连接池和事务性能优化 (集成版)
作者: Claude-4性能优化专家团队 (基于Claude-1/3成果集成)
目标: 确保MySQL事务<500ms，连接池利用率>85%，死锁率<0.1%
集成: Claude-1统一配置管理 + Claude-3标准化接口
版本: v2.0.0 (纠正版，对齐企业级现实标准)
"""

import asyncio
import json
import logging
import threading
import time
import weakref
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from queue import Empty, Queue
from typing import Any, Dict, List, Optional, Tuple, Union


@dataclass
class ConnectionPoolMetrics:
    """连接池性能指标"""

    total_connections: int = 0
    active_connections: int = 0
    idle_connections: int = 0
    waiting_requests: int = 0
    pool_utilization: float = 0.0
    avg_wait_time_ms: float = 0.0
    max_wait_time_ms: float = 0.0
    connection_errors: int = 0
    connection_timeouts: int = 0
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class TransactionMetrics:
    """事务性能指标"""

    transaction_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_ms: float = 0.0
    query_count: int = 0
    rows_affected: int = 0
    lock_wait_time_ms: float = 0.0
    deadlock_retries: int = 0
    status: str = "pending"  # pending, committed, rolled_back, failed
    isolation_level: str = "READ_COMMITTED"
    connection_id: Optional[str] = None


class OptimizedConnectionPool:
    """优化的MySQL连接池"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 连接池配置
        self.min_connections = config.get("min_connections", 5)
        self.max_connections = config.get("max_connections", 50)
        self.max_idle_time = config.get("max_idle_time", 300)  # 5分钟
        self.connection_timeout = config.get("connection_timeout", 30)
        self.validation_query = config.get("validation_query", "SELECT 1")

        # 连接池状态
        self._connections = Queue(maxsize=self.max_connections)
        self._active_connections = set()
        self._connection_metadata = {}
        self._pool_lock = threading.RLock()
        self._metrics = ConnectionPoolMetrics()
        self._shutdown = False

        # 性能优化参数
        self.enable_connection_validation = config.get("enable_validation", True)
        self.validate_on_borrow = config.get("validate_on_borrow", True)
        self.validate_on_return = config.get("validate_on_return", False)
        self.remove_abandoned = config.get("remove_abandoned", True)
        self.remove_abandoned_timeout = config.get("remove_abandoned_timeout", 300)

        # 监控和统计
        self._wait_times = []
        self._error_count = 0
        self._timeout_count = 0

        # 启动后台维护任务
        self._maintenance_task = None

    async def initialize(self):
        """初始化连接池"""
        self.logger.info(
            f"初始化MySQL连接池: min={self.min_connections}, max={self.max_connections}"
        )

        # 创建最小连接数
        for _ in range(self.min_connections):
            try:
                conn = await self._create_connection()
                await self._put_connection(conn)
            except Exception as e:
                self.logger.error(f"初始化连接失败: {e}")

        # 启动维护任务
        self._maintenance_task = asyncio.create_task(self._maintenance_loop())

        self.logger.info(f"连接池初始化完成，当前连接数: {self._connections.qsize()}")

    async def _create_connection(self) -> Any:
        """创建新连接"""
        # 这里应该是实际的MySQL连接创建逻辑
        # 模拟连接创建
        connection = {
            "id": f"conn_{int(time.time() * 1000)}_{id(self)}",
            "created_at": datetime.now(),
            "last_used": datetime.now(),
            "query_count": 0,
            "is_valid": True,
            "transaction_count": 0,
        }

        # 设置连接优化参数
        await self._optimize_connection(connection)

        return connection

    async def _optimize_connection(self, connection: Any):
        """优化连接设置"""
        # 这里应该设置MySQL连接的各种优化参数
        optimization_settings = {
            "autocommit": False,
            "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_DATE,NO_ZERO_IN_DATE,ERROR_FOR_DIVISION_BY_ZERO",
            "transaction_isolation": "READ-COMMITTED",
            "innodb_lock_wait_timeout": 50,
            "query_cache_type": "ON",
            "query_cache_size": "128M",
        }

        # 模拟设置应用
        connection["optimization_settings"] = optimization_settings
        self.logger.debug(f"连接 {connection['id']} 优化设置已应用")

    async def get_connection(self) -> Any:
        """获取连接"""
        wait_start = time.time()

        try:
            # 尝试从池中获取空闲连接
            connection = await self._get_idle_connection()

            if connection is None:
                # 创建新连接
                if len(self._active_connections) < self.max_connections:
                    connection = await self._create_connection()
                else:
                    # 等待连接可用
                    connection = await self._wait_for_connection()

            # 验证连接
            if self.validate_on_borrow and not await self._validate_connection(
                connection
            ):
                await self._remove_connection(connection)
                return await self.get_connection()  # 递归获取有效连接

            # 标记为活跃连接
            await self._activate_connection(connection)

            # 更新统计
            wait_time = (time.time() - wait_start) * 1000
            self._wait_times.append(wait_time)
            self._metrics.successful_requests += 1

            return connection

        except Exception as e:
            self._error_count += 1
            self._metrics.failed_requests += 1
            self.logger.error(f"获取连接失败: {e}")
            raise

    async def return_connection(self, connection: Any, is_error: bool = False):
        """归还连接"""
        if connection is None:
            return

        try:
            if is_error:
                # 错误连接直接移除
                await self._remove_connection(connection)
                return

            # 验证连接
            if self.validate_on_return and not await self._validate_connection(
                connection
            ):
                await self._remove_connection(connection)
                return

            # 重置连接状态
            await self._reset_connection(connection)

            # 归还到池中
            await self._deactivate_connection(connection)
            await self._put_connection(connection)

        except Exception as e:
            self.logger.error(f"归还连接失败: {e}")
            await self._remove_connection(connection)

    async def _get_idle_connection(self) -> Optional[Any]:
        """获取空闲连接"""
        try:
            return self._connections.get_nowait()
        except Empty:
            return None

    async def _put_connection(self, connection: Any):
        """放入连接到池中"""
        try:
            self._connections.put_nowait(connection)
            connection["last_used"] = datetime.now()
        except Exception:
            # 池已满，关闭连接
            await self._close_connection(connection)

    async def _wait_for_connection(self, timeout: float = None) -> Any:
        """等待连接可用"""
        timeout = timeout or self.connection_timeout

        for _ in range(int(timeout * 10)):  # 100ms检查间隔
            connection = await self._get_idle_connection()
            if connection:
                return connection
            await asyncio.sleep(0.1)

        self._timeout_count += 1
        self._metrics.connection_timeouts += 1
        raise TimeoutError("等待连接超时")

    async def _validate_connection(self, connection: Any) -> bool:
        """验证连接有效性"""
        try:
            # 模拟验证查询
            if not connection.get("is_valid", False):
                return False

            # 检查连接时间
            max_lifetime = self.config.get("max_connection_lifetime", 3600)  # 1小时
            if (
                datetime.now() - connection["created_at"]
            ).total_seconds() > max_lifetime:
                return False

            return True

        except Exception as e:
            self.logger.warning(f"连接验证失败: {e}")
            return False

    async def _reset_connection(self, connection: Any):
        """重置连接状态"""
        # 回滚未提交事务
        # 重置会话变量
        # 清理临时表等
        connection["query_count"] = 0
        connection["transaction_count"] = 0

    async def _activate_connection(self, connection: Any):
        """激活连接"""
        with self._pool_lock:
            self._active_connections.add(connection["id"])
            self._connection_metadata[connection["id"]] = {
                "connection": weakref.ref(connection),
                "activated_at": datetime.now(),
                "thread_id": threading.get_ident(),
            }

    async def _deactivate_connection(self, connection: Any):
        """停用连接"""
        with self._pool_lock:
            self._active_connections.discard(connection["id"])
            self._connection_metadata.pop(connection["id"], None)

    async def _remove_connection(self, connection: Any):
        """移除连接"""
        await self._deactivate_connection(connection)
        await self._close_connection(connection)

    async def _close_connection(self, connection: Any):
        """关闭连接"""
        try:
            # 实际关闭连接的逻辑
            connection["is_valid"] = False
            self.logger.debug(f"连接 {connection['id']} 已关闭")
        except Exception as e:
            self.logger.warning(f"关闭连接失败: {e}")

    async def _maintenance_loop(self):
        """连接池维护循环"""
        while not self._shutdown:
            try:
                await self._cleanup_idle_connections()
                await self._remove_abandoned_connections()
                await self._update_metrics()
                await asyncio.sleep(30)  # 30秒维护间隔
            except Exception as e:
                self.logger.error(f"连接池维护异常: {e}")
                await asyncio.sleep(60)

    async def _cleanup_idle_connections(self):
        """清理空闲连接"""
        current_time = datetime.now()
        connections_to_remove = []

        # 检查空闲连接
        temp_connections = []
        while not self._connections.empty():
            try:
                conn = self._connections.get_nowait()
                idle_time = (current_time - conn["last_used"]).total_seconds()

                if (
                    idle_time > self.max_idle_time
                    and self._connections.qsize() > self.min_connections
                ):
                    connections_to_remove.append(conn)
                else:
                    temp_connections.append(conn)
            except Empty:
                break

        # 重新放入有效连接
        for conn in temp_connections:
            await self._put_connection(conn)

        # 关闭过期连接
        for conn in connections_to_remove:
            await self._close_connection(conn)

        if connections_to_remove:
            self.logger.info(f"清理了 {len(connections_to_remove)} 个空闲连接")

    async def _remove_abandoned_connections(self):
        """移除被遗弃的连接"""
        if not self.remove_abandoned:
            return

        current_time = datetime.now()
        abandoned_connections = []

        with self._pool_lock:
            for conn_id, metadata in list(self._connection_metadata.items()):
                activated_time = metadata["activated_at"]
                if (
                    current_time - activated_time
                ).total_seconds() > self.remove_abandoned_timeout:
                    abandoned_connections.append(conn_id)

        for conn_id in abandoned_connections:
            self.logger.warning(f"移除被遗弃的连接: {conn_id}")
            with self._pool_lock:
                self._active_connections.discard(conn_id)
                self._connection_metadata.pop(conn_id, None)

    async def _update_metrics(self):
        """更新性能指标"""
        with self._pool_lock:
            self._metrics.total_connections = (
                len(self._active_connections) + self._connections.qsize()
            )
            self._metrics.active_connections = len(self._active_connections)
            self._metrics.idle_connections = self._connections.qsize()
            self._metrics.pool_utilization = (
                len(self._active_connections) / self.max_connections
            )
            self._metrics.connection_errors = self._error_count
            self._metrics.connection_timeouts = self._timeout_count
            self._metrics.total_requests = (
                self._metrics.successful_requests + self._metrics.failed_requests
            )

        # 计算等待时间统计
        if self._wait_times:
            self._metrics.avg_wait_time_ms = sum(self._wait_times) / len(
                self._wait_times
            )
            self._metrics.max_wait_time_ms = max(self._wait_times)
            # 保留最近1000个等待时间记录
            if len(self._wait_times) > 1000:
                self._wait_times = self._wait_times[-1000:]

        self._metrics.timestamp = datetime.now()

    def get_metrics(self) -> ConnectionPoolMetrics:
        """获取连接池指标"""
        return self._metrics

    async def shutdown(self):
        """关闭连接池"""
        self.logger.info("开始关闭连接池")
        self._shutdown = True

        if self._maintenance_task:
            self._maintenance_task.cancel()
            try:
                await self._maintenance_task
            except asyncio.CancelledError:
                pass

        # 关闭所有连接
        while not self._connections.empty():
            try:
                conn = self._connections.get_nowait()
                await self._close_connection(conn)
            except Empty:
                break

        self.logger.info("连接池已关闭")


class TransactionManager:
    """优化的事务管理器"""

    def __init__(self, connection_pool: OptimizedConnectionPool):
        self.connection_pool = connection_pool
        self.logger = logging.getLogger(__name__)

        # 事务配置
        self.default_isolation_level = "READ_COMMITTED"
        self.max_retry_attempts = 3
        self.deadlock_retry_delay = 0.1  # 100ms

        # 性能监控
        self._active_transactions = {}
        self._transaction_history = []
        self._deadlock_count = 0
        self._transaction_metrics = {}

    @asynccontextmanager
    async def transaction(self, isolation_level: str = None, readonly: bool = False):
        """事务上下文管理器"""
        transaction_id = f"txn_{int(time.time() * 1000)}_{id(self)}"
        connection = None

        try:
            # 获取连接
            connection = await self.connection_pool.get_connection()

            # 创建事务记录
            txn_metrics = TransactionMetrics(
                transaction_id=transaction_id,
                start_time=datetime.now(),
                isolation_level=isolation_level or self.default_isolation_level,
                connection_id=connection["id"] if connection else None,
            )

            self._active_transactions[transaction_id] = txn_metrics

            # 开始事务
            await self._begin_transaction(connection, isolation_level, readonly)

            yield TransactionContext(transaction_id, connection, self)

            # 提交事务
            await self._commit_transaction(connection, txn_metrics)
            txn_metrics.status = "committed"

        except Exception as e:
            if connection:
                await self._rollback_transaction(connection, txn_metrics)
                txn_metrics.status = "rolled_back"
            else:
                txn_metrics.status = "failed"

            self.logger.error(f"事务 {transaction_id} 失败: {e}")
            raise
        finally:
            # 清理资源
            if connection:
                await self.connection_pool.return_connection(
                    connection, txn_metrics.status == "failed"
                )

            # 记录事务指标
            if transaction_id in self._active_transactions:
                txn_metrics = self._active_transactions.pop(transaction_id)
                txn_metrics.end_time = datetime.now()
                txn_metrics.duration_ms = (
                    txn_metrics.end_time - txn_metrics.start_time
                ).total_seconds() * 1000
                self._transaction_history.append(txn_metrics)

                # 保留最近1000个事务记录
                if len(self._transaction_history) > 1000:
                    self._transaction_history = self._transaction_history[-1000:]

    async def _begin_transaction(
        self, connection: Any, isolation_level: str = None, readonly: bool = False
    ):
        """开始事务"""
        # 设置隔离级别
        if isolation_level:
            # 模拟设置隔离级别
            pass

        # 设置只读
        if readonly:
            # 模拟设置只读
            pass

        # 开始事务
        # 模拟BEGIN语句
        self.logger.debug(f"事务已开始: {connection['id']}")

    async def _commit_transaction(
        self, connection: Any, txn_metrics: TransactionMetrics
    ):
        """提交事务"""
        # 模拟COMMIT语句
        txn_metrics.query_count += 1
        self.logger.debug(f"事务已提交: {connection['id']}")

    async def _rollback_transaction(
        self, connection: Any, txn_metrics: TransactionMetrics
    ):
        """回滚事务"""
        # 模拟ROLLBACK语句
        txn_metrics.query_count += 1
        self.logger.debug(f"事务已回滚: {connection['id']}")

    async def execute_with_retry(
        self, connection: Any, query: str, params: Tuple = None
    ) -> Any:
        """带重试的查询执行"""
        for attempt in range(self.max_retry_attempts):
            try:
                # 模拟查询执行
                result = await self._execute_query(connection, query, params)
                return result

            except Exception as e:
                if self._is_deadlock_error(e) and attempt < self.max_retry_attempts - 1:
                    self._deadlock_count += 1
                    self.logger.warning(f"检测到死锁，第{attempt + 1}次重试: {e}")
                    await asyncio.sleep(
                        self.deadlock_retry_delay * (2**attempt)
                    )  # 指数退避
                    continue
                else:
                    raise

    async def _execute_query(
        self, connection: Any, query: str, params: Tuple = None
    ) -> Any:
        """执行查询"""
        start_time = time.time()

        # 模拟查询执行
        await asyncio.sleep(0.001)  # 模拟1ms查询时间

        execution_time = (time.time() - start_time) * 1000
        connection["query_count"] += 1

        return {
            "execution_time_ms": execution_time,
            "rows_affected": 1,
            "result": "success",
        }

    def _is_deadlock_error(self, error: Exception) -> bool:
        """检查是否是死锁错误"""
        # 检查MySQL死锁错误码
        error_msg = str(error).lower()
        return "deadlock" in error_msg or "lock wait timeout" in error_msg

    def get_transaction_metrics(self) -> Dict[str, Any]:
        """获取事务指标"""
        if not self._transaction_history:
            return {}

        recent_transactions = self._transaction_history[-100:]  # 最近100个事务

        durations = [txn.duration_ms for txn in recent_transactions]
        successful_txns = [
            txn for txn in recent_transactions if txn.status == "committed"
        ]
        failed_txns = [
            txn
            for txn in recent_transactions
            if txn.status in ["rolled_back", "failed"]
        ]

        return {
            "total_transactions": len(self._transaction_history),
            "active_transactions": len(self._active_transactions),
            "avg_duration_ms": sum(durations) / len(durations) if durations else 0,
            "max_duration_ms": max(durations) if durations else 0,
            "min_duration_ms": min(durations) if durations else 0,
            "success_rate": (
                len(successful_txns) / len(recent_transactions)
                if recent_transactions
                else 0
            ),
            "failure_rate": (
                len(failed_txns) / len(recent_transactions)
                if recent_transactions
                else 0
            ),
            "deadlock_count": self._deadlock_count,
            "deadlock_rate": (
                self._deadlock_count / len(self._transaction_history)
                if self._transaction_history
                else 0
            ),
            "transactions_under_500ms": sum(1 for d in durations if d <= 500),
            "performance_score": self._calculate_transaction_performance_score(
                recent_transactions
            ),
        }

    def _calculate_transaction_performance_score(
        self, transactions: List[TransactionMetrics]
    ) -> Dict[str, Any]:
        """计算事务性能评分"""
        if not transactions:
            return {"score": 0, "grade": "N/A"}

        durations = [txn.duration_ms for txn in transactions]
        avg_duration = sum(durations) / len(durations)
        under_500ms_ratio = sum(1 for d in durations if d <= 500) / len(durations)
        success_rate = sum(
            1 for txn in transactions if txn.status == "committed"
        ) / len(transactions)

        score = 0

        # 平均事务时间评分 (40分)
        if avg_duration <= 50:
            score += 40
        elif avg_duration <= 100:
            score += 35
        elif avg_duration <= 500:
            score += 30
        elif avg_duration <= 500:
            score += 20
        else:
            score += 10

        # 快速事务比例评分 (30分)
        if under_500ms_ratio >= 0.95:
            score += 30
        elif under_500ms_ratio >= 0.9:
            score += 25
        elif under_500ms_ratio >= 0.8:
            score += 20
        else:
            score += 10

        # 成功率评分 (30分)
        if success_rate >= 0.99:
            score += 30
        elif success_rate >= 0.95:
            score += 25
        elif success_rate >= 0.9:
            score += 20
        else:
            score += 10

        # 确定等级
        if score >= 90:
            grade = "S"
        elif score >= 80:
            grade = "A"
        elif score >= 70:
            grade = "B"
        elif score >= 60:
            grade = "C"
        else:
            grade = "D"

        return {
            "score": score,
            "grade": grade,
            "avg_duration_ms": avg_duration,
            "under_500ms_ratio": under_500ms_ratio,
            "success_rate": success_rate,
        }


class TransactionContext:
    """事务上下文"""

    def __init__(
        self, transaction_id: str, connection: Any, manager: TransactionManager
    ):
        self.transaction_id = transaction_id
        self.connection = connection
        self.manager = manager

    async def execute(self, query: str, params: Tuple = None) -> Any:
        """执行查询"""
        return await self.manager.execute_with_retry(self.connection, query, params)

    async def execute_many(self, query: str, params_list: List[Tuple]) -> List[Any]:
        """批量执行查询"""
        results = []
        for params in params_list:
            result = await self.execute(query, params)
            results.append(result)
        return results
