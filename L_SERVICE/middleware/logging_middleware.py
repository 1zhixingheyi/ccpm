"""
日志中间件模块
企业级请求日志记录与分析系统

功能特性:
- 结构化日志记录
- 请求/响应完整链路追踪
- 性能指标记录
- 敏感信息过滤
- 日志级别动态调整
- 异步日志写入
- 日志聚合和分析

Author: Claude-06-OPT
Date: 2025-08-29
Version: 1.0.0
"""

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any, Set, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import traceback
import re

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


logger = logging.getLogger(__name__)


class LogLevel(str, Enum):
    """日志级别枚举"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class RequestPhase(str, Enum):
    """请求阶段枚举"""
    RECEIVED = "received"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass
class RequestMetadata:
    """请求元数据"""
    request_id: str
    method: str
    path: str
    query_params: Dict[str, Any]
    headers: Dict[str, str]
    client_ip: str
    user_agent: str
    content_type: Optional[str] = None
    content_length: Optional[int] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)


@dataclass
class ResponseMetadata:
    """响应元数据"""
    status_code: int
    content_type: Optional[str] = None
    content_length: Optional[int] = None
    headers: Optional[Dict[str, str]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)


@dataclass
class PerformanceMetrics:
    """性能指标"""
    start_time: float
    end_time: Optional[float] = None
    duration: Optional[float] = None
    cpu_usage: Optional[float] = None
    memory_usage: Optional[float] = None
    
    def finalize(self):
        """完成指标计算"""
        if self.end_time is None:
            self.end_time = time.time()
        if self.duration is None:
            self.duration = self.end_time - self.start_time
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)


@dataclass
class LogEntry:
    """日志条目"""
    timestamp: datetime
    level: LogLevel
    message: str
    request_metadata: RequestMetadata
    response_metadata: Optional[ResponseMetadata] = None
    performance_metrics: Optional[PerformanceMetrics] = None
    error_info: Optional[Dict[str, Any]] = None
    phase: RequestPhase = RequestPhase.RECEIVED
    custom_fields: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典用于序列化"""
        data = {
            "timestamp": self.timestamp.isoformat(),
            "level": self.level.value,
            "message": self.message,
            "phase": self.phase.value,
            "request": self.request_metadata.to_dict()
        }
        
        if self.response_metadata:
            data["response"] = self.response_metadata.to_dict()
        
        if self.performance_metrics:
            data["performance"] = self.performance_metrics.to_dict()
        
        if self.error_info:
            data["error"] = self.error_info
        
        if self.custom_fields:
            data["custom"] = self.custom_fields
        
        return data


class SensitiveDataFilter:
    """敏感数据过滤器"""
    
    def __init__(self, sensitive_fields: Optional[List[str]] = None,
                 patterns: Optional[List[str]] = None):
        # 默认敏感字段
        self.sensitive_fields = set(sensitive_fields or [
            "password", "token", "secret", "key", "authorization",
            "auth", "credential", "api_key", "access_token", "refresh_token"
        ])
        
        # 编译正则表达式模式
        self.patterns = []
        for pattern in (patterns or []):
            try:
                self.patterns.append(re.compile(pattern, re.IGNORECASE))
            except re.error as e:
                logger.warning(f"无效的正则表达式模式: {pattern}, 错误: {e}")
    
    def filter_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """过滤字典中的敏感数据"""
        if not isinstance(data, dict):
            return data
        
        filtered = {}
        for key, value in data.items():
            if self._is_sensitive_field(key):
                filtered[key] = "***FILTERED***"
            elif isinstance(value, dict):
                filtered[key] = self.filter_dict(value)
            elif isinstance(value, str):
                filtered[key] = self._filter_string(value)
            else:
                filtered[key] = value
        
        return filtered
    
    def filter_string(self, text: str) -> str:
        """过滤字符串中的敏感信息"""
        if not isinstance(text, str):
            return text
        
        return self._filter_string(text)
    
    def _is_sensitive_field(self, field_name: str) -> bool:
        """检查字段名是否敏感"""
        field_lower = field_name.lower()
        
        # 检查完全匹配
        if field_lower in self.sensitive_fields:
            return True
        
        # 检查部分匹配
        for sensitive in self.sensitive_fields:
            if sensitive in field_lower:
                return True
        
        return False
    
    def _filter_string(self, text: str) -> str:
        """过滤字符串中的敏感模式"""
        filtered = text
        
        for pattern in self.patterns:
            filtered = pattern.sub("***FILTERED***", filtered)
        
        return filtered


class AsyncLogWriter:
    """异步日志写入器"""
    
    def __init__(self, max_queue_size: int = 1000,
                 batch_size: int = 100,
                 flush_interval: float = 5.0):
        self.max_queue_size = max_queue_size
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        
        self._queue = asyncio.Queue(maxsize=max_queue_size)
        self._batch: List[LogEntry] = []
        self._last_flush = time.time()
        self._writer_task = None
        self._running = False
    
    async def start(self):
        """启动异步写入器"""
        if not self._running:
            self._running = True
            self._writer_task = asyncio.create_task(self._writer_loop())
            logger.info("异步日志写入器启动")
    
    async def stop(self):
        """停止异步写入器"""
        self._running = False
        
        if self._writer_task:
            await self._writer_task
        
        # 刷新剩余日志
        if self._batch:
            await self._flush_batch()
        
        logger.info("异步日志写入器停止")
    
    async def write_log(self, log_entry: LogEntry):
        """异步写入日志"""
        try:
            await self._queue.put(log_entry)
        except asyncio.QueueFull:
            logger.warning("日志队列已满，丢弃日志条目")
    
    async def _writer_loop(self):
        """写入器主循环"""
        while self._running:
            try:
                # 从队列获取日志条目
                try:
                    log_entry = await asyncio.wait_for(
                        self._queue.get(), timeout=1.0
                    )
                    self._batch.append(log_entry)
                except asyncio.TimeoutError:
                    pass
                
                # 检查是否需要刷新
                now = time.time()
                should_flush = (
                    len(self._batch) >= self.batch_size or
                    (self._batch and now - self._last_flush >= self.flush_interval)
                )
                
                if should_flush:
                    await self._flush_batch()
                
            except Exception as e:
                logger.error(f"日志写入循环错误: {e}")
                await asyncio.sleep(1)
    
    async def _flush_batch(self):
        """刷新批处理日志"""
        if not self._batch:
            return
        
        try:
            # 这里可以实现不同的日志输出方式
            await self._write_to_stdout(self._batch)
            # await self._write_to_file(self._batch)
            # await self._write_to_elasticsearch(self._batch)
            
            self._batch.clear()
            self._last_flush = time.time()
            
        except Exception as e:
            logger.error(f"批量写入日志失败: {e}")
    
    async def _write_to_stdout(self, batch: List[LogEntry]):
        """写入到标准输出"""
        for log_entry in batch:
            log_data = log_entry.to_dict()
            print(json.dumps(log_data, ensure_ascii=False, default=str))


class LoggingMiddleware(BaseHTTPMiddleware):
    """日志中间件"""
    
    def __init__(self, app,
                 log_level: LogLevel = LogLevel.INFO,
                 include_request_body: bool = False,
                 include_response_body: bool = False,
                 max_body_size: int = 1024 * 1024,  # 1MB
                 sensitive_fields: Optional[List[str]] = None,
                 excluded_paths: Optional[List[str]] = None,
                 custom_formatter: Optional[Callable] = None,
                 enable_async_logging: bool = True):
        super().__init__(app)
        
        self.log_level = log_level
        self.include_request_body = include_request_body
        self.include_response_body = include_response_body
        self.max_body_size = max_body_size
        self.excluded_paths = set(excluded_paths or ["/health", "/metrics", "/favicon.ico"])
        self.custom_formatter = custom_formatter
        
        # 初始化敏感数据过滤器
        self.data_filter = SensitiveDataFilter(sensitive_fields)
        
        # 初始化异步日志写入器
        self.enable_async_logging = enable_async_logging
        if enable_async_logging:
            self.async_writer = AsyncLogWriter()
        else:
            self.async_writer = None
        
        # 统计信息
        self._stats = {
            "total_requests": 0,
            "error_requests": 0,
            "avg_response_time": 0,
            "requests_by_status": {},
            "requests_by_path": {}
        }
        
        logger.info("日志中间件初始化完成")
    
    async def startup(self):
        """中间件启动"""
        if self.async_writer:
            await self.async_writer.start()
    
    async def shutdown(self):
        """中间件关闭"""
        if self.async_writer:
            await self.async_writer.stop()
    
    async def dispatch(self, request: Request, call_next):
        """请求分发处理"""
        # 检查是否为排除路径
        if self._should_exclude_path(request.url.path):
            return await call_next(request)
        
        # 生成请求ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        # 记录请求开始
        start_time = time.time()
        request_metadata = await self._extract_request_metadata(request, request_id)
        performance_metrics = PerformanceMetrics(start_time=start_time)
        
        # 记录请求接收日志
        await self._log_request_received(request_metadata, performance_metrics)
        
        response = None
        error_info = None
        
        try:
            # 处理请求
            response = await call_next(request)
            
            # 记录成功完成
            performance_metrics.finalize()
            response_metadata = self._extract_response_metadata(response)
            
            await self._log_request_completed(
                request_metadata, response_metadata, performance_metrics
            )
            
            # 更新统计信息
            self._update_stats(request_metadata, response_metadata, performance_metrics, None)
            
            return response
            
        except Exception as e:
            # 记录错误
            performance_metrics.finalize()
            error_info = {
                "type": type(e).__name__,
                "message": str(e),
                "traceback": traceback.format_exc()
            }
            
            await self._log_request_error(
                request_metadata, performance_metrics, error_info
            )
            
            # 更新统计信息
            self._update_stats(request_metadata, None, performance_metrics, error_info)
            
            raise e
    
    def _should_exclude_path(self, path: str) -> bool:
        """检查是否应该排除路径"""
        return any(path.startswith(excluded) for excluded in self.excluded_paths)
    
    async def _extract_request_metadata(self, request: Request, request_id: str) -> RequestMetadata:
        """提取请求元数据"""
        # 获取用户信息
        user = getattr(request.state, "user", None)
        user_id = user.user_id if user else None
        
        # 过滤敏感头信息
        headers = dict(request.headers)
        filtered_headers = self.data_filter.filter_dict(headers)
        
        # 获取查询参数
        query_params = dict(request.query_params)
        filtered_query_params = self.data_filter.filter_dict(query_params)
        
        # 获取客户端IP
        client_ip = self._get_client_ip(request)
        
        return RequestMetadata(
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            query_params=filtered_query_params,
            headers=filtered_headers,
            client_ip=client_ip,
            user_agent=request.headers.get("user-agent", ""),
            content_type=request.headers.get("content-type"),
            content_length=int(request.headers.get("content-length", 0) or 0),
            user_id=user_id,
            session_id=request.headers.get("x-session-id")
        )
    
    def _extract_response_metadata(self, response: Response) -> ResponseMetadata:
        """提取响应元数据"""
        headers = dict(response.headers) if hasattr(response, "headers") else {}
        
        return ResponseMetadata(
            status_code=response.status_code,
            content_type=response.headers.get("content-type") if hasattr(response, "headers") else None,
            content_length=int(response.headers.get("content-length", 0) or 0) if hasattr(response, "headers") else None,
            headers=self.data_filter.filter_dict(headers)
        )
    
    def _get_client_ip(self, request: Request) -> str:
        """获取客户端IP地址"""
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        return request.client.host if request.client else "unknown"
    
    async def _log_request_received(self, request_metadata: RequestMetadata,
                                  performance_metrics: PerformanceMetrics):
        """记录请求接收日志"""
        log_entry = LogEntry(
            timestamp=datetime.utcnow(),
            level=LogLevel.INFO,
            message=f"请求接收: {request_metadata.method} {request_metadata.path}",
            request_metadata=request_metadata,
            performance_metrics=performance_metrics,
            phase=RequestPhase.RECEIVED
        )
        
        await self._write_log(log_entry)
    
    async def _log_request_completed(self, request_metadata: RequestMetadata,
                                   response_metadata: ResponseMetadata,
                                   performance_metrics: PerformanceMetrics):
        """记录请求完成日志"""
        duration_ms = performance_metrics.duration * 1000
        
        log_entry = LogEntry(
            timestamp=datetime.utcnow(),
            level=LogLevel.INFO,
            message=f"请求完成: {request_metadata.method} {request_metadata.path} "
                   f"[{response_metadata.status_code}] {duration_ms:.2f}ms",
            request_metadata=request_metadata,
            response_metadata=response_metadata,
            performance_metrics=performance_metrics,
            phase=RequestPhase.COMPLETED
        )
        
        await self._write_log(log_entry)
    
    async def _log_request_error(self, request_metadata: RequestMetadata,
                               performance_metrics: PerformanceMetrics,
                               error_info: Dict[str, Any]):
        """记录请求错误日志"""
        duration_ms = performance_metrics.duration * 1000
        
        log_entry = LogEntry(
            timestamp=datetime.utcnow(),
            level=LogLevel.ERROR,
            message=f"请求错误: {request_metadata.method} {request_metadata.path} "
                   f"{error_info['type']}: {error_info['message']} {duration_ms:.2f}ms",
            request_metadata=request_metadata,
            performance_metrics=performance_metrics,
            error_info=error_info,
            phase=RequestPhase.ERROR
        )
        
        await self._write_log(log_entry)
    
    async def _write_log(self, log_entry: LogEntry):
        """写入日志"""
        if self.async_writer:
            await self.async_writer.write_log(log_entry)
        else:
            # 同步写入
            log_data = log_entry.to_dict()
            if self.custom_formatter:
                formatted = self.custom_formatter(log_data)
            else:
                formatted = json.dumps(log_data, ensure_ascii=False, default=str)
            
            print(formatted)
    
    def _update_stats(self, request_metadata: RequestMetadata,
                     response_metadata: Optional[ResponseMetadata],
                     performance_metrics: PerformanceMetrics,
                     error_info: Optional[Dict[str, Any]]):
        """更新统计信息"""
        self._stats["total_requests"] += 1
        
        if error_info:
            self._stats["error_requests"] += 1
        
        # 更新平均响应时间
        if performance_metrics.duration:
            current_avg = self._stats["avg_response_time"]
            total_requests = self._stats["total_requests"]
            new_avg = (current_avg * (total_requests - 1) + performance_metrics.duration) / total_requests
            self._stats["avg_response_time"] = new_avg
        
        # 按状态码统计
        if response_metadata:
            status_code = response_metadata.status_code
            self._stats["requests_by_status"][status_code] = \
                self._stats["requests_by_status"].get(status_code, 0) + 1
        
        # 按路径统计
        path = request_metadata.path
        self._stats["requests_by_path"][path] = \
            self._stats["requests_by_path"].get(path, 0) + 1
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return self._stats.copy()


# 便利函数
def create_logging_middleware(
    log_level: LogLevel = LogLevel.INFO,
    include_request_body: bool = False,
    include_response_body: bool = False,
    sensitive_fields: Optional[List[str]] = None,
    excluded_paths: Optional[List[str]] = None,
    enable_async_logging: bool = True
) -> LoggingMiddleware:
    """创建日志中间件实例"""
    
    return LoggingMiddleware(
        app=None,
        log_level=log_level,
        include_request_body=include_request_body,
        include_response_body=include_response_body,
        sensitive_fields=sensitive_fields,
        excluded_paths=excluded_paths,
        enable_async_logging=enable_async_logging
    )


if __name__ == "__main__":
    # 测试代码
    import uvicorn
    from fastapi import FastAPI, HTTPException
    
    app = FastAPI()
    
    # 创建日志中间件
    logging_middleware = create_logging_middleware(
        log_level=LogLevel.INFO,
        sensitive_fields=["password", "secret", "token"],
        excluded_paths=["/health", "/docs", "/redoc"]
    )
    
    app.add_middleware(LoggingMiddleware, **logging_middleware.__dict__)
    
    @app.on_event("startup")
    async def startup():
        await logging_middleware.startup()
    
    @app.on_event("shutdown") 
    async def shutdown():
        await logging_middleware.shutdown()
    
    @app.get("/")
    async def root():
        return {"message": "Hello World"}
    
    @app.get("/error")
    async def error_endpoint():
        raise HTTPException(status_code=500, detail="Test error")
    
    @app.get("/health")
    async def health_check():
        return {"status": "healthy"}
    
    logger.info("日志中间件测试服务启动")
    uvicorn.run(app, host="0.0.0.0", port=8000)