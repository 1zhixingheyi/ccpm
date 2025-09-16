#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
终端Claude架构优化器
Terminal Claude Architecture Optimizer

专门针对终端版Claude的使用模式进行知识管理系统优化，提供CLI友好的接口和性能优化。

主要优化点:
1. CLI工作流集成 - 与终端开发流程深度集成
2. 批量操作优化 - 针对命令行批量处理场景优化
3. 性能优先路由 - 优先选择高性能的直连通道
4. 脚本化接口 - 提供易于脚本调用的简化接口
5. 实时反馈机制 - 适应终端输出的进度反馈
"""

import asyncio
import json
import logging
import time
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from pathlib import Path
import sys

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from knowledge_management.integration.hybrid_integration_bridge import get_hybrid_bridge

logger = logging.getLogger(__name__)

class TerminalClaudeOptimizer:
    """终端Claude架构优化器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """初始化优化器"""
        self.config = config or self._get_terminal_optimized_config()
        self.bridge = None
        self.performance_cache = {}
        
    def _get_terminal_optimized_config(self) -> Dict[str, Any]:
        """获取终端优化配置"""
        return {
            "neo4j": {
                "uri": "neo4j://localhost:7687",
                "user": "neo4j",
                "password": "liuyan860721"
            },
            "terminal_optimizations": {
                # 终端Claude优先使用直连（性能优先）
                "prefer_direct_connection": True,
                # 批量操作阈值降低（终端更多批量操作）
                "batch_threshold": 5,
                # 进度反馈间隔（适应终端输出）
                "progress_interval": 2,
                # 超时设置更严格（CLI用户期望快速响应）
                "timeout_strict_mode": True,
                # 缓存策略（终端操作重复性高）
                "aggressive_caching": True
            },
            "routing_optimization": {
                # 终端Claude路由策略调整
                "terminal_claude_sources": ["terminal_claude", "cli_app", "script_mode"],
                "direct_preferred_ratio": 0.8,  # 80%操作优先直连
                "mcp_fallback_only": True  # MCP仅作为fallback
            }
        }
    
    async def initialize_optimized_bridge(self) -> bool:
        """初始化优化的桥接器"""
        try:
            logger.info("🚀 初始化终端Claude优化桥接器...")
            
            # 获取混合桥接器
            self.bridge = get_hybrid_bridge(self.config)
            
            # 应用终端优化配置
            await self._apply_terminal_optimizations()
            
            logger.info("✅ 终端Claude优化桥接器初始化成功")
            return True
            
        except Exception as e:
            logger.error(f"❌ 优化桥接器初始化失败: {e}")
            return False
    
    async def _apply_terminal_optimizations(self):
        """应用终端优化设置"""
        if not self.bridge:
            return
        
        # 初始化桥接器
        if not await self.bridge.initialize():
            raise Exception("桥接器初始化失败")
        
        # 获取混合管理器并调整路由规则
        hybrid_manager = self.bridge.hybrid_manager
        if hybrid_manager and hasattr(hybrid_manager, 'router'):
            # 调整路由规则以优先直连
            if hasattr(hybrid_manager.router, 'route_rules'):
                hybrid_manager.router.route_rules["direct_preferred_sources"].extend([
                    "terminal_claude", "cli_app", "script_mode"
                ])
                
                # 降低MCP优先级
                hybrid_manager.router.route_rules["mcp_preferred_operations"] = [
                    "health_check"  # 仅保留健康检查
                ]
            
            # 调整阈值
            if hasattr(hybrid_manager.router, 'adaptive_thresholds'):
                hybrid_manager.router.adaptive_thresholds["batch_size_threshold"] = 5
                hybrid_manager.router.adaptive_thresholds["mcp_timeout_threshold"] = 3.0
    
    async def optimized_knowledge_store(self, knowledge_data: Dict[str, Any], 
                                       show_progress: bool = True) -> bool:
        """优化的知识存储（适应终端输出）"""
        if not self.bridge:
            await self.initialize_optimized_bridge()
        
        start_time = time.time()
        
        if show_progress:
            print("📝 正在存储知识到Neo4j...")
        
        try:
            # 使用强制直连模式（终端Claude性能优先）
            result = await self.bridge.force_channel_operation(
                "create_node",
                {
                    "labels": ["DevelopmentKnowledge"],
                    "properties": {
                        **knowledge_data,
                        "source": "terminal_claude",
                        "optimized": True,
                        "created_at": datetime.now().isoformat()
                    }
                },
                "direct"
            )
            
            execution_time = time.time() - start_time
            
            if show_progress:
                if result.get("success"):
                    print(f"✅ 知识存储成功 ({execution_time:.2f}s, 通道: {result.get('channel', 'direct')})")
                else:
                    print(f"❌ 知识存储失败: {result.get('error')}")
            
            return result.get("success", False)
            
        except Exception as e:
            if show_progress:
                print(f"❌ 存储异常: {e}")
            return False
    
    async def optimized_batch_store(self, knowledge_list: List[Dict[str, Any]], 
                                   show_progress: bool = True) -> int:
        """优化的批量存储（终端友好进度显示）"""
        if not self.bridge:
            await self.initialize_optimized_bridge()
        
        total = len(knowledge_list)
        stored = 0
        
        if show_progress:
            print(f"📦 开始批量存储 {total} 个知识项...")
        
        # 分批处理（终端Claude适合小批量）
        batch_size = self.config["terminal_optimizations"]["batch_threshold"]
        
        for i in range(0, total, batch_size):
            batch = knowledge_list[i:i + batch_size]
            current_batch = i // batch_size + 1
            total_batches = (total + batch_size - 1) // batch_size
            
            if show_progress:
                print(f"  ⏳ 处理批次 {current_batch}/{total_batches} ({len(batch)} 项)...")
            
            try:
                # 强制使用直连进行批量操作
                batch_result = await self.bridge.force_channel_operation(
                    "batch_create_nodes",
                    {
                        "nodes": [
                            {
                                "labels": ["DevelopmentKnowledge"],
                                "properties": {
                                    **item,
                                    "source": "terminal_claude_batch",
                                    "batch_id": f"batch_{current_batch}",
                                    "optimized": True
                                }
                            }
                            for item in batch
                        ]
                    },
                    "direct"
                )
                
                if batch_result.get("success"):
                    stored += len(batch)
                    if show_progress:
                        print(f"    ✅ 批次 {current_batch} 存储成功 ({len(batch)} 项)")
                else:
                    if show_progress:
                        print(f"    ❌ 批次 {current_batch} 存储失败: {batch_result.get('error')}")
                
            except Exception as e:
                if show_progress:
                    print(f"    ❌ 批次 {current_batch} 异常: {e}")
        
        if show_progress:
            print(f"🎉 批量存储完成: {stored}/{total} 项成功")
        
        return stored
    
    async def optimized_search(self, query: str, limit: int = 10, 
                             show_progress: bool = True) -> List[Dict[str, Any]]:
        """优化的搜索（缓存 + 快速响应）"""
        if not self.bridge:
            await self.initialize_optimized_bridge()
        
        # 检查缓存
        cache_key = f"search_{hash(query)}_{limit}"
        if self.config["terminal_optimizations"]["aggressive_caching"]:
            cached_result = self.performance_cache.get(cache_key)
            if cached_result:
                if show_progress:
                    print(f"🎯 缓存命中: 找到 {len(cached_result)} 个结果")
                return cached_result
        
        if show_progress:
            print(f"🔍 搜索知识: '{query}'...")
        
        start_time = time.time()
        
        try:
            # 使用直连进行搜索（性能优先）
            result = await self.bridge.force_channel_operation(
                "search_nodes",
                {"query": query, "limit": limit},
                "direct"
            )
            
            execution_time = time.time() - start_time
            
            if result.get("success"):
                search_results = result.get("result", [])
                
                # 处理搜索结果格式
                if isinstance(search_results, str):
                    # 如果结果是字符串，说明返回格式有问题，尝试解析
                    formatted_results = [{
                        "title": "搜索结果",
                        "content": search_results,
                        "knowledge_type": "search_result",
                        "confidence": 0.5
                    }]
                elif isinstance(search_results, list):
                    formatted_results = []
                    for item in search_results:
                        if isinstance(item, dict):
                            formatted_results.append(item)
                        else:
                            # 转换其他格式到标准格式
                            formatted_results.append({
                                "title": "结果项",
                                "content": str(item),
                                "knowledge_type": "converted",
                                "confidence": 0.3
                            })
                else:
                    formatted_results = []
                
                # 缓存结果
                if self.config["terminal_optimizations"]["aggressive_caching"]:
                    self.performance_cache[cache_key] = formatted_results
                
                if show_progress:
                    print(f"✅ 搜索完成: 找到 {len(formatted_results)} 个结果 ({execution_time:.2f}s)")
                
                return formatted_results
            else:
                if show_progress:
                    print(f"❌ 搜索失败: {result.get('error')}")
                return []
                
        except Exception as e:
            if show_progress:
                print(f"❌ 搜索异常: {e}")
            return []
    
    async def get_terminal_performance_report(self) -> Dict[str, Any]:
        """获取终端优化性能报告"""
        if not self.bridge:
            return {"error": "桥接器未初始化"}
        
        # 获取基础性能报告
        base_report = await self.bridge.get_hybrid_performance_report()
        
        # 添加终端优化指标
        terminal_metrics = {
            "terminal_optimizations_active": True,
            "cache_hit_count": len(self.performance_cache),
            "direct_connection_priority": True,
            "batch_size_optimized": self.config["terminal_optimizations"]["batch_threshold"],
            "cli_friendly_features": {
                "progress_feedback": True,
                "error_formatting": True,
                "performance_display": True
            }
        }
        
        # 合并报告
        base_report["terminal_claude_metrics"] = terminal_metrics
        
        return base_report
    
    def clear_cache(self):
        """清理缓存"""
        cache_size = len(self.performance_cache)
        self.performance_cache.clear()
        print(f"🧹 缓存已清理 ({cache_size} 项)")
    
    def close(self):
        """关闭优化器"""
        if self.bridge:
            self.bridge.close()
        
        logger.info("🔒 终端Claude优化器已关闭")

# 便捷函数
_global_optimizer = None

def get_terminal_optimizer(config: Dict[str, Any] = None) -> TerminalClaudeOptimizer:
    """获取全局终端优化器实例"""
    global _global_optimizer
    
    if _global_optimizer is None:
        _global_optimizer = TerminalClaudeOptimizer(config)
    
    return _global_optimizer

def close_terminal_optimizer():
    """关闭全局终端优化器"""
    global _global_optimizer
    
    if _global_optimizer:
        _global_optimizer.close()
        _global_optimizer = None

# CLI友好接口
async def cli_store_knowledge(knowledge_data: Dict[str, Any]) -> bool:
    """CLI友好的知识存储接口"""
    optimizer = get_terminal_optimizer()
    return await optimizer.optimized_knowledge_store(knowledge_data, show_progress=True)

async def cli_search_knowledge(query: str, limit: int = 10) -> List[Dict[str, Any]]:
    """CLI友好的知识搜索接口"""
    optimizer = get_terminal_optimizer()
    return await optimizer.optimized_search(query, limit, show_progress=True)

async def cli_batch_store(knowledge_list: List[Dict[str, Any]]) -> int:
    """CLI友好的批量存储接口"""
    optimizer = get_terminal_optimizer()
    return await optimizer.optimized_batch_store(knowledge_list, show_progress=True)

# 测试和演示
async def test_terminal_optimization():
    """测试终端优化"""
    print("🧪 测试终端Claude架构优化...")
    
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    optimizer = get_terminal_optimizer()
    
    try:
        # 初始化优化器
        print("🚀 初始化终端优化器...")
        if await optimizer.initialize_optimized_bridge():
            print("✅ 初始化成功")
        else:
            print("❌ 初始化失败")
            return
        
        # 测试单个知识存储
        print("\n📝 测试优化的知识存储...")
        test_knowledge = {
            "knowledge_id": "terminal_test_001",
            "knowledge_type": "terminal_optimization",
            "title": "终端Claude优化测试",
            "content": "这是终端Claude架构优化的测试知识",
            "confidence": 0.95,
            "tags": ["terminal", "optimization", "test"]
        }
        
        success = await optimizer.optimized_knowledge_store(test_knowledge)
        print(f"存储结果: {'✅ 成功' if success else '❌ 失败'}")
        
        # 测试批量存储
        print("\n📦 测试优化的批量存储...")
        batch_knowledge = [
            {
                "knowledge_id": f"terminal_batch_{i}",
                "knowledge_type": "batch_test",
                "title": f"终端批量测试 {i}",
                "content": f"这是第 {i} 个终端批量测试知识",
                "confidence": 0.8
            }
            for i in range(1, 8)  # 7个项目，测试分批
        ]
        
        stored_count = await optimizer.optimized_batch_store(batch_knowledge)
        print(f"批量存储结果: {stored_count} 个项目")
        
        # 测试优化搜索
        print("\n🔍 测试优化的搜索...")
        search_results = await optimizer.optimized_search("终端优化", limit=5)
        print(f"搜索结果: {len(search_results)} 个项目")
        
        # 再次搜索测试缓存
        print("\n🎯 测试缓存机制...")
        cached_results = await optimizer.optimized_search("终端优化", limit=5)
        print(f"缓存搜索结果: {len(cached_results)} 个项目")
        
        # 性能报告
        print("\n📊 终端优化性能报告:")
        report = await optimizer.get_terminal_performance_report()
        
        if "terminal_claude_metrics" in report:
            metrics = report["terminal_claude_metrics"]
            print(f"  终端优化: {'✅ 启用' if metrics['terminal_optimizations_active'] else '❌ 禁用'}")
            print(f"  缓存项目: {metrics['cache_hit_count']} 项")
            print(f"  直连优先: {'✅ 启用' if metrics['direct_connection_priority'] else '❌ 禁用'}")
            print(f"  批量大小: {metrics['batch_size_optimized']} 项")
        
        # 清理缓存测试
        print("\n🧹 测试缓存清理...")
        optimizer.clear_cache()
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
    
    finally:
        close_terminal_optimizer()
        print("✅ 测试完成")

if __name__ == "__main__":
    asyncio.run(test_terminal_optimization())