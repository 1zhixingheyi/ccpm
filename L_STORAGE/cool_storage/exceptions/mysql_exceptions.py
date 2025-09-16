"""
MySQL存储层异常处理 - 简化版
"""

from typing import Any, Dict, Optional


class MySQLConnectionError(Exception):
    """MySQL连接异常"""

    def __init__(self, message: str, **kwargs):
        super().__init__(message)
        self.details = kwargs


class MySQLQueryError(Exception):
    """MySQL查询异常"""

    def __init__(self, message: str, **kwargs):
        super().__init__(message)
        self.details = kwargs


class MySQLTransactionError(Exception):
    """MySQL事务异常"""

    def __init__(self, message: str, **kwargs):
        super().__init__(message)
        self.details = kwargs


class MySQLDataError(Exception):
    """MySQL数据异常"""

    def __init__(self, message: str, **kwargs):
        super().__init__(message)
        self.details = kwargs


class MySQLMigrationError(Exception):
    """MySQL迁移异常"""

    def __init__(self, message: str, **kwargs):
        super().__init__(message)
        self.details = kwargs
