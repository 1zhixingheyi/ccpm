"""
集成测试包

本包包含Service Layer的集成测试：
- 中间件栈集成测试 (test_middleware_integration.py)
- 编排系统端到端测试 (test_orchestration_e2e.py)

测试覆盖：
- 中间件栈协调工作验证
- 完整工作流生命周期测试
- 跨组件通信和数据流测试
- 系统集成错误处理测试
- 基础性能和并发能力验证

Author: Claude-09 (测试框架优化专家)
Created: 2025-08-29
Version: v1.0
测试覆盖率目标: 80%+
"""

__all__ = [
    'test_middleware_integration',
    'test_orchestration_e2e'
]

# 测试模块版本信息
__version__ = "1.0.0"
__test_framework_version__ = "个人使用优化版"

# 集成测试配置
INTEGRATION_TEST_CONFIG = {
    "test_timeout": 60,  # 秒，集成测试需要更长时间
    "concurrent_test_limit": 10,
    "mock_external_dependencies": True,
    "enable_performance_monitoring": True,
    "cleanup_after_test": True
}

# 测试覆盖率目标
COVERAGE_TARGETS = {
    "middleware_integration": 80,
    "orchestration_e2e": 75,
    "overall": 80
}

# 测试数据配置
TEST_DATA_CONFIG = {
    "sample_requests_count": 50,
    "concurrent_load_levels": [10, 25, 50],
    "performance_thresholds": {
        "max_response_time_ms": 500,
        "min_success_rate": 0.9,
        "min_throughput_rps": 10
    }
}