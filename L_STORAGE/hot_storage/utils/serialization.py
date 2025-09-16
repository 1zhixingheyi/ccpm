#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-01
Purpose: Redis高性能序列化工具
Dependencies: pickle, json, msgpack, lz4, gzip
Status: Active

Description:
    为Redis缓存提供高性能序列化和压缩工具，支持多种序列化格式和压缩算法，
    自动选择最优策略以实现<1ms序列化性能目标。
"""

import gzip
import json
import logging
import pickle
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, Type, Union

import lz4.frame

try:
    import msgpack

    HAS_MSGPACK = True
except ImportError:
    HAS_MSGPACK = False
    msgpack = None

try:
    import zstandard as zstd

    HAS_ZSTD = True
except ImportError:
    HAS_ZSTD = False
    zstd = None

from L_STORAGE.hot_storage.models.cache_schemas import (
    CompressionAlgorithm,
    CompressionPolicy,
    SerializationFormat,
)

logger = logging.getLogger(__name__)


class SerializationError(Exception):
    """序列化异常"""

    pass


class CompressionError(Exception):
    """压缩异常"""

    pass


class OptimalSerializer:
    """
    最优序列化器
    根据数据类型和大小自动选择最佳序列化方案
    """

    def __init__(self):
        self._format_stats: Dict[str, Dict[str, float]] = {}

    def detect_optimal_format(self, obj: Any) -> SerializationFormat:
        """
        检测最优序列化格式

        Args:
            obj: 待序列化对象

        Returns:
            SerializationFormat: 最优格式
        """
        try:
            obj_type = type(obj).__name__

            # 基于数据类型的启发式选择
            if obj_type in ["dict", "list"] and self._is_json_safe(obj):
                return SerializationFormat.JSON
            elif obj_type in ["int", "float", "str", "bool"]:
                return SerializationFormat.JSON
            elif HAS_MSGPACK and self._is_numeric_heavy(obj):
                return SerializationFormat.MSGPACK
            else:
                return SerializationFormat.PICKLE

        except Exception:
            return SerializationFormat.PICKLE  # 保守选择

    def _is_json_safe(self, obj: Any) -> bool:
        """检查对象是否JSON安全"""
        try:
            json.dumps(obj)
            return True
        except (TypeError, ValueError):
            return False

    def _is_numeric_heavy(self, obj: Any) -> bool:
        """检查对象是否数值密集型"""
        if isinstance(obj, (list, tuple)):
            numeric_count = sum(1 for x in obj[:10] if isinstance(x, (int, float)))
            return numeric_count / min(len(obj), 10) > 0.7
        elif isinstance(obj, dict):
            numeric_count = sum(
                1 for v in list(obj.values())[:10] if isinstance(v, (int, float))
            )
            return numeric_count / min(len(obj), 10) > 0.7
        return False


def serialize_for_redis(
    obj: Any,
    format_type: Union[str, SerializationFormat] = SerializationFormat.MSGPACK,
    compression: Optional[CompressionPolicy] = None,
) -> bytes:
    """
    为Redis序列化对象

    Args:
        obj: 待序列化对象
        format_type: 序列化格式
        compression: 压缩策略

    Returns:
        bytes: 序列化后的字节数据

    Raises:
        SerializationError: 序列化失败
    """
    start_time = time.time()

    try:
        # 转换格式类型
        if isinstance(format_type, str):
            format_type = SerializationFormat(format_type)

        # 执行序列化
        if format_type == SerializationFormat.JSON:
            data = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode(
                "utf-8"
            )
        elif format_type == SerializationFormat.PICKLE:
            data = pickle.dumps(obj, protocol=pickle.HIGHEST_PROTOCOL)
        elif format_type == SerializationFormat.MSGPACK and HAS_MSGPACK:
            data = msgpack.packb(obj, use_bin_type=True)
        else:
            # 回退到pickle
            data = pickle.dumps(obj, protocol=pickle.HIGHEST_PROTOCOL)

        # 应用压缩
        if compression and compression.should_compress(len(data)):
            data = compress_data(
                data, compression.algorithm, compression.compression_level
            )
            # 在数据前添加压缩标记
            data = b"COMPRESSED:" + compression.algorithm.encode("ascii") + b":" + data

        duration = time.time() - start_time

        if duration > 0.001:  # 超过1ms记录警告
            logger.warning(
                f"序列化耗时较长: {duration*1000:.2f}ms, 格式: {format_type}"
            )

        return data

    except Exception as e:
        raise SerializationError(f"序列化失败: {e}") from e


def deserialize_from_redis(
    data: bytes,
    format_type: Union[str, SerializationFormat] = SerializationFormat.MSGPACK,
    compression: Optional[CompressionPolicy] = None,
) -> Any:
    """
    从Redis反序列化对象

    Args:
        data: 序列化的字节数据
        format_type: 序列化格式
        compression: 压缩策略

    Returns:
        Any: 反序列化的对象

    Raises:
        SerializationError: 反序列化失败
    """
    start_time = time.time()

    try:
        # 检查是否有压缩标记
        if data.startswith(b"COMPRESSED:"):
            # 解析压缩算法
            parts = data.split(b":", 2)
            if len(parts) == 3:
                compression_algo = parts[1].decode("ascii")
                compressed_data = parts[2]
                data = decompress_data(compressed_data, compression_algo)

        # 转换格式类型
        if isinstance(format_type, str):
            format_type = SerializationFormat(format_type)

        # 执行反序列化
        if format_type == SerializationFormat.JSON:
            obj = json.loads(data.decode("utf-8"))
        elif format_type == SerializationFormat.PICKLE:
            obj = pickle.loads(data)
        elif format_type == SerializationFormat.MSGPACK and HAS_MSGPACK:
            obj = msgpack.unpackb(data, raw=False, strict_map_key=False)
        else:
            # 回退到pickle
            obj = pickle.loads(data)

        duration = time.time() - start_time

        if duration > 0.001:  # 超过1ms记录警告
            logger.warning(
                f"反序列化耗时较长: {duration*1000:.2f}ms, 格式: {format_type}"
            )

        return obj

    except Exception as e:
        raise SerializationError(f"反序列化失败: {e}") from e


def compress_data(
    data: bytes, algorithm: Union[str, CompressionAlgorithm], level: int = 3
) -> bytes:
    """
    压缩数据

    Args:
        data: 原始数据
        algorithm: 压缩算法
        level: 压缩级别

    Returns:
        bytes: 压缩后的数据

    Raises:
        CompressionError: 压缩失败
    """
    try:
        if isinstance(algorithm, str):
            algorithm = CompressionAlgorithm(algorithm)

        if algorithm == CompressionAlgorithm.GZIP:
            return gzip.compress(data, compresslevel=level)
        elif algorithm == CompressionAlgorithm.LZ4:
            return lz4.frame.compress(data, compression_level=level)
        elif algorithm == CompressionAlgorithm.ZSTD and HAS_ZSTD:
            cctx = zstd.ZstdCompressor(level=level)
            return cctx.compress(data)
        elif algorithm == CompressionAlgorithm.NONE:
            return data
        else:
            raise CompressionError(f"不支持的压缩算法: {algorithm}")

    except Exception as e:
        raise CompressionError(f"压缩失败: {e}") from e


def decompress_data(data: bytes, algorithm: Union[str, CompressionAlgorithm]) -> bytes:
    """
    解压数据

    Args:
        data: 压缩的数据
        algorithm: 压缩算法

    Returns:
        bytes: 解压后的数据

    Raises:
        CompressionError: 解压失败
    """
    try:
        if isinstance(algorithm, str):
            algorithm = CompressionAlgorithm(algorithm)

        if algorithm == CompressionAlgorithm.GZIP:
            return gzip.decompress(data)
        elif algorithm == CompressionAlgorithm.LZ4:
            return lz4.frame.decompress(data)
        elif algorithm == CompressionAlgorithm.ZSTD and HAS_ZSTD:
            dctx = zstd.ZstdDecompressor()
            return dctx.decompress(data)
        elif algorithm == CompressionAlgorithm.NONE:
            return data
        else:
            raise CompressionError(f"不支持的解压算法: {algorithm}")

    except Exception as e:
        raise CompressionError(f"解压失败: {e}") from e


def get_optimal_serializer(
    sample_data: Any, size_threshold: int = 1024, performance_priority: bool = True
) -> Tuple[SerializationFormat, Optional[CompressionAlgorithm]]:
    """
    获取最优序列化器配置

    Args:
        sample_data: 样本数据
        size_threshold: 压缩阈值(字节)
        performance_priority: 是否优先考虑性能

    Returns:
        Tuple[SerializationFormat, Optional[CompressionAlgorithm]]: 最优配置
    """
    try:
        # 测试各种序列化格式的性能
        format_results = {}

        for fmt in [
            SerializationFormat.JSON,
            SerializationFormat.PICKLE,
            SerializationFormat.MSGPACK,
        ]:
            if fmt == SerializationFormat.MSGPACK and not HAS_MSGPACK:
                continue

            try:
                start_time = time.time()
                serialized = serialize_for_redis(sample_data, fmt)
                serialize_time = time.time() - start_time

                start_time = time.time()
                deserialize_from_redis(serialized, fmt)
                deserialize_time = time.time() - start_time

                format_results[fmt] = {
                    "size": len(serialized),
                    "serialize_time": serialize_time,
                    "deserialize_time": deserialize_time,
                    "total_time": serialize_time + deserialize_time,
                }

            except Exception as e:
                logger.debug(f"格式 {fmt} 测试失败: {e}")
                continue

        if not format_results:
            return SerializationFormat.PICKLE, None

        # 选择最优格式
        if performance_priority:
            # 优先考虑速度
            best_format = min(
                format_results.keys(), key=lambda f: format_results[f]["total_time"]
            )
        else:
            # 优先考虑大小
            best_format = min(
                format_results.keys(), key=lambda f: format_results[f]["size"]
            )

        # 确定压缩算法
        best_size = format_results[best_format]["size"]
        compression_algo = None

        if best_size > size_threshold:
            if performance_priority:
                compression_algo = CompressionAlgorithm.LZ4  # 速度优先
            else:
                compression_algo = (
                    CompressionAlgorithm.ZSTD if HAS_ZSTD else CompressionAlgorithm.GZIP
                )  # 压缩比优先

        return best_format, compression_algo

    except Exception as e:
        logger.error(f"获取最优序列化器失败: {e}")
        return SerializationFormat.PICKLE, None


async def benchmark_serialization_formats(
    test_data: List[Any], iterations: int = 100
) -> Dict[str, Dict[str, float]]:
    """
    基准测试序列化格式性能

    Args:
        test_data: 测试数据列表
        iterations: 迭代次数

    Returns:
        Dict: 格式性能统计 {format: {serialize_time, deserialize_time, size, ops_per_sec}}
    """
    results = {}

    formats_to_test = [SerializationFormat.JSON, SerializationFormat.PICKLE]

    if HAS_MSGPACK:
        formats_to_test.append(SerializationFormat.MSGPACK)

    for format_type in formats_to_test:
        try:
            serialize_times = []
            deserialize_times = []
            sizes = []

            for data_item in test_data[: min(len(test_data), iterations)]:
                # 序列化测试
                start_time = time.time()
                serialized = serialize_for_redis(data_item, format_type)
                serialize_time = time.time() - start_time
                serialize_times.append(serialize_time)
                sizes.append(len(serialized))

                # 反序列化测试
                start_time = time.time()
                deserialize_from_redis(serialized, format_type)
                deserialize_time = time.time() - start_time
                deserialize_times.append(deserialize_time)

            # 计算统计信息
            if serialize_times and deserialize_times:
                avg_serialize_time = sum(serialize_times) / len(serialize_times)
                avg_deserialize_time = sum(deserialize_times) / len(deserialize_times)
                avg_size = sum(sizes) / len(sizes)
                total_time = avg_serialize_time + avg_deserialize_time

                results[format_type.value] = {
                    "avg_serialize_time_ms": avg_serialize_time * 1000,
                    "avg_deserialize_time_ms": avg_deserialize_time * 1000,
                    "avg_total_time_ms": total_time * 1000,
                    "avg_size_bytes": avg_size,
                    "ops_per_second": 1.0 / total_time if total_time > 0 else 0,
                    "size_efficiency": 1.0 / avg_size if avg_size > 0 else 0,
                    "iterations": len(serialize_times),
                }

        except Exception as e:
            logger.warning(f"格式 {format_type} 基准测试失败: {e}")
            continue

    return results


def calculate_compression_benefit(
    original_data: bytes,
    compressed_data: bytes,
    compression_time: float,
    decompression_time: float,
) -> Dict[str, Union[float, bool]]:
    """
    计算压缩收益

    Args:
        original_data: 原始数据
        compressed_data: 压缩后数据
        compression_time: 压缩耗时(秒)
        decompression_time: 解压耗时(秒)

    Returns:
        Dict: 压缩收益分析
    """
    original_size = len(original_data)
    compressed_size = len(compressed_data)

    if original_size == 0:
        return {"error": "原始数据为空"}

    compression_ratio = compressed_size / original_size
    size_saved_bytes = original_size - compressed_size
    size_saved_ratio = size_saved_bytes / original_size

    # 网络传输时间估算 (假设100Mbps带宽)
    bandwidth_mbps = 100
    bytes_per_second = bandwidth_mbps * 1024 * 1024 / 8

    original_transfer_time = original_size / bytes_per_second
    compressed_transfer_time = compressed_size / bytes_per_second
    transfer_time_saved = original_transfer_time - compressed_transfer_time

    # 总体时间开销
    total_compression_overhead = compression_time + decompression_time
    net_time_benefit = transfer_time_saved - total_compression_overhead

    return {
        "compression_ratio": compression_ratio,
        "size_saved_bytes": size_saved_bytes,
        "size_saved_ratio": size_saved_ratio,
        "compression_time_ms": compression_time * 1000,
        "decompression_time_ms": decompression_time * 1000,
        "total_overhead_ms": total_compression_overhead * 1000,
        "transfer_time_saved_ms": transfer_time_saved * 1000,
        "net_benefit_ms": net_time_benefit * 1000,
        "is_beneficial": net_time_benefit > 0,
        "compression_efficiency": (
            size_saved_ratio / total_compression_overhead
            if total_compression_overhead > 0
            else 0
        ),
    }


class SmartSerializer:
    """
    智能序列化器
    根据历史性能数据动态选择最优序列化方案
    """

    def __init__(self):
        self.performance_cache: Dict[str, Dict[str, float]] = {}
        self.optimal_serializer = OptimalSerializer()

    async def smart_serialize(
        self, obj: Any, data_hint: Optional[str] = None
    ) -> Tuple[bytes, str]:
        """
        智能序列化

        Args:
            obj: 待序列化对象
            data_hint: 数据类型提示

        Returns:
            Tuple[bytes, str]: (序列化数据, 使用的格式)
        """
        try:
            # 生成数据特征键
            feature_key = self._generate_feature_key(obj, data_hint)

            # 查找缓存的最优格式
            if feature_key in self.performance_cache:
                cached_perf = self.performance_cache[feature_key]
                best_format = min(cached_perf.keys(), key=lambda f: cached_perf[f])
                format_type = SerializationFormat(best_format)
            else:
                # 使用启发式检测
                format_type = self.optimal_serializer.detect_optimal_format(obj)

            # 执行序列化
            serialized_data = serialize_for_redis(obj, format_type)

            return serialized_data, format_type.value

        except Exception as e:
            logger.error(f"智能序列化失败: {e}")
            # 回退到安全的pickle格式
            return (
                serialize_for_redis(obj, SerializationFormat.PICKLE),
                SerializationFormat.PICKLE.value,
            )

    def _generate_feature_key(self, obj: Any, hint: Optional[str]) -> str:
        """生成数据特征键用于性能缓存"""
        obj_type = type(obj).__name__

        if hint:
            return f"{hint}_{obj_type}"

        # 根据数据特征生成键
        if isinstance(obj, dict):
            key_types = set(type(k).__name__ for k in obj.keys())
            value_types = set(type(v).__name__ for v in obj.values())
            return f"dict_k{len(key_types)}_v{len(value_types)}"
        elif isinstance(obj, (list, tuple)):
            if obj:
                element_types = set(type(x).__name__ for x in obj[:5])  # 采样前5个元素
                return f"{obj_type}_e{len(element_types)}_n{len(obj)}"
            else:
                return f"{obj_type}_empty"
        else:
            return obj_type

    async def update_performance_cache(
        self, feature_key: str, format_type: str, performance_score: float
    ) -> None:
        """更新性能缓存"""
        if feature_key not in self.performance_cache:
            self.performance_cache[feature_key] = {}

        self.performance_cache[feature_key][format_type] = performance_score

        # 限制缓存大小
        if len(self.performance_cache) > 1000:
            # 移除最旧的条目
            oldest_key = min(self.performance_cache.keys())
            del self.performance_cache[oldest_key]


# 全局智能序列化器实例
_global_smart_serializer = SmartSerializer()


def get_smart_serializer() -> SmartSerializer:
    """获取全局智能序列化器实例"""
    return _global_smart_serializer
