#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
⚙️ L_GATEWAY层统一配置管理

基于智能二层配置架构:
- Layer1: config.configuration_manager (统一数据源)
- Layer2: 专业配置模型 (网关专业验证)

File Version: v1.0
Created Date: 2025-09-04
Author: Claude-Sonnet4 (配置架构重构)
Purpose: 网关层专业配置管理，统一所有子模块配置
"""

# 版本信息
__version__ = "1.0.0"
__author__ = "Claude-Sonnet4"
__description__ = "L_GATEWAY层统一配置管理"

# 网关核心配置导入
try:
    from L_GATEWAY.config.settings import (
        GatewaySettings,
        DatabaseConfig,
        RedisConfig,
        SecurityConfig,
        get_gateway_settings
    )
except ImportError as e:
    print(f"Warning: 网关核心配置导入失败: {e}")
    GatewaySettings = None

# 集成配置导入
try:
    from L_GATEWAY.config.integration import (
        GatewayIntegrationConfig,
        get_integration_config,
        get_service_endpoint,
        call_service_layer
    )
except ImportError as e:
    print(f"Warning: 网关集成配置导入失败: {e}")
    GatewayIntegrationConfig = None

# 认证服务配置导入
try:
    from L_GATEWAY.config.auth_settings import AuthSettings
except ImportError as e:
    print(f"Warning: 认证服务配置导入失败: {e}")
    AuthSettings = None

# 负载均衡器配置导入
try:
    from L_GATEWAY.config.load_balancer_settings import LoadBalancerSettings
except ImportError as e:
    print(f"Warning: 负载均衡器配置导入失败: {e}")
    LoadBalancerSettings = None

# 统一配置获取接口
from config.configuration_manager import get_gateway_config

# 专业配置工厂函数
def get_api_gateway_config():
    """获取API网关配置"""
    if GatewaySettings:
        try:
            return GatewaySettings.from_unified_config()
        except Exception:
            pass
    return get_gateway_config("api_gateway")

def get_auth_service_config():
    """获取认证服务配置"""
    if AuthSettings:
        try:
            return AuthSettings.from_unified_config()
        except Exception:
            pass
    return get_gateway_config("auth")

def get_load_balancer_config():
    """获取负载均衡器配置"""
    if LoadBalancerSettings:
        try:
            return LoadBalancerSettings.from_unified_config()
        except Exception:
            pass
    return get_gateway_config("load_balancer")

# 通用网关配置获取
def get_database_config():
    """获取数据库配置"""
    if DatabaseConfig:
        try:
            return DatabaseConfig.from_unified_config()
        except Exception:
            pass
    return get_gateway_config("database")

def get_redis_config():
    """获取Redis配置"""
    if RedisConfig:
        try:
            return RedisConfig.from_unified_config()
        except Exception:
            pass
    return get_gateway_config("redis")

# 模块导出
__all__ = [
    # 配置模型类（如果可用）
    "GatewaySettings",
    "DatabaseConfig", 
    "RedisConfig",
    "SecurityConfig",
    "GatewayIntegrationConfig",
    "AuthSettings",
    "LoadBalancerSettings",
    
    # 配置工厂函数
    "get_api_gateway_config",
    "get_auth_service_config",
    "get_load_balancer_config",
    "get_database_config",
    "get_redis_config",
    
    # 核心功能函数
    "get_gateway_settings",
    "get_integration_config",
    "get_service_endpoint", 
    "call_service_layer",
    
    # 元数据
    "__version__",
    "__author__",
    "__description__"
]