#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
🎯 路由工具函数集 - 智能路由决策核心工具

核心功能:
- 存储评分算法 (多维度存储能力评估)
- 最优存储选择 (基于数据特征的智能选择)
- 路由决策验证 (决策有效性检查)
- 数据特征分析 (数据属性提取和分类)

File Version: v1.0
Created Date: 2025-08-29
Author: Claude-22 (存储路由专家)
Dependencies: typing, asyncio, dataclasses
Status: PRODUCTION_READY
"""

import asyncio
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union


class StorageType(Enum):
    """存储类型枚举"""

    HOT = "hot"  # Redis - 热数据 <1ms
    WARM = "warm"  # ClickHouse - 温数据 <100ms
    COOL = "cool"  # MySQL - 冷数据 <500ms
    COLD = "cold"  # MinIO - 归档数据 <2s


@dataclass
class DataCharacteristics:
    """数据特征"""

    size: int  # 数据大小(bytes)
    access_frequency: float  # 访问频率(次/小时)
    creation_time: datetime  # 创建时间
    data_type: str  # 数据类型
    retention_period: int  # 保留期(天)
    query_pattern: str  # 查询模式
    compression_ratio: float  # 压缩比
    metadata: Dict[str, Any]  # 元数据


@dataclass
class StorageCapabilities:
    """存储能力"""

    storage_type: StorageType
    max_response_time: float  # 最大响应时间(ms)
    throughput: int  # 吞吐量(QPS)
    storage_cost: float  # 存储成本(元/GB/月)
    availability: float  # 可用性(99.9%)
    durability: float  # 持久性(99.999%)
    scalability: int  # 扩展性评分(1-10)


def calculate_storage_score(
    data_chars: DataCharacteristics,
    storage_caps: StorageCapabilities,
    weights: Optional[Dict[str, float]] = None,
) -> float:
    """
    计算存储评分

    Args:
        data_chars: 数据特征
        storage_caps: 存储能力
        weights: 评分权重

    Returns:
        float: 存储评分(0-100)
    """
    if weights is None:
        weights = {
            "performance": 0.3,
            "cost": 0.2,
            "access_pattern": 0.25,
            "retention": 0.15,
            "availability": 0.1,
        }

    score = 0.0

    # 1. 性能评分
    perf_score = _calculate_performance_score(data_chars, storage_caps)
    score += perf_score * weights["performance"]

    # 2. 成本评分
    cost_score = _calculate_cost_score(data_chars, storage_caps)
    score += cost_score * weights["cost"]

    # 3. 访问模式匹配度
    access_score = _calculate_access_pattern_score(data_chars, storage_caps)
    score += access_score * weights["access_pattern"]

    # 4. 保留期匹配度
    retention_score = _calculate_retention_score(data_chars, storage_caps)
    score += retention_score * weights["retention"]

    # 5. 可用性评分
    availability_score = storage_caps.availability
    score += availability_score * weights["availability"]

    return min(100.0, max(0.0, score))


def _calculate_performance_score(
    data_chars: DataCharacteristics, storage_caps: StorageCapabilities
) -> float:
    """计算性能评分"""
    # 根据访问频率和响应时间要求评分
    if data_chars.access_frequency > 100:  # 高频访问
        if storage_caps.storage_type == StorageType.HOT:
            return 100.0
        elif storage_caps.storage_type == StorageType.WARM:
            return 70.0
        else:
            return 30.0
    elif data_chars.access_frequency > 10:  # 中频访问
        if storage_caps.storage_type in [StorageType.HOT, StorageType.WARM]:
            return 90.0
        elif storage_caps.storage_type == StorageType.COOL:
            return 80.0
        else:
            return 50.0
    else:  # 低频访问
        if storage_caps.storage_type == StorageType.COLD:
            return 95.0
        elif storage_caps.storage_type == StorageType.COOL:
            return 85.0
        else:
            return 60.0


def _calculate_cost_score(
    data_chars: DataCharacteristics, storage_caps: StorageCapabilities
) -> float:
    """计算成本评分"""
    data_size_gb = data_chars.size / (1024**3)
    monthly_cost = data_size_gb * storage_caps.storage_cost

    # 根据存储类型的成本效益评分
    if storage_caps.storage_type == StorageType.COLD:
        return 95.0  # 归档存储最便宜
    elif storage_caps.storage_type == StorageType.COOL:
        return 80.0
    elif storage_caps.storage_type == StorageType.WARM:
        return 60.0
    else:  # HOT
        return 40.0  # 热存储最昂贵


def _calculate_access_pattern_score(
    data_chars: DataCharacteristics, storage_caps: StorageCapabilities
) -> float:
    """计算访问模式匹配度"""
    pattern_scores = {
        "real_time": {
            StorageType.HOT: 100,
            StorageType.WARM: 60,
            StorageType.COOL: 30,
            StorageType.COLD: 10,
        },
        "analytical": {
            StorageType.WARM: 100,
            StorageType.HOT: 70,
            StorageType.COOL: 60,
            StorageType.COLD: 20,
        },
        "transactional": {
            StorageType.COOL: 100,
            StorageType.HOT: 80,
            StorageType.WARM: 50,
            StorageType.COLD: 20,
        },
        "archive": {
            StorageType.COLD: 100,
            StorageType.COOL: 40,
            StorageType.WARM: 20,
            StorageType.HOT: 10,
        },
    }

    return pattern_scores.get(data_chars.query_pattern, {}).get(
        storage_caps.storage_type, 50.0
    )


def _calculate_retention_score(
    data_chars: DataCharacteristics, storage_caps: StorageCapabilities
) -> float:
    """计算保留期匹配度"""
    if data_chars.retention_period > 365:  # 长期保留
        if storage_caps.storage_type == StorageType.COLD:
            return 100.0
        elif storage_caps.storage_type == StorageType.COOL:
            return 80.0
        else:
            return 50.0
    elif data_chars.retention_period > 30:  # 中期保留
        if storage_caps.storage_type in [StorageType.COOL, StorageType.WARM]:
            return 90.0
        else:
            return 70.0
    else:  # 短期保留
        if storage_caps.storage_type in [StorageType.HOT, StorageType.WARM]:
            return 95.0
        else:
            return 60.0


def get_optimal_storage_type(
    data_chars: DataCharacteristics, available_storages: List[StorageCapabilities]
) -> Tuple[StorageType, float]:
    """
    获取最优存储类型

    Args:
        data_chars: 数据特征
        available_storages: 可用存储列表

    Returns:
        Tuple[StorageType, float]: (最优存储类型, 评分)
    """
    best_storage = None
    best_score = 0.0

    for storage in available_storages:
        score = calculate_storage_score(data_chars, storage)
        if score > best_score:
            best_score = score
            best_storage = storage

    return (best_storage.storage_type if best_storage else StorageType.COOL, best_score)


def validate_routing_decision(
    data_chars: DataCharacteristics,
    selected_storage: StorageType,
    min_score_threshold: float = 60.0,
) -> Tuple[bool, str]:
    """
    验证路由决策

    Args:
        data_chars: 数据特征
        selected_storage: 选择的存储类型
        min_score_threshold: 最小评分阈值

    Returns:
        Tuple[bool, str]: (是否有效, 说明信息)
    """
    # 创建虚拟存储能力用于验证
    storage_caps = _get_default_storage_capabilities(selected_storage)
    score = calculate_storage_score(data_chars, storage_caps)

    if score < min_score_threshold:
        return False, f"路由评分过低: {score:.2f} < {min_score_threshold}"

    # 检查基本约束
    if data_chars.access_frequency > 1000 and selected_storage != StorageType.HOT:
        return False, "高频访问数据应选择HOT存储"

    if data_chars.size > 1024**4 and selected_storage == StorageType.HOT:  # 大于1TB
        return False, "大数据不适合HOT存储"

    return True, f"路由决策有效，评分: {score:.2f}"


def create_routing_context(
    request_id: str,
    data_chars: DataCharacteristics,
    routing_decision: StorageType,
    decision_time: Optional[datetime] = None,
) -> Dict[str, Any]:
    """
    创建路由上下文

    Args:
        request_id: 请求ID
        data_chars: 数据特征
        routing_decision: 路由决策
        decision_time: 决策时间

    Returns:
        Dict[str, Any]: 路由上下文
    """
    return {
        "request_id": request_id,
        "decision_time": decision_time or datetime.now(),
        "data_characteristics": {
            "size": data_chars.size,
            "access_frequency": data_chars.access_frequency,
            "data_type": data_chars.data_type,
            "query_pattern": data_chars.query_pattern,
        },
        "routing_decision": routing_decision.value,
        "metadata": data_chars.metadata,
    }


def analyze_data_characteristics(
    data: Any, metadata: Dict[str, Any]
) -> DataCharacteristics:
    """
    分析数据特征

    Args:
        data: 数据对象
        metadata: 元数据

    Returns:
        DataCharacteristics: 数据特征
    """
    # 估算数据大小
    size = _estimate_data_size(data)

    # 推断访问频率
    access_freq = metadata.get("access_frequency", 1.0)

    # 推断数据类型
    data_type = metadata.get("data_type", "unknown")

    # 推断查询模式
    query_pattern = _infer_query_pattern(data_type, metadata)

    return DataCharacteristics(
        size=size,
        access_frequency=access_freq,
        creation_time=datetime.now(),
        data_type=data_type,
        retention_period=metadata.get("retention_days", 30),
        query_pattern=query_pattern,
        compression_ratio=metadata.get("compression_ratio", 1.0),
        metadata=metadata,
    )


def _estimate_data_size(data: Any) -> int:
    """估算数据大小"""
    if hasattr(data, "__len__"):
        return len(str(data).encode("utf-8"))
    elif isinstance(data, (int, float)):
        return 8
    elif isinstance(data, str):
        return len(data.encode("utf-8"))
    else:
        return len(str(data).encode("utf-8"))


def _infer_query_pattern(data_type: str, metadata: Dict[str, Any]) -> str:
    """推断查询模式"""
    if "real_time" in data_type.lower() or metadata.get("real_time", False):
        return "real_time"
    elif "analytics" in data_type.lower() or "analysis" in data_type.lower():
        return "analytical"
    elif "transaction" in data_type.lower():
        return "transactional"
    elif "archive" in data_type.lower() or metadata.get("archive", False):
        return "archive"
    else:
        return "transactional"  # 默认


def _get_default_storage_capabilities(storage_type: StorageType) -> StorageCapabilities:
    """获取默认存储能力"""
    capabilities_map = {
        StorageType.HOT: StorageCapabilities(
            storage_type=StorageType.HOT,
            max_response_time=1.0,
            throughput=10000,
            storage_cost=10.0,
            availability=99.9,
            durability=99.9,
            scalability=8,
        ),
        StorageType.WARM: StorageCapabilities(
            storage_type=StorageType.WARM,
            max_response_time=100.0,
            throughput=1000,
            storage_cost=3.0,
            availability=99.5,
            durability=99.99,
            scalability=9,
        ),
        StorageType.COOL: StorageCapabilities(
            storage_type=StorageType.COOL,
            max_response_time=500.0,
            throughput=500,
            storage_cost=1.0,
            availability=99.0,
            durability=99.999,
            scalability=7,
        ),
        StorageType.COLD: StorageCapabilities(
            storage_type=StorageType.COLD,
            max_response_time=2000.0,
            throughput=100,
            storage_cost=0.1,
            availability=98.0,
            durability=99.9999,
            scalability=10,
        ),
    }

    return capabilities_map[storage_type]


# 其他辅助函数
def estimate_storage_cost(
    data_chars: DataCharacteristics, storage_type: StorageType
) -> float:
    """估算存储成本"""
    storage_caps = _get_default_storage_capabilities(storage_type)
    data_size_gb = data_chars.size / (1024**3)
    return data_size_gb * storage_caps.storage_cost * (data_chars.retention_period / 30)


def predict_access_pattern(historical_data: List[Dict[str, Any]]) -> str:
    """预测访问模式"""
    if not historical_data:
        return "transactional"

    # 简单的访问模式预测逻辑
    avg_frequency = sum(d.get("access_frequency", 0) for d in historical_data) / len(
        historical_data
    )

    if avg_frequency > 100:
        return "real_time"
    elif avg_frequency > 10:
        return "analytical"
    else:
        return "archive"


def optimize_routing_rules(routing_history: List[Dict[str, Any]]) -> Dict[str, Any]:
    """优化路由规则"""
    if not routing_history:
        return {}

    # 分析历史决策的效果
    success_rate = sum(1 for h in routing_history if h.get("success", True)) / len(
        routing_history
    )
    avg_response_time = sum(h.get("response_time", 0) for h in routing_history) / len(
        routing_history
    )

    recommendations = []

    if success_rate < 0.95:
        recommendations.append("建议调整路由策略权重")

    if avg_response_time > 1000:
        recommendations.append("建议优先使用更快的存储类型")

    return {
        "success_rate": success_rate,
        "avg_response_time": avg_response_time,
        "recommendations": recommendations,
        "total_decisions": len(routing_history),
    }


class RoutingAnalyzer:
    """路由分析器"""

    def __init__(self, storage_configs: Dict[str, Any]):
        self.storage_configs = storage_configs
        self.analysis_history = []

    def analyze_routing_efficiency(
        self, routing_decisions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """分析路由效率"""
        if not routing_decisions:
            return {"efficiency_score": 0.0, "analysis": "No data"}

        total_score = sum(d.get("score", 0) for d in routing_decisions)
        avg_score = total_score / len(routing_decisions)

        storage_usage = {}
        for decision in routing_decisions:
            storage_type = decision.get("storage_type")
            storage_usage[storage_type] = storage_usage.get(storage_type, 0) + 1

        return {
            "efficiency_score": avg_score,
            "total_decisions": len(routing_decisions),
            "storage_distribution": storage_usage,
            "recommendations": self._generate_optimization_recommendations(
                storage_usage, avg_score
            ),
        }

    def _generate_optimization_recommendations(
        self, storage_usage: Dict[str, int], avg_score: float
    ) -> List[str]:
        """生成优化建议"""
        recommendations = []

        if avg_score < 70:
            recommendations.append("整体路由评分偏低，建议调整策略权重")

        hot_usage = storage_usage.get("hot", 0)
        cold_usage = storage_usage.get("cold", 0)

        if hot_usage > cold_usage * 2:
            recommendations.append("热存储使用过多，考虑数据生命周期管理")

        return recommendations
