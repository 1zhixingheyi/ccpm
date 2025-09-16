"""
中间件模块统一导出接口
企业级中间件系统集成模块

本模块提供了完整的中间件系统，包括：
- 身份认证与授权 (AuthMiddleware)
- API请求限流控制 (RateLimitMiddleware)  
- 请求日志记录 (LoggingMiddleware)
- 分布式链路追踪 (TracingMiddleware)

使用示例:
```python
from middleware import (
    AuthMiddleware, create_auth_middleware,
    RateLimitMiddleware, create_rate_limit_middleware,
    LoggingMiddleware, create_logging_middleware,
    TracingMiddleware, create_tracing_middleware
)

# 创建中间件实例
auth_middleware = create_auth_middleware("your-secret-key")
rate_limit_middleware = create_rate_limit_middleware(requests_per_minute=100)
logging_middleware = create_logging_middleware(log_level=LogLevel.INFO)
tracing_middleware = create_tracing_middleware(service_name="your-service")

# 添加到FastAPI应用
app.add_middleware(TracingMiddleware, **tracing_middleware.__dict__)
app.add_middleware(LoggingMiddleware, **logging_middleware.__dict__)
app.add_middleware(RateLimitMiddleware, **rate_limit_middleware.__dict__)
app.add_middleware(AuthMiddleware, **auth_middleware.__dict__)
```

Author: Claude-06-OPT
Date: 2025-08-29
Version: 1.0.0
"""

# 认证中间件
from L_SERVICE.middleware.auth_middleware import (
    AuthMiddleware,
    AuthType,
    Role,
    Permission,
    UserInfo,
    JWTManager,
    APIKeyManager,
    require_roles,
    require_permissions,
    get_current_user,
    create_auth_middleware
)

# 限流中间件
from L_SERVICE.middleware.rate_limit_middleware import (
    RateLimitMiddleware,
    RateLimitType,
    RateLimitScope,
    RateLimitConfig,
    RateLimitResult,
    RateLimiter,
    InMemoryTokenBucketLimiter,
    InMemorySlidingWindowLimiter,
    RedisTokenBucketLimiter,
    create_rate_limit_middleware
)

# 日志中间件
from L_SERVICE.middleware.logging_middleware import (
    LoggingMiddleware,
    LogLevel,
    RequestPhase,
    RequestMetadata,
    ResponseMetadata,
    PerformanceMetrics,
    LogEntry,
    SensitiveDataFilter,
    AsyncLogWriter,
    create_logging_middleware
)

# 链路追踪中间件
from L_SERVICE.middleware.tracing_middleware import (
    TracingMiddleware,
    SpanKind,
    SpanStatus,
    SpanEvent,
    TraceContext,
    Span,
    SpanProcessor,
    BatchSpanProcessor,
    Tracer,
    trace_span,
    traced,
    create_tracing_middleware,
    get_current_trace_context,
    get_current_span
)

__all__ = [
    # 认证中间件
    "AuthMiddleware",
    "AuthType", 
    "Role",
    "Permission",
    "UserInfo",
    "JWTManager",
    "APIKeyManager",
    "require_roles",
    "require_permissions", 
    "get_current_user",
    "create_auth_middleware",
    
    # 限流中间件
    "RateLimitMiddleware",
    "RateLimitType",
    "RateLimitScope", 
    "RateLimitConfig",
    "RateLimitResult",
    "RateLimiter",
    "InMemoryTokenBucketLimiter",
    "InMemorySlidingWindowLimiter",
    "RedisTokenBucketLimiter",
    "create_rate_limit_middleware",
    
    # 日志中间件
    "LoggingMiddleware",
    "LogLevel",
    "RequestPhase",
    "RequestMetadata", 
    "ResponseMetadata",
    "PerformanceMetrics",
    "LogEntry",
    "SensitiveDataFilter",
    "AsyncLogWriter",
    "create_logging_middleware",
    
    # 链路追踪中间件
    "TracingMiddleware",
    "SpanKind",
    "SpanStatus",
    "SpanEvent",
    "TraceContext",
    "Span", 
    "SpanProcessor",
    "BatchSpanProcessor",
    "Tracer",
    "trace_span",
    "traced",
    "create_tracing_middleware",
    "get_current_trace_context",
    "get_current_span"
]


def create_middleware_stack(
    # 认证配置
    auth_secret_key: str,
    auth_access_token_expire_minutes: int = 30,
    auth_excluded_paths: list = None,
    
    # 限流配置  
    rate_limit_requests_per_minute: int = 60,
    rate_limit_scope: RateLimitScope = RateLimitScope.IP,
    rate_limit_redis_url: str = None,
    
    # 日志配置
    log_level: LogLevel = LogLevel.INFO,
    log_excluded_paths: list = None,
    log_sensitive_fields: list = None,
    
    # 链路追踪配置
    tracing_service_name: str = "fastapi-service",
    tracing_sampling_rate: float = 1.0,
    tracing_excluded_paths: list = None
) -> dict:
    """
    创建完整的中间件栈配置
    
    返回包含所有中间件实例的字典，按推荐顺序排列:
    1. TracingMiddleware - 最外层，确保所有请求都被追踪
    2. LoggingMiddleware - 记录请求日志
    3. RateLimitMiddleware - 限流控制
    4. AuthMiddleware - 最内层，确保认证信息传递到业务逻辑
    """
    
    # 默认排除路径
    default_excluded_paths = ["/health", "/metrics", "/docs", "/redoc", "/openapi.json"]
    
    # 创建各个中间件实例
    middleware_stack = {
        "auth": create_auth_middleware(
            secret_key=auth_secret_key,
            access_token_expire_minutes=auth_access_token_expire_minutes,
            excluded_paths=auth_excluded_paths or default_excluded_paths
        ),
        
        "rate_limit": create_rate_limit_middleware(
            requests_per_minute=rate_limit_requests_per_minute,
            scope=rate_limit_scope,
            redis_url=rate_limit_redis_url,
            whitelist=None,
            blacklist=None
        ),
        
        "logging": create_logging_middleware(
            log_level=log_level,
            excluded_paths=log_excluded_paths or default_excluded_paths,
            sensitive_fields=log_sensitive_fields,
            enable_async_logging=True
        ),
        
        "tracing": create_tracing_middleware(
            service_name=tracing_service_name,
            excluded_paths=tracing_excluded_paths or default_excluded_paths,
            sampling_rate=tracing_sampling_rate
        )
    }
    
    return middleware_stack


def add_middleware_to_app(app, middleware_stack: dict):
    """
    将中间件栈添加到FastAPI应用
    
    注意: 中间件的添加顺序很重要，最后添加的中间件最先执行
    因此按照相反的执行顺序添加
    """
    
    # 按执行顺序的相反顺序添加中间件
    if "auth" in middleware_stack:
        app.add_middleware(AuthMiddleware, **middleware_stack["auth"].__dict__)
    
    if "rate_limit" in middleware_stack:
        app.add_middleware(RateLimitMiddleware, **middleware_stack["rate_limit"].__dict__)
    
    if "logging" in middleware_stack:
        app.add_middleware(LoggingMiddleware, **middleware_stack["logging"].__dict__)
    
    if "tracing" in middleware_stack:
        app.add_middleware(TracingMiddleware, **middleware_stack["tracing"].__dict__)


# 便利函数用于完整的中间件设置
def setup_enterprise_middleware(
    app,
    auth_secret_key: str,
    service_name: str = "fastapi-service",
    **kwargs
):
    """
    为企业级应用设置完整的中间件栈
    
    这是一个一键式设置函数，包含所有企业级中间件的最佳实践配置
    """
    
    # 创建中间件栈
    middleware_stack = create_middleware_stack(
        auth_secret_key=auth_secret_key,
        tracing_service_name=service_name,
        **kwargs
    )
    
    # 添加到应用
    add_middleware_to_app(app, middleware_stack)
    
    # 添加生命周期事件处理
    @app.on_event("startup")
    async def startup_middleware():
        if "logging" in middleware_stack:
            await middleware_stack["logging"].startup()
        if "tracing" in middleware_stack:
            await middleware_stack["tracing"].startup()
    
    @app.on_event("shutdown")
    async def shutdown_middleware():
        if "logging" in middleware_stack:
            await middleware_stack["logging"].shutdown()
        if "tracing" in middleware_stack:
            await middleware_stack["tracing"].shutdown()
    
    return middleware_stack


# 版本信息
__version__ = "1.0.0"
__author__ = "Claude-06-OPT"
__email__ = "support@lianghua-trading.com"
__status__ = "Production"