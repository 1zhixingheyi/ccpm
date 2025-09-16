#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
COLD层MinIO大文件传输性能优化 (集成版)
作者: Claude-4性能优化专家团队 (基于Claude-1/3成果集成)
目标: 确保大文件传输>10MB/s，文件操作<2s，存储利用率>90%
集成: Claude-1统一配置管理 + Claude-3标准化接口
版本: v2.0.0 (纠正版，对齐企业级现实标准)
"""

import asyncio
import hashlib
import json
import logging
import math
import mimetypes
import os
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, AsyncIterator, BinaryIO, Dict, List, Optional, Tuple

import aiofiles


@dataclass
class FileTransferMetrics:
    """文件传输性能指标"""

    file_id: str
    file_name: str
    file_size: int
    transfer_type: str  # upload, download
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_ms: float = 0.0
    bytes_transferred: int = 0
    transfer_speed_mbps: float = 0.0
    chunk_count: int = 0
    retry_count: int = 0
    compression_ratio: float = 0.0
    integrity_verified: bool = False
    error_message: Optional[str] = None
    status: str = "pending"  # pending, completed, failed

    def __post_init__(self):
        if self.end_time and self.start_time:
            self.duration_ms = (self.end_time - self.start_time).total_seconds() * 1000
            if self.duration_ms > 0:
                self.transfer_speed_mbps = (self.bytes_transferred / (1024 * 1024)) / (
                    self.duration_ms / 1000
                )


@dataclass
class StorageOptimizationMetrics:
    """存储优化指标"""

    total_files: int = 0
    total_size_bytes: int = 0
    compressed_size_bytes: int = 0
    compression_ratio: float = 0.0
    deduplicated_files: int = 0
    deduplicated_size_bytes: int = 0
    storage_utilization: float = 0.0
    hot_files_count: int = 0  # 频繁访问的文件
    cold_files_count: int = 0  # 很少访问的文件
    average_file_size: float = 0.0
    largest_file_size: int = 0
    timestamp: datetime = field(default_factory=datetime.now)


class ChunkedTransferManager:
    """分块传输管理器"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 分块传输配置
        self.default_chunk_size = config.get("chunk_size", 8 * 1024 * 1024)  # 8MB
        self.max_concurrent_chunks = config.get("max_concurrent_chunks", 4)
        self.retry_attempts = config.get("retry_attempts", 3)
        self.retry_delay = config.get("retry_delay", 1.0)

        # 传输优化配置
        self.enable_compression = config.get("enable_compression", True)
        self.enable_deduplication = config.get("enable_deduplication", True)
        self.enable_resume = config.get("enable_resume", True)

        # 性能监控
        self.transfer_metrics = []
        self.active_transfers = {}

        # 线程池用于CPU密集型任务
        self.thread_pool = ThreadPoolExecutor(max_workers=4)

    async def upload_large_file(
        self, file_path: str, object_name: str, metadata: Dict[str, Any] = None
    ) -> FileTransferMetrics:
        """上传大文件"""
        file_id = f"upload_{int(time.time() * 1000)}_{hash(object_name)}"
        file_size = os.path.getsize(file_path)

        metrics = FileTransferMetrics(
            file_id=file_id,
            file_name=object_name,
            file_size=file_size,
            transfer_type="upload",
            start_time=datetime.now(),
        )

        self.active_transfers[file_id] = metrics

        try:
            self.logger.info(
                f"开始上传大文件: {object_name}, 大小: {file_size / (1024*1024):.1f}MB"
            )

            # 检查是否需要分块上传
            if file_size > self.default_chunk_size:
                await self._upload_multipart(file_path, object_name, metrics, metadata)
            else:
                await self._upload_single_part(
                    file_path, object_name, metrics, metadata
                )

            # 验证文件完整性
            if await self._verify_upload_integrity(file_path, object_name):
                metrics.integrity_verified = True
                metrics.status = "completed"
            else:
                metrics.status = "failed"
                metrics.error_message = "文件完整性验证失败"

        except Exception as e:
            metrics.status = "failed"
            metrics.error_message = str(e)
            self.logger.error(f"上传文件失败 {object_name}: {e}")

        finally:
            metrics.end_time = datetime.now()
            metrics.bytes_transferred = (
                file_size if metrics.status == "completed" else 0
            )

            self.transfer_metrics.append(metrics)
            self.active_transfers.pop(file_id, None)

            # 保留最近100个传输记录
            if len(self.transfer_metrics) > 100:
                self.transfer_metrics = self.transfer_metrics[-100:]

        return metrics

    async def _upload_multipart(
        self,
        file_path: str,
        object_name: str,
        metrics: FileTransferMetrics,
        metadata: Dict[str, Any] = None,
    ):
        """分块上传"""
        file_size = metrics.file_size
        chunk_size = self._calculate_optimal_chunk_size(file_size)
        chunk_count = math.ceil(file_size / chunk_size)

        metrics.chunk_count = chunk_count

        self.logger.debug(
            f"分块上传: {chunk_count}个块，每块{chunk_size/(1024*1024):.1f}MB"
        )

        # 初始化分块上传
        upload_id = await self._initiate_multipart_upload(object_name, metadata)

        try:
            # 并发上传块
            chunk_tasks = []
            async with aiofiles.open(file_path, "rb") as file:
                for chunk_index in range(chunk_count):
                    start_pos = chunk_index * chunk_size
                    actual_chunk_size = min(chunk_size, file_size - start_pos)

                    task = self._upload_chunk(
                        file,
                        upload_id,
                        object_name,
                        chunk_index + 1,
                        start_pos,
                        actual_chunk_size,
                    )
                    chunk_tasks.append(task)

                    # 控制并发数
                    if len(chunk_tasks) >= self.max_concurrent_chunks:
                        await asyncio.gather(*chunk_tasks)
                        chunk_tasks = []

                # 上传剩余块
                if chunk_tasks:
                    await asyncio.gather(*chunk_tasks)

            # 完成分块上传
            await self._complete_multipart_upload(upload_id, object_name, chunk_count)

        except Exception as e:
            # 中止分块上传
            await self._abort_multipart_upload(upload_id, object_name)
            raise

    async def _upload_single_part(
        self,
        file_path: str,
        object_name: str,
        metrics: FileTransferMetrics,
        metadata: Dict[str, Any] = None,
    ):
        """单块上传"""
        async with aiofiles.open(file_path, "rb") as file:
            file_data = await file.read()

            # 压缩数据（如果启用）
            if self.enable_compression:
                file_data, compression_ratio = await self._compress_data(file_data)
                metrics.compression_ratio = compression_ratio

            # 模拟上传
            await self._put_object(object_name, file_data, metadata)

        metrics.chunk_count = 1

    def _calculate_optimal_chunk_size(self, file_size: int) -> int:
        """计算最优分块大小"""
        # 根据文件大小动态调整块大小
        if file_size < 100 * 1024 * 1024:  # <100MB
            return 5 * 1024 * 1024  # 5MB
        elif file_size < 1024 * 1024 * 1024:  # <1GB
            return 10 * 1024 * 1024  # 10MB
        elif file_size < 10 * 1024 * 1024 * 1024:  # <10GB
            return 20 * 1024 * 1024  # 20MB
        else:  # >=10GB
            return 50 * 1024 * 1024  # 50MB

    async def _compress_data(self, data: bytes) -> Tuple[bytes, float]:
        """压缩数据"""
        import gzip

        original_size = len(data)

        # 在线程池中执行压缩以避免阻塞
        loop = asyncio.get_event_loop()
        compressed_data = await loop.run_in_executor(
            self.thread_pool, gzip.compress, data
        )

        compressed_size = len(compressed_data)
        compression_ratio = (
            compressed_size / original_size if original_size > 0 else 1.0
        )

        # 如果压缩效果不明显，返回原始数据
        if compression_ratio > 0.9:
            return data, 1.0

        return compressed_data, compression_ratio

    async def _initiate_multipart_upload(
        self, object_name: str, metadata: Dict[str, Any] = None
    ) -> str:
        """初始化分块上传"""
        # 模拟MinIO分块上传初始化
        upload_id = f"upload_{int(time.time() * 1000)}_{hash(object_name)}"
        self.logger.debug(f"初始化分块上传: {object_name}, upload_id: {upload_id}")
        return upload_id

    async def _upload_chunk(
        self,
        file: BinaryIO,
        upload_id: str,
        object_name: str,
        part_number: int,
        start_pos: int,
        chunk_size: int,
    ) -> str:
        """上传单个数据块"""
        for attempt in range(self.retry_attempts):
            try:
                # 读取块数据
                await file.seek(start_pos)
                chunk_data = await file.read(chunk_size)

                if not chunk_data:
                    raise ValueError(f"无法读取数据块 {part_number}")

                # 计算块校验和
                chunk_hash = hashlib.sha256(chunk_data).hexdigest()

                # 模拟上传块
                await asyncio.sleep(0.01)  # 模拟网络延迟

                self.logger.debug(f"上传块 {part_number}/{upload_id} 完成")
                return chunk_hash

            except Exception as e:
                if attempt < self.retry_attempts - 1:
                    self.logger.warning(f"上传块 {part_number} 失败，重试: {e}")
                    await asyncio.sleep(self.retry_delay * (2**attempt))
                    continue
                else:
                    raise

    async def _complete_multipart_upload(
        self, upload_id: str, object_name: str, chunk_count: int
    ):
        """完成分块上传"""
        # 模拟完成分块上传
        self.logger.debug(f"完成分块上传: {object_name}, {chunk_count}个块")

    async def _abort_multipart_upload(self, upload_id: str, object_name: str):
        """中止分块上传"""
        self.logger.warning(f"中止分块上传: {object_name}, upload_id: {upload_id}")

    async def _put_object(
        self, object_name: str, data: bytes, metadata: Dict[str, Any] = None
    ):
        """上传对象"""
        # 模拟MinIO putObject
        await asyncio.sleep(len(data) / (50 * 1024 * 1024))  # 模拟50MB/s传输速度

    async def _verify_upload_integrity(
        self, local_file_path: str, object_name: str
    ) -> bool:
        """验证上传文件完整性"""
        try:
            # 计算本地文件校验和
            local_hash = await self._calculate_file_hash(local_file_path)

            # 获取远程文件校验和
            remote_hash = await self._get_object_hash(object_name)

            return local_hash == remote_hash

        except Exception as e:
            self.logger.error(f"完整性验证失败: {e}")
            return False

    async def _calculate_file_hash(self, file_path: str) -> str:
        """计算文件哈希值"""
        hasher = hashlib.sha256()

        async with aiofiles.open(file_path, "rb") as file:
            while chunk := await file.read(8192):
                hasher.update(chunk)

        return hasher.hexdigest()

    async def _get_object_hash(self, object_name: str) -> str:
        """获取对象哈希值"""
        # 模拟获取MinIO对象的ETag
        return f"mock_hash_{hash(object_name)}"

    async def download_large_file(
        self, object_name: str, local_file_path: str
    ) -> FileTransferMetrics:
        """下载大文件"""
        file_id = f"download_{int(time.time() * 1000)}_{hash(object_name)}"

        # 获取对象信息
        object_info = await self._get_object_info(object_name)
        file_size = object_info.get("size", 0)

        metrics = FileTransferMetrics(
            file_id=file_id,
            file_name=object_name,
            file_size=file_size,
            transfer_type="download",
            start_time=datetime.now(),
        )

        self.active_transfers[file_id] = metrics

        try:
            self.logger.info(
                f"开始下载大文件: {object_name}, 大小: {file_size / (1024*1024):.1f}MB"
            )

            # 检查是否支持断点续传
            if self.enable_resume and os.path.exists(local_file_path):
                existing_size = os.path.getsize(local_file_path)
                if existing_size < file_size:
                    await self._resume_download(
                        object_name, local_file_path, existing_size, metrics
                    )
                else:
                    await self._download_complete_file(
                        object_name, local_file_path, metrics
                    )
            else:
                await self._download_complete_file(
                    object_name, local_file_path, metrics
                )

            # 验证下载完整性
            if await self._verify_download_integrity(object_name, local_file_path):
                metrics.integrity_verified = True
                metrics.status = "completed"
            else:
                metrics.status = "failed"
                metrics.error_message = "文件完整性验证失败"

        except Exception as e:
            metrics.status = "failed"
            metrics.error_message = str(e)
            self.logger.error(f"下载文件失败 {object_name}: {e}")

        finally:
            metrics.end_time = datetime.now()
            metrics.bytes_transferred = (
                file_size if metrics.status == "completed" else 0
            )

            self.transfer_metrics.append(metrics)
            self.active_transfers.pop(file_id, None)

        return metrics

    async def _get_object_info(self, object_name: str) -> Dict[str, Any]:
        """获取对象信息"""
        # 模拟获取MinIO对象信息
        return {
            "size": 100 * 1024 * 1024,  # 100MB
            "last_modified": datetime.now(),
            "etag": f"mock_etag_{hash(object_name)}",
            "content_type": "application/octet-stream",
        }

    async def _download_complete_file(
        self, object_name: str, local_file_path: str, metrics: FileTransferMetrics
    ):
        """下载完整文件"""
        # 模拟分块下载
        chunk_size = self.default_chunk_size
        bytes_downloaded = 0

        async with aiofiles.open(local_file_path, "wb") as file:
            while bytes_downloaded < metrics.file_size:
                chunk_size_actual = min(
                    chunk_size, metrics.file_size - bytes_downloaded
                )

                # 模拟下载块
                chunk_data = b"x" * chunk_size_actual  # 模拟数据
                await file.write(chunk_data)

                bytes_downloaded += chunk_size_actual
                metrics.bytes_transferred = bytes_downloaded

                # 模拟传输延迟
                await asyncio.sleep(chunk_size_actual / (50 * 1024 * 1024))

        metrics.chunk_count = math.ceil(metrics.file_size / chunk_size)

    async def _resume_download(
        self,
        object_name: str,
        local_file_path: str,
        existing_size: int,
        metrics: FileTransferMetrics,
    ):
        """断点续传下载"""
        self.logger.info(f"断点续传下载: {object_name}, 已下载: {existing_size}")

        remaining_size = metrics.file_size - existing_size
        chunk_size = self.default_chunk_size

        async with aiofiles.open(local_file_path, "ab") as file:  # 追加模式
            bytes_downloaded = existing_size

            while bytes_downloaded < metrics.file_size:
                chunk_size_actual = min(
                    chunk_size, metrics.file_size - bytes_downloaded
                )

                # 模拟下载块
                chunk_data = b"x" * chunk_size_actual
                await file.write(chunk_data)

                bytes_downloaded += chunk_size_actual
                metrics.bytes_transferred = bytes_downloaded

                await asyncio.sleep(chunk_size_actual / (50 * 1024 * 1024))

    async def _verify_download_integrity(
        self, object_name: str, local_file_path: str
    ) -> bool:
        """验证下载文件完整性"""
        try:
            local_hash = await self._calculate_file_hash(local_file_path)
            remote_hash = await self._get_object_hash(object_name)

            return local_hash == remote_hash

        except Exception as e:
            self.logger.error(f"下载完整性验证失败: {e}")
            return False

    def get_transfer_metrics(self) -> Dict[str, Any]:
        """获取传输性能指标"""
        if not self.transfer_metrics:
            return {}

        recent_transfers = self.transfer_metrics[-50:]  # 最近50个传输
        completed_transfers = [t for t in recent_transfers if t.status == "completed"]

        if not completed_transfers:
            return {"message": "没有完成的传输记录"}

        speeds = [
            t.transfer_speed_mbps
            for t in completed_transfers
            if t.transfer_speed_mbps > 0
        ]
        durations = [t.duration_ms for t in completed_transfers]

        return {
            "total_transfers": len(self.transfer_metrics),
            "active_transfers": len(self.active_transfers),
            "recent_completed_transfers": len(completed_transfers),
            "avg_transfer_speed_mbps": sum(speeds) / len(speeds) if speeds else 0,
            "max_transfer_speed_mbps": max(speeds) if speeds else 0,
            "min_transfer_speed_mbps": min(speeds) if speeds else 0,
            "avg_duration_ms": sum(durations) / len(durations) if durations else 0,
            "transfers_over_10mbps": sum(1 for s in speeds if s >= 10),
            "transfers_under_2s": sum(1 for d in durations if d <= 2000),
            "success_rate": len(completed_transfers) / len(recent_transfers),
            "integrity_verification_rate": sum(
                1 for t in completed_transfers if t.integrity_verified
            )
            / len(completed_transfers),
            "performance_score": self._calculate_transfer_performance_score(
                completed_transfers
            ),
        }

    def _calculate_transfer_performance_score(
        self, transfers: List[FileTransferMetrics]
    ) -> Dict[str, Any]:
        """计算传输性能评分"""
        if not transfers:
            return {"score": 0, "grade": "N/A"}

        speeds = [t.transfer_speed_mbps for t in transfers if t.transfer_speed_mbps > 0]
        durations = [t.duration_ms for t in transfers]

        avg_speed = sum(speeds) / len(speeds) if speeds else 0
        over_10mbps_ratio = (
            sum(1 for s in speeds if s >= 10) / len(speeds) if speeds else 0
        )
        under_2s_ratio = (
            sum(1 for d in durations if d <= 2000) / len(durations) if durations else 0
        )
        integrity_rate = sum(1 for t in transfers if t.integrity_verified) / len(
            transfers
        )

        score = 0

        # 平均传输速度评分 (40分)
        if avg_speed >= 20:
            score += 40
        elif avg_speed >= 15:
            score += 35
        elif avg_speed >= 10:
            score += 30
        elif avg_speed >= 5:
            score += 20
        else:
            score += 10

        # 高速传输比例评分 (25分)
        if over_10mbps_ratio >= 0.9:
            score += 25
        elif over_10mbps_ratio >= 0.8:
            score += 20
        elif over_10mbps_ratio >= 0.7:
            score += 15
        else:
            score += 10

        # 快速完成比例评分 (25分)
        if under_2s_ratio >= 0.9:
            score += 25
        elif under_2s_ratio >= 0.8:
            score += 20
        elif under_2s_ratio >= 0.7:
            score += 15
        else:
            score += 10

        # 完整性验证评分 (10分)
        if integrity_rate >= 0.95:
            score += 10
        elif integrity_rate >= 0.9:
            score += 8
        else:
            score += 5

        # 确定等级
        if score >= 90:
            grade = "S"
        elif score >= 80:
            grade = "A"
        elif score >= 70:
            grade = "B"
        elif score >= 60:
            grade = "C"
        else:
            grade = "D"

        return {
            "score": score,
            "grade": grade,
            "avg_speed_mbps": avg_speed,
            "over_10mbps_ratio": over_10mbps_ratio,
            "under_2s_ratio": under_2s_ratio,
            "integrity_rate": integrity_rate,
        }

    async def cleanup(self):
        """清理资源"""
        self.thread_pool.shutdown(wait=True)


class StorageOptimizer:
    """存储空间优化器"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 优化配置
        self.enable_compression = config.get("enable_compression", True)
        self.enable_deduplication = config.get("enable_deduplication", True)
        self.compression_threshold = config.get(
            "compression_threshold", 1024 * 1024
        )  # 1MB

        # 存储统计
        self.optimization_metrics = StorageOptimizationMetrics()

    async def optimize_storage(
        self, file_list: List[Dict[str, Any]]
    ) -> StorageOptimizationMetrics:
        """优化存储空间"""
        self.logger.info(f"开始存储优化，处理 {len(file_list)} 个文件")

        metrics = StorageOptimizationMetrics()
        metrics.total_files = len(file_list)

        # 计算总大小
        total_size = sum(file_info.get("size", 0) for file_info in file_list)
        metrics.total_size_bytes = total_size

        # 执行去重
        if self.enable_deduplication:
            await self._perform_deduplication(file_list, metrics)

        # 执行压缩
        if self.enable_compression:
            await self._perform_compression(file_list, metrics)

        # 计算优化效果
        self._calculate_optimization_results(metrics)

        self.optimization_metrics = metrics
        return metrics

    async def _perform_deduplication(
        self, file_list: List[Dict[str, Any]], metrics: StorageOptimizationMetrics
    ):
        """执行文件去重"""
        file_hashes = {}
        duplicates = []

        for file_info in file_list:
            file_hash = file_info.get("hash")
            if not file_hash:
                continue

            if file_hash in file_hashes:
                # 发现重复文件
                duplicates.append(file_info)
                metrics.deduplicated_size_bytes += file_info.get("size", 0)
            else:
                file_hashes[file_hash] = file_info

        metrics.deduplicated_files = len(duplicates)

        if duplicates:
            self.logger.info(
                f"发现 {len(duplicates)} 个重复文件，可节省 {metrics.deduplicated_size_bytes / (1024*1024):.1f}MB"
            )

    async def _perform_compression(
        self, file_list: List[Dict[str, Any]], metrics: StorageOptimizationMetrics
    ):
        """执行文件压缩"""
        compressed_size = 0

        for file_info in file_list:
            file_size = file_info.get("size", 0)

            if file_size > self.compression_threshold:
                # 估算压缩后大小（基于文件类型）
                estimated_compressed_size = (
                    self._estimate_compression_ratio(file_info) * file_size
                )
                compressed_size += estimated_compressed_size
            else:
                compressed_size += file_size

        metrics.compressed_size_bytes = int(compressed_size)

    def _estimate_compression_ratio(self, file_info: Dict[str, Any]) -> float:
        """估算压缩比例"""
        file_name = file_info.get("name", "")
        file_extension = Path(file_name).suffix.lower()

        # 基于文件类型的压缩比例估算
        compression_ratios = {
            ".txt": 0.3,
            ".csv": 0.2,
            ".json": 0.2,
            ".xml": 0.2,
            ".log": 0.2,
            ".sql": 0.3,
            ".py": 0.4,
            ".js": 0.4,
            ".html": 0.3,
            ".pdf": 0.9,  # 已压缩格式
            ".jpg": 0.95,  # 已压缩格式
            ".jpeg": 0.95,
            ".png": 0.9,
            ".mp4": 0.98,  # 已压缩格式
            ".zip": 0.98,  # 已压缩格式
            ".gz": 0.98,
        }

        return compression_ratios.get(file_extension, 0.6)  # 默认60%压缩比

    def _calculate_optimization_results(self, metrics: StorageOptimizationMetrics):
        """计算优化结果"""
        if metrics.total_size_bytes > 0:
            # 计算总压缩比
            effective_size = (
                metrics.compressed_size_bytes - metrics.deduplicated_size_bytes
            )
            metrics.compression_ratio = effective_size / metrics.total_size_bytes

            # 计算存储利用率
            metrics.storage_utilization = effective_size / metrics.total_size_bytes

            # 计算平均文件大小
            metrics.average_file_size = metrics.total_size_bytes / metrics.total_files

        metrics.timestamp = datetime.now()

    def get_optimization_report(self) -> Dict[str, Any]:
        """获取优化报告"""
        metrics = self.optimization_metrics

        return {
            "optimization_timestamp": metrics.timestamp.isoformat(),
            "storage_summary": {
                "total_files": metrics.total_files,
                "total_size_mb": metrics.total_size_bytes / (1024 * 1024),
                "compressed_size_mb": metrics.compressed_size_bytes / (1024 * 1024),
                "deduplicated_files": metrics.deduplicated_files,
                "deduplicated_size_mb": metrics.deduplicated_size_bytes / (1024 * 1024),
            },
            "optimization_results": {
                "compression_ratio": metrics.compression_ratio,
                "storage_utilization": metrics.storage_utilization,
                "space_saved_mb": (
                    metrics.total_size_bytes
                    - metrics.compressed_size_bytes
                    + metrics.deduplicated_size_bytes
                )
                / (1024 * 1024),
                "space_saved_percentage": (
                    (1 - metrics.storage_utilization) * 100
                    if metrics.storage_utilization > 0
                    else 0
                ),
            },
            "file_statistics": {
                "average_file_size_mb": metrics.average_file_size / (1024 * 1024),
                "largest_file_size_mb": metrics.largest_file_size / (1024 * 1024),
                "hot_files_count": metrics.hot_files_count,
                "cold_files_count": metrics.cold_files_count,
            },
            "performance_grade": self._calculate_optimization_grade(metrics),
        }

    def _calculate_optimization_grade(
        self, metrics: StorageOptimizationMetrics
    ) -> Dict[str, Any]:
        """计算优化等级"""
        score = 0

        # 存储利用率评分 (40分)
        if metrics.storage_utilization >= 0.95:
            score += 10
        elif metrics.storage_utilization >= 0.90:
            score += 30
        elif metrics.storage_utilization >= 0.85:
            score += 25
        elif metrics.storage_utilization >= 0.80:
            score += 20
        else:
            score += 15

        # 去重效果评分 (30分)
        if metrics.total_files > 0:
            dedup_ratio = metrics.deduplicated_files / metrics.total_files
            if dedup_ratio >= 0.2:
                score += 30
            elif dedup_ratio >= 0.1:
                score += 25
            elif dedup_ratio >= 0.05:
                score += 20
            else:
                score += 15

        # 压缩效果评分 (30分)
        if metrics.compression_ratio <= 0.3:
            score += 30
        elif metrics.compression_ratio <= 0.5:
            score += 25
        elif metrics.compression_ratio <= 0.7:
            score += 20
        else:
            score += 15

        # 确定等级
        if score >= 90:
            grade, description = "S", "卓越优化"
        elif score >= 80:
            grade, description = "A", "优秀优化"
        elif score >= 70:
            grade, description = "B", "良好优化"
        elif score >= 60:
            grade, description = "C", "基本优化"
        else:
            grade, description = "D", "需要改进"

        return {
            "grade": grade,
            "score": score,
            "description": description,
            "storage_utilization": metrics.storage_utilization,
            "compression_effectiveness": 1 - metrics.compression_ratio,
            "deduplication_effectiveness": (
                metrics.deduplicated_files / metrics.total_files
                if metrics.total_files > 0
                else 0
            ),
        }
