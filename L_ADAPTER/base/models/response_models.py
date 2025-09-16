"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 适配器响应模型定义
Dependencies: pydantic、datetime、typing、enum
Status: Development

Description:
    定义适配器层的响应数据模型，用于统一各种适配器的返回格式。
    包括成功响应、错误响应、健康检查响应等。

Change History:
- v1.0 (2025-08-28): 初始版本，定义适配器响应模型
"""

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union, Generic, TypeVar
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict
from L_ADAPTER.base.models.data_schemas import StandardDataModel
from L_ADAPTER.base.models.adapter_models import HealthStatus

T = TypeVar('T', bound=StandardDataModel)


class ResponseStatus(str, Enum):
    """响应状态枚举"""
    SUCCESS = "success"
    ERROR = "error" 
    PARTIAL_SUCCESS = "partial_success"
    TIMEOUT = "timeout"
    RATE_LIMITED = "rate_limited"


class ErrorCode(str, Enum):
    """错误代码枚举"""
    # 适配器错误
    ADAPTER_NOT_FOUND = "ADAPTER_NOT_FOUND"
    ADAPTER_NOT_INITIALIZED = "ADAPTER_NOT_INITIALIZED" 
    ADAPTER_OFFLINE = "ADAPTER_OFFLINE"
    
    # 请求错误
    INVALID_REQUEST = "INVALID_REQUEST"
    MISSING_PARAMETERS = "MISSING_PARAMETERS"
    INVALID_SYMBOL = "INVALID_SYMBOL"
    INVALID_DATE_RANGE = "INVALID_DATE_RANGE"
    
    # 数据错误
    DATA_NOT_FOUND = "DATA_NOT_FOUND"
    DATA_CONVERSION_FAILED = "DATA_CONVERSION_FAILED"
    DATA_VALIDATION_FAILED = "DATA_VALIDATION_FAILED"
    
    # 网络错误
    CONNECTION_ERROR = "CONNECTION_ERROR"
    TIMEOUT_ERROR = "TIMEOUT_ERROR"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"
    
    # 认证错误
    AUTHENTICATION_FAILED = "AUTHENTICATION_FAILED"
    AUTHORIZATION_FAILED = "AUTHORIZATION_FAILED"
    TOKEN_EXPIRED = "TOKEN_EXPIRED"
    
    # 系统错误
    INTERNAL_ERROR = "INTERNAL_ERROR"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"


class AdapterResponse(BaseModel, Generic[T]):
    """适配器通用响应模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        arbitrary_types_allowed=True
    )
    
    # 响应状态
    status: ResponseStatus = Field(description="响应状态")
    success: bool = Field(description="是否成功")
    
    # 数据内容
    data: Optional[Union[T, List[T]]] = Field(None, description="响应数据")
    count: int = Field(default=0, description="数据条数", ge=0)
    
    # 请求信息
    request_id: str = Field(description="请求ID")
    adapter_name: str = Field(description="适配器名称")
    
    # 时间信息
    timestamp: datetime = Field(description="响应时间戳")
    processing_time: float = Field(description="处理耗时(毫秒)", ge=0)
    
    # 错误信息
    error_code: Optional[ErrorCode] = Field(None, description="错误代码")
    error_message: Optional[str] = Field(None, description="错误消息", max_length=1000)
    error_details: Dict[str, Any] = Field(default_factory=dict, description="错误详情")
    
    # 元数据
    metadata: Dict[str, Any] = Field(default_factory=dict, description="响应元数据")
    
    @property
    def is_successful(self) -> bool:
        """判断响应是否成功"""
        return self.success and self.status == ResponseStatus.SUCCESS
    
    @property
    def has_data(self) -> bool:
        """判断是否包含数据"""
        return self.data is not None and self.count > 0


class DataResponse(AdapterResponse[StandardDataModel]):
    """数据响应模型"""
    
    # 数据质量信息
    quality_score: float = Field(default=1.0, description="数据质量评分", ge=0, le=1)
    validation_errors: List[str] = Field(default_factory=list, description="验证错误列表")
    
    # 缓存信息
    from_cache: bool = Field(default=False, description="是否来自缓存")
    cache_ttl: Optional[int] = Field(None, description="缓存TTL(秒)")
    
    # 分页信息
    page: Optional[int] = Field(None, description="页码", ge=1)
    page_size: Optional[int] = Field(None, description="页面大小", ge=1)
    total_pages: Optional[int] = Field(None, description="总页数", ge=1)
    has_next: bool = Field(default=False, description="是否有下一页")


class SignalResponse(AdapterResponse):
    """信号响应模型"""
    
    # 信号质量
    signal_quality: float = Field(default=1.0, description="信号质量评分", ge=0, le=1)
    confidence_level: float = Field(description="置信水平", ge=0, le=1)
    
    # 策略信息
    strategy_name: str = Field(description="策略名称")
    strategy_version: str = Field(description="策略版本")
    strategy_params: Dict[str, Any] = Field(default_factory=dict, description="策略参数")
    
    # 回测信息(如果有)
    backtest_results: Optional[Dict[str, Any]] = Field(None, description="回测结果")


class OrderResponse(AdapterResponse):
    """订单响应模型"""
    
    # 订单执行信息
    order_id: str = Field(description="订单ID")
    client_order_id: Optional[str] = Field(None, description="客户端订单ID")
    execution_time: float = Field(description="执行耗时(毫秒)", ge=0)
    
    # 费用信息
    commission: Optional[Decimal] = Field(None, description="佣金", decimal_places=2, ge=0)
    tax: Optional[Decimal] = Field(None, description="印花税", decimal_places=2, ge=0)
    total_cost: Optional[Decimal] = Field(None, description="总费用", decimal_places=2, ge=0)


class ErrorResponse(AdapterResponse):
    """错误响应模型"""
    
    def __init__(self, **data):
        # 强制设置错误响应的状态
        data.update({
            'success': False,
            'status': ResponseStatus.ERROR,
            'count': 0,
            'data': None
        })
        super().__init__(**data)
    
    # 错误分类
    error_category: str = Field(description="错误分类", max_length=50)
    is_retryable: bool = Field(default=False, description="是否可重试")
    
    # 重试信息
    retry_after: Optional[int] = Field(None, description="重试等待时间(秒)", ge=0)
    max_retries: Optional[int] = Field(None, description="最大重试次数", ge=0)
    current_retry: int = Field(default=0, description="当前重试次数", ge=0)
    
    # 恢复建议
    recovery_suggestions: List[str] = Field(default_factory=list, description="恢复建议")


class HealthResponse(AdapterResponse):
    """健康检查响应模型"""
    
    # 健康状态
    health_status: HealthStatus = Field(description="详细健康状态")
    
    # 组件健康状态
    components: Dict[str, HealthStatus] = Field(default_factory=dict, description="组件健康状态")
    
    # 系统信息
    system_info: Dict[str, Any] = Field(default_factory=dict, description="系统信息")
    
    # 依赖检查
    dependencies: Dict[str, bool] = Field(default_factory=dict, description="依赖检查结果")
    
    @property
    def overall_health(self) -> bool:
        """整体健康状态"""
        return (self.health_status.is_healthy and 
                all(status.is_healthy for status in self.components.values()))


class BatchResponse(AdapterResponse):
    """批量响应模型"""
    
    # 批量信息
    batch_id: str = Field(description="批次ID")
    total_requests: int = Field(description="总请求数", ge=0)
    successful_requests: int = Field(description="成功请求数", ge=0)
    failed_requests: int = Field(description="失败请求数", ge=0)
    
    # 详细结果
    results: List[AdapterResponse] = Field(description="详细结果列表")
    failed_items: List[Dict[str, Any]] = Field(default_factory=list, description="失败项目")
    
    @property
    def success_rate(self) -> float:
        """批量成功率"""
        if self.total_requests == 0:
            return 1.0
        return self.successful_requests / self.total_requests