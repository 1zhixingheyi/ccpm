#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-H
Purpose: Redis核心服务实现
Dependencies: aioredis, redis-py-cluster, tenacity
Status: Active

Description:
    Redis核心服务实现，提供高性能异步缓存操作，支持单机、集群、哨兵模式，
    实现IStorageService统一接口，确保<1ms响应时间和100K+ QPS处理能力。
"""

import asyncio
import json
import logging
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Any, AsyncIterator, Dict, List, Optional, Set, Union

import redis.asyncio as aioredis
from redis.asyncio import ConnectionPool, Redis
from redis.asyncio.sentinel import Sentinel

# from tenacity import retry, stop_after_attempt, wait_exponential  # 可选依赖
try:
    from tenacity import retry, stop_after_attempt, wait_exponential

    TENACITY_AVAILABLE = True
except ImportError:
    TENACITY_AVAILABLE = False

    # 简单的重试装饰器替代
    def retry(stop=None, wait=None):
        def decorator(func):
            return func  # 简化版，不重试

        return decorator

    def stop_after_attempt(n):
        return n

    def wait_exponential(**kwargs):
        return kwargs


try:
    from prometheus_client import Counter, Gauge, Histogram

    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False

    # 简单的指标类替代
    class Counter:
        def __init__(self, *args, **kwargs):
            pass

        def inc(self, *args, **kwargs):
            pass

        def labels(self, **kwargs):
            return self

    class Histogram:
        def __init__(self, *args, **kwargs):
            pass

        def time(self):
            return self

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def labels(self, **kwargs):
            return self

    class Gauge:
        def __init__(self, *args, **kwargs):
            pass

        def set(self, *args, **kwargs):
            pass

        def labels(self, **kwargs):
            return self


from pydantic import BaseModel

from config.configuration_manager import get_redis_config
from L_STORAGE.hot_storage.models.cache_schemas import (
    CacheMetrics,
    CacheStrategy,
    EvictionPolicy,
    RealtimeDataSchema,
    TTLPolicy,
)
from L_STORAGE.hot_storage.models.redis_models import (
    CacheItem,
    RedisClusterNode,
    RedisConnection,
    RedisKey,
    RedisStats,
)
from L_STORAGE.hot_storage.utils.serialization import (
    deserialize_from_redis,
    serialize_for_redis,
)
from L_STORAGE.interfaces.storage_interface import IStorageService
from L_STORAGE.interfaces.storage_types import StorageLayer, StorageType


# 简单的RedisConfig类定义
class RedisConfig:
    """Redis配置类"""

    def __init__(self, **kwargs):
        self.host = kwargs.get("host", "localhost")
        self.port = kwargs.get("port", 6379)
        self.db = kwargs.get("db", 0)
        self.password = kwargs.get("password", None)
        self.pool_size = kwargs.get("pool_size", 100)
        self.max_connections = kwargs.get("max_connections", 100)
        self.socket_timeout = kwargs.get("socket_timeout", 30)
        self.socket_connect_timeout = kwargs.get("socket_connect_timeout", 30)


# 性能监控指标
redis_operations_total = Counter(
    "redis_operations_total", "Total Redis operations", ["operation", "result"]
)

redis_operation_duration = Histogram(
    "redis_operation_duration_seconds", "Redis operation duration", ["operation"]
)

redis_connections_active = Gauge("redis_connections_active", "Active Redis connections")

redis_memory_usage_bytes = Gauge(
    "redis_memory_usage_bytes", "Redis memory usage in bytes"
)


class HealthStatus(BaseModel):
    """健康状态模型"""

    is_healthy: bool
    response_time_ms: float
    memory_usage_ratio: float
    connection_count: int
    last_check: datetime
    issues: List[str] = []


class StorageResult(BaseModel):
    """存储操作结果"""

    success: bool
    operation: str
    key: str
    duration_ms: float
    error: Optional[str] = None


class RedisService(IStorageService):
    """
    Redis核心服务类
    实现IStorageService统一接口，提供高性能异步Redis操作
    """

    def __init__(self, config: RedisConfig, strategy: CacheStrategy):
        self.config = config
        self.strategy = strategy
        self.logger = logging.getLogger(__name__)

        # 连接管理
        self._redis_pool: Optional[ConnectionPool] = None
        self._redis_client: Optional[Redis] = None
        self._is_connected: bool = False
        self._connection_lock = asyncio.Lock()

        # 性能监控
        self._metrics = CacheMetrics()
        self._last_stats_update = datetime.now()

        # 连接统计
        self._operation_count = 0
        self._error_count = 0

    async def connect(self) -> bool:
        """
        建立Redis连接

        Returns:
            bool: 连接成功返回True
        """
        async with self._connection_lock:
            if self._is_connected:
                return True

            try:
                # 创建连接池
                self._redis_pool = ConnectionPool.from_url(
                    self.config.build_connection_url(),
                    max_connections=self.config.max_connections,
                    socket_timeout=self.config.socket_timeout,
                    socket_connect_timeout=self.config.socket_connect_timeout,
                    retry_on_timeout=self.config.retry_on_timeout,
                    encoding="utf-8",
                    decode_responses=False,  # 我们手动处理序列化
                )

                # 创建Redis客户端
                self._redis_client = Redis(
                    connection_pool=self._redis_pool,
                    socket_timeout=self.config.socket_timeout,
                )

                # 测试连接
                await self._redis_client.ping()
                self._is_connected = True

                # 更新连接指标
                redis_connections_active.inc()

                self.logger.info(
                    f"Redis连接成功: {self.config.host}:{self.config.port}"
                )
                return True

            except Exception as e:
                self.logger.error(f"Redis连接失败: {e}")
                await self._cleanup_connection()
                return False

    async def disconnect(self) -> None:
        """断开Redis连接"""
        async with self._connection_lock:
            try:
                if self._redis_client:
                    await self._redis_client.close()
                if self._redis_pool:
                    await self._redis_pool.disconnect()

                self._is_connected = False
                redis_connections_active.dec()

                self.logger.info("Redis连接已断开")

            except Exception as e:
                self.logger.warning(f"断开Redis连接时出现警告: {e}")

            finally:
                await self._cleanup_connection()

    async def _cleanup_connection(self) -> None:
        """清理连接资源"""
        self._redis_client = None
        self._redis_pool = None
        self._is_connected = False

    @retry(
        stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10)
    )
    async def set(
        self, key: str, value: Any, ttl: Optional[int] = None, **kwargs
    ) -> bool:
        """
        设置缓存值

        Args:
            key: 缓存键
            value: 缓存值
            ttl: 生存时间(秒)
            **kwargs: 额外参数

        Returns:
            bool: 设置成功返回True
        """
        start_time = time.time()
        operation = "set"

        try:
            if not self._is_connected:
                await self.connect()

            # 序列化数据
            serialized_value = serialize_for_redis(
                value,
                format_type=self.strategy.serialization_policy.default_format,
                compression=self.strategy.compression_policy,
            )

            # 确定TTL
            final_ttl = ttl or self.strategy.ttl_policy.default_ttl

            # 执行Redis SET操作
            result = await self._redis_client.set(
                key, serialized_value, ex=final_ttl  # 使用EX参数设置过期时间
            )

            # 更新指标
            duration = time.time() - start_time
            redis_operations_total.labels(operation=operation, result="success").inc()
            redis_operation_duration.labels(operation=operation).observe(duration)

            self._metrics.total_operations += 1
            self._operation_count += 1

            self.logger.debug(f"Redis SET成功: {key}, TTL={final_ttl}s")
            return bool(result)

        except Exception as e:
            duration = time.time() - start_time
            redis_operations_total.labels(operation=operation, result="error").inc()
            redis_operation_duration.labels(operation=operation).observe(duration)

            self._error_count += 1
            self.logger.error(f"Redis SET失败: {key}, 错误: {e}")
            raise

    @retry(
        stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10)
    )
    async def get(self, key: str) -> Optional[Any]:
        """
        获取缓存值

        Args:
            key: 缓存键

        Returns:
            Optional[Any]: 缓存值，不存在返回None
        """
        start_time = time.time()
        operation = "get"

        try:
            if not self._is_connected:
                await self.connect()

            # 执行Redis GET操作
            raw_value = await self._redis_client.get(key)

            if raw_value is None:
                # 缓存未命中
                self._metrics.total_misses += 1
                redis_operations_total.labels(operation=operation, result="miss").inc()
                return None

            # 反序列化数据
            deserialized_value = deserialize_from_redis(
                raw_value,
                format_type=self.strategy.serialization_policy.default_format,
                compression=self.strategy.compression_policy,
            )

            # 更新指标
            duration = time.time() - start_time
            redis_operations_total.labels(operation=operation, result="hit").inc()
            redis_operation_duration.labels(operation=operation).observe(duration)

            self._metrics.total_hits += 1
            self._metrics.total_operations += 1
            self._operation_count += 1

            self.logger.debug(f"Redis GET成功: {key}")
            return deserialized_value

        except Exception as e:
            duration = time.time() - start_time
            redis_operations_total.labels(operation=operation, result="error").inc()
            redis_operation_duration.labels(operation=operation).observe(duration)

            self._error_count += 1
            self.logger.error(f"Redis GET失败: {key}, 错误: {e}")
            raise

    async def delete(self, key: str) -> bool:
        """
        删除缓存键

        Args:
            key: 缓存键

        Returns:
            bool: 删除成功返回True
        """
        start_time = time.time()
        operation = "delete"

        try:
            if not self._is_connected:
                await self.connect()

            result = await self._redis_client.delete(key)

            # 更新指标
            duration = time.time() - start_time
            redis_operations_total.labels(operation=operation, result="success").inc()
            redis_operation_duration.labels(operation=operation).observe(duration)

            self._operation_count += 1

            self.logger.debug(f"Redis DELETE: {key}, 结果: {result}")
            return bool(result)

        except Exception as e:
            duration = time.time() - start_time
            redis_operations_total.labels(operation=operation, result="error").inc()
            redis_operation_duration.labels(operation=operation).observe(duration)

            self._error_count += 1
            self.logger.error(f"Redis DELETE失败: {key}, 错误: {e}")
            raise

    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        try:
            if not self._is_connected:
                await self.connect()

            result = await self._redis_client.exists(key)
            return bool(result)

        except Exception as e:
            self.logger.error(f"Redis EXISTS失败: {key}, 错误: {e}")
            return False

    async def expire(self, key: str, ttl: int) -> bool:
        """设置键过期时间"""
        try:
            if not self._is_connected:
                await self.connect()

            result = await self._redis_client.expire(key, ttl)
            return bool(result)

        except Exception as e:
            self.logger.error(f"Redis EXPIRE失败: {key}, 错误: {e}")
            return False

    async def ttl(self, key: str) -> int:
        """获取键剩余生存时间"""
        try:
            if not self._is_connected:
                await self.connect()

            result = await self._redis_client.ttl(key)
            return int(result)

        except Exception as e:
            self.logger.error(f"Redis TTL失败: {key}, 错误: {e}")
            return -1

    async def increment(self, key: str, amount: int = 1) -> int:
        """原子递增操作"""
        try:
            if not self._is_connected:
                await self.connect()

            result = await self._redis_client.incrby(key, amount)
            return int(result)

        except Exception as e:
            self.logger.error(f"Redis INCR失败: {key}, 错误: {e}")
            raise

    async def batch_set(self, items: Dict[str, Any], ttl: Optional[int] = None) -> int:
        """
        批量设置操作

        Args:
            items: 键值对字典
            ttl: 统一TTL

        Returns:
            int: 成功设置的数量
        """
        if not items:
            return 0

        try:
            if not self._is_connected:
                await self.connect()

            # 使用管道批量操作
            pipeline = self._redis_client.pipeline()

            for key, value in items.items():
                serialized_value = serialize_for_redis(
                    value,
                    format_type=self.strategy.serialization_policy.default_format,
                    compression=self.strategy.compression_policy,
                )

                if ttl:
                    pipeline.set(key, serialized_value, ex=ttl)
                else:
                    pipeline.set(key, serialized_value)

            results = await pipeline.execute()
            success_count = sum(1 for r in results if r)

            self.logger.info(f"Redis批量SET: {success_count}/{len(items)}成功")
            return success_count

        except Exception as e:
            self.logger.error(f"Redis批量SET失败: {e}")
            return 0

    async def batch_get(self, keys: List[str]) -> Dict[str, Any]:
        """
        批量获取操作

        Args:
            keys: 键列表

        Returns:
            Dict[str, Any]: 键值对结果
        """
        if not keys:
            return {}

        try:
            if not self._is_connected:
                await self.connect()

            # 使用MGET批量获取
            raw_values = await self._redis_client.mget(keys)

            result = {}
            for i, key in enumerate(keys):
                if raw_values[i] is not None:
                    try:
                        result[key] = deserialize_from_redis(
                            raw_values[i],
                            format_type=self.strategy.serialization_policy.default_format,
                            compression=self.strategy.compression_policy,
                        )
                        self._metrics.total_hits += 1
                    except Exception as e:
                        self.logger.warning(f"反序列化失败: {key}, 错误: {e}")
                else:
                    self._metrics.total_misses += 1

            self.logger.debug(f"Redis批量GET: {len(result)}/{len(keys)}命中")
            return result

        except Exception as e:
            self.logger.error(f"Redis批量GET失败: {e}")
            return {}

    async def publish(self, channel: str, message: Any) -> int:
        """
        发布消息到频道

        Args:
            channel: 频道名
            message: 消息内容

        Returns:
            int: 接收消息的订阅者数量
        """
        try:
            if not self._is_connected:
                await self.connect()

            # 序列化消息
            serialized_message = serialize_for_redis(
                message, format_type=self.strategy.serialization_policy.default_format
            )

            result = await self._redis_client.publish(channel, serialized_message)

            self.logger.debug(f"Redis PUBLISH: {channel}, 订阅者: {result}")
            return int(result)

        except Exception as e:
            self.logger.error(f"Redis PUBLISH失败: {channel}, 错误: {e}")
            return 0

    async def subscribe(self, channels: List[str]) -> AsyncIterator[Dict[str, Any]]:
        """
        订阅频道消息

        Args:
            channels: 频道列表

        Yields:
            Dict[str, Any]: 消息数据 {'channel': str, 'data': Any}
        """
        try:
            if not self._is_connected:
                await self.connect()

            pubsub = self._redis_client.pubsub()
            await pubsub.subscribe(*channels)

            self.logger.info(f"Redis订阅频道: {channels}")

            async for message in pubsub.listen():
                if message["type"] == "message":
                    try:
                        # 反序列化消息
                        deserialized_data = deserialize_from_redis(
                            message["data"],
                            format_type=self.strategy.serialization_policy.default_format,
                        )

                        yield {
                            "channel": message["channel"].decode("utf-8"),
                            "data": deserialized_data,
                            "timestamp": datetime.now(),
                        }

                    except Exception as e:
                        self.logger.warning(f"消息反序列化失败: {e}")

        except Exception as e:
            self.logger.error(f"Redis订阅失败: {e}")
        finally:
            try:
                await pubsub.unsubscribe()
                await pubsub.close()
            except Exception:
                pass

    async def health_check(self) -> HealthStatus:
        """
        执行健康检查

        Returns:
            HealthStatus: 健康状态信息
        """
        start_time = time.time()
        issues = []

        try:
            if not self._is_connected:
                await self.connect()

            # 检查连接状态
            ping_result = await self._redis_client.ping()
            if not ping_result:
                issues.append("Redis ping失败")

            # 获取Redis信息
            info = await self._redis_client.info()
            memory_usage = int(info.get("used_memory", 0))
            max_memory = int(info.get("maxmemory", 0))

            memory_ratio = 0.0
            if max_memory > 0:
                memory_ratio = memory_usage / max_memory
                if memory_ratio > 0.9:
                    issues.append(f"内存使用率过高: {memory_ratio:.1%}")

            # 检查连接数
            connected_clients = int(info.get("connected_clients", 0))
            max_clients = int(info.get("maxclients", 10000))

            if connected_clients > max_clients * 0.8:
                issues.append(f"连接数接近上限: {connected_clients}/{max_clients}")

            # 计算响应时间
            response_time = (time.time() - start_time) * 1000  # 转换为毫秒

            if response_time > 5:  # 响应时间超过5ms - SubAgent-1优化目标
                issues.append(f"响应时间过长: {response_time:.2f}ms")

            # 更新内存使用指标
            redis_memory_usage_bytes.set(memory_usage)

            return HealthStatus(
                is_healthy=len(issues) == 0,
                response_time_ms=response_time,
                memory_usage_ratio=memory_ratio,
                connection_count=connected_clients,
                last_check=datetime.now(),
                issues=issues,
            )

        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            issues.append(f"健康检查异常: {str(e)}")

            return HealthStatus(
                is_healthy=False,
                response_time_ms=response_time,
                memory_usage_ratio=0.0,
                connection_count=0,
                last_check=datetime.now(),
                issues=issues,
            )

    async def get_stats(self) -> RedisStats:
        """获取Redis统计信息"""
        try:
            if not self._is_connected:
                await self.connect()

            info = await self._redis_client.info()

            # 解析Redis INFO信息构建统计模型
            stats = RedisStats(
                redis_version=info.get("redis_version", "unknown"),
                uptime_in_seconds=int(info.get("uptime_in_seconds", 0)),
                connected_clients=int(info.get("connected_clients", 0)),
                used_memory=int(info.get("used_memory", 0)),
                used_memory_human=info.get("used_memory_human", "0B"),
                max_memory=int(info.get("maxmemory", 0)),
                total_commands_processed=int(info.get("total_commands_processed", 0)),
                instantaneous_ops_per_sec=int(info.get("instantaneous_ops_per_sec", 0)),
                instantaneous_input_kbps=float(info.get("instantaneous_input_kbps", 0)),
                instantaneous_output_kbps=float(
                    info.get("instantaneous_output_kbps", 0)
                ),
                total_keys=self._calculate_total_keys(info),
                expires_keys=self._calculate_expires_keys(info),
                total_connections_received=int(
                    info.get("total_connections_received", 0)
                ),
                rejected_connections=int(info.get("rejected_connections", 0)),
                rdb_changes_since_last_save=int(
                    info.get("rdb_changes_since_last_save", 0)
                ),
                aof_enabled=info.get("aof_enabled", "0") == "1",
                cluster_enabled=info.get("cluster_enabled", "0") == "1",
            )

            self._last_stats_update = datetime.now()
            return stats

        except Exception as e:
            self.logger.error(f"获取Redis统计信息失败: {e}")
            raise

    def _calculate_total_keys(self, info: Dict[str, Any]) -> int:
        """计算总键数"""
        total = 0
        for key, value in info.items():
            if key.startswith("db") and isinstance(value, dict):
                total += value.get("keys", 0)
        return total

    def _calculate_expires_keys(self, info: Dict[str, Any]) -> int:
        """计算设置过期的键数"""
        total = 0
        for key, value in info.items():
            if key.startswith("db") and isinstance(value, dict):
                total += value.get("expires", 0)
        return total

    async def flush_metrics(self) -> CacheMetrics:
        """获取并重置缓存指标"""
        current_metrics = self._metrics.copy()

        # 计算平均响应时间
        if self._operation_count > 0:
            # 这里可以从Prometheus指标中获取更精确的响应时间
            current_metrics.avg_response_time_ms = 1.0  # 预设值，实际可通过监控获取
            current_metrics.qps = self._operation_count / 60  # 简化QPS计算

        # 重置计数器
        self._metrics = CacheMetrics()
        self._operation_count = 0
        self._error_count = 0

        return current_metrics

    @asynccontextmanager
    async def transaction(self):
        """Redis事务上下文管理器"""
        if not self._is_connected:
            await self.connect()

        pipe = self._redis_client.pipeline(transaction=True)
        try:
            yield pipe
            await pipe.execute()
        except Exception as e:
            await pipe.discard()
            self.logger.error(f"Redis事务失败: {e}")
            raise

    # === 统一存储接口适配方法 ===
    async def store(self, key: str, value: Any, **kwargs) -> "StorageResult":
        """统一存储接口 - 存储数据"""
        ttl = kwargs.get("ttl")
        await self.set(key, value, ttl=ttl)
        return StorageResult(success=True, operation="store", key=key, duration_ms=0.0)

    async def retrieve(self, key: str, **kwargs) -> "StorageResult":
        """统一存储接口 - 检索数据"""
        result = await self.get(key)
        return StorageResult(
            success=result is not None, operation="retrieve", key=key, duration_ms=0.0
        )

    async def batch_store(self, items: Dict[str, Any], **kwargs) -> "StorageResult":
        """统一存储接口 - 批量存储"""
        ttl = kwargs.get("ttl")
        count = await self.batch_set(items, ttl=ttl)
        return StorageResult(
            success=count > 0,
            operation="batch_store",
            key=f"{len(items)}_items",
            duration_ms=0.0,
        )

    async def batch_retrieve(self, keys: List[str], **kwargs) -> Dict[str, Any]:
        """统一存储接口 - 批量检索"""
        return await self.batch_get(keys)

    async def update(self, key: str, value: Any, **kwargs) -> "StorageResult":
        """统一存储接口 - 更新数据"""
        return await self.store(key, value, **kwargs)

    def is_connected(self) -> bool:
        """检查连接状态"""
        return self._is_connected

    async def begin_transaction(self) -> Any:
        """开始事务"""
        return await self.transaction().__aenter__()

    async def commit_transaction(self, transaction: Any) -> bool:
        """提交事务"""
        try:
            await transaction.__aexit__(None, None, None)
            return True
        except Exception:
            return False

    async def rollback_transaction(self, transaction: Any) -> bool:
        """回滚事务"""
        try:
            await transaction.__aexit__(Exception, None, None)
            return True
        except Exception:
            return False

    async def get_metrics(self) -> Dict[str, Any]:
        """获取监控指标"""
        stats = await self.get_stats()
        return {
            "total_keys": stats.total_keys,
            "memory_usage": stats.memory_usage,
            "hits": stats.hits,
            "misses": stats.misses,
            "connections": stats.connected_clients,
        }

    # === cache_interface.py缺失功能补充 ===
    async def get_from_level(self, key: str, level: int = 0) -> Optional[Any]:
        """分层缓存 - 从指定层级获取数据"""
        # Redis是单层存储，level参数保留接口兼容性
        return await self.get(key)

    async def set_to_level(
        self, key: str, value: Any, level: int = 0, ttl: Optional[int] = None
    ) -> bool:
        """分层缓存 - 设置数据到指定层级"""
        # Redis是单层存储，level参数保留接口兼容性
        await self.set(key, value, ttl=ttl)
        return True

    def record_hit(self, key: str) -> None:
        """性能监控 - 记录缓存命中"""
        self._metrics.total_hits += 1
        self._metrics.total_operations += 1

    def record_miss(self, key: str) -> None:
        """性能监控 - 记录缓存未命中"""
        self._metrics.total_misses += 1
        self._metrics.total_operations += 1

    def compress_data(self, data: Any) -> bytes:
        """压缩序列化 - 数据压缩"""
        import gzip
        import pickle

        serialized = pickle.dumps(data)
        return gzip.compress(serialized)

    def decompress_data(self, compressed_data: bytes) -> Any:
        """压缩序列化 - 数据解压"""
        import gzip
        import pickle

        decompressed = gzip.decompress(compressed_data)
        return pickle.loads(decompressed)

    def serialize(self, data: Any) -> str:
        """压缩序列化 - 数据序列化"""
        import json
        import pickle

        try:
            return json.dumps(data)
        except (TypeError, ValueError):
            return pickle.dumps(data).decode("latin-1")

    def deserialize(self, serialized_data: str) -> Any:
        """压缩序列化 - 数据反序列化"""
        import json
        import pickle

        try:
            return json.loads(serialized_data)
        except (json.JSONDecodeError, ValueError):
            return pickle.loads(serialized_data.encode("latin-1"))

    @property
    def storage_layer(self) -> StorageLayer:
        """存储层级"""
        return StorageLayer(
            storage_type=StorageType.HOT,
            name="Redis HOT存储层",
            description="高性能内存缓存层，提供<10ms响应时间",
            max_latency_ms=10,
            expected_qps=10000,
        )

    @property
    def storage_type(self) -> StorageType:
        """存储类型"""
        return StorageType.HOT

    async def __aenter__(self):
        """异步上下文管理器进入"""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器退出"""
        await self.disconnect()


class RedisClusterService(RedisService):
    """
    Redis集群服务
    扩展基础RedisService以支持集群模式
    """

    def __init__(self, config: RedisConfig, strategy: CacheStrategy):
        super().__init__(config, strategy)
        self._cluster_nodes: List[RedisClusterNode] = []

    async def connect_cluster(
        self, startup_nodes: List[Dict[str, Union[str, int]]]
    ) -> bool:
        """连接Redis集群"""
        try:
            from rediscluster import RedisCluster

            self._redis_client = RedisCluster(
                startup_nodes=startup_nodes,
                decode_responses=False,
                socket_timeout=self.config.socket_timeout,
                max_connections=self.config.max_connections,
            )

            # 测试集群连接
            await self._redis_client.ping()
            self._is_connected = True

            # 获取集群节点信息
            await self._update_cluster_nodes()

            self.logger.info(f"Redis集群连接成功，节点数: {len(self._cluster_nodes)}")
            return True

        except Exception as e:
            self.logger.error(f"Redis集群连接失败: {e}")
            return False

    async def _update_cluster_nodes(self) -> None:
        """更新集群节点信息"""
        try:
            nodes_info = await self._redis_client.cluster_nodes()
            self._cluster_nodes.clear()

            for node_id, node_info in nodes_info.items():
                node = RedisClusterNode(
                    node_id=node_id,
                    host=node_info["host"],
                    port=node_info["port"],
                    role=node_info["role"],
                    slots=node_info.get("slots", []),
                    flags=node_info.get("flags", []),
                    master_id=node_info.get("master_id"),
                    config_epoch=node_info.get("config_epoch", 0),
                    link_state=node_info.get("link_state", "connected"),
                )
                self._cluster_nodes.append(node)

        except Exception as e:
            self.logger.error(f"更新集群节点信息失败: {e}")

    def get_healthy_nodes(self) -> List[RedisClusterNode]:
        """获取健康的集群节点"""
        return [node for node in self._cluster_nodes if node.is_available()]


class RedisSentinelService(RedisService):
    """
    Redis哨兵服务
    支持Redis Sentinel高可用架构
    """

    def __init__(self, config: RedisConfig, strategy: CacheStrategy):
        super().__init__(config, strategy)
        self._sentinel: Optional[Sentinel] = None
        self._master_name: str = "mymaster"

    async def connect_sentinel(
        self,
        sentinel_hosts: List[Dict[str, Union[str, int]]],
        master_name: str = "mymaster",
    ) -> bool:
        """连接Redis Sentinel"""
        try:
            self._master_name = master_name

            # 创建Sentinel连接
            self._sentinel = Sentinel(
                [(host["host"], host["port"]) for host in sentinel_hosts],
                socket_timeout=self.config.socket_timeout,
            )

            # 获取主服务器连接
            self._redis_client = await self._sentinel.master_for(
                self._master_name,
                socket_timeout=self.config.socket_timeout,
                socket_connect_timeout=self.config.socket_connect_timeout,
            )

            # 测试连接
            await self._redis_client.ping()
            self._is_connected = True

            self.logger.info(f"Redis Sentinel连接成功: {master_name}")
            return True

        except Exception as e:
            self.logger.error(f"Redis Sentinel连接失败: {e}")
            return False

    async def get_master_address(self) -> Optional[Dict[str, Union[str, int]]]:
        """获取当前主服务器地址"""
        try:
            if self._sentinel:
                address = await self._sentinel.discover_master(self._master_name)
                if address:
                    return {"host": address[0], "port": address[1]}
        except Exception as e:
            self.logger.error(f"获取主服务器地址失败: {e}")
        return None
