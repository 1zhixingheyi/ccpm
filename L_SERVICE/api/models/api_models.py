"""
API通用模型定义
====================================

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-Sonnet4 (P1级功能开发)
Purpose: 定义服务层API的通用请求响应模型
Dependencies: pydantic、typing、datetime
Status: Development

Description:
    提供服务层API的通用数据模型：
    1. 统一的请求响应格式
    2. 错误处理模型
    3. 分页处理模型
    4. API文档支持模型

Change History:
- v1.0 (2025-08-30): 初始版本，实现基础API模型
"""

from datetime import datetime
from typing import Any, Dict, List, Optional, TypeVar, Generic, Union
from pydantic import BaseModel, Field, ConfigDict
from enum import Enum


# 通用类型变量
T = TypeVar('T')


class APIStatus(str, Enum):
    """API响应状态枚举"""
    SUCCESS = "success"
    ERROR = "error"
    WARNING = "warning"
    PARTIAL = "partial"


class ErrorCode(str, Enum):
    """错误代码枚举"""
    VALIDATION_ERROR = "VALIDATION_ERROR"
    SERVICE_ERROR = "SERVICE_ERROR"
    NOT_FOUND = "NOT_FOUND"
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    RATE_LIMITED = "RATE_LIMITED"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    ADAPTER_ERROR = "ADAPTER_ERROR"
    DATA_ERROR = "DATA_ERROR"


class APIRequest(BaseModel):
    """API请求基类"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        extra='forbid'
    )
    
    request_id: Optional[str] = Field(
        default=None,
        description="请求唯一标识",
        example="req_20250830_001"
    )
    timestamp: Optional[datetime] = Field(
        default_factory=datetime.now,
        description="请求时间戳"
    )
    user_id: Optional[str] = Field(
        default=None,
        description="用户ID",
        example="user_12345"
    )
    client_info: Optional[Dict[str, Any]] = Field(
        default=None,
        description="客户端信息"
    )


class APIResponse(BaseModel, Generic[T]):
    """API响应基类"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    status: APIStatus = Field(description="响应状态")
    message: str = Field(description="响应消息")
    data: Optional[T] = Field(default=None, description="响应数据")
    request_id: Optional[str] = Field(default=None, description="请求ID")
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="响应时间戳"
    )
    processing_time_ms: Optional[float] = Field(
        default=None,
        description="处理时间(毫秒)",
        ge=0
    )
    server_id: Optional[str] = Field(
        default=None,
        description="服务器标识"
    )


class ErrorDetail(BaseModel):
    """错误详情"""
    field: Optional[str] = Field(default=None, description="错误字段")
    code: str = Field(description="错误代码")
    message: str = Field(description="错误描述")
    context: Optional[Dict[str, Any]] = Field(
        default=None,
        description="错误上下文"
    )


class ErrorResponse(BaseModel):
    """错误响应模型"""
    status: APIStatus = APIStatus.ERROR
    error_code: ErrorCode = Field(description="错误代码")
    error_message: str = Field(description="错误消息")
    error_details: Optional[List[ErrorDetail]] = Field(
        default=None,
        description="错误详情列表"
    )
    request_id: Optional[str] = Field(default=None, description="请求ID")
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="错误发生时间"
    )
    trace_id: Optional[str] = Field(
        default=None,
        description="链路追踪ID"
    )


class PaginationRequest(BaseModel):
    """分页请求参数"""
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=20, ge=1, le=1000, description="每页大小")
    sort_by: Optional[str] = Field(default=None, description="排序字段")
    sort_order: Optional[str] = Field(
        default="asc", 
        pattern="^(asc|desc)$",
        description="排序方向"
    )


class PaginationResponse(BaseModel, Generic[T]):
    """分页响应模型"""
    items: List[T] = Field(description="数据项列表")
    total: int = Field(ge=0, description="总记录数")
    page: int = Field(ge=1, description="当前页码")
    page_size: int = Field(ge=1, description="每页大小")
    total_pages: int = Field(ge=0, description="总页数")
    has_next: bool = Field(description="是否有下一页")
    has_prev: bool = Field(description="是否有上一页")


class HealthCheckResponse(BaseModel):
    """健康检查响应"""
    service_name: str = Field(description="服务名称")
    status: str = Field(description="服务状态")
    version: str = Field(description="服务版本")
    uptime: float = Field(ge=0, description="运行时长(秒)")
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="检查时间"
    )
    dependencies: Optional[Dict[str, str]] = Field(
        default=None,
        description="依赖服务状态"
    )
    metrics: Optional[Dict[str, Any]] = Field(
        default=None,
        description="性能指标"
    )


class ServiceInfoResponse(BaseModel):
    """服务信息响应"""
    name: str = Field(description="服务名称")
    version: str = Field(description="服务版本")
    description: str = Field(description="服务描述")
    endpoints: List[str] = Field(description="API端点列表")
    supported_operations: List[str] = Field(description="支持的操作")
    configuration: Optional[Dict[str, Any]] = Field(
        default=None,
        description="服务配置信息"
    )


# 工厂函数
def create_success_response(
    data: Optional[T] = None,
    message: str = "操作成功",
    request_id: Optional[str] = None,
    processing_time_ms: Optional[float] = None
) -> APIResponse[T]:
    """创建成功响应"""
    return APIResponse[T](
        status=APIStatus.SUCCESS,
        message=message,
        data=data,
        request_id=request_id,
        processing_time_ms=processing_time_ms
    )


def create_error_response(
    error_code: ErrorCode,
    error_message: str,
    error_details: Optional[List[ErrorDetail]] = None,
    request_id: Optional[str] = None
) -> ErrorResponse:
    """创建错误响应"""
    return ErrorResponse(
        error_code=error_code,
        error_message=error_message,
        error_details=error_details,
        request_id=request_id
    )


def create_pagination_response(
    items: List[T],
    total: int,
    page: int,
    page_size: int
) -> PaginationResponse[T]:
    """创建分页响应"""
    total_pages = (total + page_size - 1) // page_size
    
    return PaginationResponse[T](
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1
    )