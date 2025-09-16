"""
数据响应统一模型

定义系统中所有数据传输的统一响应格式，确保API响应的一致性和类型安全。
基于DRY理念，避免在各个模块中重复定义响应格式。

Author: 数据模型团队
Created: 2025-08-31
"""

from typing import Dict, List, Optional, Any, Union, Generic, TypeVar
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, field_validator
from .base import BaseSystemModel

# 泛型类型定义
T = TypeVar('T')


class ResponseStatus(str, Enum):
    """响应状态枚举"""
    SUCCESS = "success"
    ERROR = "error"
    WARNING = "warning"
    PARTIAL = "partial"


class DataResponse(BaseModel, Generic[T]):
    """统一数据响应模型
    
    所有服务层和适配器层数据返回的标准格式
    """
    
    success: bool = Field(..., description="操作是否成功")
    status: ResponseStatus = Field(..., description="响应状态")
    data: Optional[T] = Field(None, description="响应数据")
    message: str = Field(..., description="响应消息")
    error_code: Optional[str] = Field(None, description="错误代码")
    timestamp: datetime = Field(default_factory=datetime.now, description="响应时间")
    source: Optional[str] = Field(None, description="数据源标识")
    
    # 元数据
    request_id: Optional[str] = Field(None, description="请求ID")
    processing_time: Optional[float] = Field(None, description="处理耗时(秒)")
    cache_hit: Optional[bool] = Field(None, description="是否命中缓存")
    
    @classmethod
    def success(cls, data: Optional[T] = None, message: str = "操作成功", **kwargs) -> "DataResponse[T]":
        """创建成功响应"""
        return cls(
            success=True,
            status=ResponseStatus.SUCCESS,
            data=data,
            message=message,
            **kwargs
        )
    
    @classmethod
    def error(cls, message: str, error_code: Optional[str] = None, **kwargs) -> "DataResponse[T]":
        """创建错误响应"""
        return cls(
            success=False,
            status=ResponseStatus.ERROR,
            data=None,
            message=message,
            error_code=error_code,
            **kwargs
        )
    
    @classmethod
    def warning(cls, data: Optional[T] = None, message: str = "操作有警告", **kwargs) -> "DataResponse[T]":
        """创建警告响应"""
        return cls(
            success=True,
            status=ResponseStatus.WARNING,
            data=data,
            message=message,
            **kwargs
        )
    
    @classmethod
    def partial(cls, data: Optional[T] = None, message: str = "部分成功", **kwargs) -> "DataResponse[T]":
        """创建部分成功响应"""
        return cls(
            success=True,
            status=ResponseStatus.PARTIAL,
            data=data,
            message=message,
            **kwargs
        )


class PaginatedResponse(BaseModel, Generic[T]):
    """分页响应模型"""
    
    success: bool = Field(..., description="操作是否成功")
    data: List[T] = Field(..., description="数据列表")
    message: str = Field(..., description="响应消息")
    
    # 分页信息
    page: int = Field(..., description="当前页码", ge=1)
    page_size: int = Field(..., description="每页大小", ge=1, le=1000)
    total_count: int = Field(..., description="总记录数", ge=0)
    total_pages: int = Field(..., description="总页数", ge=0)
    has_next: bool = Field(..., description="是否有下一页")
    has_previous: bool = Field(..., description="是否有上一页")
    
    timestamp: datetime = Field(default_factory=datetime.now, description="响应时间")
    
    @field_validator('total_pages')
    @classmethod
    def calculate_total_pages(cls, v, info):
        """自动计算总页数"""
        if hasattr(info, 'data'):
            data = info.data
            total_count = data.get('total_count', 0)
            page_size = data.get('page_size', 10)
            if page_size > 0:
                calculated_pages = (total_count + page_size - 1) // page_size
                return calculated_pages
        return v
    
    @classmethod
    def create(cls, data: List[T], page: int, page_size: int, 
               total_count: int, message: str = "查询成功") -> "PaginatedResponse[T]":
        """创建分页响应"""
        total_pages = (total_count + page_size - 1) // page_size
        
        return cls(
            success=True,
            data=data,
            message=message,
            page=page,
            page_size=page_size,
            total_count=total_count,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1
        )


class BatchResponse(BaseModel):
    """批量操作响应模型"""
    
    success: bool = Field(..., description="批量操作整体是否成功")
    total_count: int = Field(..., description="总操作数", ge=0)
    success_count: int = Field(..., description="成功数", ge=0)
    error_count: int = Field(..., description="失败数", ge=0)
    
    # 详细结果
    results: List[Dict[str, Any]] = Field(..., description="详细结果列表")
    errors: List[Dict[str, Any]] = Field(default_factory=list, description="错误详情")
    
    # 元数据
    processing_time: float = Field(..., description="总处理时间(秒)")
    timestamp: datetime = Field(default_factory=datetime.now, description="完成时间")
    
    @classmethod
    def create(cls, results: List[DataResponse], processing_time: float = 0.0) -> "BatchResponse":
        """从DataResponse列表创建批量响应"""
        success_count = sum(1 for r in results if r.success)
        error_count = len(results) - success_count
        
        batch_results = []
        errors = []
        
        for i, result in enumerate(results):
            if result.success:
                batch_results.append({
                    'index': i,
                    'success': True,
                    'data': result.data,
                    'message': result.message
                })
            else:
                error_detail = {
                    'index': i,
                    'success': False,
                    'message': result.message,
                    'error_code': result.error_code
                }
                batch_results.append(error_detail)
                errors.append(error_detail)
        
        return cls(
            success=error_count == 0,
            total_count=len(results),
            success_count=success_count,
            error_count=error_count,
            results=batch_results,
            errors=errors,
            processing_time=processing_time
        )


class HealthCheckResponse(BaseSystemModel):
    """健康检查响应模型"""
    
    service_name: str = Field(..., description="服务名称")
    status: str = Field(..., description="服务状态")  # healthy/unhealthy/degraded
    timestamp: datetime = Field(default_factory=datetime.now, description="检查时间")
    
    # 依赖服务状态
    dependencies: Dict[str, str] = Field(default_factory=dict, description="依赖服务状态")
    
    # 性能指标
    response_time: Optional[float] = Field(None, description="响应时间(ms)")
    memory_usage: Optional[float] = Field(None, description="内存使用(MB)")
    cpu_usage: Optional[float] = Field(None, description="CPU使用率(%)")
    
    # 业务指标
    active_connections: Optional[int] = Field(None, description="活跃连接数")
    requests_per_minute: Optional[int] = Field(None, description="每分钟请求数")
    error_rate: Optional[float] = Field(None, description="错误率(%)")
    
    # 额外信息
    version: Optional[str] = Field(None, description="服务版本")
    uptime: Optional[float] = Field(None, description="运行时间(秒)")
    last_restart: Optional[datetime] = Field(None, description="上次重启时间")


# 数据源枚举（从market_models导入，确保一致性）
from .market_models import DataSource


class DataQualityInfo(BaseSystemModel):
    """数据质量信息模型"""
    
    completeness: float = Field(..., description="完整性(0-1)", ge=0, le=1)
    accuracy: float = Field(..., description="准确性(0-1)", ge=0, le=1)  
    timeliness: float = Field(..., description="及时性(0-1)", ge=0, le=1)
    consistency: float = Field(..., description="一致性(0-1)", ge=0, le=1)
    
    overall_score: float = Field(..., description="综合质量分数(0-100)", ge=0, le=100)
    quality_grade: str = Field(..., description="质量等级")  # A/B/C/D
    
    # 质量问题详情
    issues: List[str] = Field(default_factory=list, description="质量问题列表")
    warnings: List[str] = Field(default_factory=list, description="质量警告")
    
    # 改进建议
    improvement_suggestions: List[str] = Field(default_factory=list, description="改进建议")
    
    @field_validator('quality_grade')
    @classmethod
    def validate_quality_grade(cls, v):
        """验证质量等级"""
        valid_grades = ['A', 'B', 'C', 'D']
        if v not in valid_grades:
            raise ValueError(f"无效的质量等级: {v}，必须是 {valid_grades} 之一")
        return v


class ServiceMetrics(BaseSystemModel):
    """服务指标模型"""
    
    service_name: str = Field(..., description="服务名称")
    
    # 性能指标
    avg_response_time: float = Field(..., description="平均响应时间(ms)")
    max_response_time: float = Field(..., description="最大响应时间(ms)")
    min_response_time: float = Field(..., description="最小响应时间(ms)")
    
    # 可用性指标
    uptime_percentage: float = Field(..., description="可用性百分比", ge=0, le=100)
    error_rate: float = Field(..., description="错误率(%)", ge=0, le=100)
    success_rate: float = Field(..., description="成功率(%)", ge=0, le=100)
    
    # 吞吐量指标
    requests_per_second: float = Field(..., description="每秒请求数")
    data_throughput: float = Field(..., description="数据吞吐量(MB/s)")
    
    # 资源使用
    cpu_usage_avg: float = Field(..., description="平均CPU使用率(%)", ge=0, le=100)
    memory_usage_avg: float = Field(..., description="平均内存使用(MB)")
    
    # 统计周期
    measurement_period: str = Field(..., description="测量周期")
    sample_size: int = Field(..., description="样本数量", ge=0)


# 导出主要响应模型
__all__ = [
    "ResponseStatus",
    "DataResponse",
    "PaginatedResponse", 
    "BatchResponse",
    "HealthCheckResponse",
    "DataSource",
    "DataQualityInfo",
    "ServiceMetrics"
]