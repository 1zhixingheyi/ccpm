#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-02 (兼职Claude-22统一接口专家)
Purpose: 存储层统一数据模型定义 - 标准化数据结构
Dependencies: pydantic, enum, typing, datetime
Status: Production

Description:
    定义存储层的统一数据模型，包括操作结果、健康状态、性能指标等
    核心数据结构，确保四层存储的数据格式一致性和兼容性。

Change History:
- v1.0 (2025-08-29): 初始版本，统一数据模型定义
"""

import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum, IntEnum
from typing import Any, Dict, Generic, List, Optional, TypeVar, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator

# 泛型类型定义
T = TypeVar("T")


class OperationStatus(Enum):
    """
    操作状态枚举

    定义存储操作的执行状态，用于统一的结果返回。
    """

    SUCCESS = "success"  # 操作成功
    PARTIAL_SUCCESS = "partial"  # 部分成功
    FAILED = "failed"  # 操作失败
    TIMEOUT = "timeout"  # 操作超时
    CANCELLED = "cancelled"  # 操作取消

    @property
    def is_success(self) -> bool:
        """是否成功状态"""
        return self in (OperationStatus.SUCCESS, OperationStatus.PARTIAL_SUCCESS)

    @property
    def is_failure(self) -> bool:
        """是否失败状态"""
        return self in (
            OperationStatus.FAILED,
            OperationStatus.TIMEOUT,
            OperationStatus.CANCELLED,
        )


class HealthLevel(IntEnum):
    """
    健康等级枚举 - 数值化健康度量

    用于量化存储服务的健康状况，支持精确的健康度评估。
    """

    CRITICAL = 0  # 严重故障 - 服务不可用
    UNHEALTHY = 25  # 不健康 - 部分功能异常
    DEGRADED = 50  # 降级服务 - 性能受限
    HEALTHY = 75  # 健康 - 正常运行
    EXCELLENT = 100  # 优秀 - 最佳状态

    @property
    def status_name(self) -> str:
        """状态名称"""
        names = {
            HealthLevel.CRITICAL: "严重故障",
            HealthLevel.UNHEALTHY: "不健康",
            HealthLevel.DEGRADED: "降级服务",
            HealthLevel.HEALTHY: "健康",
            HealthLevel.EXCELLENT: "优秀",
        }
        return names[self]

    @property
    def is_operational(self) -> bool:
        """是否可操作"""
        return self >= HealthLevel.DEGRADED


class StorageResult(BaseModel, Generic[T]):
    """
    存储操作结果模型 - 统一返回格式

    📖 功能说明:
        所有存储操作的统一返回结果，包含操作状态、数据、
        元信息等，确保四层存储的返回格式一致性。

    💡 使用场景:
        - 数据存储操作结果
        - 数据查询操作结果
        - 批量操作结果
        - 事务操作结果

    Example:
        >>> result = StorageResult[List[Dict]](
        ...     success=True,
        ...     data=[{"symbol": "000001.SZ", "price": 12.34}],
        ...     affected_rows=1,
        ...     operation_time=datetime.now()
        ... )
    """

    model_config = ConfigDict(
        arbitrary_types_allowed=True, use_enum_values=True, validate_assignment=True
    )

    # 核心状态信息
    success: bool = Field(description="操作是否成功")
    status: OperationStatus = Field(
        default=OperationStatus.SUCCESS, description="详细操作状态"
    )

    # 数据内容
    data: Optional[T] = Field(default=None, description="返回的数据内容")
    affected_rows: int = Field(default=0, ge=0, description="影响的行数")

    # 操作信息
    operation_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()), description="操作唯一标识符"
    )
    operation_time: datetime = Field(
        default_factory=datetime.now, description="操作时间戳"
    )
    execution_time_ms: float = Field(default=0.0, ge=0, description="执行时间(毫秒)")

    # 错误和警告信息
    error_message: Optional[str] = Field(default=None, description="错误信息")
    warnings: List[str] = Field(default_factory=list, description="警告信息列表")

    # 元数据信息
    metadata: Dict[str, Any] = Field(default_factory=dict, description="操作元数据")

    @property
    def is_success(self) -> bool:
        """操作是否成功"""
        return self.success and self.status.is_success

    @property
    def has_data(self) -> bool:
        """是否包含数据"""
        return self.data is not None

    @property
    def has_warnings(self) -> bool:
        """是否有警告信息"""
        return len(self.warnings) > 0

    def add_warning(self, warning: str) -> None:
        """添加警告信息"""
        if warning not in self.warnings:
            self.warnings.append(warning)

    def set_error(
        self, error: str, status: OperationStatus = OperationStatus.FAILED
    ) -> None:
        """设置错误信息"""
        self.success = False
        self.status = status
        self.error_message = error


class HealthStatus(BaseModel):
    """
    健康状态模型 - 存储服务健康度量

    📖 功能说明:
        存储服务的详细健康状态信息，包括整体健康度、
        具体指标、检查时间等，支持精确的服务监控。

    💡 监控维度:
        - 连接状态: 数据库连接是否正常
        - 响应时间: 服务响应性能指标
        - 错误率: 操作失败率统计
        - 资源使用: CPU、内存、磁盘使用情况
        - 业务指标: 吞吐量、并发数等

    Example:
        >>> status = HealthStatus(
        ...     is_healthy=True,
        ...     health_level=HealthLevel.HEALTHY,
        ...     response_time_ms=45.2,
        ...     error_rate=0.01
        ... )
    """

    model_config = ConfigDict(use_enum_values=True)

    # 基础健康信息
    is_healthy: bool = Field(description="是否健康")
    health_level: HealthLevel = Field(description="健康等级")
    check_time: datetime = Field(default_factory=datetime.now, description="检查时间")

    # 性能指标
    response_time_ms: float = Field(default=0.0, ge=0, description="平均响应时间(毫秒)")
    error_rate: float = Field(default=0.0, ge=0, le=1, description="错误率(0-1)")
    throughput_qps: float = Field(default=0.0, ge=0, description="吞吐量(QPS)")

    # 连接状态
    connection_count: int = Field(default=0, ge=0, description="活跃连接数")
    max_connections: int = Field(default=100, gt=0, description="最大连接数")

    # 资源使用
    cpu_usage_percent: float = Field(default=0.0, ge=0, le=100, description="CPU使用率")
    memory_usage_percent: float = Field(
        default=0.0, ge=0, le=100, description="内存使用率"
    )
    disk_usage_percent: float = Field(
        default=0.0, ge=0, le=100, description="磁盘使用率"
    )

    # 详细信息
    details: Dict[str, Any] = Field(default_factory=dict, description="详细健康信息")
    issues: List[str] = Field(default_factory=list, description="发现的问题列表")

    @property
    def connection_usage_percent(self) -> float:
        """连接使用率"""
        if self.max_connections == 0:
            return 0.0
        return (self.connection_count / self.max_connections) * 100

    @property
    def overall_score(self) -> float:
        """综合健康评分 (0-100)"""
        # 基于多个维度计算综合评分
        scores = []

        # 健康等级权重 (40%)
        scores.append(float(self.health_level) * 0.4)

        # 响应时间评分 (20%) - 响应时间越短评分越高
        response_score = max(0, 100 - (self.response_time_ms / 10))  # 10ms对应90分
        scores.append(response_score * 0.2)

        # 错误率评分 (20%) - 错误率越低评分越高
        error_score = max(0, 100 - (self.error_rate * 100))
        scores.append(error_score * 0.2)

        # 资源使用评分 (20%) - 使用率适中最好
        resource_score = 100 - max(
            abs(self.cpu_usage_percent - 70),  # 70%使用率最佳
            abs(self.memory_usage_percent - 60),  # 60%使用率最佳
            self.disk_usage_percent * 0.8,  # 磁盘使用越少越好
        )
        scores.append(max(0, resource_score) * 0.2)

        return sum(scores)

    def add_issue(self, issue: str) -> None:
        """添加健康问题"""
        if issue not in self.issues:
            self.issues.append(issue)


class StorageMetrics(BaseModel):
    """
    存储指标模型 - 性能和运营指标

    📖 功能说明:
        存储服务的详细性能指标，包括操作统计、性能数据、
        资源使用情况等，支持全面的性能分析和优化。

    💡 指标分类:
        - 操作指标: 读写操作次数、成功率等
        - 性能指标: 延迟、吞吐量、QPS等
        - 资源指标: 连接数、内存、磁盘等
        - 业务指标: 数据量、缓存命中率等

    Example:
        >>> metrics = StorageMetrics(
        ...     total_operations=10000,
        ...     successful_operations=9950,
        ...     average_latency_ms=23.5,
        ...     peak_qps=1500.0
        ... )
    """

    model_config = ConfigDict(use_enum_values=True)

    # 时间范围
    start_time: datetime = Field(description="统计开始时间")
    end_time: datetime = Field(description="统计结束时间")
    duration_seconds: float = Field(gt=0, description="统计时长(秒)")

    # 操作统计
    total_operations: int = Field(default=0, ge=0, description="总操作次数")
    successful_operations: int = Field(default=0, ge=0, description="成功操作次数")
    failed_operations: int = Field(default=0, ge=0, description="失败操作次数")

    # 性能指标
    average_latency_ms: float = Field(default=0.0, ge=0, description="平均延迟(毫秒)")
    p95_latency_ms: float = Field(default=0.0, ge=0, description="P95延迟(毫秒)")
    p99_latency_ms: float = Field(default=0.0, ge=0, description="P99延迟(毫秒)")
    max_latency_ms: float = Field(default=0.0, ge=0, description="最大延迟(毫秒)")

    # 吞吐量指标
    average_qps: float = Field(default=0.0, ge=0, description="平均QPS")
    peak_qps: float = Field(default=0.0, ge=0, description="峰值QPS")

    # 数据量指标
    total_data_size_mb: float = Field(default=0.0, ge=0, description="总数据大小(MB)")
    data_growth_mb: float = Field(default=0.0, description="数据增长量(MB)")

    # 缓存指标(适用于HOT存储层)
    cache_hit_rate: float = Field(default=0.0, ge=0, le=1, description="缓存命中率")
    cache_miss_count: int = Field(default=0, ge=0, description="缓存未命中次数")

    # 连接指标
    active_connections: int = Field(default=0, ge=0, description="活跃连接数")
    connection_pool_size: int = Field(default=10, gt=0, description="连接池大小")

    # 错误分析
    error_breakdown: Dict[str, int] = Field(
        default_factory=dict, description="错误类型统计"
    )

    # 扩展指标
    custom_metrics: Dict[str, Union[int, float, str]] = Field(
        default_factory=dict, description="自定义指标"
    )

    @field_validator("successful_operations", "failed_operations")
    @classmethod
    def validate_operations(cls, v, info):
        """验证操作数一致性"""
        if info.data and "total_operations" in info.data:
            total = info.data["total_operations"]
            if info.field_name == "successful_operations":
                failed = info.data.get("failed_operations", 0)
                if v + failed > total:
                    raise ValueError("成功操作数 + 失败操作数不能超过总操作数")
        return v

    @property
    def success_rate(self) -> float:
        """成功率"""
        if self.total_operations == 0:
            return 0.0
        return self.successful_operations / self.total_operations

    @property
    def error_rate(self) -> float:
        """错误率"""
        if self.total_operations == 0:
            return 0.0
        return self.failed_operations / self.total_operations

    @property
    def operations_per_second(self) -> float:
        """每秒操作数"""
        if self.duration_seconds == 0:
            return 0.0
        return self.total_operations / self.duration_seconds

    @property
    def connection_utilization(self) -> float:
        """连接使用率"""
        if self.connection_pool_size == 0:
            return 0.0
        return self.active_connections / self.connection_pool_size

    def add_custom_metric(self, key: str, value: Union[int, float, str]) -> None:
        """添加自定义指标"""
        self.custom_metrics[key] = value

    def get_performance_summary(self) -> Dict[str, Any]:
        """获取性能摘要"""
        return {
            "success_rate": f"{self.success_rate:.2%}",
            "average_latency": f"{self.average_latency_ms:.2f}ms",
            "peak_qps": f"{self.peak_qps:.0f}",
            "data_size": f"{self.total_data_size_mb:.2f}MB",
            "connection_usage": f"{self.connection_utilization:.1%}",
        }


class StorageConfig(BaseModel):
    """
    存储配置模型 - 统一配置格式

    📖 功能说明:
        存储服务的统一配置格式，包括连接参数、性能配置、
        安全设置等，确保配置的标准化和一致性。
    """

    model_config = ConfigDict(extra="allow", validate_assignment=True)  # 允许扩展字段

    # 基础配置
    host: str = Field(description="主机地址")
    port: int = Field(gt=0, le=65535, description="端口号")
    database: Optional[str] = Field(default=None, description="数据库名称")

    # 认证配置
    username: Optional[str] = Field(default=None, description="用户名")
    password: Optional[str] = Field(default=None, description="密码")

    # 连接配置
    max_connections: int = Field(default=20, gt=0, description="最大连接数")
    connection_timeout: int = Field(default=30, gt=0, description="连接超时(秒)")
    read_timeout: int = Field(default=60, gt=0, description="读取超时(秒)")
    write_timeout: int = Field(default=60, gt=0, description="写入超时(秒)")

    # SSL配置
    use_ssl: bool = Field(default=False, description="是否使用SSL")
    ssl_cert_path: Optional[str] = Field(default=None, description="SSL证书路径")

    # 性能配置
    pool_recycle_seconds: int = Field(default=3600, gt=0, description="连接池回收时间")
    pool_pre_ping: bool = Field(default=True, description="连接池预检")

    # 扩展配置
    extra_config: Dict[str, Any] = Field(default_factory=dict, description="扩展配置")

    @property
    def connection_url(self) -> str:
        """构建连接URL (基础格式，子类可重写)"""
        return f"{self.host}:{self.port}"


class QueryContext(BaseModel):
    """
    查询上下文模型 - 查询执行环境

    📖 功能说明:
        查询操作的上下文信息，包括查询条件、性能要求、
        缓存策略等，用于优化查询执行和结果处理。
    """

    model_config = ConfigDict(arbitrary_types_allowed=True, use_enum_values=True)

    # 查询标识
    query_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()), description="查询唯一标识符"
    )

    # 查询参数
    conditions: Dict[str, Any] = Field(default_factory=dict, description="查询条件")
    fields: Optional[List[str]] = Field(default=None, description="字段列表")
    limit: Optional[int] = Field(default=None, gt=0, description="结果数量限制")
    offset: Optional[int] = Field(default=None, ge=0, description="结果偏移量")
    order_by: Optional[List[str]] = Field(default=None, description="排序字段")

    # 性能要求
    timeout_seconds: Optional[float] = Field(default=None, gt=0, description="查询超时")
    max_memory_mb: Optional[int] = Field(default=None, gt=0, description="最大内存使用")

    # 缓存策略
    use_cache: bool = Field(default=True, description="是否使用缓存")
    cache_ttl_seconds: Optional[int] = Field(default=None, gt=0, description="缓存TTL")

    # 执行选项
    explain_only: bool = Field(default=False, description="仅执行计划分析")
    dry_run: bool = Field(default=False, description="干运行模式")

    # 元数据
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    tags: Dict[str, str] = Field(default_factory=dict, description="查询标签")

    @property
    def has_pagination(self) -> bool:
        """是否包含分页参数"""
        return self.limit is not None or self.offset is not None

    @property
    def has_ordering(self) -> bool:
        """是否包含排序参数"""
        return self.order_by is not None and len(self.order_by) > 0

    def add_condition(self, field: str, value: Any, operator: str = "=") -> None:
        """添加查询条件"""
        if operator == "=":
            self.conditions[field] = value
        else:
            self.conditions[f"{field}__{operator}"] = value

    def add_tag(self, key: str, value: str) -> None:
        """添加查询标签"""
        self.tags[key] = value


# 批量操作结果模型
class BatchResult(BaseModel):
    """
    批量操作结果模型

    用于返回批量操作的详细结果，包括成功和失败的项目统计。
    """

    total_items: int = Field(ge=0, description="总项目数")
    successful_items: int = Field(ge=0, description="成功项目数")
    failed_items: int = Field(ge=0, description="失败项目数")

    # 详细结果
    success_details: List[StorageResult] = Field(
        default_factory=list, description="成功详情"
    )
    failure_details: List[StorageResult] = Field(
        default_factory=list, description="失败详情"
    )

    # 性能统计
    total_time_ms: float = Field(ge=0, description="总执行时间")
    average_item_time_ms: float = Field(ge=0, description="单项平均时间")

    @property
    def success_rate(self) -> float:
        """成功率"""
        if self.total_items == 0:
            return 0.0
        return self.successful_items / self.total_items

    @property
    def is_completely_successful(self) -> bool:
        """是否完全成功"""
        return self.failed_items == 0 and self.successful_items > 0


# 事务信息模型
class TransactionInfo(BaseModel):
    """
    事务信息模型

    记录事务的详细信息和状态。
    """

    transaction_id: str = Field(description="事务ID")
    start_time: datetime = Field(description="开始时间")
    end_time: Optional[datetime] = Field(default=None, description="结束时间")

    status: str = Field(
        description="事务状态", pattern="^(active|committed|rollback|failed)$"
    )
    operations_count: int = Field(default=0, ge=0, description="操作数量")

    isolation_level: Optional[str] = Field(default=None, description="隔离级别")

    @property
    def duration_seconds(self) -> Optional[float]:
        """事务持续时间"""
        if self.end_time is None:
            return None
        return (self.end_time - self.start_time).total_seconds()

    @property
    def is_active(self) -> bool:
        """是否活跃事务"""
        return self.status == "active" and self.end_time is None


# 模型工厂函数
def create_success_result(
    data: Optional[T] = None, affected_rows: int = 0, execution_time_ms: float = 0.0
) -> StorageResult[T]:
    """创建成功结果"""
    return StorageResult[T](
        success=True,
        status=OperationStatus.SUCCESS,
        data=data,
        affected_rows=affected_rows,
        execution_time_ms=execution_time_ms,
    )


def create_error_result(
    error_message: str,
    status: OperationStatus = OperationStatus.FAILED,
    execution_time_ms: float = 0.0,
) -> StorageResult[None]:
    """创建错误结果"""
    return StorageResult[None](
        success=False,
        status=status,
        error_message=error_message,
        execution_time_ms=execution_time_ms,
    )


def create_healthy_status(
    response_time_ms: float = 0.0, throughput_qps: float = 0.0
) -> HealthStatus:
    """创建健康状态"""
    # 根据响应时间确定健康等级
    if response_time_ms <= 50:
        level = HealthLevel.EXCELLENT
    elif response_time_ms <= 100:
        level = HealthLevel.HEALTHY
    elif response_time_ms <= 500:
        level = HealthLevel.DEGRADED
    else:
        level = HealthLevel.UNHEALTHY

    return HealthStatus(
        is_healthy=level >= HealthLevel.DEGRADED,
        health_level=level,
        response_time_ms=response_time_ms,
        throughput_qps=throughput_qps,
    )
