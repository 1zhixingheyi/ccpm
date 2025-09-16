"""
配置模块单元测试包

本包包含Service Layer配置模块的单元测试：
- 服务发现配置测试 (test_discovery_config.py)

测试覆盖：
- 配置模型验证和序列化
- 多种服务发现后端配置 (Consul, ETCD, Kubernetes)
- 环境变量配置加载
- 配置工厂函数测试
- 健康检查配置验证

Author: Claude-09 (测试框架优化专家)
Created: 2025-08-29
Version: v1.0
测试覆盖率目标: 85%+
"""

__all__ = [
    'test_discovery_config'
]

# 测试模块版本信息
__version__ = "1.0.0"
__test_framework_version__ = "个人使用优化版"

# 测试配置
TEST_CONFIG = {
    "test_timeout": 30,  # 秒
    "mock_external_services": True,
    "config_validation_enabled": True,
    "environment_isolation": True
}

# 测试覆盖率目标
COVERAGE_TARGETS = {
    "discovery_config": 85,
    "service_config": 80,
    "overall": 85
}