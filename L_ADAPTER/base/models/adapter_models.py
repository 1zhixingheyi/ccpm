"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 适配器基础模型定义
Dependencies: pydantic、datetime、typing、enum
Status: Development

Description:
    定义适配器层的核心数据模型，包括适配器信息、健康状态、配置管理等。
    采用Pydantic v2进行数据验证和序列化。

Change History:
- v1.0 (2025-08-28): 初始版本，定义适配器基础数据模型
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict, validator
import asyncio


class AdapterType(str, Enum):
    """适配器类型枚举"""
    DATA_SOURCE = "data_source"      # 数据源适配器 (AKShare, Tushare等)
    STRATEGY_ENGINE = "strategy"     # 策略引擎适配器 (CZSC, FinRL等)
    BROKER_INTERFACE = "broker"      # 券商接口适配器 (QMT, VeighNa等)
    UTILITY = "utility"              # 工具类适配器


class AdapterStatus(str, Enum):
    """适配器状态枚举"""
    INITIALIZING = "initializing"    # 初始化中
    READY = "ready"                  # 就绪状态
    RUNNING = "running"              # 运行中
    ERROR = "error"                  # 错误状态
    MAINTENANCE = "maintenance"      # 维护状态
    SHUTDOWN = "shutdown"            # 已关闭


class HealthLevel(str, Enum):
    """健康级别枚举"""
    HEALTHY = "healthy"              # 健康
    WARNING = "warning"              # 警告
    CRITICAL = "critical"            # 严重
    UNKNOWN = "unknown"              # 未知


class AdapterConfig(BaseModel):
    """适配器配置模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        extra='forbid'
    )
    
    # 基础配置
    name: str = Field(description="适配器名称", min_length=1, max_length=50)
    type: AdapterType = Field(description="适配器类型")
    version: str = Field(description="适配器版本", pattern=r'^\d+\.\d+\.\d+$')
    description: str = Field(description="适配器描述", max_length=200)
    
    # 连接配置
    endpoint: Optional[str] = Field(None, description="服务端点URL")
    timeout: int = Field(default=30, description="超时时间(秒)", ge=1, le=300)
    max_retries: int = Field(default=3, description="最大重试次数", ge=0, le=10)
    retry_delay: float = Field(default=1.0, description="重试延迟(秒)", ge=0.1, le=60.0)
    
    # 限流配置  
    rate_limit: Optional[int] = Field(None, description="限流阈值(requests/min)", ge=1)
    quota_limit: Optional[int] = Field(None, description="配额限制(requests/day)", ge=1)
    
    # 缓存配置
    cache_enabled: bool = Field(default=True, description="是否启用缓存")
    cache_ttl: int = Field(default=300, description="缓存TTL(秒)", ge=1)
    
    # 监控配置
    health_check_interval: int = Field(default=60, description="健康检查间隔(秒)", ge=10)
    metrics_enabled: bool = Field(default=True, description="是否启用指标收集")
    
    # 扩展配置
    custom_params: Dict[str, Any] = Field(default_factory=dict, description="自定义参数")


class AdapterInfo(BaseModel):
    """适配器信息模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    # 基础信息
    name: str = Field(description="适配器名称")
    type: AdapterType = Field(description="适配器类型")
    version: str = Field(description="适配器版本")
    description: str = Field(description="适配器描述")
    
    # 状态信息
    status: AdapterStatus = Field(description="适配器状态")
    health_level: HealthLevel = Field(description="健康级别")
    
    # 时间信息
    created_at: datetime = Field(description="创建时间")
    started_at: Optional[datetime] = Field(None, description="启动时间")
    last_health_check: Optional[datetime] = Field(None, description="最后健康检查时间")
    
    # 配置信息
    config: AdapterConfig = Field(description="适配器配置")
    
    # 运行时信息
    is_initialized: bool = Field(default=False, description="是否已初始化")
    initialization_time: Optional[float] = Field(None, description="初始化耗时(秒)")
    
    @validator('version')
    def validate_version(cls, v):
        """验证版本号格式"""
        import re
        if not re.match(r'^\d+\.\d+\.\d+$', v):
            raise ValueError('Version must follow semver format (x.y.z)')
        return v


class HealthStatus(BaseModel):
    """适配器健康状态模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    # 健康状态
    is_healthy: bool = Field(description="是否健康")
    level: HealthLevel = Field(description="健康级别")
    message: str = Field(description="健康状态描述", max_length=500)
    
    # 检查时间
    checked_at: datetime = Field(description="检查时间")
    response_time: float = Field(description="响应时间(毫秒)", ge=0)
    
    # 详细信息
    details: Dict[str, Any] = Field(default_factory=dict, description="详细健康信息")
    
    # 性能指标
    cpu_usage: Optional[float] = Field(None, description="CPU使用率(%)", ge=0, le=100)
    memory_usage: Optional[float] = Field(None, description="内存使用率(%)", ge=0, le=100)
    connection_count: Optional[int] = Field(None, description="活跃连接数", ge=0)
    
    # 错误信息
    last_error: Optional[str] = Field(None, description="最后错误信息", max_length=1000)
    error_count: int = Field(default=0, description="错误次数", ge=0)


class AdapterMetrics(BaseModel):
    """适配器性能指标模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    # 基础指标
    adapter_name: str = Field(description="适配器名称")
    collected_at: datetime = Field(description="收集时间")
    
    # 请求指标
    total_requests: int = Field(default=0, description="总请求数", ge=0)
    successful_requests: int = Field(default=0, description="成功请求数", ge=0)
    failed_requests: int = Field(default=0, description="失败请求数", ge=0)
    
    # 性能指标
    avg_response_time: float = Field(default=0.0, description="平均响应时间(毫秒)", ge=0)
    max_response_time: float = Field(default=0.0, description="最大响应时间(毫秒)", ge=0)
    min_response_time: float = Field(default=0.0, description="最小响应时间(毫秒)", ge=0)
    
    # 限流指标
    rate_limit_hits: int = Field(default=0, description="限流命中次数", ge=0)
    quota_usage: float = Field(default=0.0, description="配额使用率(%)", ge=0, le=100)
    
    # 缓存指标
    cache_hits: int = Field(default=0, description="缓存命中次数", ge=0)
    cache_misses: int = Field(default=0, description="缓存未命中次数", ge=0)
    
    # 数据质量指标
    data_quality_score: float = Field(default=1.0, description="数据质量评分", ge=0, le=1)
    validation_errors: int = Field(default=0, description="数据验证错误次数", ge=0)
    
    @property
    def success_rate(self) -> float:
        """计算成功率"""
        if self.total_requests == 0:
            return 1.0
        return self.successful_requests / self.total_requests
    
    @property  
    def cache_hit_rate(self) -> float:
        """计算缓存命中率"""
        total_cache_requests = self.cache_hits + self.cache_misses
        if total_cache_requests == 0:
            return 0.0
        return self.cache_hits / total_cache_requests


class AdapterConnectivity(BaseModel):
    """适配器连接状态模型"""
    model_config = ConfigDict(validate_assignment=True)
    
    # 连接信息
    is_connected: bool = Field(description="是否已连接")
    connection_established_at: Optional[datetime] = Field(None, description="连接建立时间")
    last_ping_time: Optional[datetime] = Field(None, description="最后ping时间")
    ping_latency: Optional[float] = Field(None, description="ping延迟(毫秒)", ge=0)
    
    # 连接池信息
    pool_size: Optional[int] = Field(None, description="连接池大小", ge=0)
    active_connections: Optional[int] = Field(None, description="活跃连接数", ge=0)
    idle_connections: Optional[int] = Field(None, description="空闲连接数", ge=0)
    
    # 重连信息
    reconnect_count: int = Field(default=0, description="重连次数", ge=0)
    last_reconnect_at: Optional[datetime] = Field(None, description="最后重连时间")
    
    def update_ping(self, latency: float) -> None:
        """更新ping信息"""
        self.last_ping_time = datetime.now()
        self.ping_latency = latency


class AdapterCapability(BaseModel):
    """适配器能力描述模型"""
    model_config = ConfigDict(validate_assignment=True)
    
    # 支持的功能
    supported_operations: List[str] = Field(description="支持的操作列表")
    supported_data_types: List[str] = Field(description="支持的数据类型")
    supported_markets: List[str] = Field(description="支持的市场")
    
    # 性能特征
    max_qps: Optional[int] = Field(None, description="最大QPS", ge=1)
    typical_latency: Optional[float] = Field(None, description="典型延迟(毫秒)", ge=0)
    
    # 限制条件
    rate_limitations: Dict[str, int] = Field(default_factory=dict, description="限流限制")
    quota_limitations: Dict[str, int] = Field(default_factory=dict, description="配额限制")
    
    # 依赖要求
    required_credentials: List[str] = Field(default_factory=list, description="必需凭据")
    optional_params: Dict[str, Any] = Field(default_factory=dict, description="可选参数")