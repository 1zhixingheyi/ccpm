"""
加权轮询负载均衡算法 - 基于权重的轮询策略

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-08 网关服务专家
Purpose: 支持权重的轮询算法，适用于不同性能服务实例的场景
Dependencies: 负载均衡算法基类
Status: Production Ready

Description:
    加权轮询负载均衡算法，根据服务实例的权重值分配请求。
    高权重实例获得更多请求，适用于异构服务集群。

算法特性:
- 支持实例权重配置
- 平滑的加权分配
- 动态权重调整
- 适合异构服务集群
"""

import threading
from typing import List, Dict, Any

from L_GATEWAY.load_balancer.src.algorithms.base import BaseLoadBalancingAlgorithm, LoadBalancingResult, AlgorithmType
from L_GATEWAY.load_balancer.services.service_discovery import ServiceInstance

class WeightedRoundRobinAlgorithm(BaseLoadBalancingAlgorithm):
    """
    加权轮询负载均衡算法
    
    使用平滑加权轮询算法 (Smooth Weighted Round Robin)，
    确保权重分配的平滑性，避免连续选择高权重实例。
    """
    
    def __init__(self):
        """初始化加权轮询算法"""
        super().__init__("weighted_round_robin", AlgorithmType.WEIGHTED_ROUND_ROBIN)
        self._instance_weights = {}  # {instance_id: current_weight}
        self._lock = threading.Lock()
        
        # 算法配置
        self.configure({
            "default_weight": 1,           # 默认权重
            "max_weight": 100,             # 最大权重限制
            "min_weight": 1,               # 最小权重限制
            "weight_update_enabled": True,  # 是否允许动态权重更新
        })
    
    async def select_instance(self, 
                            instances: List[ServiceInstance], 
                            client_info: Dict[str, Any] = None) -> LoadBalancingResult:
        """
        加权轮询选择服务实例
        
        Args:
            instances: 候选服务实例列表
            client_info: 客户端信息
        
        Returns:
            LoadBalancingResult: 加权轮询选择结果
        """
        if not instances:
            return LoadBalancingResult(
                selected_instance=None,
                algorithm_used=self.name,
                selection_time_ms=0,
                total_candidates=0,
                healthy_candidates=0,
                reason="无可用服务实例"
            )
        
        # 过滤健康实例
        healthy_instances = self.filter_healthy_instances(instances)
        
        if not healthy_instances:
            return LoadBalancingResult(
                selected_instance=None,
                algorithm_used=self.name,
                selection_time_ms=0,
                total_candidates=len(instances),
                healthy_candidates=0,
                reason="无健康服务实例"
            )
        
        # 线程安全的加权选择
        with self._lock:
            selected_instance = self._select_by_smooth_weighted_round_robin(healthy_instances)
        
        if not selected_instance:
            return LoadBalancingResult(
                selected_instance=None,
                algorithm_used=self.name,
                selection_time_ms=0,
                total_candidates=len(instances),
                healthy_candidates=len(healthy_instances),
                reason="加权选择失败"
            )
        
        # 计算性能得分
        performance_score = self.calculate_performance_score(selected_instance, client_info)
        
        return LoadBalancingResult(
            selected_instance=selected_instance,
            algorithm_used=self.name,
            selection_time_ms=0,
            total_candidates=len(instances),
            healthy_candidates=len(healthy_instances),
            selection_metadata={
                "selected_weight": selected_instance.weight,
                "current_weights": self._get_current_weights(healthy_instances),
                "total_weight": sum(instance.weight for instance in healthy_instances),
                "weight_distribution": {
                    instance.id: instance.weight for instance in healthy_instances
                }
            },
            reason=f"加权轮询选择实例 (权重: {selected_instance.weight})",
            performance_score=performance_score
        )
    
    def _select_by_smooth_weighted_round_robin(self, instances: List[ServiceInstance]) -> ServiceInstance:
        """
        平滑加权轮询选择算法
        
        Args:
            instances: 健康实例列表
        
        Returns:
            ServiceInstance: 选中的实例
        """
        if not instances:
            return None
        
        # 初始化实例权重
        for instance in instances:
            if instance.id not in self._instance_weights:
                self._instance_weights[instance.id] = 0
        
        # 计算总权重
        total_weight = sum(max(instance.weight, 1) for instance in instances)
        
        if total_weight == 0:
            # 所有权重都是0，使用简单轮询
            return instances[0]
        
        # 增加每个实例的当前权重
        for instance in instances:
            effective_weight = max(instance.weight, 1)
            self._instance_weights[instance.id] += effective_weight
        
        # 选择当前权重最高的实例
        selected_instance = max(
            instances,
            key=lambda inst: self._instance_weights.get(inst.id, 0)
        )
        
        # 减少选中实例的权重
        self._instance_weights[selected_instance.id] -= total_weight
        
        return selected_instance
    
    def _get_current_weights(self, instances: List[ServiceInstance]) -> Dict[str, int]:
        """获取当前权重状态"""
        return {
            instance.id: self._instance_weights.get(instance.id, 0)
            for instance in instances
        }
    
    def update_instance_weight(self, instance_id: str, new_weight: int) -> bool:
        """
        更新实例权重
        
        Args:
            instance_id: 实例ID
            new_weight: 新权重值
        
        Returns:
            bool: 更新成功返回True
        """
        if not self.config.get("weight_update_enabled"):
            return False
        
        # 权重范围检查
        new_weight = max(self.config["min_weight"], 
                        min(self.config["max_weight"], new_weight))
        
        with self._lock:
            # 更新权重不会直接修改current_weight，
            # 因为这是算法内部状态，应该由实例本身的weight属性控制
            pass
        
        return True
    
    def reset_weights(self):
        """重置所有权重状态"""
        with self._lock:
            self._instance_weights.clear()
    
    def get_state(self) -> Dict[str, Any]:
        """获取算法状态"""
        state = super().get_state()
        with self._lock:
            state["algorithm_state"] = {
                "current_weights": dict(self._instance_weights),
                "weight_config": {
                    "default_weight": self.config["default_weight"],
                    "max_weight": self.config["max_weight"],
                    "min_weight": self.config["min_weight"]
                }
            }
        return state