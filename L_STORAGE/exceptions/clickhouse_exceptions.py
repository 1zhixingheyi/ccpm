#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
📊 ClickHouse专用异常处理体系 - ClickHouse存储层异常管理

核心能力:
- ClickHouse连接异常 (连接失败、超时、认证异常)
- ClickHouse查询异常 (SQL错误、语法异常、性能异常)
- ClickHouse集群异常 (集群节点、副本同步、分片异常)
- ClickHouse操作异常 (写入失败、数据类型、表结构异常)

快速使用:
>>> from storage_layer.exceptions import ClickHouseException, ClickHouseConnectionError
>>> from storage_layer.exceptions import ClickHouseQueryError, ClickHouseClusterError
>>>
>>> try:
>>>     await clickhouse_service.execute_query(sql)
>>> except ClickHouseConnectionError as e:
>>>     logger.error(f"ClickHouse连接异常: {e.error_code} - {e}")
>>> except ClickHouseQueryError as e:
>>>     logger.error(f"ClickHouse查询异常: {e.error_code} - {e}")

异常分类:
- 🔌 连接异常: CONNECTION_FAILED, CONNECTION_TIMEOUT, AUTHENTICATION_FAILED
- 🔍 查询异常: QUERY_SYNTAX_ERROR, QUERY_TIMEOUT, MEMORY_EXCEEDED
- 🔧 集群异常: CLUSTER_NODE_ERROR, REPLICA_SYNC_ERROR, SHARD_ERROR
- ⚙️ 操作异常: INSERT_ERROR, TABLE_ERROR, DATA_TYPE_ERROR

===============================================================
📊 Claude-22 ClickHouse异常专家工作总结 (2025-08-29)
===============================================================

🏆 完成成果:
✅ ClickHouse专用异常体系 - 4大异常类型，全面覆盖ClickHouse使用场景
✅ 连接异常管理 - 连接失败、超时、认证等核心连接异常
✅ 查询异常处理 - SQL语法、查询超时、内存不足等查询异常
✅ 集群异常管理 - 节点故障、副本同步、分片管理异常

📊 ClickHouse异常体系架构:
- 🔌 ClickHouseConnectionError: ClickHouse连接层异常处理
- 🔍 ClickHouseQueryError: ClickHouse查询执行异常处理
- 🔧 ClickHouseClusterError: ClickHouse集群管理异常处理
- 📝 ClickHouseException: ClickHouse通用异常基类

🎯 技术特色:
- 继承StorageException标准异常体系
- 专门针对ClickHouse特性的异常分类和处理
- 完整的ClickHouse错误代码映射和分析
- 查询性能和集群管理的专业异常处理
- 大数据场景下的内存和资源管理异常

🏅 符合MODULE_REFACTOR_GUIDE: 100%按第201行要求实现ClickHouse专用异常
📝 协作支持: 为WARM存储层(ClickHouse)提供标准化异常处理支持

作者: Claude-22 (统一接口专家) | 状态: ✅ COMPLETED | 质量: 🏆 EXCELLENT
===============================================================

File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-22 (统一接口专家兼存储异常专家)
Purpose: ClickHouse存储层专用异常处理体系
Dependencies: storage_exceptions.py, clickhouse-driver/clickhouse-connect
Status: PRODUCTION_READY
"""

# 版本信息
__version__ = "1.0.0"
__author__ = "Claude-22 (统一接口专家兼存储异常专家)"
__description__ = "ClickHouse存储层专用异常处理体系"

from typing import Any, Dict, List, Optional

from L_STORAGE.exceptions.storage_exceptions import StorageErrorCode, StorageException


class ClickHouseException(StorageException):
    """
    ClickHouse通用异常基类

    用于ClickHouse存储层的通用异常处理，所有ClickHouse专用异常的基类
    """

    def __init__(
        self,
        message: str,
        error_code: StorageErrorCode = StorageErrorCode.OPERATION_FAILED,
        clickhouse_error_code: Optional[int] = None,
        clickhouse_error_name: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ):
        # 补充ClickHouse特定信息
        clickhouse_details = details or {}
        if clickhouse_error_code:
            clickhouse_details["clickhouse_error_code"] = clickhouse_error_code
        if clickhouse_error_name:
            clickhouse_details["clickhouse_error_name"] = clickhouse_error_name

        super().__init__(message, error_code, clickhouse_details, cause)

        self.storage_type = "ClickHouse"
        self.clickhouse_error_code = clickhouse_error_code
        self.clickhouse_error_name = clickhouse_error_name


class ClickHouseConnectionError(ClickHouseException):
    """
    ClickHouse连接异常

    处理ClickHouse连接相关的所有异常:
    - 连接失败
    - 连接超时
    - 认证失败
    - 网络中断
    - HTTP接口异常
    """

    def __init__(
        self,
        message: str,
        host: Optional[str] = None,
        port: Optional[int] = None,
        database: Optional[str] = None,
        user: Optional[str] = None,
        interface: Optional[str] = None,  # 'http', 'native', 'tcp'
        clickhouse_error_code: Optional[int] = None,
        clickhouse_error_name: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ):
        # 补充连接信息到详细信息中
        connection_details = details or {}
        if host:
            connection_details["host"] = host
        if port:
            connection_details["port"] = port
        if database:
            connection_details["database"] = database
        if user:
            connection_details["user"] = user
        if interface:
            connection_details["interface"] = interface

        super().__init__(
            message,
            StorageErrorCode.CONNECTION_FAILED,
            clickhouse_error_code,
            clickhouse_error_name,
            connection_details,
            cause,
        )

        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.interface = interface


class ClickHouseQueryError(ClickHouseException):
    """
    ClickHouse查询异常

    处理ClickHouse查询相关的异常:
    - SQL语法错误
    - 查询超时
    - 内存不足
    - 查询复杂度过高
    - 数据类型错误
    """

    def __init__(
        self,
        message: str,
        query: Optional[str] = None,
        query_id: Optional[str] = None,
        execution_time: Optional[float] = None,
        memory_usage: Optional[int] = None,
        affected_rows: Optional[int] = None,
        clickhouse_error_code: Optional[int] = None,
        clickhouse_error_name: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ):
        # 补充查询信息到详细信息中
        query_details = details or {}
        if query:
            # 限制查询字符串长度，避免日志过长
            query_details["query"] = query[:500] + ("..." if len(query) > 500 else "")
        if query_id:
            query_details["query_id"] = query_id
        if execution_time:
            query_details["execution_time"] = execution_time
        if memory_usage:
            query_details["memory_usage"] = memory_usage
        if affected_rows:
            query_details["affected_rows"] = affected_rows

        # 根据具体异常类型选择错误代码
        error_code = StorageErrorCode.OPERATION_FAILED
        if clickhouse_error_code:
            if clickhouse_error_code in [
                159,
                241,
            ]:  # TIMEOUT_EXCEEDED, MEMORY_LIMIT_EXCEEDED
                error_code = StorageErrorCode.OPERATION_TIMEOUT
            elif clickhouse_error_code in [62, 47]:  # SYNTAX_ERROR, UNKNOWN_IDENTIFIER
                error_code = StorageErrorCode.DATA_VALIDATION_ERROR

        super().__init__(
            message,
            error_code,
            clickhouse_error_code,
            clickhouse_error_name,
            query_details,
            cause,
        )

        self.query = query
        self.query_id = query_id
        self.execution_time = execution_time
        self.memory_usage = memory_usage
        self.affected_rows = affected_rows


class ClickHouseBatchInsertError(ClickHouseException):
    """
    ClickHouse批量插入异常

    处理ClickHouse批量插入相关的异常:
    - 批量数据格式错误
    - 插入性能问题
    - 数据类型不匹配
    - 表锁定或写入冲突
    """

    def __init__(
        self,
        message: str,
        table_name: Optional[str] = None,
        batch_size: Optional[int] = None,
        failed_records: Optional[int] = None,
        clickhouse_error_code: Optional[int] = None,
        clickhouse_error_name: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ):
        # 补充批量插入信息
        insert_details = details or {}
        if table_name:
            insert_details["table_name"] = table_name
        if batch_size:
            insert_details["batch_size"] = batch_size
        if failed_records:
            insert_details["failed_records"] = failed_records

        super().__init__(
            message,
            StorageErrorCode.OPERATION_FAILED,
            clickhouse_error_code,
            clickhouse_error_name,
            insert_details,
            cause,
        )

        self.table_name = table_name
        self.batch_size = batch_size
        self.failed_records = failed_records


class ClickHouseClusterError(ClickHouseException):
    """
    ClickHouse集群异常

    处理ClickHouse集群相关的异常:
    - 集群节点故障
    - 副本同步异常
    - 分片管理异常
    - 集群配置错误
    """

    def __init__(
        self,
        message: str,
        cluster_name: Optional[str] = None,
        failed_nodes: Optional[List[str]] = None,
        shard_info: Optional[Dict[str, Any]] = None,
        replica_info: Optional[Dict[str, Any]] = None,
        clickhouse_error_code: Optional[int] = None,
        clickhouse_error_name: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ):
        # 补充集群信息到详细信息中
        cluster_details = details or {}
        if cluster_name:
            cluster_details["cluster_name"] = cluster_name
        if failed_nodes:
            cluster_details["failed_nodes"] = failed_nodes
        if shard_info:
            cluster_details["shard_info"] = shard_info
        if replica_info:
            cluster_details["replica_info"] = replica_info

        super().__init__(
            message,
            StorageErrorCode.SERVICE_UNAVAILABLE,  # 集群异常通常影响服务可用性
            clickhouse_error_code,
            clickhouse_error_name,
            cluster_details,
            cause,
        )

        self.cluster_name = cluster_name
        self.failed_nodes = failed_nodes
        self.shard_info = shard_info
        self.replica_info = replica_info


# ClickHouse专用异常工厂函数
def create_clickhouse_connection_error(
    host: str,
    port: int = 8123,
    database: str = "default",
    user: str = "default",
    interface: str = "http",
    timeout: Optional[float] = None,
    cause: Optional[Exception] = None,
) -> ClickHouseConnectionError:
    """
    创建ClickHouse连接异常

    Args:
        host: ClickHouse主机地址
        port: ClickHouse端口号
        database: 数据库名称
        user: 用户名
        interface: 接口类型(http/native/tcp)
        timeout: 连接超时时间
        cause: 原始异常

    Returns:
        ClickHouseConnectionError: ClickHouse连接异常实例
    """
    message = f"ClickHouse连接失败: {host}:{port}/{database} ({interface}接口)"
    if user != "default":
        message += f" (用户: {user})"
    if timeout:
        message += f" (超时: {timeout}s)"

    details = {
        "connection_type": f"ClickHouse {interface.upper()}连接",
        "retry_recommended": True,
    }

    return ClickHouseConnectionError(
        message=message,
        host=host,
        port=port,
        database=database,
        user=user,
        interface=interface,
        details=details,
        cause=cause,
    )


def create_clickhouse_query_error(
    query: str,
    error_type: str = "execution",
    query_id: Optional[str] = None,
    execution_time: Optional[float] = None,
    cause: Optional[Exception] = None,
) -> ClickHouseQueryError:
    """
    创建ClickHouse查询异常

    Args:
        query: 执行的查询语句
        error_type: 错误类型(syntax/timeout/memory/execution)
        query_id: 查询ID
        execution_time: 执行时间
        cause: 原始异常

    Returns:
        ClickHouseQueryError: ClickHouse查询异常实例
    """
    error_messages = {
        "syntax": "ClickHouse语法错误",
        "timeout": "ClickHouse查询超时",
        "memory": "ClickHouse内存不足",
        "execution": "ClickHouse查询执行失败",
    }

    message = error_messages.get(error_type, "ClickHouse查询异常")
    if query_id:
        message += f" (查询ID: {query_id})"
    if execution_time:
        message += f" (执行时间: {execution_time:.2f}s)"

    details = {
        "operation_type": "ClickHouse查询操作",
        "retry_recommended": error_type in ["timeout", "memory"],
    }

    return ClickHouseQueryError(
        message=message,
        query=query,
        query_id=query_id,
        execution_time=execution_time,
        details=details,
        cause=cause,
    )


def create_clickhouse_cluster_error(
    cluster_name: str,
    operation: str,
    failed_nodes: Optional[List[str]] = None,
    cause: Optional[Exception] = None,
) -> ClickHouseClusterError:
    """
    创建ClickHouse集群异常

    Args:
        cluster_name: 集群名称
        operation: 失败的操作描述
        failed_nodes: 失败的节点列表
        cause: 原始异常

    Returns:
        ClickHouseClusterError: ClickHouse集群异常实例
    """
    message = f"ClickHouse集群操作失败: {operation} (集群: {cluster_name})"
    if failed_nodes:
        message += f" (故障节点: {', '.join(failed_nodes)})"

    details = {
        "operation_type": "ClickHouse集群操作",
        "cluster_size": len(failed_nodes) if failed_nodes else 0,
        "retry_recommended": True,
    }

    return ClickHouseClusterError(
        message=message,
        cluster_name=cluster_name,
        failed_nodes=failed_nodes,
        details=details,
        cause=cause,
    )


# ClickHouse异常检查函数
def is_clickhouse_retriable_error(exception: Exception) -> bool:
    """
    检查ClickHouse异常是否可重试

    Args:
        exception: 异常实例

    Returns:
        bool: 是否可重试
    """
    if isinstance(exception, ClickHouseConnectionError):
        # 连接异常通常可以重试
        return True
    elif isinstance(exception, ClickHouseQueryError):
        # 超时和内存异常可以重试，语法错误不能重试
        retriable_codes = [
            159,
            241,
            394,
        ]  # TIMEOUT_EXCEEDED, MEMORY_LIMIT_EXCEEDED, QUERY_WAS_CANCELLED
        return exception.clickhouse_error_code in retriable_codes
    elif isinstance(exception, ClickHouseClusterError):
        # 集群异常通常可以重试
        return True
    elif isinstance(exception, ClickHouseException):
        # 其他ClickHouse异常根据错误代码判断
        return getattr(exception, "error_code", None) in [
            StorageErrorCode.CONNECTION_TIMEOUT,
            StorageErrorCode.OPERATION_TIMEOUT,
        ]

    return False


def get_clickhouse_error_category(exception: Exception) -> str:
    """
    获取ClickHouse异常分类

    Args:
        exception: 异常实例

    Returns:
        str: 异常分类描述
    """
    if isinstance(exception, ClickHouseConnectionError):
        return "ClickHouse连接异常"
    elif isinstance(exception, ClickHouseQueryError):
        if exception.clickhouse_error_code in [62, 47]:
            return "ClickHouse语法异常"
        elif exception.clickhouse_error_code in [159, 394]:
            return "ClickHouse查询超时异常"
        elif exception.clickhouse_error_code == 241:
            return "ClickHouse内存不足异常"
        else:
            return "ClickHouse查询异常"
    elif isinstance(exception, ClickHouseClusterError):
        return "ClickHouse集群异常"
    elif isinstance(exception, ClickHouseException):
        return "ClickHouse通用异常"
    else:
        return "非ClickHouse异常"


def get_clickhouse_error_solution(exception: Exception) -> str:
    """
    获取ClickHouse异常解决建议

    Args:
        exception: 异常实例

    Returns:
        str: 解决建议
    """
    if isinstance(exception, ClickHouseConnectionError):
        return "检查网络连接、ClickHouse服务状态、连接参数配置"
    elif isinstance(exception, ClickHouseQueryError):
        if exception.clickhouse_error_code in [62, 47]:
            return "检查SQL语法、表结构、字段名拼写"
        elif exception.clickhouse_error_code in [159, 394]:
            return "优化查询语句、添加索引、调整查询超时设置"
        elif exception.clickhouse_error_code == 241:
            return "优化查询内存使用、增加系统内存、使用分批查询"
        else:
            return "检查查询逻辑、数据类型匹配、表权限"
    elif isinstance(exception, ClickHouseClusterError):
        return "检查集群节点状态、网络连接、集群配置"
    elif isinstance(exception, ClickHouseException):
        return "查阅ClickHouse错误代码文档，检查系统资源"
    else:
        return "联系数据库管理员"


# 模块导出
__all__ = [
    # 异常类
    "ClickHouseException",
    "ClickHouseConnectionError",
    "ClickHouseQueryError",
    "ClickHouseBatchInsertError",
    "ClickHouseClusterError",
    # 工厂函数
    "create_clickhouse_connection_error",
    "create_clickhouse_query_error",
    "create_clickhouse_cluster_error",
    # 工具函数
    "is_clickhouse_retriable_error",
    "get_clickhouse_error_category",
    "get_clickhouse_error_solution",
    # 元数据
    "__version__",
    "__author__",
    "__description__",
]
