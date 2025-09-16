"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 数据转换异常定义
Dependencies: typing
Status: Development

Description:
    定义数据转换过程中的异常类型，
    用于处理第三方库数据格式转换为标准格式时的各种错误。

Change History:
- v1.0 (2025-08-28): 初始版本，定义数据转换异常体系
"""

from typing import Any, Dict, List, Optional, Union
from datetime import datetime


class ConversionError(Exception):
    """数据转换基础异常类"""
    
    def __init__(self, 
                 message: str,
                 source_data: Optional[Any] = None,
                 target_type: Optional[str] = None,
                 field_name: Optional[str] = None):
        """
        Args:
            message: 错误消息
            source_data: 源数据
            target_type: 目标类型
            field_name: 字段名称
        """
        super().__init__(message)
        self.source_data = source_data
        self.target_type = target_type
        self.field_name = field_name
        self.timestamp = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'error_type': self.__class__.__name__,
            'message': str(self),
            'target_type': self.target_type,
            'field_name': self.field_name,
            'timestamp': self.timestamp.isoformat()
        }


class ValidationError(ConversionError):
    """数据验证异常"""
    
    def __init__(self, 
                 field_name: str,
                 field_value: Any,
                 validation_rule: str,
                 target_type: Optional[str] = None):
        message = f"字段 '{field_name}' 验证失败: {validation_rule}，当前值: {field_value}"
        super().__init__(
            message=message,
            source_data=field_value,
            target_type=target_type,
            field_name=field_name
        )
        self.validation_rule = validation_rule


class DataFormatError(ConversionError):
    """数据格式异常"""
    
    def __init__(self, 
                 expected_format: str,
                 actual_format: str,
                 source_data: Any,
                 field_name: Optional[str] = None):
        message = f"数据格式错误: 期望 {expected_format}，实际 {actual_format}"
        if field_name:
            message = f"字段 '{field_name}' {message}"
            
        super().__init__(
            message=message,
            source_data=source_data,
            field_name=field_name
        )
        self.expected_format = expected_format
        self.actual_format = actual_format


class MappingError(ConversionError):
    """字段映射异常"""
    
    def __init__(self, 
                 source_field: str,
                 target_field: str,
                 mapping_type: str,
                 source_data: Any):
        message = f"字段映射失败: {source_field} -> {target_field} ({mapping_type})"
        super().__init__(
            message=message,
            source_data=source_data,
            field_name=source_field
        )
        self.source_field = source_field
        self.target_field = target_field
        self.mapping_type = mapping_type


class TypeConversionError(ConversionError):
    """类型转换异常"""
    
    def __init__(self, 
                 field_name: str,
                 source_value: Any,
                 source_type: str,
                 target_type: str,
                 conversion_error: str):
        message = f"类型转换失败: {field_name} 从 {source_type} 到 {target_type} - {conversion_error}"
        super().__init__(
            message=message,
            source_data=source_value,
            target_type=target_type,
            field_name=field_name
        )
        self.source_type = source_type
        self.conversion_error = conversion_error


class SchemaValidationError(ConversionError):
    """模式验证异常"""
    
    def __init__(self, 
                 schema_name: str,
                 validation_errors: List[str],
                 source_data: Any):
        message = f"模式 '{schema_name}' 验证失败: {'; '.join(validation_errors)}"
        super().__init__(
            message=message,
            source_data=source_data,
            target_type=schema_name
        )
        self.schema_name = schema_name
        self.validation_errors = validation_errors


class MissingFieldError(ConversionError):
    """缺失字段异常"""
    
    def __init__(self, 
                 required_field: str,
                 source_data: Any,
                 target_type: str):
        message = f"缺失必需字段: {required_field} (目标类型: {target_type})"
        super().__init__(
            message=message,
            source_data=source_data,
            target_type=target_type,
            field_name=required_field
        )
        self.required_field = required_field


class ExtraFieldError(ConversionError):
    """多余字段异常"""
    
    def __init__(self, 
                 extra_fields: List[str],
                 source_data: Any,
                 target_type: str):
        message = f"包含多余字段: {', '.join(extra_fields)} (目标类型: {target_type})"
        super().__init__(
            message=message,
            source_data=source_data,
            target_type=target_type
        )
        self.extra_fields = extra_fields


class DataQualityError(ConversionError):
    """数据质量异常"""
    
    def __init__(self, 
                 quality_issues: List[str],
                 quality_score: float,
                 source_data: Any,
                 threshold: float = 0.8):
        message = (f"数据质量不达标: 评分 {quality_score:.2f} < {threshold}，"
                  f"问题: {'; '.join(quality_issues)}")
        super().__init__(
            message=message,
            source_data=source_data
        )
        self.quality_issues = quality_issues
        self.quality_score = quality_score
        self.threshold = threshold


class DataInconsistencyError(ConversionError):
    """数据一致性异常"""
    
    def __init__(self, 
                 inconsistent_fields: Dict[str, str],
                 source_data: Any):
        issues = [f"{field}: {issue}" for field, issue in inconsistent_fields.items()]
        message = f"数据一致性错误: {'; '.join(issues)}"
        super().__init__(
            message=message,
            source_data=source_data
        )
        self.inconsistent_fields = inconsistent_fields


# 异常代码映射
CONVERSION_ERROR_CODES = {
    ConversionError: "CONVERSION_ERROR",
    ValidationError: "VALIDATION_ERROR", 
    DataFormatError: "DATA_FORMAT_ERROR",
    MappingError: "MAPPING_ERROR",
    TypeConversionError: "TYPE_CONVERSION_ERROR",
    SchemaValidationError: "SCHEMA_VALIDATION_ERROR",
    MissingFieldError: "MISSING_FIELD_ERROR",
    ExtraFieldError: "EXTRA_FIELD_ERROR",
    DataQualityError: "DATA_QUALITY_ERROR",
    DataInconsistencyError: "DATA_INCONSISTENCY_ERROR"
}


def get_error_code(exception: ConversionError) -> str:
    """获取异常对应的错误代码
    
    Args:
        exception: 转换异常实例
        
    Returns:
        str: 错误代码
    """
    return CONVERSION_ERROR_CODES.get(type(exception), "UNKNOWN_CONVERSION_ERROR")