"""
服务基础数据模型

定义服务层通用的数据模型，基于Pydantic v2实现：
1. 服务配置和请求响应模型
2. 批量处理模型
3. 错误处理模型
4. 服务间通信模型
"""

from pydantic import BaseModel, Field, ConfigDict, validator
from typing import Dict, Any, List, Optional, Union, Generic, TypeVar
from datetime import datetime
from enum import Enum
import uuid


# 泛型类型变量
T = TypeVar('T')
R = TypeVar('R')


class ServiceType(str, Enum):
    """服务类型枚举"""
    MARKET_DATA = "market_data"
    STRATEGY = "strategy"
    TRADING = "trading"
    RISK = "risk" 
    PORTFOLIO = "portfolio"
    BACKTEST = "backtest"
    NOTIFICATION = "notification"


class RequestMethod(str, Enum):
    """请求方法枚举"""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"


class ResponseStatus(str, Enum):
    """响应状态枚举"""
    SUCCESS = "success"
    ERROR = "error"
    PARTIAL = "partial"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


class ServiceConfig(BaseModel):
    """服务配置模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        extra="forbid"
    )
    
    service_name: str = Field(description="服务名称")
    service_type: ServiceType = Field(description="服务类型")
    version: str = Field(description="服务版本", default="1.0.0")
    host: str = Field(description="服务主机", default="localhost")
    port: int = Field(description="服务端口", ge=1024, le=65535)
    max_connections: int = Field(description="最大连接数", default=1000, ge=1)
    timeout_seconds: int = Field(description="超时秒数", default=30, ge=1)
    retry_attempts: int = Field(description="重试次数", default=3, ge=0)
    
    # 服务特定配置
    database_config: Optional[Dict[str, Any]] = Field(description="数据库配置", default=None)
    cache_config: Optional[Dict[str, Any]] = Field(description="缓存配置", default=None)
    external_apis: Optional[Dict[str, Any]] = Field(description="外部API配置", default=None)
    
    # 监控配置
    metrics_enabled: bool = Field(description="启用指标收集", default=True)
    health_check_interval: int = Field(description="健康检查间隔(秒)", default=30, ge=5)
    log_level: str = Field(description="日志级别", default="INFO")


class ServiceRequest(BaseModel, Generic[T]):
    """服务请求模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="请求ID")
    timestamp: datetime = Field(default_factory=datetime.now, description="请求时间")
    service_name: str = Field(description="目标服务名")
    method: str = Field(description="调用方法")
    parameters: T = Field(description="请求参数")
    context: Dict[str, Any] = Field(default_factory=dict, description="请求上下文")
    
    # 请求控制
    timeout: Optional[int] = Field(description="超时设置(秒)", default=30, ge=1)
    priority: int = Field(description="请求优先级", default=1, ge=1, le=10)
    async_mode: bool = Field(description="异步模式", default=True)
    
    # 元数据
    source_service: Optional[str] = Field(description="来源服务", default=None)
    correlation_id: Optional[str] = Field(description="关联ID", default=None)
    user_id: Optional[str] = Field(description="用户ID", default=None)


class ServiceResponse(BaseModel, Generic[R]):
    """服务响应模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    request_id: str = Field(description="对应的请求ID")
    timestamp: datetime = Field(default_factory=datetime.now, description="响应时间")
    status: ResponseStatus = Field(description="响应状态")
    data: Optional[R] = Field(description="响应数据", default=None)
    message: str = Field(description="响应消息", default="")
    
    # 性能指标
    execution_time_ms: float = Field(description="执行时间(毫秒)", ge=0)
    memory_usage_mb: Optional[float] = Field(description="内存使用(MB)", ge=0, default=None)
    
    # 元数据
    service_name: str = Field(description="响应服务名")
    service_version: str = Field(description="服务版本", default="1.0.0")
    
    @property
    def is_success(self) -> bool:
        """判断请求是否成功"""
        return self.status == ResponseStatus.SUCCESS


class ErrorResponse(BaseModel):
    """错误响应模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    error_code: str = Field(description="错误代码")
    error_type: str = Field(description="错误类型")
    error_message: str = Field(description="错误消息")
    error_details: Optional[Dict[str, Any]] = Field(description="错误详情", default=None)
    
    # 错误上下文
    timestamp: datetime = Field(default_factory=datetime.now, description="错误时间")
    service_name: str = Field(description="发生错误的服务")
    method_name: str = Field(description="发生错误的方法")
    request_id: Optional[str] = Field(description="关联的请求ID", default=None)
    
    # 错误处理建议
    retry_after_seconds: Optional[int] = Field(description="建议重试间隔", ge=0, default=None)
    is_retryable: bool = Field(description="是否可重试", default=True)
    suggested_action: Optional[str] = Field(description="建议处理动作", default=None)


class BatchRequest(BaseModel, Generic[T]):
    """批量请求模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    batch_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="批次ID")
    timestamp: datetime = Field(default_factory=datetime.now, description="批次时间")
    requests: List[ServiceRequest[T]] = Field(description="请求列表", min_items=1)
    
    # 批量处理配置
    parallel_execution: bool = Field(description="并行执行", default=True)
    max_concurrency: int = Field(description="最大并发数", default=10, ge=1)
    fail_fast: bool = Field(description="快速失败", default=False)
    timeout_per_request: int = Field(description="单个请求超时", default=30, ge=1)
    
    @property
    def total_requests(self) -> int:
        """总请求数"""
        return len(self.requests)


class BatchResponse(BaseModel, Generic[R]):
    """批量响应模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    batch_id: str = Field(description="对应的批次ID")
    timestamp: datetime = Field(default_factory=datetime.now, description="完成时间")
    responses: List[Union[ServiceResponse[R], ErrorResponse]] = Field(description="响应列表")
    
    # 批次统计
    total_requests: int = Field(description="总请求数", ge=0)
    successful_count: int = Field(description="成功数量", ge=0)
    failed_count: int = Field(description="失败数量", ge=0)
    execution_time_ms: float = Field(description="总执行时间(毫秒)", ge=0)
    
    @property
    def success_rate(self) -> float:
        """成功率"""
        if self.total_requests == 0:
            return 0.0
        return self.successful_count / self.total_requests
    
    @property
    def is_complete_success(self) -> bool:
        """是否全部成功"""
        return self.failed_count == 0 and self.successful_count == self.total_requests


class ServiceDependency(BaseModel):
    """服务依赖模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    service_name: str = Field(description="依赖服务名")
    service_type: ServiceType = Field(description="服务类型")
    version_requirement: str = Field(description="版本要求", default=">=1.0.0")
    required: bool = Field(description="是否必需", default=True)
    health_check_endpoint: str = Field(description="健康检查端点", default="/health")
    
    # 连接配置
    host: str = Field(description="服务主机")
    port: int = Field(description="服务端口", ge=1024, le=65535)
    timeout: int = Field(description="连接超时", default=5, ge=1)
    max_retries: int = Field(description="最大重试", default=3, ge=0)


class ServiceEnvironment(BaseModel):
    """服务环境配置"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    environment: str = Field(description="环境名称") # dev, test, staging, prod
    debug_mode: bool = Field(description="调试模式", default=False)
    log_level: str = Field(description="日志级别", default="INFO")
    
    # 资源限制
    max_memory_mb: Optional[int] = Field(description="最大内存(MB)", ge=256, default=None)
    max_cpu_percent: Optional[float] = Field(description="最大CPU使用率", ge=0, le=100, default=None)
    max_connections: int = Field(description="最大连接数", default=1000, ge=1)
    
    # 安全配置
    enable_auth: bool = Field(description="启用认证", default=True)
    enable_ssl: bool = Field(description="启用SSL", default=True)
    allowed_origins: List[str] = Field(description="允许的来源", default=["*"])
    
    # 监控配置
    metrics_port: Optional[int] = Field(description="指标端口", ge=1024, le=65535, default=None)
    enable_tracing: bool = Field(description="启用链路追踪", default=True)
    enable_profiling: bool = Field(description="启用性能分析", default=False)


@validator('log_level')
def validate_log_level(cls, v):
    """验证日志级别"""
    valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
    if v.upper() not in valid_levels:
        raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
    return v.upper()