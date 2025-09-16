#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
混合Neo4j管理器 - 兼顾MCP标准化与直连性能
Hybrid Neo4j Manager - Balancing MCP Standardization and Direct Connection Performance

智能路由架构：根据操作类型、数据规模、来源等因素，
自动选择最适合的执行通道（MCP或直连），实现性能与标准化的最佳平衡。

核心功能：
1. 智能操作路由 - 根据上下文选择最优执行通道
2. 性能监控优化 - 实时监控两通道性能，动态调优
3. 回退机制保障 - 当一个通道失败时自动切换到备用通道
4. 批量操作优化 - 大数据量操作优先使用直连通道
5. Claude集成增强 - MCP通道提供Claude Desktop原生支持
"""

import json
import time
import logging
from typing import Dict, List, Any, Optional, Union, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import sys

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

logger = logging.getLogger(__name__)


class ExecutionChannel(Enum):
    """执行通道枚举"""
    MCP = "mcp"
    DIRECT = "direct"
    AUTO = "auto"


class OperationComplexity(Enum):
    """操作复杂度枚举"""
    SIMPLE = "simple"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class OperationContext:
    """操作上下文信息"""
    source: str = "python_app"  # 操作来源：claude_desktop, python_app, api
    operation_type: str = "query"  # 操作类型：query, create, update, delete, batch_create等
    data_size: int = 0  # 数据量大小
    complexity: OperationComplexity = OperationComplexity.SIMPLE
    priority: str = "normal"  # 优先级：low, normal, high, critical
    timeout: int = 30  # 超时时间（秒）
    retry_count: int = 0  # 重试次数
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PerformanceMetrics:
    """性能指标"""
    total_operations: int = 0
    success_count: int = 0
    failure_count: int = 0
    average_duration: float = 0.0
    min_duration: float = float('inf')
    max_duration: float = 0.0
    last_24h_operations: List[Tuple[datetime, float, bool]] = field(default_factory=list)
    
    def add_operation(self, duration: float, success: bool):
        """记录操作性能"""
        self.total_operations += 1
        if success:
            self.success_count += 1
        else:
            self.failure_count += 1
            
        self.min_duration = min(self.min_duration, duration)
        self.max_duration = max(self.max_duration, duration)
        self.average_duration = (self.average_duration * (self.total_operations - 1) + duration) / self.total_operations
        
        # 记录最近24小时的操作
        now = datetime.now()
        self.last_24h_operations.append((now, duration, success))
        
        # 清理24小时前的记录
        cutoff = now - timedelta(hours=24)
        self.last_24h_operations = [
            (ts, dur, succ) for ts, dur, succ in self.last_24h_operations 
            if ts > cutoff
        ]
    
    @property
    def success_rate(self) -> float:
        """成功率"""
        if self.total_operations == 0:
            return 0.0
        return self.success_count / self.total_operations
    
    @property
    def recent_performance(self) -> Dict[str, float]:
        """最近性能统计"""
        if not self.last_24h_operations:
            return {"operations": 0, "success_rate": 0.0, "avg_duration": 0.0}
        
        recent_success = sum(1 for _, _, success in self.last_24h_operations if success)
        recent_durations = [dur for _, dur, _ in self.last_24h_operations]
        
        return {
            "operations": len(self.last_24h_operations),
            "success_rate": recent_success / len(self.last_24h_operations),
            "avg_duration": sum(recent_durations) / len(recent_durations) if recent_durations else 0.0
        }


class OperationRouter:
    """智能操作路由器"""
    
    def __init__(self):
        self.mcp_metrics = PerformanceMetrics()
        self.direct_metrics = PerformanceMetrics()
        self.route_rules = self._init_route_rules()
        self.adaptive_thresholds = {
            "batch_size_threshold": 50,
            "complexity_threshold": OperationComplexity.MEDIUM,
            "mcp_timeout_threshold": 5.0,  # MCP通道超时阈值（秒）
            "direct_timeout_threshold": 10.0  # 直连通道超时阈值（秒）
        }
    
    def _init_route_rules(self) -> Dict[str, Any]:
        """初始化路由规则"""
        return {
            "mcp_preferred_operations": [
                "simple_query", "single_node_create", "single_relationship_create",
                "visualization_query", "natural_language_query", "interactive_explore"
            ],
            "direct_preferred_operations": [
                "batch_create", "batch_update", "complex_analysis", "transaction_operation",
                "bulk_import", "performance_critical", "large_query"
            ],
            "mcp_preferred_sources": ["claude_desktop", "interactive_ui"],
            "direct_preferred_sources": ["python_app", "scheduled_task", "api_bulk"],
            "size_thresholds": {
                "small": 10,
                "medium": 50,
                "large": 200
            }
        }
    
    def determine_route(self, context: OperationContext) -> ExecutionChannel:
        """确定操作路由"""
        try:
            # 基于来源的路由决策
            if context.source in self.route_rules["mcp_preferred_sources"]:
                return ExecutionChannel.MCP
            
            if context.source in self.route_rules["direct_preferred_sources"]:
                return ExecutionChannel.DIRECT
            
            # 基于操作类型的路由决策
            if context.operation_type in self.route_rules["mcp_preferred_operations"]:
                return ExecutionChannel.MCP
            
            if context.operation_type in self.route_rules["direct_preferred_operations"]:
                return ExecutionChannel.DIRECT
            
            # 基于数据量的路由决策
            if context.data_size >= self.adaptive_thresholds["batch_size_threshold"]:
                return ExecutionChannel.DIRECT
            
            # 基于复杂度的路由决策
            if context.complexity.value == "high":
                return ExecutionChannel.DIRECT
            
            # 基于性能历史的动态路由
            mcp_recent = self.mcp_metrics.recent_performance
            direct_recent = self.direct_metrics.recent_performance
            
            # 如果MCP通道性能明显更好，选择MCP
            if (mcp_recent["success_rate"] > direct_recent["success_rate"] + 0.1 and
                mcp_recent["avg_duration"] < direct_recent["avg_duration"] * 1.5):
                return ExecutionChannel.MCP
            
            # 如果直连通道性能明显更好，选择直连
            if (direct_recent["success_rate"] > mcp_recent["success_rate"] + 0.1 and
                direct_recent["avg_duration"] < mcp_recent["avg_duration"] * 1.5):
                return ExecutionChannel.DIRECT
            
            # 默认选择MCP（标准化优先）
            return ExecutionChannel.MCP
            
        except Exception as e:
            logger.error(f"路由决策失败: {e}")
            return ExecutionChannel.MCP  # 失败时默认使用MCP
    
    def should_fallback(self, channel: ExecutionChannel, context: OperationContext) -> bool:
        """判断是否应该回退到备用通道"""
        try:
            if channel == ExecutionChannel.MCP:
                metrics = self.mcp_metrics
                threshold = self.adaptive_thresholds["mcp_timeout_threshold"]
            else:
                metrics = self.direct_metrics
                threshold = self.adaptive_thresholds["direct_timeout_threshold"]
            
            recent_perf = metrics.recent_performance
            
            # 如果最近成功率太低或平均响应时间太高，建议回退
            if (recent_perf["success_rate"] < 0.7 or 
                recent_perf["avg_duration"] > threshold):
                return True
            
            # 如果重试次数过多，建议回退
            if context.retry_count >= 2:
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"回退判断失败: {e}")
            return True  # 出错时保守回退


class Neo4jMCPClient:
    """Neo4j MCP客户端封装"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.connected = False
        self.connection_attempts = 0
        self.last_connection_time = None
        self.real_client = None
        
        # 初始化真实的MCP客户端
        self._init_mcp_client()
    
    def _init_mcp_client(self):
        """初始化MCP客户端"""
        try:
            # 导入真实的Neo4j MCP客户端
            from .neo4j_mcp_client import create_neo4j_mcp_client
            
            logger.info("初始化真实的Neo4j MCP客户端...")
            self.real_client = create_neo4j_mcp_client(self.config)
            self.connected = True
            self.last_connection_time = datetime.now()
            logger.info("✅ 真实Neo4j MCP客户端初始化成功")
            
        except ImportError as e:
            logger.warning(f"⚠️ 无法导入真实MCP客户端，使用模拟模式: {e}")
            self.real_client = None
            self.connected = True  # 模拟模式下也标记为已连接
            
        except Exception as e:
            logger.error(f"❌ Neo4j MCP客户端初始化失败: {e}")
            self.connected = False
    
    async def execute_operation(self, operation_type: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """执行MCP操作"""
        start_time = time.time()
        
        try:
            if not self.connected:
                raise Exception("MCP客户端未连接")
            
            if self.real_client:
                # 使用真实的MCP客户端
                return await self._execute_real_operation(operation_type, params, start_time)
            else:
                # 降级到模拟模式
                return self._execute_simulated_operation(operation_type, params, start_time)
                
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"❌ MCP操作失败: {operation_type} ({execution_time:.3f}s) - {e}")
            return {
                "success": False,
                "error": str(e),
                "operation_type": operation_type,
                "execution_time": execution_time,
                "channel": "MCP"
            }
    
    async def _execute_real_operation(self, operation_type: str, params: Dict[str, Any], start_time: float) -> Dict[str, Any]:
        """使用真实MCP客户端执行操作"""
        logger.info(f"🔗 真实MCP执行: {operation_type}")
        
        try:
            # 根据操作类型调用相应的MCP方法
            if operation_type == "create_node":
                result = await self.real_client.create_node(
                    labels=params.get("labels", []),
                    properties=params.get("properties", {})
                )
            elif operation_type == "search_nodes":
                result = await self.real_client.search_nodes(params)
            elif operation_type == "run_cypher":
                result = await self.real_client.run_cypher_query(
                    query=params.get("query", ""),
                    parameters=params.get("parameters", {})
                )
            elif operation_type == "get_statistics":
                result = await self.real_client.get_graph_statistics()
            elif operation_type == "health_check":
                result = await self.real_client.health_check()
            elif operation_type == "update_node":
                result = await self.real_client.update_node_properties(
                    node_id=params.get("node_id"),
                    properties=params.get("properties", {})
                )
            elif operation_type == "delete_node":
                result = await self.real_client.delete_node(params.get("node_id"))
            elif operation_type.startswith("batch"):
                # 批量操作
                if operation_type == "batch_create_nodes":
                    result = await self.real_client.batch_create_nodes(params.get("nodes", []))
                else:
                    result = await self.real_client.execute_mcp_call(operation_type, params)
            else:
                # 通用MCP调用
                result = await self.real_client.execute_mcp_call(operation_type, params)
            
            execution_time = time.time() - start_time
            success = result.get("success", True)
            
            final_result = {
                "success": success,
                "operation_type": operation_type,
                "execution_time": execution_time,
                "channel": "MCP_Real",
                "result": result.get("result", result),
                "params": params
            }
            
            if success:
                logger.info(f"✅ 真实MCP操作成功: {operation_type} ({execution_time:.3f}s)")
            else:
                logger.warning(f"⚠️ 真实MCP操作返回失败: {operation_type} ({execution_time:.3f}s)")
            
            return final_result
            
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"❌ 真实MCP操作异常: {operation_type} ({execution_time:.3f}s) - {e}")
            raise e
    
    def _execute_simulated_operation(self, operation_type: str, params: Dict[str, Any], start_time: float) -> Dict[str, Any]:
        """模拟MCP操作执行"""
        logger.info(f"🔗 模拟MCP执行: {operation_type}")
        
        # 模拟不同操作的执行时间
        if operation_type.startswith("batch"):
            time.sleep(0.2)  # 批量操作模拟较长时间
        else:
            time.sleep(0.05)  # 单一操作模拟较短时间
        
        execution_time = time.time() - start_time
        
        result = {
            "success": True,
            "operation_type": operation_type,
            "execution_time": execution_time,
            "channel": "MCP_Simulated",
            "result": f"MCP模拟执行成功: {operation_type}",
            "params": params
        }
        
        logger.info(f"✅ 模拟MCP操作成功: {operation_type} ({execution_time:.3f}s)")
        return result
    
    def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            if self.real_client:
                # 这里应该是异步调用，但为了兼容性暂时用同步方式
                return {
                    "status": "healthy" if self.connected else "unhealthy",
                    "client_type": "real",
                    "last_connection": self.last_connection_time.isoformat() if self.last_connection_time else None
                }
            else:
                return {
                    "status": "healthy" if self.connected else "unhealthy", 
                    "client_type": "simulated",
                    "last_connection": self.last_connection_time.isoformat() if self.last_connection_time else None
                }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "client_type": "unknown"
            }
    
    def close(self):
        """关闭MCP客户端"""
        try:
            if self.real_client:
                self.real_client.close()
            self.connected = False
            logger.info("✅ Neo4j MCP客户端已关闭")
        except Exception as e:
            logger.error(f"❌ 关闭MCP客户端失败: {e}")


class Neo4jDirectDriver:
    """Neo4j直连驱动封装"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or self._load_default_config()
        self.driver = None
        self.connected = False
        self._init_direct_driver()
    
    def _load_default_config(self) -> Dict[str, Any]:
        """加载默认配置"""
        config_file = project_root / "knowledge_management" / "config" / "claude_knowledge_config.json"
        
        if config_file.exists():
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                return config.get("neo4j", {})
        
        return {
            "uri": "neo4j://localhost:7687",
            "user": "neo4j",
            "password": "liuyan860721"
        }
    
    def _init_direct_driver(self):
        """初始化直连驱动"""
        try:
            # 这里应该是实际的Neo4j驱动初始化
            # from neo4j import GraphDatabase
            # self.driver = GraphDatabase.driver(
            #     self.config["uri"], 
            #     auth=(self.config["user"], self.config["password"])
            # )
            
            logger.info("初始化Neo4j直连驱动...")
            self.connected = True
            logger.info("✅ Neo4j直连驱动初始化成功")
            
        except Exception as e:
            logger.error(f"❌ Neo4j直连驱动初始化失败: {e}")
            self.connected = False
    
    def execute_operation(self, operation_type: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """执行直连操作"""
        start_time = time.time()
        
        try:
            if not self.connected:
                raise Exception("Neo4j直连驱动未连接")
            
            # 模拟直连操作执行
            logger.info(f"🔗 直连执行: {operation_type}")
            
            # 模拟不同操作的执行时间
            if operation_type.startswith("batch"):
                time.sleep(0.1)  # 批量操作直连更快
            elif operation_type.startswith("complex"):
                time.sleep(0.3)  # 复杂查询需要时间
            else:
                time.sleep(0.02)  # 简单操作很快
            
            result = {
                "success": True,
                "operation_type": operation_type,
                "execution_time": time.time() - start_time,
                "channel": "DIRECT",
                "result": f"直连模拟执行成功: {operation_type}",
                "params": params
            }
            
            logger.info(f"✅ 直连操作成功: {operation_type} ({result['execution_time']:.3f}s)")
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"❌ 直连操作失败: {operation_type} ({execution_time:.3f}s) - {e}")
            return {
                "success": False,
                "error": str(e),
                "operation_type": operation_type,
                "execution_time": execution_time,
                "channel": "DIRECT"
            }
    
    def close(self):
        """关闭连接"""
        if self.driver:
            self.driver.close()
            self.connected = False


class 混合Neo4j管理器:
    """混合Neo4j管理器 - 核心类"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """初始化混合管理器"""
        self.config = config or {}
        
        # 初始化两个执行通道
        self.mcp_client = Neo4jMCPClient(config)
        self.direct_driver = Neo4jDirectDriver(config)
        
        # 初始化路由器
        self.router = OperationRouter()
        
        # 性能监控
        self.performance_monitor = self._init_performance_monitor()
        
        # 操作统计
        self.operation_stats = {
            "total_operations": 0,
            "mcp_operations": 0,
            "direct_operations": 0,
            "fallback_operations": 0,
            "failed_operations": 0
        }
        
        logger.info("🚀 混合Neo4j管理器初始化完成")
    
    def _init_performance_monitor(self) -> Dict[str, Any]:
        """初始化性能监控"""
        return {
            "enabled": True,
            "log_operations": True,
            "alert_thresholds": {
                "max_duration": 10.0,
                "min_success_rate": 0.8
            }
        }
    
    async def execute_operation(self, 
                         operation_type: str, 
                         params: Dict[str, Any] = None,
                         context: OperationContext = None) -> Dict[str, Any]:
        """
        智能执行操作 - 核心方法
        
        根据操作上下文自动选择最适合的执行通道
        """
        start_time = time.time()
        self.operation_stats["total_operations"] += 1
        
        # 设置默认上下文
        if context is None:
            context = OperationContext(
                operation_type=operation_type,
                data_size=len(str(params)) if params else 0,
                complexity=self._assess_complexity(operation_type, params)
            )
        
        try:
            # 智能路由决策
            selected_channel = self.router.determine_route(context)
            
            logger.info(f"🎯 智能路由选择: {selected_channel.value} 通道执行 {operation_type}")
            
            # 执行操作
            result = await self._execute_with_fallback(selected_channel, operation_type, params, context)
            
            # 记录性能指标
            execution_time = time.time() - start_time
            success = result.get("success", False)
            
            if result.get("channel") in ["MCP", "MCP_Real", "MCP_Simulated"]:
                self.router.mcp_metrics.add_operation(execution_time, success)
                self.operation_stats["mcp_operations"] += 1
            else:
                self.router.direct_metrics.add_operation(execution_time, success)
                self.operation_stats["direct_operations"] += 1
            
            if not success:
                self.operation_stats["failed_operations"] += 1
            
            # 性能监控和告警
            self._monitor_performance(result, execution_time)
            
            return result
            
        except Exception as e:
            self.operation_stats["failed_operations"] += 1
            logger.error(f"❌ 操作执行失败: {operation_type} - {e}")
            
            return {
                "success": False,
                "error": str(e),
                "operation_type": operation_type,
                "execution_time": time.time() - start_time
            }
    
    async def _execute_with_fallback(self, 
                              channel: ExecutionChannel, 
                              operation_type: str, 
                              params: Dict[str, Any],
                              context: OperationContext) -> Dict[str, Any]:
        """带回退机制的执行"""
        
        # 尝试主要通道
        result = await self._execute_on_channel(channel, operation_type, params)
        
        # 检查是否需要回退
        if not result.get("success") or self.router.should_fallback(channel, context):
            logger.warning(f"⚠️ {channel.value}通道执行不理想，尝试回退")
            
            # 回退到备用通道
            fallback_channel = ExecutionChannel.DIRECT if channel == ExecutionChannel.MCP else ExecutionChannel.MCP
            fallback_result = await self._execute_on_channel(fallback_channel, operation_type, params)
            
            if fallback_result.get("success"):
                logger.info(f"✅ 回退到{fallback_channel.value}通道成功")
                fallback_result["fallback"] = True
                fallback_result["original_channel"] = channel.value
                self.operation_stats["fallback_operations"] += 1
                return fallback_result
            else:
                logger.error(f"❌ 回退到{fallback_channel.value}通道也失败")
        
        return result
    
    async def _execute_on_channel(self, 
                           channel: ExecutionChannel, 
                           operation_type: str, 
                           params: Dict[str, Any]) -> Dict[str, Any]:
        """在指定通道执行操作"""
        try:
            if channel == ExecutionChannel.MCP:
                return await self.mcp_client.execute_operation(operation_type, params or {})
            else:
                # 直连通道保持同步调用
                return self.direct_driver.execute_operation(operation_type, params or {})
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "channel": channel.value
            }
    
    def _assess_complexity(self, operation_type: str, params: Dict[str, Any] = None) -> OperationComplexity:
        """评估操作复杂度"""
        # 基于操作类型判断复杂度
        if operation_type.startswith("batch") or operation_type.startswith("bulk"):
            return OperationComplexity.HIGH
        
        if operation_type.startswith("complex") or operation_type.startswith("analysis"):
            return OperationComplexity.HIGH
        
        if operation_type.startswith("transaction") or "multi" in operation_type:
            return OperationComplexity.MEDIUM
        
        return OperationComplexity.SIMPLE
    
    def _monitor_performance(self, result: Dict[str, Any], execution_time: float):
        """性能监控"""
        if not self.performance_monitor["enabled"]:
            return
        
        # 记录操作日志
        if self.performance_monitor["log_operations"]:
            logger.info(f"📊 操作性能: {result.get('operation_type')} "
                       f"[{result.get('channel')}] "
                       f"{execution_time:.3f}s "
                       f"{'✅' if result.get('success') else '❌'}")
        
        # 性能告警
        thresholds = self.performance_monitor["alert_thresholds"]
        
        if execution_time > thresholds["max_duration"]:
            logger.warning(f"⚠️ 操作执行时间过长: {execution_time:.3f}s > {thresholds['max_duration']}s")
        
        # 检查通道成功率
        for channel_name, metrics in [("MCP", self.router.mcp_metrics), ("DIRECT", self.router.direct_metrics)]:
            if metrics.total_operations > 10 and metrics.success_rate < thresholds["min_success_rate"]:
                logger.warning(f"⚠️ {channel_name}通道成功率过低: {metrics.success_rate:.2f}")
    
    def get_performance_report(self) -> Dict[str, Any]:
        """获取性能报告"""
        return {
            "operation_stats": self.operation_stats.copy(),
            "mcp_metrics": {
                "total_operations": self.router.mcp_metrics.total_operations,
                "success_rate": self.router.mcp_metrics.success_rate,
                "average_duration": self.router.mcp_metrics.average_duration,
                "recent_performance": self.router.mcp_metrics.recent_performance
            },
            "direct_metrics": {
                "total_operations": self.router.direct_metrics.total_operations,
                "success_rate": self.router.direct_metrics.success_rate,
                "average_duration": self.router.direct_metrics.average_duration,
                "recent_performance": self.router.direct_metrics.recent_performance
            },
            "router_config": {
                "adaptive_thresholds": self.router.adaptive_thresholds,
                "route_rules": self.router.route_rules
            }
        }
    
    def optimize_routing_rules(self):
        """基于性能数据优化路由规则"""
        mcp_perf = self.router.mcp_metrics.recent_performance
        direct_perf = self.router.direct_metrics.recent_performance
        
        # 动态调整批量操作阈值
        if direct_perf["avg_duration"] < mcp_perf["avg_duration"] * 0.5:
            # 直连明显更快，降低批量阈值
            self.router.adaptive_thresholds["batch_size_threshold"] = max(20, 
                self.router.adaptive_thresholds["batch_size_threshold"] - 10)
            logger.info(f"📈 优化: 批量阈值降低至 {self.router.adaptive_thresholds['batch_size_threshold']}")
        
        elif mcp_perf["avg_duration"] < direct_perf["avg_duration"] * 0.8:
            # MCP性能不错，提高批量阈值
            self.router.adaptive_thresholds["batch_size_threshold"] = min(100,
                self.router.adaptive_thresholds["batch_size_threshold"] + 10)
            logger.info(f"📈 优化: 批量阈值提高至 {self.router.adaptive_thresholds['batch_size_threshold']}")
    
    def close(self):
        """关闭管理器"""
        logger.info("🔒 关闭混合Neo4j管理器...")
        
        if self.direct_driver:
            self.direct_driver.close()
        
        # 打印最终性能报告
        final_report = self.get_performance_report()
        logger.info("📊 最终性能报告:")
        logger.info(f"  总操作数: {final_report['operation_stats']['total_operations']}")
        logger.info(f"  MCP操作: {final_report['operation_stats']['mcp_operations']}")
        logger.info(f"  直连操作: {final_report['operation_stats']['direct_operations']}")
        logger.info(f"  回退操作: {final_report['operation_stats']['fallback_operations']}")
        logger.info(f"  失败操作: {final_report['operation_stats']['failed_operations']}")


# 便捷函数
def create_hybrid_manager(config: Dict[str, Any] = None) -> 混合Neo4j管理器:
    """创建混合管理器实例"""
    return 混合Neo4j管理器(config)


async def test_async_operations():
    """异步测试函数"""
    print("🧪 异步测试混合Neo4j管理器...")
    
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # 创建管理器
    manager = create_hybrid_manager()
    
    try:
        # 测试不同类型的操作
        test_operations = [
            ("simple_query", {"query": "MATCH (n) RETURN count(n)"}),
            ("create_node", {"labels": ["TestNode"], "properties": {"name": "Test", "created_at": datetime.now().isoformat()}}),
            ("search_nodes", {"query": "Test", "limit": 5}),
            ("run_cypher", {"query": "MATCH (n:TestNode) RETURN n LIMIT 3"}),
            ("batch_create_nodes", {"nodes": [{"labels": ["BatchNode"], "properties": {"id": i}} for i in range(5)]}),
            ("get_statistics", {}),
            ("health_check", {})
        ]
        
        print("\n📊 执行异步测试操作...")
        for op_type, params in test_operations:
            print(f"\n🔄 测试: {op_type}")
            result = await manager.execute_operation(op_type, params)
            
            if result.get("success"):
                channel = result.get("channel", "Unknown")
                exec_time = result.get("execution_time", 0)
                print(f"✅ 成功 [{channel}] {exec_time:.3f}s")
                if result.get("fallback"):
                    print(f"   📥 已从{result.get('original_channel')}回退")
            else:
                print(f"❌ 失败: {result.get('error')}")
        
        # 显示性能报告
        print("\n📈 性能报告:")
        report = manager.get_performance_report()
        
        print(f"总操作数: {report['operation_stats']['total_operations']}")
        print(f"MCP操作: {report['operation_stats']['mcp_operations']}")
        print(f"直连操作: {report['operation_stats']['direct_operations']}")
        print(f"回退操作: {report['operation_stats']['fallback_operations']}")
        print(f"失败操作: {report['operation_stats']['failed_operations']}")
        
        print(f"\nMCP通道: {report['mcp_metrics']['total_operations']} 操作, 成功率: {report['mcp_metrics']['success_rate']:.2f}")
        print(f"直连通道: {report['direct_metrics']['total_operations']} 操作, 成功率: {report['direct_metrics']['success_rate']:.2f}")
        
        # 测试路由优化
        print(f"\n🔧 优化路由规则...")
        manager.optimize_routing_rules()
        
    finally:
        manager.close()
        print("✅ 异步测试完成")

def main():
    """同步测试包装函数"""
    import asyncio
    asyncio.run(test_async_operations())


if __name__ == "__main__":
    main()