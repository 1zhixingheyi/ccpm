"""
File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: 标准化流程实现
Purpose: 财务数据存储管理器 - 四层存储智能路由
Dependencies: MySQL(结构化存储), ClickHouse(分析查询), Redis(缓存)
Status: Implementation

Description:
    财务数据专用存储管理器，基于四层存储架构实现财务数据的
    智能存储路由、查询优化和生命周期管理。

Change History:
- v1.0 (2025-08-31): 初始版本，基于标准化流程实现
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from L_STORAGE.exceptions.storage_exceptions import StorageOperationError
from L_STORAGE.cool_storage.services.mysql_service import MySQLService
from L_STORAGE.hot_storage.services.cache_manager import CacheManager
from L_STORAGE.interfaces.storage_interface import IStorageService
from L_STORAGE.interfaces.storage_types import DataAccessPattern, StorageType
from L_STORAGE.warm_storage.services.clickhouse_service import (
    ClickHouseService,
)
from config.configuration_manager import (
    get_mysql_config,
    get_clickhouse_config,
    get_redis_config,
)


class FinancialDataStorage:
    """财务数据存储管理器

    基于四层存储架构的财务数据专用存储方案：
    - COOL层(MySQL): 财务报表结构化存储
    - WARM层(ClickHouse): 财务指标分析查询
    - HOT层(Redis): 最新财务数据缓存
    """

    def __init__(self, storage_config: Optional[Dict[str, Any]] = None):
        # 允许无参初始化：自动从统一配置中心加载
        if storage_config is None:
            self.config = {
                "mysql": get_mysql_config(),
                "clickhouse": get_clickhouse_config(),
                "redis": get_redis_config(),
            }
        else:
            self.config = storage_config
        self.logger = logging.getLogger(__name__)

        # 存储服务
        self.mysql_service: Optional[MySQLService] = None
        self.clickhouse_service: Optional[ClickHouseService] = None
        self.cache_manager: Optional[CacheManager] = None

        # 财务数据存储策略
        self.storage_strategy = {
            "financial_indicators": "WARM",  # 财务指标→ClickHouse分析
            "income_statement": "COOL",  # 利润表→MySQL结构化
            "balance_sheet": "COOL",  # 资产负债表→MySQL
            "cash_flow": "COOL",  # 现金流量表→MySQL
            "daily_basic": "HOT",  # 每日基础→Redis缓存
        }

        # 缓存策略
        self.cache_config = {
            "financial_indicators": {"ttl": 86400},  # 财务指标缓存1天
            "daily_basic": {"ttl": 3600},  # 每日基础缓存1小时
            "quarterly_reports": {"ttl": 2592000},  # 季报缓存30天
        }

    async def initialize(self) -> None:
        """初始化存储服务"""
        try:
            # 初始化MySQL服务 (COOL层)
            self.mysql_service = MySQLService(self.config.get("mysql", {}))
            await self.mysql_service.initialize()

            # 初始化ClickHouse服务 (WARM层)
            self.clickhouse_service = ClickHouseService(
                self.config.get("clickhouse", {})
            )
            await self.clickhouse_service.initialize()

            # 初始化缓存管理器 (HOT层)
            self.cache_manager = CacheManager(self.config.get("redis", {}))
            await self.cache_manager.initialize()

            # 创建财务数据表结构
            await self._create_financial_tables()

            self.logger.info("财务数据存储管理器初始化完成")

        except Exception as e:
            self.logger.error(f"财务存储管理器初始化失败: {e}")
            raise StorageOperationError(f"初始化失败: {e}")

    async def store_financial_indicators(
        self, data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """存储财务指标数据 (WARM层)"""
        try:
            # 数据验证
            validated_data = self._validate_financial_data(data)

            # 存储到ClickHouse (WARM层) - 支持高效分析查询
            if self.clickhouse_service:
                insert_result = await self.clickhouse_service.batch_insert(
                    table="financial_indicators", data=validated_data
                )

                # 更新缓存 (HOT层)
                await self._update_financial_cache(
                    validated_data, "financial_indicators"
                )

                self.logger.info(f"财务指标数据存储完成: {len(validated_data)}条")
                return {
                    "success": True,
                    "stored_count": len(validated_data),
                    "storage_layer": "WARM",
                    "cache_updated": True,
                }

            raise StorageOperationError("ClickHouse服务未初始化")

        except Exception as e:
            self.logger.error(f"财务指标存储失败: {e}")
            raise StorageOperationError(f"存储失败: {e}")

    async def store_income_statement(
        self, data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """存储利润表数据 (COOL层)"""
        try:
            validated_data = self._validate_income_data(data)

            # 存储到MySQL (COOL层) - 保证事务一致性
            if self.mysql_service:
                insert_result = await self.mysql_service.batch_insert(
                    table="income_statements", data=validated_data
                )

                self.logger.info(f"利润表数据存储完成: {len(validated_data)}条")
                return {
                    "success": True,
                    "stored_count": len(validated_data),
                    "storage_layer": "COOL",
                    "transaction_id": insert_result.get("transaction_id"),
                }

            raise StorageOperationError("MySQL服务未初始化")

        except Exception as e:
            self.logger.error(f"利润表存储失败: {e}")
            raise StorageOperationError(f"存储失败: {e}")

    async def query_financial_indicators(
        self,
        symbol: str,
        start_period: Optional[str] = None,
        end_period: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """查询财务指标数据"""
        try:
            # 首先检查缓存 (HOT层)
            cache_key = f"financial_indicators:{symbol}:{start_period}:{end_period}"
            cached_data = await self._get_from_cache(cache_key)

            if cached_data:
                self.logger.debug(f"财务指标缓存命中: {symbol}")
                return cached_data

            # 从ClickHouse查询 (WARM层)
            if self.clickhouse_service:
                query_sql = self._build_financial_query(
                    symbol, start_period, end_period
                )
                results = await self.clickhouse_service.execute_query(query_sql)

                # 更新缓存
                await self._set_cache(
                    cache_key, results, self.cache_config["financial_indicators"]["ttl"]
                )

                return results

            return []

        except Exception as e:
            self.logger.error(f"财务指标查询失败: {e}")
            raise StorageOperationError(f"查询失败: {e}")

    async def _create_financial_tables(self) -> None:
        """创建财务数据表结构"""
        # MySQL表结构 (COOL层)
        mysql_tables = {
            "income_statements": """
                CREATE TABLE IF NOT EXISTS income_statements (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY,
                    symbol VARCHAR(20) NOT NULL,
                    period VARCHAR(20) NOT NULL,
                    revenue DECIMAL(20,2),
                    operating_profit DECIMAL(20,2),
                    net_profit DECIMAL(20,2),
                    gross_profit DECIMAL(20,2),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    UNIQUE KEY uk_symbol_period (symbol, period),
                    KEY idx_symbol (symbol),
                    KEY idx_period (period)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            "balance_sheets": """
                CREATE TABLE IF NOT EXISTS balance_sheets (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY,
                    symbol VARCHAR(20) NOT NULL,
                    period VARCHAR(20) NOT NULL,
                    total_assets DECIMAL(20,2),
                    total_liab DECIMAL(20,2),
                    total_equity DECIMAL(20,2),
                    current_assets DECIMAL(20,2),
                    current_liab DECIMAL(20,2),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    UNIQUE KEY uk_symbol_period (symbol, period),
                    KEY idx_symbol (symbol)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
        }

        # ClickHouse表结构 (WARM层)
        clickhouse_tables = {
            "financial_indicators": """
                CREATE TABLE IF NOT EXISTS financial_indicators (
                    symbol String,
                    period String,
                    roe Float64,
                    roa Float64,
                    gross_profit_margin Float64,
                    current_ratio Float64,
                    debt_to_equity Float64,
                    pe_ratio Float64,
                    pb_ratio Float64,
                    eps Float64,
                    created_at DateTime64(3) DEFAULT now64()
                ) ENGINE = MergeTree()
                PARTITION BY toYYYYMM(toDateTime(period))
                ORDER BY (symbol, period)
                SETTINGS index_granularity = 8192
            """
        }

        # 创建MySQL表
        if self.mysql_service:
            for table_name, create_sql in mysql_tables.items():
                await self.mysql_service.execute_sql(create_sql)
                self.logger.info(f"MySQL表创建完成: {table_name}")

        # 创建ClickHouse表
        if self.clickhouse_service:
            for table_name, create_sql in clickhouse_tables.items():
                await self.clickhouse_service.execute_sql(create_sql)
                self.logger.info(f"ClickHouse表创建完成: {table_name}")

    def _validate_financial_data(
        self, data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """验证财务指标数据"""
        validated = []
        for record in data:
            try:
                # 必需字段验证
                required_fields = ["symbol", "period", "roe", "roa"]
                for field in required_fields:
                    if field not in record:
                        raise ValueError(f"缺少必需字段: {field}")

                # 数值范围验证
                if record.get("roe", 0) < -100 or record.get("roe", 0) > 100:
                    self.logger.warning(
                        f"ROE数值异常: {record['symbol']}, ROE={record.get('roe')}"
                    )

                validated.append(record)

            except Exception as e:
                self.logger.warning(f"跳过无效财务数据: {record}, 错误: {e}")
                continue

        return validated

    def _validate_income_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """验证利润表数据"""
        validated = []
        for record in data:
            try:
                # 利润表关键字段验证
                if "revenue" in record and record["revenue"]:
                    # 收入必须为正数或0
                    revenue = float(record["revenue"])
                    if revenue < 0:
                        self.logger.warning(
                            f"营业收入为负值: {record['symbol']}, revenue={revenue}"
                        )

                validated.append(record)

            except Exception as e:
                self.logger.warning(f"跳过无效利润表数据: {record}, 错误: {e}")
                continue

        return validated

    async def _update_financial_cache(
        self, data: List[Dict[str, Any]], data_type: str
    ) -> None:
        """更新财务数据缓存"""
        if not self.cache_manager:
            return

        try:
            for record in data:
                cache_key = f"{data_type}:{record['symbol']}:{record['period']}"
                await self.cache_manager.set(
                    cache_key,
                    json.dumps(record, default=str),
                    ttl=self.cache_config.get(data_type, {}).get("ttl", 3600),
                )

            self.logger.debug(f"财务数据缓存更新完成: {len(data)}条")

        except Exception as e:
            self.logger.error(f"缓存更新失败: {e}")

    async def _get_from_cache(self, cache_key: str) -> Optional[List[Dict[str, Any]]]:
        """从缓存获取数据"""
        if not self.cache_manager:
            return None

        try:
            cached_value = await self.cache_manager.get(cache_key)
            if cached_value:
                return json.loads(cached_value)
            return None

        except Exception as e:
            self.logger.error(f"缓存读取失败: {e}")
            return None

    async def _set_cache(self, cache_key: str, data: Any, ttl: int) -> None:
        """设置缓存数据"""
        if not self.cache_manager:
            return

        try:
            await self.cache_manager.set(
                cache_key, json.dumps(data, default=str), ttl=ttl
            )
        except Exception as e:
            self.logger.error(f"缓存设置失败: {e}")

    def _build_financial_query(
        self, symbol: str, start_period: Optional[str], end_period: Optional[str]
    ) -> str:
        """构建财务指标查询SQL"""
        base_query = f"""
            SELECT *
            FROM financial_indicators 
            WHERE symbol = '{symbol}'
        """

        if start_period:
            base_query += f" AND period >= '{start_period}'"
        if end_period:
            base_query += f" AND period <= '{end_period}'"

        base_query += " ORDER BY period DESC"

        return base_query

    async def get_storage_stats(self) -> Dict[str, Any]:
        """获取存储统计信息"""
        try:
            stats = {"mysql_stats": {}, "clickhouse_stats": {}, "redis_stats": {}}

            # MySQL统计
            if self.mysql_service:
                stats["mysql_stats"] = await self.mysql_service.get_table_stats(
                    ["income_statements", "balance_sheets"]
                )

            # ClickHouse统计
            if self.clickhouse_service:
                stats["clickhouse_stats"] = (
                    await self.clickhouse_service.get_table_stats(
                        ["financial_indicators"]
                    )
                )

            # Redis统计
            if self.cache_manager:
                stats["redis_stats"] = await self.cache_manager.get_cache_stats()

            return stats

        except Exception as e:
            self.logger.error(f"获取存储统计失败: {e}")
            return {}

    async def cleanup_expired_data(self) -> Dict[str, Any]:
        """清理过期数据"""
        try:
            cleanup_stats = {
                "mysql_cleaned": 0,
                "clickhouse_cleaned": 0,
                "cache_cleaned": 0,
            }

            # 清理过期财务数据 (保留5年)
            cutoff_date = (datetime.now() - timedelta(days=1825)).strftime("%Y%m%d")

            # MySQL清理
            if self.mysql_service:
                mysql_result = await self.mysql_service.execute_sql(
                    f"DELETE FROM income_statements WHERE period < '{cutoff_date}'"
                )
                cleanup_stats["mysql_cleaned"] = mysql_result.get("affected_rows", 0)

            # ClickHouse清理
            if self.clickhouse_service:
                ch_result = await self.clickhouse_service.execute_sql(
                    f"ALTER TABLE financial_indicators DELETE WHERE period < '{cutoff_date}'"
                )
                cleanup_stats["clickhouse_cleaned"] = ch_result.get("affected_rows", 0)

            return cleanup_stats

        except Exception as e:
            self.logger.error(f"数据清理失败: {e}")
            return {}

    async def store_financial_data(
        self,
        table_name: str,
        data: "pd.DataFrame",
        storage_layers: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """通用财务数据存储（支持多层存储路由）

        - table_name: 目标表名（如 'top_list'、'stock_dividend'、'financial_indicators' 等）
        - data: pandas DataFrame，列名需与目标表字段匹配或可容忍的子集
        - storage_layers: ['mysql','clickhouse','redis'] 的子集，不传则根据策略推断
        """
        if data is None or getattr(data, "empty", True):
            return {"success": True, "stored": 0, "message": "empty dataset"}

        # 预处理与校验
        df: pd.DataFrame = data.copy()
        df = df.dropna(how="all")

        # 统一补充时间字段（若不存在）
        now = datetime.now()
        if "created_at" not in df.columns:
            df["created_at"] = now
        if "updated_at" not in df.columns:
            df["updated_at"] = now

        layers = storage_layers or []
        if not layers:
            # 基于简单策略选择存储层
            preferred = self.storage_strategy.get(table_name, None)
            if preferred == "WARM":
                layers = ["clickhouse"]
            else:
                layers = ["mysql"]

        stored = {"mysql": 0, "clickhouse": 0, "redis": 0}
        errors: List[str] = []

        # ClickHouse 批量写入
        if "clickhouse" in layers and self.clickhouse_service:
            try:
                records = df.to_dict(orient="records")
                await self.clickhouse_service.batch_insert(table=table_name, data=records)
                stored["clickhouse"] = len(records)
            except Exception as e:
                self.logger.error(f"ClickHouse写入失败[{table_name}]: {e}")
                errors.append(f"clickhouse:{e}")

        # MySQL 批量写入（以列映射直接INSERT，存在重复时由表约束控制）
        if "mysql" in layers and self.mysql_service:
            try:
                cols = list(df.columns)
                # 构造命名参数 SQL: INSERT INTO t (c1,c2) VALUES (:c1,:c2)
                cols_escaped = ", ".join([f"`{c}`" for c in cols])
                values_named = ", ".join([f":{c}" for c in cols])
                sql = f"INSERT INTO `{table_name}` ({cols_escaped}) VALUES ({values_named})"

                params_list = [
                    {c: (None if pd.isna(row[c]) else row[c]) for c in cols}
                    for _, row in df.iterrows()
                ]

                # 分批执行以控制事务大小
                batch_size = 1000
                total = 0
                for i in range(0, len(params_list), batch_size):
                    batch = params_list[i : i + batch_size]
                    affected = await self.mysql_service.execute_batch(sql, batch)
                    total += affected

                stored["mysql"] = total
            except Exception as e:
                self.logger.error(f"MySQL写入失败[{table_name}]: {e}")
                errors.append(f"mysql:{e}")

        # Redis 缓存（如需）
        if "redis" in layers and self.cache_manager:
            try:
                await self._set_cache(
                    cache_key=f"financial:{table_name}:last_update",
                    data={"rows": int(len(df)), "time": now.isoformat()},
                    ttl=self.cache_config.get("daily_basic", {}).get("ttl", 3600),
                )
                stored["redis"] = len(df)
            except Exception as e:
                self.logger.warning(f"Redis缓存更新失败[{table_name}]: {e}")

        return {
            "success": len(errors) == 0,
            "stored": sum(stored.values()),
            "by_layer": stored,
            "errors": errors,
        }
