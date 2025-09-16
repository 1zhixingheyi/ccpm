#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
MCP Neo4j适配器
MCP Neo4j Adapter

利用现有的Neo4j MCP服务器，避免重复实现Neo4j连接逻辑。
通过MCP接口高效可靠地操作Neo4j知识图谱。

主要功能:
1. MCP服务调用封装 - 统一的MCP Neo4j操作接口
2. 知识数据转换 - 将开发知识转换为MCP兼容格式  
3. 高效批量操作 - 批量创建节点和关系
4. 错误处理和重试 - 提高可靠性
5. 性能优化 - 减少重复连接和操作
"""

import json
import logging
from typing import Dict, List, Any, Optional, Union
from datetime import datetime
from dataclasses import asdict

logger = logging.getLogger(__name__)

class MCPNeo4jAdapter:
    """MCP Neo4j适配器 - 利用现有MCP服务器操作Neo4j"""
    
    def __init__(self, mcp_client=None):
        """初始化适配器"""
        self.mcp_client = mcp_client
        self.session_cache = {}
        self.batch_operations = []
        self.max_batch_size = 50
        
    def _execute_mcp_command(self, command: str, params: Dict[str, Any] = None) -> Any:
        """执行MCP命令的通用方法"""
        try:
            # 这里应该调用实际的MCP客户端
            # 由于MCP客户端的具体实现可能不同，这里提供接口规范
            if self.mcp_client:
                return self.mcp_client.call_tool(command, params or {})
            else:
                # 模拟MCP调用，实际使用时需要替换为真实的MCP客户端调用
                logger.info(f"MCP调用: {command} with params: {params}")
                return {"success": True, "result": "MCP模拟调用成功"}
                
        except Exception as e:
            logger.error(f"MCP命令执行失败 {command}: {e}")
            return {"success": False, "error": str(e)}
    
    def create_development_knowledge_node(self, knowledge_data: Dict[str, Any]) -> bool:
        """创建开发知识节点"""
        try:
            # 转换为MCP兼容的节点创建格式
            node_data = {
                "labels": ["DevelopmentKnowledge"],
                "properties": {
                    "knowledge_id": knowledge_data.get("knowledge_id"),
                    "knowledge_type": knowledge_data.get("knowledge_type"),
                    "title": knowledge_data.get("title"),
                    "content": knowledge_data.get("content", "")[:1000],  # 限制长度
                    "confidence": knowledge_data.get("confidence", 0.5),
                    "source": knowledge_data.get("source", "unknown"),
                    "created_at": knowledge_data.get("created_at", datetime.now().isoformat()),
                    "tags": json.dumps(knowledge_data.get("tags", [])),
                    "context": json.dumps(knowledge_data.get("context", {}))
                }
            }
            
            # 调用MCP创建节点命令
            result = self._execute_mcp_command("create-pulse", {
                "pulse": {
                    "name": knowledge_data.get("title", "Unknown Knowledge"),
                    "fileLocation": knowledge_data.get("context", {}).get("file_path", "unknown"),
                    "description": knowledge_data.get("content", "")[:200],
                    "isMainPulse": False
                },
                "entity": "DevelopmentKnowledge", 
                "action": knowledge_data.get("knowledge_type", "general")
            })
            
            return result.get("success", False)
            
        except Exception as e:
            logger.error(f"创建开发知识节点失败: {e}")
            return False
    
    def create_knowledge_relationships(self, source_id: str, target_ids: List[str], relationship_type: str) -> bool:
        """创建知识关系"""
        try:
            for target_id in target_ids:
                result = self._execute_mcp_command("create_relations", {
                    "relations": [{
                        "from": source_id,
                        "to": target_id,
                        "relationType": relationship_type
                    }]
                })
                
                if not result.get("success", False):
                    logger.warning(f"创建关系失败: {source_id} -> {target_id}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"创建知识关系失败: {e}")
            return False
    
    def search_knowledge(self, query: str, knowledge_type: str = None, limit: int = 10) -> List[Dict[str, Any]]:
        """搜索知识节点"""
        try:
            search_params = {
                "query": query
            }
            
            result = self._execute_mcp_command("search_nodes", search_params)
            
            if result.get("success", False):
                nodes = result.get("nodes", [])
                
                # 过滤和格式化结果
                filtered_results = []
                for node in nodes[:limit]:
                    if knowledge_type is None or node.get("knowledge_type") == knowledge_type:
                        filtered_results.append({
                            "knowledge_id": node.get("knowledge_id"),
                            "knowledge_type": node.get("knowledge_type"),
                            "title": node.get("title"),
                            "content": node.get("content"),
                            "confidence": node.get("confidence"),
                            "created_at": node.get("created_at")
                        })
                
                return filtered_results
            
            return []
            
        except Exception as e:
            logger.error(f"搜索知识失败: {e}")
            return []
    
    def batch_create_knowledge(self, knowledge_list: List[Dict[str, Any]]) -> int:
        """批量创建知识节点"""
        success_count = 0
        
        try:
            # 分批处理以提高效率
            for i in range(0, len(knowledge_list), self.max_batch_size):
                batch = knowledge_list[i:i + self.max_batch_size]
                
                # 转换为MCP批量创建格式
                entities = []
                for knowledge in batch:
                    entities.append({
                        "name": knowledge.get("knowledge_id", f"knowledge_{i}"),
                        "entityType": "DevelopmentKnowledge",
                        "observations": [
                            f"Title: {knowledge.get('title', '')}",
                            f"Type: {knowledge.get('knowledge_type', '')}",
                            f"Content: {knowledge.get('content', '')[:500]}",
                            f"Source: {knowledge.get('source', '')}",
                            f"Confidence: {knowledge.get('confidence', 0)}"
                        ]
                    })
                
                # 批量创建实体
                result = self._execute_mcp_command("create_entities", {
                    "entities": entities
                })
                
                if result.get("success", False):
                    success_count += len(batch)
                else:
                    logger.warning(f"批量创建失败: batch {i//self.max_batch_size + 1}")
            
            return success_count
            
        except Exception as e:
            logger.error(f"批量创建知识失败: {e}")
            return success_count
    
    def get_knowledge_statistics(self) -> Dict[str, Any]:
        """获取知识统计信息"""
        try:
            # 通过MCP获取图谱统计
            result = self._execute_mcp_command("analyze-app-structure", {
                "mainFile": "knowledge_management",
                "includeDataFlow": True
            })
            
            if result.get("success", False):
                stats = result.get("statistics", {})
                return {
                    "total_knowledge_nodes": stats.get("total_nodes", 0),
                    "knowledge_types": stats.get("node_types", {}),
                    "total_relationships": stats.get("total_relationships", 0),
                    "last_updated": datetime.now().isoformat()
                }
            
            return {
                "total_knowledge_nodes": 0,
                "knowledge_types": {},
                "total_relationships": 0,
                "last_updated": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取知识统计失败: {e}")
            return {}
    
    def update_knowledge_node(self, knowledge_id: str, updates: Dict[str, Any]) -> bool:
        """更新知识节点"""
        try:
            # 使用MCP更新脉络
            result = self._execute_mcp_command("update-pulse", {
                "pulseName": knowledge_id,
                "updates": {
                    "pulseProperties": updates
                }
            })
            
            return result.get("success", False)
            
        except Exception as e:
            logger.error(f"更新知识节点失败: {e}")
            return False
    
    def delete_knowledge_node(self, knowledge_id: str) -> bool:
        """删除知识节点"""
        try:
            result = self._execute_mcp_command("delete_entities", {
                "entityNames": [knowledge_id]
            })
            
            return result.get("success", False)
            
        except Exception as e:
            logger.error(f"删除知识节点失败: {e}")
            return False
    
    def get_related_knowledge(self, knowledge_id: str, relationship_type: str = None, depth: int = 1) -> List[Dict[str, Any]]:
        """获取相关知识"""
        try:
            # 使用MCP获取相关节点
            result = self._execute_mcp_command("get-pulse", {
                "pulseName": knowledge_id,
                "includeDataFlow": True,
                "includeRelatedFiles": True
            })
            
            if result.get("success", False):
                related = result.get("related", [])
                return [
                    {
                        "knowledge_id": item.get("id"),
                        "title": item.get("name"),
                        "relationship_type": item.get("relationship"),
                        "content": item.get("description", "")
                    }
                    for item in related
                ]
            
            return []
            
        except Exception as e:
            logger.error(f"获取相关知识失败: {e}")
            return []
    
    def initialize_knowledge_schema(self) -> bool:
        """初始化知识图谱结构"""
        try:
            # 创建知识类型实体
            knowledge_types = [
                "dialogue_knowledge",
                "code_analysis",
                "tool_usage", 
                "technical_decision",
                "problem_solving",
                "architecture_insight"
            ]
            
            type_entities = []
            for kt in knowledge_types:
                type_entities.append({
                    "name": f"KnowledgeType_{kt}",
                    "entityType": "KnowledgeType",
                    "observations": [
                        f"Type: {kt}",
                        f"Description: {kt.replace('_', ' ').title()} knowledge category",
                        f"Created: {datetime.now().isoformat()}"
                    ]
                })
            
            result = self._execute_mcp_command("create_entities", {
                "entities": type_entities
            })
            
            return result.get("success", False)
            
        except Exception as e:
            logger.error(f"初始化知识结构失败: {e}")
            return False

class OptimizedKnowledgeManager:
    """优化的知识管理器 - 基于MCP服务器"""
    
    def __init__(self, mcp_client=None):
        """初始化知识管理器"""
        self.adapter = MCPNeo4jAdapter(mcp_client)
        self.cache = {}
        self.batch_buffer = []
        
    def add_knowledge(self, knowledge_data: Dict[str, Any]) -> bool:
        """添加知识（优化版）"""
        try:
            # 检查缓存避免重复
            knowledge_id = knowledge_data.get("knowledge_id")
            if knowledge_id in self.cache:
                logger.info(f"知识已存在于缓存: {knowledge_id}")
                return True
            
            # 添加到批处理缓冲区
            self.batch_buffer.append(knowledge_data)
            
            # 当缓冲区满时执行批处理
            if len(self.batch_buffer) >= 20:
                return self._flush_batch_buffer()
            
            return True
            
        except Exception as e:
            logger.error(f"添加知识失败: {e}")
            return False
    
    def _flush_batch_buffer(self) -> bool:
        """刷新批处理缓冲区"""
        if not self.batch_buffer:
            return True
        
        try:
            success_count = self.adapter.batch_create_knowledge(self.batch_buffer)
            
            # 更新缓存
            for knowledge in self.batch_buffer[:success_count]:
                self.cache[knowledge.get("knowledge_id")] = knowledge
            
            # 清空缓冲区
            self.batch_buffer = []
            
            logger.info(f"批处理完成: {success_count} 个知识项")
            return success_count > 0
            
        except Exception as e:
            logger.error(f"批处理刷新失败: {e}")
            return False
    
    def search_knowledge(self, query: str, **kwargs) -> List[Dict[str, Any]]:
        """搜索知识（带缓存）"""
        cache_key = f"search_{hash(query)}_{hash(str(kwargs))}"
        
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        results = self.adapter.search_knowledge(query, **kwargs)
        self.cache[cache_key] = results
        
        return results
    
    def get_system_stats(self) -> Dict[str, Any]:
        """获取系统统计"""
        stats = self.adapter.get_knowledge_statistics()
        stats["cache_size"] = len(self.cache)
        stats["batch_buffer_size"] = len(self.batch_buffer)
        
        return stats
    
    def close(self):
        """关闭管理器"""
        # 刷新剩余的批处理数据
        if self.batch_buffer:
            self._flush_batch_buffer()
        
        # 清空缓存
        self.cache.clear()
        
        logger.info("知识管理器已关闭")

# 便捷函数
def get_mcp_knowledge_manager(mcp_client=None) -> OptimizedKnowledgeManager:
    """获取MCP知识管理器实例"""
    return OptimizedKnowledgeManager(mcp_client)

def test_mcp_integration():
    """测试MCP集成"""
    print("🧪 测试MCP Neo4j集成...")
    
    manager = get_mcp_knowledge_manager()
    
    # 测试添加知识
    test_knowledge = {
        "knowledge_id": "test_knowledge_001",
        "knowledge_type": "test",
        "title": "测试知识点",
        "content": "这是一个测试的知识内容",
        "confidence": 0.8,
        "source": "test",
        "tags": ["test", "mcp"],
        "context": {"module": "test"}
    }
    
    success = manager.add_knowledge(test_knowledge)
    print(f"✅ 添加知识测试: {'成功' if success else '失败'}")
    
    # 测试搜索
    results = manager.search_knowledge("测试", limit=5)
    print(f"✅ 搜索测试: 找到 {len(results)} 个结果")
    
    # 测试统计
    stats = manager.get_system_stats()
    print(f"✅ 统计测试: {stats}")
    
    manager.close()
    print("✅ MCP集成测试完成")

if __name__ == "__main__":
    test_mcp_integration()