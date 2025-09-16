#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (兼职Claude-22统一接口专家)
Purpose: 存储层类型定义和枚举 - 四层存储标准
Dependencies: enum, typing, pydantic
Status: Production

Description:
    定义存储层的标准类型、枚举和常量，包括存储类型、访问模式、
    路由策略等核心概念的标准化定义。

Change History:
- v1.0 (2025-08-28): 初始版本，四层存储类型定义
"""

from dataclasses import dataclass
from datetime import timedelta
from enum import Enum, IntEnum, auto
from typing import Any, Dict, List, Optional, Union


class StorageType(Enum):
    """
    存储类型枚举 - 四层存储标准

    定义量化交易系统的四层存储架构类型，
    每层都有明确的性能特征和使用场景。
    """

    HOT = "hot"  # 热存储 - Redis缓存层
    WARM = "warm"  # 温存储 - ClickHouse分析层
    COOL = "cool"  # 冷存储 - MySQL事务层
    COLD = "cold"  # 冰存储 - MinIO对象层

    def __str__(self) -> str:
        return self.value.upper()

    @property
    def display_name(self) -> str:
        """显示名称"""
        display_names = {
            StorageType.HOT: "🔥 HOT存储(Redis)",
            StorageType.WARM: "📊 WARM存储(ClickHouse)",
            StorageType.COOL: "🗄️ COOL存储(MySQL)",
            StorageType.COLD: "❄️ COLD存储(MinIO)",
        }
        return display_names[self]

    @property
    def expected_latency(self) -> timedelta:
        """预期延迟"""
        latencies = {
            StorageType.HOT: timedelta(milliseconds=1),  # <1ms
            StorageType.WARM: timedelta(milliseconds=100),  # <100ms
            StorageType.COOL: timedelta(milliseconds=500),  # <500ms
            StorageType.COLD: timedelta(seconds=2),  # <2s
        }
        return latencies[self]

    @property
    def expected_throughput(self) -> str:
        """预期吞吐量"""
        throughput = {
            StorageType.HOT: "100K+ QPS",
            StorageType.WARM: "10K+ QPS",
            StorageType.COOL: "1K+ QPS",
            StorageType.COLD: "100+ QPS",
        }
        return throughput[self]


class DataAccessPattern(Enum):
    """
    数据访问模式枚举

    定义不同的数据访问模式，用于存储路由决策。
    """

    # 实时访问模式
    REAL_TIME = "real_time"  # 实时数据访问
    HIGH_FREQUENCY = "high_frequency"  # 高频访问
    LOW_LATENCY = "low_latency"  # 低延迟要求

    # 分析访问模式
    ANALYTICAL = "analytical"  # 分析查询
    AGGREGATION = "aggregation"  # 聚合计算
    TIME_SERIES = "time_series"  # 时序分析

    # 事务访问模式
    TRANSACTIONAL = "transactional"  # 事务操作
    CONSISTENT = "consistent"  # 一致性要求
    RELATIONAL = "relational"  # 关系查询

    # 归档访问模式
    ARCHIVAL = "archival"  # 归档存储
    BATCH_PROCESS = "batch_process"  # 批量处理
    COLD_STORAGE = "cold_storage"  # 冷数据存储

    @property
    def preferred_storage(self) -> StorageType:
        """推荐存储类型"""
        mapping = {
            # 实时访问 → HOT存储
            DataAccessPattern.REAL_TIME: StorageType.HOT,
            DataAccessPattern.HIGH_FREQUENCY: StorageType.HOT,
            DataAccessPattern.LOW_LATENCY: StorageType.HOT,
            # 分析访问 → WARM存储
            DataAccessPattern.ANALYTICAL: StorageType.WARM,
            DataAccessPattern.AGGREGATION: StorageType.WARM,
            DataAccessPattern.TIME_SERIES: StorageType.WARM,
            # 事务访问 → COOL存储
            DataAccessPattern.TRANSACTIONAL: StorageType.COOL,
            DataAccessPattern.CONSISTENT: StorageType.COOL,
            DataAccessPattern.RELATIONAL: StorageType.COOL,
            # 归档访问 → COLD存储
            DataAccessPattern.ARCHIVAL: StorageType.COLD,
            DataAccessPattern.BATCH_PROCESS: StorageType.COLD,
            DataAccessPattern.COLD_STORAGE: StorageType.COLD,
        }
        return mapping[self]


class StorageStrategy(Enum):
    """
    存储策略枚举

    定义存储选择和路由的策略类型。
    """

    # 性能优先策略
    PERFORMANCE_FIRST = "performance_first"  # 性能优先
    LOW_LATENCY = "low_latency"  # 低延迟优先
    HIGH_THROUGHPUT = "high_throughput"  # 高吞吐优先

    # 成本优化策略
    COST_OPTIMIZED = "cost_optimized"  # 成本优化
    STORAGE_EFFICIENT = "storage_efficient"  # 存储效率

    # 平衡策略
    BALANCED = "balanced"  # 性能成本平衡
    AUTO_TIERING = "auto_tiering"  # 自动分层

    # 特殊策略
    COMPLIANCE_FIRST = "compliance_first"  # 合规优先
    DISASTER_RECOVERY = "disaster_recovery"  # 灾备策略


class DataTemperature(IntEnum):
    """
    数据温度枚举 - 数据热度分级

    根据数据的访问频率和时效性对数据进行温度分级，
    用于自动数据分层和存储优化。
    """

    BLAZING_HOT = 100  # 炙热数据 - 实时交易数据
    HOT = 80  # 热数据 - 近期活跃数据
    WARM = 60  # 温数据 - 定期访问数据
    COOL = 40  # 冷数据 - 偶尔访问数据
    COLD = 20  # 冰数据 - 长期归档数据
    FROZEN = 0  # 冻结数据 - 极少访问数据

    @property
    def recommended_storage(self) -> StorageType:
        """推荐的存储类型"""
        if self >= DataTemperature.HOT:
            return StorageType.HOT
        elif self >= DataTemperature.WARM:
            return StorageType.WARM
        elif self >= DataTemperature.COOL:
            return StorageType.COOL
        else:
            return StorageType.COLD

    @property
    def retention_period(self) -> timedelta:
        """建议保留期限"""
        periods = {
            DataTemperature.BLAZING_HOT: timedelta(hours=1),
            DataTemperature.HOT: timedelta(days=7),
            DataTemperature.WARM: timedelta(days=30),
            DataTemperature.COOL: timedelta(days=365),
            DataTemperature.COLD: timedelta(days=365 * 3),
            DataTemperature.FROZEN: timedelta(days=365 * 10),
        }
        return periods[self]


@dataclass
class StorageLayer:
    """
    存储层配置信息

    详细描述存储层的配置、特性和限制。
    """

    storage_type: StorageType
    name: str
    description: str

    # 性能特征
    max_latency_ms: int
    expected_qps: int
    max_data_size: Optional[str] = None

    # 功能特性
    supports_transactions: bool = False
    supports_analytics: bool = False
    supports_streaming: bool = False
    supports_compression: bool = False

    # 数据特性
    data_retention_days: Optional[int] = None
    auto_compression: bool = False
    auto_archival: bool = False

    # 连接配置
    connection_pool_size: int = 10
    connection_timeout_ms: int = 5000
    query_timeout_ms: int = 30000

    def __post_init__(self):
        """初始化后处理"""
        # 根据存储类型设置默认值
        if self.storage_type == StorageType.HOT:
            self.supports_streaming = True
            self.data_retention_days = self.data_retention_days or 7

        elif self.storage_type == StorageType.WARM:
            self.supports_analytics = True
            self.supports_compression = True
            self.data_retention_days = self.data_retention_days or 90

        elif self.storage_type == StorageType.COOL:
            self.supports_transactions = True
            self.data_retention_days = self.data_retention_days or 365

        elif self.storage_type == StorageType.COLD:
            self.supports_compression = True
            self.auto_archival = True

    @property
    def is_high_performance(self) -> bool:
        """是否高性能存储"""
        return self.max_latency_ms < 100

    @property
    def is_analytical(self) -> bool:
        """是否分析型存储"""
        return self.supports_analytics

    @property
    def is_transactional(self) -> bool:
        """是否事务型存储"""
        return self.supports_transactions


class RoutingRule:
    """
    路由规则定义

    定义数据路由到不同存储层的规则和条件。
    """

    def __init__(
        self,
        name: str,
        conditions: Dict[str, Any],
        target_storage: StorageType,
        priority: int = 0,
    ):
        self.name = name
        self.conditions = conditions
        self.target_storage = target_storage
        self.priority = priority  # 优先级，数值越高优先级越高

    def matches(self, data_context: Dict[str, Any]) -> bool:
        """
        检查数据上下文是否匹配此路由规则

        Args:
            data_context: 数据上下文信息

        Returns:
            bool: 匹配返回True
        """
        for key, expected_value in self.conditions.items():
            if key not in data_context:
                return False

            actual_value = data_context[key]

            # 支持不同类型的匹配条件
            if isinstance(expected_value, list):
                if actual_value not in expected_value:
                    return False
            elif isinstance(expected_value, dict):
                # 支持范围条件 {"min": 1, "max": 100}
                if "min" in expected_value and actual_value < expected_value["min"]:
                    return False
                if "max" in expected_value and actual_value > expected_value["max"]:
                    return False
            else:
                if actual_value != expected_value:
                    return False

        return True

    def __repr__(self) -> str:
        return f"RoutingRule(name='{self.name}', target={self.target_storage}, priority={self.priority})"


# 预定义的存储层配置
STORAGE_LAYER_CONFIGS = {
    StorageType.HOT: StorageLayer(
        storage_type=StorageType.HOT,
        name="Redis缓存层",
        description="高性能实时缓存存储，支持毫秒级响应",
        max_latency_ms=1,
        expected_qps=100000,
        max_data_size="1GB",
        supports_streaming=True,
        connection_pool_size=50,
        data_retention_days=7,
    ),
    StorageType.WARM: StorageLayer(
        storage_type=StorageType.WARM,
        name="ClickHouse分析层",
        description="高性能分析数据库，支持复杂查询和聚合",
        max_latency_ms=100,
        expected_qps=10000,
        max_data_size="100TB",
        supports_analytics=True,
        supports_compression=True,
        connection_pool_size=20,
        data_retention_days=90,
    ),
    StorageType.COOL: StorageLayer(
        storage_type=StorageType.COOL,
        name="MySQL事务层",
        description="ACID事务支持的关系型数据库",
        max_latency_ms=500,
        expected_qps=1000,
        max_data_size="10TB",
        supports_transactions=True,
        connection_pool_size=15,
        data_retention_days=365,
    ),
    StorageType.COLD: StorageLayer(
        storage_type=StorageType.COLD,
        name="MinIO对象层",
        description="大容量对象存储，支持数据归档和备份",
        max_latency_ms=2000,
        expected_qps=100,
        supports_compression=True,
        auto_archival=True,
        connection_pool_size=5,
    ),
}

# 预定义的路由规则
DEFAULT_ROUTING_RULES = [
    # 实时数据路由到HOT层
    RoutingRule(
        name="实时市场数据",
        conditions={"data_type": "realtime", "access_pattern": "high_frequency"},
        target_storage=StorageType.HOT,
        priority=100,
    ),
    # 分析数据路由到WARM层
    RoutingRule(
        name="历史分析数据",
        conditions={"data_type": "historical", "access_pattern": "analytical"},
        target_storage=StorageType.WARM,
        priority=80,
    ),
    # 交易数据路由到COOL层
    RoutingRule(
        name="交易记录数据",
        conditions={"data_type": "transaction", "requires_acid": True},
        target_storage=StorageType.COOL,
        priority=90,
    ),
    # 备份数据路由到COLD层
    RoutingRule(
        name="备份归档数据",
        conditions={"data_type": "backup", "access_frequency": "rare"},
        target_storage=StorageType.COLD,
        priority=60,
    ),
]


def get_storage_layer(storage_type: StorageType) -> StorageLayer:
    """
    获取存储层配置

    Args:
        storage_type: 存储类型

    Returns:
        StorageLayer: 存储层配置
    """
    return STORAGE_LAYER_CONFIGS[storage_type]


def recommend_storage_by_pattern(access_pattern: DataAccessPattern) -> StorageType:
    """
    根据访问模式推荐存储类型

    Args:
        access_pattern: 访问模式

    Returns:
        StorageType: 推荐的存储类型
    """
    return access_pattern.preferred_storage


def calculate_data_temperature(
    access_frequency: int,
    last_access_hours: float,
    data_size_mb: float,
    is_critical: bool = False,
) -> DataTemperature:
    """
    计算数据温度

    Args:
        access_frequency: 访问频率(次/小时)
        last_access_hours: 最后访问时间(小时前)
        data_size_mb: 数据大小(MB)
        is_critical: 是否关键数据

    Returns:
        DataTemperature: 数据温度等级
    """
    score = 0

    # 访问频率评分
    if access_frequency > 100:
        score += 40
    elif access_frequency > 10:
        score += 30
    elif access_frequency > 1:
        score += 20
    else:
        score += 10

    # 时效性评分
    if last_access_hours < 1:
        score += 30
    elif last_access_hours < 24:
        score += 20
    elif last_access_hours < 168:  # 7天
        score += 10
    else:
        score += 0

    # 关键数据加分
    if is_critical:
        score += 20

    # 大文件降温
    if data_size_mb > 1000:  # 1GB
        score -= 10

    # 根据评分确定温度
    if score >= 80:
        return DataTemperature.BLAZING_HOT
    elif score >= 60:
        return DataTemperature.HOT
    elif score >= 40:
        return DataTemperature.WARM
    elif score >= 20:
        return DataTemperature.COOL
    elif score >= 10:
        return DataTemperature.COLD
    else:
        return DataTemperature.FROZEN
