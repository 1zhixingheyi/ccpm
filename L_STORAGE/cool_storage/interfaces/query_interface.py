#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: query_interface.py
Author: Claude-03 (COOL Storage Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    COOL Storage查询接口定义，提供高级查询构建和执行接口。

    核心功能:
    - 查询构建器接口
    - 查询执行器接口
    - 复杂查询和聚合查询
    - 查询优化和缓存

Architecture:
    支持MySQL复杂查询，响应时间<500ms要求
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, AsyncIterator, Dict, List, Optional, Type, Union

from L_STORAGE.interfaces.storage_models import StorageResult


@dataclass
class QueryFilter:
    """查询过滤器"""

    field: str
    operator: str
    value: Any


@dataclass
class Query:
    """基础查询对象"""

    table: str
    fields: List[str] = None
    filters: List[QueryFilter] = None
    limit: Optional[int] = None
    offset: Optional[int] = None


@dataclass
class JoinClause:
    """连接子句"""

    table: str
    on_condition: str
    join_type: str = "INNER"


class JoinType(str, Enum):
    """JOIN类型枚举"""

    INNER = "INNER JOIN"
    LEFT = "LEFT JOIN"
    RIGHT = "RIGHT JOIN"
    FULL = "FULL OUTER JOIN"


class AggregateFunction(str, Enum):
    """聚合函数枚举"""

    COUNT = "COUNT"
    SUM = "SUM"
    AVG = "AVG"
    MIN = "MIN"
    MAX = "MAX"
    STD = "STD"
    VARIANCE = "VARIANCE"


@dataclass
class JoinClause:
    """JOIN子句定义"""

    table: str
    join_type: JoinType
    on_condition: str
    alias: Optional[str] = None


@dataclass
class AggregateClause:
    """聚合子句定义"""

    function: AggregateFunction
    field: str
    alias: Optional[str] = None
    distinct: bool = False

    def to_sql(self) -> str:
        """转换为SQL聚合函数"""
        distinct_str = "DISTINCT " if self.distinct else ""
        sql = f"{self.function}({distinct_str}{self.field})"
        return f"{sql} AS {self.alias}" if self.alias else sql


@dataclass
class ComplexQuery:
    """复杂查询对象"""

    base_table: str
    select_fields: List[str] = None
    filters: List[QueryFilter] = None
    joins: List[JoinClause] = None
    group_by: List[str] = None
    having: List[QueryFilter] = None
    order_by: List[str] = None
    limit: Optional[int] = None
    offset: Optional[int] = None
    aggregates: List[AggregateClause] = None

    def __post_init__(self):
        if self.select_fields is None:
            self.select_fields = ["*"]
        if self.filters is None:
            self.filters = []
        if self.joins is None:
            self.joins = []
        if self.group_by is None:
            self.group_by = []
        if self.having is None:
            self.having = []
        if self.order_by is None:
            self.order_by = []
        if self.aggregates is None:
            self.aggregates = []


@dataclass
class QueryExecutionPlan:
    """查询执行计划"""

    estimated_cost: float
    estimated_rows: int
    execution_time_estimate_ms: float
    indexes_used: List[str]
    plan_details: Dict[str, Any]


class IQueryBuilder(ABC):
    """查询构建器接口"""

    @abstractmethod
    def select(self, fields: List[str]) -> "IQueryBuilder":
        """选择字段"""
        pass

    @abstractmethod
    def from_table(self, table: str, alias: Optional[str] = None) -> "IQueryBuilder":
        """指定表"""
        pass

    @abstractmethod
    def where(self, field: str, operator: str, value: Any) -> "IQueryBuilder":
        """添加WHERE条件"""
        pass

    @abstractmethod
    def join(
        self,
        table: str,
        on_condition: str,
        join_type: JoinType = JoinType.INNER,
        alias: Optional[str] = None,
    ) -> "IQueryBuilder":
        """添加JOIN"""
        pass

    @abstractmethod
    def group_by(self, fields: List[str]) -> "IQueryBuilder":
        """添加GROUP BY"""
        pass

    @abstractmethod
    def having(self, field: str, operator: str, value: Any) -> "IQueryBuilder":
        """添加HAVING条件"""
        pass

    @abstractmethod
    def order_by(self, field: str, direction: str = "ASC") -> "IQueryBuilder":
        """添加ORDER BY"""
        pass

    @abstractmethod
    def limit(self, count: int, offset: int = 0) -> "IQueryBuilder":
        """添加LIMIT"""
        pass

    @abstractmethod
    def build(self) -> ComplexQuery:
        """构建查询对象"""
        pass

    @abstractmethod
    def to_sql(self) -> tuple[str, List[Any]]:
        """生成SQL语句和参数"""
        pass


class IQueryExecutor(ABC):
    """查询执行器接口"""

    @abstractmethod
    async def execute_query(
        self, query: Union[Query, ComplexQuery, str], params: Optional[List[Any]] = None
    ) -> List[Dict[str, Any]]:
        """执行查询"""
        pass

    @abstractmethod
    async def execute_scalar(
        self, query: Union[str, ComplexQuery], params: Optional[List[Any]] = None
    ) -> Any:
        """执行标量查询"""
        pass

    @abstractmethod
    async def execute_update(
        self, query: Union[str, ComplexQuery], params: Optional[List[Any]] = None
    ) -> int:
        """执行更新操作"""
        pass

    @abstractmethod
    async def execute_batch(self, query: str, params_list: List[List[Any]]) -> int:
        """批量执行"""
        pass

    @abstractmethod
    async def execute_transaction(self, operations: List[Dict[str, Any]]) -> List[Any]:
        """执行事务"""
        pass

    @abstractmethod
    async def explain_query(
        self, query: Union[str, ComplexQuery]
    ) -> QueryExecutionPlan:
        """分析查询执行计划"""
        pass

    @abstractmethod
    async def stream_query(
        self, query: Union[Query, ComplexQuery], batch_size: int = 1000
    ) -> AsyncIterator[List[Dict[str, Any]]]:
        """流式查询(大数据量)"""
        pass


class IQueryOptimizer(ABC):
    """查询优化器接口"""

    @abstractmethod
    async def analyze_query_performance(self, query: str) -> Dict[str, Any]:
        """分析查询性能"""
        pass

    @abstractmethod
    async def suggest_indexes(self, table: str, queries: List[str]) -> List[str]:
        """建议索引"""
        pass

    @abstractmethod
    async def optimize_query(self, query: str) -> str:
        """优化查询语句"""
        pass

    @abstractmethod
    async def get_slow_queries(self, threshold_ms: int = 1000) -> List[Dict[str, Any]]:
        """获取慢查询"""
        pass


class IConnectionPool(ABC):
    """连接池接口"""

    @abstractmethod
    async def acquire_connection(self) -> Any:
        """获取连接"""
        pass

    @abstractmethod
    async def release_connection(self, connection: Any) -> None:
        """释放连接"""
        pass

    @abstractmethod
    async def get_pool_statistics(self) -> Dict[str, Any]:
        """获取连接池统计信息"""
        pass

    @abstractmethod
    async def close_pool(self) -> None:
        """关闭连接池"""
        pass
