"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 适配器异常定义
Dependencies: typing
Status: Development

Description:
    定义适配器层的各种异常类型，
    用于统一处理第三方库适配过程中的各种错误情况。

Change History:
- v1.0 (2025-08-28): 初始版本，定义适配器异常体系
"""

from typing import Optional, Any, Dict, List
from datetime import datetime


class AdapterError(Exception):
    """适配器基础异常类"""
    
    def __init__(self, 
                 message: str, 
                 adapter_name: Optional[str] = None,
                 error_code: Optional[str] = None,
                 context: Optional[Dict[str, Any]] = None):
        """
        Args:
            message: 错误消息
            adapter_name: 适配器名称
            error_code: 错误代码
            context: 错误上下文
        """
        super().__init__(message)
        self.adapter_name = adapter_name
        self.error_code = error_code
        self.context = context or {}
        self.timestamp = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'error_type': self.__class__.__name__,
            'message': str(self),
            'adapter_name': self.adapter_name,
            'error_code': self.error_code,
            'context': self.context,
            'timestamp': self.timestamp.isoformat()
        }


class AdapterTimeoutError(AdapterError):
    """适配器超时异常"""
    
    def __init__(self, 
                 message: str,
                 timeout: float,
                 adapter_name: Optional[str] = None):
        super().__init__(
            message=f"操作超时({timeout}秒): {message}",
            adapter_name=adapter_name,
            error_code="ADAPTER_TIMEOUT"
        )
        self.timeout = timeout


class AdapterNotInitializedError(AdapterError):
    """适配器未初始化异常"""
    
    def __init__(self, adapter_name: str):
        super().__init__(
            message=f"适配器 {adapter_name} 未初始化",
            adapter_name=adapter_name,
            error_code="ADAPTER_NOT_INITIALIZED"
        )


class AdapterNotFoundError(AdapterError):
    """适配器未找到异常"""
    
    def __init__(self, adapter_name: str):
        super().__init__(
            message=f"未找到适配器: {adapter_name}",
            adapter_name=adapter_name,
            error_code="ADAPTER_NOT_FOUND"
        )


class UnsupportedOperationError(AdapterError):
    """不支持的操作异常"""
    
    def __init__(self, 
                 operation: str,
                 adapter_name: Optional[str] = None):
        super().__init__(
            message=f"不支持的操作: {operation}",
            adapter_name=adapter_name,
            error_code="UNSUPPORTED_OPERATION"
        )
        self.operation = operation


class RateLimitExceededError(AdapterError):
    """限流超限异常"""
    
    def __init__(self, 
                 limit: int,
                 current_rate: int,
                 adapter_name: Optional[str] = None,
                 retry_after: Optional[int] = None):
        super().__init__(
            message=f"超过限流限制: {current_rate}/{limit} requests",
            adapter_name=adapter_name,
            error_code="RATE_LIMIT_EXCEEDED"
        )
        self.limit = limit
        self.current_rate = current_rate
        self.retry_after = retry_after


class QuotaExceededError(AdapterError):
    """配额超限异常"""
    
    def __init__(self, 
                 quota_type: str,
                 limit: int,
                 used: int,
                 adapter_name: Optional[str] = None,
                 reset_time: Optional[datetime] = None):
        super().__init__(
            message=f"超过{quota_type}配额: {used}/{limit}",
            adapter_name=adapter_name,
            error_code="QUOTA_EXCEEDED"
        )
        self.quota_type = quota_type
        self.limit = limit
        self.used = used
        self.reset_time = reset_time


class AuthenticationError(AdapterError):
    """认证失败异常"""
    
    def __init__(self, 
                 auth_type: str,
                 adapter_name: Optional[str] = None,
                 details: Optional[str] = None):
        message = f"{auth_type}认证失败"
        if details:
            message += f": {details}"
            
        super().__init__(
            message=message,
            adapter_name=adapter_name,
            error_code="AUTHENTICATION_FAILED"
        )
        self.auth_type = auth_type


class ConnectionError(AdapterError):
    """连接异常"""
    
    def __init__(self, 
                 endpoint: str,
                 adapter_name: Optional[str] = None,
                 details: Optional[str] = None):
        message = f"连接失败: {endpoint}"
        if details:
            message += f" ({details})"
            
        super().__init__(
            message=message,
            adapter_name=adapter_name,
            error_code="CONNECTION_ERROR"
        )
        self.endpoint = endpoint


class DataNotFoundError(AdapterError):
    """数据未找到异常"""
    
    def __init__(self, 
                 resource: str,
                 criteria: Dict[str, Any],
                 adapter_name: Optional[str] = None):
        super().__init__(
            message=f"未找到数据: {resource}，查询条件: {criteria}",
            adapter_name=adapter_name,
            error_code="DATA_NOT_FOUND",
            context=criteria
        )
        self.resource = resource
        self.criteria = criteria


class InvalidRequestError(AdapterError):
    """无效请求异常"""
    
    def __init__(self, 
                 request_details: str,
                 validation_errors: List[str],
                 adapter_name: Optional[str] = None):
        super().__init__(
            message=f"无效请求: {request_details}",
            adapter_name=adapter_name,
            error_code="INVALID_REQUEST",
            context={'validation_errors': validation_errors}
        )
        self.validation_errors = validation_errors


class ServiceUnavailableError(AdapterError):
    """服务不可用异常"""
    
    def __init__(self, 
                 service_name: str,
                 adapter_name: Optional[str] = None,
                 retry_after: Optional[int] = None):
        super().__init__(
            message=f"服务不可用: {service_name}",
            adapter_name=adapter_name,
            error_code="SERVICE_UNAVAILABLE"
        )
        self.service_name = service_name
        self.retry_after = retry_after


# 异常继承关系映射
EXCEPTION_HIERARCHY = {
    'AdapterError': AdapterError,
    'AdapterTimeoutError': AdapterTimeoutError,
    'AdapterNotInitializedError': AdapterNotInitializedError,
    'AdapterNotFoundError': AdapterNotFoundError,
    'UnsupportedOperationError': UnsupportedOperationError,
    'RateLimitExceededError': RateLimitExceededError,
    'QuotaExceededError': QuotaExceededError,
    'AuthenticationError': AuthenticationError,
    'ConnectionError': ConnectionError,
    'DataNotFoundError': DataNotFoundError,
    'InvalidRequestError': InvalidRequestError,
    'ServiceUnavailableError': ServiceUnavailableError
}


def create_exception_from_dict(exception_data: Dict[str, Any]) -> AdapterError:
    """从字典创建异常实例
    
    Args:
        exception_data: 异常数据字典
        
    Returns:
        AdapterError: 异常实例
    """
    exception_type = exception_data.get('error_type', 'AdapterError')
    exception_class = EXCEPTION_HIERARCHY.get(exception_type, AdapterError)
    
    return exception_class(
        message=exception_data.get('message', 'Unknown error'),
        adapter_name=exception_data.get('adapter_name'),
        error_code=exception_data.get('error_code')
    )