#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Neo4j知识图谱同步工具
功能：将Claude对话数据同步到Neo4j图数据库，构建项目知识网络
位置：scripts目录下的Neo4j同步工具
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import argparse

try:
    from neo4j import GraphDatabase
except ImportError:
    print("❌ 未安装neo4j库，请运行: pip install neo4j")
    sys.exit(1)

class Neo4jSync:
    def __init__(self):
        self.base_dir = Path(__file__).parent.parent  # Claude对话历史整理目录
        self.config_file = self.base_dir / "conversation_manager_config.json"
        self.output_dir = self.base_dir / "output_directories" / "neo4j_exports"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 默认Neo4j连接配置
        self.default_config = {
            "neo4j_uri": "bolt://localhost:7687",
            "neo4j_user": "neo4j",
            "neo4j_password": "password",
            "database": "neo4j"
        }
        
        self.driver = None
        self.load_config()
    
    def load_config(self):
        """加载Neo4j配置"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    neo4j_config = config.get('neo4j', self.default_config)
            else:
                neo4j_config = self.default_config
                
            self.neo4j_config = neo4j_config
            
        except Exception as e:
            print(f"❌ 读取Neo4j配置失败: {e}")
            self.neo4j_config = self.default_config
    
    def test_connection(self) -> bool:
        """测试Neo4j连接"""
        try:
            self.driver = GraphDatabase.driver(
                self.neo4j_config["neo4j_uri"],
                auth=(self.neo4j_config["neo4j_user"], 
                      self.neo4j_config["neo4j_password"])
            )
            
            with self.driver.session() as session:
                result = session.run("RETURN 1 as test")
                record = result.single()
                if record and record["test"] == 1:
                    print("✅ Neo4j连接测试成功")
                    return True
                else:
                    print("❌ Neo4j连接测试失败")
                    return False
                    
        except Exception as e:
            print(f"❌ Neo4j连接错误: {e}")
            return False
        finally:
            if self.driver:
                self.driver.close()
    
    def init_schema(self):
        """初始化Neo4j数据库结构"""
        if not self.test_connection():
            return False
            
        schema_queries = [
            # 创建节点标签约束
            "CREATE CONSTRAINT IF NOT EXISTS FOR (p:Project) REQUIRE p.name IS UNIQUE",
            "CREATE CONSTRAINT IF NOT EXISTS FOR (c:Conversation) REQUIRE c.id IS UNIQUE", 
            "CREATE CONSTRAINT IF NOT EXISTS FOR (d:Decision) REQUIRE d.id IS UNIQUE",
            "CREATE CONSTRAINT IF NOT EXISTS FOR (i:Issue) REQUIRE i.id IS UNIQUE",
            "CREATE CONSTRAINT IF NOT EXISTS FOR (m:Milestone) REQUIRE m.id IS UNIQUE",
            "CREATE CONSTRAINT IF NOT EXISTS FOR (t:Technology) REQUIRE t.name IS UNIQUE",
            
            # 创建索引
            "CREATE INDEX IF NOT EXISTS FOR (p:Project) ON (p.created_at)",
            "CREATE INDEX IF NOT EXISTS FOR (c:Conversation) ON (c.timestamp)",
            "CREATE INDEX IF NOT EXISTS FOR (d:Decision) ON (d.timestamp)",
            "CREATE INDEX IF NOT EXISTS FOR (i:Issue) ON (i.timestamp)",
        ]
        
        try:
            self.driver = GraphDatabase.driver(
                self.neo4j_config["neo4j_uri"],
                auth=(self.neo4j_config["neo4j_user"], 
                      self.neo4j_config["neo4j_password"])
            )
            
            with self.driver.session() as session:
                for query in schema_queries:
                    try:
                        session.run(query)
                        print(f"✅ 执行成功: {query[:50]}...")
                    except Exception as e:
                        print(f"⚠️ 执行失败: {query[:50]}... - {e}")
                        
            print("✅ Neo4j数据库结构初始化完成")
            return True
            
        except Exception as e:
            print(f"❌ 初始化数据库结构失败: {e}")
            return False
        finally:
            if self.driver:
                self.driver.close()
    
    def sync_conversations(self):
        """同步对话数据到Neo4j"""
        # 读取Claude对话记录
        claude_file = Path.home() / ".claude.json"
        if not claude_file.exists():
            print("❌ 未找到Claude对话记录文件")
            return False
        
        try:
            with open(claude_file, 'r', encoding='utf-8') as f:
                conversations = json.load(f)
        except Exception as e:
            print(f"❌ 读取对话记录失败: {e}")
            return False
        
        # 连接Neo4j
        if not self.test_connection():
            return False
        
        self.driver = GraphDatabase.driver(
            self.neo4j_config["neo4j_uri"],
            auth=(self.neo4j_config["neo4j_user"], 
                  self.neo4j_config["neo4j_password"])
        )
        
        try:
            with self.driver.session() as session:
                # 清空现有数据（可选）
                # session.run("MATCH (n) DETACH DELETE n")
                
                conversation_count = 0
                for conv in conversations.get('conversations', []):
                    self._sync_single_conversation(session, conv)
                    conversation_count += 1
                    
                    if conversation_count % 10 == 0:
                        print(f"📊 已同步 {conversation_count} 个对话...")
                
                print(f"✅ 对话数据同步完成，共处理 {conversation_count} 个对话")
                return True
                
        except Exception as e:
            print(f"❌ 同步对话数据失败: {e}")
            return False
        finally:
            if self.driver:
                self.driver.close()
    
    def _sync_single_conversation(self, session, conversation: Dict):
        """同步单个对话到Neo4j"""
        conv_id = conversation.get('id', '')
        conv_title = conversation.get('name', 'Untitled')
        
        # 创建对话节点
        session.run("""
            MERGE (c:Conversation {id: $conv_id})
            SET c.title = $title,
                c.created_at = $created_at,
                c.updated_at = $updated_at,
                c.message_count = $message_count
        """, {
            "conv_id": conv_id,
            "title": conv_title,
            "created_at": conversation.get('created_at', ''),
            "updated_at": conversation.get('updated_at', ''),
            "message_count": len(conversation.get('messages', []))
        })
        
        # 分析对话内容，提取项目、技术、问题等
        messages = conversation.get('messages', [])
        for i, message in enumerate(messages):
            content = message.get('content', '')
            if len(content) < 50:  # 过滤太短的消息
                continue
                
            # 提取技术关键词
            tech_keywords = self._extract_technologies(content)
            for tech in tech_keywords:
                # 创建技术节点
                session.run("""
                    MERGE (t:Technology {name: $tech_name})
                    SET t.category = $category
                """, {
                    "tech_name": tech,
                    "category": self._categorize_technology(tech)
                })
                
                # 创建对话-技术关系
                session.run("""
                    MATCH (c:Conversation {id: $conv_id})
                    MATCH (t:Technology {name: $tech_name})
                    MERGE (c)-[r:DISCUSSES]->(t)
                    SET r.frequency = coalesce(r.frequency, 0) + 1
                """, {
                    "conv_id": conv_id,
                    "tech_name": tech
                })
            
            # 提取项目信息
            projects = self._extract_projects(content)
            for project in projects:
                # 创建项目节点
                session.run("""
                    MERGE (p:Project {name: $project_name})
                    SET p.status = 'active',
                        p.last_activity = $timestamp
                """, {
                    "project_name": project,
                    "timestamp": message.get('created_at', '')
                })
                
                # 创建对话-项目关系
                session.run("""
                    MATCH (c:Conversation {id: $conv_id})
                    MATCH (p:Project {name: $project_name})
                    MERGE (c)-[r:RELATES_TO]->(p)
                """, {
                    "conv_id": conv_id,
                    "project_name": project
                })
    
    def _extract_technologies(self, content: str) -> List[str]:
        """从内容中提取技术关键词"""
        tech_keywords = [
            'Python', 'JavaScript', 'React', 'Vue', 'Django', 'Flask',
            'Docker', 'Kubernetes', 'Redis', 'MySQL', 'PostgreSQL',
            'Git', 'GitHub', 'CI/CD', 'AWS', 'Azure', 'Neo4j',
            'MongoDB', 'Elasticsearch', 'Kafka', 'RabbitMQ', 'FastAPI',
            'SQLAlchemy', 'Pandas', 'NumPy', 'TensorFlow', 'PyTorch',
            'ClickHouse', 'MinIO', '量化', 'CZSC', '交易'
        ]
        
        content_lower = content.lower()
        found_techs = []
        
        for tech in tech_keywords:
            if tech.lower() in content_lower:
                found_techs.append(tech)
                
        return found_techs
    
    def _categorize_technology(self, tech: str) -> str:
        """技术分类"""
        categories = {
            'backend': ['Python', 'Django', 'Flask', 'FastAPI', 'SQLAlchemy'],
            'frontend': ['JavaScript', 'React', 'Vue'],
            'database': ['MySQL', 'PostgreSQL', 'MongoDB', 'Redis', 'Neo4j', 'ClickHouse'],
            'devops': ['Docker', 'Kubernetes', 'CI/CD', 'AWS', 'Azure'],
            'data': ['Pandas', 'NumPy', 'TensorFlow', 'PyTorch', 'Elasticsearch'],
            'trading': ['量化', 'CZSC', '交易'],
            'storage': ['MinIO'],
            'version_control': ['Git', 'GitHub']
        }
        
        for category, techs in categories.items():
            if tech in techs:
                return category
        
        return 'other'
    
    def _extract_projects(self, content: str) -> List[str]:
        """从内容中提取项目关键词"""
        project_keywords = [
            '量化交易系统', '数据管理系统', '系统架构', 'Claude对话管理',
            '知识图谱', '项目管理', '自动化', '监控系统', '数据分析'
        ]
        
        content_lower = content.lower()
        found_projects = []
        
        for project in project_keywords:
            if project in content or project.lower() in content_lower:
                found_projects.append(project)
                
        return found_projects
    
    def sync_project_tracking(self):
        """同步项目跟踪数据"""
        tracking_file = self.base_dir / "project_tracking.json"
        if not tracking_file.exists():
            print("❌ 未找到项目跟踪数据文件")
            return False
        
        try:
            with open(tracking_file, 'r', encoding='utf-8') as f:
                tracking_data = json.load(f)
        except Exception as e:
            print(f"❌ 读取项目跟踪数据失败: {e}")
            return False
        
        if not self.test_connection():
            return False
        
        self.driver = GraphDatabase.driver(
            self.neo4j_config["neo4j_uri"],
            auth=(self.neo4j_config["neo4j_user"], 
                  self.neo4j_config["neo4j_password"])
        )
        
        try:
            with self.driver.session() as session:
                # 同步项目数据
                projects = tracking_data.get('projects', {})
                for project_name, project_data in projects.items():
                    # 更新项目节点
                    session.run("""
                        MERGE (p:Project {name: $project_name})
                        SET p.created_at = $created_at,
                            p.last_activity = $last_activity,
                            p.activity_count = $activity_count,
                            p.status = $status
                    """, {
                        "project_name": project_name,
                        "created_at": project_data.get('created_at', ''),
                        "last_activity": project_data.get('last_activity', ''),
                        "activity_count": project_data.get('activity_count', 0),
                        "status": "active" if project_data.get('activity_count', 0) > 0 else "inactive"
                    })
                    
                    # 同步里程碑
                    milestones = project_data.get('milestones_completed', [])
                    for i, milestone in enumerate(milestones):
                        milestone_id = f"{project_name}_{i}"
                        session.run("""
                            MERGE (m:Milestone {id: $milestone_id})
                            SET m.title = $title,
                                m.project = $project_name,
                                m.status = 'completed'
                        """, {
                            "milestone_id": milestone_id,
                            "title": milestone,
                            "project_name": project_name
                        })
                        
                        # 创建项目-里程碑关系
                        session.run("""
                            MATCH (p:Project {name: $project_name})
                            MATCH (m:Milestone {id: $milestone_id})
                            MERGE (p)-[r:HAS_MILESTONE]->(m)
                        """, {
                            "project_name": project_name,
                            "milestone_id": milestone_id
                        })
                
                # 同步技术决策
                decisions = tracking_data.get('technical_decisions', [])
                for i, decision in enumerate(decisions):
                    decision_id = f"decision_{i}_{hash(decision.get('decision', ''))}"
                    session.run("""
                        MERGE (d:Decision {id: $decision_id})
                        SET d.title = $title,
                            d.project = $project,
                            d.timestamp = $timestamp
                    """, {
                        "decision_id": decision_id,
                        "title": decision.get('decision', ''),
                        "project": decision.get('project', ''),
                        "timestamp": decision.get('timestamp', '')
                    })
                    
                    # 创建项目-决策关系
                    if decision.get('project'):
                        session.run("""
                            MATCH (p:Project {name: $project_name})
                            MATCH (d:Decision {id: $decision_id})
                            MERGE (p)-[r:HAS_DECISION]->(d)
                        """, {
                            "project_name": decision.get('project'),
                            "decision_id": decision_id
                        })
                
                print("✅ 项目跟踪数据同步完成")
                return True
                
        except Exception as e:
            print(f"❌ 同步项目跟踪数据失败: {e}")
            return False
        finally:
            if self.driver:
                self.driver.close()
    
    def export_graph_data(self) -> str:
        """导出图数据库数据"""
        if not self.test_connection():
            return ""
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        export_file = self.output_dir / f"neo4j_export_{timestamp}.json"
        
        self.driver = GraphDatabase.driver(
            self.neo4j_config["neo4j_uri"],
            auth=(self.neo4j_config["neo4j_user"], 
                  self.neo4j_config["neo4j_password"])
        )
        
        try:
            with self.driver.session() as session:
                # 导出所有节点和关系
                export_data = {
                    'nodes': {},
                    'relationships': [],
                    'statistics': {}
                }
                
                # 导出项目节点
                projects = session.run("MATCH (p:Project) RETURN p").data()
                export_data['nodes']['projects'] = [dict(p['p']) for p in projects]
                
                # 导出对话节点
                conversations = session.run("MATCH (c:Conversation) RETURN c LIMIT 100").data()
                export_data['nodes']['conversations'] = [dict(c['c']) for c in conversations]
                
                # 导出技术节点
                technologies = session.run("MATCH (t:Technology) RETURN t").data()
                export_data['nodes']['technologies'] = [dict(t['t']) for t in technologies]
                
                # 导出里程碑
                milestones = session.run("MATCH (m:Milestone) RETURN m").data()
                export_data['nodes']['milestones'] = [dict(m['m']) for m in milestones]
                
                # 导出关系
                relationships = session.run("""
                    MATCH (a)-[r]->(b)
                    RETURN type(r) as rel_type, 
                           labels(a)[0] as from_type, 
                           labels(b)[0] as to_type,
                           count(*) as count
                """).data()
                export_data['relationships'] = relationships
                
                # 统计信息
                stats = session.run("""
                    MATCH (n)
                    RETURN labels(n)[0] as node_type, count(*) as count
                """).data()
                export_data['statistics']['node_counts'] = stats
                
                # 保存导出数据
                with open(export_file, 'w', encoding='utf-8') as f:
                    json.dump(export_data, f, ensure_ascii=False, indent=2)
                
                print(f"📄 图数据导出成功: {export_file}")
                return str(export_file)
                
        except Exception as e:
            print(f"❌ 导出图数据失败: {e}")
            return ""
        finally:
            if self.driver:
                self.driver.close()

def main():
    parser = argparse.ArgumentParser(description="Neo4j知识图谱同步工具")
    parser.add_argument('--test-connection', action='store_true',
                       help='测试Neo4j连接')
    parser.add_argument('--init-schema', action='store_true', 
                       help='初始化数据库结构')
    parser.add_argument('--sync-conversations', action='store_true',
                       help='同步对话数据')
    parser.add_argument('--sync-projects', action='store_true',
                       help='同步项目跟踪数据')
    parser.add_argument('--sync-all', action='store_true',
                       help='同步所有数据')
    parser.add_argument('--export', action='store_true',
                       help='导出图数据')
    
    args = parser.parse_args()
    sync_tool = Neo4jSync()
    
    if args.test_connection:
        sync_tool.test_connection()
        
    elif args.init_schema:
        print("🔧 初始化Neo4j数据库结构...")
        sync_tool.init_schema()
        
    elif args.sync_conversations:
        print("📊 同步对话数据到Neo4j...")
        sync_tool.sync_conversations()
        
    elif args.sync_projects:
        print("🏆 同步项目跟踪数据到Neo4j...")
        sync_tool.sync_project_tracking()
        
    elif args.sync_all:
        print("🔄 执行完整数据同步...")
        if sync_tool.init_schema():
            sync_tool.sync_conversations()
            sync_tool.sync_project_tracking()
            print("✅ 完整数据同步完成")
        
    elif args.export:
        print("📤 导出Neo4j图数据...")
        export_file = sync_tool.export_graph_data()
        if export_file:
            print(f"✅ 导出完成: {export_file}")
        
    else:
        print("请指定操作参数。使用 --help 查看帮助信息。")

if __name__ == "__main__":
    main()