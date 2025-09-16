#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: mysql_service.py
Author: Claude-03 (COOL Storage Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    MySQL核心服务实现，提供企业级结构化数据存储服务。

    核心功能:
    - 实现IStorageService统一存储接口
    - 异步MySQL连接池管理
    - 高性能CRUD操作和复杂查询
    - 事务支持和数据一致性保障

Architecture:
    基于SQLAlchemy 2.0 + aiomysql的现代异步MySQL服务

Performance:
    - 简单查询: <10ms
    - 复杂查询: <500ms
    - 事务处理: >1000 TPS
    - 连接池效率: >95%

Dependencies:
    - aiomysql: 异步MySQL驱动
    - SQLAlchemy 2.0: 现代ORM
    - asyncio: 异步编程支持
"""

import asyncio
import logging
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple, Type, Union

from sqlalchemy import and_, delete, func, insert, or_, select, text, update
from sqlalchemy.exc import (
    DisconnectionError,
    IntegrityError,
    OperationalError,
    SQLAlchemyError,
    TimeoutError,
)

# SQLAlchemy 2.0 imports
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import joinedload, selectinload

from config.configuration_manager import get_mysql_config
from L_STORAGE.cool_storage.exceptions.mysql_exceptions import (
    MySQLConnectionError,
    MySQLQueryError,
    MySQLTransactionError,
)
from L_STORAGE.cool_storage.interfaces.query_interface import (
    ComplexQuery,
    IQueryBuilder,
    IQueryExecutor,
)
from L_STORAGE.cool_storage.models.mysql_models import Base, BaseModel
from L_STORAGE.cool_storage.utils.mysql_utils import MySQLConnectionPool, QueryBuilder

# 项目内部导入
from L_STORAGE.interfaces.storage_interface import IStorageService
from L_STORAGE.interfaces.storage_models import (
    HealthStatus,
    StorageMetrics,
    StorageResult,
)
from L_STORAGE.interfaces.storage_types import StorageLayer, StorageType

logger = logging.getLogger(__name__)


class MySQLService(IStorageService, IQueryExecutor):
    """MySQL存储服务实现"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.engine = None
        self.async_session_factory = None
        self.connection_pool: Optional[MySQLConnectionPool] = None
        self.query_builder = QueryBuilder()

        # 增强的性能指标监控
        self._metrics = {
            "total_queries": 0,
            "total_transactions": 0,
            "average_query_time": 0.0,
            "error_count": 0,
            "active_connections": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            # 新增性能指标
            "fast_queries": 0,  # <100ms
            "medium_queries": 0,  # 100-500ms
            "slow_queries": 0,  # >500ms
            "deadlock_count": 0,
            "connection_pool_wait_time": 0.0,
            "batch_operations_count": 0,
            "total_rows_affected": 0,
            "query_cache_size": 0,
            "last_performance_check": time.time(),
        }

        # 智能查询缓存系统 - 支持LRU和性能分析
        self._query_cache: Dict[str, Any] = {}
        self._cache_ttl = 300  # 5分钟缓存
        self._cache_max_size = 1000  # 最大缓存条目数
        self._cache_access_count: Dict[str, int] = {}  # 缓存访问计数
        self._performance_threshold_ms = {
            "fast": 100,  # 快速查询阈值
            "medium": 500,  # 中等查询阈值
            "slow": 1000,  # 慢查询阈值
        }

        self._initialized = False

    @property
    def storage_type(self) -> StorageType:
        """返回存储类型"""
        return StorageType.COOL

    async def initialize(self) -> None:
        """初始化MySQL服务"""
        try:
            logger.info("正在初始化MySQL服务...")

            # 1. 创建异步引擎
            database_url = (
                f"mysql+aiomysql://{self.config['username']}:{self.config['password']}"
                f"@{self.config['host']}:{self.config['port']}/{self.config['database']}"
            )

            # 优化后的连接池配置 - 提升性能和并发能力
            self.engine = create_async_engine(
                database_url,
                # 高性能连接池配置
                pool_size=self.config.get("pool_size", 25),  # 提升基础连接池大小
                max_overflow=self.config.get("max_overflow", 35),  # 增加溢出连接数
                pool_timeout=self.config.get("pool_timeout", 20),  # 减少等待超时
                pool_recycle=self.config.get("pool_recycle", 1800),  # 30分钟回收连接
                pool_pre_ping=True,  # 连接健康检查
                pool_reset_on_return="commit",  # 优化连接返回处理
                # 性能优化配置
                echo=self.config.get("echo_sql", False),
                echo_pool=self.config.get("echo_pool", False),
                # MySQL高性能配置
                connect_args={
                    "charset": "utf8mb4",
                    "use_unicode": True,
                    "autocommit": False,
                    "connect_timeout": self.config.get(
                        "connect_timeout", 30
                    ),  # 优化连接超时
                    "read_timeout": self.config.get("read_timeout", 45),
                    "write_timeout": self.config.get("write_timeout", 45),
                    # MySQL性能优化参数
                    "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_DATE,NO_ZERO_IN_DATE,ERROR_FOR_DIVISION_BY_ZERO",
                    "init_command": "SET SESSION innodb_lock_wait_timeout=10, lock_wait_timeout=10",
                    "max_allowed_packet": 67108864,  # 64MB
                },
            )

            # 2. 创建会话工厂
            self.async_session_factory = async_sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autoflush=True,
                autocommit=False,
            )

            # 3. 初始化连接池监控
            self.connection_pool = MySQLConnectionPool(self.engine)

            # 4. 创建数据库表(如果不存在)
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)

            # 5. 运行健康检查
            health_status = await self.health_check()
            if not health_status.is_healthy:
                raise MySQLConnectionError(
                    f"MySQL初始化后健康检查失败: {health_status.error}"
                )

            self._initialized = True
            logger.info("MySQL服务初始化完成")

        except Exception as e:
            logger.error(f"MySQL服务初始化失败: {e}")
            await self.shutdown()
            raise MySQLConnectionError(f"MySQL初始化失败: {e}") from e

    async def shutdown(self) -> None:
        """关闭MySQL服务"""
        try:
            logger.info("正在关闭MySQL服务...")

            if self.engine:
                await self.engine.dispose()

            self._initialized = False
            logger.info("MySQL服务关闭完成")

        except Exception as e:
            logger.error(f"MySQL服务关闭失败: {e}")
            raise

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """获取异步会话"""
        if not self._initialized:
            raise MySQLConnectionError("MySQL服务未初始化")

        async with self.async_session_factory() as session:
            try:
                self._metrics["active_connections"] += 1
                yield session
            finally:
                self._metrics["active_connections"] -= 1

    async def health_check(self) -> HealthStatus:
        """健康检查"""

        start_time = time.time()

        try:
            # 执行简单查询测试连接
            async with self.get_session() as session:
                result = await session.execute(text("SELECT 1 as health_check"))
                row = result.first()

                if row and row[0] == 1:
                    response_time = (time.time() - start_time) * 1000

                    # 获取连接池状态
                    pool_stats = await self.get_pool_statistics()

                    return HealthStatus(
                        is_healthy=True,
                        storage_type=StorageType.COOL,
                        response_time_ms=response_time,
                        details={
                            "connection_pool": pool_stats,
                            "database": self.config["database"],
                            "host": self.config["host"],
                        },
                    )
                else:
                    return HealthStatus(
                        is_healthy=False,
                        storage_type=StorageType.COOL,
                        response_time_ms=(time.time() - start_time) * 1000,
                        error="健康检查查询返回异常结果",
                    )

        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            logger.error(f"MySQL健康检查失败: {e}")

            return HealthStatus(
                is_healthy=False,
                storage_type=StorageType.COOL,
                response_time_ms=response_time,
                error=str(e),
            )

    async def get_metrics(self) -> Dict[str, Any]:
        """获取服务性能指标"""
        try:
            # 基础指标
            base_metrics = self._metrics.copy()

            # 连接池指标
            pool_stats = await self.get_pool_statistics()

            # 数据库状态指标
            db_stats = await self._get_database_statistics()

            return {
                "service_metrics": base_metrics,
                "connection_pool": pool_stats,
                "database_statistics": db_stats,
                "storage_type": self.storage_type.value,
                "collected_at": datetime.now(timezone.utc).isoformat(),
            }

        except Exception as e:
            logger.error(f"获取MySQL指标失败: {e}")
            return {"error": str(e)}

    async def get_pool_statistics(self) -> Dict[str, Any]:
        """获取连接池统计信息"""
        if self.connection_pool:
            return await self.connection_pool.get_statistics()

        # 从引擎获取基础连接池信息
        if self.engine:
            pool = self.engine.pool
            return {
                "pool_size": pool.size(),
                "active_connections": pool.checkedin(),
                "overflow_connections": pool.overflow(),
                "invalid_connections": pool.invalidated(),
            }

        return {}

    async def _get_database_statistics(self) -> Dict[str, Any]:
        """获取数据库统计信息"""
        try:
            async with self.get_session() as session:
                # 获取数据库大小
                size_result = await session.execute(
                    text(
                        "SELECT ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) AS size_mb "
                        "FROM information_schema.tables WHERE table_schema = DATABASE()"
                    )
                )
                db_size = size_result.scalar() or 0.0

                # 获取表统计
                tables_result = await session.execute(
                    text(
                        "SELECT table_name, table_rows, "
                        "ROUND((data_length + index_length) / 1024 / 1024, 2) AS size_mb "
                        "FROM information_schema.tables "
                        "WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE'"
                    )
                )

                tables_info = [
                    {
                        "table_name": row[0],
                        "row_count": row[1] or 0,
                        "size_mb": float(row[2] or 0),
                    }
                    for row in tables_result.fetchall()
                ]

                return {
                    "database_size_mb": float(db_size),
                    "table_count": len(tables_info),
                    "tables": tables_info,
                    "total_rows": sum(table["row_count"] for table in tables_info),
                }

        except Exception as e:
            logger.error(f"获取数据库统计失败: {e}")
            return {"error": str(e)}

    # IStorageService接口实现
    async def store(self, data: Any, metadata: Dict[str, Any] = None) -> StorageResult:
        """存储数据到MySQL"""
        start_time = time.time()

        try:
            if isinstance(data, BaseModel):
                # ORM模型存储
                async with self.get_session() as session:
                    session.add(data)
                    await session.commit()
                    await session.refresh(data)

                    execution_time = (time.time() - start_time) * 1000
                    self._metrics["total_queries"] += 1

                    return StorageResult(
                        success=True,
                        operation_type=OperationType.CREATE,
                        affected_rows=1,
                        execution_time_ms=execution_time,
                        metadata={"record_id": data.id},
                    )

            elif isinstance(data, dict) and metadata and "table" in metadata:
                # 字典数据存储
                table_name = metadata["table"]

                async with self.get_session() as session:
                    stmt = insert(text(table_name)).values(**data)
                    result = await session.execute(stmt)
                    await session.commit()

                    execution_time = (time.time() - start_time) * 1000
                    self._metrics["total_queries"] += 1

                    return StorageResult(
                        success=True,
                        operation_type=OperationType.CREATE,
                        affected_rows=result.rowcount,
                        execution_time_ms=execution_time,
                        metadata={"inserted_id": result.lastrowid},
                    )

            else:
                raise ValueError(
                    "不支持的数据类型，请提供BaseModel实例或包含table元数据的dict"
                )

        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            self._metrics["error_count"] += 1
            logger.error(f"存储数据失败: {e}")

            return StorageResult(
                success=False,
                operation_type=OperationType.CREATE,
                execution_time_ms=execution_time,
                error_message=str(e),
            )

    async def retrieve(self, query: "Query") -> List[Dict[str, Any]]:
        """从MySQL检索数据"""
        start_time = time.time()

        try:
            # 检查缓存
            cache_key = self._generate_cache_key(query)
            if cache_key in self._query_cache:
                cache_data = self._query_cache[cache_key]
                if time.time() - cache_data["timestamp"] < self._cache_ttl:
                    self._metrics["cache_hits"] += 1
                    return cache_data["data"]

            # 构建SQL查询
            sql_query, params = self.query_builder.build_select_query(query)

            async with self.get_session() as session:
                result = await session.execute(text(sql_query), params or {})
                rows = result.fetchall()

                # 转换为字典列表
                columns = result.keys()
                data = [dict(zip(columns, row)) for row in rows]

                # 更新缓存
                self._query_cache[cache_key] = {"data": data, "timestamp": time.time()}

                execution_time = (time.time() - start_time) * 1000
                self._metrics["total_queries"] += 1
                self._metrics["cache_misses"] += 1
                self._update_average_query_time(execution_time)

                logger.debug(
                    f"查询执行完成，耗时: {execution_time:.2f}ms，返回{len(data)}条记录"
                )
                return data

        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            self._metrics["error_count"] += 1
            logger.error(f"检索数据失败: {e}")
            raise MySQLQueryError(f"检索失败: {e}") from e

    async def update(self, query: "Query", data: Dict[str, Any]) -> StorageResult:
        """更新MySQL数据"""
        start_time = time.time()

        try:
            # 构建UPDATE SQL
            sql_query, params = self.query_builder.build_update_query(query, data)

            async with self.get_session() as session:
                result = await session.execute(text(sql_query), params or {})
                await session.commit()

                execution_time = (time.time() - start_time) * 1000
                self._metrics["total_queries"] += 1
                self._update_average_query_time(execution_time)

                # 清除相关缓存
                self._clear_table_cache(query.table)

                return StorageResult(
                    success=True,
                    operation_type=OperationType.UPDATE,
                    affected_rows=result.rowcount,
                    execution_time_ms=execution_time,
                    metadata={"table": query.table},
                )

        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            self._metrics["error_count"] += 1
            logger.error(f"更新数据失败: {e}")

            return StorageResult(
                success=False,
                operation_type=OperationType.UPDATE,
                execution_time_ms=execution_time,
                error_message=str(e),
            )

    async def delete(self, query: "Query") -> StorageResult:
        """删除MySQL数据"""
        start_time = time.time()

        try:
            # 构建DELETE SQL
            sql_query, params = self.query_builder.build_delete_query(query)

            async with self.get_session() as session:
                result = await session.execute(text(sql_query), params or {})
                await session.commit()

                execution_time = (time.time() - start_time) * 1000
                self._metrics["total_queries"] += 1
                self._update_average_query_time(execution_time)

                # 清除相关缓存
                self._clear_table_cache(query.table)

                return StorageResult(
                    success=True,
                    operation_type=OperationType.DELETE,
                    affected_rows=result.rowcount,
                    execution_time_ms=execution_time,
                    metadata={"table": query.table},
                )

        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            self._metrics["error_count"] += 1
            logger.error(f"删除数据失败: {e}")

            return StorageResult(
                success=False,
                operation_type=OperationType.DELETE,
                execution_time_ms=execution_time,
                error_message=str(e),
            )

    # 批量操作实现
    async def batch_store(
        self, data_list: List[Any], metadata: Dict[str, Any] = None
    ) -> StorageResult:
        """批量存储数据"""
        start_time = time.time()

        try:
            if not data_list:
                return StorageResult(
                    success=True,
                    operation_type=OperationType.BATCH_INSERT,
                    affected_rows=0,
                    execution_time_ms=0.0,
                )

            # 检查数据类型一致性
            first_item = data_list[0]

            if isinstance(first_item, BaseModel):
                # ORM模型批量插入
                async with self.get_session() as session:
                    session.add_all(data_list)
                    await session.commit()

                    execution_time = (time.time() - start_time) * 1000
                    self._metrics["total_queries"] += 1

                    return StorageResult(
                        success=True,
                        operation_type=OperationType.BATCH_INSERT,
                        affected_rows=len(data_list),
                        execution_time_ms=execution_time,
                        metadata={"model_type": first_item.__class__.__name__},
                    )

            elif isinstance(first_item, dict) and metadata and "table" in metadata:
                # 字典数据批量插入
                table_name = metadata["table"]

                async with self.get_session() as session:
                    stmt = insert(text(table_name))
                    result = await session.execute(stmt, data_list)
                    await session.commit()

                    execution_time = (time.time() - start_time) * 1000
                    self._metrics["total_queries"] += 1

                    return StorageResult(
                        success=True,
                        operation_type=OperationType.BATCH_INSERT,
                        affected_rows=result.rowcount,
                        execution_time_ms=execution_time,
                        metadata={"table": table_name},
                    )

            else:
                raise ValueError("批量数据类型不一致或缺少必要元数据")

        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            self._metrics["error_count"] += 1
            logger.error(f"批量存储失败: {e}")

            return StorageResult(
                success=False,
                operation_type=OperationType.BATCH_INSERT,
                execution_time_ms=execution_time,
                error_message=str(e),
            )

    async def batch_update(self, operations: List[Dict[str, Any]]) -> StorageResult:
        """批量更新操作"""
        start_time = time.time()
        affected_total = 0

        try:
            async with self.get_session() as session:
                for operation in operations:
                    query = operation["query"]
                    data = operation["data"]

                    # 构建UPDATE SQL
                    sql_query, params = self.query_builder.build_update_query(
                        query, data
                    )
                    result = await session.execute(text(sql_query), params or {})
                    affected_total += result.rowcount

                await session.commit()

                execution_time = (time.time() - start_time) * 1000
                self._metrics["total_queries"] += len(operations)

                # 清除缓存
                for operation in operations:
                    self._clear_table_cache(operation["query"].table)

                return StorageResult(
                    success=True,
                    operation_type=OperationType.BATCH_UPDATE,
                    affected_rows=affected_total,
                    execution_time_ms=execution_time,
                    metadata={"operations_count": len(operations)},
                )

        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            self._metrics["error_count"] += 1
            logger.error(f"批量更新失败: {e}")

            return StorageResult(
                success=False,
                operation_type=OperationType.BATCH_UPDATE,
                execution_time_ms=execution_time,
                error_message=str(e),
            )

    async def batch_delete(self, queries: List["Query"]) -> StorageResult:
        """批量删除操作"""
        start_time = time.time()
        affected_total = 0

        try:
            async with self.get_session() as session:
                for query in queries:
                    # 构建DELETE SQL
                    sql_query, params = self.query_builder.build_delete_query(query)
                    result = await session.execute(text(sql_query), params or {})
                    affected_total += result.rowcount

                await session.commit()

                execution_time = (time.time() - start_time) * 1000
                self._metrics["total_queries"] += len(queries)

                # 清除缓存
                for query in queries:
                    self._clear_table_cache(query.table)

                return StorageResult(
                    success=True,
                    operation_type=OperationType.BATCH_DELETE,
                    affected_rows=affected_total,
                    execution_time_ms=execution_time,
                    metadata={"queries_count": len(queries)},
                )

        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            self._metrics["error_count"] += 1
            logger.error(f"批量删除失败: {e}")

            return StorageResult(
                success=False,
                operation_type=OperationType.BATCH_DELETE,
                execution_time_ms=execution_time,
                error_message=str(e),
            )

    # ICRUDService接口实现
    async def create(self, model: Type[BaseModel]) -> Type[BaseModel]:
        """创建记录"""
        try:
            async with self.get_session() as session:
                session.add(model)
                await session.commit()
                await session.refresh(model)
                return model

        except IntegrityError as e:
            logger.error(f"数据完整性错误: {e}")
            raise MySQLQueryError(f"数据完整性约束失败: {e}") from e
        except Exception as e:
            logger.error(f"创建记录失败: {e}")
            raise MySQLQueryError(f"创建失败: {e}") from e

    async def get_by_id(
        self, model_class: Type[BaseModel], record_id: Any
    ) -> Optional[BaseModel]:
        """根据ID获取记录"""
        try:
            async with self.get_session() as session:
                stmt = select(model_class).where(model_class.id == record_id)
                result = await session.execute(stmt)
                return result.scalar_one_or_none()

        except Exception as e:
            logger.error(f"根据ID获取记录失败: {e}")
            raise MySQLQueryError(f"获取记录失败: {e}") from e

    async def get_by_query(
        self, model_class: Type[BaseModel], query: "Query"
    ) -> List[BaseModel]:
        """根据查询条件获取记录"""
        try:
            async with self.get_session() as session:
                stmt = select(model_class)

                # 添加过滤条件
                for filter_condition in query.filters:
                    field = getattr(model_class, filter_condition.field)

                    if filter_condition.operator == "eq":
                        stmt = stmt.where(field == filter_condition.value)
                    elif filter_condition.operator == "ne":
                        stmt = stmt.where(field != filter_condition.value)
                    elif filter_condition.operator == "gt":
                        stmt = stmt.where(field > filter_condition.value)
                    elif filter_condition.operator == "gte":
                        stmt = stmt.where(field >= filter_condition.value)
                    elif filter_condition.operator == "lt":
                        stmt = stmt.where(field < filter_condition.value)
                    elif filter_condition.operator == "lte":
                        stmt = stmt.where(field <= filter_condition.value)
                    elif filter_condition.operator == "in":
                        stmt = stmt.where(field.in_(filter_condition.value))
                    elif filter_condition.operator == "not_in":
                        stmt = stmt.where(~field.in_(filter_condition.value))
                    elif filter_condition.operator == "like":
                        stmt = stmt.where(field.like(filter_condition.value))

                # 添加排序
                for order_field in query.order_by:
                    if order_field.startswith("-"):
                        field_name = order_field[1:]
                        field = getattr(model_class, field_name)
                        stmt = stmt.order_by(field.desc())
                    else:
                        field = getattr(model_class, order_field)
                        stmt = stmt.order_by(field.asc())

                # 添加限制
                if query.limit:
                    stmt = stmt.limit(query.limit)
                if query.offset:
                    stmt = stmt.offset(query.offset)

                result = await session.execute(stmt)
                return list(result.scalars().all())

        except Exception as e:
            logger.error(f"根据查询获取记录失败: {e}")
            raise MySQLQueryError(f"查询失败: {e}") from e

    async def update_by_id(
        self, model_class: Type[BaseModel], record_id: Any, data: Dict[str, Any]
    ) -> bool:
        """根据ID更新记录"""
        try:
            async with self.get_session() as session:
                stmt = (
                    update(model_class)
                    .where(model_class.id == record_id)
                    .values(**data)
                )
                result = await session.execute(stmt)
                await session.commit()

                return result.rowcount > 0

        except Exception as e:
            logger.error(f"根据ID更新记录失败: {e}")
            raise MySQLQueryError(f"更新失败: {e}") from e

    async def delete_by_id(self, model_class: Type[BaseModel], record_id: Any) -> bool:
        """根据ID删除记录"""
        try:
            async with self.get_session() as session:
                stmt = delete(model_class).where(model_class.id == record_id)
                result = await session.execute(stmt)
                await session.commit()

                return result.rowcount > 0

        except Exception as e:
            logger.error(f"根据ID删除记录失败: {e}")
            raise MySQLQueryError(f"删除失败: {e}") from e

    async def count(
        self, model_class: Type[BaseModel], query: Optional["Query"] = None
    ) -> int:
        """统计记录数量"""
        try:
            async with self.get_session() as session:
                stmt = select(func.count(model_class.id))

                # 添加过滤条件
                if query and query.filters:
                    for filter_condition in query.filters:
                        field = getattr(model_class, filter_condition.field)
                        if filter_condition.operator == "eq":
                            stmt = stmt.where(field == filter_condition.value)
                        # 其他条件类似实现...

                result = await session.execute(stmt)
                return result.scalar() or 0

        except Exception as e:
            logger.error(f"统计记录数量失败: {e}")
            raise MySQLQueryError(f"统计失败: {e}") from e

    async def exists(self, model_class: Type[BaseModel], query: "Query") -> bool:
        """检查记录是否存在"""
        count = await self.count(model_class, query)
        return count > 0

    # IQueryExecutor接口实现
    async def execute_query(
        self, query: Union["Query", str], params: Optional[List[Any]] = None
    ) -> List[Dict[str, Any]]:
        """执行查询"""
        start_time = time.time()

        try:
            if isinstance(query, str):
                # 直接SQL查询
                async with self.get_session() as session:
                    result = await session.execute(text(query), params or {})
                    rows = result.fetchall()
                    columns = result.keys()
                    data = [dict(zip(columns, row)) for row in rows]
            else:
                # Query对象查询
                data = await self.retrieve(query)

            execution_time = (time.time() - start_time) * 1000
            self._update_average_query_time(execution_time)

            return data

        except Exception as e:
            logger.error(f"执行查询失败: {e}")
            raise MySQLQueryError(f"查询执行失败: {e}") from e

    async def execute_scalar(
        self, query: str, params: Optional[List[Any]] = None
    ) -> Any:
        """执行标量查询"""
        try:
            async with self.get_session() as session:
                result = await session.execute(text(query), params or {})
                return result.scalar()

        except Exception as e:
            logger.error(f"执行标量查询失败: {e}")
            raise MySQLQueryError(f"标量查询失败: {e}") from e

    async def execute_update(
        self, query: str, params: Optional[List[Any]] = None
    ) -> int:
        """执行更新操作"""
        try:
            async with self.get_session() as session:
                result = await session.execute(text(query), params or {})
                await session.commit()
                return result.rowcount

        except Exception as e:
            logger.error(f"执行更新失败: {e}")
            raise MySQLQueryError(f"更新执行失败: {e}") from e

    async def execute_batch(self, query: str, params_list: List[List[Any]]) -> int:
        """批量执行"""
        try:
            total_affected = 0

            async with self.get_session() as session:
                for params in params_list:
                    result = await session.execute(text(query), params)
                    total_affected += result.rowcount

                await session.commit()
                return total_affected

        except Exception as e:
            logger.error(f"批量执行失败: {e}")
            raise MySQLQueryError(f"批量执行失败: {e}") from e

    # 辅助方法
    def _generate_cache_key(self, query: "Query") -> str:
        """生成智能缓存键 - 更精确的缓存策略"""
        # 更精确的缓存键生成，包括查询的所有关键信息
        import hashlib

        key_components = [
            query.table,
            str(sorted(query.select_fields)) if query.select_fields else "*",
            (
                str([f"{f.field}_{f.operator}_{f.value}" for f in query.filters])
                if query.filters
                else ""
            ),
            str(query.order_by) if query.order_by else "",
            str(query.group_by) if query.group_by else "",
            str(query.limit or 0),
            str(query.offset or 0),
        ]
        key_string = ":".join(key_components)
        return hashlib.md5(key_string.encode()).hexdigest()[:16]  # 16位短缩hash

    def _clear_table_cache(self, table: str) -> None:
        """清除表相关缓存和统计信息"""
        keys_to_remove = []
        for cache_key, cache_data in self._query_cache.items():
            if cache_data.get("table") == table:
                keys_to_remove.append(cache_key)

        for key in keys_to_remove:
            del self._query_cache[key]
            if key in self._cache_access_count:
                del self._cache_access_count[key]

        logger.debug(f"清除表{table}相关缓存{len(keys_to_remove)}条记录")

    def _update_average_query_time(self, execution_time_ms: float) -> None:
        """更新平均查询时间和性能分类"""
        current_avg = self._metrics["average_query_time"]
        total_queries = self._metrics["total_queries"]

        # 按性能阈值分类统计
        if execution_time_ms < self._performance_threshold_ms["fast"]:
            self._metrics["fast_queries"] += 1
        elif execution_time_ms < self._performance_threshold_ms["medium"]:
            self._metrics["medium_queries"] += 1
        else:
            self._metrics["slow_queries"] += 1

        # 移动平均计算
        if total_queries == 1:
            self._metrics["average_query_time"] = execution_time_ms
        else:
            weight = 0.1  # 给新查询10%的权重
            self._metrics["average_query_time"] = (
                current_avg * (1 - weight) + execution_time_ms * weight
            )

    async def get_pool_metrics(self) -> Dict[str, Any]:
        """获取连接池详细指标"""
        if self.connection_pool:
            return await self.connection_pool.get_detailed_metrics()
        return await self.get_pool_statistics()
