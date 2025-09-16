#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: metrics.py
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    指标收集器，负责收集和统计网关性能指标。
    
    核心功能:
    - HTTP请求指标收集
    - 响应时间统计
    - 错误率统计
    - QPS统计
    - 系统负载指标
"""

import time
import asyncio
from typing import Dict, Any, List, Optional
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
from threading import Lock

logger = logging.getLogger(__name__)


@dataclass
class RequestMetric:
    """请求指标"""
    timestamp: float
    method: str
    endpoint: str
    status_code: int
    duration: float
    client_ip: str = "unknown"
    user_id: Optional[str] = None


@dataclass
class EndpointStats:
    """端点统计"""
    endpoint: str
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_duration: float = 0.0
    min_duration: float = float('inf')
    max_duration: float = 0.0
    recent_requests: deque = field(default_factory=lambda: deque(maxlen=100))
    
    @property
    def success_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return self.successful_requests / self.total_requests
    
    @property
    def avg_duration(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return self.total_duration / self.total_requests
    
    @property
    def error_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return self.failed_requests / self.total_requests


class MetricsCollector:
    """指标收集器"""
    
    def __init__(self, max_history: int = 10000):
        self.max_history = max_history
        self.request_history: deque = deque(maxlen=max_history)
        self.endpoint_stats: Dict[str, EndpointStats] = defaultdict(lambda: EndpointStats(endpoint=""))
        self.function_stats: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "total_duration": 0.0,
            "min_duration": float('inf'),
            "max_duration": 0.0
        })
        
        self.start_time = time.time()
        self.lock = Lock()
        
        # QPS计算
        self.qps_window = deque(maxlen=60)  # 60秒窗口
        self.qps_counter = 0
        
        # 定时任务
        self.cleanup_task: Optional[asyncio.Task] = None
        
    async def start(self):
        """启动指标收集器"""
        self.cleanup_task = asyncio.create_task(self._cleanup_old_metrics())
        logger.info("✅ 指标收集器启动完成")
    
    async def stop(self):
        """停止指标收集器"""
        if self.cleanup_task:
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass
        
        logger.info("指标收集器已停止")
    
    def record_request(
        self,
        method: str,
        endpoint: str,
        status_code: int,
        duration: float,
        client_ip: str = "unknown",
        user_id: Optional[str] = None
    ):
        """记录请求指标"""
        with self.lock:
            current_time = time.time()
            
            # 创建请求指标
            metric = RequestMetric(
                timestamp=current_time,
                method=method,
                endpoint=endpoint,
                status_code=status_code,
                duration=duration,
                client_ip=client_ip,
                user_id=user_id
            )
            
            # 添加到历史记录
            self.request_history.append(metric)
            
            # 更新端点统计
            stats = self.endpoint_stats[endpoint]
            stats.endpoint = endpoint
            stats.total_requests += 1
            stats.total_duration += duration
            stats.recent_requests.append(metric)
            
            if status_code < 400:
                stats.successful_requests += 1
            else:
                stats.failed_requests += 1
            
            if duration < stats.min_duration:
                stats.min_duration = duration
            if duration > stats.max_duration:
                stats.max_duration = duration
            
            # 更新QPS计数
            self.qps_counter += 1
            
            # 每秒更新QPS窗口
            current_second = int(current_time)
            if not self.qps_window or self.qps_window[-1][0] != current_second:
                if len(self.qps_window) >= 60:
                    self.qps_window.popleft()
                self.qps_window.append([current_second, 0])
            
            if self.qps_window:
                self.qps_window[-1][1] += 1
    
    def record_function_call(
        self,
        function_name: str,
        duration: float,
        success: bool = True
    ):
        """记录函数调用指标"""
        with self.lock:
            stats = self.function_stats[function_name]
            stats["total_calls"] += 1
            stats["total_duration"] += duration
            
            if success:
                stats["successful_calls"] += 1
            else:
                stats["failed_calls"] += 1
            
            if duration < stats["min_duration"]:
                stats["min_duration"] = duration
            if duration > stats["max_duration"]:
                stats["max_duration"] = duration
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计数据"""
        with self.lock:
            current_time = time.time()
            uptime = current_time - self.start_time
            
            # 计算QPS
            current_qps = 0
            avg_qps = 0
            
            if self.qps_window:
                # 当前QPS(最近15秒平均)
                recent_window = [req_count for timestamp, req_count in self.qps_window[-15:]]
                if recent_window:
                    current_qps = sum(recent_window) / len(recent_window)
                
                # 平均QPS(全部窗口)
                total_requests = sum(req_count for timestamp, req_count in self.qps_window)
                if len(self.qps_window) > 0:
                    avg_qps = total_requests / len(self.qps_window)
            
            # 统计所有请求
            total_requests = len(self.request_history)
            successful_requests = sum(1 for r in self.request_history if r.status_code < 400)
            failed_requests = total_requests - successful_requests
            
            # 计算平均响应时间
            avg_response_time = 0.0
            if total_requests > 0:
                avg_response_time = sum(r.duration for r in self.request_history) / total_requests
            
            # 状态码统计
            status_code_stats = defaultdict(int)
            for request in self.request_history:
                status_code_stats[request.status_code] += 1
            
            # 端点统计
            endpoint_statistics = {}
            for endpoint, stats in self.endpoint_stats.items():
                endpoint_statistics[endpoint] = {
                    "total_requests": stats.total_requests,
                    "success_rate": round(stats.success_rate, 4),
                    "error_rate": round(stats.error_rate, 4),
                    "avg_duration_ms": round(stats.avg_duration * 1000, 2),
                    "min_duration_ms": round(stats.min_duration * 1000, 2) if stats.min_duration != float('inf') else 0,
                    "max_duration_ms": round(stats.max_duration * 1000, 2),
                    "recent_requests_count": len(stats.recent_requests)
                }
            
            # 函数调用统计
            function_statistics = {}
            for func_name, stats in self.function_stats.items():
                total_calls = stats["total_calls"]
                if total_calls > 0:
                    function_statistics[func_name] = {
                        "total_calls": total_calls,
                        "success_rate": round(stats["successful_calls"] / total_calls, 4),
                        "avg_duration_ms": round(stats["total_duration"] / total_calls * 1000, 2),
                        "min_duration_ms": round(stats["min_duration"] * 1000, 2) if stats["min_duration"] != float('inf') else 0,
                        "max_duration_ms": round(stats["max_duration"] * 1000, 2)
                    }
            
            return {
                "timestamp": datetime.now().isoformat(),
                "uptime_seconds": round(uptime, 1),
                "total_requests": total_requests,
                "successful_requests": successful_requests,
                "failed_requests": failed_requests,
                "success_rate": round(successful_requests / total_requests, 4) if total_requests > 0 else 0,
                "error_rate": round(failed_requests / total_requests, 4) if total_requests > 0 else 0,
                "avg_response_time_ms": round(avg_response_time * 1000, 2),
                "current_qps": round(current_qps, 1),
                "avg_qps": round(avg_qps, 1),
                "requests_per_second": round(total_requests / uptime, 2) if uptime > 0 else 0,
                "status_codes": dict(status_code_stats),
                "endpoints": endpoint_statistics,
                "functions": function_statistics
            }
    
    def get_recent_requests(self, limit: int = 100) -> List[Dict[str, Any]]:
        """获取最近请求"""
        with self.lock:
            recent = list(self.request_history)[-limit:]
            return [
                {
                    "timestamp": datetime.fromtimestamp(r.timestamp).isoformat(),
                    "method": r.method,
                    "endpoint": r.endpoint,
                    "status_code": r.status_code,
                    "duration_ms": round(r.duration * 1000, 2),
                    "client_ip": r.client_ip,
                    "user_id": r.user_id
                }
                for r in recent
            ]
    
    def get_endpoint_details(self, endpoint: str) -> Optional[Dict[str, Any]]:
        """获取端点详细统计"""
        with self.lock:
            if endpoint not in self.endpoint_stats:
                return None
            
            stats = self.endpoint_stats[endpoint]
            
            # 最近请求的响应时间趋势
            recent_durations = [r.duration for r in stats.recent_requests]
            
            # 状态码分布
            status_distribution = defaultdict(int)
            for request in stats.recent_requests:
                status_distribution[request.status_code] += 1
            
            return {
                "endpoint": endpoint,
                "total_requests": stats.total_requests,
                "success_rate": round(stats.success_rate, 4),
                "error_rate": round(stats.error_rate, 4),
                "avg_duration_ms": round(stats.avg_duration * 1000, 2),
                "min_duration_ms": round(stats.min_duration * 1000, 2) if stats.min_duration != float('inf') else 0,
                "max_duration_ms": round(stats.max_duration * 1000, 2),
                "recent_requests_count": len(stats.recent_requests),
                "recent_durations_ms": [round(d * 1000, 2) for d in recent_durations[-20:]],  # 最近20个
                "status_distribution": dict(status_distribution)
            }
    
    async def _cleanup_old_metrics(self):
        """清理老旧指标数据"""
        while True:
            try:
                await asyncio.sleep(300)  # 日5分钟清理一次
                
                current_time = time.time()
                cutoff_time = current_time - 3600  # 清理1小时前的数据
                
                with self.lock:
                    # 清理请求历史
                    while self.request_history and self.request_history[0].timestamp < cutoff_time:
                        self.request_history.popleft()
                    
                    # 清理QPS窗口
                    while self.qps_window and self.qps_window[0][0] < current_time - 60:
                        self.qps_window.popleft()
                    
                    # 清理端点统计中的老旧请求
                    for stats in self.endpoint_stats.values():
                        while stats.recent_requests and stats.recent_requests[0].timestamp < cutoff_time:
                            stats.recent_requests.popleft()
                
                logger.debug("清理老旧指标数据完成")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"清理指标数据异常: {e}")