#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-21 (Redis专家兼职Storage Router)
Purpose: 存储策略模型定义
Dependencies: pydantic>=2.0
Status: Active

Description:
    定义各种存储路由策略的参数模型，支持基于时间、大小、
    访问频率、优先级等多维度的智能路由策略。
"""

import time
from datetime import datetime, time
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
from pydantic import BaseModel, Field, validator


class WeightingMethod(str, Enum):
    """权重计算方法"""

    LINEAR = "linear"
    EXPONENTIAL = "exponential"
    LOGARITHMIC = "logarithmic"
    SIGMOID = "sigmoid"
    CUSTOM = "custom"


class TimeBasedStrategyConfig(BaseModel):
    """基于时间的路由策略配置"""

    strategy_name: str = Field(default="time_based", description="策略名称")

    # 时间规则
    peak_hours: List[Tuple[time, time]] = Field(
        default=[(time(9, 30), time(11, 30)), (time(13, 0), time(15, 0))],
        description="高峰时段",
    )
    off_peak_hours: List[Tuple[time, time]] = Field(
        default=[(time(15, 0), time(21, 0))], description="低峰时段"
    )
    maintenance_windows: List[Tuple[time, time]] = Field(
        default=[(time(2, 0), time(4, 0))], description="维护窗口"
    )

    # 时间段到存储层的映射
    peak_hours_layers: List[str] = Field(
        default=["hot", "warm"], description="高峰时段优先层级"
    )
    off_peak_layers: List[str] = Field(
        default=["warm", "cool", "hot"], description="低峰时段优先层级"
    )
    maintenance_layers: List[str] = Field(
        default=["cool", "cold"], description="维护期间优先层级"
    )

    # 数据老化规则
    hot_to_warm_hours: int = Field(default=1, description="HOT→WARM迁移时间(小时)")
    warm_to_cool_days: int = Field(default=7, description="WARM→COOL迁移时间(天)")
    cool_to_cold_days: int = Field(default=30, description="COOL→COLD迁移时间(天)")

    # 季节性调整
    seasonal_adjustment_enabled: bool = Field(
        default=False, description="启用季节性调整"
    )
    seasonal_patterns: Dict[str, float] = Field(
        default={"spring": 1.0, "summer": 1.2, "autumn": 1.1, "winter": 0.9},
        description="季节性模式权重",
    )


class SizeBasedStrategyConfig(BaseModel):
    """基于大小的路由策略配置"""

    strategy_name: str = Field(default="size_based", description="策略名称")

    # 大小阈值 (字节)
    tiny_threshold: int = Field(default=1024, description="微小数据阈值")  # 1KB
    small_threshold: int = Field(default=102400, description="小数据阈值")  # 100KB
    medium_threshold: int = Field(default=10485760, description="中等数据阈值")  # 10MB
    large_threshold: int = Field(default=1073741824, description="大数据阈值")  # 1GB

    # 大小到存储层的映射
    size_layer_mapping: Dict[str, List[str]] = Field(
        default={
            "tiny": ["hot", "warm"],
            "small": ["hot", "warm", "cool"],
            "medium": ["warm", "cool"],
            "large": ["cool", "cold"],
            "huge": ["cold"],
        },
        description="大小到存储层映射",
    )

    # 压缩策略
    compression_thresholds: Dict[str, int] = Field(
        default={
            "hot": 0,  # HOT层不压缩
            "warm": 1024,  # WARM层>1KB压缩
            "cool": 512,  # COOL层>512B压缩
            "cold": 0,  # COLD层全部压缩
        },
        description="各层压缩阈值",
    )

    # 分片策略
    sharding_enabled: bool = Field(default=True, description="启用分片")
    sharding_threshold: int = Field(default=104857600, description="分片阈值(100MB)")
    shard_size: int = Field(default=10485760, description="分片大小(10MB)")


class AccessBasedStrategyConfig(BaseModel):
    """基于访问频率的路由策略配置"""

    strategy_name: str = Field(default="access_based", description="策略名称")

    # 访问频率阈值 (QPS)
    very_high_qps: float = Field(default=1000.0, description="极高频访问阈值")
    high_qps: float = Field(default=100.0, description="高频访问阈值")
    medium_qps: float = Field(default=10.0, description="中频访问阈值")
    low_qps: float = Field(default=1.0, description="低频访问阈值")

    # 访问模式到存储层映射
    access_layer_mapping: Dict[str, List[str]] = Field(
        default={
            "very_high": ["hot"],
            "high": ["hot", "warm"],
            "medium": ["warm", "cool", "hot"],
            "low": ["cool", "warm"],
            "very_low": ["cool", "cold"],
        },
        description="访问频率到存储层映射",
    )

    # 热点检测配置
    hotspot_detection_enabled: bool = Field(default=True, description="启用热点检测")
    hotspot_threshold_multiplier: float = Field(
        default=10.0, description="热点阈值倍数"
    )
    hotspot_window_minutes: int = Field(default=5, description="热点检测窗口(分钟)")

    # 冷数据检测配置
    cold_data_detection_enabled: bool = Field(
        default=True, description="启用冷数据检测"
    )
    cold_data_threshold_hours: int = Field(default=24, description="冷数据阈值(小时)")
    cold_data_migration_enabled: bool = Field(
        default=True, description="启用冷数据迁移"
    )

    # 访问预测
    access_prediction_enabled: bool = Field(default=False, description="启用访问预测")
    prediction_model_type: str = Field(
        default="linear_regression", description="预测模型类型"
    )
    prediction_horizon_hours: int = Field(default=24, description="预测时间范围(小时)")


class PriorityBasedStrategyConfig(BaseModel):
    """基于优先级的路由策略配置"""

    strategy_name: str = Field(default="priority_based", description="策略名称")

    # 优先级定义
    priority_levels: List[str] = Field(
        default=["critical", "high", "normal", "low"], description="优先级级别"
    )

    # 优先级到存储层映射
    priority_layer_mapping: Dict[str, List[str]] = Field(
        default={
            "critical": ["hot"],
            "high": ["hot", "warm"],
            "normal": ["warm", "cool"],
            "low": ["cool", "cold"],
        },
        description="优先级到存储层映射",
    )

    # SLA配置
    sla_requirements: Dict[str, Dict[str, float]] = Field(
        default={
            "critical": {"max_latency_ms": 1.0, "availability": 99.99},
            "high": {"max_latency_ms": 10.0, "availability": 99.9},
            "normal": {"max_latency_ms": 100.0, "availability": 99.0},
            "low": {"max_latency_ms": 1000.0, "availability": 95.0},
        },
        description="SLA要求",
    )

    # 资源预留配置
    resource_reservation: Dict[str, float] = Field(
        default={
            "critical": 0.3,  # 预留30%资源
            "high": 0.2,  # 预留20%资源
            "normal": 0.0,  # 不预留
            "low": 0.0,  # 不预留
        },
        description="资源预留比例",
    )

    # 抢占配置
    preemption_enabled: bool = Field(default=True, description="启用抢占")
    preemption_rules: Dict[str, List[str]] = Field(
        default={
            "critical": ["high", "normal", "low"],
            "high": ["normal", "low"],
            "normal": ["low"],
            "low": [],
        },
        description="抢占规则",
    )


class CostBasedStrategyConfig(BaseModel):
    """基于成本的路由策略配置"""

    strategy_name: str = Field(default="cost_based", description="策略名称")

    # 成本模型
    storage_costs: Dict[str, float] = Field(
        default={
            "hot": 0.50,  # $0.50/GB/day
            "warm": 0.20,  # $0.20/GB/day
            "cool": 0.10,  # $0.10/GB/day
            "cold": 0.05,  # $0.05/GB/day
        },
        description="存储成本(USD/GB/day)",
    )

    compute_costs: Dict[str, float] = Field(
        default={
            "hot": 0.001,  # $0.001/1K operations
            "warm": 0.002,  # $0.002/1K operations
            "cool": 0.005,  # $0.005/1K operations
            "cold": 0.010,  # $0.010/1K operations
        },
        description="计算成本(USD/1K operations)",
    )

    transfer_costs: Dict[str, float] = Field(
        default={
            "hot_to_warm": 0.001,
            "warm_to_cool": 0.002,
            "cool_to_cold": 0.005,
            "cold_to_cool": 0.010,
        },
        description="传输成本(USD/GB)",
    )

    # 成本约束
    max_daily_cost: Optional[float] = Field(default=None, description="最大日成本")
    cost_optimization_target: float = Field(
        default=0.8, description="成本优化目标(0-1)"
    )
    cost_vs_performance_weight: float = Field(
        default=0.5, description="成本vs性能权重(0-1)"
    )

    # 预算管理
    budget_tracking_enabled: bool = Field(default=True, description="启用预算跟踪")
    budget_alert_thresholds: List[float] = Field(
        default=[0.8, 0.9, 0.95], description="预算告警阈值"
    )


class HybridStrategyConfig(BaseModel):
    """混合路由策略配置"""

    strategy_name: str = Field(default="hybrid", description="策略名称")

    # 子策略配置
    enabled_strategies: List[str] = Field(
        default=["time_based", "size_based", "access_based", "priority_based"],
        description="启用的子策略",
    )

    # 权重配置
    strategy_weights: Dict[str, float] = Field(
        default={
            "time_based": 0.3,
            "size_based": 0.2,
            "access_based": 0.3,
            "priority_based": 0.2,
        },
        description="策略权重",
    )

    # 权重计算方法
    weighting_method: WeightingMethod = Field(
        default=WeightingMethod.LINEAR, description="权重计算方法"
    )

    # 动态权重调整
    dynamic_weighting_enabled: bool = Field(default=True, description="启用动态权重")
    weight_adjustment_interval_hours: int = Field(
        default=24, description="权重调整间隔(小时)"
    )
    weight_learning_rate: float = Field(default=0.1, description="权重学习率")

    # 决策融合
    decision_fusion_method: str = Field(
        default="weighted_voting", description="决策融合方法"
    )
    consensus_threshold: float = Field(default=0.6, description="共识阈值")
    conflict_resolution_strategy: str = Field(
        default="highest_confidence", description="冲突解决策略"
    )

    # 性能监控
    performance_tracking_enabled: bool = Field(default=True, description="启用性能跟踪")
    performance_metrics: List[str] = Field(
        default=["accuracy", "latency", "cost", "availability"], description="性能指标"
    )


class MLStrategyConfig(BaseModel):
    """机器学习路由策略配置"""

    strategy_name: str = Field(default="ml_based", description="策略名称")

    # 模型配置
    model_type: str = Field(default="random_forest", description="模型类型")
    model_version: str = Field(default="1.0", description="模型版本")
    model_path: Optional[str] = Field(default=None, description="模型文件路径")

    # 特征工程
    feature_columns: List[str] = Field(
        default=[
            "data_size",
            "access_frequency",
            "time_of_day",
            "day_of_week",
            "data_age_hours",
            "user_priority",
            "historical_latency",
            "cost_budget",
        ],
        description="特征列",
    )

    # 训练配置
    training_enabled: bool = Field(default=True, description="启用训练")
    training_data_retention_days: int = Field(
        default=30, description="训练数据保留天数"
    )
    model_retrain_interval_hours: int = Field(
        default=168, description="模型重训间隔(小时)"
    )
    min_training_samples: int = Field(default=10000, description="最小训练样本数")

    # 在线学习
    online_learning_enabled: bool = Field(default=True, description="启用在线学习")
    learning_rate: float = Field(default=0.01, description="学习率")
    batch_size: int = Field(default=100, description="批次大小")

    # 模型验证
    validation_split: float = Field(default=0.2, description="验证集比例")
    cross_validation_folds: int = Field(default=5, description="交叉验证折数")
    model_accuracy_threshold: float = Field(default=0.85, description="模型准确率阈值")

    # A/B测试
    ab_testing_enabled: bool = Field(default=True, description="启用A/B测试")
    ab_test_traffic_split: float = Field(default=0.1, description="A/B测试流量比例")
    ab_test_duration_hours: int = Field(
        default=168, description="A/B测试持续时间(小时)"
    )


__all__ = [
    "WeightingMethod",
    "TimeBasedStrategyConfig",
    "SizeBasedStrategyConfig",
    "AccessBasedStrategyConfig",
    "PriorityBasedStrategyConfig",
    "CostBasedStrategyConfig",
    "HybridStrategyConfig",
    "MLStrategyConfig",
]
