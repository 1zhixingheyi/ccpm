"""
存储层数据模型定义
基于qteasy优秀的数据源自适应设计的数据模型

File Version: v1.0
Created Date: 2025-08-29
Author: Claude-Sonnet4 (L_STORAGE专用开发者)
Purpose: 定义存储层数据源自适应连接的数据模型
Dependencies: Pydantic, datetime, typing
Status: Development
"""

import json
import time
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field, validator


class StorageLayer(str, Enum):
    """存储层枚举"""

    HOT = "redis"  # Redis - 热存储，实时数据
    WARM = "clickhouse"  # ClickHouse - 温存储，分析数据
    COOL = "mysql"  # MySQL - 冷存储，结构化数据
    COLD = "minio"  # MinIO - 冰存储，归档数据


class DataType(str, Enum):
    """数据类型枚举"""

    MARKET_DATA = "market_data"  # 市场数据
    TRADING_DATA = "trading_data"  # 交易数据
    STRATEGY_DATA = "strategy_data"  # 策略数据
    ANALYTICS = "analytics"  # 分析数据
    METRICS = "metrics"  # 指标数据
    TIMESERIES = "timeseries"  # 时间序列数据
    CONFIGURATION = "configuration"  # 配置数据
    LOG_DATA = "log_data"  # 日志数据
    BACKUP_DATA = "backup_data"  # 备份数据


class OperationType(str, Enum):
    """操作类型枚举"""

    GET = "GET"
    SET = "SET"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    SELECT = "SELECT"
    INSERT = "INSERT"
    BATCH_INSERT = "BATCH_INSERT"
    PUT = "PUT"
    LIST = "LIST"
    AGGREGATE = "AGGREGATE"


class StorageRequest(BaseModel):
    """存储请求模型"""

    # 基本信息
    request_id: str = Field(..., description="请求唯一标识")
    operation: OperationType = Field(..., description="操作类型")
    data_type: DataType = Field(..., description="数据类型")

    # 存储位置信息
    key: Optional[str] = Field(None, description="存储键")
    bucket: Optional[str] = Field(None, description="存储桶(MinIO)")
    table: Optional[str] = Field(None, description="表名(MySQL/ClickHouse)")

    # 数据内容
    data: Optional[Union[str, bytes, Dict[str, Any], List[Any]]] = Field(
        None, description="数据内容"
    )
    query: Optional[str] = Field(None, description="SQL查询语句")
    params: Optional[List[Any]] = Field(None, description="查询参数")

    # 性能和生命周期配置
    ttl: Optional[timedelta] = Field(None, description="数据生存时间")
    access_frequency: Optional[str] = Field(
        None, description="访问频率(realtime/frequent/regular/archive)"
    )
    data_size: Optional[int] = Field(None, description="数据大小(字节)")
    priority: int = Field(1, description="请求优先级(1-10)")

    # 路由配置
    preferred_layer: Optional[StorageLayer] = Field(None, description="首选存储层")
    fallback_enabled: bool = Field(True, description="是否启用故障转移")
    compression_enabled: bool = Field(False, description="是否启用压缩")

    # 元数据
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    source_service: Optional[str] = Field(None, description="来源服务")
    trace_id: Optional[str] = Field(None, description="链路追踪ID")

    @validator("data_size")
    def estimate_data_size(cls, v, values):
        """自动估算数据大小"""
        if v is None and "data" in values and values["data"] is not None:
            data = values["data"]
            if isinstance(data, str):
                return len(data.encode("utf-8"))
            elif isinstance(data, bytes):
                return len(data)
            elif isinstance(data, (dict, list)):
                return len(json.dumps(data).encode("utf-8"))
        return v or 0

    @validator("access_frequency")
    def set_default_access_frequency(cls, v, values):
        """设置默认访问频率"""
        if v is None:
            data_type = values.get("data_type")
            if data_type in [DataType.MARKET_DATA, DataType.METRICS]:
                return "realtime"
            elif data_type == DataType.ANALYTICS:
                return "frequent"
            elif data_type in [DataType.LOG_DATA, DataType.BACKUP_DATA]:
                return "archive"
            else:
                return "regular"
        return v


class StorageResponse(BaseModel):
    """存储响应模型"""

    # 响应状态
    success: bool = Field(..., description="操作是否成功")
    error: Optional[str] = Field(None, description="错误信息")
    error_code: Optional[str] = Field(None, description="错误代码")

    # 响应数据
    data: Optional[Union[str, bytes, Dict[str, Any], List[Any]]] = Field(
        None, description="返回数据"
    )
    affected_rows: Optional[int] = Field(None, description="影响行数")

    # 路由信息
    layer: StorageLayer = Field(..., description="实际使用的存储层")
    fallback_used: bool = Field(False, description="是否使用了故障转移")
    original_layer: Optional[StorageLayer] = Field(None, description="原始目标存储层")

    # 性能指标
    response_time: float = Field(..., description="响应时间(秒)")
    data_size: Optional[int] = Field(None, description="数据大小")
    compression_ratio: Optional[float] = Field(None, description="压缩比")

    # 元数据
    request_id: str = Field(..., description="对应的请求ID")
    timestamp: datetime = Field(default_factory=datetime.now, description="响应时间")
    server_node: Optional[str] = Field(None, description="处理节点")

    class Config:
        json_encoders = {
            datetime: lambda dt: dt.isoformat(),
            timedelta: lambda td: td.total_seconds(),
        }


class StorageHealth(BaseModel):
    """存储健康状态模型"""

    layer: StorageLayer = Field(..., description="存储层")
    status: str = Field(..., description="健康状态(healthy/degraded/unavailable)")

    # 连接信息
    connection_count: int = Field(0, description="当前连接数")
    max_connections: int = Field(100, description="最大连接数")
    available_connections: int = Field(0, description="可用连接数")

    # 性能指标
    avg_response_time: float = Field(0.0, description="平均响应时间(毫秒)")
    error_rate: float = Field(0.0, description="错误率(0-1)")
    throughput: float = Field(0.0, description="吞吐量(请求/秒)")

    # 资源使用
    cpu_usage: Optional[float] = Field(None, description="CPU使用率")
    memory_usage: Optional[float] = Field(None, description="内存使用率")
    disk_usage: Optional[float] = Field(None, description="磁盘使用率")
    network_latency: Optional[float] = Field(None, description="网络延迟(毫秒)")

    # 检查信息
    last_check: datetime = Field(
        default_factory=datetime.now, description="最后检查时间"
    )
    check_interval: int = Field(30, description="检查间隔(秒)")
    consecutive_failures: int = Field(0, description="连续失败次数")

    def is_healthy(self) -> bool:
        """判断是否健康"""
        return self.status == "healthy"

    def is_degraded(self) -> bool:
        """判断是否降级"""
        return self.status == "degraded"

    def is_available(self) -> bool:
        """判断是否可用"""
        return self.status in ["healthy", "degraded"]


class StorageConfig(BaseModel):
    """存储配置模型"""

    # Redis配置
    redis: Dict[str, Any] = Field(
        default_factory=lambda: {
            "host": "localhost",
            "port": 6379,
            "password": None,
            "db": 0,
            "pool_min_size": 10,
            "pool_max_size": 20,
            "timeout": 30,
        }
    )

    # MySQL配置
    mysql: Dict[str, Any] = Field(
        default_factory=lambda: {
            "host": "localhost",
            "port": 3306,
            "user": "root",
            "password": "password",
            "database": "lianghua_mysql",
            "charset": "utf8mb4",
            "pool_min_size": 5,
            "pool_max_size": 10,
            "timeout": 30,
        }
    )

    # ClickHouse配置
    clickhouse: Dict[str, Any] = Field(
        default_factory=lambda: {
            "host": "localhost",
            "port": 9000,
            "user": "default",
            "password": "",
            "database": "default",
            "timeout": 30,
        }
    )

    # MinIO配置
    minio: Dict[str, Any] = Field(
        default_factory=lambda: {
            "host": "localhost",
            "port": 9001,
            "access_key": "lianghua_minio",
            "secret_key": "liuyan860721",
            "secure": False,
            "timeout": 60,
        }
    )

    # 路由配置
    routing: Dict[str, Any] = Field(
        default_factory=lambda: {
            "cache_ttl": 300,  # 路由缓存时间(秒)
            "health_check_interval": 30,  # 健康检查间隔(秒)
            "metrics_collection_interval": 60,  # 指标收集间隔(秒)
            "failover_enabled": True,  # 故障转移开关
            "retry_attempts": 3,  # 重试次数
            "circuit_breaker_threshold": 10,  # 熔断阈值
        }
    )

    # 性能配置
    performance: Dict[str, Any] = Field(
        default_factory=lambda: {
            "max_concurrent_requests": 1000,  # 最大并发请求
            "request_timeout": 30,  # 请求超时(秒)
            "batch_size": 1000,  # 批处理大小
            "compression_threshold": 1024,  # 压缩阈值(字节)
            "cache_enabled": True,  # 缓存开关
            "monitoring_enabled": True,  # 监控开关
        }
    )


class StorageMetrics(BaseModel):
    """存储指标模型"""

    layer: StorageLayer = Field(..., description="存储层")

    # 性能指标
    total_requests: int = Field(0, description="总请求数")
    successful_requests: int = Field(0, description="成功请求数")
    failed_requests: int = Field(0, description="失败请求数")
    avg_response_time: float = Field(0.0, description="平均响应时间(毫秒)")
    min_response_time: float = Field(0.0, description="最小响应时间(毫秒)")
    max_response_time: float = Field(0.0, description="最大响应时间(毫秒)")

    # 吞吐量指标
    requests_per_second: float = Field(0.0, description="每秒请求数")
    bytes_per_second: float = Field(0.0, description="每秒传输字节数")

    # 连接池指标
    active_connections: int = Field(0, description="活动连接数")
    idle_connections: int = Field(0, description="空闲连接数")
    connection_wait_time: float = Field(0.0, description="连接等待时间(毫秒)")

    # 缓存指标(Redis)
    cache_hit_rate: Optional[float] = Field(None, description="缓存命中率")
    cache_miss_rate: Optional[float] = Field(None, description="缓存未命中率")

    # 存储指标
    total_data_size: int = Field(0, description="总数据大小(字节)")
    compression_ratio: Optional[float] = Field(None, description="压缩比")

    # 时间戳
    collection_time: datetime = Field(
        default_factory=datetime.now, description="收集时间"
    )

    def calculate_error_rate(self) -> float:
        """计算错误率"""
        if self.total_requests == 0:
            return 0.0
        return self.failed_requests / self.total_requests

    def calculate_success_rate(self) -> float:
        """计算成功率"""
        if self.total_requests == 0:
            return 0.0
        return self.successful_requests / self.total_requests


class RoutingStrategy(BaseModel):
    """路由策略模型"""

    name: str = Field(..., description="策略名称")
    description: str = Field(..., description="策略描述")
    enabled: bool = Field(True, description="是否启用")
    priority: int = Field(1, description="优先级")

    # 路由规则
    rules: List[Dict[str, Any]] = Field(default_factory=list, description="路由规则")

    # 条件匹配
    data_types: Optional[List[DataType]] = Field(None, description="适用的数据类型")
    operations: Optional[List[OperationType]] = Field(
        None, description="适用的操作类型"
    )
    size_range: Optional[Dict[str, int]] = Field(None, description="数据大小范围")
    frequency_pattern: Optional[str] = Field(None, description="访问频率模式")

    # 目标层配置
    primary_layer: StorageLayer = Field(..., description="主要存储层")
    fallback_layers: List[StorageLayer] = Field(
        default_factory=list, description="备用存储层"
    )

    # 性能要求
    max_response_time: Optional[float] = Field(None, description="最大响应时间(毫秒)")
    min_throughput: Optional[float] = Field(None, description="最小吞吐量")

    def matches_request(self, request: StorageRequest) -> bool:
        """检查请求是否匹配此策略"""

        # 检查数据类型
        if self.data_types and request.data_type not in self.data_types:
            return False

        # 检查操作类型
        if self.operations and request.operation not in self.operations:
            return False

        # 检查数据大小
        if self.size_range and request.data_size:
            min_size = self.size_range.get("min", 0)
            max_size = self.size_range.get("max", float("inf"))
            if not (min_size <= request.data_size <= max_size):
                return False

        # 检查访问频率
        if (
            self.frequency_pattern
            and request.access_frequency != self.frequency_pattern
        ):
            return False

        return True
