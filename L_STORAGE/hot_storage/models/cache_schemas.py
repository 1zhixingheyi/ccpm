#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-H
Purpose: Redis缓存策略和架构数据结构定义
Dependencies: pydantic v2, enum
Status: Active

Description:
    Redis缓存策略、TTL策略、淘汰策略等架构数据结构定义，
    为高性能缓存管理提供完整的策略配置模型。
"""

import asyncio
import time
from datetime import datetime, timedelta
from enum import Enum, IntEnum
from typing import Any, Callable, Dict, List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CacheLevel(IntEnum):
    """缓存层级定义"""

    L1_MEMORY = 1  # 内存缓存 (<1ms)
    L2_REDIS = 2  # Redis缓存 (<10ms)
    L3_LOCAL = 3  # 本地缓存 (<50ms)
    L4_DISTRIBUTED = 4  # 分布式缓存 (<100ms)


class SerializationFormat(str, Enum):
    """序列化格式枚举"""

    PICKLE = "pickle"  # Python原生，高效
    JSON = "json"  # 通用格式，可读性好
    MSGPACK = "msgpack"  # 紧凑二进制，高性能
    PROTOBUF = "protobuf"  # 强类型，向后兼容
    AVRO = "avro"  # Schema演化，大数据
    CBOR = "cbor"  # 紧凑JSON，二进制


class CompressionAlgorithm(str, Enum):
    """压缩算法枚举"""

    NONE = "none"  # 无压缩
    GZIP = "gzip"  # 通用压缩，平衡性好
    LZ4 = "lz4"  # 高速压缩，低CPU
    ZSTD = "zstd"  # 高压缩比，现代算法
    SNAPPY = "snappy"  # 谷歌开发，高性能


class EvictionPolicy(str, Enum):
    """缓存淘汰策略"""

    LRU = "lru"  # 最近最少使用
    LFU = "lfu"  # 最少使用频率
    FIFO = "fifo"  # 先进先出
    RANDOM = "random"  # 随机淘汰


class HealthStatus(str, Enum):
    """健康状态枚举"""

    HEALTHY = "healthy"  # 健康
    DEGRADED = "degraded"  # 降级
    UNHEALTHY = "unhealthy"  # 不健康
    CRITICAL = "critical"  # 严重
    UNKNOWN = "unknown"  # 未知
    LFU = "lfu"  # 最不经常使用
    FIFO = "fifo"  # 先进先出
    TTL_ONLY = "ttl_only"  # 仅按TTL淘汰
    CUSTOM = "custom"  # 自定义策略


class CacheAccessPattern(str, Enum):
    """缓存访问模式"""

    READ_HEAVY = "read_heavy"  # 读多写少
    WRITE_HEAVY = "write_heavy"  # 写多读少
    BALANCED = "balanced"  # 读写均衡
    BURST = "burst"  # 突发访问
    STREAMING = "streaming"  # 流式访问


class TTLPolicy(BaseModel):
    """
    TTL(生存时间)策略模型
    """

    model_config = ConfigDict(validate_assignment=True, use_enum_values=True)

    name: str = Field(description="策略名称", min_length=1, max_length=50)
    default_ttl: int = Field(
        description="默认TTL(秒)", ge=1, le=86400, default=3600  # 最大24小时  # 1小时
    )
    max_ttl: int = Field(
        description="最大TTL(秒)", ge=60, le=604800, default=86400  # 最大7天  # 24小时
    )
    min_ttl: int = Field(description="最小TTL(秒)", ge=1, le=3600, default=60)  # 1分钟
    access_pattern: CacheAccessPattern = Field(
        description="访问模式", default=CacheAccessPattern.BALANCED
    )
    dynamic_adjustment: bool = Field(description="是否启用动态调整", default=True)
    extend_on_hit: bool = Field(description="命中时是否延长TTL", default=False)
    hit_ratio_threshold: float = Field(
        description="命中率阈值", ge=0.0, le=1.0, default=0.8
    )

    @field_validator("max_ttl")
    @classmethod
    def validate_ttl_hierarchy(cls, v: int, values: Dict[str, Any]) -> int:
        """验证TTL层次关系"""
        if "default_ttl" in values and v < values["default_ttl"]:
            raise ValueError("max_ttl必须大于等于default_ttl")
        return v

    def calculate_dynamic_ttl(self, hit_count: int, last_access: datetime) -> int:
        """根据访问模式动态计算TTL"""
        if not self.dynamic_adjustment:
            return self.default_ttl

        # 基于命中次数和访问时间的动态TTL算法
        time_since_access = (datetime.now() - last_access).total_seconds()

        if self.access_pattern == CacheAccessPattern.READ_HEAVY:
            # 读密集型：高命中率延长TTL
            if hit_count > 10:
                return min(self.max_ttl, self.default_ttl * 2)
        elif self.access_pattern == CacheAccessPattern.BURST:
            # 突发型：最近访问延长TTL
            if time_since_access < 300:  # 5分钟内访问
                return min(self.max_ttl, self.default_ttl * 1.5)

        return self.default_ttl


class EvictionPolicy(BaseModel):
    """
    缓存淘汰策略模型
    """

    model_config = ConfigDict(validate_assignment=True, use_enum_values=True)

    policy_name: EvictionPolicy = Field(
        description="淘汰策略类型", default=EvictionPolicy.LRU
    )
    max_memory_ratio: float = Field(
        description="最大内存使用比率", ge=0.1, le=0.95, default=0.8
    )
    eviction_batch_size: int = Field(
        description="批量淘汰数量", ge=1, le=10000, default=100
    )
    scan_count: int = Field(description="扫描采样数量", ge=1, le=1000, default=20)
    protection_time: int = Field(
        description="新写入数据保护时间(秒)", ge=0, le=3600, default=300  # 5分钟保护期
    )

    def should_evict(self, memory_usage_ratio: float) -> bool:
        """判断是否应该开始淘汰"""
        return memory_usage_ratio > self.max_memory_ratio


class CompressionPolicy(BaseModel):
    """
    压缩策略模型
    """

    model_config = ConfigDict(validate_assignment=True, use_enum_values=True)

    algorithm: CompressionAlgorithm = Field(
        description="压缩算法", default=CompressionAlgorithm.LZ4
    )
    min_size_threshold: int = Field(
        description="最小压缩阈值(字节)", ge=100, le=1048576, default=1024  # 1MB  # 1KB
    )
    compression_level: int = Field(description="压缩级别", ge=1, le=9, default=3)
    enabled: bool = Field(description="是否启用压缩", default=True)

    def should_compress(self, data_size: int) -> bool:
        """判断是否应该压缩"""
        return self.enabled and data_size >= self.min_size_threshold


class SerializationPolicy(BaseModel):
    """
    序列化策略模型
    """

    model_config = ConfigDict(validate_assignment=True, use_enum_values=True)

    default_format: SerializationFormat = Field(
        description="默认序列化格式", default=SerializationFormat.MSGPACK
    )
    type_specific_formats: Dict[str, SerializationFormat] = Field(
        description="特定类型序列化格式", default_factory=dict
    )
    enable_compression: bool = Field(description="是否启用压缩", default=True)
    preserve_type_info: bool = Field(description="是否保留类型信息", default=True)

    def get_format_for_type(self, data_type: str) -> SerializationFormat:
        """获取特定类型的序列化格式"""
        return self.type_specific_formats.get(data_type, self.default_format)


class CacheStrategy(BaseModel):
    """
    综合缓存策略模型
    整合TTL、淘汰、压缩、序列化等策略
    """

    model_config = ConfigDict(validate_assignment=True, arbitrary_types_allowed=True)

    name: str = Field(description="策略名称", min_length=1, max_length=100)
    ttl_policy: TTLPolicy = Field(description="TTL策略")
    eviction_policy: EvictionPolicy = Field(description="淘汰策略")
    compression_policy: CompressionPolicy = Field(description="压缩策略")
    serialization_policy: SerializationPolicy = Field(description="序列化策略")

    # 性能配置
    max_key_count: int = Field(
        description="最大键数量", ge=1000, le=10000000, default=1000000
    )
    max_memory_mb: int = Field(
        description="最大内存限制(MB)", ge=100, le=32000, default=2048  # 2GB
    )
    pipeline_batch_size: int = Field(
        description="管道批处理大小", ge=1, le=1000, default=100
    )

    # 监控配置
    enable_metrics: bool = Field(description="是否启用指标收集", default=True)
    metrics_interval: int = Field(
        description="指标收集间隔(秒)", ge=1, le=3600, default=60
    )

    created_at: datetime = Field(description="创建时间", default_factory=datetime.now)
    last_modified: datetime = Field(
        description="最后修改时间", default_factory=datetime.now
    )

    def update_modification_time(self) -> None:
        """更新修改时间"""
        self.last_modified = datetime.now()

    def validate_strategy_consistency(self) -> List[str]:
        """验证策略一致性，返回警告列表"""
        warnings = []

        # 检查TTL与压缩策略一致性
        if (
            self.ttl_policy.default_ttl < 300
            and self.compression_policy.algorithm != CompressionAlgorithm.NONE
        ):
            warnings.append("短TTL数据启用压缩可能影响性能")

        # 检查内存与键数量一致性
        avg_size_per_key = self.max_memory_mb * 1024 * 1024 / self.max_key_count
        if avg_size_per_key < 100:  # 平均每键小于100字节
            warnings.append("内存配置相对键数量可能过小")

        return warnings


class CacheMetrics(BaseModel):
    """
    缓存性能指标模型
    """

    model_config = ConfigDict(validate_assignment=True)

    # 基础指标
    total_keys: int = Field(description="总键数", ge=0, default=0)
    total_hits: int = Field(description="总命中数", ge=0, default=0)
    total_misses: int = Field(description="总未命中数", ge=0, default=0)
    total_operations: int = Field(description="总操作数", ge=0, default=0)

    # 性能指标
    avg_response_time_ms: float = Field(
        description="平均响应时间(毫秒)", ge=0, default=0
    )
    qps: float = Field(description="每秒查询数", ge=0, default=0)
    memory_usage_bytes: int = Field(description="内存使用量(字节)", ge=0, default=0)
    network_input_bytes: int = Field(description="网络输入字节数", ge=0, default=0)
    network_output_bytes: int = Field(description="网络输出字节数", ge=0, default=0)

    # 高级指标
    compression_ratio: float = Field(description="压缩率", ge=0, le=1.0, default=0)
    eviction_count: int = Field(description="淘汰次数", ge=0, default=0)
    expired_keys: int = Field(description="过期键数", ge=0, default=0)

    # 时间信息
    collection_time: datetime = Field(
        description="指标收集时间", default_factory=datetime.now
    )
    window_size_seconds: int = Field(
        description="统计窗口大小(秒)", ge=1, le=3600, default=60
    )

    def calculate_hit_ratio(self) -> float:
        """计算缓存命中率"""
        total_requests = self.total_hits + self.total_misses
        if total_requests == 0:
            return 0.0
        return self.total_hits / total_requests

    def calculate_miss_ratio(self) -> float:
        """计算缓存未命中率"""
        return 1.0 - self.calculate_hit_ratio()

    def calculate_memory_efficiency(self) -> float:
        """计算内存效率 (键密度)"""
        if self.memory_usage_bytes == 0:
            return 0.0
        return self.total_keys / (self.memory_usage_bytes / 1024 / 1024)  # 键/MB

    def is_performance_healthy(self) -> bool:
        """判断性能是否健康"""
        return (
            self.calculate_hit_ratio() > 0.8  # 命中率>80%
            and self.avg_response_time_ms < 1.0  # 平均响应<1ms
            and self.qps > 1000  # QPS>1000
        )

    def get_performance_summary(self) -> Dict[str, Union[float, str]]:
        """获取性能摘要"""
        return {
            "hit_ratio": round(self.calculate_hit_ratio(), 4),
            "avg_response_ms": round(self.avg_response_time_ms, 2),
            "qps": round(self.qps, 2),
            "memory_efficiency_keys_per_mb": round(
                self.calculate_memory_efficiency(), 2
            ),
            "performance_status": (
                "健康" if self.is_performance_healthy() else "需要优化"
            ),
        }


class CacheTier(BaseModel):
    """
    缓存层级配置模型
    用于多级缓存架构设计
    """

    model_config = ConfigDict(validate_assignment=True, use_enum_values=True)

    level: CacheLevel = Field(description="缓存层级")
    name: str = Field(description="层级名称", min_length=1, max_length=50)
    max_size_mb: int = Field(description="最大大小(MB)", ge=1, le=65536)  # 64GB
    ttl_policy: TTLPolicy = Field(description="TTL策略")
    eviction_policy: EvictionPolicy = Field(description="淘汰策略")
    promotion_threshold: int = Field(
        description="提升阈值(命中次数)", ge=1, le=1000, default=5
    )
    demotion_threshold: int = Field(
        description="降级阈值(未命中次数)", ge=1, le=100, default=10
    )

    def should_promote_to_upper_tier(self, hit_count: int) -> bool:
        """判断是否应该提升到上层缓存"""
        return hit_count >= self.promotion_threshold

    def should_demote_to_lower_tier(self, miss_count: int) -> bool:
        """判断是否应该降级到下层缓存"""
        return miss_count >= self.demotion_threshold


class RealtimeDataSchema(BaseModel):
    """
    实时数据缓存模式
    专门用于股票行情等实时数据的缓存
    """

    model_config = ConfigDict(validate_assignment=True, str_strip_whitespace=True)

    symbol: str = Field(description="股票代码", pattern=r"^[0-9]{6}\.(SZ|SH)$")
    data_type: str = Field(
        description="数据类型", pattern=r"^(tick|kline|order|trade|quote)$"
    )
    frequency: str = Field(
        description="数据频率", default="1m", pattern=r"^(tick|1m|5m|15m|30m|1h|4h|1d)$"
    )
    timestamp: datetime = Field(description="数据时间戳", default_factory=datetime.now)
    sequence_id: Optional[int] = Field(description="序列号", default=None, ge=0)
    source: str = Field(description="数据源", default="qmt", max_length=20)
    priority: int = Field(description="数据优先级", ge=1, le=10, default=5)

    def generate_cache_key(self) -> str:
        """生成缓存键"""
        return f"realtime:{self.symbol}:{self.data_type}:{self.frequency}"

    def get_ttl_by_frequency(self) -> int:
        """根据频率获取适当的TTL"""
        frequency_ttl_map = {
            "tick": 10,  # tick数据10秒
            "1m": 300,  # 1分钟数据5分钟
            "5m": 1800,  # 5分钟数据30分钟
            "15m": 3600,  # 15分钟数据1小时
            "30m": 7200,  # 30分钟数据2小时
            "1h": 14400,  # 1小时数据4小时
            "4h": 57600,  # 4小时数据16小时
            "1d": 86400,  # 日线数据24小时
        }
        return frequency_ttl_map.get(self.frequency, 3600)
