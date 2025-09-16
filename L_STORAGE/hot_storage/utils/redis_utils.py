#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-01
Purpose: Redis实用工具函数集合
Dependencies: redis-py, packaging
Status: Active

Description:
    Redis相关的实用工具函数，包括键构建、健康检查、配置解析等功能，
    为Redis服务提供强大的工具支持。
"""

import hashlib
import logging
import re
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union

from packaging import version

logger = logging.getLogger(__name__)


class RedisKeyBuilder:
    """Redis键构建器"""

    @staticmethod
    def build_market_data_key(
        symbol: str,
        data_type: str,
        frequency: str = "1m",
        timestamp: Optional[datetime] = None,
    ) -> str:
        """
        构建市场数据键

        Args:
            symbol: 股票代码
            data_type: 数据类型(tick/kline/quote等)
            frequency: 数据频率
            timestamp: 时间戳

        Returns:
            str: 构建的Redis键
        """
        if timestamp:
            time_str = timestamp.strftime("%Y%m%d_%H%M%S")
            return f"market:{symbol}:{data_type}:{frequency}:{time_str}"
        else:
            return f"market:{symbol}:{data_type}:{frequency}:latest"

    @staticmethod
    def build_strategy_key(
        strategy_id: str, symbol: str, signal_type: str = "signal"
    ) -> str:
        """
        构建策略键

        Args:
            strategy_id: 策略ID
            symbol: 股票代码
            signal_type: 信号类型

        Returns:
            str: 构建的Redis键
        """
        return f"strategy:{strategy_id}:{symbol}:{signal_type}"

    @staticmethod
    def build_cache_key(
        namespace: str, identifier: str, sub_key: Optional[str] = None
    ) -> str:
        """
        构建通用缓存键

        Args:
            namespace: 命名空间
            identifier: 主标识符
            sub_key: 子键(可选)

        Returns:
            str: 构建的Redis键
        """
        if sub_key:
            return f"{namespace}:{identifier}:{sub_key}"
        return f"{namespace}:{identifier}"

    @staticmethod
    def build_session_key(user_id: str, session_id: str) -> str:
        """构建会话键"""
        return f"session:{user_id}:{session_id}"

    @staticmethod
    def build_lock_key(resource: str, operation: str = "lock") -> str:
        """构建分布式锁键"""
        return f"lock:{resource}:{operation}"

    @staticmethod
    def validate_key_format(key: str) -> bool:
        """
        验证Redis键格式

        Args:
            key: 待验证的键

        Returns:
            bool: 格式正确返回True
        """
        # Redis键命名规范检查
        if not key or len(key) > 512:
            return False

        # 不能包含空格和特殊字符
        if re.search(r"[\s\x00-\x1f\x7f-\x9f]", key):
            return False

        # 不能以冒号开始或结束
        if key.startswith(":") or key.endswith(":"):
            return False

        # 不能包含连续冒号
        if "::" in key:
            return False

        return True


def redis_key_builder(
    namespace: str, *parts: str, separator: str = ":", hash_long_keys: bool = True
) -> str:
    """
    Redis键构建器函数

    Args:
        namespace: 命名空间
        *parts: 键组成部分
        separator: 分隔符
        hash_long_keys: 是否对长键进行哈希

    Returns:
        str: 构建的Redis键
    """
    # 过滤空字符串
    clean_parts = [str(part).strip() for part in parts if str(part).strip()]

    if not clean_parts:
        raise ValueError("键组成部分不能全部为空")

    # 构建完整键
    full_key = separator.join([namespace] + clean_parts)

    # 验证键格式
    if not RedisKeyBuilder.validate_key_format(full_key):
        raise ValueError(f"Redis键格式不合法: {full_key}")

    # 对过长的键进行哈希处理
    if hash_long_keys and len(full_key) > 250:
        key_hash = hashlib.md5(full_key.encode("utf-8")).hexdigest()
        return f"{namespace}:hash:{key_hash}"

    return full_key


async def redis_health_check(
    redis_client,
    timeout: float = 5.0,
    check_memory: bool = True,
    check_connections: bool = True,
) -> Dict[str, Any]:
    """
    Redis健康检查函数

    Args:
        redis_client: Redis客户端
        timeout: 超时时间(秒)
        check_memory: 是否检查内存使用
        check_connections: 是否检查连接数

    Returns:
        Dict[str, Any]: 健康检查结果
    """
    start_time = time.time()
    result = {
        "healthy": True,
        "response_time_ms": 0.0,
        "checks": {},
        "warnings": [],
        "errors": [],
        "timestamp": datetime.now().isoformat(),
    }

    try:
        # 基本连通性检查
        ping_start = time.time()
        ping_result = await redis_client.ping()
        ping_time = (time.time() - ping_start) * 1000

        result["checks"]["ping"] = {
            "success": bool(ping_result),
            "response_time_ms": ping_time,
        }

        if ping_time > 100:  # 响应时间超过100ms
            result["warnings"].append(f"Redis响应时间过长: {ping_time:.2f}ms")

        if ping_result:
            # 获取Redis信息
            info = await redis_client.info()

            # 内存检查
            if check_memory:
                used_memory = int(info.get("used_memory", 0))
                max_memory = int(info.get("maxmemory", 0))

                if max_memory > 0:
                    memory_ratio = used_memory / max_memory
                    result["checks"]["memory"] = {
                        "used_bytes": used_memory,
                        "max_bytes": max_memory,
                        "usage_ratio": memory_ratio,
                    }

                    if memory_ratio > 0.9:
                        result["errors"].append(f"内存使用率危险: {memory_ratio:.1%}")
                        result["healthy"] = False
                    elif memory_ratio > 0.8:
                        result["warnings"].append(f"内存使用率较高: {memory_ratio:.1%}")

            # 连接数检查
            if check_connections:
                connected_clients = int(info.get("connected_clients", 0))
                max_clients = int(info.get("maxclients", 10000))

                result["checks"]["connections"] = {
                    "connected": connected_clients,
                    "max_allowed": max_clients,
                    "usage_ratio": connected_clients / max_clients,
                }

                if connected_clients > max_clients * 0.9:
                    result["errors"].append(
                        f"连接数接近上限: {connected_clients}/{max_clients}"
                    )
                    result["healthy"] = False

        else:
            result["errors"].append("Redis ping失败")
            result["healthy"] = False

    except Exception as e:
        result["healthy"] = False
        result["errors"].append(f"健康检查异常: {str(e)}")

    finally:
        result["response_time_ms"] = (time.time() - start_time) * 1000

    return result


def redis_info_parser(info_output: str) -> Dict[str, Union[str, int, float, Dict]]:
    """
    解析Redis INFO命令输出

    Args:
        info_output: Redis INFO命令的原始输出

    Returns:
        Dict: 解析后的结构化信息
    """
    parsed = {}
    current_section = "default"

    for line in info_output.split("\n"):
        line = line.strip()

        if not line or line.startswith("#"):
            # 检查是否为节标题
            if line.startswith("# "):
                current_section = line[2:].lower()
                parsed[current_section] = {}
            continue

        if ":" in line:
            key, value = line.split(":", 1)

            # 尝试转换数据类型
            if value.isdigit():
                value = int(value)
            elif value.replace(".", "").isdigit():
                value = float(value)
            elif "," in value and all(part.isdigit() for part in value.split(",")):
                value = [int(part) for part in value.split(",")]

            if current_section not in parsed:
                parsed[current_section] = {}

            parsed[current_section][key] = value

    return parsed


def calculate_memory_usage(info: Dict[str, Any]) -> Dict[str, Union[int, float, str]]:
    """
    计算内存使用详情

    Args:
        info: Redis INFO信息字典

    Returns:
        Dict: 内存使用详情
    """
    try:
        used_memory = int(info.get("used_memory", 0))
        max_memory = int(info.get("maxmemory", 0))
        used_memory_peak = int(info.get("used_memory_peak", 0))
        used_memory_rss = int(info.get("used_memory_rss", 0))

        result = {
            "used_memory_bytes": used_memory,
            "max_memory_bytes": max_memory,
            "peak_memory_bytes": used_memory_peak,
            "rss_memory_bytes": used_memory_rss,
            "usage_ratio": 0.0,
            "available_bytes": 0,
            "memory_efficiency": 0.0,
            "formatted_usage": _format_bytes(used_memory),
            "formatted_max": _format_bytes(max_memory),
            "status": "unknown",
        }

        if max_memory > 0:
            result["usage_ratio"] = used_memory / max_memory
            result["available_bytes"] = max_memory - used_memory
            result["memory_efficiency"] = (
                used_memory / used_memory_rss if used_memory_rss > 0 else 0.0
            )

            # 内存状态评估
            ratio = result["usage_ratio"]
            if ratio < 0.7:
                result["status"] = "healthy"
            elif ratio < 0.85:
                result["status"] = "warning"
            else:
                result["status"] = "critical"

        return result

    except Exception as e:
        logger.error(f"计算内存使用失败: {e}")
        return {"error": str(e)}


def _format_bytes(bytes_count: int) -> str:
    """格式化字节数为可读格式"""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if bytes_count < 1024.0:
            return f"{bytes_count:.2f}{unit}"
        bytes_count /= 1024.0
    return f"{bytes_count:.2f}PB"


def format_redis_config(config: Dict[str, Any]) -> str:
    """
    格式化Redis配置为可读字符串

    Args:
        config: Redis配置字典

    Returns:
        str: 格式化的配置信息
    """
    try:
        lines = []
        lines.append("Redis配置摘要:")
        lines.append(
            f"  服务器: {config.get('host', 'localhost')}:{config.get('port', 6379)}"
        )
        lines.append(f"  数据库: {config.get('db', 0)}")
        lines.append(f"  连接池大小: {config.get('max_connections', 50)}")
        lines.append(f"  超时设置: {config.get('socket_timeout', 5.0)}s")

        if config.get("password"):
            lines.append("  认证: 已配置密码")

        if config.get("sentinel_hosts"):
            lines.append(f"  Sentinel模式: {len(config['sentinel_hosts'])}个哨兵")

        if config.get("cluster_nodes"):
            lines.append(f"  集群模式: {len(config['cluster_nodes'])}个节点")

        return "\n".join(lines)

    except Exception as e:
        return f"配置格式化失败: {e}"


def validate_redis_version(
    version_string: str, min_version: str = "6.0.0"
) -> Tuple[bool, str]:
    """
    验证Redis版本

    Args:
        version_string: Redis版本字符串
        min_version: 最小要求版本

    Returns:
        Tuple[bool, str]: (是否满足要求, 详细信息)
    """
    try:
        # 提取版本号(移除可能的额外信息)
        clean_version = re.match(r"^(\d+\.\d+\.\d+)", version_string)
        if not clean_version:
            return False, f"无法解析版本号: {version_string}"

        current_version = clean_version.group(1)

        # 比较版本
        if version.parse(current_version) >= version.parse(min_version):
            return True, f"Redis版本 {current_version} 满足要求(>= {min_version})"
        else:
            return False, f"Redis版本 {current_version} 过低，需要 >= {min_version}"

    except Exception as e:
        return False, f"版本验证异常: {e}"


def parse_redis_url(redis_url: str) -> Dict[str, Union[str, int, None]]:
    """
    解析Redis连接URL

    Args:
        redis_url: Redis连接URL

    Returns:
        Dict: 解析后的连接参数
    """
    try:
        import urllib.parse as urlparse

        parsed = urlparse.urlparse(redis_url)

        result = {
            "scheme": parsed.scheme,
            "host": parsed.hostname or "localhost",
            "port": parsed.port or 6379,
            "password": parsed.password,
            "username": parsed.username,
            "db": 0,
        }

        # 解析数据库编号
        if parsed.path and len(parsed.path) > 1:
            try:
                result["db"] = int(parsed.path[1:])  # 移除开头的斜杠
            except ValueError:
                pass

        # 解析查询参数
        if parsed.query:
            params = urlparse.parse_qs(parsed.query)
            for key, values in params.items():
                if values:
                    if key in ["timeout", "socket_timeout", "socket_connect_timeout"]:
                        try:
                            result[key] = float(values[0])
                        except ValueError:
                            pass
                    elif key in ["max_connections", "retry_on_timeout"]:
                        try:
                            result[key] = (
                                int(values[0])
                                if key == "max_connections"
                                else bool(values[0])
                            )
                        except ValueError:
                            pass

        return result

    except Exception as e:
        logger.error(f"解析Redis URL失败: {e}")
        return {"error": str(e)}


def generate_redis_monitoring_keys() -> Dict[str, str]:
    """生成Redis监控相关的键名"""
    timestamp = datetime.now().strftime("%Y%m%d_%H")

    return {
        "performance_stats": f"monitor:performance:{timestamp}",
        "connection_stats": f"monitor:connections:{timestamp}",
        "memory_stats": f"monitor:memory:{timestamp}",
        "command_stats": f"monitor:commands:{timestamp}",
        "error_stats": f"monitor:errors:{timestamp}",
        "cluster_health": f"monitor:cluster:health",
        "alerts": f"monitor:alerts:active",
    }


def estimate_redis_memory_usage(
    data_samples: List[Any], sample_size: int = 100
) -> Dict[str, Union[int, float]]:
    """
    估算Redis内存使用量

    Args:
        data_samples: 数据样本列表
        sample_size: 采样大小

    Returns:
        Dict: 内存使用估算信息
    """
    try:
        if not data_samples:
            return {"error": "没有数据样本"}

        import pickle
        import sys

        # 采样数据
        samples = data_samples[:sample_size]
        total_sample_size = 0

        for sample in samples:
            # 使用pickle序列化估算大小
            serialized = pickle.dumps(sample)
            total_sample_size += len(serialized)

        if len(samples) == 0:
            return {"error": "有效样本为空"}

        avg_size_per_item = total_sample_size / len(samples)
        total_items = len(data_samples)

        # Redis内存开销估算 (键名 + 值 + 元数据)
        redis_overhead_per_item = 50  # 大约50字节的Redis开销
        estimated_total_memory = total_items * (
            avg_size_per_item + redis_overhead_per_item
        )

        return {
            "total_items": total_items,
            "sample_count": len(samples),
            "avg_item_size_bytes": avg_size_per_item,
            "estimated_total_memory_bytes": estimated_total_memory,
            "formatted_total_memory": _format_bytes(int(estimated_total_memory)),
            "redis_overhead_ratio": redis_overhead_per_item
            / (avg_size_per_item + redis_overhead_per_item),
        }

    except Exception as e:
        logger.error(f"估算Redis内存使用失败: {e}")
        return {"error": str(e)}


def build_redis_pattern_keys(pattern_type: str, **kwargs) -> List[str]:
    """
    根据模式构建Redis键列表

    Args:
        pattern_type: 模式类型 (market_data/strategy/cache等)
        **kwargs: 模式参数

    Returns:
        List[str]: 键列表
    """
    try:
        if pattern_type == "market_data":
            symbols = kwargs.get("symbols", [])
            data_types = kwargs.get("data_types", ["tick"])
            frequencies = kwargs.get("frequencies", ["1m"])

            keys = []
            for symbol in symbols:
                for data_type in data_types:
                    for frequency in frequencies:
                        key = RedisKeyBuilder.build_market_data_key(
                            symbol, data_type, frequency
                        )
                        keys.append(key)
            return keys

        elif pattern_type == "strategy":
            strategy_ids = kwargs.get("strategy_ids", [])
            symbols = kwargs.get("symbols", [])

            keys = []
            for strategy_id in strategy_ids:
                for symbol in symbols:
                    key = RedisKeyBuilder.build_strategy_key(strategy_id, symbol)
                    keys.append(key)
            return keys

        elif pattern_type == "cache":
            namespaces = kwargs.get("namespaces", [])
            identifiers = kwargs.get("identifiers", [])

            keys = []
            for namespace in namespaces:
                for identifier in identifiers:
                    key = RedisKeyBuilder.build_cache_key(namespace, identifier)
                    keys.append(key)
            return keys

        else:
            raise ValueError(f"不支持的模式类型: {pattern_type}")

    except Exception as e:
        logger.error(f"构建Redis模式键失败: {e}")
        return []


async def redis_pipeline_executor(
    redis_client, operations: List[Dict[str, Any]], batch_size: int = 100
) -> List[Any]:
    """
    Redis管道批量执行器

    Args:
        redis_client: Redis客户端
        operations: 操作列表，每个操作包含{command, args}
        batch_size: 批处理大小

    Returns:
        List[Any]: 操作结果列表
    """
    try:
        all_results = []

        # 分批执行
        for i in range(0, len(operations), batch_size):
            batch_ops = operations[i : i + batch_size]

            # 创建管道
            pipeline = redis_client.pipeline()

            # 添加操作到管道
            for op in batch_ops:
                command = op.get("command")
                args = op.get("args", [])
                kwargs = op.get("kwargs", {})

                if hasattr(pipeline, command):
                    method = getattr(pipeline, command)
                    method(*args, **kwargs)
                else:
                    logger.warning(f"不支持的Redis命令: {command}")

            # 执行管道
            batch_results = await pipeline.execute()
            all_results.extend(batch_results)

        return all_results

    except Exception as e:
        logger.error(f"Redis管道执行失败: {e}")
        return []


def validate_redis_cluster_nodes(
    nodes: List[Dict[str, Union[str, int]]],
) -> Tuple[bool, List[str]]:
    """
    验证Redis集群节点配置

    Args:
        nodes: 集群节点配置列表

    Returns:
        Tuple[bool, List[str]]: (验证通过, 错误消息列表)
    """
    errors = []

    if not nodes:
        errors.append("集群节点列表不能为空")
        return False, errors

    if len(nodes) < 3:
        errors.append("Redis集群至少需要3个节点")

    seen_endpoints = set()
    for i, node in enumerate(nodes):
        # 检查必需字段
        if "host" not in node or "port" not in node:
            errors.append(f"节点 {i+1} 缺少host或port字段")
            continue

        # 检查端口范围
        port = node["port"]
        if not isinstance(port, int) or port < 1024 or port > 65535:
            errors.append(f"节点 {i+1} 端口无效: {port}")

        # 检查重复节点
        endpoint = f"{node['host']}:{port}"
        if endpoint in seen_endpoints:
            errors.append(f"重复的集群节点: {endpoint}")
        seen_endpoints.add(endpoint)

    return len(errors) == 0, errors


def create_redis_backup_strategy(
    redis_config: Dict[str, Any], backup_type: str = "snapshot"
) -> Dict[str, Any]:
    """
    创建Redis备份策略配置

    Args:
        redis_config: Redis配置
        backup_type: 备份类型(snapshot/aof/hybrid)

    Returns:
        Dict: 备份策略配置
    """
    try:
        strategy = {
            "backup_type": backup_type,
            "created_at": datetime.now().isoformat(),
            "source_config": {
                "host": redis_config.get("host"),
                "port": redis_config.get("port"),
                "db": redis_config.get("db", 0),
            },
        }

        if backup_type == "snapshot":
            strategy.update(
                {
                    "save_frequency": "15 1",  # 900秒内至少1个key变化
                    "backup_location": f"/backup/redis_snapshot_{int(time.time())}.rdb",
                    "compression": True,
                    "checksum": True,
                }
            )
        elif backup_type == "aof":
            strategy.update(
                {
                    "appendonly": True,
                    "appendfsync": "everysec",  # 每秒fsync
                    "backup_location": f"/backup/redis_aof_{int(time.time())}.aof",
                    "auto_aof_rewrite_percentage": 100,
                    "auto_aof_rewrite_min_size": "64mb",
                }
            )
        elif backup_type == "hybrid":
            strategy.update(
                {
                    "save_frequency": "60 10000",  # 1小时内10000个key变化
                    "appendonly": True,
                    "appendfsync": "everysec",
                    "aof_use_rdb_preamble": True,
                    "backup_location": f"/backup/redis_hybrid_{int(time.time())}",
                }
            )

        return strategy

    except Exception as e:
        logger.error(f"创建Redis备份策略失败: {e}")
        return {"error": str(e)}


def generate_redis_sharding_config(
    total_shards: int, data_distribution: str = "hash"
) -> Dict[str, Any]:
    """
    生成Redis分片配置

    Args:
        total_shards: 总分片数
        data_distribution: 数据分布策略(hash/range/consistent_hash)

    Returns:
        Dict: 分片配置
    """
    try:
        if total_shards < 1:
            raise ValueError("分片数必须大于0")

        config = {
            "total_shards": total_shards,
            "distribution_strategy": data_distribution,
            "shards": [],
            "created_at": datetime.now().isoformat(),
        }

        # 生成分片配置
        for i in range(total_shards):
            shard_config = {
                "shard_id": i,
                "shard_name": f"shard_{i:03d}",
                "host": f"redis-shard-{i}.local",
                "port": 6379 + i,
                "master_weight": 1.0,
                "slave_instances": [],
            }

            # 添加从节点配置
            if total_shards > 1:  # 多分片时添加从节点
                shard_config["slave_instances"].append(
                    {
                        "host": f"redis-shard-{i}-slave.local",
                        "port": 6379 + i,
                        "readonly": True,
                    }
                )

            config["shards"].append(shard_config)

        # 添加分布策略特定配置
        if data_distribution == "hash":
            config["hash_function"] = "crc32"
            config["hash_slots"] = 16384  # Redis Cluster标准
        elif data_distribution == "range":
            config["key_ranges"] = []
            range_size = 1000000 // total_shards  # 假设100万个key
            for i in range(total_shards):
                config["key_ranges"].append(
                    {
                        "shard_id": i,
                        "start_range": i * range_size,
                        "end_range": (i + 1) * range_size - 1,
                    }
                )
        elif data_distribution == "consistent_hash":
            config["virtual_nodes"] = 150  # 每个物理节点的虚拟节点数
            config["hash_ring_size"] = 2**32

        return config

    except Exception as e:
        logger.error(f"生成Redis分片配置失败: {e}")
        return {"error": str(e)}


def redis_memory_optimization_suggestions(
    current_stats: Dict[str, Any],
) -> Dict[str, Any]:
    """
    基于当前统计信息提供Redis内存优化建议

    Args:
        current_stats: Redis当前统计信息

    Returns:
        Dict: 优化建议
    """
    try:
        suggestions = {
            "analysis_time": datetime.now().isoformat(),
            "current_memory_mb": current_stats.get("used_memory", 0) / 1024 / 1024,
            "suggestions": [],
            "priority": "medium",
        }

        memory_mb = suggestions["current_memory_mb"]
        total_keys = current_stats.get("total_keys", 0)

        # 内存使用率分析
        if memory_mb > 4096:  # 大于4GB
            suggestions["suggestions"].append(
                {
                    "type": "memory_pressure",
                    "message": "内存使用超过4GB，建议启用内存优化策略",
                    "actions": [
                        "启用LRU淘汰策略",
                        "考虑数据压缩",
                        "review TTL设置",
                        "考虑分片扩展",
                    ],
                }
            )
            suggestions["priority"] = "high"

        # 键数量分析
        if total_keys > 1000000:  # 超过100万个键
            suggestions["suggestions"].append(
                {
                    "type": "key_count",
                    "message": f"键数量过多({total_keys:,})，可能影响性能",
                    "actions": [
                        "使用Hash结构合并小对象",
                        "实施键命名空间管理",
                        "定期清理过期键",
                    ],
                }
            )

        # 平均键大小分析
        if total_keys > 0:
            avg_key_size = (memory_mb * 1024 * 1024) / total_keys
            if avg_key_size > 1024:  # 平均键大小超过1KB
                suggestions["suggestions"].append(
                    {
                        "type": "key_size",
                        "message": f"平均键大小较大({avg_key_size:.1f}字节)",
                        "actions": [
                            "启用数据压缩",
                            "review数据结构选择",
                            "考虑数据分割存储",
                        ],
                    }
                )

        # 数据结构优化建议
        data_types = current_stats.get("keyspace_by_type", {})
        if data_types.get("string", 0) > total_keys * 0.8:  # 80%以上是字符串
            suggestions["suggestions"].append(
                {
                    "type": "data_structure",
                    "message": "大量使用String类型，考虑优化数据结构",
                    "actions": [
                        "评估是否可使用Hash结构",
                        "考虑使用List或Set合并相关数据",
                        "review序列化方式",
                    ],
                }
            )

        # 如果没有具体建议，提供通用建议
        if not suggestions["suggestions"]:
            suggestions["suggestions"].append(
                {
                    "type": "general",
                    "message": "Redis运行状态良好",
                    "actions": ["定期监控内存使用", "保持键命名规范", "定期备份数据"],
                }
            )
            suggestions["priority"] = "low"

        return suggestions

    except Exception as e:
        logger.error(f"生成Redis优化建议失败: {e}")
        return {"error": str(e)}


def create_redis_monitoring_dashboard_config() -> Dict[str, Any]:
    """
    创建Redis监控仪表板配置

    Returns:
        Dict: 仪表板配置
    """
    return {
        "dashboard_name": "Redis监控仪表板",
        "refresh_interval": 30,  # 秒
        "panels": [
            {
                "title": "内存使用",
                "type": "graph",
                "metrics": ["used_memory", "used_memory_peak", "total_system_memory"],
                "unit": "bytes",
                "thresholds": {"warning": 0.8, "critical": 0.95},  # 80%  # 95%
            },
            {
                "title": "连接数",
                "type": "stat",
                "metrics": ["connected_clients", "blocked_clients"],
                "unit": "count",
                "thresholds": {"warning": 80, "critical": 95},
            },
            {
                "title": "命令执行",
                "type": "graph",
                "metrics": ["total_commands_processed", "commands_per_second"],
                "unit": "ops",
                "time_range": "1h",
            },
            {
                "title": "键空间命中率",
                "type": "gauge",
                "metrics": ["keyspace_hits", "keyspace_misses"],
                "calculation": "hit_ratio",
                "thresholds": {"warning": 0.8, "critical": 0.6},
            },
            {
                "title": "网络IO",
                "type": "graph",
                "metrics": ["total_net_input_bytes", "total_net_output_bytes"],
                "unit": "bytes",
                "derivative": True,
            },
            {
                "title": "持久化状态",
                "type": "status",
                "metrics": ["rdb_last_save_time", "aof_enabled"],
                "alerts": True,
            },
        ],
        "alerts": [
            {
                "name": "内存使用过高",
                "condition": "used_memory_ratio > 0.9",
                "severity": "critical",
                "notification_channels": ["email", "slack"],
            },
            {
                "name": "连接数过高",
                "condition": "connected_clients > 90",
                "severity": "warning",
                "notification_channels": ["email"],
            },
            {
                "name": "命中率过低",
                "condition": "keyspace_hit_ratio < 0.7",
                "severity": "warning",
                "notification_channels": ["slack"],
            },
        ],
        "created_at": datetime.now().isoformat(),
        "version": "1.0",
    }
