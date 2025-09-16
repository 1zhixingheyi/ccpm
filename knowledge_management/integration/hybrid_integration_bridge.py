#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
混合架构集成桥接器
Hybrid Architecture Integration Bridge

将混合Neo4j管理器集成到现有知识管理系统中，提供统一的接口和向后兼容性。

主要功能:
1. 无缝集成 - 替换现有的直连Neo4j为混合架构
2. 向后兼容 - 保持所有现有接口不变
3. 性能优化 - 智能路由和回退机制
4. 监控报告 - 实时性能监控和优化建议
5. 简单迁移 - 一键替换现有实现
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from pathlib import Path
import sys

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from knowledge_management.integration.混合Neo4j管理器 import create_hybrid_manager, OperationContext

logger = logging.getLogger(__name__)

class HybridIntegrationBridge:
    """混合架构集成桥接器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """初始化桥接器"""
        self.config = config or self._load_config()
        self.hybrid_manager = None
        self.initialized = False
        self.operation_count = 0
        
    def _load_config(self) -> Dict[str, Any]:
        """加载配置"""
        config_file = project_root / "knowledge_management" / "config" / "claude_knowledge_config.json"
        
        try:
            if config_file.exists():
                with open(config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"加载配置失败，使用默认配置: {e}")
        
        return {
            "neo4j": {
                "uri": "neo4j://localhost:7687",
                "user": "neo4j",
                "password": "liuyan860721"
            }
        }
    
    async def initialize(self) -> bool:
        """初始化混合管理器"""
        try:
            if self.initialized:
                return True
            
            logger.info("🚀 初始化混合架构集成桥接器...")
            self.hybrid_manager = create_hybrid_manager(self.config)
            self.initialized = True
            
            logger.info("✅ 混合架构集成桥接器初始化成功")
            return True
            
        except Exception as e:
            logger.error(f"❌ 初始化失败: {e}")
            return False
    
    # ==================== 兼容现有接口 ====================
    
    async def store_knowledge_to_neo4j(self, knowledge_data: Dict[str, Any]) -> bool:
        """存储知识到Neo4j（兼容接口）"""
        if not await self.initialize():
            return False
        
        try:
            params = {
                "labels": ["DevelopmentKnowledge"],
                "properties": {
                    "knowledge_id": knowledge_data.get("knowledge_id"),
                    "knowledge_type": knowledge_data.get("knowledge_type"),
                    "title": knowledge_data.get("title"),
                    "content": knowledge_data.get("content", "")[:1000],
                    "confidence": knowledge_data.get("confidence", 0.5),
                    "source": knowledge_data.get("source", "unknown"),
                    "created_at": knowledge_data.get("created_at", datetime.now().isoformat()),
                    "tags": json.dumps(knowledge_data.get("tags", [])),
                    "context": json.dumps(knowledge_data.get("context", {}))
                }
            }
            
            result = await self.hybrid_manager.execute_operation("create_node", params)
            self.operation_count += 1
            
            return result.get("success", False)
            
        except Exception as e:
            logger.error(f"存储知识失败: {e}")
            return False
    
    async def search_similar_knowledge(self, query: str, knowledge_type: str = None, limit: int = 10) -> List[Dict[str, Any]]:
        """搜索相似知识（兼容接口）"""
        if not await self.initialize():
            return []
        
        try:
            params = {
                "query": query,
                "limit": limit
            }
            
            if knowledge_type:
                params["knowledge_type"] = knowledge_type
            
            result = await self.hybrid_manager.execute_operation("search_nodes", params)
            self.operation_count += 1
            
            if result.get("success"):
                # 格式化结果为兼容格式
                return self._format_search_results(result.get("result", []))
            
            return []
            
        except Exception as e:
            logger.error(f"搜索知识失败: {e}")
            return []
    
    async def batch_store_knowledge(self, knowledge_list: List[Dict[str, Any]]) -> int:
        """批量存储知识（兼容接口）"""
        if not await self.initialize():
            return 0
        
        try:
            # 转换为批量创建格式
            nodes = []
            for knowledge in knowledge_list:
                nodes.append({
                    "labels": ["DevelopmentKnowledge"],
                    "properties": {
                        "knowledge_id": knowledge.get("knowledge_id"),
                        "knowledge_type": knowledge.get("knowledge_type"),
                        "title": knowledge.get("title"),
                        "content": knowledge.get("content", "")[:1000],
                        "confidence": knowledge.get("confidence", 0.5),
                        "source": knowledge.get("source", "unknown"),
                        "created_at": knowledge.get("created_at", datetime.now().isoformat()),
                        "tags": json.dumps(knowledge.get("tags", [])),
                        "context": json.dumps(knowledge.get("context", {}))
                    }
                })
            
            params = {"nodes": nodes}
            result = await self.hybrid_manager.execute_operation("batch_create_nodes", params)
            self.operation_count += 1
            
            if result.get("success"):
                return len(nodes)
            
            return 0
            
        except Exception as e:
            logger.error(f"批量存储失败: {e}")
            return 0
    
    async def get_graph_statistics(self) -> Dict[str, Any]:
        """获取图统计（兼容接口）"""
        if not await self.initialize():
            return {}
        
        try:
            result = await self.hybrid_manager.execute_operation("get_statistics", {})
            self.operation_count += 1
            
            if result.get("success"):
                stats_data = result.get("result", {})
                
                # 格式化为兼容格式
                return {
                    "total_knowledge_nodes": stats_data.get("statistics", {}).get("node_count", {}).get("count", 0),
                    "knowledge_types": {},
                    "total_relationships": stats_data.get("statistics", {}).get("relationship_count", {}).get("count", 0),
                    "last_updated": datetime.now().isoformat(),
                    "hybrid_stats": {
                        "channel_used": result.get("channel"),
                        "execution_time": result.get("execution_time")
                    }
                }
            
            return {}
            
        except Exception as e:
            logger.error(f"获取统计失败: {e}")
            return {}
    
    async def run_cypher_query(self, query: str, parameters: Dict[str, Any] = None) -> Dict[str, Any]:
        """执行Cypher查询（兼容接口）"""
        if not await self.initialize():
            return {"success": False, "error": "未初始化"}
        
        try:
            params = {
                "query": query,
                "parameters": parameters or {}
            }
            
            result = await self.hybrid_manager.execute_operation("run_cypher", params)
            self.operation_count += 1
            
            return {
                "success": result.get("success", False),
                "result": result.get("result"),
                "channel": result.get("channel"),
                "execution_time": result.get("execution_time")
            }
            
        except Exception as e:
            logger.error(f"Cypher查询失败: {e}")
            return {"success": False, "error": str(e)}
    
    # ==================== 新增功能 ====================
    
    async def get_hybrid_performance_report(self) -> Dict[str, Any]:
        """获取混合架构性能报告"""
        if not self.hybrid_manager:
            return {"error": "管理器未初始化"}
        
        report = self.hybrid_manager.get_performance_report()
        report["bridge_operation_count"] = self.operation_count
        
        return report
    
    async def optimize_hybrid_routing(self) -> Dict[str, Any]:
        """优化混合路由"""
        if not self.hybrid_manager:
            return {"error": "管理器未初始化"}
        
        try:
            self.hybrid_manager.optimize_routing_rules()
            return {
                "success": True,
                "message": "路由规则已优化",
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def force_channel_operation(self, operation_type: str, params: Dict[str, Any], channel: str) -> Dict[str, Any]:
        """强制使用指定通道执行操作"""
        if not await self.initialize():
            return {"success": False, "error": "未初始化"}
        
        try:
            from knowledge_management.integration.混合Neo4j管理器 import ExecutionChannel, OperationContext
            
            # 创建指定通道的上下文
            if channel.lower() == "mcp":
                forced_channel = ExecutionChannel.MCP
            else:
                forced_channel = ExecutionChannel.DIRECT
            
            context = OperationContext(
                source="forced_test",
                operation_type=operation_type
            )
            
            # 直接调用指定通道
            if forced_channel == ExecutionChannel.MCP:
                result = await self.hybrid_manager.mcp_client.execute_operation(operation_type, params)
            else:
                result = self.hybrid_manager.direct_driver.execute_operation(operation_type, params)
            
            self.operation_count += 1
            return result
            
        except Exception as e:
            logger.error(f"强制通道操作失败: {e}")
            return {"success": False, "error": str(e)}
    
    def _format_search_results(self, raw_results: Any) -> List[Dict[str, Any]]:
        """格式化搜索结果为兼容格式"""
        formatted_results = []
        
        try:
            if isinstance(raw_results, list):
                for item in raw_results:
                    formatted_results.append({
                        "knowledge_id": item.get("knowledge_id", ""),
                        "knowledge_type": item.get("knowledge_type", ""),
                        "title": item.get("title", ""),
                        "content": item.get("content", ""),
                        "confidence": item.get("confidence", 0.0),
                        "created_at": item.get("created_at", "")
                    })
        except Exception as e:
            logger.error(f"格式化搜索结果失败: {e}")
        
        return formatted_results
    
    def close(self):
        """关闭桥接器"""
        if self.hybrid_manager:
            self.hybrid_manager.close()
        
        logger.info(f"🔒 混合架构集成桥接器已关闭 (处理了 {self.operation_count} 个操作)")

# ==================== 便捷函数 ====================

# 全局桥接器实例
_global_bridge = None

def get_hybrid_bridge(config: Dict[str, Any] = None) -> HybridIntegrationBridge:
    """获取全局混合桥接器实例"""
    global _global_bridge
    
    if _global_bridge is None:
        _global_bridge = HybridIntegrationBridge(config)
    
    return _global_bridge

def close_hybrid_bridge():
    """关闭全局混合桥接器"""
    global _global_bridge
    
    if _global_bridge:
        _global_bridge.close()
        _global_bridge = None

# ==================== 测试和演示 ====================

async def test_hybrid_integration():
    """测试混合集成"""
    print("🧪 测试混合架构集成桥接器...")
    
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    bridge = get_hybrid_bridge()
    
    try:
        # 测试初始化
        print("📡 初始化桥接器...")
        if await bridge.initialize():
            print("✅ 初始化成功")
        else:
            print("❌ 初始化失败")
            return
        
        # 测试兼容接口
        print("\n🔄 测试兼容接口...")
        
        # 存储知识测试
        test_knowledge = {
            "knowledge_id": "test_hybrid_001",
            "knowledge_type": "integration_test",
            "title": "混合架构测试知识",
            "content": "这是测试混合架构集成的知识内容",
            "confidence": 0.9,
            "source": "integration_test",
            "tags": ["hybrid", "test", "integration"],
            "context": {"test": True}
        }
        
        success = await bridge.store_knowledge_to_neo4j(test_knowledge)
        print(f"存储知识: {'✅ 成功' if success else '❌ 失败'}")
        
        # 搜索测试
        results = await bridge.search_similar_knowledge("混合架构", limit=3)
        print(f"搜索知识: 找到 {len(results)} 个结果")
        
        # 批量存储测试
        batch_knowledge = [
            {
                "knowledge_id": f"batch_test_{i}",
                "knowledge_type": "batch_test",
                "title": f"批量测试知识 {i}",
                "content": f"这是第 {i} 个批量测试知识",
                "confidence": 0.8
            }
            for i in range(3)
        ]
        
        stored_count = await bridge.batch_store_knowledge(batch_knowledge)
        print(f"批量存储: 成功存储 {stored_count} 个知识")
        
        # 统计信息测试
        stats = await bridge.get_graph_statistics()
        print(f"图统计: {stats.get('total_knowledge_nodes', 0)} 个节点")
        
        # Cypher查询测试
        query_result = await bridge.run_cypher_query("MATCH (n) RETURN count(n) as total")
        print(f"Cypher查询: {'✅ 成功' if query_result.get('success') else '❌ 失败'}")
        
        # 性能报告
        print("\n📈 性能报告:")
        report = await bridge.get_hybrid_performance_report()
        
        if "operation_stats" in report:
            stats = report["operation_stats"]
            print(f"  总操作: {stats['total_operations']}")
            print(f"  MCP操作: {stats['mcp_operations']}")
            print(f"  直连操作: {stats['direct_operations']}")
            print(f"  回退操作: {stats['fallback_operations']}")
            print(f"  桥接器操作: {report['bridge_operation_count']}")
        
        # 测试路由优化
        print("\n🔧 测试路由优化...")
        opt_result = await bridge.optimize_hybrid_routing()
        print(f"路由优化: {'✅ 成功' if opt_result.get('success') else '❌ 失败'}")
        
        # 测试强制通道
        print("\n🎯 测试强制通道...")
        mcp_result = await bridge.force_channel_operation("health_check", {}, "mcp")
        direct_result = await bridge.force_channel_operation("health_check", {}, "direct")
        
        print(f"强制MCP: {'✅ 成功' if mcp_result.get('success') else '❌ 失败'} [{mcp_result.get('channel')}]")
        print(f"强制直连: {'✅ 成功' if direct_result.get('success') else '❌ 失败'} [{direct_result.get('channel')}]")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
    
    finally:
        close_hybrid_bridge()
        print("✅ 测试完成")

if __name__ == "__main__":
    asyncio.run(test_hybrid_integration())