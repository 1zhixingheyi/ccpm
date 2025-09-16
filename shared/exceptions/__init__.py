#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
共享异常处理模块
=====================================

文件用途：
    定义lianghuakaifa_v2重构项目的统一异常处理体系，传承原项目DRY理念，
    避免重复的异常定义，提供标准化的错误处理和日志记录功能

主要功能：
    1. 基础异常类定义和继承体系 - 参考 FastAPI.HTTPException 设计模式
    2. 业务异常类统一管理和错误码标准化 - 参考 原项目异常处理规范
    3. 异常信息国际化支持和中文友好提示 - 传承 原项目中文注释标准
    4. 异步异常处理标准和日志记录格式 - 严格按 原项目异步编程标准
    5. 数据完整性异常和质量控制验证 - 参考 DRY数据质量控制要求

使用场景：
    - 各层级模块：统一继承和使用标准异常，确保错误处理一致性
    - API网关层：HTTP异常响应格式化，提供标准化错误返回
    - 数据处理：数据质量异常检查，确保数据完整性和准确性
    - 异步服务：异步操作异常处理，支持并发错误追踪

依赖项：
    - 内部依赖: 无 (基础模块，被其他模块依赖)
    - 外部依赖: fastapi>=0.104.0, pydantic>=2.5.0

📚 重构参考指导：
    🏗️ 架构参考: FastAPI.HTTPException 设计模式 - 简洁的异常继承体系
    🔍 实现参考: FastAPI.HTTPException.detail 属性模式 - 详细错误信息封装
    🧪 测试参考: FastAPI异常测试最佳实践 - 完整的异常场景覆盖
    ⚠️  避坑指南: 避免过度复杂的异常继承，保持异常类简洁明确

📋 重构任务清单：
    - [x] 基础框架实现 (参考FastAPI.HTTPException核心设计)
    - [x] 异步编程集成 (严格按原项目标准)
    - [x] 错误处理完善 (使用原项目异常格式)
    - [ ] 性能优化验证 (异常处理开销<1ms)
    - [ ] 单元测试编写 (覆盖率>90%)
    - [ ] 质量审查通过 (符合原项目审查标准)

🚫 严格禁令提醒：
    - ❌ 禁止硬编码配置（必须使用统一配置接口）
    - ❌ 禁止批量代码处理（必须手动逐一精确修改）
    - ❌ 禁止跳过类型注解（必须100%覆盖）

⚡ 性能指标要求：
    - 异常创建延迟: < 1ms (高频异常处理)
    - 异常格式化速度: < 5ms (错误信息生成)
    - 内存使用效率: < 1KB per exception (轻量级异常对象)
    - 并发异常处理: 支持>1000个/秒 (高并发场景)

作者: 量化交易系统开发团队
版本: v1.0
日期: 2025-08-28
状态: TODO_REFACTOR
重构优先级: P0
"""

from typing import Dict, List, Optional, Union, Any, Tuple
from datetime import datetime
import asyncio
import logging

# 严格按原项目异步错误处理标准
async def safe_api_call(api_method, params):
    """
    标准异步API调用封装 - 完全按原项目格式
    参考: 原项目编码标准.md - 异步编程错误处理标准
    """
    try:
        return await asyncio.get_event_loop().run_in_executor(
            None, lambda: api_method(**params)
        )
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"❌ 异步API调用失败")
        logger.error(f"   方法: {api_method.__name__}")  
        logger.error(f"   参数: {params}")
        logger.error(f"   异常: {type(e).__name__}: {e}")
        raise


class BaseSystemException(Exception):
    """
    系统基础异常类
    
    参考设计：
    - 架构参考: FastAPI.HTTPException - 简洁的异常基类设计
    - 实现参考: Pydantic.ValidationError - 详细的错误信息结构
    - 原项目传承: 中文友好的错误提示和完整的异常信息
    """
    
    def __init__(
        self, 
        message: str, 
        code: str = "SYSTEM_ERROR", 
        details: Optional[Dict[str, Any]] = None,
        http_status: int = 500
    ):
        """
        初始化系统异常
        
        Args:
            message: 中文错误消息，用户友好提示
            code: 错误代码，用于程序处理和日志记录
            details: 详细错误信息，包含上下文和调试信息
            http_status: HTTP状态码，用于API响应
        """
        self.message = message
        self.code = code
        self.details = details or {}
        self.http_status = http_status
        self.timestamp = datetime.now().isoformat()
        
        super().__init__(self.message)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式，用于API响应和日志记录
        
        Returns:
            标准化的错误信息字典
        """
        return {
            "error": self.code,
            "message": self.message,
            "details": self.details,
            "timestamp": self.timestamp,
            "http_status": self.http_status
        }
    
    def to_response_dict(self) -> Dict[str, Any]:
        """
        转换为API响应格式
        
        Returns:
            适用于HTTP响应的错误信息
        """
        return {
            "error": self.code,
            "message": self.message,
            "timestamp": self.timestamp
        }


class DataIncompleteError(BaseSystemException):
    """
    数据不完整异常
    
    参考: DRY_REQUIREMENTS_EXTRACTION.md - 数据质量控制要求
    用于严格的数据完整性验证，确保下载数据达到95%完成率
    """
    
    def __init__(
        self, 
        message: str, 
        expected_count: int = 0, 
        actual_count: int = 0, 
        data_type: str = "未知数据"
    ):
        details = {
            "expected_count": expected_count,
            "actual_count": actual_count,
            "completion_rate": (actual_count / expected_count * 100) if expected_count > 0 else 0,
            "data_type": data_type
        }
        
        super().__init__(
            message=message,
            code="DATA_INCOMPLETE", 
            details=details,
            http_status=422
        )


class ConfigurationError(BaseSystemException):
    """
    配置异常
    
    参考: DRY_REQUIREMENTS_EXTRACTION.md - 统一配置管理理念
    用于配置错误检查，防止硬编码配置和配置不一致问题
    """
    
    def __init__(self, message: str, config_key: str = "", config_source: str = ""):
        details = {
            "config_key": config_key,
            "config_source": config_source,
            "solution": "请检查配置文件或环境变量设置"
        }
        
        super().__init__(
            message=message,
            code="CONFIG_ERROR",
            details=details, 
            http_status=500
        )


class ValidationError(BaseSystemException):
    """
    数据验证异常
    
    参考: Pydantic.ValidationError - 详细的验证错误信息
    用于数据格式验证和业务规则检查
    """
    
    def __init__(self, message: str, field: str = "", value: Any = None):
        details = {
            "field": field,
            "value": str(value) if value is not None else None,
            "validation_rule": "请参考API文档中的数据格式要求"
        }
        
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            details=details,
            http_status=422
        )


class AsyncOperationError(BaseSystemException):
    """
    异步操作异常
    
    参考: 原项目异步编程标准 - 标准异步错误处理
    用于异步操作失败的统一异常处理
    """
    
    def __init__(
        self, 
        message: str, 
        operation: str = "", 
        params: Optional[Dict[str, Any]] = None
    ):
        details = {
            "operation": operation,
            "params": params or {},
            "suggestion": "请检查网络连接和服务状态"
        }
        
        super().__init__(
            message=message,
            code="ASYNC_OPERATION_ERROR",
            details=details,
            http_status=503
        )


class QuantLibraryError(BaseSystemException):
    """
    量化库异常
    
    参考: 十大量化库异常处理模式
    用于量化库调用失败的统一异常处理
    """
    
    def __init__(
        self, 
        message: str, 
        library_name: str = "", 
        library_version: str = "",
        operation: str = ""
    ):
        details = {
            "library_name": library_name,
            "library_version": library_version,
            "operation": operation,
            "suggestion": f"请检查{library_name}库的安装和配置"
        }
        
        super().__init__(
            message=message,
            code="QUANT_LIBRARY_ERROR",
            details=details,
            http_status=503
        )


class StorageLayerError(BaseSystemException):
    """
    存储层异常
    
    参考: 四层存储架构设计理念
    用于四层存储(HOT/WARM/COOL/COLD)操作失败的异常处理
    """
    
    def __init__(
        self, 
        message: str, 
        storage_layer: str = "", 
        operation: str = "",
        storage_config: Optional[Dict[str, Any]] = None
    ):
        details = {
            "storage_layer": storage_layer,
            "operation": operation,
            "storage_config": storage_config or {},
            "suggestion": f"请检查{storage_layer}存储层的连接配置"
        }
        
        super().__init__(
            message=message,
            code="STORAGE_LAYER_ERROR",
            details=details,
            http_status=503
        )


# 严格按原项目数据验证标准  
def validate_data_completeness(expected_count: int, actual_count: int, data_type: str):
    """
    数据完整性验证 - 完全按原项目标准
    参考: DRY_REQUIREMENTS_EXTRACTION.md - 数据质量控制要求
    
    Args:
        expected_count: 预期数据条数
        actual_count: 实际数据条数  
        data_type: 数据类型描述
        
    Raises:
        DataIncompleteError: 当完成率低于95%时抛出异常
    """
    completion_rate = actual_count / expected_count * 100
    if completion_rate < 95:
        raise DataIncompleteError(
            f"{data_type}下载不完整: {actual_count}/{expected_count} ({completion_rate:.1f}%)",
            expected_count=expected_count,
            actual_count=actual_count,
            data_type=data_type
        )


# 异常处理装饰器 - 统一异步异常处理
def handle_async_exceptions(func):
    """
    异步异常处理装饰器
    
    参考: 原项目异步编程标准
    自动捕获和格式化异步操作中的异常
    """
    import functools
    
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except BaseSystemException:
            # 系统异常直接重新抛出
            raise
        except Exception as e:
            # 其他异常包装为AsyncOperationError
            logger = logging.getLogger(func.__module__)
            logger.error(f"❌ 异步操作失败")
            logger.error(f"   方法: {func.__name__}")
            logger.error(f"   参数: {args}, {kwargs}")
            logger.error(f"   异常: {type(e).__name__}: {e}")
            
            raise AsyncOperationError(
                f"异步操作失败: {str(e)}",
                operation=func.__name__,
                params={"args": str(args), "kwargs": str(kwargs)}
            )
    
    return wrapper


# 导出主要异常类 - 遵循DRY原则，统一异常接口
__all__ = [
    "BaseSystemException",
    "DataIncompleteError", 
    "ConfigurationError",
    "ValidationError",
    "AsyncOperationError",
    "QuantLibraryError",
    "StorageLayerError",
    "validate_data_completeness",
    "handle_async_exceptions"
]