#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-04
Purpose: 数据压缩工具函数
Dependencies: gzip, lz4, zstandard, brotli
Status: Active

Description:
    提供多种压缩算法的统一接口，支持数据压缩、解压缩、
    压缩率分析和算法选择优化。
"""

import gzip
import logging
import time
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

# 压缩库导入 (可选依赖)
try:
    import lz4.frame as lz4

    LZ4_AVAILABLE = True
except ImportError:
    LZ4_AVAILABLE = False

try:
    import zstandard as zstd

    ZSTD_AVAILABLE = True
except ImportError:
    ZSTD_AVAILABLE = False

try:
    import brotli

    BROTLI_AVAILABLE = True
except ImportError:
    BROTLI_AVAILABLE = False

try:
    import snappy

    SNAPPY_AVAILABLE = True
except ImportError:
    SNAPPY_AVAILABLE = False

from L_STORAGE.cold_storage.models.archive_schemas import (
    CompressionStats,
    CompressionType,
)

logger = logging.getLogger(__name__)


# 智能压缩选择器 - Claude-04性能优化
class SmartCompressionSelector:
    """
    智能压缩算法选择器，根据数据特征和性能需求自动选择最优压缩算法

    优化目标：
    - 文本数据：优先选择高压缩比算法 (ZSTD, BROTLI)
    - 二进制数据：优先选择快速算法 (LZ4, SNAPPY)
    - 大文件：采用流式压缩，避免内存溢出
    """

    @staticmethod
    def select_optimal_compression(
        data_size: int,
        data_type: str = "binary",
        priority: str = "balanced",  # "speed", "ratio", "balanced"
    ) -> CompressionType:
        """
        智能选择最优压缩算法

        Args:
            data_size: 数据大小(字节)
            data_type: 数据类型 ("text", "binary", "json", "csv")
            priority: 优化优先级 ("speed", "ratio", "balanced")

        Returns:
            CompressionType: 推荐的压缩算法
        """
        # 超大文件（>100MB）优先考虑速度
        if data_size > 100 * 1024 * 1024:
            if SNAPPY_AVAILABLE and priority == "speed":
                return CompressionType.SNAPPY
            elif LZ4_AVAILABLE:
                return CompressionType.LZ4

        # 文本类数据优先考虑压缩比
        if data_type in ["text", "json", "csv", "log"]:
            if priority == "ratio":
                return (
                    CompressionType.BROTLI if BROTLI_AVAILABLE else CompressionType.ZSTD
                )
            elif priority == "speed":
                return CompressionType.LZ4 if LZ4_AVAILABLE else CompressionType.GZIP
            else:  # balanced
                return CompressionType.ZSTD if ZSTD_AVAILABLE else CompressionType.GZIP

        # 二进制数据平衡选择
        if data_type == "binary":
            if priority == "speed" and LZ4_AVAILABLE:
                return CompressionType.LZ4
            elif priority == "ratio" and ZSTD_AVAILABLE:
                return CompressionType.ZSTD
            else:
                return CompressionType.GZIP  # 默认选择，兼容性最好

        return CompressionType.GZIP  # 保守默认选择

    @staticmethod
    def analyze_compression_efficiency(
        original_size: int, compressed_size: int, compression_time: float
    ) -> Dict[str, float]:
        """
        分析压缩效率指标

        Returns:
            Dict[str, float]: 效率指标
                - compression_ratio: 压缩比 (原始/压缩)
                - space_savings: 空间节省百分比
                - throughput_mbps: 压缩吞吐量(MB/s)
        """
        compression_ratio = (
            original_size / compressed_size if compressed_size > 0 else 1.0
        )
        space_savings = (
            (1 - compressed_size / original_size) * 100 if original_size > 0 else 0.0
        )
        throughput_mbps = (
            (original_size / (1024 * 1024)) / compression_time
            if compression_time > 0
            else 0.0
        )

        return {
            "compression_ratio": compression_ratio,
            "space_savings_percent": space_savings,
            "throughput_mbps": throughput_mbps,
        }


class CompressionLevel:
    """压缩级别常量"""

    FASTEST = 1
    FAST = 3
    BALANCED = 6
    BEST = 9
    MAXIMUM = 22  # zstd支持的最大级别


def smart_compress_data(
    data: bytes, data_type: str = "binary", priority: str = "balanced"
) -> Tuple[bytes, CompressionType, Dict[str, float]]:
    """
    智能压缩数据 - Claude-04优化版本

    Args:
        data: 原始数据
        data_type: 数据类型
        priority: 优化优先级

    Returns:
        Tuple[bytes, CompressionType, Dict]: (压缩数据, 使用的算法, 性能指标)
    """
    if not data:
        return data, CompressionType.NONE, {}

    # 智能选择压缩算法
    selector = SmartCompressionSelector()
    optimal_type = selector.select_optimal_compression(len(data), data_type, priority)

    # 执行压缩并计时
    start_time = time.time()
    compressed_data = compress_data(data, optimal_type)
    compression_time = time.time() - start_time

    # 分析压缩效率
    efficiency = selector.analyze_compression_efficiency(
        len(data), len(compressed_data), compression_time
    )

    logger.info(
        f"智能压缩完成: {optimal_type.value}, 压缩比={efficiency['compression_ratio']:.2f}, "
        f"节省空间={efficiency['space_savings_percent']:.1f}%, "
        f"吞吐量={efficiency['throughput_mbps']:.1f}MB/s"
    )

    return compressed_data, optimal_type, efficiency


def compress_data(
    data: bytes, compression_type: CompressionType, level: int = 6
) -> bytes:
    """
    压缩数据

    Args:
        data: 原始数据
        compression_type: 压缩类型
        level: 压缩级别

    Returns:
        bytes: 压缩后的数据

    Raises:
        ValueError: 不支持的压缩类型
        RuntimeError: 压缩失败
    """
    if not data:
        return data

    try:
        if compression_type == CompressionType.NONE:
            return data

        elif compression_type == CompressionType.GZIP:
            return gzip.compress(data, compresslevel=min(level, 9))

        elif compression_type == CompressionType.LZ4:
            if not LZ4_AVAILABLE:
                raise ValueError("LZ4库未安装")
            return lz4.compress(data)

        elif compression_type == CompressionType.ZSTD:
            if not ZSTD_AVAILABLE:
                raise ValueError("Zstandard库未安装")
            cctx = zstd.ZstdCompressor(level=min(level, 22))
            return cctx.compress(data)

        elif compression_type == CompressionType.BROTLI:
            if not BROTLI_AVAILABLE:
                raise ValueError("Brotli库未安装")
            return brotli.compress(data, quality=min(level, 11))

        elif compression_type == CompressionType.SNAPPY:
            if not SNAPPY_AVAILABLE:
                raise ValueError("Snappy库未安装")
            return snappy.compress(data)

        else:
            raise ValueError(f"不支持的压缩类型: {compression_type}")

    except Exception as e:
        logger.error(f"数据压缩失败: {e}")
        raise RuntimeError(f"压缩失败: {str(e)}") from e


def decompress_data(compressed_data: bytes, compression_type: CompressionType) -> bytes:
    """
    解压数据

    Args:
        compressed_data: 压缩数据
        compression_type: 压缩类型

    Returns:
        bytes: 解压后的数据

    Raises:
        ValueError: 不支持的压缩类型
        RuntimeError: 解压失败
    """
    if not compressed_data:
        return compressed_data

    try:
        if compression_type == CompressionType.NONE:
            return compressed_data

        elif compression_type == CompressionType.GZIP:
            return gzip.decompress(compressed_data)

        elif compression_type == CompressionType.LZ4:
            if not LZ4_AVAILABLE:
                raise ValueError("LZ4库未安装")
            return lz4.decompress(compressed_data)

        elif compression_type == CompressionType.ZSTD:
            if not ZSTD_AVAILABLE:
                raise ValueError("Zstandard库未安装")
            dctx = zstd.ZstdDecompressor()
            return dctx.decompress(compressed_data)

        elif compression_type == CompressionType.BROTLI:
            if not BROTLI_AVAILABLE:
                raise ValueError("Brotli库未安装")
            return brotli.decompress(compressed_data)

        elif compression_type == CompressionType.SNAPPY:
            if not SNAPPY_AVAILABLE:
                raise ValueError("Snappy库未安装")
            return snappy.decompress(compressed_data)

        else:
            raise ValueError(f"不支持的压缩类型: {compression_type}")

    except Exception as e:
        logger.error(f"数据解压失败: {e}")
        raise RuntimeError(f"解压失败: {str(e)}") from e


async def get_optimal_compression(
    data: bytes, priority: str = "balanced"  # "speed", "ratio", "balanced"
) -> CompressionType:
    """
    根据数据特征选择最佳压缩算法

    Args:
        data: 数据样本
        priority: 优化优先级

    Returns:
        CompressionType: 推荐的压缩类型
    """
    if len(data) < 1024:  # 小于1KB的数据不压缩
        return CompressionType.NONE

    # 快速采样分析 (只分析前64KB)
    sample_data = data[:65536]
    sample_size = len(sample_data)

    # 计算数据熵 (简单估算)
    byte_counts = {}
    for byte in sample_data:
        byte_counts[byte] = byte_counts.get(byte, 0) + 1

    # 计算熵值
    entropy = 0.0
    for count in byte_counts.values():
        prob = count / sample_size
        if prob > 0:
            entropy -= prob * (prob.bit_length() - 1)

    # 根据数据特征和优先级选择算法
    if priority == "speed":
        if entropy < 6.0:  # 低熵数据，压缩效果好
            return CompressionType.LZ4 if LZ4_AVAILABLE else CompressionType.GZIP
        else:  # 高熵数据，重点考虑速度
            return CompressionType.LZ4 if LZ4_AVAILABLE else CompressionType.NONE

    elif priority == "ratio":
        if entropy < 5.0:  # 非常低熵，用最好的压缩
            return (
                CompressionType.BROTLI
                if BROTLI_AVAILABLE
                else CompressionType.ZSTD if ZSTD_AVAILABLE else CompressionType.GZIP
            )
        elif entropy < 7.0:  # 中等熵
            return CompressionType.ZSTD if ZSTD_AVAILABLE else CompressionType.GZIP
        else:  # 高熵数据，压缩意义不大
            return CompressionType.NONE

    else:  # balanced
        if entropy < 5.5:  # 低熵数据
            return CompressionType.ZSTD if ZSTD_AVAILABLE else CompressionType.GZIP
        elif entropy < 7.5:  # 中等熵
            return CompressionType.LZ4 if LZ4_AVAILABLE else CompressionType.GZIP
        else:  # 高熵数据
            return CompressionType.NONE


async def benchmark_compression_algorithms(
    data: bytes, algorithms: Optional[List[CompressionType]] = None
) -> Dict[CompressionType, CompressionStats]:
    """
    测试不同压缩算法的性能

    Args:
        data: 测试数据
        algorithms: 要测试的算法列表

    Returns:
        Dict[CompressionType, CompressionStats]: 各算法性能统计
    """
    if algorithms is None:
        algorithms = [
            CompressionType.GZIP,
            CompressionType.LZ4,
            CompressionType.ZSTD,
            CompressionType.BROTLI,
        ]

    results = {}

    for algo in algorithms:
        try:
            # 测试压缩
            start_time = time.time()
            compressed = compress_data(data, algo)
            compression_time = (time.time() - start_time) * 1000

            # 测试解压
            start_time = time.time()
            decompressed = decompress_data(compressed, algo)
            decompression_time = (time.time() - start_time) * 1000

            # 验证数据完整性
            if decompressed != data:
                logger.error(f"压缩算法{algo}数据完整性验证失败")
                continue

            stats = CompressionStats(
                algorithm=algo,
                original_size=len(data),
                compressed_size=len(compressed),
                compression_ratio=len(compressed) / len(data),
                compression_time_ms=compression_time,
                decompression_time_ms=decompression_time,
            )

            results[algo] = stats

        except Exception as e:
            logger.warning(f"压缩算法{algo}测试失败: {e}")

    return results


async def estimate_compression_benefit(
    file_size_bytes: int, data_type: str = "json"
) -> Dict[str, Any]:
    """
    估算压缩收益

    Args:
        file_size_bytes: 文件大小
        data_type: 数据类型

    Returns:
        Dict[str, Any]: 压缩收益估算
    """
    # 基于数据类型的典型压缩比
    typical_ratios = {
        "json": 0.15,  # JSON文本压缩效果很好
        "csv": 0.20,  # CSV文本压缩效果好
        "xml": 0.10,  # XML文本压缩效果最好
        "binary": 0.80,  # 二进制文件压缩效果有限
        "image": 0.95,  # 图片已压缩，效果很差
        "video": 0.98,  # 视频已压缩，几乎无效果
        "log": 0.25,  # 日志文件压缩效果好
        "unknown": 0.50,  # 未知类型，保守估计
    }

    compression_ratio = typical_ratios.get(data_type.lower(), 0.50)
    compressed_size = int(file_size_bytes * compression_ratio)
    space_saved = file_size_bytes - compressed_size
    space_saved_percentage = (space_saved / file_size_bytes) * 100

    return {
        "original_size_bytes": file_size_bytes,
        "estimated_compressed_size_bytes": compressed_size,
        "estimated_space_saved_bytes": space_saved,
        "estimated_space_saved_percentage": space_saved_percentage,
        "recommended_algorithm": (
            await get_optimal_compression(b"", "balanced")
            if file_size_bytes > 0
            else CompressionType.NONE
        ),
        "compression_worthwhile": space_saved_percentage > 10,  # 节省超过10%才值得压缩
        "data_type": data_type,
    }


def get_compression_algorithm_info() -> Dict[str, Dict[str, Any]]:
    """
    获取支持的压缩算法信息

    Returns:
        Dict[str, Dict[str, Any]]: 算法信息
    """
    algorithms = {
        "gzip": {
            "available": True,
            "speed": "medium",
            "ratio": "good",
            "cpu_usage": "medium",
            "memory_usage": "low",
            "description": "通用压缩，兼容性最好",
        },
        "lz4": {
            "available": LZ4_AVAILABLE,
            "speed": "fastest",
            "ratio": "fair",
            "cpu_usage": "low",
            "memory_usage": "low",
            "description": "极速压缩，适合实时场景",
        },
        "zstd": {
            "available": ZSTD_AVAILABLE,
            "speed": "fast",
            "ratio": "excellent",
            "cpu_usage": "medium",
            "memory_usage": "medium",
            "description": "现代算法，速度和压缩率平衡最佳",
        },
        "brotli": {
            "available": BROTLI_AVAILABLE,
            "speed": "slow",
            "ratio": "excellent",
            "cpu_usage": "high",
            "memory_usage": "high",
            "description": "最佳压缩率，适合长期存储",
        },
        "snappy": {
            "available": SNAPPY_AVAILABLE,
            "speed": "very_fast",
            "ratio": "poor",
            "cpu_usage": "very_low",
            "memory_usage": "low",
            "description": "谷歌开发，极速但压缩率一般",
        },
    }

    return algorithms


async def auto_select_compression(
    data_size_bytes: int,
    data_type: str = "unknown",
    performance_priority: str = "balanced",
) -> Tuple[CompressionType, int]:
    """
    自动选择最佳压缩算法和级别

    Args:
        data_size_bytes: 数据大小
        data_type: 数据类型
        performance_priority: 性能优先级

    Returns:
        Tuple[CompressionType, int]: (压缩类型, 压缩级别)
    """
    # 小文件不压缩
    if data_size_bytes < 1024:  # < 1KB
        return CompressionType.NONE, 0

    # 根据数据类型预判压缩效果
    high_compression_types = ["json", "csv", "xml", "log", "text"]
    low_compression_types = ["image", "video", "audio", "zip", "gz"]

    data_type_lower = data_type.lower()

    if data_type_lower in low_compression_types:
        # 已压缩的数据类型，不再压缩
        return CompressionType.NONE, 0

    # 根据性能优先级选择算法
    if performance_priority == "speed":
        # 优先考虑速度
        if LZ4_AVAILABLE:
            return CompressionType.LZ4, CompressionLevel.FASTEST
        else:
            return CompressionType.GZIP, CompressionLevel.FAST

    elif performance_priority == "ratio":
        # 优先考虑压缩率
        if data_type_lower in high_compression_types:
            if BROTLI_AVAILABLE:
                return CompressionType.BROTLI, CompressionLevel.BEST
            elif ZSTD_AVAILABLE:
                return CompressionType.ZSTD, CompressionLevel.BEST
            else:
                return CompressionType.GZIP, CompressionLevel.BEST
        else:
            if ZSTD_AVAILABLE:
                return CompressionType.ZSTD, CompressionLevel.BALANCED
            else:
                return CompressionType.GZIP, CompressionLevel.BALANCED

    else:  # balanced
        # 平衡速度和压缩率
        if data_size_bytes < 1024 * 1024:  # < 1MB
            if LZ4_AVAILABLE:
                return CompressionType.LZ4, CompressionLevel.BALANCED
            else:
                return CompressionType.GZIP, CompressionLevel.FAST
        else:  # >= 1MB
            if ZSTD_AVAILABLE:
                return CompressionType.ZSTD, CompressionLevel.BALANCED
            else:
                return CompressionType.GZIP, CompressionLevel.BALANCED


async def compress_with_stats(
    data: bytes, compression_type: CompressionType, level: int = 6
) -> Tuple[bytes, CompressionStats]:
    """
    压缩数据并返回详细统计

    Args:
        data: 原始数据
        compression_type: 压缩类型
        level: 压缩级别

    Returns:
        Tuple[bytes, CompressionStats]: (压缩数据, 统计信息)
    """
    start_time = time.time()

    try:
        compressed_data = compress_data(data, compression_type, level)
        compression_time = (time.time() - start_time) * 1000

        # 验证解压
        decompress_start = time.time()
        decompressed = decompress_data(compressed_data, compression_type)
        decompression_time = (time.time() - decompress_start) * 1000

        # 验证数据完整性
        if decompressed != data:
            raise RuntimeError("压缩后数据完整性验证失败")

        stats = CompressionStats(
            algorithm=compression_type,
            original_size=len(data),
            compressed_size=len(compressed_data),
            compression_ratio=(
                len(compressed_data) / len(data) if len(data) > 0 else 1.0
            ),
            compression_time_ms=compression_time,
            decompression_time_ms=decompression_time,
        )

        return compressed_data, stats

    except Exception as e:
        logger.error(f"压缩统计分析失败: {e}")
        raise


async def batch_compress_objects(
    objects_data: List[Tuple[bytes, str]],  # (data, object_name)
    compression_type: Optional[CompressionType] = None,
    max_concurrent: int = 5,
) -> List[Tuple[bytes, CompressionStats]]:
    """
    批量压缩对象

    Args:
        objects_data: 对象数据列表
        compression_type: 压缩类型，None则自动选择
        max_concurrent: 最大并发数

    Returns:
        List[Tuple[bytes, CompressionStats]]: 压缩结果列表
    """
    semaphore = asyncio.Semaphore(max_concurrent)

    async def compress_single(data: bytes, object_name: str):
        async with semaphore:
            try:
                # 自动选择压缩算法
                if compression_type is None:
                    file_ext = (
                        object_name.split(".")[-1].lower()
                        if "." in object_name
                        else "unknown"
                    )
                    selected_type, level = await auto_select_compression(
                        len(data), file_ext, "balanced"
                    )
                else:
                    selected_type, level = compression_type, 6

                return await compress_with_stats(data, selected_type, level)

            except Exception as e:
                logger.error(f"批量压缩失败 {object_name}: {e}")
                # 返回原始数据和空统计
                empty_stats = CompressionStats(
                    algorithm=CompressionType.NONE,
                    original_size=len(data),
                    compressed_size=len(data),
                    compression_ratio=1.0,
                    compression_time_ms=0.0,
                )
                return data, empty_stats

    tasks = [compress_single(data, name) for data, name in objects_data]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 处理异常结果
    final_results = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            data, name = objects_data[i]
            empty_stats = CompressionStats(
                algorithm=CompressionType.NONE,
                original_size=len(data),
                compressed_size=len(data),
                compression_ratio=1.0,
                compression_time_ms=0.0,
            )
            final_results.append((data, empty_stats))
        else:
            final_results.append(result)

    return final_results


async def analyze_compression_savings(
    bucket_name: str, object_list: List[Any], sample_ratio: float = 0.1  # 对象列表
) -> Dict[str, Any]:
    """
    分析压缩节省空间潜力

    Args:
        bucket_name: 存储桶名称
        object_list: 对象列表
        sample_ratio: 采样比例

    Returns:
        Dict[str, Any]: 压缩分析结果
    """
    try:
        total_objects = len(object_list)
        sample_count = max(1, int(total_objects * sample_ratio))

        # 随机采样
        import random

        sample_objects = random.sample(object_list, min(sample_count, total_objects))

        # 模拟压缩测试 (实际应该下载样本数据测试)
        total_original_size = sum(obj.size for obj in object_list)
        sample_original_size = sum(obj.size for obj in sample_objects)

        # 基于文件类型估算压缩比
        estimated_compression_ratio = 0.3  # 保守估计

        # 根据对象名称分析数据类型
        json_files = sum(
            1 for obj in sample_objects if obj.object_name.endswith(".json")
        )
        csv_files = sum(1 for obj in sample_objects if obj.object_name.endswith(".csv"))

        if json_files > sample_count * 0.5:  # 超过50%是JSON
            estimated_compression_ratio = 0.15  # JSON压缩效果很好
        elif csv_files > sample_count * 0.5:  # 超过50%是CSV
            estimated_compression_ratio = 0.20  # CSV压缩效果好

        estimated_compressed_size = int(
            total_original_size * estimated_compression_ratio
        )
        estimated_savings = total_original_size - estimated_compressed_size
        savings_percentage = (estimated_savings / total_original_size) * 100

        return {
            "bucket_name": bucket_name,
            "analysis_summary": {
                "total_objects": total_objects,
                "sampled_objects": sample_count,
                "sample_ratio": sample_ratio,
                "total_size_bytes": total_original_size,
                "total_size_gb": total_original_size / (1024**3),
                "estimated_compressed_size_bytes": estimated_compressed_size,
                "estimated_compressed_size_gb": estimated_compressed_size / (1024**3),
                "estimated_savings_bytes": estimated_savings,
                "estimated_savings_gb": estimated_savings / (1024**3),
                "estimated_savings_percentage": savings_percentage,
                "estimated_compression_ratio": estimated_compression_ratio,
            },
            "file_type_distribution": {
                "json_files": json_files,
                "csv_files": csv_files,
                "other_files": sample_count - json_files - csv_files,
            },
            "recommendations": {
                "enable_compression": savings_percentage > 20,
                "recommended_algorithm": "zstd" if savings_percentage > 30 else "lz4",
                "priority_level": (
                    "high"
                    if savings_percentage > 50
                    else "medium" if savings_percentage > 20 else "low"
                ),
            },
            "analysis_time": datetime.now().isoformat(),
        }

    except Exception as e:
        logger.error(f"压缩分析失败: {e}")
        return {
            "bucket_name": bucket_name,
            "error": str(e),
            "analysis_time": datetime.now().isoformat(),
        }
