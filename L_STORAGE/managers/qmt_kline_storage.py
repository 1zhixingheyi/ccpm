"""
File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: 多专家决策系统 - 存储层专家
Purpose: QMT实时K线数据专用存储管理器
Dependencies: 四层存储架构、storage_interface、redis、clickhouse
Status: Implementation

Description:
    QMT实时K线数据的智能存储管理，基于数据访问模式和时效性要求，
    实现HOT/WARM层智能路由，优化高频K线数据的存储和查询性能。

Change History:
- v1.0 (2025-08-31): 初始版本，QMT实时K线专用存储管理器
"""

import asyncio
import hashlib
import json
import logging
import time
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union

from L_STORAGE.exceptions.storage_exceptions import StorageConnectionError, StorageError
from L_STORAGE.managers.base.storage_base import BaseStorageManager
from L_STORAGE.managers.interfaces.storage_interface import IStorageManager

# Redis客户端
try:
    import redis.asyncio as redis

    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    redis = None

# ClickHouse客户端
try:
    from clickhouse_driver import Client as ClickHouseClient

    CLICKHOUSE_AVAILABLE = True
except ImportError:
    CLICKHOUSE_AVAILABLE = False
    ClickHouseClient = None

logger = logging.getLogger(__name__)


class QMTKlineStorageManager(BaseStorageManager, IStorageManager):
    """QMT实时K线数据专用存储管理器

    基于四层存储架构，针对QMT实时K线数据特点优化：

    HOT层 (Redis) - 实时K线缓存:
    - 1分钟K线: 最近4小时数据 (240条)
    - 5分钟K线: 最近12小时数据 (144条)
    - TTL: 1分钟=5分钟, 5分钟=15分钟

    WARM层 (ClickHouse) - 高频分析数据:
    - 1分钟K线: 最近30天数据
    - 5分钟K线: 最近90天数据
    - 压缩存储，快速聚合查询

    存储策略优势:
    - 实时查询: HOT层<10ms响应
    - 分析查询: WARM层<100ms响应
    - 自动数据迁移: HOT→WARM智能转移
    - 空间优化: 过期数据自动清理
    """

    def __init__(self, config: Dict[str, Any]):
        """初始化QMT K线存储管理器

        Args:
            config: 存储配置，包含Redis和ClickHouse连接信息
        """
        super().__init__(config)

        # Redis配置 (HOT层)
        self.redis_config = config.get(
            "redis_config", {"host": "localhost", "port": 6379, "password": "", "db": 0}
        )

        # ClickHouse配置 (WARM层)
        self.clickhouse_config = config.get(
            "clickhouse_config",
            {
                "host": "localhost",
                "port": 9000,
                "user": "default",
                "password": "860721",
                "database": "default",
            },
        )

        # 连接实例
        self.redis_client: Optional[redis.Redis] = None
        self.clickhouse_client: Optional[ClickHouseClient] = None

        # 存储策略配置
        self.storage_strategies = {
            "1min": {
                "hot_ttl": 300,  # 5分钟HOT层TTL
                "hot_max_records": 240,  # HOT层最大240条(4小时)
                "warm_retention_days": 30,  # WARM层保留30天
                "compression_ratio": 0.7,  # ClickHouse压缩比
            },
            "5min": {
                "hot_ttl": 900,  # 15分钟HOT层TTL
                "hot_max_records": 144,  # HOT层最大144条(12小时)
                "warm_retention_days": 90,  # WARM层保留90天
                "compression_ratio": 0.6,
            },
            "15min": {
                "hot_ttl": 1800,  # 30分钟HOT层TTL
                "hot_max_records": 96,  # HOT层最大96条(24小时)
                "warm_retention_days": 180,  # WARM层保留180天
                "compression_ratio": 0.5,
            },
            "30min": {
                "hot_ttl": 3600,  # 1小时HOT层TTL
                "hot_max_records": 48,  # HOT层最大48条(24小时)
                "warm_retention_days": 365,  # WARM层保留1年
                "compression_ratio": 0.4,
            },
            "1h": {
                "hot_ttl": 7200,  # 2小时HOT层TTL
                "hot_max_records": 24,  # HOT层最大24条(24小时)
                "warm_retention_days": 730,  # WARM层保留2年
                "compression_ratio": 0.3,
            },
        }

        # 性能统计
        self.storage_stats = {
            "hot_hits": 0,
            "warm_hits": 0,
            "hot_writes": 0,
            "warm_writes": 0,
            "migration_count": 0,
            "compression_ratio": 0.0,
        }

        self.logger = logging.getLogger(f"{__name__}.QMTKlineStorageManager")

    # ============ 生命周期管理 ============

    async def initialize(self) -> None:
        """初始化存储管理器"""
        try:
            # 初始化Redis连接
            await self._initialize_redis()

            # 初始化ClickHouse连接
            await self._initialize_clickhouse()

            # 创建ClickHouse表结构
            await self._ensure_clickhouse_tables()

            # 启动数据迁移任务
            asyncio.create_task(self._start_migration_task())

            self.logger.info("QMT K线存储管理器初始化完成")

        except Exception as e:
            self.logger.error(f"QMT K线存储管理器初始化失败: {e}")
            raise StorageError(f"存储管理器初始化失败: {e}") from e

    async def _initialize_redis(self) -> None:
        """初始化Redis连接"""
        if not REDIS_AVAILABLE:
            raise StorageError("Redis库未安装")

        try:
            self.redis_client = redis.Redis(
                host=self.redis_config["host"],
                port=self.redis_config["port"],
                password=self.redis_config["password"] or None,
                db=self.redis_config["db"],
                decode_responses=True,
            )

            # 测试连接
            await self.redis_client.ping()
            self.logger.info("Redis连接建立成功")

        except Exception as e:
            raise StorageConnectionError(f"Redis连接失败: {e}") from e

    async def _initialize_clickhouse(self) -> None:
        """初始化ClickHouse连接"""
        if not CLICKHOUSE_AVAILABLE:
            self.logger.warning("ClickHouse库未安装，WARM层存储不可用")
            return

        try:
            self.clickhouse_client = ClickHouseClient(
                host=self.clickhouse_config["host"],
                port=self.clickhouse_config["port"],
                user=self.clickhouse_config["user"],
                password=self.clickhouse_config["password"],
                database=self.clickhouse_config["database"],
            )

            # 测试连接
            self.clickhouse_client.execute("SELECT 1")
            self.logger.info("ClickHouse连接建立成功")

        except Exception as e:
            self.logger.warning(f"ClickHouse连接失败，将禁用WARM层存储: {e}")
            self.clickhouse_client = None

    async def _ensure_clickhouse_tables(self) -> None:
        """确保ClickHouse表结构存在"""
        if not self.clickhouse_client:
            return

        try:
            # 创建QMT K线数据表
            create_table_sql = """
            CREATE TABLE IF NOT EXISTS qmt_kline_data (
                symbol String,
                period String,
                timestamp DateTime64(3),
                trade_date Date,
                open Decimal(10, 4),
                high Decimal(10, 4),
                low Decimal(10, 4),
                close Decimal(10, 4),
                volume UInt64,
                amount Decimal(20, 2),
                data_source String DEFAULT 'QMT',
                created_at DateTime64(3) DEFAULT now64(3),
                INDEX idx_symbol_period (symbol, period) TYPE bloom_filter(0.01) GRANULARITY 1
            ) ENGINE = MergeTree()
            PARTITION BY (toYYYYMM(trade_date), period)
            ORDER BY (symbol, period, timestamp)
            TTL trade_date + INTERVAL 2 YEAR
            SETTINGS index_granularity = 8192
            """

            self.clickhouse_client.execute(create_table_sql)
            self.logger.info("ClickHouse表结构检查完成")

        except Exception as e:
            self.logger.error(f"ClickHouse表创建失败: {e}")

    # ============ K线数据存储接口 ============

    async def store_realtime_kline(
        self, kline_data: Dict[str, Any], period: str
    ) -> bool:
        """存储实时K线数据到HOT层

        Args:
            kline_data: K线数据字典
            period: K线周期

        Returns:
            bool: 存储成功状态
        """
        try:
            if not self.redis_client:
                return False

            symbol = kline_data["symbol"]
            timestamp = kline_data["timestamp"]

            # 构建Redis键
            redis_key = self._build_redis_key(symbol, period, timestamp)

            # 序列化数据
            serialized_data = json.dumps(kline_data, ensure_ascii=False)

            # 获取存储策略
            strategy = self.storage_strategies.get(
                period, self.storage_strategies["1min"]
            )

            # 存储到Redis
            await self.redis_client.setex(
                redis_key, strategy["hot_ttl"], serialized_data
            )

            # 维护有序集合 (用于范围查询)
            zset_key = f"qmt_kline_index:{symbol}:{period}"
            timestamp_score = datetime.fromisoformat(timestamp).timestamp()

            await self.redis_client.zadd(zset_key, {redis_key: timestamp_score})
            await self.redis_client.expire(zset_key, strategy["hot_ttl"])

            # 限制HOT层数据数量
            await self._trim_hot_storage(symbol, period, strategy["hot_max_records"])

            # 更新统计
            self.storage_stats["hot_writes"] += 1

            self.logger.debug(f"K线数据存储到HOT层: {symbol} {period} @ {timestamp}")

            return True

        except Exception as e:
            self.logger.error(f"HOT层K线存储失败: {e}")
            return False

    async def batch_store_realtime_kline(
        self, kline_batch: List[Dict[str, Any]], period: str
    ) -> int:
        """批量存储实时K线数据

        Args:
            kline_batch: K线数据批次
            period: K线周期

        Returns:
            int: 成功存储的数量
        """
        try:
            if not self.redis_client:
                return 0

            strategy = self.storage_strategies.get(
                period, self.storage_strategies["1min"]
            )
            success_count = 0

            # 使用Redis pipeline批量操作
            pipe = self.redis_client.pipeline()

            for kline_data in kline_batch:
                try:
                    symbol = kline_data["symbol"]
                    timestamp = kline_data["timestamp"]

                    redis_key = self._build_redis_key(symbol, period, timestamp)
                    serialized_data = json.dumps(kline_data, ensure_ascii=False)

                    # 添加到pipeline
                    pipe.setex(redis_key, strategy["hot_ttl"], serialized_data)

                    # 索引管理
                    zset_key = f"qmt_kline_index:{symbol}:{period}"
                    timestamp_score = datetime.fromisoformat(timestamp).timestamp()
                    pipe.zadd(zset_key, {redis_key: timestamp_score})
                    pipe.expire(zset_key, strategy["hot_ttl"])

                    success_count += 1

                except Exception as e:
                    self.logger.warning(f"批量存储跳过无效数据: {e}")
                    continue

            # 执行批量操作
            await pipe.execute()

            # 更新统计
            self.storage_stats["hot_writes"] += success_count

            self.logger.info(
                f"批量存储K线数据到HOT层: {success_count}/{len(kline_batch)} 成功"
            )

            return success_count

        except Exception as e:
            self.logger.error(f"批量HOT层K线存储失败: {e}")
            return 0

    async def get_realtime_kline(
        self,
        symbol: str,
        period: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        count: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """从存储层获取实时K线数据

        Args:
            symbol: 股票代码
            period: K线周期
            start_time: 开始时间
            end_time: 结束时间
            count: 数据条数

        Returns:
            List[Dict[str, Any]]: K线数据列表
        """
        try:
            # 优先从HOT层获取
            hot_data = await self._get_from_hot_storage(
                symbol, period, start_time, end_time, count
            )

            if hot_data:
                self.storage_stats["hot_hits"] += 1
                self.logger.debug(
                    f"从HOT层获取K线数据: {symbol} {period}, {len(hot_data)}条"
                )
                return hot_data

            # HOT层无数据，从WARM层获取
            warm_data = await self._get_from_warm_storage(
                symbol, period, start_time, end_time, count
            )

            if warm_data:
                self.storage_stats["warm_hits"] += 1
                self.logger.debug(
                    f"从WARM层获取K线数据: {symbol} {period}, {len(warm_data)}条"
                )
                return warm_data

            return []

        except Exception as e:
            self.logger.error(f"K线数据查询失败: {e}")
            return []

    async def _get_from_hot_storage(
        self,
        symbol: str,
        period: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        count: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """从HOT层(Redis)获取K线数据"""
        if not self.redis_client:
            return []

        try:
            zset_key = f"qmt_kline_index:{symbol}:{period}"

            # 构建时间范围查询
            if start_time and end_time:
                min_score = start_time.timestamp()
                max_score = end_time.timestamp()

                # 获取时间范围内的键
                redis_keys = await self.redis_client.zrangebyscore(
                    zset_key, min_score, max_score, withscores=False
                )
            else:
                # 获取最新的count条数据
                limit_count = count or 100
                redis_keys = await self.redis_client.zrevrange(
                    zset_key, 0, limit_count - 1, withscores=False
                )

            if not redis_keys:
                return []

            # 批量获取K线数据
            kline_data = []
            for redis_key in redis_keys:
                data_json = await self.redis_client.get(redis_key)
                if data_json:
                    kline_data.append(json.loads(data_json))

            # 按时间排序
            kline_data.sort(key=lambda x: x["timestamp"])

            return kline_data

        except Exception as e:
            self.logger.error(f"HOT层查询失败: {e}")
            return []

    async def _get_from_warm_storage(
        self,
        symbol: str,
        period: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        count: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """从WARM层(ClickHouse)获取K线数据"""
        if not self.clickhouse_client:
            return []

        try:
            # 构建查询SQL
            conditions = [f"symbol = '{symbol}'", f"period = '{period}'"]

            if start_time:
                conditions.append(f"timestamp >= '{start_time.isoformat()}'")
            if end_time:
                conditions.append(f"timestamp <= '{end_time.isoformat()}'")

            where_clause = " AND ".join(conditions)

            # 构建完整查询
            if count:
                sql = f"""
                SELECT symbol, period, timestamp, open, high, low, close, volume, amount
                FROM qmt_kline_data
                WHERE {where_clause}
                ORDER BY timestamp DESC
                LIMIT {count}
                """
            else:
                sql = f"""
                SELECT symbol, period, timestamp, open, high, low, close, volume, amount
                FROM qmt_kline_data
                WHERE {where_clause}
                ORDER BY timestamp ASC
                """

            # 执行查询
            rows = await self._run_sync_in_executor(self.clickhouse_client.execute, sql)

            # 转换查询结果
            kline_data = []
            for row in rows:
                kline_data.append(
                    {
                        "symbol": row[0],
                        "period": row[1],
                        "timestamp": row[2].isoformat(),
                        "open": float(row[3]),
                        "high": float(row[4]),
                        "low": float(row[5]),
                        "close": float(row[6]),
                        "volume": int(row[7]),
                        "amount": float(row[8]),
                    }
                )

            return kline_data

        except Exception as e:
            self.logger.error(f"WARM层查询失败: {e}")
            return []

    # ============ WARM层存储接口 ============

    async def store_to_warm_layer(
        self, kline_batch: List[Dict[str, Any]], period: str
    ) -> bool:
        """存储K线数据到WARM层(ClickHouse)

        Args:
            kline_batch: K线数据批次
            period: K线周期

        Returns:
            bool: 存储成功状态
        """
        if not self.clickhouse_client:
            return False

        try:
            if not kline_batch:
                return True

            # 准备批量插入数据
            insert_data = []
            for kline in kline_batch:
                try:
                    timestamp = datetime.fromisoformat(kline["timestamp"])
                    insert_data.append(
                        [
                            kline["symbol"],
                            period,
                            timestamp,
                            timestamp.date(),  # trade_date
                            Decimal(str(kline["open"])),
                            Decimal(str(kline["high"])),
                            Decimal(str(kline["low"])),
                            Decimal(str(kline["close"])),
                            int(kline["volume"]),
                            Decimal(str(kline.get("amount", 0))),
                            "QMT",
                            datetime.now(),
                        ]
                    )
                except Exception as e:
                    self.logger.warning(f"跳过无效K线数据: {e}")
                    continue

            if not insert_data:
                return False

            # 批量插入
            insert_sql = """
            INSERT INTO qmt_kline_data 
            (symbol, period, timestamp, trade_date, open, high, low, close, volume, amount, data_source, created_at)
            VALUES
            """

            await self._run_sync_in_executor(
                self.clickhouse_client.execute, insert_sql, insert_data
            )

            # 更新统计
            self.storage_stats["warm_writes"] += len(insert_data)

            self.logger.info(
                f"K线数据批量存储到WARM层: {len(insert_data)}条, 周期={period}"
            )

            return True

        except Exception as e:
            self.logger.error(f"WARM层K线存储失败: {e}")
            return False

    # ============ 数据迁移和清理 ============

    async def _start_migration_task(self) -> None:
        """启动数据迁移任务"""
        asyncio.create_task(self._migration_loop())

    async def _migration_loop(self) -> None:
        """数据迁移循环任务"""
        migration_interval = 300  # 5分钟执行一次迁移

        while True:
            try:
                await asyncio.sleep(migration_interval)

                # 执行HOT→WARM迁移
                await self._migrate_hot_to_warm()

                # 清理过期数据
                await self._cleanup_expired_data()

            except Exception as e:
                self.logger.error(f"数据迁移任务失败: {e}")
                await asyncio.sleep(60)  # 错误时等待1分钟

    async def _migrate_hot_to_warm(self) -> None:
        """迁移HOT层数据到WARM层"""
        if not self.clickhouse_client:
            return

        try:
            for period in self.storage_strategies.keys():
                # 获取需要迁移的数据
                migration_data = await self._get_migration_candidates(period)

                if migration_data:
                    # 批量存储到WARM层
                    success = await self.store_to_warm_layer(migration_data, period)

                    if success:
                        # 从HOT层删除已迁移的数据
                        await self._remove_migrated_data(migration_data, period)

                        self.storage_stats["migration_count"] += len(migration_data)

                        self.logger.info(
                            f"数据迁移完成: {period}, {len(migration_data)}条"
                        )

        except Exception as e:
            self.logger.error(f"数据迁移失败: {e}")

    async def _get_migration_candidates(self, period: str) -> List[Dict[str, Any]]:
        """获取需要迁移的数据候选"""
        if not self.redis_client:
            return []

        try:
            strategy = self.storage_strategies[period]
            cutoff_time = datetime.now() - timedelta(seconds=strategy["hot_ttl"] // 2)
            cutoff_score = cutoff_time.timestamp()

            migration_data = []

            # 查找所有符号的索引
            pattern = f"qmt_kline_index:*:{period}"
            async for key in self.redis_client.scan_iter(match=pattern):
                # 获取过期的数据键
                expired_keys = await self.redis_client.zrangebyscore(
                    key, 0, cutoff_score, withscores=False
                )

                # 获取数据内容
                for redis_key in expired_keys:
                    data_json = await self.redis_client.get(redis_key)
                    if data_json:
                        migration_data.append(json.loads(data_json))

            return migration_data

        except Exception as e:
            self.logger.error(f"获取迁移候选失败: {e}")
            return []

    # ============ 工具方法 ============

    def _build_redis_key(self, symbol: str, period: str, timestamp: str) -> str:
        """构建Redis存储键"""
        # 使用时间戳哈希确保键的唯一性
        timestamp_hash = hashlib.md5(timestamp.encode()).hexdigest()[:8]
        return f"qmt_kline:{symbol}:{period}:{timestamp_hash}"

    async def _trim_hot_storage(
        self, symbol: str, period: str, max_records: int
    ) -> None:
        """修剪HOT层存储，保持在最大记录数以内"""
        try:
            zset_key = f"qmt_kline_index:{symbol}:{period}"

            # 获取当前记录数
            current_count = await self.redis_client.zcard(zset_key)

            if current_count > max_records:
                # 删除最旧的记录
                remove_count = current_count - max_records

                # 获取要删除的键
                old_keys = await self.redis_client.zrange(
                    zset_key, 0, remove_count - 1, withscores=False
                )

                # 批量删除
                if old_keys:
                    pipe = self.redis_client.pipeline()
                    for key in old_keys:
                        pipe.delete(key)
                        pipe.zrem(zset_key, key)
                    await pipe.execute()

                    self.logger.debug(
                        f"清理HOT层过期数据: {symbol} {period}, 删除{len(old_keys)}条"
                    )

        except Exception as e:
            self.logger.error(f"HOT层数据修剪失败: {e}")

    async def get_storage_statistics(self) -> Dict[str, Any]:
        """获取存储统计信息"""
        try:
            # Redis统计
            redis_stats = {}
            if self.redis_client:
                redis_info = await self.redis_client.info()
                redis_stats = {
                    "used_memory": redis_info.get("used_memory_human", "N/A"),
                    "connected_clients": redis_info.get("connected_clients", 0),
                    "total_commands_processed": redis_info.get(
                        "total_commands_processed", 0
                    ),
                }

            # ClickHouse统计
            clickhouse_stats = {}
            if self.clickhouse_client:
                try:
                    result = await self._run_sync_in_executor(
                        self.clickhouse_client.execute,
                        "SELECT count(*) FROM qmt_kline_data",
                    )
                    clickhouse_stats["total_records"] = result[0][0] if result else 0
                except Exception:
                    clickhouse_stats["total_records"] = "N/A"

            return {
                "storage_stats": self.storage_stats.copy(),
                "redis_stats": redis_stats,
                "clickhouse_stats": clickhouse_stats,
                "storage_strategies": self.storage_strategies,
                "last_update": datetime.now().isoformat(),
            }

        except Exception as e:
            self.logger.error(f"获取存储统计失败: {e}")
            return {"error": str(e)}

    # ============ 健康检查 ============

    async def health_check(self) -> Dict[str, Any]:
        """存储健康检查"""
        health_status = {
            "overall_healthy": True,
            "hot_layer": {"healthy": False, "details": {}},
            "warm_layer": {"healthy": False, "details": {}},
            "timestamp": datetime.now().isoformat(),
        }

        # Redis健康检查
        try:
            if self.redis_client:
                await self.redis_client.ping()
                redis_info = await self.redis_client.info()

                health_status["hot_layer"] = {
                    "healthy": True,
                    "details": {
                        "used_memory": redis_info.get("used_memory_human"),
                        "uptime": redis_info.get("uptime_in_seconds"),
                        "connected_clients": redis_info.get("connected_clients"),
                    },
                }
        except Exception as e:
            health_status["hot_layer"] = {
                "healthy": False,
                "details": {"error": str(e)},
            }
            health_status["overall_healthy"] = False

        # ClickHouse健康检查
        try:
            if self.clickhouse_client:
                await self._run_sync_in_executor(
                    self.clickhouse_client.execute, "SELECT 1"
                )

                health_status["warm_layer"] = {
                    "healthy": True,
                    "details": {"connection": "active"},
                }
        except Exception as e:
            health_status["warm_layer"] = {
                "healthy": False,
                "details": {"error": str(e)},
            }
            # WARM层不可用不影响整体健康状态（降级可用）

        return health_status


# ============ 工厂函数 ============


def create_qmt_kline_storage_manager(
    redis_config: Optional[Dict[str, Any]] = None,
    clickhouse_config: Optional[Dict[str, Any]] = None,
) -> QMTKlineStorageManager:
    """创建QMT K线存储管理器

    Args:
        redis_config: Redis配置
        clickhouse_config: ClickHouse配置

    Returns:
        QMTKlineStorageManager: K线存储管理器实例
    """
    config = {}

    if redis_config:
        config["redis_config"] = redis_config
    if clickhouse_config:
        config["clickhouse_config"] = clickhouse_config

    return QMTKlineStorageManager(config)
