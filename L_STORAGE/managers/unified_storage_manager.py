"""
统一存储管理器
=============

四层存储架构的统一管理器，实现智能数据路由和生命周期管理

四层存储架构:
- HOT层 (Redis): 实时缓存 <10ms响应
- WARM层 (ClickHouse): 分析数据 <100ms响应
- COOL层 (MySQL): 结构化数据 <500ms响应
- COLD层 (MinIO): 对象存储 <2s响应

核心功能:
- 智能存储路由
- 数据生命周期管理
- 跨层数据迁移
- 统一查询接口
- 性能监控

作者: 量化策略开发团队
版本: v1.0
创建时间: 2025-08-31
"""

import asyncio
import json
import logging
import os
import pickle
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union

import redis.asyncio as redis

try:
    import clickhouse_connect

    CLICKHOUSE_CONNECT_AVAILABLE = True
except ImportError:
    try:
        from clickhouse_driver import Client as ClickHouseClient

        CLICKHOUSE_CONNECT_AVAILABLE = False
    except ImportError:
        raise ImportError("需要安装 clickhouse-connect 或 clickhouse-driver")
import aiomysql
import numpy as np
import pandas as pd
from minio import Minio

from shared.models.data_models import DataResponse


# 定义缺失的异常类
class StorageError(Exception):
    """存储异常"""

    pass


class DataNotFoundError(Exception):
    """数据未找到异常"""

    pass


class PerformanceMonitor:
    """性能监控器（简化版本）"""

    def __init__(self):
        pass


class StorageLayer(Enum):
    """存储层级"""

    HOT = "hot"  # Redis - 实时缓存
    WARM = "warm"  # ClickHouse - 分析数据
    COOL = "cool"  # MySQL - 结构化数据
    COLD = "cold"  # MinIO - 对象存储


class DataType(Enum):
    """数据类型"""

    MARKET_DATA = "market_data"  # 市场数据
    STRATEGY_RESULT = "strategy_result"  # 策略结果
    BACKTEST_RESULT = "backtest_result"  # 回测结果
    USER_DATA = "user_data"  # 用户数据
    SYSTEM_LOG = "system_log"  # 系统日志
    CONFIG_DATA = "config_data"  # 配置数据
    CACHE_DATA = "cache_data"  # 缓存数据


@dataclass
class StorageConfig:
    """存储配置 - 优先从环境变量读取"""

    def __init__(self):
        # Redis配置 (HOT层) - 从环境变量读取
        self.redis_host: str = os.getenv("REDIS_HOST", "localhost")
        self.redis_port: int = int(os.getenv("REDIS_PORT", "6379"))
        self.redis_password: Optional[str] = os.getenv("REDIS_PASSWORD") or None
        self.redis_db: int = int(os.getenv("REDIS_DB", "0"))

        # ClickHouse配置 (WARM层) - 从环境变量读取
        self.clickhouse_host: str = os.getenv("CLICKHOUSE_HOST", "127.0.0.1")
        self.clickhouse_port: int = int(
            os.getenv("CLICKHOUSE_PORT", "8123")
        )  # 默认HTTP端口
        self.clickhouse_user: str = os.getenv("CLICKHOUSE_USER", "default")
        self.clickhouse_password: str = os.getenv("CLICKHOUSE_PASSWORD", "860721")
        self.clickhouse_database: str = os.getenv("CLICKHOUSE_DATABASE", "default")

        # MySQL配置 (COOL层) - 从环境变量读取
        self.mysql_host: str = os.getenv("MYSQL_HOST", "localhost")
        self.mysql_port: int = int(os.getenv("MYSQL_PORT", "3306"))
        self.mysql_user: str = os.getenv("MYSQL_USER", "root")
        self.mysql_password: str = os.getenv("MYSQL_PASSWORD", "860721")
        self.mysql_database: str = os.getenv("MYSQL_DATABASE", "lianghua_mysql")

        # MinIO配置 (COLD层) - 从环境变量读取
        self.minio_host: str = os.getenv("MINIO_HOST", "localhost")
        self.minio_port: int = int(os.getenv("MINIO_PORT", "9000"))  # MinIO实际API端口
        self.minio_access_key: str = os.getenv("MINIO_ACCESS_KEY", "lianghua_minio")
        self.minio_secret_key: str = os.getenv("MINIO_SECRET_KEY", "liuyan860721")
        self.minio_bucket: str = os.getenv("MINIO_BUCKET", "lianghua-minio")

        # 日志配置加载结果
        self._log_config_source()

    def _log_config_source(self):
        """记录配置来源"""
        logger = logging.getLogger(__name__)
        logger.info("📊 存储配置加载完成:")
        logger.info(f"  Redis: {self.redis_host}:{self.redis_port}")
        logger.info(f"  ClickHouse: {self.clickhouse_host}:{self.clickhouse_port}")
        logger.info(
            f"  MySQL: {self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
        )
        logger.info(f"  MinIO: {self.minio_host}:{self.minio_port}")

        # 检查哪些配置来自环境变量
        env_configs = []
        if os.getenv("REDIS_HOST"):
            env_configs.append("REDIS")
        if os.getenv("CLICKHOUSE_HOST"):
            env_configs.append("CLICKHOUSE")
        if os.getenv("MYSQL_HOST"):
            env_configs.append("MYSQL")
        if os.getenv("MINIO_HOST"):
            env_configs.append("MINIO")

        if env_configs:
            logger.info(f"  🔧 从环境变量加载: {', '.join(env_configs)}")
        else:
            logger.info("  🔧 使用默认配置 (建议设置环境变量)")


@dataclass
class DataStorageRule:
    """数据存储规则"""

    data_type: DataType
    primary_layer: StorageLayer  # 主存储层
    backup_layers: List[StorageLayer]  # 备份存储层
    hot_duration: timedelta  # HOT层保留时间
    warm_duration: timedelta  # WARM层保留时间
    cool_duration: timedelta  # COOL层保留时间
    auto_archive: bool = True  # 自动归档


@dataclass
class StorageMetrics:
    """存储指标"""

    total_operations: int = 0
    successful_operations: int = 0
    failed_operations: int = 0
    hot_hits: int = 0
    warm_hits: int = 0
    cool_hits: int = 0
    cold_hits: int = 0
    average_response_time: float = 0.0
    storage_usage: Dict[StorageLayer, float] = None


class StorageLayerManager:
    """存储层管理器基类"""

    def __init__(self, layer: StorageLayer):
        self.layer = layer
        self.logger = logging.getLogger(f"{__name__}.{layer.value}")
        self.connected = False
        self._connection = None

    async def connect(self) -> bool:
        """连接存储"""
        raise NotImplementedError

    async def disconnect(self) -> None:
        """断开连接"""
        raise NotImplementedError

    async def store(self, key: str, data: Any, ttl: Optional[int] = None) -> bool:
        """存储数据"""
        raise NotImplementedError

    async def retrieve(self, key: str) -> Optional[Any]:
        """检索数据"""
        raise NotImplementedError

    async def delete(self, key: str) -> bool:
        """删除数据"""
        raise NotImplementedError

    async def exists(self, key: str) -> bool:
        """检查数据是否存在"""
        raise NotImplementedError


class RedisHotManager(StorageLayerManager):
    """Redis热存储管理器"""

    def __init__(self, config: StorageConfig):
        super().__init__(StorageLayer.HOT)
        self.config = config

    async def connect(self) -> bool:
        """连接Redis"""
        try:
            self._connection = redis.Redis(
                host=self.config.redis_host,
                port=self.config.redis_port,
                password=self.config.redis_password,
                db=self.config.redis_db,
                decode_responses=False,  # 保持二进制数据
            )

            # 测试连接
            await self._connection.ping()
            self.connected = True
            self.logger.info("Redis连接成功")
            return True

        except Exception as e:
            self.logger.error(f"Redis连接失败: {e}")
            self.connected = False
            return False

    async def disconnect(self) -> None:
        """断开Redis连接"""
        if self._connection:
            await self._connection.aclose()
            self.connected = False
            self.logger.info("Redis连接已断开")

    async def store(self, key: str, data: Any, ttl: Optional[int] = None) -> bool:
        """存储到Redis"""
        try:
            # 序列化数据
            if isinstance(data, (dict, list)):
                serialized_data = json.dumps(data, default=str).encode("utf-8")
            elif isinstance(data, pd.DataFrame):
                serialized_data = pickle.dumps(data)
            elif isinstance(data, str):
                serialized_data = data.encode("utf-8")
            else:
                serialized_data = pickle.dumps(data)

            # 存储数据
            if ttl:
                result = await self._connection.setex(key, ttl, serialized_data)
            else:
                result = await self._connection.set(key, serialized_data)

            return bool(result)

        except Exception as e:
            self.logger.error(f"Redis存储失败 {key}: {e}")
            return False

    async def retrieve(self, key: str) -> Optional[Any]:
        """从Redis检索"""
        try:
            data = await self._connection.get(key)
            if data is None:
                return None

            # 尝试反序列化
            try:
                return json.loads(data.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                try:
                    return pickle.loads(data)
                except Exception:
                    return data.decode("utf-8")

        except Exception as e:
            self.logger.error(f"Redis检索失败 {key}: {e}")
            return None

    async def delete(self, key: str) -> bool:
        """从Redis删除"""
        try:
            result = await self._connection.delete(key)
            return result > 0
        except Exception as e:
            self.logger.error(f"Redis删除失败 {key}: {e}")
            return False

    async def exists(self, key: str) -> bool:
        """检查Redis中是否存在"""
        try:
            result = await self._connection.exists(key)
            return result > 0
        except Exception as e:
            self.logger.error(f"Redis检查存在失败 {key}: {e}")
            return False


class ClickHouseWarmManager(StorageLayerManager):
    """ClickHouse温存储管理器"""

    def __init__(self, config: StorageConfig):
        super().__init__(StorageLayer.WARM)
        self.config = config

    async def connect(self) -> bool:
        """连接ClickHouse"""
        try:
            if CLICKHOUSE_CONNECT_AVAILABLE:
                # 优先使用clickhouse-connect (HTTP) - 兼容性更好
                self._connection = clickhouse_connect.get_client(
                    host=self.config.clickhouse_host,
                    port=self.config.clickhouse_port,  # 使用配置的端口
                    username=self.config.clickhouse_user,
                    password=self.config.clickhouse_password,
                    database=self.config.clickhouse_database,
                )
                self._driver_type = "http"
                self.logger.info("使用clickhouse-connect (HTTP) - 兼容性优先")
            else:
                # 回退到clickhouse-driver (原生TCP)
                self._connection = ClickHouseClient(
                    host=self.config.clickhouse_host,
                    port=9000,  # TCP端口固定为9000
                    user=self.config.clickhouse_user,
                    password=self.config.clickhouse_password,
                    database=self.config.clickhouse_database,
                )
                self._driver_type = "native_tcp"
                self.logger.info("使用clickhouse-driver (原生TCP) - 性能优先")

            # 测试连接
            if self._driver_type == "http":
                self._connection.command("SELECT 1")
            else:
                self._connection.execute("SELECT 1")

            self.connected = True
            self.logger.info("ClickHouse连接成功")
            return True

        except Exception as e:
            self.logger.error(f"ClickHouse连接失败: {e}")
            self.connected = False
            return False

    async def disconnect(self) -> None:
        """断开ClickHouse连接"""
        if self._connection:
            self._connection.close()
            self.connected = False
            self.logger.info("ClickHouse连接已断开")

    async def store(self, key: str, data: Any, ttl: Optional[int] = None) -> bool:
        """存储到ClickHouse"""
        try:
            # 确保表存在
            await self._ensure_table_exists(key)

            if isinstance(data, pd.DataFrame):
                # DataFrame数据
                return await self._store_dataframe(key, data, ttl)
            elif isinstance(data, dict):
                # 字典数据
                return await self._store_dict(key, data, ttl)
            else:
                # 其他数据类型，序列化存储
                return await self._store_serialized(key, data, ttl)

        except Exception as e:
            self.logger.error(f"ClickHouse存储失败 {key}: {e}")
            return False

    async def retrieve(self, key: str) -> Optional[Any]:
        """从ClickHouse检索"""
        try:
            # 检查表是否存在
            table_name = self._get_table_name(key)

            # 查询数据
            query = f"SELECT * FROM {table_name} ORDER BY timestamp DESC"

            if self._driver_type == "http":
                # clickhouse-connect (HTTP) - 优先使用
                result = self._connection.query_df(query)
            else:
                # clickhouse-driver (TCP) - 备用
                result_data = self._connection.execute(query)
                # 转换为DataFrame
                if result_data:
                    import pandas as pd

                    result = pd.DataFrame(result_data)
                else:
                    result = pd.DataFrame()

            if result.empty:
                return None

            return result

        except Exception as e:
            self.logger.error(f"ClickHouse检索失败 {key}: {e}")
            return None

    async def delete(self, key: str) -> bool:
        """从ClickHouse删除"""
        try:
            table_name = self._get_table_name(key)
            if self._driver_type == "http":
                # clickhouse-connect (HTTP)
                self._connection.command(f"DROP TABLE IF EXISTS {table_name}")
            else:
                # clickhouse-driver (TCP)
                self._connection.execute(f"DROP TABLE IF EXISTS {table_name}")
            return True
        except Exception as e:
            self.logger.error(f"ClickHouse删除失败 {key}: {e}")
            return False

    async def exists(self, key: str) -> bool:
        """检查ClickHouse中是否存在"""
        try:
            table_name = self._get_table_name(key)
            query = f"EXISTS TABLE {table_name}"
            if self._driver_type == "http":
                # clickhouse-connect (HTTP)
                result = self._connection.command(query)
            else:
                # clickhouse-driver (TCP)
                result = self._connection.execute(query)
            return bool(result)
        except Exception as e:
            self.logger.error(f"ClickHouse检查存在失败 {key}: {e}")
            return False

    def _get_table_name(self, key: str) -> str:
        """获取表名"""
        # 清理表名，确保符合ClickHouse命名规则
        clean_key = key.replace(":", "_").replace("-", "_").replace(".", "_")
        return f"data_{clean_key}"

    async def _ensure_table_exists(self, key: str):
        """确保表存在"""
        table_name = self._get_table_name(key)

        # 创建通用数据表
        create_sql = f"""
        CREATE TABLE IF NOT EXISTS {table_name} (
            timestamp DateTime64(3),
            key String,
            data String,
            data_type String,
            created_at DateTime DEFAULT now()
        ) ENGINE = MergeTree()
        ORDER BY timestamp
        """

        if self._driver_type == "http":
            # clickhouse-connect (HTTP)
            self._connection.command(create_sql)
        else:
            # clickhouse-driver (TCP)
            self._connection.execute(create_sql)

    async def _store_dataframe(
        self, key: str, df: pd.DataFrame, ttl: Optional[int]
    ) -> bool:
        """存储DataFrame"""
        table_name = self._get_table_name(key)

        # 添加元数据列
        df_copy = df.copy()
        df_copy["key"] = key
        df_copy["data_type"] = "dataframe"
        df_copy["created_at"] = datetime.now()

        # 确保有timestamp列
        if "timestamp" not in df_copy.columns:
            df_copy["timestamp"] = datetime.now()

        # 插入数据
        if self._driver_type == "http":
            # clickhouse-connect (HTTP) - 支持DataFrame直接插入
            self._connection.insert_df(table_name, df_copy)
        else:
            # clickhouse-driver (TCP) - 转换为记录列表
            records = df_copy.to_dict("records")
            self._connection.insert_dataframe(table_name, df_copy)
        return True

    async def _store_dict(self, key: str, data: dict, ttl: Optional[int]) -> bool:
        """存储字典数据"""
        table_name = self._get_table_name(key)

        # 准备插入数据
        insert_data = [
            {
                "timestamp": datetime.now(),
                "key": key,
                "data": json.dumps(data, default=str),
                "data_type": "dict",
                "created_at": datetime.now(),
            }
        ]

        if self._driver_type == "http":
            # clickhouse-connect (HTTP)
            self._connection.insert(table_name, insert_data)
        else:
            # clickhouse-driver (TCP)
            self._connection.execute(f"INSERT INTO {table_name} VALUES", insert_data)
        return True

    async def _store_serialized(self, key: str, data: Any, ttl: Optional[int]) -> bool:
        """存储序列化数据"""
        table_name = self._get_table_name(key)

        # 序列化数据
        serialized_data = pickle.dumps(data).hex()

        insert_data = [
            {
                "timestamp": datetime.now(),
                "key": key,
                "data": serialized_data,
                "data_type": "serialized",
                "created_at": datetime.now(),
            }
        ]

        if self._driver_type == "http":
            # clickhouse-connect (HTTP)
            self._connection.insert(table_name, insert_data)
        else:
            # clickhouse-driver (TCP)
            self._connection.execute(f"INSERT INTO {table_name} VALUES", insert_data)
        return True


class MySQLCoolManager(StorageLayerManager):
    """MySQL冷存储管理器"""

    def __init__(self, config: StorageConfig):
        super().__init__(StorageLayer.COOL)
        self.config = config
        self._pool = None

    async def connect(self) -> bool:
        """连接MySQL"""
        try:
            self._pool = await aiomysql.create_pool(
                host=self.config.mysql_host,
                port=self.config.mysql_port,
                user=self.config.mysql_user,
                password=self.config.mysql_password,
                db=self.config.mysql_database,
                charset="utf8mb4",
                autocommit=True,
                maxsize=10,
            )

            self.connected = True
            self.logger.info("MySQL连接池创建成功")
            return True

        except Exception as e:
            self.logger.error(f"MySQL连接失败: {e}")
            self.connected = False
            return False

    async def disconnect(self) -> None:
        """断开MySQL连接"""
        if self._pool:
            self._pool.close()
            await self._pool.wait_closed()
            self.connected = False
            self.logger.info("MySQL连接池已关闭")

    async def store(self, key: str, data: Any, ttl: Optional[int] = None) -> bool:
        """存储到MySQL"""
        try:
            async with self._pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    # 确保表存在
                    await self._ensure_table_exists(cursor)

                    # 序列化数据
                    if isinstance(data, (dict, list)):
                        serialized_data = json.dumps(data, default=str)
                        data_type = "json"
                    elif isinstance(data, pd.DataFrame):
                        serialized_data = data.to_json()
                        data_type = "dataframe"
                    else:
                        serialized_data = str(data)
                        data_type = "string"

                    # 计算过期时间
                    expires_at = None
                    if ttl:
                        expires_at = datetime.now() + timedelta(seconds=ttl)

                    # 插入或更新数据
                    sql = """
                    INSERT INTO storage_data (data_key, data_value, data_type, expires_at, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                    data_value = VALUES(data_value),
                    data_type = VALUES(data_type),
                    expires_at = VALUES(expires_at),
                    updated_at = VALUES(updated_at)
                    """

                    now = datetime.now()
                    await cursor.execute(
                        sql, (key, serialized_data, data_type, expires_at, now, now)
                    )

            return True

        except Exception as e:
            self.logger.error(f"MySQL存储失败 {key}: {e}")
            return False

    async def retrieve(self, key: str) -> Optional[Any]:
        """从MySQL检索"""
        try:
            async with self._pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    # 查询数据，同时清理过期数据
                    sql = """
                    SELECT data_value, data_type FROM storage_data 
                    WHERE data_key = %s AND (expires_at IS NULL OR expires_at > %s)
                    """

                    await cursor.execute(sql, (key, datetime.now()))
                    result = await cursor.fetchone()

                    if not result:
                        return None

                    data_value, data_type = result

                    # 反序列化数据
                    if data_type == "json":
                        return json.loads(data_value)
                    elif data_type == "dataframe":
                        return pd.read_json(data_value)
                    else:
                        return data_value

        except Exception as e:
            self.logger.error(f"MySQL检索失败 {key}: {e}")
            return None

    async def delete(self, key: str) -> bool:
        """从MySQL删除"""
        try:
            async with self._pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    sql = "DELETE FROM storage_data WHERE data_key = %s"
                    await cursor.execute(sql, (key,))
                    return cursor.rowcount > 0

        except Exception as e:
            self.logger.error(f"MySQL删除失败 {key}: {e}")
            return False

    async def exists(self, key: str) -> bool:
        """检查MySQL中是否存在"""
        try:
            async with self._pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    sql = """
                    SELECT 1 FROM storage_data 
                    WHERE data_key = %s AND (expires_at IS NULL OR expires_at > %s)
                    """
                    await cursor.execute(sql, (key, datetime.now()))
                    result = await cursor.fetchone()
                    return result is not None

        except Exception as e:
            self.logger.error(f"MySQL检查存在失败 {key}: {e}")
            return False

    async def _ensure_table_exists(self, cursor):
        """确保存储表存在"""
        create_sql = """
        CREATE TABLE IF NOT EXISTS storage_data (
            id INT AUTO_INCREMENT PRIMARY KEY,
            data_key VARCHAR(255) UNIQUE NOT NULL,
            data_value LONGTEXT NOT NULL,
            data_type VARCHAR(50) NOT NULL,
            expires_at DATETIME NULL,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            INDEX idx_data_key (data_key),
            INDEX idx_expires_at (expires_at)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """

        await cursor.execute(create_sql)


class MinIOColdManager(StorageLayerManager):
    """MinIO冷存储管理器"""

    def __init__(self, config: StorageConfig):
        super().__init__(StorageLayer.COLD)
        self.config = config

    async def connect(self) -> bool:
        """连接MinIO"""
        try:
            self._connection = Minio(
                f"{self.config.minio_host}:{self.config.minio_port}",
                access_key=self.config.minio_access_key,
                secret_key=self.config.minio_secret_key,
                secure=False,
            )

            # 确保存储桶存在
            if not self._connection.bucket_exists(self.config.minio_bucket):
                self._connection.make_bucket(self.config.minio_bucket)

            self.connected = True
            self.logger.info("MinIO连接成功")
            return True

        except Exception as e:
            self.logger.error(f"MinIO连接失败: {e}")
            self.connected = False
            return False

    async def disconnect(self) -> None:
        """断开MinIO连接"""
        # MinIO客户端不需要显式断开连接
        self.connected = False
        self.logger.info("MinIO连接已断开")

    async def store(self, key: str, data: Any, ttl: Optional[int] = None) -> bool:
        """存储到MinIO"""
        try:
            # 序列化数据
            if isinstance(data, pd.DataFrame):
                # DataFrame保存为parquet格式
                buffer = data.to_parquet()
                content_type = "application/octet-stream"
            elif isinstance(data, (dict, list)):
                buffer = json.dumps(data, default=str).encode("utf-8")
                content_type = "application/json"
            else:
                buffer = pickle.dumps(data)
                content_type = "application/octet-stream"

            # 上传数据
            from io import BytesIO

            data_stream = BytesIO(
                buffer if isinstance(buffer, bytes) else buffer.encode()
            )

            self._connection.put_object(
                self.config.minio_bucket,
                key,
                data_stream,
                length=data_stream.getbuffer().nbytes,
                content_type=content_type,
            )

            return True

        except Exception as e:
            self.logger.error(f"MinIO存储失败 {key}: {e}")
            return False

    async def retrieve(self, key: str) -> Optional[Any]:
        """从MinIO检索"""
        try:
            # 下载数据
            response = self._connection.get_object(self.config.minio_bucket, key)
            data = response.read()
            response.close()
            response.release_conn()

            # 尝试反序列化
            try:
                # 尝试JSON格式
                return json.loads(data.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                try:
                    # 尝试pickle格式
                    return pickle.loads(data)
                except Exception:
                    # 尝试parquet格式 (DataFrame)
                    try:
                        from io import BytesIO

                        return pd.read_parquet(BytesIO(data))
                    except Exception:
                        return data

        except Exception as e:
            if "NoSuchKey" not in str(e):
                self.logger.error(f"MinIO检索失败 {key}: {e}")
            return None

    async def delete(self, key: str) -> bool:
        """从MinIO删除"""
        try:
            self._connection.remove_object(self.config.minio_bucket, key)
            return True
        except Exception as e:
            self.logger.error(f"MinIO删除失败 {key}: {e}")
            return False

    async def exists(self, key: str) -> bool:
        """检查MinIO中是否存在"""
        try:
            self._connection.stat_object(self.config.minio_bucket, key)
            return True
        except Exception as e:
            return False


class UnifiedStorageManager:
    """统一存储管理器"""

    def __init__(self, config: StorageConfig = None):
        """初始化统一存储管理器"""
        self.config = config or StorageConfig()
        self.logger = logging.getLogger(__name__)

        # 存储层管理器
        self.managers = {
            StorageLayer.HOT: RedisHotManager(self.config),
            StorageLayer.WARM: ClickHouseWarmManager(self.config),
            StorageLayer.COOL: MySQLCoolManager(self.config),
            StorageLayer.COLD: MinIOColdManager(self.config),
        }

        # 数据存储规则
        self.storage_rules = self._initialize_storage_rules()

        # 性能监控
        self.performance_monitor = PerformanceMonitor()
        self.metrics = StorageMetrics(storage_usage={})

        # 运行状态
        self.connected = False

    def _initialize_storage_rules(self) -> Dict[DataType, DataStorageRule]:
        """初始化存储规则"""
        return {
            DataType.MARKET_DATA: DataStorageRule(
                data_type=DataType.MARKET_DATA,
                primary_layer=StorageLayer.WARM,
                backup_layers=[StorageLayer.HOT, StorageLayer.COLD],
                hot_duration=timedelta(hours=1),
                warm_duration=timedelta(days=30),
                cool_duration=timedelta(days=365),
                auto_archive=True,
            ),
            DataType.STRATEGY_RESULT: DataStorageRule(
                data_type=DataType.STRATEGY_RESULT,
                primary_layer=StorageLayer.COOL,
                backup_layers=[StorageLayer.HOT, StorageLayer.COLD],
                hot_duration=timedelta(minutes=30),
                warm_duration=timedelta(days=7),
                cool_duration=timedelta(days=90),
                auto_archive=True,
            ),
            DataType.BACKTEST_RESULT: DataStorageRule(
                data_type=DataType.BACKTEST_RESULT,
                primary_layer=StorageLayer.COLD,
                backup_layers=[StorageLayer.COOL],
                hot_duration=timedelta(minutes=10),
                warm_duration=timedelta(days=1),
                cool_duration=timedelta(days=30),
                auto_archive=True,
            ),
            DataType.CACHE_DATA: DataStorageRule(
                data_type=DataType.CACHE_DATA,
                primary_layer=StorageLayer.HOT,
                backup_layers=[],
                hot_duration=timedelta(hours=1),
                warm_duration=timedelta(hours=0),
                cool_duration=timedelta(hours=0),
                auto_archive=False,
            ),
            DataType.USER_DATA: DataStorageRule(
                data_type=DataType.USER_DATA,
                primary_layer=StorageLayer.COOL,
                backup_layers=[StorageLayer.COLD],
                hot_duration=timedelta(hours=2),
                warm_duration=timedelta(days=30),
                cool_duration=timedelta(days=1095),  # 3年
                auto_archive=True,
            ),
        }

    async def connect_all(self) -> bool:
        """连接所有存储层"""
        try:
            connection_results = []

            for layer, manager in self.managers.items():
                try:
                    result = await manager.connect()
                    connection_results.append((layer, result))
                    if result:
                        self.logger.info(f"{layer.value}层连接成功")
                    else:
                        self.logger.warning(f"{layer.value}层连接失败")
                except Exception as e:
                    self.logger.error(f"{layer.value}层连接异常: {e}")
                    connection_results.append((layer, False))

            # 至少需要一个存储层连接成功
            successful_connections = sum(
                1 for _, success in connection_results if success
            )
            self.connected = successful_connections > 0

            if self.connected:
                self.logger.info(
                    f"统一存储管理器启动成功 - {successful_connections}/4层连接成功"
                )
            else:
                self.logger.error("统一存储管理器启动失败 - 所有存储层连接失败")

            return self.connected

        except Exception as e:
            self.logger.error(f"存储管理器连接异常: {e}")
            return False

    async def disconnect_all(self) -> None:
        """断开所有存储层连接"""
        for layer, manager in self.managers.items():
            try:
                await manager.disconnect()
                self.logger.info(f"{layer.value}层连接已断开")
            except Exception as e:
                self.logger.error(f"{layer.value}层断开异常: {e}")

        self.connected = False
        self.logger.info("统一存储管理器已关闭")

    async def store(
        self,
        key: str,
        data: Any,
        data_type: DataType = DataType.CACHE_DATA,
        ttl: Optional[int] = None,
    ) -> DataResponse[bool]:
        """智能存储数据"""
        try:
            start_time = time.time()

            # 获取存储规则
            rule = self.storage_rules.get(data_type)
            if not rule:
                return DataResponse.error(f"未定义的数据类型: {data_type}")

            # 确定存储层
            target_layers = [rule.primary_layer] + rule.backup_layers
            stored_count = 0

            # 按优先级存储
            for layer in target_layers:
                manager = self.managers.get(layer)
                if manager and manager.connected:
                    try:
                        success = await manager.store(key, data, ttl)
                        if success:
                            stored_count += 1
                            self.logger.debug(f"数据已存储到{layer.value}层: {key}")
                        else:
                            self.logger.warning(f"{layer.value}层存储失败: {key}")
                    except Exception as e:
                        self.logger.error(f"{layer.value}层存储异常 {key}: {e}")

            # 更新指标
            execution_time = (time.time() - start_time) * 1000
            self.metrics.total_operations += 1

            if stored_count > 0:
                self.metrics.successful_operations += 1
                self._update_response_time(execution_time)
                return DataResponse.success(True, f"数据已存储到{stored_count}个存储层")
            else:
                self.metrics.failed_operations += 1
                return DataResponse.error("所有存储层存储失败")

        except Exception as e:
            self.metrics.failed_operations += 1
            self.logger.error(f"存储操作异常 {key}: {e}")
            return DataResponse.error(f"存储异常: {e}")

    async def retrieve(
        self,
        key: str,
        data_type: DataType = DataType.CACHE_DATA,
        preferred_layer: Optional[StorageLayer] = None,
    ) -> DataResponse[Any]:
        """智能检索数据"""
        try:
            start_time = time.time()

            # 获取存储规则
            rule = self.storage_rules.get(data_type)
            if not rule:
                return DataResponse.error(f"未定义的数据类型: {data_type}")

            # 确定搜索顺序 (HOT -> WARM -> COOL -> COLD)
            search_order = [
                StorageLayer.HOT,
                StorageLayer.WARM,
                StorageLayer.COOL,
                StorageLayer.COLD,
            ]

            # 如果指定了首选层，优先搜索
            if preferred_layer and preferred_layer in search_order:
                search_order.remove(preferred_layer)
                search_order.insert(0, preferred_layer)

            # 逐层搜索数据
            for layer in search_order:
                manager = self.managers.get(layer)
                if manager and manager.connected:
                    try:
                        data = await manager.retrieve(key)
                        if data is not None:
                            # 更新命中统计
                            self._update_layer_hits(layer)

                            # 更新指标
                            execution_time = (time.time() - start_time) * 1000
                            self.metrics.total_operations += 1
                            self.metrics.successful_operations += 1
                            self._update_response_time(execution_time)

                            self.logger.debug(f"数据从{layer.value}层检索成功: {key}")
                            return DataResponse.success(data, f"从{layer.value}层检索")

                    except Exception as e:
                        self.logger.warning(f"{layer.value}层检索异常 {key}: {e}")

            # 所有层都未找到数据
            self.metrics.total_operations += 1
            self.metrics.failed_operations += 1

            return DataResponse.error("数据未找到", error_code="DATA_NOT_FOUND")

        except Exception as e:
            self.metrics.failed_operations += 1
            self.logger.error(f"检索操作异常 {key}: {e}")
            return DataResponse.error(f"检索异常: {e}")

    async def delete(self, key: str, all_layers: bool = True) -> DataResponse[bool]:
        """删除数据"""
        try:
            deleted_count = 0

            if all_layers:
                # 从所有层删除
                for layer, manager in self.managers.items():
                    if manager and manager.connected:
                        try:
                            success = await manager.delete(key)
                            if success:
                                deleted_count += 1
                                self.logger.debug(
                                    f"数据从{layer.value}层删除成功: {key}"
                                )
                        except Exception as e:
                            self.logger.warning(f"{layer.value}层删除异常 {key}: {e}")

            self.metrics.total_operations += 1

            if deleted_count > 0:
                self.metrics.successful_operations += 1
                return DataResponse.success(True, f"数据从{deleted_count}个存储层删除")
            else:
                self.metrics.failed_operations += 1
                return DataResponse.error("删除失败")

        except Exception as e:
            self.metrics.failed_operations += 1
            self.logger.error(f"删除操作异常 {key}: {e}")
            return DataResponse.error(f"删除异常: {e}")

    async def exists(self, key: str) -> DataResponse[bool]:
        """检查数据是否存在"""
        try:
            # 从HOT层开始检查
            for layer in [
                StorageLayer.HOT,
                StorageLayer.WARM,
                StorageLayer.COOL,
                StorageLayer.COLD,
            ]:
                manager = self.managers.get(layer)
                if manager and manager.connected:
                    try:
                        if await manager.exists(key):
                            return DataResponse.success(
                                True, f"数据存在于{layer.value}层"
                            )
                    except Exception as e:
                        self.logger.warning(f"{layer.value}层存在性检查异常 {key}: {e}")

            return DataResponse.success(False, "数据不存在")

        except Exception as e:
            self.logger.error(f"存在性检查异常 {key}: {e}")
            return DataResponse.error(f"检查异常: {e}")

    def _update_layer_hits(self, layer: StorageLayer):
        """更新层命中统计"""
        if layer == StorageLayer.HOT:
            self.metrics.hot_hits += 1
        elif layer == StorageLayer.WARM:
            self.metrics.warm_hits += 1
        elif layer == StorageLayer.COOL:
            self.metrics.cool_hits += 1
        elif layer == StorageLayer.COLD:
            self.metrics.cold_hits += 1

    def _update_response_time(self, response_time_ms: float):
        """更新响应时间"""
        if self.metrics.average_response_time == 0:
            self.metrics.average_response_time = response_time_ms
        else:
            alpha = 0.1
            self.metrics.average_response_time = (
                alpha * response_time_ms
                + (1 - alpha) * self.metrics.average_response_time
            )

    def get_storage_stats(self) -> Dict[str, Any]:
        """获取存储统计"""
        stats = {
            "total_operations": self.metrics.total_operations,
            "successful_operations": self.metrics.successful_operations,
            "failed_operations": self.metrics.failed_operations,
            "success_rate": (
                self.metrics.successful_operations / self.metrics.total_operations
                if self.metrics.total_operations > 0
                else 0
            ),
            "average_response_time_ms": self.metrics.average_response_time,
            "layer_hits": {
                "hot": self.metrics.hot_hits,
                "warm": self.metrics.warm_hits,
                "cool": self.metrics.cool_hits,
                "cold": self.metrics.cold_hits,
            },
            "total_hits": (
                self.metrics.hot_hits
                + self.metrics.warm_hits
                + self.metrics.cool_hits
                + self.metrics.cold_hits
            ),
            "layer_connectivity": {
                layer.value: manager.connected
                for layer, manager in self.managers.items()
            },
        }

        # 计算命中率分布
        total_hits = stats["total_hits"]
        if total_hits > 0:
            stats["hit_rate_distribution"] = {
                "hot": self.metrics.hot_hits / total_hits,
                "warm": self.metrics.warm_hits / total_hits,
                "cool": self.metrics.cool_hits / total_hits,
                "cold": self.metrics.cold_hits / total_hits,
            }
        else:
            stats["hit_rate_distribution"] = {"hot": 0, "warm": 0, "cool": 0, "cold": 0}

        return stats

    @asynccontextmanager
    async def storage_context(self):
        """存储上下文管理器"""
        await self.connect_all()
        try:
            yield self
        finally:
            await self.disconnect_all()


# 全局统一存储管理器实例
_global_storage_manager: Optional[UnifiedStorageManager] = None


def get_storage_manager() -> UnifiedStorageManager:
    """获取全局存储管理器实例"""
    global _global_storage_manager
    if _global_storage_manager is None:
        _global_storage_manager = UnifiedStorageManager()
    return _global_storage_manager


async def initialize_storage_manager(
    config: StorageConfig = None,
) -> UnifiedStorageManager:
    """初始化存储管理器"""
    global _global_storage_manager
    if _global_storage_manager is not None:
        await _global_storage_manager.disconnect_all()

    _global_storage_manager = UnifiedStorageManager(config)
    connected = await _global_storage_manager.connect_all()

    if not connected:
        raise StorageError("存储管理器初始化失败")

    return _global_storage_manager


async def shutdown_storage_manager() -> None:
    """关闭存储管理器"""
    global _global_storage_manager
    if _global_storage_manager is not None:
        await _global_storage_manager.disconnect_all()
        _global_storage_manager = None
