#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-02 (兼职Claude-22统一接口专家)
Purpose: 存储层统一异常定义 - 标准化异常处理
Dependencies: typing, enum
Status: Production

Description:
    定义存储层的统一异常体系，包括基础异常、连接异常、操作异常等，
    确保四层存储的异常处理一致性和可追踪性。

Change History:
- v1.0 (2025-08-29): 初始版本，统一异常定义
"""

from enum import Enum
from typing import Any, Dict, List, Optional


class StorageErrorCode(Enum):
    """
    存储错误代码枚举

    定义标准化的错误代码，用于精确识别和处理不同类型的存储异常。
    """

    # 连接相关错误 (1000-1099)
    CONNECTION_FAILED = "ST1001"  # 连接失败
    CONNECTION_TIMEOUT = "ST1002"  # 连接超时
    CONNECTION_REFUSED = "ST1003"  # 连接被拒绝
    CONNECTION_LOST = "ST1004"  # 连接丢失
    CONNECTION_POOL_EXHAUSTED = "ST1005"  # 连接池耗尽
    AUTHENTICATION_FAILED = "ST1006"  # 认证失败

    # 操作相关错误 (1100-1199)
    OPERATION_TIMEOUT = "ST1101"  # 操作超时
    OPERATION_CANCELLED = "ST1102"  # 操作取消
    OPERATION_NOT_SUPPORTED = "ST1103"  # 操作不支持
    OPERATION_FAILED = "ST1104"  # 操作失败
    BATCH_OPERATION_FAILED = "ST1105"  # 批量操作失败
    TRANSACTION_FAILED = "ST1106"  # 事务失败
    DEADLOCK_DETECTED = "ST1107"  # 检测到死锁

    # 数据相关错误 (1200-1299)
    DATA_VALIDATION_ERROR = "ST1201"  # 数据验证错误
    DATA_TYPE_ERROR = "ST1202"  # 数据类型错误
    DATA_SIZE_EXCEEDED = "ST1203"  # 数据大小超限
    DATA_NOT_FOUND = "ST1204"  # 数据未找到
    DATA_CORRUPTED = "ST1205"  # 数据损坏
    DUPLICATE_KEY_ERROR = "ST1206"  # 重复键错误
    CONSTRAINT_VIOLATION = "ST1207"  # 约束违反

    # 配置相关错误 (1300-1399)
    INVALID_CONFIGURATION = "ST1301"  # 无效配置
    MISSING_CONFIGURATION = "ST1302"  # 缺少配置
    CONFIGURATION_ERROR = "ST1303"  # 配置错误

    # 资源相关错误 (1400-1499)
    INSUFFICIENT_MEMORY = "ST1401"  # 内存不足
    INSUFFICIENT_DISK_SPACE = "ST1402"  # 磁盘空间不足
    RESOURCE_EXHAUSTED = "ST1403"  # 资源耗尽
    QUOTA_EXCEEDED = "ST1404"  # 配额超限

    # 权限相关错误 (1500-1599)
    ACCESS_DENIED = "ST1501"  # 访问被拒绝
    INSUFFICIENT_PRIVILEGES = "ST1502"  # 权限不足

    # 系统相关错误 (1600-1699)
    INTERNAL_ERROR = "ST1601"  # 内部错误
    SERVICE_UNAVAILABLE = "ST1602"  # 服务不可用
    MAINTENANCE_MODE = "ST1603"  # 维护模式
    VERSION_MISMATCH = "ST1604"  # 版本不匹配

    @property
    def category(self) -> str:
        """错误类别"""
        code_num = int(self.value[2:])
        if 1000 <= code_num < 1100:
            return "CONNECTION"
        elif 1100 <= code_num < 1200:
            return "OPERATION"
        elif 1200 <= code_num < 1300:
            return "DATA"
        elif 1300 <= code_num < 1400:
            return "CONFIGURATION"
        elif 1400 <= code_num < 1500:
            return "RESOURCE"
        elif 1500 <= code_num < 1600:
            return "PERMISSION"
        else:
            return "SYSTEM"

    @property
    def is_retriable(self) -> bool:
        """是否可重试"""
        retriable_codes = {
            self.CONNECTION_TIMEOUT,
            self.CONNECTION_LOST,
            self.OPERATION_TIMEOUT,
            self.OPERATION_CANCELLED,
            self.CONNECTION_POOL_EXHAUSTED,
            self.SERVICE_UNAVAILABLE,
            self.RESOURCE_EXHAUSTED,
            self.DEADLOCK_DETECTED,
        }
        return self in retriable_codes


class StorageException(Exception):
    """
    存储异常基类 - 所有存储异常的基础

    📖 功能说明:
        存储层异常的基础类，提供统一的异常接口和属性，
        包括错误代码、错误消息、上下文信息等。

    💡 使用场景:
        - 作为所有存储异常的基类
        - 提供统一的异常处理接口
        - 支持异常链和上下文传递
        - 便于异常分类和处理策略制定

    Example:
        >>> try:
        ...     # 存储操作
        ...     pass
        ... except StorageException as e:
        ...     logger.error(f"存储异常: {e.error_code} - {e}")
        ...     if e.is_retriable:
        ...         # 重试逻辑
        ...         pass
    """

    def __init__(
        self,
        message: str,
        error_code: Optional[StorageErrorCode] = None,
        details: Optional[Dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ):
        """
        初始化存储异常

        Args:
            message: 错误消息
            error_code: 错误代码
            details: 异常详细信息
            cause: 原始异常
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code or StorageErrorCode.INTERNAL_ERROR
        self.details = details or {}
        self.cause = cause

        # 自动设置异常链
        if cause:
            self.__cause__ = cause

    @property
    def error_category(self) -> str:
        """错误类别"""
        return self.error_code.category

    @property
    def is_retriable(self) -> bool:
        """是否可重试"""
        return self.error_code.is_retriable

    def add_detail(self, key: str, value: Any) -> None:
        """添加详细信息"""
        self.details[key] = value

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "error_code": self.error_code.value,
            "error_category": self.error_category,
            "message": self.message,
            "is_retriable": self.is_retriable,
            "details": self.details,
            "cause": str(self.cause) if self.cause else None,
        }

    def __str__(self) -> str:
        return f"[{self.error_code.value}] {self.message}"

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"error_code={self.error_code.value}, "
            f"message='{self.message}'"
            f")"
        )


class StorageConnectionError(StorageException):
    """
    存储连接异常 - 连接相关错误

    📖 功能说明:
        处理与存储服务连接相关的异常，包括连接失败、
        连接超时、认证失败等问题。

    💡 常见场景:
        - 数据库服务器不可达
        - 网络连接超时
        - 认证凭据错误
        - 连接池资源耗尽
    """

    def __init__(
        self,
        message: str,
        error_code: StorageErrorCode = StorageErrorCode.CONNECTION_FAILED,
        host: Optional[str] = None,
        port: Optional[int] = None,
        database: Optional[str] = None,
        cause: Optional[Exception] = None,
    ):
        details = {}
        if host:
            details["host"] = host
        if port:
            details["port"] = port
        if database:
            details["database"] = database

        super().__init__(message, error_code, details, cause)
        self.host = host
        self.port = port
        self.database = database

    @property
    def connection_string(self) -> str:
        """连接字符串"""
        parts = []
        if self.host:
            parts.append(f"host={self.host}")
        if self.port:
            parts.append(f"port={self.port}")
        if self.database:
            parts.append(f"database={self.database}")
        return ", ".join(parts)


class StorageOperationError(StorageException):
    """
    存储操作异常 - 操作执行错误

    📖 功能说明:
        处理存储操作执行过程中的异常，包括查询错误、
        更新失败、事务异常等问题。

    💡 常见场景:
        - SQL语法错误
        - 数据约束违反
        - 事务死锁
        - 操作超时
    """

    def __init__(
        self,
        message: str,
        error_code: StorageErrorCode = StorageErrorCode.OPERATION_FAILED,
        operation: Optional[str] = None,
        query: Optional[str] = None,
        affected_rows: int = 0,
        cause: Optional[Exception] = None,
    ):
        details = {"affected_rows": affected_rows}
        if operation:
            details["operation"] = operation
        if query:
            details["query"] = query

        super().__init__(message, error_code, details, cause)
        self.operation = operation
        self.query = query
        self.affected_rows = affected_rows


class StorageValidationError(StorageException):
    """
    存储数据验证异常 - 数据验证错误

    📖 功能说明:
        处理数据验证相关的异常，包括数据类型错误、
        格式错误、约束违反等问题。

    💡 常见场景:
        - 数据类型不匹配
        - 必填字段缺失
        - 数据格式错误
        - 业务规则违反
    """

    def __init__(
        self,
        message: str,
        error_code: StorageErrorCode = StorageErrorCode.DATA_VALIDATION_ERROR,
        field: Optional[str] = None,
        value: Any = None,
        expected_type: Optional[str] = None,
        validation_rules: Optional[List[str]] = None,
        cause: Optional[Exception] = None,
    ):
        details = {}
        if field:
            details["field"] = field
        if value is not None:
            details["value"] = str(value)
        if expected_type:
            details["expected_type"] = expected_type
        if validation_rules:
            details["validation_rules"] = validation_rules

        super().__init__(message, error_code, details, cause)
        self.field = field
        self.value = value
        self.expected_type = expected_type
        self.validation_rules = validation_rules or []


class StorageTimeoutError(StorageException):
    """
    存储超时异常 - 操作超时错误

    📖 功能说明:
        处理存储操作超时相关的异常，包括连接超时、
        查询超时、事务超时等问题。

    💡 常见场景:
        - 长时间查询超时
        - 网络连接超时
        - 事务执行超时
        - 批量操作超时
    """

    def __init__(
        self,
        message: str,
        timeout_seconds: float,
        operation: Optional[str] = None,
        error_code: StorageErrorCode = StorageErrorCode.OPERATION_TIMEOUT,
        cause: Optional[Exception] = None,
    ):
        details = {"timeout_seconds": timeout_seconds}
        if operation:
            details["operation"] = operation

        super().__init__(message, error_code, details, cause)
        self.timeout_seconds = timeout_seconds
        self.operation = operation


class StorageConfigurationError(StorageException):
    """
    存储配置异常 - 配置相关错误

    📖 功能说明:
        处理存储配置相关的异常，包括配置缺失、
        配置格式错误、配置值无效等问题。

    💡 常见场景:
        - 配置文件缺失
        - 配置参数无效
        - 环境变量未设置
        - 配置格式错误
    """

    def __init__(
        self,
        message: str,
        config_key: Optional[str] = None,
        config_value: Any = None,
        config_source: Optional[str] = None,
        error_code: StorageErrorCode = StorageErrorCode.INVALID_CONFIGURATION,
        cause: Optional[Exception] = None,
    ):
        details = {}
        if config_key:
            details["config_key"] = config_key
        if config_value is not None:
            details["config_value"] = str(config_value)
        if config_source:
            details["config_source"] = config_source

        super().__init__(message, error_code, details, cause)
        self.config_key = config_key
        self.config_value = config_value
        self.config_source = config_source


class StorageResourceError(StorageException):
    """
    存储资源异常 - 资源相关错误

    📖 功能说明:
        处理存储资源相关的异常，包括内存不足、
        磁盘空间不足、连接数超限等问题。

    💡 常见场景:
        - 内存使用超限
        - 磁盘空间不足
        - 连接池耗尽
        - CPU使用过高
    """

    def __init__(
        self,
        message: str,
        resource_type: str,
        current_usage: Optional[float] = None,
        limit: Optional[float] = None,
        error_code: StorageErrorCode = StorageErrorCode.RESOURCE_EXHAUSTED,
        cause: Optional[Exception] = None,
    ):
        details = {"resource_type": resource_type}
        if current_usage is not None:
            details["current_usage"] = current_usage
        if limit is not None:
            details["limit"] = limit

        super().__init__(message, error_code, details, cause)
        self.resource_type = resource_type
        self.current_usage = current_usage
        self.limit = limit


class StorageTransactionError(StorageException):
    """
    存储事务异常 - 事务相关错误

    📖 功能说明:
        处理事务操作相关的异常，包括事务冲突、
        死锁检测、事务回滚等问题。

    💡 常见场景:
        - 事务死锁
        - 事务冲突
        - 事务超时
        - 隔离级别问题
    """

    def __init__(
        self,
        message: str,
        transaction_id: Optional[str] = None,
        isolation_level: Optional[str] = None,
        error_code: StorageErrorCode = StorageErrorCode.TRANSACTION_FAILED,
        cause: Optional[Exception] = None,
    ):
        details = {}
        if transaction_id:
            details["transaction_id"] = transaction_id
        if isolation_level:
            details["isolation_level"] = isolation_level

        super().__init__(message, error_code, details, cause)
        self.transaction_id = transaction_id
        self.isolation_level = isolation_level


# 异常工厂函数
def create_connection_error(
    message: str, host: str, port: int, cause: Optional[Exception] = None
) -> StorageConnectionError:
    """创建连接异常"""
    return StorageConnectionError(
        message=f"连接失败: {message}", host=host, port=port, cause=cause
    )


def create_timeout_error(
    operation: str, timeout_seconds: float, cause: Optional[Exception] = None
) -> StorageTimeoutError:
    """创建超时异常"""
    return StorageTimeoutError(
        message=f"操作超时: {operation} (超时时间: {timeout_seconds}秒)",
        timeout_seconds=timeout_seconds,
        operation=operation,
        cause=cause,
    )


def create_validation_error(
    field: str, value: Any, expected_type: str, cause: Optional[Exception] = None
) -> StorageValidationError:
    """创建验证异常"""
    return StorageValidationError(
        message=f"数据验证失败: 字段'{field}'的值'{value}'不符合类型'{expected_type}'",
        field=field,
        value=value,
        expected_type=expected_type,
        cause=cause,
    )


def create_operation_error(
    operation: str, details: str, cause: Optional[Exception] = None
) -> StorageOperationError:
    """创建操作异常"""
    return StorageOperationError(
        message=f"操作失败: {operation} - {details}", operation=operation, cause=cause
    )


# 异常处理工具函数
def is_retriable_error(exception: Exception) -> bool:
    """判断异常是否可重试"""
    if isinstance(exception, StorageException):
        return exception.is_retriable

    # 检查常见的可重试异常类型
    retriable_types = (ConnectionError, TimeoutError, OSError)  # 包括网络相关异常

    return isinstance(exception, retriable_types)


def get_error_category(exception: Exception) -> str:
    """获取异常类别"""
    if isinstance(exception, StorageException):
        return exception.error_category

    # 基于异常类型推断类别
    if isinstance(exception, (ConnectionError, OSError)):
        return "CONNECTION"
    elif isinstance(exception, TimeoutError):
        return "OPERATION"
    elif isinstance(exception, (ValueError, TypeError)):
        return "DATA"
    else:
        return "SYSTEM"


def wrap_exception(
    original_exception: Exception,
    message: str,
    error_code: Optional[StorageErrorCode] = None,
) -> StorageException:
    """包装原始异常为存储异常"""
    if isinstance(original_exception, StorageException):
        return original_exception

    # 根据原始异常类型选择合适的存储异常类型
    if isinstance(original_exception, ConnectionError):
        return StorageConnectionError(message, cause=original_exception)
    elif isinstance(original_exception, TimeoutError):
        return StorageTimeoutError(
            message, timeout_seconds=30.0, cause=original_exception
        )
    elif isinstance(original_exception, (ValueError, TypeError)):
        return StorageValidationError(message, cause=original_exception)
    else:
        return StorageException(
            message=message,
            error_code=error_code or StorageErrorCode.INTERNAL_ERROR,
            cause=original_exception,
        )


# 异常上下文管理器
class StorageExceptionContext:
    """
    存储异常上下文管理器

    用于在存储操作中自动捕获和转换异常。
    """

    def __init__(self, operation: str, auto_wrap: bool = True):
        self.operation = operation
        self.auto_wrap = auto_wrap
        self.start_time: Optional[float] = None

    def __enter__(self):
        import time

        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            return False

        if self.auto_wrap and not isinstance(exc_val, StorageException):
            # 自动包装为存储异常
            wrapped_exception = wrap_exception(
                exc_val, f"操作'{self.operation}'执行失败"
            )

            # 添加执行时间信息
            if self.start_time:
                import time

                execution_time = time.time() - self.start_time
                wrapped_exception.add_detail("execution_time_seconds", execution_time)

            # 替换原异常
            raise wrapped_exception from exc_val

        return False  # 让异常继续传播
