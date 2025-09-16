#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
MySQL查询构建器
用于构建SQL查询语句和参数绑定

Author: Claude-Code
Created: 2025-09-04
Version: 1.0.0
"""

import logging
from typing import Any, Dict, List, Optional, Tuple, Union


class QueryBuilder:
    """MySQL查询构建器"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def build_select_query(self, query: Any) -> Tuple[str, Dict[str, Any]]:
        """构建SELECT查询"""
        try:
            if isinstance(query, dict):
                table = query.get("table", "default_table")
                fields = query.get("fields", "*")
                where = query.get("where", {})
                limit = query.get("limit")
                order_by = query.get("order_by")

                # 构建字段列表
                if isinstance(fields, list):
                    fields_str = ", ".join(fields)
                else:
                    fields_str = fields

                sql = f"SELECT {fields_str} FROM `{table}`"
                params = {}

                # 构建WHERE子句
                if where:
                    where_clauses = []
                    for key, value in where.items():
                        where_clauses.append(f"`{key}` = %({key})s")
                        params[key] = value
                    if where_clauses:
                        sql += " WHERE " + " AND ".join(where_clauses)

                # 构建ORDER BY子句
                if order_by:
                    if isinstance(order_by, str):
                        sql += f" ORDER BY {order_by}"
                    elif isinstance(order_by, dict):
                        field = order_by.get("field")
                        direction = order_by.get("direction", "ASC")
                        if field:
                            sql += f" ORDER BY `{field}` {direction}"

                # 构建LIMIT子句
                if limit:
                    sql += f" LIMIT {int(limit)}"

                return sql, params
            else:
                # 简单字符串查询
                return str(query), {}

        except Exception as e:
            self.logger.error(f"构建SELECT查询失败: {e}")
            return "SELECT 1", {}

    def build_insert_query(
        self, table: str, data: Dict[str, Any]
    ) -> Tuple[str, Dict[str, Any]]:
        """构建INSERT查询"""
        try:
            if not data:
                raise ValueError("插入数据不能为空")

            fields = list(data.keys())
            placeholders = [f"%({field})s" for field in fields]

            sql = f"INSERT INTO `{table}` ({', '.join(f'`{f}`' for f in fields)}) VALUES ({', '.join(placeholders)})"

            return sql, data

        except Exception as e:
            self.logger.error(f"构建INSERT查询失败: {e}")
            return "SELECT 1", {}

    def build_update_query(
        self, query: Any, data: Dict[str, Any]
    ) -> Tuple[str, Dict[str, Any]]:
        """构建UPDATE查询"""
        try:
            if isinstance(query, dict):
                table = query.get("table", "default_table")
                where = query.get("where", {})

                if not data:
                    raise ValueError("更新数据不能为空")

                # 构建SET子句
                set_clauses = []
                params = {}

                for key, value in data.items():
                    set_key = f"set_{key}"
                    set_clauses.append(f"`{key}` = %({set_key})s")
                    params[set_key] = value

                sql = f"UPDATE `{table}` SET {', '.join(set_clauses)}"

                # 构建WHERE子句
                if where:
                    where_clauses = []
                    for key, value in where.items():
                        where_key = f"where_{key}"
                        where_clauses.append(f"`{key}` = %({where_key})s")
                        params[where_key] = value

                    if where_clauses:
                        sql += " WHERE " + " AND ".join(where_clauses)

                return sql, params
            else:
                return "UPDATE default_table SET id = id", {}

        except Exception as e:
            self.logger.error(f"构建UPDATE查询失败: {e}")
            return "SELECT 1", {}

    def build_delete_query(self, query: Any) -> Tuple[str, Dict[str, Any]]:
        """构建DELETE查询"""
        try:
            if isinstance(query, dict):
                table = query.get("table", "default_table")
                where = query.get("where", {})

                sql = f"DELETE FROM `{table}`"
                params = {}

                # 构建WHERE子句
                if where:
                    where_clauses = []
                    for key, value in where.items():
                        where_clauses.append(f"`{key}` = %({key})s")
                        params[key] = value

                    if where_clauses:
                        sql += " WHERE " + " AND ".join(where_clauses)
                    else:
                        # 防止无条件删除
                        sql += " WHERE 1=0"
                else:
                    # 防止无条件删除
                    sql += " WHERE 1=0"

                return sql, params
            else:
                return "DELETE FROM default_table WHERE 1=0", {}

        except Exception as e:
            self.logger.error(f"构建DELETE查询失败: {e}")
            return "SELECT 1", {}

    def build_count_query(self, query: Any) -> Tuple[str, Dict[str, Any]]:
        """构建COUNT查询"""
        try:
            if isinstance(query, dict):
                table = query.get("table", "default_table")
                where = query.get("where", {})

                sql = f"SELECT COUNT(*) as count FROM `{table}`"
                params = {}

                # 构建WHERE子句
                if where:
                    where_clauses = []
                    for key, value in where.items():
                        where_clauses.append(f"`{key}` = %({key})s")
                        params[key] = value

                    if where_clauses:
                        sql += " WHERE " + " AND ".join(where_clauses)

                return sql, params
            else:
                return "SELECT COUNT(*) as count FROM default_table", {}

        except Exception as e:
            self.logger.error(f"构建COUNT查询失败: {e}")
            return "SELECT 1", {}


class SelectBuilder:
    """SELECT查询构建器"""

    def __init__(self, table: str):
        self.table = table
        self.fields = "*"
        self.where_clauses = []
        self.order_clauses = []
        self.limit_value = None

    def select(self, *fields):
        if fields:
            self.fields = ", ".join(f"`{f}`" for f in fields)
        return self

    def where(self, field: str, operator: str = "=", value: Any = None):
        if value is not None:
            self.where_clauses.append((field, operator, value))
        return self

    def order_by(self, field: str, direction: str = "ASC"):
        self.order_clauses.append((field, direction))
        return self

    def limit(self, limit: int):
        self.limit_value = limit
        return self

    def build(self) -> Tuple[str, Dict[str, Any]]:
        sql = f"SELECT {self.fields} FROM `{self.table}`"
        params = {}

        if self.where_clauses:
            where_parts = []
            for i, (field, op, value) in enumerate(self.where_clauses):
                param_key = f"param_{i}"
                where_parts.append(f"`{field}` {op} %({param_key})s")
                params[param_key] = value
            sql += " WHERE " + " AND ".join(where_parts)

        if self.order_clauses:
            order_parts = [
                f"`{field}` {direction}" for field, direction in self.order_clauses
            ]
            sql += " ORDER BY " + ", ".join(order_parts)

        if self.limit_value:
            sql += f" LIMIT {self.limit_value}"

        return sql, params


class InsertBuilder:
    """INSERT查询构建器"""

    def __init__(self, table: str):
        self.table = table
        self.data = {}

    def values(self, **kwargs):
        self.data.update(kwargs)
        return self

    def build(self) -> Tuple[str, Dict[str, Any]]:
        if not self.data:
            raise ValueError("插入数据不能为空")

        fields = list(self.data.keys())
        placeholders = [f"%({field})s" for field in fields]

        sql = f"INSERT INTO `{self.table}` ({', '.join(f'`{f}`' for f in fields)}) VALUES ({', '.join(placeholders)})"

        return sql, self.data


class UpdateBuilder:
    """UPDATE查询构建器"""

    def __init__(self, table: str):
        self.table = table
        self.set_data = {}
        self.where_clauses = []

    def set(self, **kwargs):
        self.set_data.update(kwargs)
        return self

    def where(self, field: str, operator: str = "=", value: Any = None):
        if value is not None:
            self.where_clauses.append((field, operator, value))
        return self

    def build(self) -> Tuple[str, Dict[str, Any]]:
        if not self.set_data:
            raise ValueError("更新数据不能为空")

        set_parts = []
        params = {}

        # SET子句
        for field, value in self.set_data.items():
            set_key = f"set_{field}"
            set_parts.append(f"`{field}` = %({set_key})s")
            params[set_key] = value

        sql = f"UPDATE `{self.table}` SET {', '.join(set_parts)}"

        # WHERE子句
        if self.where_clauses:
            where_parts = []
            for i, (field, op, value) in enumerate(self.where_clauses):
                param_key = f"where_{i}"
                where_parts.append(f"`{field}` {op} %({param_key})s")
                params[param_key] = value
            sql += " WHERE " + " AND ".join(where_parts)

        return sql, params


class DeleteBuilder:
    """DELETE查询构建器"""

    def __init__(self, table: str):
        self.table = table
        self.where_clauses = []

    def where(self, field: str, operator: str = "=", value: Any = None):
        if value is not None:
            self.where_clauses.append((field, operator, value))
        return self

    def build(self) -> Tuple[str, Dict[str, Any]]:
        sql = f"DELETE FROM `{self.table}`"
        params = {}

        if self.where_clauses:
            where_parts = []
            for i, (field, op, value) in enumerate(self.where_clauses):
                param_key = f"param_{i}"
                where_parts.append(f"`{field}` {op} %({param_key})s")
                params[param_key] = value
            sql += " WHERE " + " AND ".join(where_parts)
        else:
            # 防止无条件删除
            sql += " WHERE 1=0"

        return sql, params


class JoinBuilder:
    """JOIN查询构建器"""

    def __init__(self, table: str):
        self.main_table = table
        self.joins = []
        self.select_fields = ["*"]
        self.where_clauses = []
        self.order_clauses = []
        self.limit_value = None

    def select(self, *fields):
        if fields:
            self.select_fields = list(fields)
        return self

    def inner_join(self, table: str, on_condition: str):
        self.joins.append(("INNER JOIN", table, on_condition))
        return self

    def left_join(self, table: str, on_condition: str):
        self.joins.append(("LEFT JOIN", table, on_condition))
        return self

    def right_join(self, table: str, on_condition: str):
        self.joins.append(("RIGHT JOIN", table, on_condition))
        return self

    def where(self, condition: str, value: Any = None):
        if value is not None:
            self.where_clauses.append((condition, value))
        else:
            self.where_clauses.append((condition, None))
        return self

    def order_by(self, field: str, direction: str = "ASC"):
        self.order_clauses.append((field, direction))
        return self

    def limit(self, limit: int):
        self.limit_value = limit
        return self

    def build(self) -> Tuple[str, Dict[str, Any]]:
        # 构建SELECT子句
        fields_str = ", ".join(self.select_fields)
        sql = f"SELECT {fields_str} FROM `{self.main_table}`"
        params = {}

        # 添加JOIN子句
        for join_type, table, condition in self.joins:
            sql += f" {join_type} `{table}` ON {condition}"

        # 添加WHERE子句
        if self.where_clauses:
            where_parts = []
            param_counter = 0
            for condition, value in self.where_clauses:
                if value is not None:
                    param_key = f"param_{param_counter}"
                    where_parts.append(condition.replace("?", f"%({param_key})s"))
                    params[param_key] = value
                    param_counter += 1
                else:
                    where_parts.append(condition)

            if where_parts:
                sql += " WHERE " + " AND ".join(where_parts)

        # 添加ORDER BY子句
        if self.order_clauses:
            order_parts = [
                f"`{field}` {direction}" for field, direction in self.order_clauses
            ]
            sql += " ORDER BY " + ", ".join(order_parts)

        # 添加LIMIT子句
        if self.limit_value:
            sql += f" LIMIT {self.limit_value}"

        return sql, params


__all__ = [
    "QueryBuilder",
    "SelectBuilder",
    "InsertBuilder",
    "UpdateBuilder",
    "DeleteBuilder",
    "JoinBuilder",
]
