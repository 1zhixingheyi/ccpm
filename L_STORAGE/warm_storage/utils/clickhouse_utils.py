#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (WARM存储层专用开发者)
Purpose: ClickHouse工具函数集合
Dependencies: clickhouse-driver, re, datetime
Status: Development

Description:
    ClickHouse操作相关的工具函数，包含查询优化、时间格式化、
    模式验证、性能监控等实用功能。

Change History:
- v1.0 (2025-08-28): 初始版本，实现ClickHouse工具函数
"""

import json
import logging
import re
import time
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple, Union

logger = logging.getLogger(__name__)


def format_clickhouse_time(dt: Union[datetime, str]) -> str:
    """
    格式化时间为ClickHouse格式

    Args:
        dt: datetime对象或时间字符串

    Returns:
        ClickHouse时间格式字符串
    """
    if isinstance(dt, str):
        # 尝试解析字符串时间
        try:
            dt = datetime.fromisoformat(dt.replace("Z", "+00:00"))
        except ValueError:
            # 尝试其他格式
            dt = datetime.strptime(dt, "%Y-%m-%d %H:%M:%S")

    # 转换为ClickHouse格式
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def optimize_query(sql: str) -> str:
    """
    优化ClickHouse查询SQL

    Args:
        sql: 原始SQL查询

    Returns:
        优化后的SQL查询
    """
    # 移除多余空格和换行
    optimized = re.sub(r"\s+", " ", sql.strip())

    # 添加PREWHERE优化
    if "WHERE" in optimized and "PREWHERE" not in optimized:
        # 查找过滤条件，优先使用分区键作为PREWHERE
        partition_conditions = []
        where_match = re.search(
            r"WHERE\s+(.+?)(?:\s+ORDER\s+BY|\s+GROUP\s+BY|\s+LIMIT|$)",
            optimized,
            re.IGNORECASE,
        )

        if where_match:
            conditions = where_match.group(1)

            # 识别分区键条件
            if "symbol" in conditions:
                symbol_condition = re.search(r"symbol\s*=\s*'[^']+'\s*", conditions)
                if symbol_condition:
                    partition_conditions.append(symbol_condition.group(0))

            if "timestamp" in conditions or "trade_date" in conditions:
                time_condition = re.search(
                    r"(timestamp|trade_date)\s*(>=|<=|=|BETWEEN)\s*'[^']+'\s*",
                    conditions,
                )
                if time_condition:
                    partition_conditions.append(time_condition.group(0))

        # 添加PREWHERE子句
        if partition_conditions:
            prewhere_clause = " AND ".join(partition_conditions)
            optimized = optimized.replace("WHERE", f"PREWHERE {prewhere_clause} WHERE")

    # 添加查询提示
    if "SELECT" in optimized and "SETTINGS" not in optimized:
        optimized += " SETTINGS optimize_read_in_order=1, max_threads=4"

    return optimized


def validate_schema(
    data: Dict[str, Any], expected_schema: Dict[str, type]
) -> Tuple[bool, List[str]]:
    """
    验证数据模式

    Args:
        data: 要验证的数据
        expected_schema: 期望的模式定义

    Returns:
        (是否有效, 错误列表)
    """
    errors = []

    # 检查必需字段
    for field, field_type in expected_schema.items():
        if field not in data:
            errors.append(f"缺少必需字段: {field}")
            continue

        # 检查字段类型
        value = data[field]
        if not isinstance(value, field_type) and value is not None:
            try:
                # 尝试类型转换
                if field_type == float:
                    float(value)
                elif field_type == int:
                    int(value)
                elif field_type == str:
                    str(value)
                elif field_type == Decimal:
                    Decimal(str(value))
            except (ValueError, TypeError):
                errors.append(
                    f"字段类型错误: {field}, 期望 {field_type.__name__}, 实际 {type(value).__name__}"
                )

    # 检查额外字段
    extra_fields = set(data.keys()) - set(expected_schema.keys())
    if extra_fields:
        logger.warning(f"发现额外字段: {extra_fields}")

    return len(errors) == 0, errors


def parse_clickhouse_type(type_string: str) -> Dict[str, Any]:
    """
    解析ClickHouse数据类型

    Args:
        type_string: ClickHouse类型字符串

    Returns:
        类型信息字典
    """
    type_info = {
        "base_type": None,
        "nullable": False,
        "precision": None,
        "scale": None,
        "array": False,
    }

    # 处理Nullable
    if type_string.startswith("Nullable("):
        type_info["nullable"] = True
        type_string = type_string[9:-1]  # 移除Nullable()

    # 处理Array
    if type_string.startswith("Array("):
        type_info["array"] = True
        type_string = type_string[6:-1]  # 移除Array()

    # 处理Decimal
    decimal_match = re.match(r"Decimal64?\((\d+),?\s*(\d+)?\)", type_string)
    if decimal_match:
        type_info["base_type"] = "Decimal"
        type_info["precision"] = int(decimal_match.group(1))
        if decimal_match.group(2):
            type_info["scale"] = int(decimal_match.group(2))

    # 处理其他基础类型
    elif type_string in ["String", "UInt64", "Int64", "Float64", "DateTime", "Date"]:
        type_info["base_type"] = type_string

    return type_info


def estimate_memory_usage(
    row_count: int, avg_row_size: int, compression_ratio: float = 0.3
) -> Dict[str, float]:
    """
    估算内存使用量

    Args:
        row_count: 行数
        avg_row_size: 平均行大小(字节)
        compression_ratio: 压缩比率

    Returns:
        内存使用估算信息
    """
    raw_size_bytes = row_count * avg_row_size
    compressed_size_bytes = raw_size_bytes * compression_ratio

    return {
        "raw_size_mb": raw_size_bytes / (1024 * 1024),
        "compressed_size_mb": compressed_size_bytes / (1024 * 1024),
        "estimated_memory_mb": compressed_size_bytes
        * 1.5
        / (1024 * 1024),  # 包含处理开销
        "row_count": row_count,
        "avg_row_size": avg_row_size,
        "compression_ratio": compression_ratio,
    }


def check_table_health(table_stats: Dict[str, Any]) -> Dict[str, Any]:
    """
    检查表健康状况

    Args:
        table_stats: 表统计信息

    Returns:
        健康状况报告
    """
    health_report = {"overall_health": "healthy", "issues": [], "recommendations": []}

    # 检查数据量
    row_count = table_stats.get("total_rows", 0)
    if row_count == 0:
        health_report["issues"].append("表中无数据")
        health_report["overall_health"] = "warning"

    # 检查分区数量
    partition_count = table_stats.get("partition_count", 0)
    if partition_count > 1000:
        health_report["issues"].append(f"分区过多: {partition_count}")
        health_report["recommendations"].append("考虑调整分区策略")
        health_report["overall_health"] = "warning"

    # 检查压缩率
    compressed_size = table_stats.get("compressed_size", 0)
    uncompressed_size = table_stats.get("uncompressed_size", 0)

    if uncompressed_size > 0:
        compression_ratio = compressed_size / uncompressed_size
        if compression_ratio > 0.8:
            health_report["issues"].append(f"压缩效果较差: {compression_ratio:.2f}")
            health_report["recommendations"].append("检查数据类型和压缩算法")

    # 检查更新频率
    last_modified = table_stats.get("last_modified")
    if last_modified:
        time_since_update = (datetime.now() - last_modified).total_seconds()
        if time_since_update > 86400:  # 24小时
            health_report["issues"].append("数据更新不及时")
            health_report["recommendations"].append("检查数据同步流程")

    # 确定总体健康状态
    if len(health_report["issues"]) > 3:
        health_report["overall_health"] = "unhealthy"
    elif len(health_report["issues"]) > 0:
        health_report["overall_health"] = "warning"

    return health_report


def generate_partition_key(timestamp: datetime, partition_type: str = "monthly") -> str:
    """
    生成分区键

    Args:
        timestamp: 时间戳
        partition_type: 分区类型 ('daily', 'monthly', 'yearly')

    Returns:
        分区键字符串
    """
    if partition_type == "daily":
        return timestamp.strftime("%Y-%m-%d")
    elif partition_type == "monthly":
        return timestamp.strftime("%Y-%m")
    elif partition_type == "yearly":
        return timestamp.strftime("%Y")
    else:
        raise ValueError(f"不支持的分区类型: {partition_type}")


def build_where_conditions(filters: Dict[str, Any]) -> str:
    """
    构建WHERE条件子句

    Args:
        filters: 过滤条件字典

    Returns:
        WHERE条件字符串
    """
    conditions = []

    for field, value in filters.items():
        if isinstance(value, (list, tuple)):
            # IN查询
            value_list = ", ".join(
                [f"'{v}'" if isinstance(v, str) else str(v) for v in value]
            )
            conditions.append(f"{field} IN ({value_list})")
        elif isinstance(value, dict):
            # 范围查询
            if "gte" in value:
                conditions.append(f"{field} >= {_format_value(value['gte'])}")
            if "lte" in value:
                conditions.append(f"{field} <= {_format_value(value['lte'])}")
            if "gt" in value:
                conditions.append(f"{field} > {_format_value(value['gt'])}")
            if "lt" in value:
                conditions.append(f"{field} < {_format_value(value['lt'])}")
        elif value is None:
            # NULL查询
            conditions.append(f"{field} IS NULL")
        else:
            # 等值查询
            conditions.append(f"{field} = {_format_value(value)}")

    return " AND ".join(conditions)


def _format_value(value: Any) -> str:
    """格式化查询值"""
    if isinstance(value, str):
        return f"'{value}'"
    elif isinstance(value, datetime):
        return f"'{format_clickhouse_time(value)}'"
    elif isinstance(value, Decimal):
        return str(float(value))
    else:
        return str(value)


def calculate_optimal_batch_size(
    table_name: str, avg_row_size: int, target_memory_mb: int = 100
) -> int:
    """
    计算最优批处理大小

    Args:
        table_name: 表名
        avg_row_size: 平均行大小(字节)
        target_memory_mb: 目标内存使用(MB)

    Returns:
        最优批处理大小
    """
    target_bytes = target_memory_mb * 1024 * 1024
    batch_size = int(target_bytes / avg_row_size)

    # 限制在合理范围内
    min_batch = 1000
    max_batch = 1000000

    return max(min_batch, min(batch_size, max_batch))


def validate_clickhouse_identifier(name: str) -> bool:
    """
    验证ClickHouse标识符

    Args:
        name: 标识符名称

    Returns:
        是否为有效标识符
    """
    # ClickHouse标识符规则
    pattern = r"^[a-zA-Z_][a-zA-Z0-9_]*$"
    return bool(re.match(pattern, name)) and len(name) <= 127


def escape_clickhouse_string(value: str) -> str:
    """
    转义ClickHouse字符串

    Args:
        value: 要转义的字符串

    Returns:
        转义后的字符串
    """
    # 转义特殊字符
    escaped = value.replace("'", "''")
    escaped = escaped.replace("\\", "\\\\")
    escaped = escaped.replace("\n", "\\n")
    escaped = escaped.replace("\r", "\\r")
    escaped = escaped.replace("\t", "\\t")

    return escaped


def parse_clickhouse_error(error_message: str) -> Dict[str, Any]:
    """
    解析ClickHouse错误信息

    Args:
        error_message: 错误消息

    Returns:
        结构化的错误信息
    """
    error_info = {
        "error_type": "unknown",
        "error_code": None,
        "table_name": None,
        "column_name": None,
        "suggestion": None,
    }

    # 连接错误
    if "Connection refused" in error_message or "timeout" in error_message.lower():
        error_info["error_type"] = "connection"
        error_info["suggestion"] = "检查ClickHouse服务状态和网络连接"

    # 语法错误
    elif "Syntax error" in error_message:
        error_info["error_type"] = "syntax"
        error_info["suggestion"] = "检查SQL语法"

    # 表不存在
    elif "Table" in error_message and "doesn't exist" in error_message:
        error_info["error_type"] = "table_not_found"
        table_match = re.search(r"Table\s+([^\s]+)\s+doesn't exist", error_message)
        if table_match:
            error_info["table_name"] = table_match.group(1)
        error_info["suggestion"] = "确认表名正确或创建相应表"

    # 列不存在
    elif "No such column" in error_message:
        error_info["error_type"] = "column_not_found"
        column_match = re.search(r"No such column\s+'([^']+)'", error_message)
        if column_match:
            error_info["column_name"] = column_match.group(1)
        error_info["suggestion"] = "检查列名是否正确"

    # 内存不足
    elif "Memory limit" in error_message:
        error_info["error_type"] = "memory_limit"
        error_info["suggestion"] = "减少查询数据量或增加内存限制"

    # 磁盘空间不足
    elif "No space left" in error_message:
        error_info["error_type"] = "disk_space"
        error_info["suggestion"] = "清理磁盘空间或归档旧数据"

    return error_info


def generate_clickhouse_schema(model_class) -> str:
    """
    根据Pydantic模型生成ClickHouse表结构

    Args:
        model_class: Pydantic模型类

    Returns:
        ClickHouse CREATE TABLE语句
    """
    if not hasattr(model_class, "model_fields"):
        raise ValueError("不是有效的Pydantic模型")

    columns = []

    for field_name, field_info in model_class.model_fields.items():
        # 获取字段类型
        field_type = field_info.annotation

        # 转换为ClickHouse类型
        ch_type = _python_type_to_clickhouse(field_type, field_info)

        # 处理注释
        comment = field_info.description or ""

        columns.append(f"    {field_name} {ch_type} COMMENT '{comment}'")

    # 获取表配置
    config = getattr(model_class, "Config", None)
    table_name = getattr(config, "table_name", model_class.__name__.lower())
    engine = getattr(config, "engine", "MergeTree")
    partition_by = getattr(config, "partition_by", None)
    order_by = getattr(config, "order_by", "(id)")

    # 构建CREATE TABLE语句
    columns_str = ",\n".join(columns)
    create_sql = f"""
CREATE TABLE IF NOT EXISTS {table_name} (
{columns_str}
) ENGINE = {engine}()
"""

    if partition_by:
        create_sql += f"\nPARTITION BY {partition_by}"

    create_sql += f"\nORDER BY {order_by}"

    return create_sql


def _python_type_to_clickhouse(python_type, field_info) -> str:
    """将Python类型转换为ClickHouse类型"""
    # 处理Union类型 (Optional)
    if hasattr(python_type, "__origin__") and python_type.__origin__ is Union:
        args = python_type.__args__
        if len(args) == 2 and type(None) in args:
            # Optional类型
            non_none_type = args[0] if args[1] is type(None) else args[1]
            base_type = _python_type_to_clickhouse(non_none_type, field_info)
            return f"Nullable({base_type})"

    # 基础类型转换
    if python_type == str:
        max_length = getattr(field_info, "max_length", None)
        if max_length and max_length <= 255:
            return f"FixedString({max_length})"
        return "String"
    elif python_type == int:
        return "Int64"
    elif python_type == float:
        return "Float64"
    elif python_type == bool:
        return "UInt8"
    elif python_type == datetime:
        return "DateTime"
    elif python_type == Decimal:
        # 根据字段信息确定精度
        max_digits = getattr(field_info, "max_digits", 18)
        decimal_places = getattr(field_info, "decimal_places", 4)
        return f"Decimal64({decimal_places})"
    else:
        return "String"  # 默认类型


def format_query_result(
    result: List[tuple], columns: List[str]
) -> List[Dict[str, Any]]:
    """
    格式化查询结果

    Args:
        result: 查询结果元组列表
        columns: 列名列表

    Returns:
        格式化后的字典列表
    """
    formatted = []

    for row in result:
        row_dict = {}
        for i, value in enumerate(row):
            if i < len(columns):
                column_name = columns[i]

                # 类型转换
                if isinstance(value, Decimal):
                    row_dict[column_name] = float(value)
                elif isinstance(value, datetime):
                    row_dict[column_name] = value.isoformat()
                else:
                    row_dict[column_name] = value

        formatted.append(row_dict)

    return formatted


def build_insert_values(data: List[Dict[str, Any]]) -> str:
    """
    构建INSERT VALUES子句

    Args:
        data: 要插入的数据列表

    Returns:
        VALUES子句字符串
    """
    if not data:
        return ""

    # 获取字段名
    fields = list(data[0].keys())

    # 构建值列表
    value_rows = []
    for row in data:
        values = []
        for field in fields:
            value = row.get(field)
            if value is None:
                values.append("NULL")
            elif isinstance(value, str):
                values.append(f"'{escape_clickhouse_string(value)}'")
            elif isinstance(value, datetime):
                values.append(f"'{format_clickhouse_time(value)}'")
            elif isinstance(value, (int, float, Decimal)):
                values.append(str(value))
            elif isinstance(value, bool):
                values.append("1" if value else "0")
            elif isinstance(value, (dict, list)):
                values.append(f"'{json.dumps(value)}'")
            else:
                values.append(f"'{str(value)}'")

        value_rows.append(f"({', '.join(values)})")

    return ",\n".join(value_rows)


def create_index_suggestions(
    table_stats: Dict[str, Any], query_patterns: List[str]
) -> List[str]:
    """
    根据查询模式建议索引

    Args:
        table_stats: 表统计信息
        query_patterns: 查询模式列表

    Returns:
        索引建议列表
    """
    suggestions = []

    # 分析查询模式
    common_where_fields = set()
    common_order_fields = set()

    for pattern in query_patterns:
        # 提取WHERE字段
        where_fields = re.findall(r"WHERE\s+.*?(\w+)\s*[=<>]", pattern, re.IGNORECASE)
        common_where_fields.update(where_fields)

        # 提取ORDER BY字段
        order_fields = re.findall(r"ORDER\s+BY\s+(\w+)", pattern, re.IGNORECASE)
        common_order_fields.update(order_fields)

    # 生成索引建议
    if common_where_fields:
        suggestions.append(
            f"考虑在常用过滤字段上创建索引: {', '.join(common_where_fields)}"
        )

    if common_order_fields:
        suggestions.append(
            f"考虑优化排序字段的ORDER BY: {', '.join(common_order_fields)}"
        )

    # 检查分区键优化
    row_count = table_stats.get("total_rows", 0)
    partition_count = table_stats.get("partition_count", 1)

    if row_count > 1000000 and partition_count < 10:
        suggestions.append("考虑增加分区以提升查询性能")

    return suggestions


# ===== 数据序列化和复杂对象处理工具函数 =====


def serialize_complex_object(obj: Any) -> bytes:
    """
    序列化复杂对象为字节数据

    Args:
        obj: 待序列化的对象

    Returns:
        序列化后的字节数据
    """
    try:
        # 首选msgpack序列化 (更高效)
        import msgpack

        return msgpack.packb(obj, use_bin_type=True)
    except (ImportError, Exception) as e:
        # 降级到pickle处理
        logger.warning(f"msgpack序列化失败，使用pickle降级处理: {e}")
        import pickle

        return pickle.dumps(obj)


def deserialize_complex_object(data: bytes) -> Any:
    """
    反序列化字节数据为对象

    Args:
        data: 序列化的字节数据

    Returns:
        反序列化的对象
    """
    try:
        # 首选msgpack反序列化
        import msgpack

        return msgpack.unpackb(data, raw=False)
    except (ImportError, Exception) as e:
        # 降级到pickle处理
        logger.warning(f"msgpack反序列化失败，使用pickle降级处理: {e}")
        import pickle

        return pickle.loads(data)


def safe_convert_numeric(
    value: Any, target_type: str = "float"
) -> Union[float, int, None]:
    """
    安全的数值类型转换

    Args:
        value: 待转换的值
        target_type: 目标类型 ('float', 'int')

    Returns:
        转换后的数值或None
    """
    if value is None or value == "":
        return None

    try:
        if target_type == "float":
            return float(value)
        elif target_type == "int":
            return int(float(value))  # 先转float再转int，处理"3.0"这种情况
        else:
            return value
    except (ValueError, TypeError) as e:
        logger.warning(f"数值转换失败: {value} -> {target_type}, 错误: {e}")
        return None


def batch_convert_types(
    data_list: List[Dict[str, Any]], type_mapping: Dict[str, str]
) -> List[Dict[str, Any]]:
    """
    批量转换数据类型

    Args:
        data_list: 数据列表
        type_mapping: 字段类型映射 {'field_name': 'target_type'}

    Returns:
        类型转换后的数据列表
    """
    converted_data = []

    for record in data_list:
        converted_record = record.copy()

        for field, target_type in type_mapping.items():
            if field in converted_record:
                if target_type in ("float", "int"):
                    converted_record[field] = safe_convert_numeric(
                        converted_record[field], target_type
                    )
                elif target_type == "datetime":
                    try:
                        if isinstance(converted_record[field], str):
                            converted_record[field] = datetime.fromisoformat(
                                converted_record[field].replace("Z", "+00:00")
                            )
                    except Exception:
                        converted_record[field] = None
                elif target_type == "string":
                    converted_record[field] = (
                        str(converted_record[field])
                        if converted_record[field] is not None
                        else ""
                    )

        converted_data.append(converted_record)

    return converted_data


__all__ = [
    "format_clickhouse_time",
    "optimize_query",
    "validate_schema",
    "parse_clickhouse_type",
    "estimate_memory_usage",
    "check_table_health",
    "generate_partition_key",
    "build_where_conditions",
    "escape_clickhouse_string",
    "parse_clickhouse_error",
    "generate_clickhouse_schema",
    "format_query_result",
    "build_insert_values",
    "calculate_optimal_batch_size",
    "validate_clickhouse_identifier",
    "create_index_suggestions",
    # 新增的序列化和数据处理工具函数
    "serialize_complex_object",
    "deserialize_complex_object",
    "safe_convert_numeric",
    "batch_convert_types",
]
