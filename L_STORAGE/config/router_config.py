#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
⚙️ 统一存储路由器配置管理中心 - 解决配置分散问题

基于多专家决策系统分析，解决P0级配置分散问题：
- 统一延迟阈值配置
- 统一性能参数配置
- 统一监控参数配置
- 消除router_service和health_monitor的配置冲突

File Version: v2.1 - 实施智能二层配置架构
Created Date: 2025-08-29
Modified Date: 2025-09-04
Author: Claude-22 (基于多专家决策系统优化)
Purpose: 统一存储路由器配置，解决组件协调性问题
Dependencies: pydantic v2, yaml
Status: PRODUCTION_READY

配置架构: 实施智能二层配置架构，消除配置重复
- Layer1: 统一数据源层 (config.configuration_manager)
- Layer2: 专业配置模型层 (本文件UnifiedLayerConfig)
"""

from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from pydantic import BaseModel, Field, validator

# 导入统一配置管理器 - Layer1数据源
try:
    from config.configuration_manager import (
        get_clickhouse_config,
        get_minio_config,
        get_mysql_config,
        get_redis_config,
    )

    UNIFIED_CONFIG_AVAILABLE = True
except ImportError:
    UNIFIED_CONFIG_AVAILABLE = False


class StorageLayer(str, Enum):
    """统一存储层定义"""

    HOT = "hot"  # Redis
    WARM = "warm"  # ClickHouse
    COOL = "cool"  # MySQL
    COLD = "cold"  # MinIO


class StrategyType(str, Enum):
    """路由策略类型枚举"""

    TIME_BASED = "time_based"
    SIZE_BASED = "size_based"
    ACCESS_BASED = "access_based"
    PRIORITY_BASED = "priority_based"
    COST_BASED = "cost_based"
    HYBRID = "hybrid"


class StrategyConfig(BaseModel):
    """路由策略配置"""

    strategy_type: StrategyType
    enabled: bool = True
    weight: float = Field(default=1.0, ge=0.0, le=10.0)
    parameters: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        extra = "allow"


class UnifiedLayerConfig(BaseModel):
    """统一的存储层配置 - 智能二层配置架构Layer2专业配置模型"""

    storage_type: StorageLayer
    enabled: bool = True
    connection_config: Dict[str, Any]

    # 延迟配置 - 统一router_service和health_monitor的标准
    expected_latency_ms: float = Field(description="期望延迟")
    max_latency_ms: float = Field(description="最大延迟阈值")
    warning_latency_ms: float = Field(description="警告延迟阈值")

    # 性能配置
    expected_throughput_qps: int
    max_throughput_qps: int
    max_concurrent_connections: int

    # 容量配置
    max_data_size_per_item: int
    max_total_storage: int

    # 可靠性配置
    min_availability: float
    supports_transactions: bool = False
    durability_level: str = "standard"

    # 监控配置
    health_check_interval_seconds: int = Field(default=30, description="健康检查间隔")
    metrics_collection_interval_seconds: int = Field(
        default=60, description="指标收集间隔"
    )
    alert_threshold_error_rate: float = Field(
        default=0.05, description="错误率告警阈值"
    )

    # 成本配置
    cost_per_gb: float = Field(default=0.1, ge=0.0)
    max_response_time: float = Field(default=1000.0, gt=0.0)

    @classmethod
    def from_unified_config(
        cls,
        storage_type: StorageLayer,
        expected_latency_ms: float,
        max_latency_ms: float,
        warning_latency_ms: float,
        expected_throughput_qps: int,
        max_throughput_qps: int,
        max_concurrent_connections: int,
        max_data_size_per_item: int,
        max_total_storage: int,
        min_availability: float,
        **kwargs,
    ) -> "UnifiedLayerConfig":
        """从统一配置源创建存储层配置实例 - 智能二层架构Layer1+Layer2融合"""
        if not UNIFIED_CONFIG_AVAILABLE:
            raise ImportError(
                "统一配置管理器不可用，请检查config.configuration_manager导入"
            )

        # Layer1: 从统一数据源获取连接配置 (消除重复配置)
        if storage_type == StorageLayer.HOT:
            connection_config = get_redis_config()
        elif storage_type == StorageLayer.WARM:
            connection_config = get_clickhouse_config()
        elif storage_type == StorageLayer.COOL:
            connection_config = get_mysql_config()
        elif storage_type == StorageLayer.COLD:
            connection_config = get_minio_config()
        else:
            raise ValueError(f"不支持的存储类型: {storage_type}")

        # Layer2: 结合专业配置验证和业务逻辑
        return cls(
            storage_type=storage_type,
            connection_config=connection_config,  # 使用Layer1统一数据源
            expected_latency_ms=expected_latency_ms,
            max_latency_ms=max_latency_ms,
            warning_latency_ms=warning_latency_ms,
            expected_throughput_qps=expected_throughput_qps,
            max_throughput_qps=max_throughput_qps,
            max_concurrent_connections=max_concurrent_connections,
            max_data_size_per_item=max_data_size_per_item,
            max_total_storage=max_total_storage,
            min_availability=min_availability,
            **kwargs,
        )

    @validator("max_latency_ms")
    def validate_latency_hierarchy(cls, v, values):
        """验证延迟层次结构"""
        if "expected_latency_ms" in values and v <= values["expected_latency_ms"]:
            raise ValueError("max_latency_ms必须大于expected_latency_ms")
        if "warning_latency_ms" in values and v <= values["warning_latency_ms"]:
            raise ValueError("max_latency_ms必须大于warning_latency_ms")
        return v

    @validator("warning_latency_ms")
    def validate_warning_latency(cls, v, values):
        """验证警告延迟合理性"""
        if "expected_latency_ms" in values and v <= values["expected_latency_ms"]:
            raise ValueError("warning_latency_ms必须大于expected_latency_ms")
        return v

    class Config:
        extra = "allow"


class HealthCheckConfig(BaseModel):
    """健康检查配置"""

    enabled: bool = True
    check_interval: int = Field(default=30, ge=1, le=3600)  # 秒
    timeout: float = Field(default=5.0, gt=0.0)
    max_failures: int = Field(default=3, ge=1)
    recovery_threshold: int = Field(default=2, ge=1)

    # 检查项配置
    check_connectivity: bool = True
    check_performance: bool = True
    check_capacity: bool = False

    class Config:
        extra = "allow"


class PerformanceConfig(BaseModel):
    """性能配置"""

    # 路由决策性能
    max_decision_time: float = Field(default=1.0, gt=0.0)  # 毫秒
    cache_decisions: bool = True
    cache_ttl: int = Field(default=60, ge=1)  # 秒

    # 并发控制
    max_concurrent_requests: int = Field(default=1000, ge=1)
    request_timeout: float = Field(default=30.0, gt=0.0)  # 秒

    # 指标收集
    enable_metrics: bool = True
    metrics_buffer_size: int = Field(default=10000, ge=100)
    metrics_retention_hours: int = Field(default=24, ge=1)

    class Config:
        extra = "allow"


class RoutingRuleConfig(BaseModel):
    """路由规则配置"""

    rule_name: str
    conditions: Dict[str, Any]
    target_storage: StorageLayer
    priority: int = Field(default=1, ge=1)
    enabled: bool = True

    class Config:
        extra = "allow"


class RouterConfig(BaseModel):
    """统一的存储路由器配置"""

    # 基本配置
    router_name: str = Field(default="unified_storage_router")
    version: str = Field(default="2.0.0")

    # 存储层配置 - 统一所有组件使用的配置
    layer_configs: Dict[StorageLayer, UnifiedLayerConfig] = Field(default_factory=dict)
    storage_layers: Dict[str, UnifiedLayerConfig] = Field(
        default_factory=dict
    )  # 向后兼容

    # 策略配置 - 集成增强的策略管理
    strategies: List[StrategyConfig] = Field(default_factory=list)
    strategy_weights: Dict[str, float] = Field(
        default_factory=lambda: {
            "time_based": 0.3,
            "size_based": 0.4,
            "access_based": 0.3,
        }
    )
    default_strategy_weights: Dict[str, float] = Field(
        default_factory=lambda: {
            "time_based": 0.3,
            "size_based": 0.4,
            "access_based": 0.3,
        }
    )  # 向后兼容

    # 健康检查配置
    health_check: HealthCheckConfig = Field(default_factory=HealthCheckConfig)

    # 性能配置
    performance: PerformanceConfig = Field(default_factory=PerformanceConfig)

    # 路由规则配置
    routing_rules: List[RoutingRuleConfig] = Field(default_factory=list)

    # 协调配置 - 解决组件通信断裂问题
    coordination_config: Dict[str, Any] = Field(
        default_factory=lambda: {
            "health_sync_interval_seconds": 5,
            "decision_cache_ttl_seconds": 60,
            "metric_sharing_enabled": True,
            "real_time_health_updates": True,
        }
    )

    # 资源管理配置 - 解决重复资源问题
    resource_management: Dict[str, Any] = Field(
        default_factory=lambda: {
            "shared_connection_pool": True,
            "unified_metrics_collection": True,
            "connection_pool_size": 20,
            "metrics_cache_ttl_seconds": 30,
        }
    )

    # 全局配置
    enable_fallback: bool = True
    fallback_storage: StorageLayer = StorageLayer.COOL

    # 调试和日志
    debug_mode: bool = False
    log_level: str = Field(default="INFO")
    log_routing_decisions: bool = False

    @validator("strategies")
    def validate_strategies(cls, v):
        if not v:
            # 默认策略
            return [
                StrategyConfig(strategy_type=StrategyType.TIME_BASED, weight=0.3),
                StrategyConfig(strategy_type=StrategyType.SIZE_BASED, weight=0.4),
                StrategyConfig(strategy_type=StrategyType.ACCESS_BASED, weight=0.3),
            ]
        return v

    @validator("strategy_weights")
    def validate_strategy_weights(cls, v):
        total = sum(v.values())
        if abs(total - 1.0) > 0.01:
            raise ValueError(f"策略权重必须合计为1.0，当前为{total}")
        return v

    @validator("default_strategy_weights")
    def validate_default_strategy_weights(cls, v):
        total_weight = sum(v.values())
        if abs(total_weight - 1.0) > 0.01:  # 允许小的浮点误差
            raise ValueError(f"策略权重总和必须为1.0，当前为{total_weight}")
        return v

    @validator("fallback_storage")
    def validate_fallback_storage(cls, v, values):
        # 验证后备存储在layer_configs中存在
        layer_configs = values.get("layer_configs", {})
        if layer_configs and v not in layer_configs:
            raise ValueError(f"后备存储层{v}必须在layer_configs中配置")
        return v

    class Config:
        extra = "allow"

        # Pydantic V2 兼容性配置
        json_schema_extra = {
            "example": {
                "router_name": "production_router",
                "version": "1.0.0",
                "strategies": [
                    {
                        "strategy_type": "time_based",
                        "enabled": True,
                        "weight": 0.3,
                        "parameters": {
                            "hot_threshold_hours": 1,
                            "warm_threshold_hours": 24,
                            "cool_threshold_days": 30,
                        },
                    }
                ],
                "storage_layers": {
                    "hot": {
                        "storage_type": "hot",
                        "enabled": True,
                        "connection_config": {"host": "localhost", "port": 6379},
                        "performance_limits": {"max_qps": 10000, "max_latency": 1.0},
                    }
                },
                "health_check": {"enabled": True, "check_interval": 30, "timeout": 5.0},
                "performance": {
                    "max_decision_time": 1.0,
                    "enable_metrics": True,
                    "max_concurrent_requests": 1000,
                },
            }
        }


def create_default_router_config() -> RouterConfig:
    """创建默认路由器配置 - 使用智能二层配置架构消除配置重复"""

    if not UNIFIED_CONFIG_AVAILABLE:
        raise ImportError(
            "统一配置管理器不可用，无法创建配置，请检查config.configuration_manager导入"
        )

    return RouterConfig(
        router_name="default_router",
        strategies=[
            StrategyConfig(
                strategy_type=StrategyType.TIME_BASED,
                weight=0.3,
                parameters={
                    "hot_threshold_hours": 1,
                    "warm_threshold_hours": 24,
                    "cool_threshold_days": 30,
                    "cold_threshold_days": 365,
                },
            ),
            StrategyConfig(
                strategy_type=StrategyType.SIZE_BASED,
                weight=0.4,
                parameters={
                    "small_size_mb": 1,
                    "medium_size_mb": 100,
                    "large_size_gb": 1,
                },
            ),
            StrategyConfig(
                strategy_type=StrategyType.ACCESS_BASED,
                weight=0.3,
                parameters={
                    "high_frequency_threshold": 100,
                    "medium_frequency_threshold": 10,
                    "low_frequency_threshold": 1,
                },
            ),
        ],
        # 使用Layer2专业配置模型 + Layer1统一数据源 (消除配置重复)
        layer_configs={
            StorageLayer.HOT: UnifiedLayerConfig.from_unified_config(
                storage_type=StorageLayer.HOT,
                expected_latency_ms=5.0,
                max_latency_ms=10.0,
                warning_latency_ms=8.0,
                expected_throughput_qps=8000,
                max_throughput_qps=10000,
                max_concurrent_connections=1000,
                max_data_size_per_item=1024 * 1024,  # 1MB
                max_total_storage=16 * 1024 * 1024 * 1024,  # 16GB
                min_availability=0.999,
                supports_transactions=False,
                cost_per_gb=10.0,
            ),
            StorageLayer.WARM: UnifiedLayerConfig.from_unified_config(
                storage_type=StorageLayer.WARM,
                expected_latency_ms=50.0,
                max_latency_ms=100.0,
                warning_latency_ms=80.0,
                expected_throughput_qps=800,
                max_throughput_qps=1000,
                max_concurrent_connections=100,
                max_data_size_per_item=10 * 1024 * 1024,  # 10MB
                max_total_storage=10 * 1024 * 1024 * 1024 * 1024,  # 10TB
                min_availability=0.995,
                supports_transactions=True,
                cost_per_gb=3.0,
            ),
            StorageLayer.COOL: UnifiedLayerConfig.from_unified_config(
                storage_type=StorageLayer.COOL,
                expected_latency_ms=200.0,
                max_latency_ms=500.0,
                warning_latency_ms=400.0,
                expected_throughput_qps=400,
                max_throughput_qps=500,
                max_concurrent_connections=50,
                max_data_size_per_item=100 * 1024 * 1024,  # 100MB
                max_total_storage=5 * 1024 * 1024 * 1024 * 1024,  # 5TB
                min_availability=0.99,
                supports_transactions=True,
                cost_per_gb=1.0,
            ),
            StorageLayer.COLD: UnifiedLayerConfig.from_unified_config(
                storage_type=StorageLayer.COLD,
                expected_latency_ms=1000.0,
                max_latency_ms=2000.0,
                warning_latency_ms=1500.0,
                expected_throughput_qps=80,
                max_throughput_qps=100,
                max_concurrent_connections=20,
                max_data_size_per_item=1024 * 1024 * 1024,  # 1GB
                max_total_storage=100 * 1024 * 1024 * 1024 * 1024,  # 100TB
                min_availability=0.98,
                supports_transactions=False,
                cost_per_gb=0.1,
                health_check_interval_seconds=60,
                metrics_collection_interval_seconds=120,
                alert_threshold_error_rate=0.05,
            ),
        },
    )


def create_development_router_config() -> RouterConfig:
    """创建开发环境路由器配置"""
    config = create_default_router_config()
    config.router_name = "development_router"
    config.debug_mode = True
    config.log_level = "DEBUG"
    config.log_routing_decisions = True
    config.performance.enable_metrics = True
    config.health_check.check_interval = 60  # 开发环境检查间隔更长

    return config


def create_production_router_config() -> RouterConfig:
    """创建生产环境路由器配置"""
    config = create_default_router_config()
    config.router_name = "production_router"
    config.debug_mode = False
    config.log_level = "INFO"
    config.log_routing_decisions = False
    config.performance.enable_metrics = True
    config.performance.max_concurrent_requests = 5000
    config.health_check.check_interval = 15  # 生产环境更频繁的健康检查

    return config


def validate_router_config(config: RouterConfig) -> List[str]:
    """验证路由器配置 - 向后兼容方法"""
    issues = []

    # 检查策略权重总和
    total_weight = sum(s.weight for s in config.strategies if s.enabled)
    if abs(total_weight - 1.0) > 0.01:
        issues.append(f"启用策略权重总和应为1.0，当前为{total_weight}")

    # 检查存储层配置 (同时支持新旧字段)
    enabled_storages = []
    if config.layer_configs:
        enabled_storages = [
            name for name, cfg in config.layer_configs.items() if cfg.enabled
        ]
    elif config.storage_layers:
        enabled_storages = [
            name for name, cfg in config.storage_layers.items() if cfg.enabled
        ]

    if not enabled_storages:
        issues.append("至少需要启用一个存储层")

    # 检查后备存储是否可用
    if config.enable_fallback:
        fallback_name = config.fallback_storage.value

        # 检查 layer_configs 或 storage_layers
        fallback_found = False
        if config.layer_configs and config.fallback_storage in config.layer_configs:
            fallback_found = config.layer_configs[config.fallback_storage].enabled
        elif config.storage_layers and fallback_name in config.storage_layers:
            fallback_found = config.storage_layers[fallback_name].enabled

        if not fallback_found:
            issues.append(f"后备存储{fallback_name}未配置或未启用")

    return issues


def optimize_router_config_for_workload(
    config: RouterConfig, workload_characteristics: Dict[str, Any]
) -> RouterConfig:
    """根据工作负载特征优化路由器配置"""
    optimized_config = config.copy(deep=True)

    # 根据数据大小分布调整大小策略权重
    if workload_characteristics.get("avg_data_size_mb", 0) > 100:
        # 大数据场景，提高大小策略权重
        for strategy in optimized_config.strategies:
            if strategy.strategy_type == StrategyType.SIZE_BASED:
                strategy.weight = min(strategy.weight * 1.5, 0.6)

    # 根据访问频率调整访问策略权重
    if workload_characteristics.get("avg_access_frequency", 0) > 100:
        # 高频访问场景，提高访问策略权重
        for strategy in optimized_config.strategies:
            if strategy.strategy_type == StrategyType.ACCESS_BASED:
                strategy.weight = min(strategy.weight * 1.3, 0.5)

    # 重新平衡权重
    total_weight = sum(s.weight for s in optimized_config.strategies if s.enabled)
    for strategy in optimized_config.strategies:
        if strategy.enabled:
            strategy.weight = strategy.weight / total_weight

    return optimized_config


def create_production_unified_config() -> RouterConfig:
    """创建生产环境统一配置 - 解决配置冲突"""
    return create_production_router_config()


def get_unified_config() -> RouterConfig:
    """获取统一配置 - 所有组件使用相同配置"""
    global _global_config
    if _global_config is None:
        _global_config = create_production_unified_config()
    return _global_config


def set_unified_config(config: RouterConfig):
    """设置统一配置"""
    global _global_config
    _global_config = config


def get_layer_config(layer: StorageLayer) -> UnifiedLayerConfig:
    """获取特定存储层配置 - 统一接口"""
    config = get_unified_config()
    if layer not in config.layer_configs:
        raise ValueError(f"未配置存储层: {layer}")
    return config.layer_configs[layer]


def validate_config_consistency() -> Dict[str, Any]:
    """验证配置一致性 - 防止组件间配置冲突"""
    config = get_unified_config()
    issues = []
    warnings = []

    # 验证延迟配置合理性
    for layer, layer_config in config.layer_configs.items():
        if layer_config.expected_latency_ms >= layer_config.max_latency_ms:
            issues.append(f"{layer}: expected_latency_ms应小于max_latency_ms")

        if layer_config.warning_latency_ms >= layer_config.max_latency_ms:
            warnings.append(f"{layer}: warning_latency_ms应小于max_latency_ms")

    # 验证四层存储延迟递增
    if len(config.layer_configs) >= 4:
        latencies = [
            (
                StorageLayer.HOT,
                config.layer_configs[StorageLayer.HOT].expected_latency_ms,
            ),
            (
                StorageLayer.WARM,
                config.layer_configs[StorageLayer.WARM].expected_latency_ms,
            ),
            (
                StorageLayer.COOL,
                config.layer_configs[StorageLayer.COOL].expected_latency_ms,
            ),
            (
                StorageLayer.COLD,
                config.layer_configs[StorageLayer.COLD].expected_latency_ms,
            ),
        ]

        for i in range(len(latencies) - 1):
            if latencies[i][1] >= latencies[i + 1][1]:
                issues.append(
                    f"{latencies[i][0]}延迟({latencies[i][1]})应小于{latencies[i + 1][0]}延迟({latencies[i + 1][1]})"
                )

    return {
        "valid": len(issues) == 0,
        "issues": issues,
        "warnings": warnings,
        "total_layers": len(config.layer_configs),
        "config_version": config.version,
    }


def save_config_to_yaml(config: RouterConfig, file_path: str):
    """保存配置到YAML文件"""
    import yaml

    config_dict = config.dict()

    # 转换Enum为str
    if "layer_configs" in config_dict:
        layer_configs_dict = {}
        for layer, layer_config in config_dict["layer_configs"].items():
            layer_key = layer.value if hasattr(layer, "value") else str(layer)
            if isinstance(layer_config, dict):
                layer_configs_dict[layer_key] = layer_config
            else:
                layer_configs_dict[layer_key] = layer_config
        config_dict["layer_configs"] = layer_configs_dict

    with open(file_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(config_dict, f, default_flow_style=False, allow_unicode=True)


def load_config_from_yaml(file_path: str) -> RouterConfig:
    """从 YAML文件加载配置"""
    import yaml

    with open(file_path, "r", encoding="utf-8") as f:
        config_dict = yaml.safe_load(f)

    # 重建 layer_configs
    if "layer_configs" in config_dict:
        layer_configs = {}
        for layer_name, layer_config_dict in config_dict["layer_configs"].items():
            layer_configs[StorageLayer(layer_name)] = UnifiedLayerConfig(
                **layer_config_dict
            )
        config_dict["layer_configs"] = layer_configs

    return RouterConfig(**config_dict)


# 全局配置实例 - 解决配置分散问题
_global_config: Optional[RouterConfig] = None


if __name__ == "__main__":
    # 生成默认配置文件
    config = create_production_unified_config()
    save_config_to_yaml(config, "storage_router_unified_config.yaml")

    # 验证配置
    validation_result = validate_config_consistency()
    print(f"配置验证结果: {'通过' if validation_result['valid'] else '失败'}")
    if validation_result["issues"]:
        print("发现问题:", validation_result["issues"])
    if validation_result["warnings"]:
        print("警告:", validation_result["warnings"])
