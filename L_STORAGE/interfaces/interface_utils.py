#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-02 (兼职Claude-22统一接口专家)
Purpose: 存储接口工具函数集 - 统一工具和辅助函数
Dependencies: asyncio, typing, functools
Status: Production

Description:
    提供存储层接口相关的工具函数，包括接口验证、存储工厂、
    性能计算、最优存储类型选择等实用工具函数。

Change History:
- v1.0 (2025-08-29): 初始版本，接口工具函数集
"""

import asyncio
import functools
import inspect
import logging
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, Generic, List, Optional, Type, TypeVar, Union

from L_STORAGE.exceptions.storage_exceptions import (
    StorageConfigurationError,
    StorageException,
    StorageValidationError,
)
from L_STORAGE.interfaces.storage_interface import IStorageRouter, IStorageService
from L_STORAGE.interfaces.storage_models import (
    HealthStatus,
    QueryContext,
    StorageConfig,
    StorageMetrics,
    StorageResult,
)
from L_STORAGE.interfaces.storage_types import (
    DataAccessPattern,
    DataTemperature,
    StorageLayer,
    StorageType,
)

# 类型变量
T = TypeVar("T")
ServiceType = TypeVar("ServiceType", bound=IStorageService)


class ValidationLevel(Enum):
    """验证级别"""

    BASIC = "basic"  # 基础验证
    STANDARD = "standard"  # 标准验证
    STRICT = "strict"  # 严格验证
    COMPREHENSIVE = "comprehensive"  # 全面验证


@dataclass
class ValidationResult:
    """验证结果模型"""

    is_valid: bool
    validation_level: ValidationLevel
    issues: List[str]
    warnings: List[str]
    suggestions: List[str]
    score: float  # 0-100分

    @property
    def has_issues(self) -> bool:
        """是否有问题"""
        return len(self.issues) > 0

    @property
    def has_warnings(self) -> bool:
        """是否有警告"""
        return len(self.warnings) > 0


async def validate_storage_service(
    service: Any, validation_level: ValidationLevel = ValidationLevel.STANDARD
) -> ValidationResult:
    """
    验证存储服务是否符合IStorageService接口规范

    Args:
        service: 待验证的存储服务实例
        validation_level: 验证级别

    Returns:
        ValidationResult: 验证结果

    Example:
        >>> service = MyStorageService()
        >>> result = await validate_storage_service(service)
        >>> if result.is_valid:
        ...     print("服务验证通过")
        >>> else:
        ...     print(f"验证失败: {result.issues}")
    """
    issues = []
    warnings = []
    suggestions = []
    score = 100.0

    try:
        # 基础验证：类型检查
        if not isinstance(service, IStorageService):
            issues.append("服务未实现IStorageService接口")
            score -= 50

        # 检查必需属性
        required_properties = ["storage_type", "storage_layer"]
        for prop in required_properties:
            if not hasattr(service, prop):
                issues.append(f"缺少必需属性: {prop}")
                score -= 10
            else:
                prop_value = getattr(service, prop)
                if prop_value is None:
                    warnings.append(f"属性 {prop} 值为None")
                    score -= 5

        # 检查必需方法
        required_methods = [
            "store",
            "retrieve",
            "update",
            "delete",
            "batch_store",
            "batch_retrieve",
            "begin_transaction",
            "commit_transaction",
            "rollback_transaction",
            "health_check",
            "get_metrics",
            "connect",
            "disconnect",
            "is_connected",
        ]

        for method in required_methods:
            if not hasattr(service, method):
                issues.append(f"缺少必需方法: {method}")
                score -= 8
            elif not callable(getattr(service, method)):
                issues.append(f"属性 {method} 不是可调用方法")
                score -= 5

        # 标准验证：方法签名检查
        if validation_level in (
            ValidationLevel.STANDARD,
            ValidationLevel.STRICT,
            ValidationLevel.COMPREHENSIVE,
        ):
            await _validate_method_signatures(service, issues, warnings, suggestions)

        # 严格验证：功能测试
        if validation_level in (ValidationLevel.STRICT, ValidationLevel.COMPREHENSIVE):
            await _validate_basic_functionality(service, issues, warnings)

        # 全面验证：性能和稳定性测试
        if validation_level == ValidationLevel.COMPREHENSIVE:
            await _validate_performance_requirements(
                service, issues, warnings, suggestions
            )

        # 计算最终评分
        score = max(0, score - len(issues) * 5 - len(warnings) * 2)
        is_valid = len(issues) == 0 and score >= 60

        # 生成建议
        if score < 80:
            suggestions.append("建议完善接口实现以提高兼容性评分")
        if len(warnings) > 0:
            suggestions.append("建议解决所有警告以提高代码质量")

    except Exception as e:
        issues.append(f"验证过程中发生异常: {str(e)}")
        score = 0
        is_valid = False

    return ValidationResult(
        is_valid=is_valid,
        validation_level=validation_level,
        issues=issues,
        warnings=warnings,
        suggestions=suggestions,
        score=score,
    )


async def _validate_method_signatures(
    service: IStorageService,
    issues: List[str],
    warnings: List[str],
    suggestions: List[str],
) -> None:
    """验证方法签名"""
    # 检查异步方法
    async_methods = [
        "store",
        "retrieve",
        "update",
        "delete",
        "batch_store",
        "batch_retrieve",
        "begin_transaction",
        "commit_transaction",
        "rollback_transaction",
        "health_check",
        "get_metrics",
        "connect",
        "disconnect",
        "is_connected",
    ]

    for method_name in async_methods:
        if hasattr(service, method_name):
            method = getattr(service, method_name)
            if not asyncio.iscoroutinefunction(method):
                warnings.append(f"方法 {method_name} 不是异步方法")


async def _validate_basic_functionality(
    service: IStorageService, issues: List[str], warnings: List[str]
) -> None:
    """验证基础功能"""
    try:
        # 测试健康检查
        status = await service.health_check()
        if not isinstance(status, HealthStatus):
            issues.append("health_check返回类型不正确")
    except NotImplementedError:
        issues.append("health_check方法未实现")
    except Exception as e:
        warnings.append(f"health_check执行异常: {str(e)}")


async def _validate_performance_requirements(
    service: IStorageService,
    issues: List[str],
    warnings: List[str],
    suggestions: List[str],
) -> None:
    """验证性能要求"""
    try:
        # 测试响应时间
        start_time = time.time()
        await service.health_check()
        response_time = (time.time() - start_time) * 1000  # ms

        # 根据存储类型检查响应时间
        storage_type = service.storage_type
        target_times = {
            StorageType.HOT: 10.0,  # 10ms
            StorageType.WARM: 200.0,  # 200ms
            StorageType.COOL: 1000.0,  # 1s
            StorageType.COLD: 5000.0,  # 5s
        }

        target_time = target_times.get(storage_type, 1000.0)
        if response_time > target_time:
            warnings.append(
                f"响应时间超出建议值: {response_time:.2f}ms > {target_time}ms"
            )
            suggestions.append(f"建议优化 {storage_type.display_name} 的响应性能")

    except Exception as e:
        warnings.append(f"性能测试异常: {str(e)}")


class StorageServiceFactory:
    """
    存储服务工厂 - 统一服务创建

    📖 功能说明:
        提供统一的存储服务创建接口，支持根据配置和存储类型
        自动创建相应的存储服务实例。

    💡 使用场景:
        - 根据配置自动创建存储服务
        - 支持服务实例缓存和复用
        - 提供服务生命周期管理
        - 简化服务实例化过程

    Example:
        >>> factory = StorageServiceFactory()
        >>> factory.register_service_class(StorageType.HOT, RedisService)
        >>> service = await factory.create_service(StorageType.HOT, config)
    """

    def __init__(self):
        self._service_classes: Dict[StorageType, Type[IStorageService]] = {}
        self._service_instances: Dict[StorageType, IStorageService] = {}
        self._default_configs: Dict[StorageType, Dict[str, Any]] = {}

    def register_service_class(
        self,
        storage_type: StorageType,
        service_class: Type[IStorageService],
        default_config: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        注册存储服务类

        Args:
            storage_type: 存储类型
            service_class: 服务类
            default_config: 默认配置
        """
        self._service_classes[storage_type] = service_class
        if default_config:
            self._default_configs[storage_type] = default_config

    async def create_service(
        self,
        storage_type: StorageType,
        config: Optional[Dict[str, Any]] = None,
        singleton: bool = True,
    ) -> IStorageService:
        """
        创建存储服务实例

        Args:
            storage_type: 存储类型
            config: 服务配置
            singleton: 是否使用单例模式

        Returns:
            IStorageService: 存储服务实例
        """
        # 检查单例缓存
        if singleton and storage_type in self._service_instances:
            return self._service_instances[storage_type]

        # 获取服务类
        service_class = self._service_classes.get(storage_type)
        if not service_class:
            raise StorageConfigurationError(
                f"未注册的存储类型: {storage_type}",
                config_key="storage_type",
                config_value=storage_type,
            )

        # 合并配置
        final_config = {}
        if storage_type in self._default_configs:
            final_config.update(self._default_configs[storage_type])
        if config:
            final_config.update(config)

        # 创建服务实例
        try:
            service = service_class(final_config)

            # 验证服务实例
            validation_result = await validate_storage_service(service)
            if not validation_result.is_valid:
                raise StorageValidationError(
                    f"创建的服务实例验证失败: {validation_result.issues}"
                )

            # 缓存实例
            if singleton:
                self._service_instances[storage_type] = service

            return service

        except Exception as e:
            raise StorageConfigurationError(
                f"创建存储服务失败: {storage_type}", cause=e
            )

    def get_registered_types(self) -> List[StorageType]:
        """获取已注册的存储类型"""
        return list(self._service_classes.keys())

    async def create_all_services(
        self, configs: Optional[Dict[StorageType, Dict[str, Any]]] = None
    ) -> Dict[StorageType, IStorageService]:
        """创建所有已注册类型的服务实例"""
        services = {}

        for storage_type in self._service_classes.keys():
            config = configs.get(storage_type) if configs else None
            service = await self.create_service(storage_type, config)
            services[storage_type] = service

        return services


def create_storage_factory() -> StorageServiceFactory:
    """
    创建预配置的存储服务工厂

    Returns:
        StorageServiceFactory: 配置好的工厂实例
    """
    factory = StorageServiceFactory()

    # 这里可以预注册已知的服务类型
    # factory.register_service_class(StorageType.HOT, RedisService)
    # factory.register_service_class(StorageType.WARM, ClickHouseService)
    # factory.register_service_class(StorageType.COOL, MySQLService)
    # factory.register_service_class(StorageType.COLD, MinIOService)

    return factory


def get_optimal_storage_type(
    data_characteristics: Dict[str, Any],
    access_pattern: Optional[DataAccessPattern] = None,
    performance_requirements: Optional[Dict[str, Any]] = None,
) -> StorageType:
    """
    获取最优存储类型推荐

    Args:
        data_characteristics: 数据特征
        access_pattern: 访问模式
        performance_requirements: 性能要求

    Returns:
        StorageType: 推荐的存储类型

    Example:
        >>> characteristics = {
        ...     "data_size_mb": 100,
        ...     "access_frequency": 1000,  # 每小时访问次数
        ...     "last_access_hours": 1,
        ...     "is_critical": True
        ... }
        >>> storage_type = get_optimal_storage_type(characteristics)
    """
    # 计算数据温度
    data_size_mb = data_characteristics.get("data_size_mb", 0)
    access_frequency = data_characteristics.get("access_frequency", 0)
    last_access_hours = data_characteristics.get("last_access_hours", 24)
    is_critical = data_characteristics.get("is_critical", False)

    # 使用数据温度计算推荐存储类型
    from L_STORAGE.interfaces.storage_types import calculate_data_temperature

    temperature = calculate_data_temperature(
        access_frequency=access_frequency,
        last_access_hours=last_access_hours,
        data_size_mb=data_size_mb,
        is_critical=is_critical,
    )

    recommended_type = temperature.recommended_storage

    # 根据访问模式调整推荐
    if access_pattern:
        pattern_recommendation = access_pattern.preferred_storage

        # 如果访问模式推荐更高层级，使用访问模式推荐
        type_priority = {
            StorageType.HOT: 4,
            StorageType.WARM: 3,
            StorageType.COOL: 2,
            StorageType.COLD: 1,
        }

        if type_priority[pattern_recommendation] > type_priority[recommended_type]:
            recommended_type = pattern_recommendation

    # 根据性能要求调整
    if performance_requirements:
        max_latency_ms = performance_requirements.get("max_latency_ms")
        min_qps = performance_requirements.get("min_qps")

        if max_latency_ms:
            if max_latency_ms <= 10:
                recommended_type = StorageType.HOT
            elif max_latency_ms <= 100:
                if recommended_type == StorageType.COLD:
                    recommended_type = StorageType.WARM
            elif max_latency_ms <= 500:
                if recommended_type == StorageType.COLD:
                    recommended_type = StorageType.COOL

    return recommended_type


async def calculate_storage_metrics(
    service: IStorageService, time_window_minutes: int = 60
) -> StorageMetrics:
    """
    计算存储服务指标

    Args:
        service: 存储服务
        time_window_minutes: 统计时间窗口(分钟)

    Returns:
        StorageMetrics: 存储指标
    """
    try:
        # 获取服务基础指标
        existing_metrics = await service.get_metrics()
        return existing_metrics

    except Exception as e:
        # 如果无法获取指标，创建基础指标
        end_time = datetime.now()
        start_time = end_time - timedelta(minutes=time_window_minutes)

        return StorageMetrics(
            start_time=start_time,
            end_time=end_time,
            duration_seconds=time_window_minutes * 60,
            total_operations=0,
            successful_operations=0,
            failed_operations=0,
            average_latency_ms=0.0,
        )


def performance_monitor(func: Callable[..., T]) -> Callable[..., T]:
    """
    性能监控装饰器

    用于监控存储操作的性能指标。

    Example:
        >>> @performance_monitor
        >>> async def my_storage_operation():
        ...     # 存储操作逻辑
        ...     pass
    """

    @functools.wraps(func)
    async def wrapper(*args, **kwargs) -> T:
        start_time = time.time()
        start_memory = _get_memory_usage()

        try:
            result = await func(*args, **kwargs)

            # 记录成功指标
            execution_time = (time.time() - start_time) * 1000
            memory_usage = _get_memory_usage() - start_memory

            _record_performance_metric(
                func.__name__, execution_time, memory_usage, success=True
            )

            return result

        except Exception as e:
            # 记录失败指标
            execution_time = (time.time() - start_time) * 1000
            memory_usage = _get_memory_usage() - start_memory

            _record_performance_metric(
                func.__name__, execution_time, memory_usage, success=False, error=str(e)
            )

            raise

    return wrapper


def _get_memory_usage() -> float:
    """获取内存使用量(MB)"""
    try:
        import os

        import psutil

        process = psutil.Process(os.getpid())
        return process.memory_info().rss / 1024 / 1024  # MB
    except ImportError:
        return 0.0


def _record_performance_metric(
    operation: str,
    execution_time_ms: float,
    memory_usage_mb: float,
    success: bool,
    error: Optional[str] = None,
) -> None:
    """记录性能指标"""
    # 这里可以实现指标记录逻辑，比如写入日志或发送到监控系统
    logger = logging.getLogger(__name__)

    status = "SUCCESS" if success else "FAILED"
    log_message = (
        f"PERFORMANCE_METRIC: {operation} - {status} - "
        f"{execution_time_ms:.2f}ms - {memory_usage_mb:.2f}MB"
    )

    if error:
        log_message += f" - ERROR: {error}"

    logger.info(log_message)


async def batch_validate_services(
    services: Dict[str, IStorageService],
    validation_level: ValidationLevel = ValidationLevel.STANDARD,
) -> Dict[str, ValidationResult]:
    """
    批量验证多个存储服务

    Args:
        services: 服务字典 {服务名称: 服务实例}
        validation_level: 验证级别

    Returns:
        Dict[str, ValidationResult]: 验证结果字典
    """
    results = {}

    # 并发验证所有服务
    async def validate_single_service(name: str, service: IStorageService):
        return name, await validate_storage_service(service, validation_level)

    tasks = [
        validate_single_service(name, service) for name, service in services.items()
    ]

    completed_results = await asyncio.gather(*tasks, return_exceptions=True)

    for result in completed_results:
        if isinstance(result, Exception):
            # 处理验证异常
            continue
        name, validation_result = result
        results[name] = validation_result

    return results


def create_query_context(
    conditions: Dict[str, Any],
    fields: Optional[List[str]] = None,
    limit: Optional[int] = None,
    timeout_seconds: Optional[float] = None,
    use_cache: bool = True,
    **kwargs,
) -> QueryContext:
    """
    创建查询上下文的便捷函数

    Args:
        conditions: 查询条件
        fields: 字段列表
        limit: 结果限制
        timeout_seconds: 超时时间
        use_cache: 是否使用缓存
        **kwargs: 其他参数

    Returns:
        QueryContext: 查询上下文实例
    """
    context = QueryContext(
        conditions=conditions,
        fields=fields,
        limit=limit,
        timeout_seconds=timeout_seconds,
        use_cache=use_cache,
    )

    # 添加其他参数到查询上下文
    for key, value in kwargs.items():
        if hasattr(context, key):
            setattr(context, key, value)
        else:
            context.add_tag(key, str(value))

    return context


# 配置验证工具函数
def validate_storage_config(
    config: Dict[str, Any], storage_type: StorageType
) -> List[str]:
    """
    验证存储配置的完整性和正确性

    Args:
        config: 存储配置字典
        storage_type: 存储类型

    Returns:
        List[str]: 验证错误列表，空列表表示验证通过
    """
    errors = []

    # 基础必需字段
    required_fields = ["host", "port"]
    for field in required_fields:
        if field not in config:
            errors.append(f"缺少必需配置字段: {field}")
        elif config[field] is None:
            errors.append(f"配置字段 {field} 不能为空")

    # 端口号验证
    if "port" in config:
        port = config["port"]
        if not isinstance(port, int) or port <= 0 or port > 65535:
            errors.append(f"无效的端口号: {port}")

    # 根据存储类型进行特定验证
    if storage_type == StorageType.HOT:
        # Redis特定配置验证
        pass
    elif storage_type == StorageType.WARM:
        # ClickHouse特定配置验证
        if "database" not in config:
            errors.append("ClickHouse配置缺少database字段")
    elif storage_type == StorageType.COOL:
        # MySQL特定配置验证
        if "database" not in config:
            errors.append("MySQL配置缺少database字段")
        if "username" not in config:
            errors.append("MySQL配置缺少username字段")
    elif storage_type == StorageType.COLD:
        # MinIO特定配置验证
        if "access_key" not in config:
            errors.append("MinIO配置缺少access_key字段")
        if "secret_key" not in config:
            errors.append("MinIO配置缺少secret_key字段")

    return errors
