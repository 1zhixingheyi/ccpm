"""
轮询负载均衡算法 - 基础轮询策略实现

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-08 网关服务专家
Purpose: 经典轮询负载均衡算法，适用于服务实例性能相近的场景
Dependencies: 负载均衡算法基类
Status: Production Ready

Description:
    经典的轮询负载均衡算法，按顺序依次选择健康的服务实例。
    适用于后端服务性能相近、无特殊权重要求的场景。

算法特性:
- 公平分配请求到各个实例
- 状态简单，性能开销小
- 适合同质化服务集群
- 支持动态实例列表变化
"""

import asyncio
import threading
from typing import List, Dict, Any

from L_GATEWAY.load_balancer.src.algorithms.base import BaseLoadBalancingAlgorithm, LoadBalancingResult, AlgorithmType
from L_GATEWAY.load_balancer.services.service_discovery import ServiceInstance

class RoundRobinAlgorithm(BaseLoadBalancingAlgorithm):
    """
    轮询负载均衡算法
    
    按照轮询顺序依次选择健康的服务实例，实现请求的均匀分配。
    线程安全的计数器确保多并发环境下的正确性。
    """
    
    def __init__(self):
        """初始化轮询算法"""
        super().__init__("round_robin", AlgorithmType.ROUND_ROBIN)
        self._counter = 0
        self._lock = threading.Lock()
        
        # 算法配置
        self.configure({
            "reset_counter_threshold": 1000000,  # 计数器重置阈值
            "skip_unhealthy": True,              # 跳过不健康实例
            "prefer_same_zone": False,           # 是否优先同区域实例
        })
    
    async def select_instance(self, 
                            instances: List[ServiceInstance], 
                            client_info: Dict[str, Any] = None) -> LoadBalancingResult:
        """
        轮询选择服务实例
        
        Args:
            instances: 候选服务实例列表
            client_info: 客户端信息
        
        Returns:
            LoadBalancingResult: 轮询选择结果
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
        
        # 区域优先过滤 (如果配置启用)
        target_instances = healthy_instances
        if self.config.get("prefer_same_zone") and client_info and client_info.get("zone"):
            same_zone_instances = [
                instance for instance in healthy_instances 
                if instance.zone == client_info["zone"]
            ]
            if same_zone_instances:
                target_instances = same_zone_instances
        
        # 线程安全的轮询选择
        with self._lock:
            if self._counter >= self.config["reset_counter_threshold"]:
                self._counter = 0
            
            selected_index = self._counter % len(target_instances)
            selected_instance = target_instances[selected_index]
            self._counter += 1
        
        # 计算性能得分
        performance_score = self.calculate_performance_score(selected_instance, client_info)
        
        return LoadBalancingResult(
            selected_instance=selected_instance,
            algorithm_used=self.name,
            selection_time_ms=0,  # 将在基类中设置
            total_candidates=len(instances),
            healthy_candidates=len(healthy_instances),
            selection_metadata={
                "counter_value": self._counter - 1,
                "selected_index": selected_index,
                "zone_filtered": len(target_instances) != len(healthy_instances),
                "available_zones": list(set(instance.zone for instance in healthy_instances))
            },
            reason=f"轮询选择第{selected_index + 1}个实例 (总计{len(target_instances)}个)",
            performance_score=performance_score
        )
    
    def reset_counter(self):
        """重置计数器"""
        with self._lock:
            self._counter = 0
    
    def get_current_counter(self) -> int:
        """获取当前计数器值"""
        with self._lock:
            return self._counter
    
    def get_state(self) -> Dict[str, Any]:
        """获取算法状态"""
        state = super().get_state()
        state["algorithm_state"] = {
            "counter": self.get_current_counter(),
            "reset_threshold": self.config["reset_counter_threshold"]
        }
        return state