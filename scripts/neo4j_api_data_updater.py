#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: neo4j_api_data_updater.py
Author: 量化交易系统 - Neo4j数据管理专家
Created: 2025-09-02
Version: 1.0.0

Description:
    Neo4j API数据接口更新脚本
    将项目中的API文档信息同步到Neo4j知识图谱数据库
    支持增量更新和完整性验证
"""

import json
import logging
import asyncio
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone
import sys

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

try:
    from neo4j import GraphDatabase
    from neo4j.exceptions import ServiceUnavailable, AuthError
except ImportError:
    print("请安装neo4j依赖: pip install neo4j")
    sys.exit(1)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class Neo4jApiDataUpdater:
    """Neo4j API数据更新器"""
    
    def __init__(self, uri: str = "bolt://localhost:7687", 
                 user: str = "neo4j", password: str = "password"):
        """初始化Neo4j连接"""
        self.uri = uri
        self.user = user  
        self.password = password
        self.driver = None
        self.project_root = project_root
        
        # API文档路径
        self.api_docs_path = self.project_root / "docs/06_工具配置文档/API文档"
        self.analysis_report_path = self.project_root / "api_requirements_analysis_report.json"
        
    def connect(self) -> bool:
        """连接到Neo4j数据库"""
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
            # 测试连接
            with self.driver.session() as session:
                session.run("RETURN 1")
            logger.info(f"成功连接到Neo4j数据库: {self.uri}")
            return True
        except (ServiceUnavailable, AuthError) as e:
            logger.error(f"Neo4j连接失败: {e}")
            return False
        except Exception as e:
            logger.error(f"Neo4j连接异常: {e}")
            return False
    
    def close(self):
        """关闭连接"""
        if self.driver:
            self.driver.close()
            logger.info("Neo4j连接已关闭")
    
    def create_constraints_and_indexes(self):
        """创建约束和索引"""
        constraints_queries = [
            # 节点唯一性约束
            "CREATE CONSTRAINT api_interface_id IF NOT EXISTS FOR (a:ApiInterface) REQUIRE a.id IS UNIQUE",
            "CREATE CONSTRAINT data_source_name IF NOT EXISTS FOR (d:DataSource) REQUIRE d.name IS UNIQUE", 
            "CREATE CONSTRAINT data_category_name IF NOT EXISTS FOR (c:DataCategory) REQUIRE c.name IS UNIQUE",
            "CREATE CONSTRAINT parameter_id IF NOT EXISTS FOR (p:Parameter) REQUIRE p.id IS UNIQUE",
            "CREATE CONSTRAINT return_field_id IF NOT EXISTS FOR (f:ReturnField) REQUIRE f.id IS UNIQUE",
            
            # 性能索引
            "CREATE INDEX api_function_name IF NOT EXISTS FOR (a:ApiInterface) ON (a.function_name)",
            "CREATE INDEX api_implementation_status IF NOT EXISTS FOR (a:ApiInterface) ON (a.implementation_status)",
            "CREATE INDEX category_parent IF NOT EXISTS FOR (c:DataCategory) ON (c.parent_category)",
        ]
        
        with self.driver.session() as session:
            for query in constraints_queries:
                try:
                    session.run(query)
                    logger.debug(f"执行约束/索引: {query}")
                except Exception as e:
                    logger.warning(f"约束/索引创建失败: {query}, 错误: {e}")
        
        logger.info("Neo4j约束和索引创建完成")
    
    def load_api_documents(self) -> Dict[str, Any]:
        """加载所有API文档数据"""
        api_data = {}
        
        # 1. 加载Tushare API结构化数据
        tushare_file = self.api_docs_path / "tushare_apis_structured.json"
        if tushare_file.exists():
            with open(tushare_file, 'r', encoding='utf-8') as f:
                api_data['tushare_structured'] = json.load(f)
            logger.info("加载Tushare结构化API数据成功")
        
        # 2. 加载Tushare紧凑摘要数据  
        tushare_summary_file = self.api_docs_path / "tushare_api_compact_summary.json"
        if tushare_summary_file.exists():
            with open(tushare_summary_file, 'r', encoding='utf-8') as f:
                api_data['tushare_summary'] = json.load(f)
            logger.info("加载Tushare摘要API数据成功")
        
        # 3. 加载AKShare API结构化数据
        akshare_file = self.api_docs_path / "akshare_apis_structured.json"
        if akshare_file.exists():
            with open(akshare_file, 'r', encoding='utf-8') as f:
                api_data['akshare_structured'] = json.load(f)
            logger.info("加载AKShare结构化API数据成功")
        
        # 4. 加载API需求分析报告
        if self.analysis_report_path.exists():
            with open(self.analysis_report_path, 'r', encoding='utf-8') as f:
                api_data['analysis_report'] = json.load(f)
            logger.info("加载API需求分析报告成功")
        
        return api_data
    
    def create_data_sources(self, api_data: Dict[str, Any]):
        """创建数据源节点"""
        data_sources = [
            {
                "name": "tushare",
                "description": "Tushare专业金融数据接口",
                "access_level": "premium", 
                "rate_limit": 500,  # 每分钟500次
                "auth_required": True,
                "user_points": 2000,  # 用户积分
                "total_apis": len(api_data.get('tushare_structured', {})),
                "active_status": True,
                "last_updated": datetime.now(timezone.utc).isoformat()
            },
            {
                "name": "akshare", 
                "description": "AKShare开源金融数据接口",
                "access_level": "free",
                "rate_limit": 0,  # 无限制
                "auth_required": False,
                "user_points": 0,
                "total_apis": api_data.get('akshare_structured', {}).get('metadata', {}).get('total_apis_found', 970),
                "active_status": True,
                "last_updated": datetime.now(timezone.utc).isoformat()
            },
            {
                "name": "qmt",
                "description": "QMT量化交易接口", 
                "access_level": "broker",
                "rate_limit": 1000,
                "auth_required": True,
                "user_points": 0,
                "total_apis": 0,  # 待统计
                "active_status": True,
                "last_updated": datetime.now(timezone.utc).isoformat()
            }
        ]
        
        with self.driver.session() as session:
            for source in data_sources:
                query = """
                MERGE (d:DataSource {name: $name})
                SET d.description = $description,
                    d.access_level = $access_level,
                    d.rate_limit = $rate_limit,
                    d.auth_required = $auth_required,
                    d.user_points = $user_points,
                    d.total_apis = $total_apis,
                    d.active_status = $active_status,
                    d.last_updated = $last_updated
                """
                session.run(query, **source)
                logger.debug(f"创建/更新数据源: {source['name']}")
        
        logger.info("数据源节点创建/更新完成")
    
    def create_categories_from_akshare(self, akshare_data: Dict[str, Any]):
        """从AKShare数据创建数据类别"""
        if 'categories' not in akshare_data:
            return
            
        categories = akshare_data['categories']
        
        with self.driver.session() as session:
            for category in categories:
                # 获取该类别的API数量
                api_count = len(akshare_data.get('apis_by_category', {}).get(category, []))
                
                query = """
                MERGE (c:DataCategory {name: $name})
                SET c.description = $description,
                    c.parent_category = $parent_category,
                    c.api_count = $api_count,
                    c.market_relevance = $market_relevance
                """
                session.run(query, {
                    'name': category,
                    'description': f"{category}相关数据接口",
                    'parent_category': 'root',  # 一级分类
                    'api_count': api_count,
                    'market_relevance': 'high' if '股票' in category else 'medium'
                })
                logger.debug(f"创建数据类别: {category}, API数量: {api_count}")
        
        logger.info("AKShare数据类别创建完成")
    
    def create_categories_from_tushare(self, tushare_data: Dict[str, Any]):
        """从Tushare数据创建数据类别"""  
        with self.driver.session() as session:
            for category, apis in tushare_data.items():
                api_count = len(apis) if isinstance(apis, list) else 1
                
                query = """
                MERGE (c:DataCategory {name: $name})
                SET c.description = $description,
                    c.parent_category = $parent_category,
                    c.api_count = $api_count,
                    c.market_relevance = $market_relevance
                """
                session.run(query, {
                    'name': category,
                    'description': f"{category}相关数据接口",
                    'parent_category': 'root',
                    'api_count': api_count,
                    'market_relevance': 'high' if any(word in category for word in ['股票', '行情', '龙虎榜']) else 'medium'
                })
                logger.debug(f"创建Tushare数据类别: {category}, API数量: {api_count}")
        
        logger.info("Tushare数据类别创建完成")
    
    def create_api_interfaces_from_akshare(self, akshare_data: Dict[str, Any]):
        """从AKShare数据创建API接口节点"""
        apis_by_category = akshare_data.get('apis_by_category', {})
        
        with self.driver.session() as session:
            for category, apis in apis_by_category.items():
                for api in apis:
                    api_id = f"akshare_{api['name']}"
                    
                    # 创建API接口节点
                    api_query = """
                    MERGE (a:ApiInterface {id: $id})
                    SET a.function_name = $function_name,
                        a.description = $description,
                        a.points_required = $points_required,
                        a.param_count = $param_count,
                        a.return_fields = $return_fields,
                        a.has_examples = $has_examples,
                        a.usage_limit = $usage_limit,
                        a.implementation_status = $implementation_status,
                        a.priority_level = $priority_level,
                        a.data_source = 'akshare'
                    """
                    session.run(api_query, {
                        'id': api_id,
                        'function_name': api['name'],
                        'description': api.get('description', ''),
                        'points_required': 0,  # AKShare免费
                        'param_count': len(api.get('input_parameters', [])),
                        'return_fields': len(api.get('output_parameters', [])),
                        'has_examples': bool(api.get('input_parameters')),
                        'usage_limit': api.get('usage_limit', ''),
                        'implementation_status': 'available',
                        'priority_level': 'medium'
                    })
                    
                    # 创建与数据源的关系
                    source_rel_query = """
                    MATCH (d:DataSource {name: 'akshare'}), (a:ApiInterface {id: $api_id})
                    MERGE (d)-[:PROVIDES]->(a)
                    """
                    session.run(source_rel_query, {'api_id': api_id})
                    
                    # 创建与数据类别的关系
                    category_rel_query = """
                    MATCH (c:DataCategory {name: $category}), (a:ApiInterface {id: $api_id})
                    MERGE (a)-[:BELONGS_TO]->(c)
                    """
                    session.run(category_rel_query, {'category': category, 'api_id': api_id})
                    
                    logger.debug(f"创建AKShare API接口: {api['name']}")
        
        logger.info("AKShare API接口节点创建完成")
    
    def create_api_interfaces_from_tushare(self, tushare_data: Dict[str, Any]):
        """从Tushare数据创建API接口节点"""
        with self.driver.session() as session:
            for category, apis in tushare_data.items():
                if not isinstance(apis, list):
                    apis = [apis] if apis else []
                    
                for api in apis:
                    if isinstance(api, dict) and 'function_name' in api:
                        api_id = f"tushare_{api['function_name']}"
                        
                        # 创建API接口节点
                        api_query = """
                        MERGE (a:ApiInterface {id: $id})
                        SET a.function_name = $function_name,
                            a.description = $description,
                            a.points_required = $points_required,
                            a.param_count = $param_count,
                            a.return_fields = $return_fields,
                            a.has_examples = $has_examples,
                            a.usage_limit = $usage_limit,
                            a.implementation_status = $implementation_status,
                            a.priority_level = $priority_level,
                            a.data_source = 'tushare'
                        """
                        session.run(api_query, {
                            'id': api_id,
                            'function_name': api['function_name'],
                            'description': api.get('description', ''),
                            'points_required': api.get('points_required', 0),
                            'param_count': len(api.get('parameters', [])),
                            'return_fields': len(api.get('returns', [])),
                            'has_examples': api.get('has_examples', False),
                            'usage_limit': '',
                            'implementation_status': 'available',
                            'priority_level': 'high' if api.get('points_required', 0) > 1000 else 'medium'
                        })
                        
                        # 创建与数据源的关系
                        source_rel_query = """
                        MATCH (d:DataSource {name: 'tushare'}), (a:ApiInterface {id: $api_id})
                        MERGE (d)-[:PROVIDES]->(a)
                        """
                        session.run(source_rel_query, {'api_id': api_id})
                        
                        # 创建与数据类别的关系
                        category_rel_query = """
                        MATCH (c:DataCategory {name: $category}), (a:ApiInterface {id: $api_id})
                        MERGE (a)-[:BELONGS_TO]->(c)
                        """
                        session.run(category_rel_query, {'category': category, 'api_id': api_id})
                        
                        logger.debug(f"创建Tushare API接口: {api['function_name']}")
        
        logger.info("Tushare API接口节点创建完成")
    
    def create_implementation_status_from_analysis(self, analysis_data: Dict[str, Any]):
        """根据分析报告更新实现状态"""
        status_analysis = analysis_data.get('status_analysis', {})
        
        # 更新已实现的API
        implemented = status_analysis.get('implemented', [])
        not_implemented = status_analysis.get('not_implemented', [])
        
        with self.driver.session() as session:
            # 标记已实现的API
            for item in implemented:
                tushare_api = item.get('Tushare接口')
                akshare_api = item.get('AKShare接口')
                
                if tushare_api and tushare_api != '无此接口':
                    query = """
                    MATCH (a:ApiInterface {function_name: $function_name, data_source: 'tushare'})
                    SET a.implementation_status = 'implemented',
                        a.priority_level = 'high'
                    """
                    session.run(query, {'function_name': tushare_api})
                
                if akshare_api and akshare_api != '无此接口':
                    query = """
                    MATCH (a:ApiInterface {function_name: $function_name, data_source: 'akshare'})
                    SET a.implementation_status = 'implemented',
                        a.priority_level = 'high'
                    """
                    session.run(query, {'function_name': akshare_api})
            
            # 标记未实现但有需求的API
            for item in not_implemented:
                tushare_api = item.get('Tushare接口')
                akshare_api = item.get('AKShare接口')
                
                if tushare_api and tushare_api != '无此接口':
                    query = """
                    MATCH (a:ApiInterface {function_name: $function_name, data_source: 'tushare'})
                    SET a.implementation_status = 'required',
                        a.priority_level = 'high'
                    """
                    session.run(query, {'function_name': tushare_api})
                
                if akshare_api and akshare_api != '无此接口':
                    query = """
                    MATCH (a:ApiInterface {function_name: $function_name, data_source: 'akshare'})
                    SET a.implementation_status = 'required',
                        a.priority_level = 'high'
                    """
                    session.run(query, {'function_name': akshare_api})
        
        logger.info("根据需求分析更新API实现状态完成")
    
    def create_competitive_relationships(self):
        """创建数据源竞争关系和API相似关系"""
        with self.driver.session() as session:
            # 数据源竞争关系
            competition_query = """
            MATCH (d1:DataSource {name: 'tushare'}), (d2:DataSource {name: 'akshare'})
            MERGE (d1)-[:COMPETES_WITH]->(d2)
            MERGE (d2)-[:COMPETES_WITH]->(d1)
            """
            session.run(competition_query)
            
            # 查找相似的API接口 (基于功能名称相似性)
            similar_api_query = """
            MATCH (a1:ApiInterface), (a2:ApiInterface)
            WHERE a1.data_source <> a2.data_source 
              AND a1.id < a2.id
              AND (
                  a1.function_name CONTAINS 'stock' AND a2.function_name CONTAINS 'stock'
                  OR a1.function_name CONTAINS 'fund' AND a2.function_name CONTAINS 'fund'  
                  OR a1.function_name CONTAINS 'daily' AND a2.function_name CONTAINS 'daily'
                  OR a1.description CONTAINS '股票' AND a2.description CONTAINS '股票'
                  OR a1.description CONTAINS '基金' AND a2.description CONTAINS '基金'
              )
            MERGE (a1)-[:SIMILAR_TO]->(a2)
            MERGE (a2)-[:SIMILAR_TO]->(a1)
            """
            session.run(similar_api_query)
            
        logger.info("创建竞争和相似关系完成")
    
    def verify_data_integrity(self) -> Dict[str, int]:
        """验证数据完整性"""
        with self.driver.session() as session:
            # 统计各类型节点数量
            stats = {}
            
            node_queries = {
                'DataSource': "MATCH (d:DataSource) RETURN count(d) as count",
                'DataCategory': "MATCH (c:DataCategory) RETURN count(c) as count", 
                'ApiInterface': "MATCH (a:ApiInterface) RETURN count(a) as count"
            }
            
            for node_type, query in node_queries.items():
                result = session.run(query)
                stats[node_type] = result.single()['count']
            
            # 统计关系数量
            relationship_queries = {
                'PROVIDES': "MATCH ()-[r:PROVIDES]->() RETURN count(r) as count",
                'BELONGS_TO': "MATCH ()-[r:BELONGS_TO]->() RETURN count(r) as count",
                'SIMILAR_TO': "MATCH ()-[r:SIMILAR_TO]->() RETURN count(r) as count",
                'COMPETES_WITH': "MATCH ()-[r:COMPETES_WITH]->() RETURN count(r) as count"
            }
            
            for rel_type, query in relationship_queries.items():
                result = session.run(query)
                stats[f"Relationship_{rel_type}"] = result.single()['count']
            
        return stats
    
    async def run_full_update(self) -> bool:
        """执行完整的数据更新流程"""
        try:
            # 1. 连接数据库
            if not self.connect():
                return False
            
            # 2. 创建约束和索引
            self.create_constraints_and_indexes()
            
            # 3. 加载API文档数据
            logger.info("开始加载API文档数据...")
            api_data = self.load_api_documents()
            
            if not api_data:
                logger.error("未能加载任何API文档数据")
                return False
            
            # 4. 创建数据源节点
            logger.info("创建数据源节点...")
            self.create_data_sources(api_data)
            
            # 5. 创建数据类别
            logger.info("创建数据类别...")
            if 'akshare_structured' in api_data:
                self.create_categories_from_akshare(api_data['akshare_structured'])
            if 'tushare_structured' in api_data:
                self.create_categories_from_tushare(api_data['tushare_structured'])
            
            # 6. 创建API接口节点和关系
            logger.info("创建API接口节点...")
            if 'akshare_structured' in api_data:
                self.create_api_interfaces_from_akshare(api_data['akshare_structured'])
            if 'tushare_structured' in api_data:
                self.create_api_interfaces_from_tushare(api_data['tushare_structured'])
            
            # 7. 更新实现状态
            if 'analysis_report' in api_data:
                logger.info("根据分析报告更新实现状态...")
                self.create_implementation_status_from_analysis(api_data['analysis_report'])
            
            # 8. 创建竞争关系
            logger.info("创建竞争和相似关系...")
            self.create_competitive_relationships()
            
            # 9. 验证数据完整性
            logger.info("验证数据完整性...")
            stats = self.verify_data_integrity()
            
            logger.info("Neo4j API数据更新完成!")
            logger.info(f"数据统计: {stats}")
            
            return True
            
        except Exception as e:
            logger.error(f"数据更新过程中发生错误: {e}")
            return False
        finally:
            self.close()


def main():
    """主函数"""
    # Neo4j连接配置 - 请根据实际环境调整
    neo4j_config = {
        'uri': 'bolt://localhost:7687',
        'user': 'neo4j', 
        'password': 'password'  # 请修改为实际密码
    }
    
    logger.info("开始Neo4j API数据更新任务...")
    
    updater = Neo4jApiDataUpdater(**neo4j_config)
    
    # 运行异步更新任务
    result = asyncio.run(updater.run_full_update())
    
    if result:
        logger.info("✅ Neo4j API数据更新任务完成")
        print("\n🎉 Neo4j知识图谱已成功更新!")
        print("📊 可以通过Neo4j Browser查看数据: http://localhost:7474")
        print("🔍 推荐查询语句:")
        print("   MATCH (d:DataSource)-[:PROVIDES]->(a:ApiInterface) RETURN d.name, count(a)")
        print("   MATCH (a:ApiInterface {implementation_status: 'required'}) RETURN a LIMIT 10")
    else:
        logger.error("❌ Neo4j API数据更新任务失败")
        print("\n💥 数据更新失败，请检查Neo4j连接和配置")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())