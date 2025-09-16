#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-04
Purpose: MinIO工具函数集合
Dependencies: minio, asyncio, datetime
Status: Active

Description:
    MinIO对象存储的工具函数集合，提供连接检查、URL生成、
    对象操作等常用功能的封装。
"""

import asyncio
import hashlib
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from minio import Minio
from minio.error import S3Error

logger = logging.getLogger(__name__)


async def minio_bucket_exists(client: Minio, bucket_name: str) -> bool:
    """
    异步检查存储桶是否存在

    Args:
        client: MinIO客户端
        bucket_name: 存储桶名称

    Returns:
        bool: 存在返回True
    """
    try:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, client.bucket_exists, bucket_name)
    except Exception as e:
        logger.error(f"检查存储桶存在性失败: {e}")
        return False


async def minio_object_exists(
    client: Minio, bucket_name: str, object_name: str
) -> bool:
    """
    异步检查对象是否存在

    Args:
        client: MinIO客户端
        bucket_name: 存储桶名称
        object_name: 对象名称

    Returns:
        bool: 存在返回True
    """
    try:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, client.stat_object, bucket_name, object_name)
        return True
    except S3Error as e:
        if e.code == "NoSuchKey":
            return False
        logger.error(f"检查对象存在性失败: {e}")
        return False
    except Exception as e:
        logger.error(f"检查对象存在性异常: {e}")
        return False


async def generate_presigned_url(
    client: Minio,
    bucket_name: str,
    object_name: str,
    method: str = "GET",
    expires: int = 3600,
) -> str:
    """
    异步生成预签名URL

    Args:
        client: MinIO客户端
        bucket_name: 存储桶名称
        object_name: 对象名称
        method: HTTP方法
        expires: 过期时间(秒)

    Returns:
        str: 预签名URL
    """
    try:
        loop = asyncio.get_event_loop()
        expires_timedelta = timedelta(seconds=expires)

        if method.upper() == "GET":
            url = await loop.run_in_executor(
                None,
                client.presigned_get_object,
                bucket_name,
                object_name,
                expires_timedelta,
            )
        elif method.upper() == "PUT":
            url = await loop.run_in_executor(
                None,
                client.presigned_put_object,
                bucket_name,
                object_name,
                expires_timedelta,
            )
        else:
            raise ValueError(f"不支持的HTTP方法: {method}")

        return url

    except Exception as e:
        logger.error(f"生成预签名URL失败: {e}")
        raise


async def validate_bucket_name(bucket_name: str) -> bool:
    """
    验证存储桶名称是否符合规范

    Args:
        bucket_name: 存储桶名称

    Returns:
        bool: 有效返回True
    """
    import re

    # MinIO存储桶命名规范
    if not bucket_name:
        return False

    # 长度检查 (3-63字符)
    if len(bucket_name) < 3 or len(bucket_name) > 63:
        return False

    # 字符检查 (小写字母、数字、连字符、点)
    if not re.match(r"^[a-z0-9.-]+$", bucket_name):
        return False

    # 不能以点或连字符开头/结尾
    if bucket_name.startswith(".") or bucket_name.endswith("."):
        return False
    if bucket_name.startswith("-") or bucket_name.endswith("-"):
        return False

    # 不能包含连续的点
    if ".." in bucket_name:
        return False

    # 不能是IP地址格式
    if re.match(r"^\d+\.\d+\.\d+\.\d+$", bucket_name):
        return False

    return True


async def calculate_object_checksum(data: bytes, algorithm: str = "md5") -> str:
    """
    异步计算对象校验和

    Args:
        data: 对象数据
        algorithm: 哈希算法 (md5, sha1, sha256)

    Returns:
        str: 校验和字符串
    """
    try:
        loop = asyncio.get_event_loop()

        def calculate():
            if algorithm == "md5":
                return hashlib.md5(data).hexdigest()
            elif algorithm == "sha1":
                return hashlib.sha1(data).hexdigest()
            elif algorithm == "sha256":
                return hashlib.sha256(data).hexdigest()
            else:
                raise ValueError(f"不支持的哈希算法: {algorithm}")

        return await loop.run_in_executor(None, calculate)

    except Exception as e:
        logger.error(f"计算校验和失败: {e}")
        raise


async def get_object_url(
    endpoint: str, bucket_name: str, object_name: str, secure: bool = False
) -> str:
    """
    生成对象访问URL

    Args:
        endpoint: MinIO端点
        bucket_name: 存储桶名称
        object_name: 对象名称
        secure: 是否使用HTTPS

    Returns:
        str: 对象URL
    """
    protocol = "https" if secure else "http"
    return f"{protocol}://{endpoint}/{bucket_name}/{object_name}"


async def parse_minio_url(url: str) -> Dict[str, str]:
    """
    解析MinIO URL

    Args:
        url: MinIO URL

    Returns:
        Dict[str, str]: 解析结果
    """
    try:
        parsed = urlparse(url)

        # 提取路径部分
        path_parts = parsed.path.strip("/").split("/")

        if len(path_parts) < 2:
            raise ValueError("URL格式错误，缺少存储桶或对象名称")

        return {
            "endpoint": (
                f"{parsed.hostname}:{parsed.port}" if parsed.port else parsed.hostname
            ),
            "secure": parsed.scheme == "https",
            "bucket_name": path_parts[0],
            "object_name": "/".join(path_parts[1:]),
        }

    except Exception as e:
        logger.error(f"解析MinIO URL失败: {e}")
        raise


async def estimate_transfer_time(
    file_size_bytes: int, bandwidth_mbps: float = 100.0
) -> Dict[str, Any]:
    """
    估算文件传输时间

    Args:
        file_size_bytes: 文件大小(字节)
        bandwidth_mbps: 带宽(MB/s)

    Returns:
        Dict[str, Any]: 传输时间估算
    """
    file_size_mb = file_size_bytes / (1024 * 1024)
    transfer_time_seconds = file_size_mb / bandwidth_mbps

    return {
        "file_size_bytes": file_size_bytes,
        "file_size_mb": file_size_mb,
        "file_size_gb": file_size_mb / 1024,
        "bandwidth_mbps": bandwidth_mbps,
        "estimated_time_seconds": transfer_time_seconds,
        "estimated_time_minutes": transfer_time_seconds / 60,
        "estimated_time_hours": transfer_time_seconds / 3600,
    }


async def optimize_multipart_config(file_size_bytes: int) -> Dict[str, Any]:
    """
    根据文件大小优化分片上传配置

    Args:
        file_size_bytes: 文件大小(字节)

    Returns:
        Dict[str, Any]: 优化配置
    """
    file_size_mb = file_size_bytes / (1024 * 1024)

    if file_size_mb < 100:  # 小于100MB
        return {
            "use_multipart": False,
            "part_size_mb": None,
            "max_parts": None,
            "reason": "文件较小，使用普通上传",
        }
    elif file_size_mb < 1024:  # 小于1GB
        return {
            "use_multipart": True,
            "part_size_mb": 64,
            "max_parts": max(2, int(file_size_mb / 64)),
            "reason": "中等文件，使用64MB分片",
        }
    else:  # 大于1GB
        return {
            "use_multipart": True,
            "part_size_mb": 128,
            "max_parts": max(2, int(file_size_mb / 128)),
            "reason": "大文件，使用128MB分片",
        }


async def format_file_size(size_bytes: int) -> str:
    """
    格式化文件大小显示

    Args:
        size_bytes: 文件大小(字节)

    Returns:
        str: 格式化的文件大小
    """
    for unit in ["B", "KB", "MB", "GB", "TB", "PB"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} EB"


async def generate_object_key(
    data_type: str,
    symbol: Optional[str] = None,
    timestamp: Optional[datetime] = None,
    extension: str = "json",
) -> str:
    """
    生成标准化的对象键名

    Args:
        data_type: 数据类型 (market_data, trade_data等)
        symbol: 股票代码
        timestamp: 时间戳
        extension: 文件扩展名

    Returns:
        str: 对象键名
    """
    if timestamp is None:
        timestamp = datetime.now()

    # 构造标准化路径
    date_path = timestamp.strftime("%Y/%m/%d")
    time_part = timestamp.strftime("%H%M%S")

    if symbol:
        object_key = f"{data_type}/{date_path}/{symbol}_{time_part}.{extension}"
    else:
        object_key = f"{data_type}/{date_path}/data_{time_part}.{extension}"

    return object_key


async def batch_operation_helper(
    operations: List[Any], max_concurrent: int = 10, delay_seconds: float = 0.1
) -> List[Any]:
    """
    批量操作助手，支持并发控制和错误处理

    Args:
        operations: 操作列表(可调用对象)
        max_concurrent: 最大并发数
        delay_seconds: 操作间延迟

    Returns:
        List[Any]: 操作结果列表
    """
    semaphore = asyncio.Semaphore(max_concurrent)

    async def execute_with_semaphore(operation):
        async with semaphore:
            try:
                if delay_seconds > 0:
                    await asyncio.sleep(delay_seconds)

                if asyncio.iscoroutinefunction(operation):
                    return await operation()
                else:
                    loop = asyncio.get_event_loop()
                    return await loop.run_in_executor(None, operation)

            except Exception as e:
                logger.error(f"批量操作失败: {e}")
                return {"error": str(e)}

    tasks = [execute_with_semaphore(op) for op in operations]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 处理异常结果
    processed_results = []
    for result in results:
        if isinstance(result, Exception):
            processed_results.append({"error": str(result)})
        else:
            processed_results.append(result)

    return processed_results


async def health_check_minio(
    client: Minio, timeout_seconds: float = 5.0
) -> Dict[str, Any]:
    """
    MinIO服务健康检查

    Args:
        client: MinIO客户端
        timeout_seconds: 超时时间

    Returns:
        Dict[str, Any]: 健康检查结果
    """
    start_time = time.time()

    try:
        # 超时控制
        async def check():
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, client.list_buckets)

        buckets = await asyncio.wait_for(check(), timeout=timeout_seconds)
        response_time = (time.time() - start_time) * 1000  # 毫秒

        return {
            "status": "healthy",
            "response_time_ms": response_time,
            "bucket_count": len(buckets),
            "endpoint": client._base_url.geturl(),
            "timestamp": datetime.now().isoformat(),
        }

    except asyncio.TimeoutError:
        return {
            "status": "unhealthy",
            "error": f"连接超时({timeout_seconds}秒)",
            "response_time_ms": (time.time() - start_time) * 1000,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "response_time_ms": (time.time() - start_time) * 1000,
            "timestamp": datetime.now().isoformat(),
        }


async def optimize_object_name(
    original_name: str, bucket_name: str, add_timestamp: bool = True
) -> str:
    """
    优化对象名称，确保唯一性和可读性

    Args:
        original_name: 原始名称
        bucket_name: 存储桶名称
        add_timestamp: 是否添加时间戳

    Returns:
        str: 优化后的对象名称
    """
    # 清理文件名
    import re

    cleaned_name = re.sub(r"[^\w\-_.]", "_", original_name)

    # 添加时间戳确保唯一性
    if add_timestamp:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        name_parts = cleaned_name.rsplit(".", 1)
        if len(name_parts) == 2:
            cleaned_name = f"{name_parts[0]}_{timestamp}.{name_parts[1]}"
        else:
            cleaned_name = f"{cleaned_name}_{timestamp}"

    # 根据存储桶类型添加前缀
    if bucket_name.startswith("market-data"):
        cleaned_name = f"market/{cleaned_name}"
    elif bucket_name.startswith("backup"):
        cleaned_name = f"backup/{cleaned_name}"
    elif bucket_name.startswith("archive"):
        cleaned_name = f"archive/{cleaned_name}"

    return cleaned_name


async def calculate_storage_cost(
    total_size_gb: float, storage_class: str = "STANDARD", monthly_requests: int = 1000
) -> Dict[str, Any]:
    """
    计算存储成本估算 (模拟AWS S3定价)

    Args:
        total_size_gb: 总存储大小(GB)
        storage_class: 存储类型
        monthly_requests: 月请求次数

    Returns:
        Dict[str, Any]: 成本估算
    """
    # 模拟定价 (USD/GB/月)
    pricing = {
        "STANDARD": 0.023,
        "IA": 0.0125,  # Infrequent Access
        "GLACIER": 0.004,
        "DEEP_ARCHIVE": 0.00099,
    }

    # 请求定价 (USD/1000请求)
    request_pricing = {
        "STANDARD": 0.0004,
        "IA": 0.001,
        "GLACIER": 0.05,  # 检索费用
        "DEEP_ARCHIVE": 0.10,  # 检索费用
    }

    storage_cost = total_size_gb * pricing.get(storage_class, 0.023)
    request_cost = (monthly_requests / 1000) * request_pricing.get(
        storage_class, 0.0004
    )
    total_cost = storage_cost + request_cost

    return {
        "storage_class": storage_class,
        "total_size_gb": total_size_gb,
        "monthly_requests": monthly_requests,
        "storage_cost_usd": storage_cost,
        "request_cost_usd": request_cost,
        "total_monthly_cost_usd": total_cost,
        "cost_per_gb_usd": pricing.get(storage_class, 0.023),
        "currency": "USD",
        "calculation_date": datetime.now().isoformat(),
    }


async def create_backup_object_name(
    original_bucket: str, original_object: str, backup_type: str = "auto"
) -> str:
    """
    创建备份对象名称

    Args:
        original_bucket: 原始存储桶
        original_object: 原始对象名称
        backup_type: 备份类型

    Returns:
        str: 备份对象名称
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # 移除原对象名中的路径分隔符
    safe_object_name = original_object.replace("/", "_")

    return f"backup/{backup_type}/{original_bucket}/{timestamp}_{safe_object_name}"


async def validate_minio_connection(
    endpoint: str,
    access_key: str,
    secret_key: str,
    secure: bool = False,
    timeout: float = 10.0,
) -> Dict[str, Any]:
    """
    验证MinIO连接配置

    Args:
        endpoint: MinIO端点
        access_key: 访问密钥
        secret_key: 秘密密钥
        secure: 是否使用HTTPS
        timeout: 超时时间

    Returns:
        Dict[str, Any]: 验证结果
    """
    start_time = time.time()

    try:
        # 创建临时客户端
        client = Minio(
            endpoint=endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure,
        )

        # 测试连接
        async def test_connection():
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, client.list_buckets)

        buckets = await asyncio.wait_for(test_connection(), timeout=timeout)
        response_time = (time.time() - start_time) * 1000

        return {
            "status": "success",
            "message": "MinIO连接验证成功",
            "response_time_ms": response_time,
            "bucket_count": len(buckets),
            "endpoint": endpoint,
            "access_key": access_key[:4] + "***",  # 部分隐藏
            "secure": secure,
            "test_time": datetime.now().isoformat(),
        }

    except asyncio.TimeoutError:
        return {
            "status": "timeout",
            "message": f"连接超时({timeout}秒)",
            "response_time_ms": (time.time() - start_time) * 1000,
            "endpoint": endpoint,
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"连接失败: {str(e)}",
            "response_time_ms": (time.time() - start_time) * 1000,
            "endpoint": endpoint,
            "error_type": type(e).__name__,
        }


async def get_bucket_usage_stats(client: Minio, bucket_name: str) -> Dict[str, Any]:
    """
    获取存储桶使用统计

    Args:
        client: MinIO客户端
        bucket_name: 存储桶名称

    Returns:
        Dict[str, Any]: 使用统计
    """
    try:
        loop = asyncio.get_event_loop()

        # 获取所有对象
        objects = await loop.run_in_executor(
            None, lambda: list(client.list_objects(bucket_name, recursive=True))
        )

        # 统计信息
        total_objects = len(objects)
        total_size = sum(obj.size for obj in objects)

        # 按文件类型统计
        type_stats = {}
        for obj in objects:
            ext = (
                obj.object_name.split(".")[-1].lower()
                if "." in obj.object_name
                else "unknown"
            )
            if ext not in type_stats:
                type_stats[ext] = {"count": 0, "size": 0}
            type_stats[ext]["count"] += 1
            type_stats[ext]["size"] += obj.size

        # 按大小分布统计
        size_distribution = {
            "small_files_1mb": 0,  # < 1MB
            "medium_files_100mb": 0,  # 1MB - 100MB
            "large_files_1gb": 0,  # 100MB - 1GB
            "huge_files": 0,  # > 1GB
        }

        for obj in objects:
            if obj.size < 1024 * 1024:  # < 1MB
                size_distribution["small_files_1mb"] += 1
            elif obj.size < 100 * 1024 * 1024:  # < 100MB
                size_distribution["medium_files_100mb"] += 1
            elif obj.size < 1024 * 1024 * 1024:  # < 1GB
                size_distribution["large_files_1gb"] += 1
            else:  # > 1GB
                size_distribution["huge_files"] += 1

        return {
            "bucket_name": bucket_name,
            "total_objects": total_objects,
            "total_size_bytes": total_size,
            "total_size_formatted": await format_file_size(total_size),
            "average_size_bytes": (
                total_size / total_objects if total_objects > 0 else 0
            ),
            "type_distribution": type_stats,
            "size_distribution": size_distribution,
            "last_updated": datetime.now().isoformat(),
        }

    except Exception as e:
        logger.error(f"获取存储桶统计失败: {e}")
        return {
            "bucket_name": bucket_name,
            "error": str(e),
            "last_updated": datetime.now().isoformat(),
        }


# ================== 异常处理工具 ==================


class MinIOOperationRetry:
    """MinIO操作重试装饰器"""

    def __init__(self, max_retries: int = 3, delay: float = 1.0, backoff: float = 2.0):
        self.max_retries = max_retries
        self.delay = delay
        self.backoff = backoff

    def __call__(self, func):
        async def wrapper(*args, **kwargs):
            last_exception = None
            current_delay = self.delay

            for attempt in range(self.max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e

                    if attempt < self.max_retries:
                        logger.warning(
                            f"MinIO操作失败 (尝试 {attempt + 1}/{self.max_retries + 1}): {e}"
                        )
                        await asyncio.sleep(current_delay)
                        current_delay *= self.backoff
                    else:
                        logger.error(f"MinIO操作最终失败: {e}")
                        raise last_exception

            raise last_exception

        return wrapper


# ================== 监控工具 ==================


async def collect_minio_metrics(client: Minio) -> Dict[str, Any]:
    """
    收集MinIO性能指标

    Args:
        client: MinIO客户端

    Returns:
        Dict[str, Any]: 性能指标
    """
    try:
        start_time = time.time()

        loop = asyncio.get_event_loop()

        # 基础连接测试
        buckets = await loop.run_in_executor(None, client.list_buckets)
        connection_time = (time.time() - start_time) * 1000

        # 统计所有存储桶
        total_buckets = len(buckets)
        bucket_stats = []

        for bucket in buckets:
            try:
                bucket_stat = await get_bucket_usage_stats(client, bucket.name)
                bucket_stats.append(bucket_stat)
            except Exception as e:
                logger.warning(f"获取存储桶{bucket.name}统计失败: {e}")

        # 汇总统计
        total_objects = sum(stat.get("total_objects", 0) for stat in bucket_stats)
        total_size = sum(stat.get("total_size_bytes", 0) for stat in bucket_stats)

        return {
            "service_status": "healthy",
            "connection_time_ms": connection_time,
            "total_buckets": total_buckets,
            "total_objects": total_objects,
            "total_size_bytes": total_size,
            "total_size_formatted": await format_file_size(total_size),
            "bucket_details": bucket_stats,
            "collection_time": datetime.now().isoformat(),
        }

    except Exception as e:
        return {
            "service_status": "unhealthy",
            "error": str(e),
            "collection_time": datetime.now().isoformat(),
        }
