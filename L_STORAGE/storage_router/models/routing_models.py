#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-21 (Redis专家兼职Storage Router)
Purpose: 路由规则和配置模型定义
Dependencies: pydantic>=2.0
Status: Active

Description:
    定义存储路由的配置模型，包括路由规则、策略配置、
    性能阈值等，基于Redis专家的性能优化经验。
"""

import time
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field, validator


class TimePeriod(str, Enum):
    """时间周期"""

    PEAK_HOURS = "peak_hours"  # 高峰时段 9:30-11:30, 13:00-15:00
    OFF_HOURS = "off_hours"  # 低峰时段
    AFTER_MARKET = "after_market"  # 盘后时段 15:00-9:30
    WEEKEND = "weekend"  # 周末


class DataSize(str, Enum):
    """数据大小分类"""

    TINY = "tiny"  # < 1KB
    SMALL = "small"  # 1KB - 100KB
    MEDIUM = "medium"  # 100KB - 10MB
    LARGE = "large"  # 10MB - 1GB
    HUGE = "huge"  # > 1GB


class AccessFrequency(str, Enum):
    """访问频率"""

    VERY_HIGH = "very_high"  # > 1000 QPS
    HIGH = "high"  # 100-1000 QPS
    MEDIUM = "medium"  # 10-100 QPS
    LOW = "low"  # 1-10 QPS
    VERY_LOW = "very_low"  # < 1 QPS


class RoutingRule(BaseModel):
    """路由规则配置"""

    name: str = Field(description="规则名称")
    priority: int = Field(default=5, ge=0, le=10, description="优先级 0-10")
    enabled: bool = Field(default=True, description="是否启用")

    # 匹配条件
    data_categories: List[str] = Field(default=[], description="数据分类匹配")
    operation_types: List[str] = Field(default=[], description="操作类型匹配")
    time_periods: List[TimePeriod] = Field(default=[], description="时间周期匹配")
    data_size_range: Optional[Dict[str, int]] = Field(
        default=None, description="数据大小范围 {min_bytes, max_bytes}"
    )
    access_frequency: Optional[AccessFrequency] = Field(
        default=None, description="访问频率要求"
    )

    # 系统约束
    max_latency_ms: Optional[float] = Field(default=None, description="最大延迟要求")
    max_cost: Optional[float] = Field(default=None, description="最大成本约束")
    durability_requirement: bool = Field(default=True, description="持久性要求")
    consistency_level: str = Field(default="eventual", description="一致性级别")

    # 路由目标
    primary_layer: str = Field(description="主存储层")
    backup_layers: List[str] = Field(default=[], description="备用存储层")

    # 元数据
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    created_by: str = Field(default="system")
    description: str = Field(default="", description="规则描述")


class LayerConfiguration(BaseModel):
    """存储层配置"""

    layer: str = Field(description="存储层名称")
    enabled: bool = Field(default=True, description="是否启用")

    # 性能特征
    expected_latency_ms: float = Field(description="期望延迟")
    max_latency_ms: float = Field(description="最大延迟")
    expected_throughput_qps: int = Field(description="期望吞吐量")
    max_concurrent_connections: int = Field(description="最大并发连接")

    # 容量限制
    max_data_size_per_item: int = Field(description="单项最大数据量(字节)")
    max_total_items: int = Field(description="最大条目数")
    storage_cost_per_gb_per_day: float = Field(description="存储成本(GB/天)")

    # 数据特征
    supports_ttl: bool = Field(default=False, description="支持TTL")
    supports_transactions: bool = Field(default=False, description="支持事务")
    supports_complex_queries: bool = Field(default=False, description="支持复杂查询")
    supports_streaming: bool = Field(default=False, description="支持流式处理")

    # 可靠性
    durability_level: str = Field(default="high", description="持久性级别")
    replication_factor: int = Field(default=1, description="副本因子")
    backup_frequency_hours: int = Field(default=24, description="备份频率(小时)")

    # 维护窗口
    maintenance_window_start: str = Field(
        default="02:00", description="维护窗口开始时间"
    )
    maintenance_window_duration_hours: int = Field(
        default=2, description="维护窗口时长"
    )


class PerformanceThreshold(BaseModel):
    """性能阈值配置"""

    layer: str = Field(description="存储层")
    metric_name: str = Field(description="指标名称")

    # 阈值设置
    warning_threshold: float = Field(description="警告阈值")
    critical_threshold: float = Field(description="严重阈值")
    unit: str = Field(description="单位")

    # 时间窗口
    evaluation_window_seconds: int = Field(default=60, description="评估窗口")
    consecutive_violations: int = Field(default=3, description="连续违反次数")

    # 响应动作
    warning_action: str = Field(default="log", description="警告动作")
    critical_action: str = Field(default="failover", description="严重动作")
    auto_recovery: bool = Field(default=True, description="自动恢复")
    recovery_delay_seconds: int = Field(default=300, description="恢复延迟")


class RoutingPolicy(BaseModel):
    """路由策略配置"""

    name: str = Field(description="策略名称")
    strategy_type: str = Field(description="策略类型")
    enabled: bool = Field(default=True, description="是否启用")
    weight: float = Field(default=1.0, ge=0.0, le=1.0, description="策略权重")

    # 策略参数
    parameters: Dict[str, Any] = Field(default={}, description="策略参数")

    # 适用范围
    applicable_operations: List[str] = Field(default=[], description="适用操作")
    applicable_layers: List[str] = Field(default=[], description="适用层级")

    # 决策配置
    decision_cache_ttl_seconds: int = Field(default=300, description="决策缓存TTL")
    max_decision_time_ms: float = Field(default=10.0, description="最大决策时间")

    # 学习配置
    enable_machine_learning: bool = Field(default=False, description="启用机器学习")
    learning_sample_rate: float = Field(default=0.1, description="学习采样率")
    model_update_interval_hours: int = Field(default=24, description="模型更新间隔")


class FailoverConfiguration(BaseModel):
    """故障切换配置"""

    primary_layer: str = Field(description="主存储层")
    backup_layers: List[str] = Field(description="备用存储层")

    # 检测配置
    health_check_interval_seconds: int = Field(default=30, description="健康检查间隔")
    failure_detection_threshold: int = Field(default=3, description="故障检测阈值")
    health_check_timeout_ms: int = Field(default=5000, description="健康检查超时")

    # 切换配置
    auto_failover_enabled: bool = Field(default=True, description="自动故障切换")
    failover_timeout_seconds: int = Field(default=60, description="故障切换超时")
    data_consistency_check: bool = Field(default=True, description="数据一致性检查")

    # 恢复配置
    auto_recovery_enabled: bool = Field(default=True, description="自动恢复")
    recovery_validation_checks: List[str] = Field(
        default=[], description="恢复验证检查"
    )
    recovery_warmup_period_seconds: int = Field(default=300, description="恢复预热期")

    # 通知配置
    notification_enabled: bool = Field(default=True, description="通知启用")
    notification_channels: List[str] = Field(default=[], description="通知渠道")


class CacheConfiguration(BaseModel):
    """路由缓存配置"""

    enabled: bool = Field(default=True, description="启用缓存")
    provider: str = Field(default="redis", description="缓存提供者")

    # 缓存策略
    default_ttl_seconds: int = Field(default=300, description="默认TTL")
    max_cache_size_mb: int = Field(default=1024, description="最大缓存大小")
    eviction_policy: str = Field(default="lru", description="淘汰策略")

    # 性能配置
    max_key_size_bytes: int = Field(default=1024, description="最大键大小")
    max_value_size_bytes: int = Field(
        default=10485760, description="最大值大小"
    )  # 10MB
    compression_enabled: bool = Field(default=True, description="启用压缩")
    compression_threshold_bytes: int = Field(default=1024, description="压缩阈值")

    # 预热配置
    warmup_enabled: bool = Field(default=True, description="启用预热")
    warmup_strategies: List[str] = Field(
        default=["popular_keys"], description="预热策略"
    )
    warmup_concurrency: int = Field(default=10, description="预热并发度")


class MonitoringConfiguration(BaseModel):
    """监控配置"""

    enabled: bool = Field(default=True, description="启用监控")
    collection_interval_seconds: int = Field(default=60, description="采集间隔")

    # 指标配置
    metrics_retention_days: int = Field(default=30, description="指标保留天数")
    detailed_metrics_enabled: bool = Field(default=True, description="详细指标")
    custom_metrics: List[str] = Field(default=[], description="自定义指标")

    # 导出配置
    prometheus_enabled: bool = Field(default=True, description="Prometheus导出")
    prometheus_port: int = Field(default=9090, description="Prometheus端口")
    grafana_dashboard_enabled: bool = Field(default=True, description="Grafana仪表板")

    # 告警配置
    alerting_enabled: bool = Field(default=True, description="告警启用")
    alert_channels: List[str] = Field(default=[], description="告警渠道")
    alert_severity_levels: List[str] = Field(
        default=["warning", "critical"], description="告警级别"
    )


__all__ = [
    "TimePeriod",
    "DataSize",
    "AccessFrequency",
    "RoutingRule",
    "LayerConfiguration",
    "PerformanceThreshold",
    "RoutingPolicy",
    "FailoverConfiguration",
    "CacheConfiguration",
    "MonitoringConfiguration",
]
