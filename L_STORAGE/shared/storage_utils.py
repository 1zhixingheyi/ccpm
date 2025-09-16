#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
统一存储工具类 - 消除各层重复的工具函数 (集成版)
作者: Claude-2代码去重重构专家团队 (基于Claude-1/3/4成果集成)
目标: 整合各存储层通用工具函数，消除重复代码，实现协作集成
集成: Claude-1统一配置管理 + Claude-3标准化接口 + Claude-4性能优化
版本: v2.0.0 (纠正版，对齐协作集成标准)

整合的功能：
- 通用连接验证 (集成Claude-1配置管理)
- 数据序列化/反序列化 (对齐性能优化标准)
- 错误处理和重试机制 (统一化处理)
- 健康检查工具 (符合Claude-3接口标准)
- 指标收集工具 (集成Claude-4性能监控)
- 数据转换工具 (协作优化版本)
"""

import asyncio
import gzip
import json
import logging
import pickle
import time
import traceback
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal
from functools import wraps
from typing import Any, Callable, Dict, List, Optional, Tuple, TypeVar, Union

T = TypeVar("T")


@dataclass
class RetryConfig:
    """重试配置"""

    max_attempts: int = 3
    base_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True


@dataclass
class HealthCheckResult:
    """健康检查结果"""

    is_healthy: bool
    response_time_ms: float
    error_message: Optional[str] = None
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now(timezone.utc)


class SerializationFormat:
    """序列化格式枚举"""

    JSON = "json"
    PICKLE = "pickle"
    COMPRESSED_JSON = "compressed_json"
    COMPRESSED_PICKLE = "compressed_pickle"


class StorageUtils:
    """统一存储工具类"""

    @staticmethod
    def retry_async(config: RetryConfig = None):
        """异步重试装饰器"""
        if config is None:
            config = RetryConfig()

        def decorator(func: Callable[..., T]) -> Callable[..., T]:
            @wraps(func)
            async def wrapper(*args, **kwargs) -> T:
                last_exception = None

                for attempt in range(config.max_attempts):
                    try:
                        return await func(*args, **kwargs)
                    except Exception as e:
                        last_exception = e
                        if attempt == config.max_attempts - 1:
                            break

                        # 计算延迟时间
                        delay = min(
                            config.base_delay * (config.exponential_base**attempt),
                            config.max_delay,
                        )

                        # 添加抖动
                        if config.jitter:
                            import random

                            delay *= 0.5 + random.random() * 0.5

                        logging.warning(
                            f"第{attempt + 1}次尝试失败: {e}, {delay:.2f}秒后重试"
                        )
                        await asyncio.sleep(delay)

                raise last_exception

            return wrapper

        return decorator

    @staticmethod
    def serialize_data(data: Any, format: str = SerializationFormat.JSON) -> bytes:
        """统一数据序列化"""
        try:
            if format == SerializationFormat.JSON:
                json_str = json.dumps(
                    data, default=StorageUtils._json_serializer, ensure_ascii=False
                )
                return json_str.encode("utf-8")

            elif format == SerializationFormat.PICKLE:
                return pickle.dumps(data)

            elif format == SerializationFormat.COMPRESSED_JSON:
                json_str = json.dumps(
                    data, default=StorageUtils._json_serializer, ensure_ascii=False
                )
                return gzip.compress(json_str.encode("utf-8"))

            elif format == SerializationFormat.COMPRESSED_PICKLE:
                pickle_data = pickle.dumps(data)
                return gzip.compress(pickle_data)

            else:
                raise ValueError(f"不支持的序列化格式: {format}")

        except Exception as e:
            logging.error(f"序列化数据失败: {e}")
            raise

    @staticmethod
    def deserialize_data(data: bytes, format: str = SerializationFormat.JSON) -> Any:
        """统一数据反序列化"""
        try:
            if format == SerializationFormat.JSON:
                json_str = data.decode("utf-8")
                return json.loads(json_str)

            elif format == SerializationFormat.PICKLE:
                return pickle.loads(data)

            elif format == SerializationFormat.COMPRESSED_JSON:
                decompressed = gzip.decompress(data)
                json_str = decompressed.decode("utf-8")
                return json.loads(json_str)

            elif format == SerializationFormat.COMPRESSED_PICKLE:
                decompressed = gzip.decompress(data)
                return pickle.loads(decompressed)

            else:
                raise ValueError(f"不支持的反序列化格式: {format}")

        except Exception as e:
            logging.error(f"反序列化数据失败: {e}")
            raise

    @staticmethod
    def _json_serializer(obj: Any) -> Any:
        """JSON序列化器 - 处理特殊类型"""
        if isinstance(obj, datetime):
            return obj.isoformat()
        elif isinstance(obj, Decimal):
            return float(obj)
        elif hasattr(obj, "__dict__"):
            return asdict(obj) if hasattr(obj, "__dataclass_fields__") else obj.__dict__
        else:
            raise TypeError(f"Object of type {type(obj)} is not JSON serializable")

    @staticmethod
    async def validate_connection_generic(
        test_func: Callable[[], Any],
        connection_name: str = "连接",
        timeout: float = 30.0,
    ) -> HealthCheckResult:
        """通用连接验证"""
        start_time = time.time()

        try:
            # 执行测试函数
            if asyncio.iscoroutinefunction(test_func):
                await asyncio.wait_for(test_func(), timeout=timeout)
            else:
                await asyncio.get_event_loop().run_in_executor(None, test_func)

            response_time = (time.time() - start_time) * 1000

            return HealthCheckResult(is_healthy=True, response_time_ms=response_time)

        except asyncio.TimeoutError:
            response_time = (time.time() - start_time) * 1000
            return HealthCheckResult(
                is_healthy=False,
                response_time_ms=response_time,
                error_message=f"{connection_name}超时 ({timeout}s)",
            )

        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            return HealthCheckResult(
                is_healthy=False,
                response_time_ms=response_time,
                error_message=f"{connection_name}失败: {str(e)}",
            )

    @staticmethod
    def build_connection_url(
        scheme: str,
        host: str,
        port: int,
        database: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        **params,
    ) -> str:
        """构建标准连接URL"""
        # 基础URL
        url = f"{scheme}://"

        # 添加认证信息
        if username:
            url += username
            if password:
                url += f":{password}"
            url += "@"

        # 添加主机和端口
        url += f"{host}:{port}"

        # 添加数据库
        if database:
            url += f"/{database}"

        # 添加参数
        if params:
            param_str = "&".join([f"{k}={v}" for k, v in params.items()])
            url += f"?{param_str}"

        return url

    @staticmethod
    def extract_error_info(exception: Exception) -> Dict[str, Any]:
        """提取错误信息"""
        return {
            "type": type(exception).__name__,
            "message": str(exception),
            "traceback": traceback.format_exc(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def calculate_data_size(data: Any) -> int:
        """计算数据大小（字节）"""
        try:
            if isinstance(data, (str, bytes)):
                return len(data.encode("utf-8")) if isinstance(data, str) else len(data)
            else:
                # 序列化后计算大小
                serialized = StorageUtils.serialize_data(data)
                return len(serialized)
        except Exception:
            return 0

    @staticmethod
    def format_storage_key(
        layer: str, category: str, identifier: str, timestamp: Optional[datetime] = None
    ) -> str:
        """格式化存储键名"""
        parts = [layer.upper(), category, identifier]

        if timestamp:
            timestamp_str = timestamp.strftime("%Y%m%d")
            parts.append(timestamp_str)

        return ":".join(parts)

    @staticmethod
    def parse_storage_key(key: str) -> Dict[str, str]:
        """解析存储键名"""
        parts = key.split(":")
        result = {
            "layer": parts[0].lower() if len(parts) > 0 else "",
            "category": parts[1] if len(parts) > 1 else "",
            "identifier": parts[2] if len(parts) > 2 else "",
        }

        if len(parts) > 3:
            result["timestamp"] = parts[3]

        return result

    @staticmethod
    def batch_split(items: List[T], batch_size: int = 100) -> List[List[T]]:
        """将列表分批"""
        batches = []
        for i in range(0, len(items), batch_size):
            batches.append(items[i : i + batch_size])
        return batches

    @staticmethod
    async def execute_with_timeout(
        coro_func: Callable[..., T], timeout: float, *args, **kwargs
    ) -> T:
        """执行协程并设置超时"""
        try:
            return await asyncio.wait_for(coro_func(*args, **kwargs), timeout=timeout)
        except asyncio.TimeoutError:
            raise TimeoutError(f"操作超时: {timeout}秒")


class PerformanceCollector:
    """性能指标收集器"""

    def __init__(self):
        self.metrics: Dict[str, List[float]] = {}
        self.logger = logging.getLogger(__name__)

    def record_operation(self, operation: str, duration: float) -> None:
        """记录操作耗时"""
        if operation not in self.metrics:
            self.metrics[operation] = []

        self.metrics[operation].append(duration)

        # 保留最近1000次记录
        if len(self.metrics[operation]) > 1000:
            self.metrics[operation] = self.metrics[operation][-1000:]

    def get_statistics(self, operation: str) -> Optional[Dict[str, float]]:
        """获取操作统计信息"""
        if operation not in self.metrics or not self.metrics[operation]:
            return None

        durations = self.metrics[operation]
        return {
            "count": len(durations),
            "avg": sum(durations) / len(durations),
            "min": min(durations),
            "max": max(durations),
            "p50": self._percentile(durations, 0.5),
            "p90": self._percentile(durations, 0.9),
            "p99": self._percentile(durations, 0.99),
        }

    def _percentile(self, data: List[float], percentile: float) -> float:
        """计算百分位数"""
        sorted_data = sorted(data)
        index = int(percentile * len(sorted_data))
        return sorted_data[min(index, len(sorted_data) - 1)]

    def performance_monitor(self, operation: str):
        """性能监控装饰器"""

        def decorator(func: Callable[..., T]) -> Callable[..., T]:
            @wraps(func)
            async def wrapper(*args, **kwargs) -> T:
                start_time = time.time()
                try:
                    result = await func(*args, **kwargs)
                    return result
                finally:
                    duration = time.time() - start_time
                    self.record_operation(operation, duration)

            return wrapper

        return decorator


# 全局性能收集器实例
global_performance_collector = PerformanceCollector()
