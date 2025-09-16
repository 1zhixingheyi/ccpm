#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (WARM存储层专用开发者)
Purpose: ClickHouse SQL生成器工具
Dependencies: typing, datetime, decimal
Status: Development

Description:
    ClickHouse SQL语句自动生成器，支持INSERT、SELECT、聚合查询、
    建表语句等的自动生成，确保SQL语法正确和性能优化。

Change History:
- v1.0 (2025-08-28): 初始版本，实现SQL生成器工具
"""

import json
import time
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union

from L_STORAGE.warm_storage.utils.clickhouse_utils import (
    build_where_conditions,
    escape_clickhouse_string,
    format_clickhouse_time,
)


def generate_insert_sql(
    table_name: str, data: List[Dict[str, Any]], on_duplicate: str = None
) -> str:
    """
    生成INSERT SQL语句

    Args:
        table_name: 表名
        data: 要插入的数据列表
        on_duplicate: 重复处理策略

    Returns:
        INSERT SQL语句
    """
    if not data:
        raise ValueError("插入数据不能为空")

    # 获取字段名
    fields = list(data[0].keys())
    fields_clause = ", ".join(fields)

    # 构建VALUES子句
    value_rows = []
    for row in data:
        values = []
        for field in fields:
            value = row.get(field)
            values.append(_format_insert_value(value))

        value_rows.append(f"({', '.join(values)})")

    values_clause = ",\n    ".join(value_rows)

    # 构建完整SQL
    sql = f"""
INSERT INTO {table_name} ({fields_clause})
VALUES 
    {values_clause}
"""

    return sql.strip()


def generate_analytics_sql(
    table: str,
    select_fields: List[str],
    group_by_fields: List[str] = None,
    where_conditions: Dict[str, Any] = None,
    order_by_fields: List[str] = None,
    limit: int = None,
) -> str:
    """
    生成分析查询SQL

    Args:
        table: 表名
        select_fields: 选择字段列表，支持聚合函数
        group_by_fields: 分组字段列表
        where_conditions: WHERE条件
        order_by_fields: 排序字段列表
        limit: 限制行数

    Returns:
        分析查询SQL
    """
    # 构建SELECT子句
    select_clause = ", ".join(select_fields)

    # 构建WHERE子句
    where_clause = ""
    if where_conditions:
        where_conditions_str = build_where_conditions(where_conditions)
        if where_conditions_str:
            where_clause = f"WHERE {where_conditions_str}"

    # 构建GROUP BY子句
    group_by_clause = ""
    if group_by_fields:
        group_by_clause = f"GROUP BY {', '.join(group_by_fields)}"

    # 构建ORDER BY子句
    order_by_clause = ""
    if order_by_fields:
        order_by_clause = f"ORDER BY {', '.join(order_by_fields)}"

    # 构建LIMIT子句
    limit_clause = ""
    if limit:
        limit_clause = f"LIMIT {limit}"

    # 组装完整SQL
    sql_parts = [f"SELECT {select_clause}", f"FROM {table}"]

    if where_clause:
        sql_parts.append(where_clause)
    if group_by_clause:
        sql_parts.append(group_by_clause)
    if order_by_clause:
        sql_parts.append(order_by_clause)
    if limit_clause:
        sql_parts.append(limit_clause)

    return "\n".join(sql_parts)


def generate_aggregation_sql(
    source_table: str, target_table: str, aggregation_config: Dict[str, Any]
) -> str:
    """
    生成聚合SQL语句

    Args:
        source_table: 源表名
        target_table: 目标表名
        aggregation_config: 聚合配置
            - group_by: 分组字段
            - aggregations: 聚合字段配置
            - filters: 过滤条件
            - time_range: 时间范围

    Returns:
        聚合SQL语句
    """
    group_by = aggregation_config.get("group_by", [])
    aggregations = aggregation_config.get("aggregations", {})
    filters = aggregation_config.get("filters", {})
    time_range = aggregation_config.get("time_range", {})

    # 构建选择字段
    select_fields = []

    # 分组字段
    select_fields.extend(group_by)

    # 聚合字段
    for field, agg_func in aggregations.items():
        if agg_func == "sum":
            select_fields.append(f"sum({field}) as {field}")
        elif agg_func == "avg":
            select_fields.append(f"avg({field}) as {field}")
        elif agg_func == "count":
            select_fields.append(f"count({field}) as {field}_count")
        elif agg_func == "max":
            select_fields.append(f"max({field}) as max_{field}")
        elif agg_func == "min":
            select_fields.append(f"min({field}) as min_{field}")
        elif agg_func == "first":
            select_fields.append(f"argMin({field}, timestamp) as first_{field}")
        elif agg_func == "last":
            select_fields.append(f"argMax({field}, timestamp) as last_{field}")

    # 添加创建时间
    select_fields.extend(["now() as created_at", "now() as updated_at"])

    # 构建WHERE条件
    where_conditions = {**filters}
    if time_range:
        if "start" in time_range:
            where_conditions["timestamp"] = {"gte": time_range["start"]}
        if "end" in time_range:
            if "timestamp" in where_conditions:
                where_conditions["timestamp"]["lte"] = time_range["end"]
            else:
                where_conditions["timestamp"] = {"lte": time_range["end"]}

    # 生成INSERT SELECT语句
    select_sql = generate_analytics_sql(
        table=source_table,
        select_fields=select_fields,
        group_by_fields=group_by,
        where_conditions=where_conditions,
    )

    fields_clause = ", ".join(select_fields)

    return f"""
INSERT INTO {target_table}
{select_sql}
"""


def generate_create_table_sql(
    table_name: str,
    columns: List[Dict[str, Any]],
    engine: str = "MergeTree",
    partition_by: str = None,
    order_by: str = None,
) -> str:
    """
    生成CREATE TABLE SQL语句

    Args:
        table_name: 表名
        columns: 列定义列表
        engine: 引擎类型
        partition_by: 分区键
        order_by: 排序键

    Returns:
        CREATE TABLE SQL语句
    """
    # 构建列定义
    column_definitions = []

    for col in columns:
        name = col["name"]
        data_type = col["type"]
        nullable = col.get("nullable", True)
        comment = col.get("comment", "")
        default = col.get("default")

        # 构建列定义
        col_def = f"{name} {data_type}"

        if not nullable:
            col_def = col_def.replace(data_type, f"Nullable({data_type})")

        if default is not None:
            col_def += f" DEFAULT {_format_default_value(default)}"

        if comment:
            col_def += f" COMMENT '{comment}'"

        column_definitions.append(f"    {col_def}")

    # 构建CREATE TABLE语句
    columns_str = ",\n".join(column_definitions)
    create_sql = f"""
CREATE TABLE IF NOT EXISTS {table_name} (
{columns_str}
) ENGINE = {engine}()
"""

    if partition_by:
        create_sql += f"\nPARTITION BY {partition_by}"

    if order_by:
        create_sql += f"\nORDER BY {order_by}"
    else:
        create_sql += "\nORDER BY tuple()"

    return create_sql.strip()


def generate_materialized_view_sql(
    view_name: str,
    source_query: str,
    engine: str = "SummingMergeTree",
    partition_by: str = None,
    order_by: str = None,
) -> str:
    """
    生成物化视图SQL

    Args:
        view_name: 视图名称
        source_query: 源查询SQL
        engine: 存储引擎
        partition_by: 分区键
        order_by: 排序键

    Returns:
        CREATE MATERIALIZED VIEW SQL
    """
    create_sql = f"""
CREATE MATERIALIZED VIEW IF NOT EXISTS {view_name}
ENGINE = {engine}()
"""

    if partition_by:
        create_sql += f"\nPARTITION BY {partition_by}"

    if order_by:
        create_sql += f"\nORDER BY {order_by}"

    create_sql += f"\nAS\n{source_query}"

    return create_sql


def generate_daily_aggregation_sql(source_table: str = "market_data") -> str:
    """生成日级聚合SQL"""
    return f"""
SELECT 
    symbol,
    toDate(timestamp) as trade_date,
    argMin(open_price, timestamp) as open_price,
    max(high_price) as high_price,
    min(low_price) as low_price,
    argMax(close_price, timestamp) as close_price,
    sum(volume) as volume,
    sum(amount) as amount,
    count() as trade_count,
    avg(close_price * volume) / avg(volume) as vwap,
    (argMax(close_price, timestamp) - argMin(open_price, timestamp)) / argMin(open_price, timestamp) * 100 as price_change_pct,
    now() as created_at,
    now() as updated_at
FROM {source_table}
WHERE toDate(timestamp) = :target_date
GROUP BY symbol, toDate(timestamp)
"""


def generate_weekly_aggregation_sql(source_table: str = "daily_aggregation") -> str:
    """生成周级聚合SQL"""
    return f"""
SELECT
    symbol,
    toStartOfWeek(trade_date) as week_start,
    addDays(toStartOfWeek(trade_date), 6) as week_end,
    toYear(trade_date) as year,
    toWeek(trade_date) as week_number,
    argMin(open_price, trade_date) as week_open,
    max(high_price) as week_high,
    min(low_price) as week_low,
    argMax(close_price, trade_date) as week_close,
    sum(volume) as total_volume,
    sum(amount) as total_amount,
    avg(volume) as avg_daily_volume,
    count(DISTINCT trade_date) as trading_days,
    now() as created_at,
    now() as updated_at
FROM {source_table}
WHERE toStartOfWeek(trade_date) = :target_week
GROUP BY symbol, toStartOfWeek(trade_date)
"""


def generate_monthly_aggregation_sql(source_table: str = "weekly_aggregation") -> str:
    """生成月级聚合SQL"""
    return f"""
SELECT
    symbol,
    toYear(week_start) as year,
    toMonth(week_start) as month,
    toStartOfMonth(week_start) as month_start,
    toLastDayOfMonth(toStartOfMonth(week_start)) as month_end,
    argMin(week_open, week_start) as month_open,
    max(week_high) as month_high,
    min(week_low) as month_low,
    argMax(week_close, week_end) as month_close,
    sum(total_volume) as total_volume,
    sum(total_amount) as total_amount,
    avg(avg_daily_volume) as avg_daily_volume,
    sum(trading_days) as trading_days,
    now() as created_at,
    now() as updated_at
FROM {source_table}
WHERE toStartOfMonth(week_start) = :target_month
GROUP BY symbol, toYear(week_start), toMonth(week_start)
"""


def generate_technical_indicators_sql(
    symbol: str, start_date: datetime, end_date: datetime
) -> str:
    """生成技术指标计算SQL"""
    return f"""
SELECT
    symbol,
    timestamp,
    close_price,
    
    -- 移动平均线
    avg(close_price) OVER (ORDER BY timestamp ROWS 4 PRECEDING) as ma5,
    avg(close_price) OVER (ORDER BY timestamp ROWS 9 PRECEDING) as ma10,
    avg(close_price) OVER (ORDER BY timestamp ROWS 19 PRECEDING) as ma20,
    avg(close_price) OVER (ORDER BY timestamp ROWS 59 PRECEDING) as ma60,
    
    -- EMA指数移动平均
    exponentialMovingAverage(12)(close_price) OVER (ORDER BY timestamp) as ema12,
    exponentialMovingAverage(26)(close_price) OVER (ORDER BY timestamp) as ema26,
    
    -- RSI相对强弱指数 (简化计算)
    100 - 100 / (1 + 
        avg(CASE WHEN close_price > lag(close_price) OVER (ORDER BY timestamp) 
            THEN close_price - lag(close_price) OVER (ORDER BY timestamp) ELSE 0 END) 
            OVER (ORDER BY timestamp ROWS 13 PRECEDING) /
        avg(CASE WHEN close_price < lag(close_price) OVER (ORDER BY timestamp) 
            THEN lag(close_price) OVER (ORDER BY timestamp) - close_price ELSE 0 END) 
            OVER (ORDER BY timestamp ROWS 13 PRECEDING)
    ) as rsi14,
    
    -- 布林带
    avg(close_price) OVER (ORDER BY timestamp ROWS 19 PRECEDING) as boll_middle,
    avg(close_price) OVER (ORDER BY timestamp ROWS 19 PRECEDING) + 
        2 * stddevPop(close_price) OVER (ORDER BY timestamp ROWS 19 PRECEDING) as boll_upper,
    avg(close_price) OVER (ORDER BY timestamp ROWS 19 PRECEDING) - 
        2 * stddevPop(close_price) OVER (ORDER BY timestamp ROWS 19 PRECEDING) as boll_lower,
    
    -- 成交量指标
    volume,
    avg(volume) OVER (ORDER BY timestamp ROWS 19 PRECEDING) as volume_ma20,
    volume / avg(volume) OVER (ORDER BY timestamp ROWS 19 PRECEDING) as volume_ratio
    
FROM market_data
WHERE symbol = '{symbol}'
AND timestamp BETWEEN '{format_clickhouse_time(start_date)}' AND '{format_clickhouse_time(end_date)}'
ORDER BY timestamp
"""


def generate_correlation_matrix_sql(
    symbols: List[str], start_date: datetime, end_date: datetime
) -> str:
    """生成相关性矩阵计算SQL"""
    symbol_list = "','".join(symbols)

    return f"""
SELECT 
    s1.symbol as symbol1,
    s2.symbol as symbol2,
    corr(s1.close_price, s2.close_price) as correlation
FROM (
    SELECT symbol, timestamp, close_price
    FROM market_data
    WHERE symbol IN ('{symbol_list}')
    AND timestamp BETWEEN '{format_clickhouse_time(start_date)}' AND '{format_clickhouse_time(end_date)}'
) s1
INNER JOIN (
    SELECT symbol, timestamp, close_price
    FROM market_data
    WHERE symbol IN ('{symbol_list}')
    AND timestamp BETWEEN '{format_clickhouse_time(start_date)}' AND '{format_clickhouse_time(end_date)}'
) s2 ON s1.timestamp = s2.timestamp
GROUP BY s1.symbol, s2.symbol
ORDER BY s1.symbol, s2.symbol
"""


def generate_performance_analysis_sql(
    strategy_id: str, start_date: datetime, end_date: datetime
) -> str:
    """生成绩效分析SQL"""
    return f"""
SELECT 
    strategy_id,
    count() as total_trades,
    sum(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) / count() as win_rate,
    sum(pnl) as total_pnl,
    avg(pnl) as avg_pnl,
    stddev(pnl) as pnl_volatility,
    sum(CASE WHEN pnl > 0 THEN pnl ELSE 0 END) / 
        abs(sum(CASE WHEN pnl < 0 THEN pnl ELSE 0 END)) as profit_loss_ratio,
    
    -- 收益率计算
    sum(pnl) / first_value(portfolio_value) OVER (ORDER BY trade_time) as total_return,
    
    -- 最大回撤计算 (简化)
    min(pnl) as worst_trade,
    max(pnl) as best_trade,
    
    -- 交易频率
    count() / dateDiff('day', min(trade_time), max(trade_time)) as trade_frequency
    
FROM trade_data
WHERE strategy_id = '{strategy_id}'
AND trade_time BETWEEN '{format_clickhouse_time(start_date)}' AND '{format_clickhouse_time(end_date)}'
AND status = 'filled'
GROUP BY strategy_id
"""


def generate_risk_analysis_sql(symbol: str, period_days: int = 252) -> str:
    """生成风险分析SQL"""
    return f"""
SELECT 
    symbol,
    
    -- 波动率计算
    stddev(daily_return) * sqrt(252) as annualized_volatility,
    stddev(daily_return) as daily_volatility,
    
    -- VaR计算 (5%和1%分位数)
    quantile(0.05)(daily_return) as var_95,
    quantile(0.01)(daily_return) as var_99,
    
    -- 收益率统计
    avg(daily_return) as avg_daily_return,
    avg(daily_return) * 252 as annualized_return,
    
    -- 偏度和峰度
    skewness(daily_return) as skewness,
    kurtosis(daily_return) as kurtosis,
    
    -- 最大回撤 (简化计算)
    min(daily_return) as worst_daily_return,
    max(daily_return) as best_daily_return
    
FROM (
    SELECT 
        symbol,
        timestamp,
        close_price / lag(close_price) OVER (ORDER BY timestamp) - 1 as daily_return
    FROM market_data
    WHERE symbol = '{symbol}'
    AND timestamp >= subtractDays(now(), {period_days})
    ORDER BY timestamp
)
WHERE daily_return IS NOT NULL
GROUP BY symbol
"""


def generate_sector_analysis_sql(sector_code: str, analysis_date: date = None) -> str:
    """生成行业分析SQL"""
    if not analysis_date:
        analysis_date = datetime.now().date()

    return f"""
SELECT 
    '{sector_code}' as sector_code,
    count(DISTINCT symbol) as stock_count,
    sum(market_cap) as total_market_cap,
    avg(market_cap) as avg_market_cap,
    
    -- 价格表现
    avg((close_price - pre_close) / pre_close * 100) as avg_return,
    median((close_price - pre_close) / pre_close * 100) as median_return,
    stddev((close_price - pre_close) / pre_close * 100) as sector_volatility,
    
    -- 成交统计
    sum(volume) as total_volume,
    sum(amount) as total_amount,
    avg(turnover_rate) as avg_turnover_rate,
    
    -- 资金流向
    sum(net_inflow) as sector_net_inflow,
    avg(institution_buy_ratio) as avg_institution_ratio,
    
    -- 估值指标
    avg(pe_ratio) as avg_pe_ratio,
    avg(pb_ratio) as avg_pb_ratio,
    
    now() as analysis_time
    
FROM market_data m
INNER JOIN stock_info s ON m.symbol = s.symbol
WHERE s.sector_code = '{sector_code}'
AND toDate(m.timestamp) = '{analysis_date}'
"""


def _format_insert_value(value: Any) -> str:
    """格式化插入值"""
    if value is None:
        return "NULL"
    elif isinstance(value, str):
        return f"'{escape_clickhouse_string(value)}'"
    elif isinstance(value, datetime):
        return f"'{format_clickhouse_time(value)}'"
    elif isinstance(value, date):
        return f"'{value.isoformat()}'"
    elif isinstance(value, (int, float)):
        return str(value)
    elif isinstance(value, Decimal):
        return str(float(value))
    elif isinstance(value, bool):
        return "1" if value else "0"
    elif isinstance(value, (dict, list)):
        return f"'{json.dumps(value, ensure_ascii=False)}'"
    else:
        return f"'{str(value)}'"


def _format_default_value(value: Any) -> str:
    """格式化默认值"""
    if isinstance(value, str):
        if value.lower() in ["now()", "today()", "yesterday()"]:
            return value
        else:
            return f"'{value}'"
    elif isinstance(value, (int, float)):
        return str(value)
    elif isinstance(value, bool):
        return "1" if value else "0"
    else:
        return f"'{str(value)}'"


# 预定义的SQL模板
SQL_TEMPLATES = {
    "market_data_create": """
    CREATE TABLE IF NOT EXISTS market_data (
        id String,
        symbol String,
        name String DEFAULT '',
        open_price Decimal64(3),
        high_price Decimal64(3),
        low_price Decimal64(3),
        close_price Decimal64(3),
        pre_close Decimal64(3),
        volume UInt64,
        amount Decimal64(2),
        change_amount Decimal64(3),
        change_rate Float64,
        turnover_rate Nullable(Float64),
        trade_date DateTime,
        data_type String,
        partition_key String,
        order_key String,
        data_source String DEFAULT 'unknown',
        data_quality Float64 DEFAULT 1.0,
        is_validated UInt8 DEFAULT 0,
        timestamp DateTime DEFAULT now(),
        created_at DateTime DEFAULT now(),
        updated_at Nullable(DateTime)
    ) ENGINE = ReplacingMergeTree(created_at)
    PARTITION BY partition_key
    ORDER BY (symbol, trade_date)
    """,
    "trade_data_create": """
    CREATE TABLE IF NOT EXISTS trade_data (
        id String,
        trade_id String,
        order_id String,
        strategy_id String,
        account_id String,
        symbol String,
        side String,
        order_type String,
        price Decimal64(3),
        quantity UInt32,
        filled_quantity UInt32,
        amount Decimal64(2),
        commission Decimal64(3) DEFAULT 0,
        stamp_duty Decimal64(3) DEFAULT 0,
        transfer_fee Decimal64(3) DEFAULT 0,
        trade_time DateTime,
        order_time DateTime,
        status String,
        remark String DEFAULT '',
        pnl Nullable(Decimal64(2)),
        return_rate Nullable(Float64),
        timestamp DateTime DEFAULT now(),
        created_at DateTime DEFAULT now(),
        updated_at Nullable(DateTime)
    ) ENGINE = MergeTree()
    PARTITION BY toYYYYMM(trade_time)
    ORDER BY (symbol, trade_time)
    """,
}


def get_sql_template(template_name: str, **kwargs) -> str:
    """
    获取SQL模板并替换参数

    Args:
        template_name: 模板名称
        **kwargs: 模板参数

    Returns:
        填充后的SQL语句
    """
    template = SQL_TEMPLATES.get(template_name)
    if not template:
        raise ValueError(f"未找到SQL模板: {template_name}")

    # 简单的参数替换
    for key, value in kwargs.items():
        placeholder = f"{{{key}}}"
        template = template.replace(placeholder, str(value))

    return template.strip()


__all__ = [
    "generate_insert_sql",
    "generate_analytics_sql",
    "generate_aggregation_sql",
    "generate_create_table_sql",
    "generate_materialized_view_sql",
    "generate_daily_aggregation_sql",
    "generate_weekly_aggregation_sql",
    "generate_monthly_aggregation_sql",
    "generate_technical_indicators_sql",
    "generate_correlation_matrix_sql",
    "generate_performance_analysis_sql",
    "generate_risk_analysis_sql",
    "generate_sector_analysis_sql",
    "get_sql_template",
    "SQL_TEMPLATES",
]
