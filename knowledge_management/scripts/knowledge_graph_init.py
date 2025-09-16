#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: knowledge_graph_init.py
Author: 量化交易系统 - 知识图谱初始化专家
Created: 2025-09-11
Version: 1.0.0

Description:
    初始化Neo4j知识图谱结构，为量化交易项目创建核心节点和关系
"""

import os
import sys
import logging
from typing import Dict, List, Any
from neo4j import GraphDatabase
import json
from pathlib import Path

# 添加项目根目录到路径
sys.path.append(str(Path(__file__).parent.parent))

from config.neo4j_config import get_neo4j_config

logger = logging.getLogger(__name__)

class KnowledgeGraphInitializer:
    """知识图谱初始化器"""
    
    def __init__(self):
        """初始化连接"""
        config = get_neo4j_config()
        self.driver = GraphDatabase.driver(
            config.uri,
            auth=(config.user, config.password)
        )
        logger.info(f"连接到Neo4j数据库: {config.uri}")
    
    def close(self):
        """关闭连接"""
        if self.driver:
            self.driver.close()
    
    def create_constraints_and_indexes(self):
        """创建约束和索引"""
        constraints_queries = [
            # 策略节点约束
            "CREATE CONSTRAINT strategy_id IF NOT EXISTS FOR (s:Strategy) REQUIRE s.id IS UNIQUE",
            "CREATE CONSTRAINT strategy_name IF NOT EXISTS FOR (s:Strategy) REQUIRE s.name IS UNIQUE",
            
            # 数据源节点约束
            "CREATE CONSTRAINT datasource_name IF NOT EXISTS FOR (d:DataSource) REQUIRE d.name IS UNIQUE",
            
            # 代码节点约束
            "CREATE CONSTRAINT code_path IF NOT EXISTS FOR (c:Code) REQUIRE c.file_path IS UNIQUE",
            
            # 文档节点约束
            "CREATE CONSTRAINT document_path IF NOT EXISTS FOR (doc:Document) REQUIRE doc.path IS UNIQUE",
            
            # 项目模块约束
            "CREATE CONSTRAINT module_name IF NOT EXISTS FOR (m:Module) REQUIRE m.name IS UNIQUE",
            
            # 问题节点约束
            "CREATE CONSTRAINT issue_id IF NOT EXISTS FOR (i:Issue) REQUIRE i.id IS UNIQUE",
            
            # 人员节点约束
            "CREATE CONSTRAINT person_name IF NOT EXISTS FOR (p:Person) REQUIRE p.name IS UNIQUE"
        ]
        
        index_queries = [
            # 策略相关索引
            "CREATE INDEX strategy_type IF NOT EXISTS FOR (s:Strategy) ON (s.type)",
            "CREATE INDEX strategy_status IF NOT EXISTS FOR (s:Strategy) ON (s.status)",
            "CREATE INDEX strategy_created_date IF NOT EXISTS FOR (s:Strategy) ON (s.created_date)",
            
            # 代码相关索引
            "CREATE INDEX code_module IF NOT EXISTS FOR (c:Code) ON (c.module)",
            "CREATE INDEX code_language IF NOT EXISTS FOR (c:Code) ON (c.language)",
            
            # 文档相关索引
            "CREATE INDEX document_type IF NOT EXISTS FOR (doc:Document) ON (doc.type)",
            "CREATE INDEX document_last_modified IF NOT EXISTS FOR (doc:Document) ON (doc.last_modified)",
            
            # 问题相关索引
            "CREATE INDEX issue_status IF NOT EXISTS FOR (i:Issue) ON (i.status)",
            "CREATE INDEX issue_priority IF NOT EXISTS FOR (i:Issue) ON (i.priority)",
            "CREATE INDEX issue_created_date IF NOT EXISTS FOR (i:Issue) ON (i.created_date)"
        ]
        
        with self.driver.session() as session:
            # 创建约束
            for query in constraints_queries:
                try:
                    session.run(query)
                    logger.info(f"创建约束成功: {query.split('FOR')[1].split('REQUIRE')[0].strip()}")
                except Exception as e:
                    logger.warning(f"约束可能已存在: {e}")
            
            # 创建索引
            for query in index_queries:
                try:
                    session.run(query)
                    logger.info(f"创建索引成功: {query.split('FOR')[1].split('ON')[0].strip()}")
                except Exception as e:
                    logger.warning(f"索引可能已存在: {e}")
    
    def create_project_structure(self):
        """创建项目五层架构结构"""
        project_structure = {
            "L_UI": {
                "description": "用户界面层",
                "modules": ["components", "pages", "styles", "utils"],
                "technologies": ["React", "Vue", "HTML", "CSS", "JavaScript"]
            },
            "L_GATEWAY": {
                "description": "API网关层", 
                "modules": ["api_gateway", "authentication", "load_balancer", "routing"],
                "technologies": ["FastAPI", "OAuth", "JWT", "Nginx"]
            },
            "L_SERVICE": {
                "description": "业务服务层",
                "modules": ["strategies", "backtest", "analysis", "risk_management"],
                "technologies": ["Python", "NumPy", "Pandas", "TA-Lib"]
            },
            "L_ADAPTER": {
                "description": "适配器层",
                "modules": ["tushare", "akshare", "quantaxis", "custom_data"],
                "technologies": ["Python", "REST API", "WebSocket", "JSON"]
            },
            "L_STORAGE": {
                "description": "存储层",
                "modules": ["redis", "mysql", "clickhouse", "minio"],
                "technologies": ["Redis", "MySQL", "ClickHouse", "MinIO"]
            }
        }
        
        with self.driver.session() as session:
            # 创建项目根节点
            session.run("""
                MERGE (project:Project {
                    name: 'lianghuakaifa',
                    description: '量化交易系统',
                    created_date: date(),
                    architecture: '五层架构'
                })
            """)
            
            # 创建层级和模块
            for layer_name, layer_info in project_structure.items():
                # 创建层节点
                session.run("""
                    MERGE (layer:Layer {
                        name: $layer_name,
                        description: $description,
                        level: $level
                    })
                    WITH layer
                    MATCH (project:Project {name: 'lianghuakaifa'})
                    MERGE (project)-[:HAS_LAYER]->(layer)
                """, {
                    "layer_name": layer_name,
                    "description": layer_info["description"],
                    "level": layer_name
                })
                
                # 创建模块节点
                for module in layer_info["modules"]:
                    session.run("""
                        MERGE (module:Module {
                            name: $module_name,
                            layer: $layer_name,
                            full_name: $full_name
                        })
                        WITH module
                        MATCH (layer:Layer {name: $layer_name})
                        MERGE (layer)-[:CONTAINS_MODULE]->(module)
                    """, {
                        "module_name": module,
                        "layer_name": layer_name,
                        "full_name": f"{layer_name}.{module}"
                    })
                
                # 创建技术节点和关系
                for tech in layer_info["technologies"]:
                    session.run("""
                        MERGE (tech:Technology {name: $tech_name})
                        WITH tech
                        MATCH (layer:Layer {name: $layer_name})
                        MERGE (layer)-[:USES_TECHNOLOGY]->(tech)
                    """, {
                        "tech_name": tech,
                        "layer_name": layer_name
                    })
        
        logger.info("项目架构结构创建完成")
    
    def create_data_sources(self):
        """创建数据源节点"""
        data_sources = [
            {
                "name": "tushare",
                "type": "金融数据API",
                "description": "专业的金融数据接口",
                "url": "https://tushare.pro",
                "status": "active",
                "cost": "积分制",
                "data_types": ["股票", "基金", "期货", "债券", "指数"]
            },
            {
                "name": "akshare",
                "type": "开源数据库",
                "description": "开源的金融数据接口库",
                "url": "https://akshare.akfamily.xyz",
                "status": "active", 
                "cost": "免费",
                "data_types": ["股票", "基金", "期货", "债券", "宏观数据"]
            },
            {
                "name": "quantaxis",
                "type": "量化框架",
                "description": "本地化量化分析框架",
                "url": "https://github.com/QUANTAXIS/QUANTAXIS",
                "status": "active",
                "cost": "开源免费",
                "data_types": ["股票", "期货", "回测框架"]
            },
            {
                "name": "eastmoney",
                "type": "数据爬虫",
                "description": "东方财富数据获取",
                "url": "http://www.eastmoney.com",
                "status": "development",
                "cost": "免费",
                "data_types": ["股票", "资讯", "财务数据"]
            }
        ]
        
        with self.driver.session() as session:
            for ds in data_sources:
                session.run("""
                    MERGE (ds:DataSource {
                        name: $name,
                        type: $type,
                        description: $description,
                        url: $url,
                        status: $status,
                        cost: $cost,
                        data_types: $data_types,
                        created_date: date()
                    })
                """, ds)
                
                # 关联到适配器层
                session.run("""
                    MATCH (ds:DataSource {name: $name})
                    MATCH (module:Module {name: $name})
                    MERGE (module)-[:INTEGRATES]->(ds)
                """, {"name": ds["name"]})
        
        logger.info("数据源节点创建完成")
    
    def create_sample_strategies(self):
        """创建示例策略节点"""
        strategies = [
            {
                "id": "strategy_001",
                "name": "双均线策略",
                "type": "趋势跟踪",
                "description": "基于短期和长期移动平均线的交叉信号进行交易",
                "status": "completed",
                "risk_level": "中",
                "expected_return": 0.15,
                "max_drawdown": 0.08,
                "data_sources": ["tushare", "akshare"]
            },
            {
                "id": "strategy_002", 
                "name": "RSI均值回归策略",
                "type": "均值回归",
                "description": "利用RSI指标识别超买超卖进行反向交易",
                "status": "development",
                "risk_level": "高",
                "expected_return": 0.25,
                "max_drawdown": 0.15,
                "data_sources": ["tushare"]
            },
            {
                "id": "strategy_003",
                "name": "多因子选股策略",
                "type": "因子选股",
                "description": "基于多个基本面和技术面因子进行股票筛选",
                "status": "testing",
                "risk_level": "中",
                "expected_return": 0.20,
                "max_drawdown": 0.12,
                "data_sources": ["tushare", "eastmoney"]
            }
        ]
        
        with self.driver.session() as session:
            for strategy in strategies:
                # 创建策略节点
                session.run("""
                    MERGE (s:Strategy {
                        id: $id,
                        name: $name,
                        type: $type,
                        description: $description,
                        status: $status,
                        risk_level: $risk_level,
                        expected_return: $expected_return,
                        max_drawdown: $max_drawdown,
                        created_date: date()
                    })
                """, strategy)
                
                # 关联数据源
                for ds_name in strategy["data_sources"]:
                    session.run("""
                        MATCH (s:Strategy {id: $strategy_id})
                        MATCH (ds:DataSource {name: $ds_name})
                        MERGE (s)-[:USES_DATA]->(ds)
                    """, {"strategy_id": strategy["id"], "ds_name": ds_name})
                
                # 关联到服务层
                session.run("""
                    MATCH (s:Strategy {id: $strategy_id})
                    MATCH (module:Module {name: 'strategies'})
                    MERGE (module)-[:IMPLEMENTS]->(s)
                """, {"strategy_id": strategy["id"]})
        
        logger.info("示例策略节点创建完成")
    
    def create_sample_documents(self):
        """创建示例文档节点"""
        documents = [
            {
                "path": "/docs/策略开发/双均线策略.md",
                "title": "双均线策略开发文档",
                "type": "策略文档",
                "format": "markdown",
                "size": 15.5,
                "related_strategy": "strategy_001"
            },
            {
                "path": "/docs/架构设计/五层架构设计.md", 
                "title": "五层架构设计文档",
                "type": "架构文档",
                "format": "markdown",
                "size": 32.1,
                "related_strategy": None
            },
            {
                "path": "/docs/API文档/Tushare接口文档.md",
                "title": "Tushare数据接口使用指南",
                "type": "API文档", 
                "format": "markdown",
                "size": 28.7,
                "related_strategy": None
            }
        ]
        
        with self.driver.session() as session:
            for doc in documents:
                # 创建文档节点
                session.run("""
                    MERGE (doc:Document {
                        path: $path,
                        title: $title,
                        type: $type,
                        format: $format,
                        size_kb: $size,
                        created_date: date(),
                        last_modified: datetime()
                    })
                """, doc)
                
                # 关联策略
                if doc["related_strategy"]:
                    session.run("""
                        MATCH (doc:Document {path: $path})
                        MATCH (s:Strategy {id: $strategy_id})
                        MERGE (s)-[:DOCUMENTED_BY]->(doc)
                    """, {"path": doc["path"], "strategy_id": doc["related_strategy"]})
        
        logger.info("示例文档节点创建完成")
    
    def verify_setup(self):
        """验证设置是否成功"""
        queries = [
            ("项目节点", "MATCH (p:Project) RETURN count(p) as count"),
            ("层级节点", "MATCH (l:Layer) RETURN count(l) as count"),
            ("模块节点", "MATCH (m:Module) RETURN count(m) as count"),
            ("数据源节点", "MATCH (ds:DataSource) RETURN count(ds) as count"),
            ("策略节点", "MATCH (s:Strategy) RETURN count(s) as count"),
            ("文档节点", "MATCH (doc:Document) RETURN count(doc) as count"),
            ("技术节点", "MATCH (t:Technology) RETURN count(t) as count"),
            ("关系总数", "MATCH ()-[r]->() RETURN count(r) as count")
        ]
        
        results = {}
        with self.driver.session() as session:
            for name, query in queries:
                result = session.run(query)
                count = result.single()["count"]
                results[name] = count
                logger.info(f"{name}: {count}")
        
        return results
    
    def initialize_all(self):
        """执行完整初始化"""
        try:
            logger.info("开始初始化Neo4j知识图谱...")
            
            # 1. 创建约束和索引
            logger.info("1. 创建约束和索引...")
            self.create_constraints_and_indexes()
            
            # 2. 创建项目结构
            logger.info("2. 创建项目架构结构...")
            self.create_project_structure()
            
            # 3. 创建数据源
            logger.info("3. 创建数据源节点...")
            self.create_data_sources()
            
            # 4. 创建示例策略
            logger.info("4. 创建示例策略...")
            self.create_sample_strategies()
            
            # 5. 创建示例文档
            logger.info("5. 创建示例文档...")
            self.create_sample_documents()
            
            # 6. 验证设置
            logger.info("6. 验证设置...")
            results = self.verify_setup()
            
            logger.info("✅ Neo4j知识图谱初始化完成!")
            return results
            
        except Exception as e:
            logger.error(f"❌ 初始化失败: {e}")
            raise

def main():
    """主函数"""
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    initializer = None
    try:
        # 创建初始化器
        initializer = KnowledgeGraphInitializer()
        
        # 执行初始化
        results = initializer.initialize_all()
        
        # 输出结果摘要
        print("\n" + "="*50)
        print("📊 知识图谱初始化完成统计:")
        print("="*50)
        for name, count in results.items():
            print(f"{name:12}: {count:4d}")
        print("="*50)
        
        print(f"""
🎯 下一步操作建议:
1. 打开Neo4j Browser: http://localhost:7474
2. 连接信息: neo4j / liuyan860721  
3. 运行查询查看图谱: MATCH (n) RETURN n LIMIT 50
4. 查看项目架构: MATCH (p:Project)-[:HAS_LAYER]->(l:Layer) RETURN p,l
5. 查看策略关系: MATCH (s:Strategy)-[:USES_DATA]->(ds) RETURN s,ds
        """)
        
    except Exception as e:
        logger.error(f"执行失败: {e}")
        sys.exit(1)
    finally:
        if initializer:
            initializer.close()

if __name__ == "__main__":
    main()