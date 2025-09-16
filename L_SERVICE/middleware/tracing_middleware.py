"""
链路追踪中间件模块
企业级分布式请求链路追踪系统

功能特性:
- 分布式链路追踪
- Span生成和管理
- 上下文传播
- 性能指标采集
- 依赖关系映射
- 错误链路追踪
- OpenTelemetry兼容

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
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
from contextvars import ContextVar
import traceback

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


logger = logging.getLogger(__name__)

# 上下文变量用于在异步环境中传递追踪信息
current_trace_context: ContextVar[Optional['TraceContext']] = ContextVar('current_trace_context', default=None)


class SpanKind(str, Enum):
    """Span类型枚举"""
    SERVER = "server"
    CLIENT = "client"
    INTERNAL = "internal"
    PRODUCER = "producer"
    CONSUMER = "consumer"


class SpanStatus(str, Enum):
    """Span状态枚举"""
    UNSET = "unset"
    OK = "ok"
    ERROR = "error"


@dataclass
class SpanEvent:
    """Span事件"""
    timestamp: datetime
    name: str
    attributes: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "name": self.name,
            "attributes": self.attributes
        }


@dataclass
class TraceContext:
    """追踪上下文"""
    trace_id: str
    span_id: str
    parent_span_id: Optional[str] = None
    trace_flags: int = 1  # 1表示采样
    trace_state: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "trace_flags": self.trace_flags,
            "trace_state": self.trace_state
        }
    
    @classmethod
    def from_headers(cls, headers: Dict[str, str]) -> Optional['TraceContext']:
        """从HTTP头中创建追踪上下文"""
        # W3C Trace Context标准
        traceparent = headers.get("traceparent")
        if traceparent:
            parts = traceparent.split("-")
            if len(parts) == 4:
                version, trace_id, parent_id, trace_flags = parts
                return cls(
                    trace_id=trace_id,
                    span_id=cls._generate_span_id(),
                    parent_span_id=parent_id,
                    trace_flags=int(trace_flags, 16),
                    trace_state=headers.get("tracestate")
                )
        
        # 自定义头格式
        trace_id = headers.get("x-trace-id")
        if trace_id:
            return cls(
                trace_id=trace_id,
                span_id=cls._generate_span_id(),
                parent_span_id=headers.get("x-parent-span-id"),
                trace_flags=1
            )
        
        return None
    
    @classmethod
    def create_new(cls) -> 'TraceContext':
        """创建新的追踪上下文"""
        return cls(
            trace_id=cls._generate_trace_id(),
            span_id=cls._generate_span_id()
        )
    
    @staticmethod
    def _generate_trace_id() -> str:
        """生成追踪ID"""
        return uuid.uuid4().hex
    
    @staticmethod
    def _generate_span_id() -> str:
        """生成SpanID"""
        return uuid.uuid4().hex[:16]
    
    def create_child_span_id(self) -> str:
        """创建子Span ID"""
        return self._generate_span_id()
    
    def to_traceparent(self) -> str:
        """转换为W3C traceparent头格式"""
        return f"00-{self.trace_id}-{self.span_id}-{self.trace_flags:02x}"


@dataclass 
class Span:
    """追踪Span"""
    trace_id: str
    span_id: str
    parent_span_id: Optional[str]
    operation_name: str
    start_time: datetime
    end_time: Optional[datetime] = None
    duration: Optional[float] = None
    kind: SpanKind = SpanKind.INTERNAL
    status: SpanStatus = SpanStatus.UNSET
    status_message: Optional[str] = None
    tags: Dict[str, Any] = field(default_factory=dict)
    events: List[SpanEvent] = field(default_factory=list)
    resource: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if self.start_time is None:
            self.start_time = datetime.utcnow()
    
    def set_tag(self, key: str, value: Any):
        """设置标签"""
        self.tags[key] = value
    
    def add_event(self, name: str, attributes: Optional[Dict[str, Any]] = None):
        """添加事件"""
        event = SpanEvent(
            timestamp=datetime.utcnow(),
            name=name,
            attributes=attributes or {}
        )
        self.events.append(event)
    
    def set_status(self, status: SpanStatus, message: Optional[str] = None):
        """设置状态"""
        self.status = status
        self.status_message = message
    
    def finish(self):
        """结束Span"""
        if self.end_time is None:
            self.end_time = datetime.utcnow()
            self.duration = (self.end_time - self.start_time).total_seconds()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "operation_name": self.operation_name,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration": self.duration,
            "kind": self.kind.value,
            "status": self.status.value,
            "status_message": self.status_message,
            "tags": self.tags,
            "events": [event.to_dict() for event in self.events],
            "resource": self.resource
        }


class SpanProcessor:
    """Span处理器基类"""
    
    async def on_start(self, span: Span):
        """Span开始时调用"""
        pass
    
    async def on_end(self, span: Span):
        """Span结束时调用"""
        pass


class BatchSpanProcessor(SpanProcessor):
    """批量Span处理器"""
    
    def __init__(self, max_queue_size: int = 1000,
                 batch_timeout: float = 5.0,
                 max_batch_size: int = 100):
        self.max_queue_size = max_queue_size
        self.batch_timeout = batch_timeout
        self.max_batch_size = max_batch_size
        
        self._queue = asyncio.Queue(maxsize=max_queue_size)
        self._batch: List[Span] = []
        self._last_export = time.time()
        self._processor_task = None
        self._running = False
    
    async def start(self):
        """启动处理器"""
        if not self._running:
            self._running = True
            self._processor_task = asyncio.create_task(self._process_loop())
            logger.info("批量Span处理器启动")
    
    async def stop(self):
        """停止处理器"""
        self._running = False
        
        if self._processor_task:
            await self._processor_task
        
        # 处理剩余的Span
        if self._batch:
            await self._export_batch()
        
        logger.info("批量Span处理器停止")
    
    async def on_start(self, span: Span):
        """Span开始"""
        pass
    
    async def on_end(self, span: Span):
        """Span结束"""
        try:
            await self._queue.put(span)
        except asyncio.QueueFull:
            logger.warning("Span队列已满，丢弃span")
    
    async def _process_loop(self):
        """处理循环"""
        while self._running:
            try:
                # 从队列获取span
                try:
                    span = await asyncio.wait_for(
                        self._queue.get(), timeout=1.0
                    )
                    self._batch.append(span)
                except asyncio.TimeoutError:
                    pass
                
                # 检查是否需要导出
                now = time.time()
                should_export = (
                    len(self._batch) >= self.max_batch_size or
                    (self._batch and now - self._last_export >= self.batch_timeout)
                )
                
                if should_export:
                    await self._export_batch()
                
            except Exception as e:
                logger.error(f"Span处理循环错误: {e}")
                await asyncio.sleep(1)
    
    async def _export_batch(self):
        """导出批量Span"""
        if not self._batch:
            return
        
        try:
            await self._export_spans(self._batch)
            self._batch.clear()
            self._last_export = time.time()
        except Exception as e:
            logger.error(f"导出Span失败: {e}")
    
    async def _export_spans(self, spans: List[Span]):
        """导出Span到后端"""
        # 这里可以实现不同的导出方式
        await self._export_to_stdout(spans)
        # await self._export_to_jaeger(spans)
        # await self._export_to_zipkin(spans)
    
    async def _export_to_stdout(self, spans: List[Span]):
        """导出到标准输出"""
        for span in spans:
            span_data = span.to_dict()
            print(f"TRACE: {json.dumps(span_data, ensure_ascii=False, default=str)}")


class Tracer:
    """追踪器"""
    
    def __init__(self, service_name: str, 
                 processors: Optional[List[SpanProcessor]] = None):
        self.service_name = service_name
        self.processors = processors or []
        
        # 资源信息
        self.resource = {
            "service.name": service_name,
            "service.version": "1.0.0"
        }
    
    async def start_span(self, operation_name: str,
                        context: Optional[TraceContext] = None,
                        kind: SpanKind = SpanKind.INTERNAL,
                        tags: Optional[Dict[str, Any]] = None) -> Span:
        """开始一个新的Span"""
        if context is None:
            context = current_trace_context.get()
        
        if context is None:
            context = TraceContext.create_new()
        
        span = Span(
            trace_id=context.trace_id,
            span_id=context.create_child_span_id(),
            parent_span_id=context.span_id,
            operation_name=operation_name,
            start_time=datetime.utcnow(),
            kind=kind,
            resource=self.resource.copy()
        )
        
        if tags:
            span.tags.update(tags)
        
        # 通知处理器
        for processor in self.processors:
            await processor.on_start(span)
        
        return span
    
    async def finish_span(self, span: Span):
        """结束Span"""
        span.finish()
        
        # 通知处理器
        for processor in self.processors:
            await processor.on_end(span)


class TracingMiddleware(BaseHTTPMiddleware):
    """链路追踪中间件"""
    
    def __init__(self, app,
                 service_name: str = "fastapi-service",
                 excluded_paths: Optional[List[str]] = None,
                 sampling_rate: float = 1.0,
                 max_queue_size: int = 1000):
        super().__init__(app)
        
        self.service_name = service_name
        self.excluded_paths = set(excluded_paths or ["/health", "/metrics", "/favicon.ico"])
        self.sampling_rate = sampling_rate
        
        # 初始化处理器
        self.span_processor = BatchSpanProcessor(max_queue_size=max_queue_size)
        
        # 初始化追踪器
        self.tracer = Tracer(
            service_name=service_name,
            processors=[self.span_processor]
        )
        
        # 统计信息
        self._stats = {
            "total_traces": 0,
            "sampled_traces": 0,
            "spans_created": 0,
            "spans_exported": 0
        }
        
        logger.info(f"链路追踪中间件初始化完成: {service_name}")
    
    async def startup(self):
        """中间件启动"""
        await self.span_processor.start()
    
    async def shutdown(self):
        """中间件关闭"""
        await self.span_processor.stop()
    
    async def dispatch(self, request: Request, call_next):
        """请求分发处理"""
        # 检查是否为排除路径
        if self._should_exclude_path(request.url.path):
            return await call_next(request)
        
        # 检查采样
        if not self._should_sample():
            return await call_next(request)
        
        # 从请求头中提取或创建追踪上下文
        trace_context = TraceContext.from_headers(dict(request.headers))
        if trace_context is None:
            trace_context = TraceContext.create_new()
        
        # 设置上下文
        current_trace_context.set(trace_context)
        
        # 创建根Span
        span = await self.tracer.start_span(
            operation_name=f"{request.method} {request.url.path}",
            context=trace_context,
            kind=SpanKind.SERVER,
            tags={
                "http.method": request.method,
                "http.url": str(request.url),
                "http.scheme": request.url.scheme,
                "http.host": request.url.hostname,
                "http.target": request.url.path,
                "user_agent.original": request.headers.get("user-agent", ""),
                "client.address": self._get_client_ip(request)
            }
        )
        
        # 将追踪信息添加到请求状态
        request.state.trace_context = trace_context
        request.state.span = span
        
        # 更新统计信息
        self._stats["total_traces"] += 1
        self._stats["sampled_traces"] += 1
        self._stats["spans_created"] += 1
        
        response = None
        
        try:
            # 添加追踪头到请求上下文
            span.add_event("request.start", {
                "http.request_content_length": request.headers.get("content-length", "0")
            })
            
            # 处理请求
            response = await call_next(request)
            
            # 设置响应信息
            span.set_tag("http.status_code", response.status_code)
            span.set_tag("http.response_content_length", 
                        response.headers.get("content-length", "0"))
            
            # 根据状态码设置span状态
            if response.status_code >= 400:
                span.set_status(SpanStatus.ERROR, f"HTTP {response.status_code}")
            else:
                span.set_status(SpanStatus.OK)
            
            span.add_event("request.end", {
                "http.status_code": response.status_code
            })
            
            # 添加追踪头到响应
            response.headers["x-trace-id"] = trace_context.trace_id
            response.headers["x-span-id"] = span.span_id
            
            return response
            
        except Exception as e:
            # 记录错误信息
            span.set_status(SpanStatus.ERROR, str(e))
            span.add_event("exception", {
                "exception.type": type(e).__name__,
                "exception.message": str(e),
                "exception.stacktrace": traceback.format_exc()
            })
            
            raise e
        
        finally:
            # 结束span
            await self.tracer.finish_span(span)
    
    def _should_exclude_path(self, path: str) -> bool:
        """检查是否应该排除路径"""
        return any(path.startswith(excluded) for excluded in self.excluded_paths)
    
    def _should_sample(self) -> bool:
        """检查是否应该采样"""
        import random
        return random.random() < self.sampling_rate
    
    def _get_client_ip(self, request: Request) -> str:
        """获取客户端IP地址"""
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        return request.client.host if request.client else "unknown"
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return self._stats.copy()


# 上下文管理器
class trace_span:
    """追踪Span上下文管理器"""
    
    def __init__(self, operation_name: str,
                 tracer: Optional[Tracer] = None,
                 kind: SpanKind = SpanKind.INTERNAL,
                 tags: Optional[Dict[str, Any]] = None):
        self.operation_name = operation_name
        self.tracer = tracer
        self.kind = kind
        self.tags = tags
        self.span = None
    
    async def __aenter__(self) -> Span:
        if self.tracer is None:
            # 尝试从全局获取
            raise ValueError("需要提供tracer实例")
        
        self.span = await self.tracer.start_span(
            self.operation_name,
            kind=self.kind,
            tags=self.tags
        )
        return self.span
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.span:
            if exc_type:
                self.span.set_status(SpanStatus.ERROR, str(exc_val))
                self.span.add_event("exception", {
                    "exception.type": exc_type.__name__ if exc_type else "",
                    "exception.message": str(exc_val) if exc_val else ""
                })
            else:
                self.span.set_status(SpanStatus.OK)
            
            await self.tracer.finish_span(self.span)


# 装饰器
def traced(operation_name: Optional[str] = None,
           kind: SpanKind = SpanKind.INTERNAL,
           tags: Optional[Dict[str, Any]] = None):
    """追踪装饰器"""
    def decorator(func):
        nonlocal operation_name
        if operation_name is None:
            operation_name = f"{func.__module__}.{func.__name__}"
        
        async def async_wrapper(*args, **kwargs):
            # 需要从上下文获取tracer
            # 这里简化处理
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                # 记录错误
                logger.error(f"追踪函数执行错误: {operation_name}, {e}")
                raise e
        
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.error(f"追踪函数执行错误: {operation_name}, {e}")
                raise e
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    
    return decorator


# 便利函数
def create_tracing_middleware(
    service_name: str = "fastapi-service",
    excluded_paths: Optional[List[str]] = None,
    sampling_rate: float = 1.0,
    max_queue_size: int = 1000
) -> TracingMiddleware:
    """创建链路追踪中间件实例"""
    
    return TracingMiddleware(
        app=None,
        service_name=service_name,
        excluded_paths=excluded_paths,
        sampling_rate=sampling_rate,
        max_queue_size=max_queue_size
    )


def get_current_trace_context() -> Optional[TraceContext]:
    """获取当前追踪上下文"""
    return current_trace_context.get()


def get_current_span(request: Request) -> Optional[Span]:
    """获取当前Span"""
    return getattr(request.state, "span", None)


if __name__ == "__main__":
    # 测试代码
    import uvicorn
    from fastapi import FastAPI
    
    app = FastAPI()
    
    # 创建链路追踪中间件
    tracing_middleware = create_tracing_middleware(
        service_name="test-service",
        excluded_paths=["/health", "/docs", "/redoc"],
        sampling_rate=1.0
    )
    
    app.add_middleware(TracingMiddleware, **tracing_middleware.__dict__)
    
    @app.on_event("startup")
    async def startup():
        await tracing_middleware.startup()
    
    @app.on_event("shutdown")
    async def shutdown():
        await tracing_middleware.shutdown()
    
    @app.get("/")
    @traced("root_endpoint")
    async def root(request: Request):
        span = get_current_span(request)
        if span:
            span.add_event("custom_event", {"user_action": "access_root"})
        return {"message": "Hello World", "trace_id": get_current_trace_context().trace_id if get_current_trace_context() else None}
    
    @app.get("/health")
    async def health_check():
        return {"status": "healthy"}
    
    logger.info("链路追踪中间件测试服务启动")
    uvicorn.run(app, host="0.0.0.0", port=8000)