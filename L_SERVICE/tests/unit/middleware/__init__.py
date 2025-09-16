"""
中间件单元测试包

本包包含Service Layer中间件模块的单元测试：
- 认证中间件测试 (test_auth_middleware.py)
- 日志中间件测试 (test_logging_middleware.py)
- 限流中间件测试 (test_rate_limit_middleware.py)
- 链路追踪中间件测试 (test_tracing_middleware.py)

测试覆盖：
- JWT令牌验证和管理
- 用户认证和授权流程
- 结构化日志记录和追踪
- 多算法限流策略实现
- 分布式链路追踪功能

Author: Claude-09 (测试框架优化专家)
Created: 2025-08-29
Version: v1.0
测试覆盖率目标: 85%+
"""

__all__ = [
    'test_auth_middleware',
    'test_logging_middleware', 
    'test_rate_limit_middleware',
    'test_tracing_middleware'
]

# 测试模块版本信息
__version__ = "1.0.0"
__test_framework_version__ = "个人使用优化版"

# 测试配置
TEST_CONFIG = {
    "test_timeout": 30,  # 秒
    "concurrent_test_limit": 20,
    "mock_external_services": True,
    "performance_test_enabled": True
}

# 测试覆盖率目标
COVERAGE_TARGETS = {
    "auth_middleware": 85,
    "logging_middleware": 85,
    "rate_limit_middleware": 85,
    "tracing_middleware": 85,
    "overall": 85
}