"""
性能测试包

本包包含Service Layer的性能测试：
- 五层架构集成性能测试 (test_five_layer_integration.py)  
- 系统性能基准测试 (test_performance_benchmarks.py) - 已存在

测试覆盖：
- 跨层数据流性能验证
- 端到端响应时间测试
- 系统整体吞吐量测试  
- 并发处理能力测试
- 资源使用优化验证
- 可扩展性基准测试

Author: Claude-09 (测试框架优化专家)
Created: 2025-08-29
Version: v1.0
性能测试目标: QPS>50, P95<200ms, 成功率>90%
"""

__all__ = [
    'test_five_layer_integration',
    'test_performance_benchmarks'
]

# 测试模块版本信息
__version__ = "1.0.0"
__test_framework_version__ = "个人使用优化版"

# 性能测试配置
PERFORMANCE_TEST_CONFIG = {
    "test_timeout": 300,  # 5分钟，性能测试需要更长时间
    "warm_up_requests": 10,
    "benchmark_duration_seconds": 30,
    "concurrent_levels": [1, 10, 25, 50, 100],
    "enable_resource_monitoring": True,
    "collect_detailed_metrics": True
}

# 性能基准目标
PERFORMANCE_TARGETS = {
    "min_throughput_rps": 50,
    "max_avg_response_time_ms": 100,
    "max_p95_response_time_ms": 200,
    "min_success_rate": 0.90,
    "max_memory_usage_mb": 512,
    "max_cpu_usage_percent": 70
}

# 五层架构测试配置
FIVE_LAYER_TEST_CONFIG = {
    "ui_layer_processing_time_ms": 10,
    "gateway_layer_processing_time_ms": 15,
    "service_layer_processing_time_ms": 30,
    "adapter_layer_processing_time_ms": 25,
    "storage_layer_processing_time_ms": 20,
    "cache_hit_rate_target": 0.3,
    "external_api_timeout_ms": 100
}

# 测试报告配置
REPORT_CONFIG = {
    "generate_html_report": True,
    "include_performance_charts": True,
    "save_raw_metrics": True,
    "export_csv_summary": True
}