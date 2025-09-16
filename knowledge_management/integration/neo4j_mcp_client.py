#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Neo4j MCP客户端
Neo4j MCP Client

实现与官方Neo4j MCP服务器的集成，提供标准化的图数据库操作接口。
支持Claude Desktop原生集成和自然语言查询转换。

主要功能:
1. MCP协议封装 - 标准化的MCP通信接口
2. Neo4j操作映射 - 将常用操作映射到MCP调用
3. 错误处理和重试 - 提高连接可靠性
4. 批量操作支持 - 优化大数据量处理
5. 性能监控集成 - 支持混合架构性能分析
"""

import json
import logging
import asyncio
import subprocess
import time
import os
from typing import Dict, List, Any, Optional, Union
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

class Neo4jMCPClient:
    """Neo4j MCP客户端 - 与官方MCP服务器通信"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """初始化MCP客户端"""
        self.config = config or self._get_default_config()
        self.server_process = None
        self.server_ready = False
        self.retry_count = 3
        self.timeout = 30
        
        # 性能监控
        self.performance_metrics = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "average_response_time": 0.0,
            "last_call_time": None
        }
        
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "neo4j": {
                "uri": "neo4j://localhost:7687",
                "user": "neo4j",
                "password": "liuyan860721",
                "database": "neo4j"
            },
            "mcp": {
                "server_command": "@alanse/mcp-neo4j-server",
                "port": 3000,
                "timeout": 30
            }
        }
    
    async def start_mcp_server(self) -> bool:
        """启动MCP服务器"""
        try:
            if self.server_process and self.server_process.poll() is None:
                logger.info("MCP服务器已在运行")
                return True
            
            # 构建启动命令
            env_vars = {
                "NEO4J_URI": self.config["neo4j"]["uri"],
                "NEO4J_USERNAME": self.config["neo4j"]["user"],
                "NEO4J_PASSWORD": self.config["neo4j"]["password"],
                "NEO4J_DATABASE": self.config["neo4j"]["database"],
                "PORT": str(self.config["mcp"]["port"])
            }
            
            cmd = [
                "npx", self.config["mcp"]["server_command"],
                "--port", str(self.config["mcp"]["port"])
            ]
            
            logger.info(f"启动MCP服务器: {' '.join(cmd)}")
            
            # 启动服务器进程
            self.server_process = subprocess.Popen(
                cmd,
                env={**dict(os.environ), **env_vars},
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # 等待服务器启动
            start_time = time.time()
            while time.time() - start_time < self.timeout:
                if await self._check_server_health():
                    self.server_ready = True
                    logger.info("✅ MCP服务器启动成功")
                    return True
                await asyncio.sleep(1)
            
            logger.error("❌ MCP服务器启动超时")
            return False
            
        except Exception as e:
            logger.error(f"❌ 启动MCP服务器失败: {e}")
            return False
    
    async def _check_server_health(self) -> bool:
        """检查服务器健康状态"""
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                url = f"http://localhost:{self.config['mcp']['port']}/health"
                async with session.get(url, timeout=5) as response:
                    return response.status == 200
        except:
            return False
    
    def stop_mcp_server(self):
        """停止MCP服务器"""
        try:
            if self.server_process:
                self.server_process.terminate()
                self.server_process.wait(timeout=10)
                self.server_ready = False
                logger.info("✅ MCP服务器已停止")
        except Exception as e:
            logger.error(f"❌ 停止MCP服务器失败: {e}")
    
    async def execute_mcp_call(self, method: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """执行MCP调用"""
        start_time = time.time()
        self.performance_metrics["total_calls"] += 1
        
        try:
            if not self.server_ready:
                if not await self.start_mcp_server():
                    raise Exception("MCP服务器未就绪")
            
            # 构建MCP请求
            request_data = {
                "jsonrpc": "2.0",
                "id": f"req_{int(time.time() * 1000)}",
                "method": method,
                "params": params or {}
            }
            
            # 发送HTTP请求到MCP服务器
            result = await self._send_http_request(request_data)
            
            # 记录成功调用
            self.performance_metrics["successful_calls"] += 1
            response_time = time.time() - start_time
            self._update_average_response_time(response_time)
            self.performance_metrics["last_call_time"] = datetime.now().isoformat()
            
            return {"success": True, "result": result}
            
        except Exception as e:
            logger.error(f"❌ MCP调用失败 {method}: {e}")
            self.performance_metrics["failed_calls"] += 1
            return {"success": False, "error": str(e)}
    
    async def _send_http_request(self, request_data: Dict[str, Any]) -> Any:
        """发送HTTP请求到MCP服务器"""
        import aiohttp
        
        url = f"http://localhost:{self.config['mcp']['port']}/mcp"
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                url,
                json=request_data,
                timeout=aiohttp.ClientTimeout(total=self.timeout)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    if "error" in data:
                        raise Exception(f"MCP错误: {data['error']}")
                    return data.get("result")
                else:
                    raise Exception(f"HTTP错误: {response.status}")
    
    def _update_average_response_time(self, response_time: float):
        """更新平均响应时间"""
        total = self.performance_metrics["successful_calls"]
        current_avg = self.performance_metrics["average_response_time"]
        
        # 计算新的平均值
        new_avg = (current_avg * (total - 1) + response_time) / total
        self.performance_metrics["average_response_time"] = new_avg
    
    # Neo4j操作方法映射
    async def create_node(self, labels: List[str], properties: Dict[str, Any]) -> Dict[str, Any]:
        """创建节点"""
        return await self.execute_mcp_call("graph.createNode", {
            "labels": labels,
            "properties": properties
        })
    
    async def create_relationship(self, from_node_id: int, to_node_id: int, 
                                relationship_type: str, properties: Dict[str, Any] = None) -> Dict[str, Any]:
        """创建关系"""
        return await self.execute_mcp_call("graph.createRelationship", {
            "fromNodeId": from_node_id,
            "toNodeId": to_node_id,
            "type": relationship_type,
            "properties": properties or {}
        })
    
    async def run_cypher_query(self, query: str, parameters: Dict[str, Any] = None) -> Dict[str, Any]:
        """执行Cypher查询"""
        return await self.execute_mcp_call("graph.runQuery", {
            "query": query,
            "parameters": parameters or {}
        })
    
    async def search_nodes(self, search_params: Dict[str, Any]) -> Dict[str, Any]:
        """搜索节点"""
        # 构建Cypher查询
        if "query" in search_params:
            query = """
            MATCH (n)
            WHERE any(prop in keys(n) WHERE toString(n[prop]) CONTAINS $searchTerm)
            RETURN n
            LIMIT $limit
            """
            parameters = {
                "searchTerm": search_params["query"],
                "limit": search_params.get("limit", 10)
            }
        else:
            query = "MATCH (n) RETURN n LIMIT $limit"
            parameters = {"limit": search_params.get("limit", 10)}
        
        return await self.run_cypher_query(query, parameters)
    
    async def get_node_by_id(self, node_id: int) -> Dict[str, Any]:
        """根据ID获取节点"""
        query = "MATCH (n) WHERE id(n) = $nodeId RETURN n"
        return await self.run_cypher_query(query, {"nodeId": node_id})
    
    async def update_node_properties(self, node_id: int, properties: Dict[str, Any]) -> Dict[str, Any]:
        """更新节点属性"""
        # 构建SET子句
        set_clauses = []
        params = {"nodeId": node_id}
        
        for key, value in properties.items():
            param_name = f"prop_{key}"
            set_clauses.append(f"n.{key} = ${param_name}")
            params[param_name] = value
        
        query = f"""
        MATCH (n) WHERE id(n) = $nodeId
        SET {', '.join(set_clauses)}
        RETURN n
        """
        
        return await self.run_cypher_query(query, params)
    
    async def delete_node(self, node_id: int) -> Dict[str, Any]:
        """删除节点"""
        query = """
        MATCH (n) WHERE id(n) = $nodeId
        DETACH DELETE n
        RETURN count(n) as deleted_count
        """
        return await self.run_cypher_query(query, {"nodeId": node_id})
    
    async def batch_create_nodes(self, nodes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """批量创建节点"""
        query = """
        UNWIND $nodes as nodeData
        CALL {
            WITH nodeData
            CALL apoc.create.node(nodeData.labels, nodeData.properties) YIELD node
            RETURN node
        }
        RETURN collect(node) as created_nodes
        """
        
        return await self.run_cypher_query(query, {"nodes": nodes})
    
    async def get_graph_statistics(self) -> Dict[str, Any]:
        """获取图统计信息"""
        stats_queries = [
            ("node_count", "MATCH (n) RETURN count(n) as count"),
            ("relationship_count", "MATCH ()-[r]->() RETURN count(r) as count"),
            ("label_distribution", "MATCH (n) RETURN labels(n) as labels, count(n) as count ORDER BY count DESC"),
            ("relationship_types", "MATCH ()-[r]->() RETURN type(r) as type, count(r) as count ORDER BY count DESC")
        ]
        
        results = {}
        
        for stat_name, query in stats_queries:
            try:
                result = await self.run_cypher_query(query)
                if result.get("success"):
                    results[stat_name] = result.get("result", {})
            except Exception as e:
                logger.error(f"获取统计信息失败 {stat_name}: {e}")
                results[stat_name] = {"error": str(e)}
        
        return {"success": True, "statistics": results}
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """获取性能指标"""
        return {
            **self.performance_metrics,
            "success_rate": (
                self.performance_metrics["successful_calls"] / 
                max(self.performance_metrics["total_calls"], 1)
            ),
            "server_ready": self.server_ready
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            # 测试基础连接
            result = await self.run_cypher_query("RETURN 1 as test")
            
            if result.get("success"):
                return {
                    "status": "healthy",
                    "server_ready": self.server_ready,
                    "performance_metrics": self.get_performance_metrics(),
                    "last_check": datetime.now().isoformat()
                }
            else:
                return {
                    "status": "unhealthy",
                    "error": result.get("error"),
                    "last_check": datetime.now().isoformat()
                }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "last_check": datetime.now().isoformat()
            }
    
    def close(self):
        """关闭MCP客户端"""
        self.stop_mcp_server()
        logger.info("✅ Neo4j MCP客户端已关闭")

# 工厂函数
def create_neo4j_mcp_client(config: Dict[str, Any] = None) -> Neo4jMCPClient:
    """创建Neo4j MCP客户端实例"""
    return Neo4jMCPClient(config)

# 测试函数
async def test_neo4j_mcp_client():
    """测试Neo4j MCP客户端"""
    print("🧪 测试Neo4j MCP客户端...")
    
    client = create_neo4j_mcp_client()
    
    try:
        # 启动服务器
        print("📡 启动MCP服务器...")
        if await client.start_mcp_server():
            print("✅ MCP服务器启动成功")
        else:
            print("❌ MCP服务器启动失败")
            return
        
        # 健康检查
        print("🏥 执行健康检查...")
        health = await client.health_check()
        print(f"健康状态: {health}")
        
        # 测试创建节点
        print("📝 测试创建节点...")
        node_result = await client.create_node(
            labels=["TestKnowledge"],
            properties={
                "title": "MCP测试节点",
                "content": "这是通过MCP创建的测试节点",
                "created_at": datetime.now().isoformat()
            }
        )
        print(f"创建节点结果: {node_result}")
        
        # 测试查询
        print("🔍 测试查询节点...")
        search_result = await client.search_nodes({"query": "MCP测试", "limit": 5})
        print(f"搜索结果: {search_result}")
        
        # 获取统计信息
        print("📊 获取图统计信息...")
        stats = await client.get_graph_statistics()
        print(f"统计信息: {stats}")
        
        # 性能指标
        print("⚡ 性能指标:")
        metrics = client.get_performance_metrics()
        print(json.dumps(metrics, indent=2, ensure_ascii=False))
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
    
    finally:
        client.close()
        print("✅ 测试完成")

if __name__ == "__main__":
    import os
    asyncio.run(test_neo4j_mcp_client())