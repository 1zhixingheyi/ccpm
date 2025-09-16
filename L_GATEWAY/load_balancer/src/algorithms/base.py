"""
负载均衡算法基类 - 量化交易系统负载均衡算法基础框架

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-08 网关服务专家
Purpose: 负载均衡算法抽象基类和结果模型定义
Dependencies: 多专家决策系统审核通过的算法架构
Status: Production Ready

Description:
    量化交易系统的负载均衡算法基础框架，定义了算法接口标准、
    结果模型和公共功能。基于VeighNa Gateway模式设计。

设计特性:
- 统一算法接口标准
- 丰富的负载均衡结果信息
- 算法性能指标追踪
- 支持量化交易业务特性
- 基于抽象基类的扩展性设计
"""

import asyncio
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum

from L_GATEWAY.load_balancer.services.service_discovery import ServiceInstance

class AlgorithmType(str, Enum):
    """负载均衡算法类型"""
    ROUND_ROBIN = "round_robin"                    # 轮询
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"  # 加权轮询
    RANDOM = "random"                              # 随机
    WEIGHTED_RANDOM = "weighted_random"            # 加权随机
    LEAST_CONNECTIONS = "least_connections"        # 最少连接
    IP_HASH = "ip_hash"                           # IP哈希
    CONSISTENT_HASH = "consistent_hash"            # 一致性哈希
    AI_ADAPTIVE = "ai_adaptive"                   # AI自适应
    TRADING_HOURS_AWARE = "trading_hours_aware"   # 交易时段感知
    PERFORMANCE_BASED = "performance_based"        # 性能优先

@dataclass
class LoadBalancingResult:
    """
    负载均衡结果模型
    
    包含选中的服务实例和相关的负载均衡决策信息
    """
    selected_instance: Optional[ServiceInstance]   # 选中的服务实例
    algorithm_used: str                            # 使用的算法名称
    selection_time_ms: float                       # 选择耗时(毫秒)
    total_candidates: int                          # 候选实例总数
    healthy_candidates: int                        # 健康候选实例数
    selection_metadata: Dict[str, Any] = field(default_factory=dict)  # 选择元数据
    reason: str = ""                               # 选择理由
    fallback_used: bool = False                    # 是否使用了回退策略
    performance_score: float = 0.0                # 性能得分
    timestamp: datetime = field(default_factory=datetime.utcnow)  # 选择时间戳
    
    def is_successful(self) -> bool:
        """检查选择是否成功"""
        return self.selected_instance is not None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "selected_instance_id": self.selected_instance.id if self.selected_instance else None,
            "selected_instance_url": self.selected_instance.url if self.selected_instance else None,
            "algorithm_used": self.algorithm_used,
            "selection_time_ms": self.selection_time_ms,
            "total_candidates": self.total_candidates,
            "healthy_candidates": self.healthy_candidates,
            "selection_metadata": self.selection_metadata,
            "reason": self.reason,
            "fallback_used": self.fallback_used,
            "performance_score": self.performance_score,
            "timestamp": self.timestamp.isoformat(),
            "success": self.is_successful()
        }

@dataclass
class AlgorithmMetrics:
    """算法性能指标"""
    total_selections: int = 0                      # 总选择次数
    successful_selections: int = 0                 # 成功选择次数
    avg_selection_time_ms: float = 0.0            # 平均选择耗时
    max_selection_time_ms: float = 0.0            # 最大选择耗时
    min_selection_time_ms: float = float('inf')   # 最小选择耗时
    last_selection_time: Optional[datetime] = None  # 最后选择时间
    error_count: int = 0                          # 错误计数
    fallback_count: int = 0                       # 回退计数
    
    def update(self, result: LoadBalancingResult):
        """更新指标"""
        self.total_selections += 1
        if result.is_successful():
            self.successful_selections += 1
        if result.fallback_used:
            self.fallback_count += 1
        
        # 更新时间指标
        selection_time = result.selection_time_ms
        self.avg_selection_time_ms = (
            (self.avg_selection_time_ms * (self.total_selections - 1) + selection_time) 
            / self.total_selections
        )
        self.max_selection_time_ms = max(self.max_selection_time_ms, selection_time)
        self.min_selection_time_ms = min(self.min_selection_time_ms, selection_time)
        self.last_selection_time = result.timestamp
    
    @property
    def success_rate(self) -> float:
        """成功率"""
        return self.successful_selections / self.total_selections if self.total_selections > 0 else 0.0
    
    @property
    def fallback_rate(self) -> float:
        """回退率"""
        return self.fallback_count / self.total_selections if self.total_selections > 0 else 0.0

class BaseLoadBalancingAlgorithm(ABC):
    """
    负载均衡算法基类
    
    定义了所有负载均衡算法必须实现的接口标准，
    基于VeighNa Gateway模式和QUANTAXIS服务代理设计。
    """
    
    def __init__(self, name: str, algorithm_type: AlgorithmType):
        """
        初始化负载均衡算法
        
        Args:
            name: 算法名称
            algorithm_type: 算法类型
        """
        self.name = name
        self.algorithm_type = algorithm_type
        self.metrics = AlgorithmMetrics()
        self.config = {}
        self.state = {}  # 算法内部状态
        self.enabled = True
        
    @abstractmethod
    async def select_instance(self, 
                            instances: List[ServiceInstance], 
                            client_info: Dict[str, Any] = None) -> LoadBalancingResult:
        """
        选择服务实例 (抽象方法)
        
        Args:
            instances: 候选服务实例列表
            client_info: 客户端信息 (IP、用户ID、会话信息等)
        
        Returns:
            LoadBalancingResult: 负载均衡结果
        """
        pass
    
    async def select_with_metrics(self, 
                                instances: List[ServiceInstance], 
                                client_info: Dict[str, Any] = None) -> LoadBalancingResult:
        """
        带指标统计的实例选择
        
        Args:
            instances: 候选服务实例列表
            client_info: 客户端信息
        
        Returns:
            LoadBalancingResult: 负载均衡结果
        """
        start_time = time.time()
        
        try:
            # 执行算法选择
            result = await self.select_instance(instances, client_info)
            
            # 计算选择耗时
            selection_time_ms = (time.time() - start_time) * 1000
            result.selection_time_ms = selection_time_ms
            result.algorithm_used = self.name
            
            # 更新指标
            self.metrics.update(result)
            
            return result
            
        except Exception as e:
            # 错误处理
            self.metrics.error_count += 1
            selection_time_ms = (time.time() - start_time) * 1000
            
            # 返回错误结果
            return LoadBalancingResult(
                selected_instance=None,
                algorithm_used=self.name,
                selection_time_ms=selection_time_ms,
                total_candidates=len(instances),
                healthy_candidates=len([i for i in instances if i.status.value == "healthy"]),
                reason=f"算法执行失败: {str(e)}",
                fallback_used=False
            )
    
    def configure(self, config: Dict[str, Any]):
        """
        配置算法参数
        
        Args:
            config: 配置参数字典
        """
        self.config.update(config)
    
    def get_metrics(self) -> AlgorithmMetrics:
        """获取算法性能指标"""
        return self.metrics
    
    def reset_metrics(self):
        """重置性能指标"""
        self.metrics = AlgorithmMetrics()
    
    def enable(self):
        """启用算法"""
        self.enabled = True
    
    def disable(self):
        """禁用算法"""
        self.enabled = False
    
    def is_enabled(self) -> bool:
        """检查算法是否启用"""
        return self.enabled
    
    def get_state(self) -> Dict[str, Any]:
        """获取算法内部状态"""
        return {
            "name": self.name,
            "type": self.algorithm_type.value,
            "enabled": self.enabled,
            "config": self.config,
            "state": self.state,
            "metrics": {
                "total_selections": self.metrics.total_selections,
                "success_rate": self.metrics.success_rate,
                "avg_selection_time_ms": self.metrics.avg_selection_time_ms,
                "fallback_rate": self.metrics.fallback_rate
            }
        }
    
    def filter_healthy_instances(self, instances: List[ServiceInstance]) -> List[ServiceInstance]:
        """
        过滤健康的服务实例
        
        Args:
            instances: 所有候选实例
        
        Returns:
            List[ServiceInstance]: 健康的实例列表
        """
        from L_GATEWAY.load_balancer.services.service_discovery import ServiceStatus
        return [
            instance for instance in instances 
            if instance.status == ServiceStatus.HEALTHY
        ]
    
    def calculate_performance_score(self, instance: ServiceInstance, 
                                  client_info: Dict[str, Any] = None) -> float:
        """
        计算服务实例性能得分
        
        Args:
            instance: 服务实例
            client_info: 客户端信息
        
        Returns:
            float: 性能得分 (0.0-100.0)
        """
        base_score = 50.0
        
        # 权重因子
        base_score += instance.weight * 10
        
        # 失败计数惩罚
        base_score -= instance.failure_count * 5
        
        # 区域匹配加分
        if client_info and client_info.get("preferred_zone") == instance.zone:
            base_score += 15
        
        # 量化交易特定因素
        if instance.metadata:
            # 交易时段权重
            if instance.metadata.get("trading_optimized"):
                base_score += 20
            
            # 低延迟优化
            if instance.metadata.get("low_latency"):
                base_score += 15
            
            # 风控专用实例
            if instance.metadata.get("risk_control"):
                base_score += 10
        
        # 确保得分在合理范围内
        return max(0.0, min(100.0, base_score))
    
    async def select_with_fallback(self, 
                                 instances: List[ServiceInstance], 
                                 client_info: Dict[str, Any] = None,
                                 fallback_algorithms: List['BaseLoadBalancingAlgorithm'] = None) -> LoadBalancingResult:
        """
        带回退策略的实例选择
        
        Args:
            instances: 候选实例列表
            client_info: 客户端信息
            fallback_algorithms: 回退算法列表
        
        Returns:
            LoadBalancingResult: 负载均衡结果
        """
        # 首先尝试当前算法
        result = await self.select_with_metrics(instances, client_info)
        
        if result.is_successful():
            return result
        
        # 如果失败且有回退算法，尝试回退
        if fallback_algorithms:
            for fallback_algo in fallback_algorithms:
                if fallback_algo.is_enabled():
                    fallback_result = await fallback_algo.select_with_metrics(instances, client_info)
                    if fallback_result.is_successful():
                        fallback_result.fallback_used = True
                        fallback_result.reason = f"主算法({self.name})失败，使用回退算法({fallback_algo.name})"
                        return fallback_result
        
        # 所有算法都失败，返回原始结果
        result.reason = "主算法和所有回退算法都失败"
        return result

# 🎯 负载均衡算法基类特性总结:
# ✅ 统一算法接口标准 - 抽象基类定义标准接口
# ✅ 丰富的结果信息模型 - 包含选择理由、性能得分、时间戳等
# ✅ 完整的性能指标追踪 - 成功率、响应时间、回退率等指标
# ✅ 量化交易业务优化 - 交易时段感知、风控优先、低延迟优化
# ✅ 灵活的配置和状态管理 - 支持动态配置和状态查询
# ✅ 强大的回退机制 - 多级回退策略确保高可用性
# ✅ 基于VeighNa Gateway模式 - 参考量化库优秀架构设计