#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (兼职Claude-22统一接口专家)
Purpose: 存储层统一接口定义 - 核心接口规范
Dependencies: abc, asyncio, typing, pydantic
Status: Production

Description:
    定义存储层的统一接口规范，包括IStorageService核心接口、
    存储路由器接口、监控接口等，确保四层存储的接口一致性。

Change History:
- v1.0 (2025-08-28): 初始版本，核心接口定义
"""

import asyncio
import time
from abc import ABC, abstractmethod, abstractproperty
from datetime import datetime
from typing import Any, AsyncIterator, Dict, List, Optional, Type, Union

from L_STORAGE.interfaces.storage_models import (
    HealthStatus,
    QueryContext,
    StorageMetrics,
    StorageResult,
)
from L_STORAGE.interfaces.storage_types import (
    DataAccessPattern,
    StorageLayer,
    StorageType,
)


# 存储异常定义
class StorageOperationError(Exception):
    """存储操作异常"""

    pass


class StorageValidationError(Exception):
    """数据验证异常"""

    pass


class StorageConnectionError(Exception):
    """连接异常"""

    pass


class StorageTimeoutError(Exception):
    """超时异常"""

    pass


class IStorageService(ABC):
    """
    存储服务统一接口 - 四层存储核心规范

    📖 功能说明:
        定义所有存储层必须实现的核心接口，确保HOT/WARM/COOL/COLD
        四层存储具有一致的操作接口，支持透明切换和统一管理。

    💡 使用场景:
        - 存储层实现: 各存储服务继承此接口实现具体功能
        - 存储路由: 路由器通过此接口调用不同存储层
        - 监控管理: 统一的监控和管理接口
        - 测试验证: 接口合规性和兼容性测试

    ⚠️ 实现要求:
        - 所有方法必须是异步的(async/await)
        - 必须实现完整的异常处理
        - 必须提供健康检查和监控指标
        - 必须支持事务和批量操作

    🔗 相关接口:
        - IStorageRouter: 存储路由器接口
        - IMonitorService: 监控服务接口
        - StorageResult: 统一返回结果模型

    📊 性能要求:
        - HOT层: <1ms响应时间，>100K QPS
        - WARM层: <100ms响应时间，>10K QPS
        - COOL层: <500ms响应时间，>1K QPS
        - COLD层: <2s响应时间，>100 QPS

    Example:
        >>> class MyStorageService(IStorageService):
        >>>     @property
        >>>     def storage_type(self) -> StorageType:
        >>>         return StorageType.WARM
        >>>
        >>>     async def store(self, data: Any, metadata: Dict) -> StorageResult:
        >>>         # 实现存储逻辑
        >>>         return StorageResult(success=True, affected_rows=1)
        >>>
        >>>     async def retrieve(self, query: Dict) -> List[Any]:
        >>>         # 实现检索逻辑
        >>>         return [data]
    """

    @property
    @abstractmethod
    def storage_type(self) -> StorageType:
        """
        存储类型标识

        Returns:
            StorageType: HOT/WARM/COOL/COLD层级标识
        """
        pass

    @property
    @abstractmethod
    def storage_layer(self) -> StorageLayer:
        """
        存储层级信息

        Returns:
            StorageLayer: 详细的存储层级配置信息
        """
        pass

    # =============== 核心CRUD操作接口 ===============

    @abstractmethod
    async def store(self, data: Any, metadata: Dict[str, Any]) -> StorageResult:
        """
        存储数据

        Args:
            data: 要存储的数据
            metadata: 存储元数据(表名、索引、分区等)

        Returns:
            StorageResult: 存储结果，包含成功状态和影响行数

        Raises:
            StorageOperationError: 存储操作失败
            StorageValidationError: 数据验证失败
            StorageConnectionError: 连接异常

        Performance:
            ⚡ 性能要求: 根据存储类型达到相应响应时间

        Example:
            >>> result = await service.store(
            ...     data={"symbol": "000001.SZ", "price": 12.34},
            ...     metadata={"table": "market_data", "partition": "2025-08"}
            ... )
        """
        pass

    @abstractmethod
    async def retrieve(self, query: Dict[str, Any]) -> List[Any]:
        """
        检索数据

        Args:
            query: 查询条件和参数

        Returns:
            List[Any]: 查询结果列表

        Raises:
            StorageOperationError: 查询操作失败
            StorageTimeoutError: 查询超时

        Performance:
            ⚡ 性能特性: 支持索引查询和查询优化

        Example:
            >>> results = await service.retrieve({
            ...     "conditions": {"symbol": "000001.SZ"},
            ...     "limit": 100,
            ...     "order_by": "timestamp DESC"
            ... })
        """
        pass

    @abstractmethod
    async def update(
        self, query: Dict[str, Any], data: Dict[str, Any]
    ) -> StorageResult:
        """
        更新数据

        Args:
            query: 更新条件
            data: 更新数据

        Returns:
            StorageResult: 更新结果

        Raises:
            StorageOperationError: 更新操作失败

        Example:
            >>> result = await service.update(
            ...     query={"conditions": {"symbol": "000001.SZ"}},
            ...     data={"price": 13.45, "updated_at": datetime.now()}
            ... )
        """
        pass

    @abstractmethod
    async def delete(self, query: Dict[str, Any]) -> StorageResult:
        """
        删除数据

        Args:
            query: 删除条件

        Returns:
            StorageResult: 删除结果

        Raises:
            StorageOperationError: 删除操作失败

        Example:
            >>> result = await service.delete({
            ...     "conditions": {"created_at__lt": "2025-01-01"}
            ... })
        """
        pass

    # =============== 批量操作接口 ===============

    @abstractmethod
    async def batch_store(
        self, data_list: List[Any], metadata: Dict[str, Any]
    ) -> StorageResult:
        """
        批量存储数据

        Args:
            data_list: 批量数据列表
            metadata: 批量存储元数据

        Returns:
            StorageResult: 批量存储结果

        Performance:
            ⚡ 性能目标: 支持高吞吐量批量插入
        """
        pass

    @abstractmethod
    async def batch_retrieve(self, queries: List[Dict[str, Any]]) -> List[List[Any]]:
        """
        批量检索数据

        Args:
            queries: 批量查询条件列表

        Returns:
            List[List[Any]]: 批量查询结果
        """
        pass

    # =============== 事务支持接口 ===============

    @abstractmethod
    async def begin_transaction(self) -> str:
        """
        开始事务

        Returns:
            str: 事务ID
        """
        pass

    @abstractmethod
    async def commit_transaction(self, transaction_id: str) -> StorageResult:
        """
        提交事务

        Args:
            transaction_id: 事务ID

        Returns:
            StorageResult: 提交结果
        """
        pass

    @abstractmethod
    async def rollback_transaction(self, transaction_id: str) -> StorageResult:
        """
        回滚事务

        Args:
            transaction_id: 事务ID

        Returns:
            StorageResult: 回滚结果
        """
        pass

    # =============== 监控和健康检查接口 ===============

    @abstractmethod
    async def health_check(self) -> HealthStatus:
        """
        健康检查

        Returns:
            HealthStatus: 健康状态信息

        Performance:
            ⚡ 响应时间: <100ms

        Example:
            >>> status = await service.health_check()
            >>> if status.is_healthy:
            ...     print("服务正常")
        """
        pass

    @abstractmethod
    async def get_metrics(self) -> StorageMetrics:
        """
        获取存储指标

        Returns:
            StorageMetrics: 存储性能指标
        """
        pass

    # =============== 连接管理接口 ===============

    @abstractmethod
    async def connect(self) -> bool:
        """
        建立连接

        Returns:
            bool: 连接成功返回True
        """
        pass

    @abstractmethod
    async def disconnect(self) -> bool:
        """
        断开连接

        Returns:
            bool: 断开成功返回True
        """
        pass

    @abstractmethod
    async def is_connected(self) -> bool:
        """
        检查连接状态

        Returns:
            bool: 已连接返回True
        """
        pass

    # =============== 高级功能接口 ===============

    # Redis专用功能接口 (可选实现)
    async def expire(self, key: str, ttl: int) -> bool:
        """
        设置键过期时间 (Redis专用功能)

        Args:
            key: 存储键
            ttl: 生存时间(秒)

        Returns:
            bool: 设置成功返回True

        Note:
            仅Redis存储层需要实现，其他存储层可返回False
        """
        return False

    async def ttl(self, key: str) -> int:
        """
        获取键剩余生存时间 (Redis专用功能)

        Args:
            key: 存储键

        Returns:
            int: 剩余秒数，-1表示永不过期，-2表示不存在

        Note:
            仅Redis存储层需要实现，其他存储层可返回-1
        """
        return -1

    async def increment(self, key: str, amount: int = 1) -> int:
        """
        原子递增操作 (Redis专用功能)

        Args:
            key: 存储键
            amount: 递增量

        Returns:
            int: 递增后的值

        Note:
            仅Redis存储层需要实现，其他存储层可抛出NotImplementedError
        """
        raise NotImplementedError("Increment operation not supported")

    async def stream_data(self, query: Dict[str, Any]) -> AsyncIterator[Any]:
        """
        流式数据检索 (可选实现)

        Args:
            query: 流式查询条件

        Yields:
            Any: 流式数据项

        Note:
            子类可选择实现此方法以支持大数据量流式处理
        """
        # 默认实现：将批量查询转换为流式
        results = await self.retrieve(query)
        for item in results:
            yield item

    async def execute_raw(self, command: str, params: Optional[Dict] = None) -> Any:
        """
        执行原生命令 (可选实现)

        Args:
            command: 原生存储命令
            params: 命令参数

        Returns:
            Any: 执行结果

        Note:
            用于执行存储系统特定的高级命令
        """
        raise NotImplementedError("Raw command execution not supported")


class IStorageRouter(ABC):
    """
    存储路由器接口 - 智能存储选择

    📖 功能说明:
        根据数据特征、访问模式、性能要求等因素，
        智能选择最适合的存储层进行数据操作。

    💡 路由策略:
        - 数据温度路由: 热数据→HOT层，历史数据→COLD层
        - 访问模式路由: 实时查询→HOT层，分析查询→WARM层
        - 性能要求路由: 低延迟→HOT层，大容量→COLD层
        - 成本优化路由: 平衡性能和存储成本
    """

    @abstractmethod
    async def route_storage(
        self, data: Any, access_pattern: DataAccessPattern
    ) -> IStorageService:
        """
        路由到适合的存储层

        Args:
            data: 要存储的数据
            access_pattern: 数据访问模式

        Returns:
            IStorageService: 选择的存储服务
        """
        pass

    @abstractmethod
    async def route_query(self, query: Dict[str, Any]) -> List[IStorageService]:
        """
        路由查询到合适的存储层

        Args:
            query: 查询条件

        Returns:
            List[IStorageService]: 候选存储服务列表
        """
        pass


class IMonitorService(ABC):
    """
    监控服务接口 - 统一监控标准

    📖 功能说明:
        提供存储层统一的监控、告警、指标收集接口，
        支持实时监控和性能分析。
    """

    @abstractmethod
    async def collect_metrics(
        self, storage_services: List[IStorageService]
    ) -> Dict[str, StorageMetrics]:
        """
        收集存储指标

        Args:
            storage_services: 存储服务列表

        Returns:
            Dict[str, StorageMetrics]: 存储层指标映射
        """
        pass

    @abstractmethod
    async def check_health_all(
        self, storage_services: List[IStorageService]
    ) -> Dict[str, HealthStatus]:
        """
        批量健康检查

        Args:
            storage_services: 存储服务列表

        Returns:
            Dict[str, HealthStatus]: 健康状态映射
        """
        pass

    @abstractmethod
    async def generate_alert(
        self, alert_type: str, message: str, severity: str
    ) -> bool:
        """
        生成告警

        Args:
            alert_type: 告警类型
            message: 告警信息
            severity: 严重程度

        Returns:
            bool: 告警生成成功
        """
        pass


# 接口验证装饰器
def storage_service_required(func):
    """
    装饰器：验证存储服务是否实现了IStorageService接口
    """

    def wrapper(storage_service, *args, **kwargs):
        if not isinstance(storage_service, IStorageService):
            raise TypeError(f"Expected IStorageService, got {type(storage_service)}")
        return func(storage_service, *args, **kwargs)

    return wrapper


# 接口兼容性验证
async def validate_storage_interface(storage_service: Any) -> bool:
    """
    验证存储服务接口兼容性

    Args:
        storage_service: 待验证的存储服务

    Returns:
        bool: 兼容返回True
    """
    if not isinstance(storage_service, IStorageService):
        return False

    # 检查必需属性
    required_properties = ["storage_type", "storage_layer"]
    for prop in required_properties:
        if not hasattr(storage_service, prop):
            return False

    # 检查必需方法
    required_methods = [
        "store",
        "retrieve",
        "update",
        "delete",
        "batch_store",
        "batch_retrieve",
        "begin_transaction",
        "commit_transaction",
        "rollback_transaction",
        "health_check",
        "get_metrics",
        "connect",
        "disconnect",
        "is_connected",
    ]

    for method in required_methods:
        if not hasattr(storage_service, method):
            return False
        if not callable(getattr(storage_service, method)):
            return False

    return True
