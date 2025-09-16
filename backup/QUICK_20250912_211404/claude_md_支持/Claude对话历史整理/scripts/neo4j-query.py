#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Neo4j知识图谱查询工具
功能：查询和分析Neo4j中的Claude对话知识图谱
位置：scripts目录下的Neo4j查询工具
"""

import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
import argparse

try:
    from neo4j import GraphDatabase
except ImportError:
    print("❌ 未安装neo4j库，请运行: pip install neo4j")
    sys.exit(1)

class Neo4jQuery:
    def __init__(self):
        self.base_dir = Path(__file__).parent.parent  # Claude对话历史整理目录
        self.config_file = self.base_dir / "conversation_manager_config.json"
        self.output_dir = self.base_dir / "output_directories" / "neo4j_queries"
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
    
    def connect(self) -> bool:
        """连接Neo4j数据库"""
        try:
            self.driver = GraphDatabase.driver(
                self.neo4j_config["neo4j_uri"],
                auth=(self.neo4j_config["neo4j_user"], 
                      self.neo4j_config["neo4j_password"])
            )
            return True
        except Exception as e:
            print(f"❌ Neo4j连接失败: {e}")
            return False
    
    def disconnect(self):
        """断开Neo4j连接"""
        if self.driver:
            self.driver.close()
    
    def query_project_overview(self) -> Dict:
        """查询项目总览"""
        if not self.connect():
            return {}
        
        try:
            with self.driver.session() as session:
                # 项目统计
                project_stats = session.run("""
                    MATCH (p:Project)
                    RETURN p.name as project_name,
                           p.status as status,
                           p.activity_count as activity_count,
                           p.last_activity as last_activity
                    ORDER BY p.activity_count DESC
                """).data()
                
                # 技术统计
                tech_stats = session.run("""
                    MATCH (t:Technology)
                    OPTIONAL MATCH (c:Conversation)-[:DISCUSSES]->(t)
                    RETURN t.name as tech_name,
                           t.category as category,
                           count(c) as discussion_count
                    ORDER BY discussion_count DESC
                """).data()
                
                # 里程碑统计
                milestone_stats = session.run("""
                    MATCH (p:Project)-[:HAS_MILESTONE]->(m:Milestone)
                    WHERE m.status = 'completed'
                    RETURN p.name as project_name,
                           count(m) as completed_milestones
                    ORDER BY completed_milestones DESC
                """).data()
                
                return {
                    "projects": project_stats,
                    "technologies": tech_stats,
                    "milestones": milestone_stats,
                    "query_time": datetime.now().isoformat()
                }
                
        except Exception as e:
            print(f"❌ 查询项目总览失败: {e}")
            return {}
        finally:
            self.disconnect()
    
    def query_project_details(self, project_name: str) -> Dict:
        """查询特定项目详情"""
        if not self.connect():
            return {}
        
        try:
            with self.driver.session() as session:
                # 项目基本信息
                project_info = session.run("""
                    MATCH (p:Project {name: $project_name})
                    RETURN p
                """, project_name=project_name).single()
                
                if not project_info:
                    return {"error": f"项目 '{project_name}' 不存在"}
                
                # 项目相关技术
                project_techs = session.run("""
                    MATCH (p:Project {name: $project_name})
                    MATCH (c:Conversation)-[:RELATES_TO]->(p)
                    MATCH (c)-[:DISCUSSES]->(t:Technology)
                    RETURN t.name as tech_name,
                           t.category as category,
                           count(*) as usage_count
                    ORDER BY usage_count DESC
                """, project_name=project_name).data()
                
                # 项目里程碑
                project_milestones = session.run("""
                    MATCH (p:Project {name: $project_name})-[:HAS_MILESTONE]->(m:Milestone)
                    RETURN m.title as milestone_title,
                           m.status as status
                    ORDER BY m.title
                """, project_name=project_name).data()
                
                # 项目决策
                project_decisions = session.run("""
                    MATCH (p:Project {name: $project_name})-[:HAS_DECISION]->(d:Decision)
                    RETURN d.title as decision_title,
                           d.timestamp as decision_time
                    ORDER BY d.timestamp DESC
                """, project_name=project_name).data()
                
                # 相关对话
                related_conversations = session.run("""
                    MATCH (p:Project {name: $project_name})
                    MATCH (c:Conversation)-[:RELATES_TO]->(p)
                    RETURN c.id as conversation_id,
                           c.title as conversation_title,
                           c.created_at as created_at
                    ORDER BY c.created_at DESC
                    LIMIT 10
                """, project_name=project_name).data()
                
                return {
                    "project_info": dict(project_info["p"]),
                    "technologies": project_techs,
                    "milestones": project_milestones,
                    "decisions": project_decisions,
                    "related_conversations": related_conversations,
                    "query_time": datetime.now().isoformat()
                }
                
        except Exception as e:
            print(f"❌ 查询项目详情失败: {e}")
            return {"error": str(e)}
        finally:
            self.disconnect()
    
    def query_technology_usage(self) -> Dict:
        """查询技术使用情况"""
        if not self.connect():
            return {}
        
        try:
            with self.driver.session() as session:
                # 技术使用统计
                tech_usage = session.run("""
                    MATCH (t:Technology)
                    OPTIONAL MATCH (c:Conversation)-[:DISCUSSES]->(t)
                    OPTIONAL MATCH (p:Project)<-[:RELATES_TO]-(c)
                    RETURN t.name as technology,
                           t.category as category,
                           count(DISTINCT c) as conversation_count,
                           count(DISTINCT p) as project_count,
                           collect(DISTINCT p.name) as projects
                    ORDER BY conversation_count DESC
                """).data()
                
                # 技术组合分析
                tech_combinations = session.run("""
                    MATCH (c:Conversation)-[:DISCUSSES]->(t1:Technology)
                    MATCH (c)-[:DISCUSSES]->(t2:Technology)
                    WHERE t1.name < t2.name
                    RETURN t1.name as tech1,
                           t2.name as tech2,
                           count(c) as combination_count
                    ORDER BY combination_count DESC
                    LIMIT 20
                """).data()
                
                return {
                    "technology_usage": tech_usage,
                    "technology_combinations": tech_combinations,
                    "query_time": datetime.now().isoformat()
                }
                
        except Exception as e:
            print(f"❌ 查询技术使用情况失败: {e}")
            return {}
        finally:
            self.disconnect()
    
    def query_conversation_network(self, days: int = 30) -> Dict:
        """查询对话网络分析"""
        if not self.connect():
            return {}
        
        cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
        
        try:
            with self.driver.session() as session:
                # 最近活跃对话
                recent_conversations = session.run("""
                    MATCH (c:Conversation)
                    WHERE c.created_at >= $cutoff_date
                    RETURN c.id as conversation_id,
                           c.title as title,
                           c.created_at as created_at,
                           c.message_count as message_count
                    ORDER BY c.created_at DESC
                    LIMIT 50
                """, cutoff_date=cutoff_date).data()
                
                # 对话-项目关联网络
                conversation_projects = session.run("""
                    MATCH (c:Conversation)-[:RELATES_TO]->(p:Project)
                    WHERE c.created_at >= $cutoff_date
                    RETURN c.title as conversation,
                           p.name as project,
                           c.created_at as timestamp
                    ORDER BY c.created_at DESC
                """, cutoff_date=cutoff_date).data()
                
                # 对话-技术关联网络
                conversation_techs = session.run("""
                    MATCH (c:Conversation)-[:DISCUSSES]->(t:Technology)
                    WHERE c.created_at >= $cutoff_date
                    RETURN c.title as conversation,
                           t.name as technology,
                           t.category as tech_category
                    ORDER BY c.created_at DESC
                """, cutoff_date=cutoff_date).data()
                
                return {
                    "recent_conversations": recent_conversations,
                    "conversation_projects": conversation_projects,
                    "conversation_technologies": conversation_techs,
                    "analysis_period_days": days,
                    "query_time": datetime.now().isoformat()
                }
                
        except Exception as e:
            print(f"❌ 查询对话网络失败: {e}")
            return {}
        finally:
            self.disconnect()
    
    def query_knowledge_paths(self, start_concept: str, end_concept: str) -> Dict:
        """查询知识路径"""
        if not self.connect():
            return {}
        
        try:
            with self.driver.session() as session:
                # 查找最短路径
                knowledge_paths = session.run("""
                    MATCH path = shortestPath((start)-[*]-(end))
                    WHERE (start.name = $start_concept OR start.title = $start_concept)
                    AND (end.name = $end_concept OR end.title = $end_concept)
                    RETURN path
                    LIMIT 5
                """, start_concept=start_concept, end_concept=end_concept).data()
                
                # 查找相关连接
                related_connections = session.run("""
                    MATCH (start)-[r]-(intermediate)-[r2]-(end)
                    WHERE (start.name = $start_concept OR start.title = $start_concept)
                    AND (end.name = $end_concept OR end.title = $end_concept)
                    RETURN start, type(r) as relation1, intermediate, 
                           type(r2) as relation2, end
                    LIMIT 10
                """, start_concept=start_concept, end_concept=end_concept).data()
                
                return {
                    "knowledge_paths": [str(path["path"]) for path in knowledge_paths],
                    "related_connections": related_connections,
                    "start_concept": start_concept,
                    "end_concept": end_concept,
                    "query_time": datetime.now().isoformat()
                }
                
        except Exception as e:
            print(f"❌ 查询知识路径失败: {e}")
            return {}
        finally:
            self.disconnect()
    
    def query_custom_cypher(self, cypher_query: str) -> Dict:
        """执行自定义Cypher查询"""
        if not self.connect():
            return {}
        
        try:
            with self.driver.session() as session:
                result = session.run(cypher_query).data()
                
                return {
                    "query": cypher_query,
                    "results": result,
                    "result_count": len(result),
                    "query_time": datetime.now().isoformat()
                }
                
        except Exception as e:
            print(f"❌ 执行自定义查询失败: {e}")
            return {"error": str(e), "query": cypher_query}
        finally:
            self.disconnect()
    
    def generate_insights_report(self) -> str:
        """生成知识图谱洞察报告"""
        print("🔍 生成知识图谱洞察报告...")
        
        # 收集各种分析数据
        project_overview = self.query_project_overview()
        tech_usage = self.query_technology_usage()
        conversation_network = self.query_conversation_network(30)
        
        # 生成报告
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = self.output_dir / f"neo4j_insights_{timestamp}.md"
        
        report = []
        report.append("# 🧠 Neo4j知识图谱洞察报告\n\n")
        report.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        report.append(f"**数据源**: Claude对话记录知识图谱\n\n")
        
        # 项目洞察
        report.append("## 📊 项目发展洞察\n\n")
        if project_overview.get("projects"):
            report.append("### 🏆 活跃项目排行\n\n")
            for i, project in enumerate(project_overview["projects"][:5], 1):
                report.append(f"{i}. **{project['project_name']}** - 活动次数: {project.get('activity_count', 0)}\n")
                report.append(f"   - 状态: {project.get('status', 'unknown')}\n")
                report.append(f"   - 最后活动: {project.get('last_activity', 'N/A')}\n")
            report.append("\n")
            
            # 里程碑成就
            if project_overview.get("milestones"):
                report.append("### 🎯 项目里程碑成就\n\n")
                for milestone in project_overview["milestones"]:
                    report.append(f"- **{milestone['project_name']}**: {milestone['completed_milestones']} 个里程碑\n")
                report.append("\n")
        
        # 技术洞察
        report.append("## 💻 技术应用洞察\n\n")
        if tech_usage.get("technology_usage"):
            report.append("### 🔥 热门技术排行\n\n")
            for i, tech in enumerate(tech_usage["technology_usage"][:10], 1):
                report.append(f"{i}. **{tech['technology']}** ({tech.get('category', 'other')})\n")
                report.append(f"   - 讨论次数: {tech.get('conversation_count', 0)}\n")
                report.append(f"   - 涉及项目: {tech.get('project_count', 0)} 个\n")
                if tech.get('projects'):
                    report.append(f"   - 项目列表: {', '.join(tech['projects'])}\n")
            report.append("\n")
            
            # 技术组合分析
            if tech_usage.get("technology_combinations"):
                report.append("### 🔗 常见技术组合\n\n")
                for combo in tech_usage["technology_combinations"][:10]:
                    report.append(f"- **{combo['tech1']}** + **{combo['tech2']}**: {combo['combination_count']} 次\n")
                report.append("\n")
        
        # 对话网络洞察
        report.append("## 💬 对话活动洞察\n\n")
        if conversation_network.get("recent_conversations"):
            report.append("### 📈 最近30天活动概况\n\n")
            total_conversations = len(conversation_network["recent_conversations"])
            total_messages = sum(c.get('message_count', 0) for c in conversation_network["recent_conversations"])
            report.append(f"- **对话总数**: {total_conversations}\n")
            report.append(f"- **消息总数**: {total_messages}\n")
            report.append(f"- **平均每个对话消息数**: {total_messages/total_conversations:.1f}\n\n")
            
            # 最活跃的对话
            report.append("### 🎯 最活跃对话\n\n")
            sorted_conversations = sorted(
                conversation_network["recent_conversations"], 
                key=lambda x: x.get('message_count', 0), 
                reverse=True
            )
            for i, conv in enumerate(sorted_conversations[:5], 1):
                report.append(f"{i}. **{conv.get('title', 'Untitled')}** - {conv.get('message_count', 0)} 条消息\n")
                report.append(f"   - 时间: {conv.get('created_at', 'N/A')}\n")
            report.append("\n")
        
        # 知识关联分析
        report.append("## 🕸️ 知识关联网络\n\n")
        if conversation_network.get("conversation_projects"):
            project_activity = {}
            for relation in conversation_network["conversation_projects"]:
                project = relation['project']
                if project not in project_activity:
                    project_activity[project] = 0
                project_activity[project] += 1
            
            report.append("### 🎯 项目活跃度（最近30天）\n\n")
            sorted_projects = sorted(project_activity.items(), key=lambda x: x[1], reverse=True)
            for project, count in sorted_projects:
                report.append(f"- **{project}**: {count} 次对话提及\n")
            report.append("\n")
        
        # 建议和洞察
        report.append("## 💡 智能洞察建议\n\n")
        
        # 基于数据生成建议
        if project_overview.get("projects"):
            active_projects = [p for p in project_overview["projects"] if p.get('activity_count', 0) > 0]
            inactive_projects = [p for p in project_overview["projects"] if p.get('activity_count', 0) == 0]
            
            report.append(f"### 📊 项目管理建议\n\n")
            report.append(f"- **活跃项目**: {len(active_projects)} 个项目正在积极开发\n")
            report.append(f"- **停滞项目**: {len(inactive_projects)} 个项目可能需要关注\n")
            
            if inactive_projects:
                report.append("- **建议重点关注的停滞项目**:\n")
                for project in inactive_projects[:3]:
                    report.append(f"  - {project['project_name']}\n")
            report.append("\n")
        
        if tech_usage.get("technology_usage"):
            report.append("### 🔧 技术发展建议\n\n")
            top_techs = [t['technology'] for t in tech_usage["technology_usage"][:5]]
            report.append("- **核心技术栈**: " + ", ".join(top_techs) + "\n")
            report.append("- **建议**: 继续深化这些技术的应用和整合\n")
            
            categories = {}
            for tech in tech_usage["technology_usage"]:
                category = tech.get('category', 'other')
                if category not in categories:
                    categories[category] = 0
                categories[category] += tech.get('conversation_count', 0)
            
            top_category = max(categories.items(), key=lambda x: x[1])
            report.append(f"- **重点技术领域**: {top_category[0]} (讨论度: {top_category[1]})\n")
            report.append("\n")
        
        # 保存报告
        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(''.join(report))
            print(f"✅ 洞察报告已生成: {report_file}")
            return str(report_file)
        except Exception as e:
            print(f"❌ 保存洞察报告失败: {e}")
            return ""
    
    def save_query_result(self, result: Dict, filename: str) -> str:
        """保存查询结果到JSON文件"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            result_file = self.output_dir / f"{filename}_{timestamp}.json"
            
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            
            print(f"📄 查询结果已保存: {result_file}")
            return str(result_file)
        except Exception as e:
            print(f"❌ 保存查询结果失败: {e}")
            return ""

def main():
    parser = argparse.ArgumentParser(description="Neo4j知识图谱查询工具")
    parser.add_argument('--project-overview', action='store_true',
                       help='查询项目总览')
    parser.add_argument('--project-details', type=str,
                       help='查询特定项目详情')
    parser.add_argument('--technology-usage', action='store_true',
                       help='查询技术使用情况')
    parser.add_argument('--conversation-network', type=int, default=30,
                       help='查询对话网络（指定天数，默认30天）')
    parser.add_argument('--knowledge-paths', nargs=2, metavar=('START', 'END'),
                       help='查询两个概念之间的知识路径')
    parser.add_argument('--custom-query', type=str,
                       help='执行自定义Cypher查询')
    parser.add_argument('--insights-report', action='store_true',
                       help='生成综合洞察报告')
    parser.add_argument('--save-result', action='store_true',
                       help='保存查询结果到文件')
    
    args = parser.parse_args()
    query_tool = Neo4jQuery()
    
    if args.project_overview:
        print("📊 查询项目总览...")
        result = query_tool.query_project_overview()
        if result:
            print(json.dumps(result, ensure_ascii=False, indent=2))
            if args.save_result:
                query_tool.save_query_result(result, "project_overview")
    
    elif args.project_details:
        print(f"🔍 查询项目详情: {args.project_details}")
        result = query_tool.query_project_details(args.project_details)
        if result:
            print(json.dumps(result, ensure_ascii=False, indent=2))
            if args.save_result:
                query_tool.save_query_result(result, f"project_details_{args.project_details}")
    
    elif args.technology_usage:
        print("💻 查询技术使用情况...")
        result = query_tool.query_technology_usage()
        if result:
            print(json.dumps(result, ensure_ascii=False, indent=2))
            if args.save_result:
                query_tool.save_query_result(result, "technology_usage")
    
    elif args.conversation_network:
        print(f"💬 查询对话网络（最近{args.conversation_network}天）...")
        result = query_tool.query_conversation_network(args.conversation_network)
        if result:
            print(json.dumps(result, ensure_ascii=False, indent=2))
            if args.save_result:
                query_tool.save_query_result(result, "conversation_network")
    
    elif args.knowledge_paths:
        start, end = args.knowledge_paths
        print(f"🕸️ 查询知识路径: {start} -> {end}")
        result = query_tool.query_knowledge_paths(start, end)
        if result:
            print(json.dumps(result, ensure_ascii=False, indent=2))
            if args.save_result:
                query_tool.save_query_result(result, f"knowledge_paths_{start}_{end}")
    
    elif args.custom_query:
        print(f"🔧 执行自定义查询...")
        result = query_tool.query_custom_cypher(args.custom_query)
        if result:
            print(json.dumps(result, ensure_ascii=False, indent=2))
            if args.save_result:
                query_tool.save_query_result(result, "custom_query")
    
    elif args.insights_report:
        print("🧠 生成综合洞察报告...")
        report_file = query_tool.generate_insights_report()
        if report_file:
            print(f"✅ 洞察报告生成完成: {report_file}")
    
    else:
        print("请指定查询类型。使用 --help 查看帮助信息。")

if __name__ == "__main__":
    main()