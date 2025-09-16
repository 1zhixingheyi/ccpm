#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
重试处理器 - AI友好的智能重试机制

设计目标:
- 提供智能化的重试策略(指数退避、线性退避、固定间隔)
- 支持不同类型错误的差异化处理
- 便于AI理解和配置的重试规则
- 完整的重试日志和统计信息

核心职责:
✅ 多种重试策略支持 (指数退避、线性退避、自定义)
✅ 错误类型分析和处理 (网络错误、API限制、数据错误)
✅ 重试状态管理和监控
✅ 性能统计和优化建议
"""

import asyncio
import functools
import logging
import random
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Type, Union

logger = logging.getLogger(__name__)


class RetryStrategy(Enum):
    """重试策略枚举"""

    EXPONENTIAL = "exponential"  # 指数退避 (1s, 2s, 4s, 8s...)
    LINEAR = "linear"  # 线性递增 (1s, 2s, 3s, 4s...)
    FIXED = "fixed"  # 固定间隔 (1s, 1s, 1s, 1s...)
    RANDOM = "random"  # 随机间隔 (0.5-2s 随机)
    CUSTOM = "custom"  # 自定义策略


class ErrorType(Enum):
    """错误类型枚举"""

    NETWORK_ERROR = "network"  # 网络连接错误
    RATE_LIMIT = "rate_limit"  # API限流错误
    AUTH_ERROR = "auth"  # 认证错误
    DATA_ERROR = "data"  # 数据格式错误
    TIMEOUT_ERROR = "timeout"  # 超时错误
    SERVER_ERROR = "server"  # 服务器错误
    UNKNOWN_ERROR = "unknown"  # 未知错误


@dataclass
class RetryConfig:
    """重试配置"""

    strategy: RetryStrategy = RetryStrategy.EXPONENTIAL
    max_attempts: int = 3  # 最大尝试次数
    base_delay: float = 1.0  # 基础延迟时间(秒)
    max_delay: float = 60.0  # 最大延迟时间(秒)
    backoff_multiplier: float = 2.0  # 退避倍数
    jitter: bool = True  # 是否添加随机抖动
    timeout: Optional[float] = None  # 单次操作超时

    # 特定错误类型的重试配置
    error_specific_config: Dict[ErrorType, Dict[str, Any]] = field(default_factory=dict)

    # 不重试的错误类型
    non_retryable_errors: List[ErrorType] = field(
        default_factory=lambda: [ErrorType.AUTH_ERROR, ErrorType.DATA_ERROR]
    )


@dataclass
class RetryAttempt:
    """重试尝试记录"""

    attempt_number: int  # 尝试次数
    timestamp: datetime  # 时间戳
    error_type: ErrorType  # 错误类型
    error_message: str  # 错误信息
    delay_before: float  # 重试前延迟时间
    success: bool  # 是否成功


@dataclass
class RetryResult:
    """重试结果"""

    success: bool  # 最终是否成功
    result: Any = None  # 成功时的结果
    total_attempts: int = 0  # 总尝试次数
    total_time: float = 0.0  # 总耗时(秒)
    attempts_history: List[RetryAttempt] = field(default_factory=list)
    final_error: Optional[Exception] = None  # 最终错误


class RetryHandler:
    """
    智能重试处理器 - AI友好的重试管理组件

    支持多种重试策略和错误处理机制:
    - 根据错误类型选择合适的重试策略
    - 支持指数退避、线性递增、固定间隔等策略
    - 提供详细的重试日志和统计信息
    - 可配置的重试规则和异常处理

    设计特点:
    - 策略模式: 支持多种重试策略
    - 错误分类: 不同错误类型差异化处理
    - 状态管理: 完整的重试状态跟踪
    - 性能监控: 重试效果分析和优化
    """

    def __init__(self, config: Optional[RetryConfig] = None):
        """
        初始化重试处理器

        Args:
            config: 重试配置，如果为None则使用默认配置
        """
        self.config = config or RetryConfig()
        self.logger = logging.getLogger(f"{__name__}")

        # 重试统计
        self.stats = {
            "total_operations": 0,
            "successful_operations": 0,
            "failed_operations": 0,
            "total_retry_attempts": 0,
            "success_rate": 0.0,
            "average_attempts": 0.0,
            "error_distribution": {},
            "strategy_performance": {},
        }

        # 重试历史记录
        self.retry_history: List[RetryResult] = []

    async def execute_with_retry(
        self,
        func: Callable,
        *args,
        operation_name: str = "unknown",
        custom_config: Optional[RetryConfig] = None,
        **kwargs,
    ) -> RetryResult:
        """
        执行带重试的异步操作

        Args:
            func: 要执行的异步函数
            *args: 函数位置参数
            operation_name: 操作名称，用于日志记录
            custom_config: 自定义重试配置
            **kwargs: 函数关键字参数

        Returns:
            RetryResult: 重试结果
        """
        config = custom_config or self.config
        start_time = time.time()
        attempts_history = []

        self.logger.info(f"开始执行重试操作: {operation_name}")

        for attempt in range(1, config.max_attempts + 1):
            attempt_start = time.time()

            try:
                # 执行操作
                if asyncio.iscoroutinefunction(func):
                    if config.timeout:
                        result = await asyncio.wait_for(
                            func(*args, **kwargs), timeout=config.timeout
                        )
                    else:
                        result = await func(*args, **kwargs)
                else:
                    result = func(*args, **kwargs)

                # 成功执行
                attempt_record = RetryAttempt(
                    attempt_number=attempt,
                    timestamp=datetime.now(),
                    error_type=ErrorType.UNKNOWN_ERROR,  # 成功时不需要错误类型
                    error_message="",
                    delay_before=0.0,
                    success=True,
                )
                attempts_history.append(attempt_record)

                total_time = time.time() - start_time
                retry_result = RetryResult(
                    success=True,
                    result=result,
                    total_attempts=attempt,
                    total_time=total_time,
                    attempts_history=attempts_history,
                )

                self._update_stats(retry_result, operation_name)
                self.retry_history.append(retry_result)

                self.logger.info(
                    f"操作成功: {operation_name}, "
                    f"尝试次数: {attempt}, 总耗时: {total_time:.2f}秒"
                )

                return retry_result

            except Exception as e:
                error_type = self._classify_error(e)
                attempt_time = time.time() - attempt_start

                self.logger.warning(
                    f"操作失败: {operation_name}, "
                    f"尝试 {attempt}/{config.max_attempts}, "
                    f"错误类型: {error_type.value}, "
                    f"错误信息: {str(e)}"
                )

                # 检查是否为不可重试的错误
                if error_type in config.non_retryable_errors:
                    self.logger.error(f"遇到不可重试错误: {error_type.value}, 立即停止")
                    attempt_record = RetryAttempt(
                        attempt_number=attempt,
                        timestamp=datetime.now(),
                        error_type=error_type,
                        error_message=str(e),
                        delay_before=0.0,
                        success=False,
                    )
                    attempts_history.append(attempt_record)
                    break

                # 如果不是最后一次尝试，计算重试延迟
                if attempt < config.max_attempts:
                    delay = self._calculate_delay(attempt, error_type, config)

                    attempt_record = RetryAttempt(
                        attempt_number=attempt,
                        timestamp=datetime.now(),
                        error_type=error_type,
                        error_message=str(e),
                        delay_before=delay,
                        success=False,
                    )
                    attempts_history.append(attempt_record)

                    self.logger.info(f"等待 {delay:.2f} 秒后重试...")
                    await asyncio.sleep(delay)
                else:
                    # 最后一次尝试失败
                    attempt_record = RetryAttempt(
                        attempt_number=attempt,
                        timestamp=datetime.now(),
                        error_type=error_type,
                        error_message=str(e),
                        delay_before=0.0,
                        success=False,
                    )
                    attempts_history.append(attempt_record)
                    final_error = e

        # 所有重试都失败了
        total_time = time.time() - start_time
        retry_result = RetryResult(
            success=False,
            result=None,
            total_attempts=config.max_attempts,
            total_time=total_time,
            attempts_history=attempts_history,
            final_error=final_error,
        )

        self._update_stats(retry_result, operation_name)
        self.retry_history.append(retry_result)

        self.logger.error(
            f"操作最终失败: {operation_name}, "
            f"总尝试次数: {config.max_attempts}, "
            f"总耗时: {total_time:.2f}秒"
        )

        return retry_result

    def _classify_error(self, error: Exception) -> ErrorType:
        """
        错误分类 - 根据异常类型和消息内容判断错误类型

        Args:
            error: 异常对象

        Returns:
            ErrorType: 错误类型
        """
        error_message = str(error).lower()

        # 网络相关错误
        if any(
            keyword in error_message
            for keyword in ["connection", "network", "dns", "socket", "unreachable"]
        ):
            return ErrorType.NETWORK_ERROR

        # 超时错误
        if any(
            keyword in error_message for keyword in ["timeout", "timed out", "deadline"]
        ):
            return ErrorType.TIMEOUT_ERROR

        # API限流错误
        if any(
            keyword in error_message
            for keyword in ["rate limit", "too many requests", "429", "quota exceeded"]
        ):
            return ErrorType.RATE_LIMIT

        # 认证错误
        if any(
            keyword in error_message
            for keyword in ["unauthorized", "auth", "token", "forbidden", "401", "403"]
        ):
            return ErrorType.AUTH_ERROR

        # 服务器错误
        if any(
            keyword in error_message
            for keyword in [
                "server error",
                "500",
                "502",
                "503",
                "504",
                "internal server",
            ]
        ):
            return ErrorType.SERVER_ERROR

        # 数据错误
        if any(
            keyword in error_message
            for keyword in ["json", "parse", "format", "invalid data", "decode"]
        ):
            return ErrorType.DATA_ERROR

        return ErrorType.UNKNOWN_ERROR

    def _calculate_delay(
        self, attempt: int, error_type: ErrorType, config: RetryConfig
    ) -> float:
        """
        计算重试延迟时间

        Args:
            attempt: 当前尝试次数
            error_type: 错误类型
            config: 重试配置

        Returns:
            float: 延迟时间(秒)
        """
        # 检查是否有特定错误类型的配置
        if error_type in config.error_specific_config:
            error_config = config.error_specific_config[error_type]
            base_delay = error_config.get("base_delay", config.base_delay)
            max_delay = error_config.get("max_delay", config.max_delay)
            multiplier = error_config.get(
                "backoff_multiplier", config.backoff_multiplier
            )
        else:
            base_delay = config.base_delay
            max_delay = config.max_delay
            multiplier = config.backoff_multiplier

        # 根据策略计算延迟
        if config.strategy == RetryStrategy.EXPONENTIAL:
            delay = base_delay * (multiplier ** (attempt - 1))
        elif config.strategy == RetryStrategy.LINEAR:
            delay = base_delay * attempt
        elif config.strategy == RetryStrategy.FIXED:
            delay = base_delay
        elif config.strategy == RetryStrategy.RANDOM:
            delay = random.uniform(base_delay * 0.5, base_delay * 2)
        else:  # CUSTOM
            delay = base_delay

        # 限制最大延迟
        delay = min(delay, max_delay)

        # 添加随机抖动
        if config.jitter:
            jitter_amount = delay * 0.1  # 10%的抖动
            delay += random.uniform(-jitter_amount, jitter_amount)

        return max(0.1, delay)  # 最小延迟0.1秒

    def _update_stats(self, result: RetryResult, operation_name: str):
        """更新统计信息"""
        self.stats["total_operations"] += 1

        if result.success:
            self.stats["successful_operations"] += 1
        else:
            self.stats["failed_operations"] += 1

        self.stats["total_retry_attempts"] += result.total_attempts

        # 更新成功率
        self.stats["success_rate"] = (
            self.stats["successful_operations"] / self.stats["total_operations"]
        ) * 100

        # 更新平均尝试次数
        self.stats["average_attempts"] = (
            self.stats["total_retry_attempts"] / self.stats["total_operations"]
        )

        # 更新错误分布
        for attempt in result.attempts_history:
            if not attempt.success:
                error_type = attempt.error_type.value
                self.stats["error_distribution"][error_type] = (
                    self.stats["error_distribution"].get(error_type, 0) + 1
                )

    def get_statistics(self) -> Dict[str, Any]:
        """
        获取重试统计信息

        Returns:
            Dict[str, Any]: 统计信息
        """
        return {
            "overview": self.stats.copy(),
            "recent_operations": len(self.retry_history[-10:]),
            "most_common_errors": sorted(
                self.stats["error_distribution"].items(),
                key=lambda x: x[1],
                reverse=True,
            )[:5],
            "performance_summary": {
                "total_operations": self.stats["total_operations"],
                "success_rate": f"{self.stats['success_rate']:.1f}%",
                "average_attempts": f"{self.stats['average_attempts']:.1f}",
                "most_reliable_operations": "数据分析中...",  # 可以添加更详细的分析
            },
        }

    def create_retry_decorator(self, **decorator_config):
        """
        创建重试装饰器

        Args:
            **decorator_config: 装饰器配置参数

        Returns:
            装饰器函数
        """

        def decorator(func):
            @functools.wraps(func)
            async def wrapper(*args, **kwargs):
                config = (
                    RetryConfig(**decorator_config) if decorator_config else self.config
                )
                result = await self.execute_with_retry(
                    func,
                    *args,
                    operation_name=func.__name__,
                    custom_config=config,
                    **kwargs,
                )
                if result.success:
                    return result.result
                else:
                    raise result.final_error

            return wrapper

        return decorator


# AI友好的便捷函数
async def retry_async_operation(
    func: Callable,
    *args,
    max_attempts: int = 3,
    strategy: RetryStrategy = RetryStrategy.EXPONENTIAL,
    **kwargs,
) -> Any:
    """
    重试异步操作 - AI便捷使用函数

    Args:
        func: 要执行的异步函数
        *args: 函数参数
        max_attempts: 最大尝试次数
        strategy: 重试策略
        **kwargs: 函数关键字参数

    Returns:
        Any: 函数执行结果

    Raises:
        Exception: 如果所有重试都失败
    """
    config = RetryConfig(max_attempts=max_attempts, strategy=strategy)
    handler = RetryHandler(config)

    result = await handler.execute_with_retry(func, *args, **kwargs)

    if result.success:
        return result.result
    else:
        raise result.final_error


def create_retry_config(
    strategy: str = "exponential",
    max_attempts: int = 3,
    base_delay: float = 1.0,
    **kwargs,
) -> RetryConfig:
    """
    创建重试配置 - AI便捷配置函数

    Args:
        strategy: 重试策略名称
        max_attempts: 最大尝试次数
        base_delay: 基础延迟时间
        **kwargs: 其他配置参数

    Returns:
        RetryConfig: 重试配置对象
    """
    strategy_enum = RetryStrategy(strategy.lower())
    return RetryConfig(
        strategy=strategy_enum,
        max_attempts=max_attempts,
        base_delay=base_delay,
        **kwargs,
    )


# 预定义的重试配置
NETWORK_RETRY_CONFIG = RetryConfig(
    strategy=RetryStrategy.EXPONENTIAL,
    max_attempts=5,
    base_delay=2.0,
    max_delay=30.0,
    error_specific_config={
        ErrorType.NETWORK_ERROR: {"base_delay": 3.0, "max_delay": 60.0},
        ErrorType.TIMEOUT_ERROR: {"base_delay": 5.0, "max_delay": 120.0},
    },
)

API_RETRY_CONFIG = RetryConfig(
    strategy=RetryStrategy.EXPONENTIAL,
    max_attempts=3,
    base_delay=1.0,
    max_delay=10.0,
    error_specific_config={
        ErrorType.RATE_LIMIT: {"base_delay": 10.0, "max_delay": 300.0}
    },
    non_retryable_errors=[ErrorType.AUTH_ERROR, ErrorType.DATA_ERROR],
)

# AI使用指南
"""
🤖 AI使用指南:

1. 基础重试使用:
   >>> handler = RetryHandler()
   >>> result = await handler.execute_with_retry(download_function, url, "operation_name")
   >>> if result.success:
   >>>     print(f"成功获取数据: {len(result.result)} 条记录")

2. 便捷重试函数:
   >>> data = await retry_async_operation(
   >>>     download_stock_data, 
   >>>     symbol="000001.SZ",
   >>>     max_attempts=5,
   >>>     strategy=RetryStrategy.EXPONENTIAL
   >>> )

3. 自定义重试配置:
   >>> config = create_retry_config("linear", max_attempts=3, base_delay=2.0)
   >>> handler = RetryHandler(config)

4. 使用预定义配置:
   >>> handler = RetryHandler(NETWORK_RETRY_CONFIG)
   >>> result = await handler.execute_with_retry(network_operation)

5. 查看重试统计:
   >>> stats = handler.get_statistics()
   >>> print(f"成功率: {stats['overview']['success_rate']:.1f}%")

6. 装饰器使用:
   >>> @handler.create_retry_decorator(max_attempts=3)
   >>> async def my_function():
   >>>     # 函数实现
   >>>     pass

设计优势:
- 智能分类: 根据错误类型选择最适合的重试策略
- 配置灵活: 支持全局配置和操作级别的自定义配置
- 状态跟踪: 完整记录每次重试的详细信息
- 性能统计: 提供重试效果分析和优化建议
- AI友好: 清晰的接口设计和完整的使用文档
"""
