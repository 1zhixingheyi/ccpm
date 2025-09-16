"""
存储层数据源自适应连接服务
基于qteasy优秀的数据源自适应设计，实现四层存储智能路由

File Version: v1.0
Created Date: 2025-08-29
Author: Claude-Sonnet4 (L_STORAGE专用开发者)
Purpose: 实现qteasy启发的数据源自适应连接模式
Dependencies: Redis, ClickHouse, MySQL, MinIO
Status: Development
"""

import asyncio
import hashlib
import json
import logging
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union

import aiomysql
import redis.asyncio as aioredis
from clickhouse_driver import Client as ClickHouseClient
from minio import Minio
from minio.error import S3Error

from L_STORAGE.interfaces.storage_interface import IStorageService
from L_STORAGE.storage_router.models.routing_models import (
    StorageLayer,
    StorageRequest,
    StorageResponse,
)


class DataAccessPattern(Enum):
    """数据访问模式"""

    REALTIME = "realtime"  # 实时访问：<1ms，Redis
    FREQUENT = "frequent"  # 频繁访问：<100ms，ClickHouse
    REGULAR = "regular"  # 常规访问：<500ms，MySQL
    ARCHIVE = "archive"  # 归档访问：<2s，MinIO


class StorageHealthStatus(Enum):
    """存储健康状态"""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"


@dataclass
class StorageMetrics:
    """存储指标数据"""

    layer: str
    response_time: float
    error_rate: float
    connection_count: int
    throughput: float
    last_check: datetime


class AdaptiveStorageService:
    """数据源自适应连接服务

    基于qteasy的DataSource设计理念，实现：
    1. 智能存储层路由
    2. 自动故障转移
    3. 性能监控和优化
    4. 连接池管理
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 存储连接池
        self._redis_pool: Optional[aioredis.Redis] = None
        self._mysql_pool: Optional[aiomysql.Pool] = None
        self._clickhouse_client: Optional[ClickHouseClient] = None
        self._minio_client: Optional[Minio] = None

        # 健康状态监控
        self._health_status: Dict[str, StorageHealthStatus] = {
            "redis": StorageHealthStatus.HEALTHY,
            "mysql": StorageHealthStatus.HEALTHY,
            "clickhouse": StorageHealthStatus.HEALTHY,
            "minio": StorageHealthStatus.HEALTHY,
        }

        # 性能指标
        self._metrics: Dict[str, StorageMetrics] = {}

        # 路由策略缓存
        self._routing_cache: Dict[str, str] = {}
        self._cache_ttl = 300  # 5分钟缓存

        # 故障转移配置
        self._failover_enabled = config.get("failover", {}).get("enabled", True)
        self._retry_attempts = config.get("failover", {}).get("retry_attempts", 3)

    async def initialize(self) -> bool:
        """初始化所有存储连接"""
        try:
            # 初始化Redis连接池
            await self._init_redis()

            # 初始化MySQL连接池
            await self._init_mysql()

            # 初始化ClickHouse客户端
            await self._init_clickhouse()

            # 初始化MinIO客户端
            await self._init_minio()

            # 启动健康监控
            asyncio.create_task(self._health_monitor_loop())

            # 启动指标收集
            asyncio.create_task(self._metrics_collection_loop())

            self.logger.info("AdaptiveStorageService initialized successfully")
            return True

        except Exception as e:
            self.logger.error(f"Failed to initialize AdaptiveStorageService: {e}")
            return False

    async def _init_redis(self):
        """初始化Redis连接池"""
        redis_config = self.config["storage"]["redis"]
        self._redis_pool = await aioredis.create_redis_pool(
            f"redis://{redis_config['host']}:{redis_config['port']}",
            password=redis_config.get("password"),
            db=redis_config.get("db", 0),
            encoding="utf-8",
            minsize=redis_config.get("pool_min_size", 10),
            maxsize=redis_config.get("pool_max_size", 20),
        )

    async def _init_mysql(self):
        """初始化MySQL连接池"""
        mysql_config = self.config["storage"]["mysql"]
        self._mysql_pool = await aiomysql.create_pool(
            host=mysql_config["host"],
            port=mysql_config["port"],
            user=mysql_config["user"],
            password=mysql_config["password"],
            db=mysql_config["database"],
            charset=mysql_config.get("charset", "utf8mb4"),
            minsize=mysql_config.get("pool_min_size", 5),
            maxsize=mysql_config.get("pool_max_size", 10),
        )

    async def _init_clickhouse(self):
        """初始化ClickHouse客户端"""
        ch_config = self.config["storage"]["clickhouse"]
        self._clickhouse_client = ClickHouseClient(
            host=ch_config["host"],
            port=ch_config.get("port", 8123),
            user=ch_config.get("user", "default"),
            password=ch_config.get("password", ""),
            database=ch_config.get("database", "default"),
        )

    async def _init_minio(self):
        """初始化MinIO客户端"""
        minio_config = self.config["storage"]["minio"]
        self._minio_client = Minio(
            f"{minio_config['host']}:{minio_config['port']}",
            access_key=minio_config["access_key"],
            secret_key=minio_config["secret_key"],
            secure=minio_config.get("secure", False),
        )

    async def route_request(self, request: StorageRequest) -> StorageResponse:
        """智能路由存储请求"""

        # 1. 生成路由缓存键
        cache_key = self._generate_cache_key(request)

        # 2. 检查缓存的路由决策
        if cache_key in self._routing_cache:
            target_layer = self._routing_cache[cache_key]
        else:
            # 3. 执行路由决策算法
            target_layer = await self._route_decision_algorithm(request)
            self._routing_cache[cache_key] = target_layer

        # 4. 检查目标层健康状态
        if self._health_status[target_layer] == StorageHealthStatus.UNAVAILABLE:
            if self._failover_enabled:
                target_layer = await self._select_fallback_layer(request, target_layer)
            else:
                return StorageResponse(
                    success=False,
                    error=f"Target storage layer {target_layer} is unavailable",
                    layer=target_layer,
                )

        # 5. 执行存储操作
        return await self._execute_storage_operation(request, target_layer)

    async def _route_decision_algorithm(self, request: StorageRequest) -> str:
        """路由决策算法 - 基于qteasy的智能路由设计"""

        # 数据访问模式分析
        access_pattern = self._analyze_access_pattern(request)

        # 数据大小分析
        data_size = self._estimate_data_size(request)

        # 数据类型分析
        data_type = request.data_type

        # 基于qteasy路由逻辑的决策树
        if access_pattern == DataAccessPattern.REALTIME:
            return "redis"  # HOT层：实时数据
        elif data_size > 100 * 1024 * 1024:  # >100MB
            return "minio"  # COLD层：大文件存储
        elif data_type in ["analytics", "metrics", "timeseries"]:
            return "clickhouse"  # WARM层：分析数据
        else:
            return "mysql"  # COOL层：结构化数据

    def _analyze_access_pattern(self, request: StorageRequest) -> DataAccessPattern:
        """分析数据访问模式"""

        # 基于请求频率判断
        if hasattr(request, "access_frequency"):
            if request.access_frequency == "realtime":
                return DataAccessPattern.REALTIME
            elif request.access_frequency == "frequent":
                return DataAccessPattern.FREQUENT

        # 基于数据生命周期判断
        if hasattr(request, "ttl") and request.ttl:
            if request.ttl < timedelta(hours=1):
                return DataAccessPattern.REALTIME
            elif request.ttl < timedelta(days=7):
                return DataAccessPattern.FREQUENT

        # 默认常规访问
        return DataAccessPattern.REGULAR

    def _estimate_data_size(self, request: StorageRequest) -> int:
        """估算数据大小"""
        if hasattr(request, "data_size") and request.data_size:
            return request.data_size

        # 基于数据内容估算
        if hasattr(request, "data") and request.data:
            return len(json.dumps(request.data).encode("utf-8"))

        return 1024  # 默认1KB

    async def _select_fallback_layer(
        self, request: StorageRequest, failed_layer: str
    ) -> str:
        """选择故障转移目标层"""

        # 故障转移优先级映射
        fallback_map = {
            "redis": ["mysql", "clickhouse"],  # Redis故障 -> MySQL/ClickHouse
            "mysql": ["clickhouse", "redis"],  # MySQL故障 -> ClickHouse/Redis
            "clickhouse": ["mysql", "redis"],  # ClickHouse故障 -> MySQL/Redis
            "minio": ["mysql"],  # MinIO故障 -> MySQL (数据压缩存储)
        }

        fallback_options = fallback_map.get(failed_layer, ["mysql"])

        for layer in fallback_options:
            if self._health_status[layer] == StorageHealthStatus.HEALTHY:
                self.logger.warning(f"Failover from {failed_layer} to {layer}")
                return layer

        # 如果所有备选都不可用，使用最优先的健康层
        for layer in ["redis", "mysql", "clickhouse", "minio"]:
            if self._health_status[layer] == StorageHealthStatus.HEALTHY:
                self.logger.error(f"Emergency fallback from {failed_layer} to {layer}")
                return layer

        raise Exception("All storage layers are unavailable")

    async def _execute_storage_operation(
        self, request: StorageRequest, layer: str
    ) -> StorageResponse:
        """执行存储操作"""

        start_time = datetime.now()

        try:
            if layer == "redis":
                result = await self._execute_redis_operation(request)
            elif layer == "mysql":
                result = await self._execute_mysql_operation(request)
            elif layer == "clickhouse":
                result = await self._execute_clickhouse_operation(request)
            elif layer == "minio":
                result = await self._execute_minio_operation(request)
            else:
                raise ValueError(f"Unknown storage layer: {layer}")

            # 记录性能指标
            response_time = (datetime.now() - start_time).total_seconds()
            await self._record_metrics(layer, response_time, success=True)

            return StorageResponse(
                success=True, data=result, layer=layer, response_time=response_time
            )

        except Exception as e:
            response_time = (datetime.now() - start_time).total_seconds()
            await self._record_metrics(layer, response_time, success=False)

            self.logger.error(f"Storage operation failed on {layer}: {e}")

            # 如果启用故障转移，尝试其他层
            if self._failover_enabled and self._retry_attempts > 0:
                fallback_layer = await self._select_fallback_layer(request, layer)
                if fallback_layer != layer:
                    return await self._execute_storage_operation(
                        request, fallback_layer
                    )

            return StorageResponse(
                success=False, error=str(e), layer=layer, response_time=response_time
            )

    async def _execute_redis_operation(self, request: StorageRequest) -> Any:
        """执行Redis操作"""
        if request.operation == "GET":
            return await self._redis_pool.get(request.key)
        elif request.operation == "SET":
            ttl = getattr(request, "ttl", None)
            if ttl:
                await self._redis_pool.setex(
                    request.key, int(ttl.total_seconds()), request.data
                )
            else:
                await self._redis_pool.set(request.key, request.data)
            return True
        elif request.operation == "DELETE":
            return await self._redis_pool.delete(request.key)
        else:
            raise ValueError(f"Unsupported Redis operation: {request.operation}")

    async def _execute_mysql_operation(self, request: StorageRequest) -> Any:
        """执行MySQL操作"""
        async with self._mysql_pool.acquire() as conn:
            async with conn.cursor() as cursor:
                if request.operation == "SELECT":
                    await cursor.execute(request.query, request.params or ())
                    return await cursor.fetchall()
                elif request.operation in ["INSERT", "UPDATE", "DELETE"]:
                    await cursor.execute(request.query, request.params or ())
                    await conn.commit()
                    return cursor.rowcount
                else:
                    raise ValueError(
                        f"Unsupported MySQL operation: {request.operation}"
                    )

    async def _execute_clickhouse_operation(self, request: StorageRequest) -> Any:
        """执行ClickHouse操作"""
        if request.operation == "SELECT":
            return self._clickhouse_client.execute(request.query, request.params or ())
        elif request.operation == "INSERT":
            return self._clickhouse_client.execute(request.query, request.data)
        else:
            raise ValueError(f"Unsupported ClickHouse operation: {request.operation}")

    async def _execute_minio_operation(self, request: StorageRequest) -> Any:
        """执行MinIO操作"""
        try:
            if request.operation == "GET":
                response = self._minio_client.get_object(request.bucket, request.key)
                return response.read()
            elif request.operation == "PUT":
                import io

                data_stream = io.BytesIO(
                    request.data.encode()
                    if isinstance(request.data, str)
                    else request.data
                )
                return self._minio_client.put_object(
                    request.bucket, request.key, data_stream, length=len(request.data)
                )
            elif request.operation == "DELETE":
                self._minio_client.remove_object(request.bucket, request.key)
                return True
        except S3Error as e:
            raise Exception(f"MinIO operation failed: {e}")

    def _generate_cache_key(self, request: StorageRequest) -> str:
        """生成路由缓存键"""
        key_data = {
            "data_type": request.data_type,
            "operation": request.operation,
            "size_category": (
                "large"
                if self._estimate_data_size(request) > 10 * 1024 * 1024
                else "small"
            ),
        }
        return hashlib.md5(json.dumps(key_data, sort_keys=True).encode()).hexdigest()

    async def _record_metrics(self, layer: str, response_time: float, success: bool):
        """记录性能指标"""
        now = datetime.now()

        if layer not in self._metrics:
            self._metrics[layer] = StorageMetrics(
                layer=layer,
                response_time=response_time,
                error_rate=0.0 if success else 1.0,
                connection_count=1,
                throughput=1.0,
                last_check=now,
            )
        else:
            metrics = self._metrics[layer]
            # 计算移动平均
            metrics.response_time = (metrics.response_time * 0.9) + (
                response_time * 0.1
            )
            metrics.error_rate = (metrics.error_rate * 0.9) + (0.0 if success else 0.1)
            metrics.throughput += 1
            metrics.last_check = now

    async def _health_monitor_loop(self):
        """健康监控循环"""
        while True:
            try:
                await self._check_all_storage_health()
                await asyncio.sleep(30)  # 每30秒检查一次
            except Exception as e:
                self.logger.error(f"Health monitor error: {e}")
                await asyncio.sleep(60)

    async def _check_all_storage_health(self):
        """检查所有存储层健康状态"""

        # 检查Redis
        try:
            await self._redis_pool.ping()
            self._health_status["redis"] = StorageHealthStatus.HEALTHY
        except Exception:
            self._health_status["redis"] = StorageHealthStatus.UNAVAILABLE

        # 检查MySQL
        try:
            async with self._mysql_pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    await cursor.execute("SELECT 1")
            self._health_status["mysql"] = StorageHealthStatus.HEALTHY
        except Exception:
            self._health_status["mysql"] = StorageHealthStatus.UNAVAILABLE

        # 检查ClickHouse
        try:
            self._clickhouse_client.execute("SELECT 1")
            self._health_status["clickhouse"] = StorageHealthStatus.HEALTHY
        except Exception:
            self._health_status["clickhouse"] = StorageHealthStatus.UNAVAILABLE

        # 检查MinIO
        try:
            self._minio_client.list_buckets()
            self._health_status["minio"] = StorageHealthStatus.HEALTHY
        except Exception:
            self._health_status["minio"] = StorageHealthStatus.UNAVAILABLE

    async def _metrics_collection_loop(self):
        """指标收集循环"""
        while True:
            try:
                await self._collect_system_metrics()
                await asyncio.sleep(60)  # 每分钟收集一次
            except Exception as e:
                self.logger.error(f"Metrics collection error: {e}")
                await asyncio.sleep(60)

    async def _collect_system_metrics(self):
        """收集系统指标"""
        # 实现系统级指标收集
        # 如连接池状态、内存使用、网络延迟等
        pass

    async def get_health_status(self) -> Dict[str, str]:
        """获取健康状态"""
        return {layer: status.value for layer, status in self._health_status.items()}

    async def get_metrics(self) -> Dict[str, Dict[str, Any]]:
        """获取性能指标"""
        return {layer: asdict(metrics) for layer, metrics in self._metrics.items()}

    async def cleanup(self):
        """清理资源"""
        if self._redis_pool:
            self._redis_pool.close()
            await self._redis_pool.wait_closed()

        if self._mysql_pool:
            self._mysql_pool.close()
            await self._mysql_pool.wait_closed()
