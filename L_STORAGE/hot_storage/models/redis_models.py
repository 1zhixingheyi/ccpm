#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-H
Purpose: Redis数据模型定义
Dependencies: pydantic v2, redis-py
Status: Active

Description:
    Redis核心数据模型，包括键值模型、集群节点模型、连接模型等，
    严格遵循Pydantic v2标准，提供100%类型注解和数据验证。
"""

import time
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, Generic, List, Optional, TypeVar, Union

import redis
from pydantic import BaseModel, ConfigDict, Field, field_validator
from redis.sentinel import Sentinel

T = TypeVar("T")


class RedisDataType(str, Enum):
    """Redis数据类型枚举"""

    STRING = "string"
    HASH = "hash"
    LIST = "list"
    SET = "set"
    ZSET = "zset"
    STREAM = "stream"
    JSON = "json"
    BITMAP = "bitmap"


class RedisNodeRole(str, Enum):
    """Redis节点角色"""

    MASTER = "master"
    SLAVE = "slave"
    SENTINEL = "sentinel"
    CLUSTER = "cluster"


class EvictionStrategy(str, Enum):
    """Redis缓存淘汰策略"""

    ALLKEYS_LRU = "allkeys-lru"
    VOLATILE_LRU = "volatile-lru"
    ALLKEYS_LFU = "allkeys-lfu"
    VOLATILE_LFU = "volatile-lfu"
    ALLKEYS_RANDOM = "allkeys-random"
    VOLATILE_RANDOM = "volatile-random"
    VOLATILE_TTL = "volatile-ttl"
    NO_EVICTION = "noeviction"


class RedisKey(BaseModel):
    """
    Redis键模型
    用于标准化Redis键的管理和验证
    """

    model_config = ConfigDict(
        str_strip_whitespace=True, validate_assignment=True, use_enum_values=True
    )

    key: str = Field(
        description="Redis键名",
        min_length=1,
        max_length=512,
        pattern=r"^[a-zA-Z0-9_:.-]+$",
    )
    namespace: str = Field(description="命名空间", default="lianghua", max_length=50)
    data_type: RedisDataType = Field(
        description="数据类型", default=RedisDataType.STRING
    )
    ttl: Optional[int] = Field(
        description="生存时间(秒)", default=None, ge=1, le=86400  # 最大24小时
    )
    tags: List[str] = Field(description="标签列表", default_factory=list, max_items=10)
    created_at: datetime = Field(description="创建时间", default_factory=datetime.now)

    @field_validator("key")
    @classmethod
    def validate_key_format(cls, v: str) -> str:
        """验证Redis键格式"""
        if v.startswith(":") or v.endswith(":"):
            raise ValueError("Redis键不能以冒号开始或结束")
        if "::" in v:
            raise ValueError("Redis键不能包含连续冒号")
        return v

    def build_full_key(self) -> str:
        """构建完整的Redis键名"""
        return f"{self.namespace}:{self.key}"

    def get_expiration_time(self) -> Optional[datetime]:
        """获取过期时间"""
        if self.ttl:
            return self.created_at + timedelta(seconds=self.ttl)
        return None


class CacheItem(BaseModel, Generic[T]):
    """
    缓存项模型
    泛型设计，支持任意类型的缓存数据
    """

    model_config = ConfigDict(arbitrary_types_allowed=True, validate_assignment=True)

    key: RedisKey = Field(description="Redis键对象")
    value: T = Field(description="缓存值")
    size_bytes: Optional[int] = Field(description="数据大小(字节)", default=None, ge=0)
    hit_count: int = Field(description="命中次数", default=0, ge=0)
    last_accessed: datetime = Field(
        description="最后访问时间", default_factory=datetime.now
    )
    compression_enabled: bool = Field(description="是否启用压缩", default=False)
    serialization_method: str = Field(
        description="序列化方法",
        default="pickle",
        pattern=r"^(pickle|json|msgpack|protobuf)$",
    )

    def increment_hit_count(self) -> None:
        """增加命中次数"""
        self.hit_count += 1
        self.last_accessed = datetime.now()

    def is_expired(self) -> bool:
        """检查是否过期"""
        expiration = self.key.get_expiration_time()
        if expiration is None:
            return False
        return datetime.now() > expiration

    def calculate_priority_score(self) -> float:
        """计算缓存优先级评分 (用于LRU/LFU策略)"""
        # 基于命中次数和最后访问时间计算优先级
        time_factor = (datetime.now() - self.last_accessed).total_seconds()
        return self.hit_count / max(time_factor, 1.0)


class RedisClusterNode(BaseModel):
    """
    Redis集群节点模型
    """

    model_config = ConfigDict(str_strip_whitespace=True, validate_assignment=True)

    node_id: str = Field(
        description="节点ID", min_length=40, max_length=40, pattern=r"^[a-f0-9]{40}$"
    )
    host: str = Field(description="主机地址", min_length=7, max_length=255)
    port: int = Field(description="端口号", ge=1024, le=65535)
    role: RedisNodeRole = Field(description="节点角色", default=RedisNodeRole.MASTER)
    slots: List[int] = Field(
        description="负责的哈希槽", default_factory=list, max_items=16384
    )
    flags: List[str] = Field(description="节点标志", default_factory=list)
    master_id: Optional[str] = Field(description="主节点ID(从节点使用)", default=None)
    ping_sent: Optional[datetime] = Field(description="最后ping时间", default=None)
    ping_recv: Optional[datetime] = Field(description="最后pong时间", default=None)
    config_epoch: int = Field(description="配置纪元", default=0, ge=0)
    link_state: str = Field(
        description="连接状态",
        default="connected",
        pattern=r"^(connected|disconnected)$",
    )

    def get_endpoint(self) -> str:
        """获取节点连接端点"""
        return f"{self.host}:{self.port}"

    def is_available(self) -> bool:
        """检查节点是否可用"""
        return self.link_state == "connected" and "fail" not in self.flags


class RedisConnection(BaseModel):
    """
    Redis连接信息模型
    """

    model_config = ConfigDict(arbitrary_types_allowed=True, validate_assignment=True)

    connection_id: str = Field(description="连接唯一标识", min_length=1)
    host: str = Field(description="Redis主机")
    port: int = Field(description="Redis端口", ge=1, le=65535)
    db: int = Field(description="数据库编号", ge=0, le=15, default=0)
    password: Optional[str] = Field(
        description="密码", default=None, repr=False  # 不在repr中显示密码
    )
    username: Optional[str] = Field(description="用户名", default=None)
    connection_pool_size: int = Field(
        description="连接池大小", default=10, ge=1, le=100
    )
    socket_timeout: float = Field(
        description="Socket超时时间(秒)", default=5.0, gt=0, le=30
    )
    socket_connect_timeout: float = Field(
        description="连接超时时间(秒)", default=5.0, gt=0, le=30
    )
    retry_on_timeout: bool = Field(description="超时重试", default=True)
    health_check_interval: int = Field(
        description="健康检查间隔(秒)", default=30, ge=10, le=300
    )
    max_connections: int = Field(description="最大连接数", default=50, ge=1, le=1000)

    def build_connection_url(self) -> str:
        """构建Redis连接URL"""
        auth_part = ""
        if self.username and self.password:
            auth_part = f"{self.username}:{self.password}@"
        elif self.password:
            auth_part = f":{self.password}@"

        return f"redis://{auth_part}{self.host}:{self.port}/{self.db}"


class RedisStats(BaseModel):
    """
    Redis统计信息模型
    """

    model_config = ConfigDict(validate_assignment=True)

    # 基础统计
    redis_version: str = Field(description="Redis版本")
    uptime_in_seconds: int = Field(description="运行时间(秒)", ge=0)
    connected_clients: int = Field(description="连接的客户端数", ge=0)
    used_memory: int = Field(description="已使用内存(字节)", ge=0)
    used_memory_human: str = Field(description="已使用内存(可读格式)")
    max_memory: int = Field(description="最大内存限制(字节)", ge=0)

    # 性能统计
    total_commands_processed: int = Field(description="总命令数", ge=0)
    instantaneous_ops_per_sec: int = Field(description="当前每秒操作数", ge=0)
    instantaneous_input_kbps: float = Field(description="当前输入速率(KB/s)", ge=0)
    instantaneous_output_kbps: float = Field(description="当前输出速率(KB/s)", ge=0)

    # 键空间统计
    total_keys: int = Field(description="总键数", ge=0)
    expires_keys: int = Field(description="设置过期的键数", ge=0)
    avg_ttl: Optional[int] = Field(description="平均TTL(秒)", default=None)

    # 网络统计
    total_connections_received: int = Field(description="总连接数", ge=0)
    rejected_connections: int = Field(description="被拒绝的连接数", ge=0)

    # 持久化统计
    rdb_last_save_time: Optional[datetime] = Field(
        description="最后RDB保存时间", default=None
    )
    rdb_changes_since_last_save: int = Field(
        description="自上次保存的变更数", ge=0, default=0
    )
    aof_enabled: bool = Field(description="AOF是否启用", default=False)

    # 集群统计(如果适用)
    cluster_enabled: bool = Field(description="集群模式是否启用", default=False)
    cluster_slots_assigned: Optional[int] = Field(
        description="已分配的集群槽数", default=None
    )
    cluster_slots_ok: Optional[int] = Field(description="正常的集群槽数", default=None)

    collection_time: datetime = Field(
        description="统计收集时间", default_factory=datetime.now
    )

    def calculate_memory_usage_ratio(self) -> float:
        """计算内存使用率"""
        if self.max_memory == 0:
            return 0.0
        return self.used_memory / self.max_memory

    def calculate_hit_ratio(self) -> Optional[float]:
        """计算缓存命中率 (需要扩展统计信息)"""
        # 注: Redis info命令提供keyspace_hits和keyspace_misses
        # 这里预留接口，实际实现需要从Redis INFO命令获取
        return None

    def is_memory_critical(self, threshold: float = 0.85) -> bool:
        """检查内存使用是否达到临界值"""
        return self.calculate_memory_usage_ratio() > threshold

    def get_performance_summary(self) -> Dict[str, Union[int, float, str]]:
        """获取性能摘要信息"""
        return {
            "qps": self.instantaneous_ops_per_sec,
            "memory_usage_ratio": self.calculate_memory_usage_ratio(),
            "connected_clients": self.connected_clients,
            "total_keys": self.total_keys,
            "uptime_hours": self.uptime_in_seconds // 3600,
            "network_input_kbps": self.instantaneous_input_kbps,
            "network_output_kbps": self.instantaneous_output_kbps,
        }
