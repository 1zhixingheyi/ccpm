#!/usr/bin/env python3
"""
Neo4j知识图谱查询示例脚本
提供各种常用查询功能，帮助探索和分析量化交易项目

Author: 量化团队
Created: 2025-09-11
"""

import sys
from pathlib import Path
from typing import Dict, List, Any
from neo4j import GraphDatabase
import pandas as pd
from datetime import datetime
import json

# 添加项目根目录到Python路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.neo4j_config import get_neo4j_config

class Neo4jQueryExamples:
    """Neo4j查询示例集合"""
    
    def __init__(self):
        config = get_neo4j_config()
        self.driver = GraphDatabase.driver(
            config.uri,
            auth=(config.user, config.password)
        )
    
    def close(self):
        """关闭连接"""
        self.driver.close()
    
    def execute_query(self, query: str, parameters: Dict = None) -> List[Dict]:
        """执行Cypher查询"""
        with self.driver.session() as session:
            result = session.run(query, parameters or {})
            return [record.data() for record in result]
    
    def show_project_overview(self) -> Dict[str, Any]:
        """显示项目概览统计"""
        print("📊 项目知识图谱概览")
        print("=" * 50)
        
        queries = {
            "总节点数": "MATCH (n) RETURN count(n) as count",
            "总关系数": "MATCH ()-[r]->() RETURN count(r) as count",
            "文件节点数": "MATCH (f:File) RETURN count(f) as count",
            "Python文件数": "MATCH (f:File) WHERE f.name ENDS WITH '.py' RETURN count(f) as count",
            "函数节点数": "MATCH (func:Function) RETURN count(func) as count",
            "类节点数": "MATCH (cls:Class) RETURN count(cls) as count",
            "策略节点数": "MATCH (s:Strategy) RETURN count(s) as count",
            "数据源节点数": "MATCH (d:DataSource) RETURN count(d) as count"
        }
        
        overview = {}
        for name, query in queries.items():
            result = self.execute_query(query)
            count = result[0]['count'] if result else 0
            overview[name] = count
            print(f"  {name}: {count}")
        
        print()
        return overview
    
    def find_strategies_by_status(self, status: str = None) -> List[Dict]:
        """查找特定状态的策略"""
        if status:
            query = """
            MATCH (s:Strategy)
            WHERE s.status = $status
            RETURN s.name, s.status, s.description, s.created_date
            ORDER BY s.created_date DESC
            """
            results = self.execute_query(query, {"status": status})
            print(f"🎯 状态为'{status}'的策略:")
        else:
            query = """
            MATCH (s:Strategy)
            RETURN s.name, s.status, s.description, s.created_date
            ORDER BY s.status, s.created_date DESC
            """
            results = self.execute_query(query)
            print("🎯 所有策略:")
        
        print("-" * 60)
        for result in results:
            print(f"  策略: {result.get('s.name', 'N/A')}")
            print(f"  状态: {result.get('s.status', 'N/A')}")
            print(f"  描述: {result.get('s.description', 'N/A')}")
            print(f"  创建日期: {result.get('s.created_date', 'N/A')}")
            print("-" * 30)
        
        return results
    
    def find_files_by_layer(self, layer: str) -> List[Dict]:
        """查找特定层级的文件"""
        query = """
        MATCH (f:File)
        WHERE f.path CONTAINS $layer
        RETURN f.name, f.path, f.file_type, f.modified_time, f.size
        ORDER BY f.modified_time DESC
        LIMIT 20
        """
        results = self.execute_query(query, {"layer": layer})
        
        print(f"🗂️ {layer}层文件 (最近20个):")
        print("-" * 80)
        for result in results:
            print(f"  文件: {result.get('f.name', 'N/A')}")
            print(f"  路径: {result.get('f.path', 'N/A')}")
            print(f"  类型: {result.get('f.file_type', 'N/A')}")
            print(f"  修改时间: {result.get('f.modified_time', 'N/A')}")
            print(f"  大小: {result.get('f.size', 0)} bytes")
            print("-" * 40)
        
        return results
    
    def analyze_function_dependencies(self, function_name: str = None) -> List[Dict]:
        """分析函数依赖关系"""
        if function_name:
            query = """
            MATCH (f:Function {name: $function_name})
            OPTIONAL MATCH (f)-[r:CALLS]->(called:Function)
            OPTIONAL MATCH (caller:Function)-[:CALLS]->(f)
            RETURN f.name as function,
                   collect(DISTINCT called.name) as calls,
                   collect(DISTINCT caller.name) as called_by
            """
            results = self.execute_query(query, {"function_name": function_name})
            print(f"🔗 函数'{function_name}'的依赖分析:")
        else:
            query = """
            MATCH (f:Function)-[r:CALLS]->(called:Function)
            WITH f, count(r) as call_count
            WHERE call_count > 2
            RETURN f.name as function, call_count
            ORDER BY call_count DESC
            LIMIT 10
            """
            results = self.execute_query(query)
            print("🔗 调用最频繁的函数 (Top 10):")
        
        print("-" * 60)
        for result in results:
            if function_name:
                print(f"  函数: {result['function']}")
                print(f"  调用的函数: {', '.join(result['calls']) if result['calls'] else '无'}")
                print(f"  被调用者: {', '.join(result['called_by']) if result['called_by'] else '无'}")
            else:
                print(f"  函数: {result['function']} (调用次数: {result['call_count']})")
        print()
        
        return results
    
    def find_related_files(self, file_name: str) -> List[Dict]:
        """查找与指定文件相关的文件"""
        query = """
        MATCH (f:File {name: $file_name})
        OPTIONAL MATCH (f)-[r1]-(related:File)
        OPTIONAL MATCH (f)<-[:DEFINED_IN]-(func:Function)-[:CALLS]->()<-[:DEFINED_IN]-(rf:File)
        RETURN DISTINCT 
            related.name as related_file,
            related.path as related_path,
            type(r1) as relationship_type,
            rf.name as function_related_file
        """
        results = self.execute_query(query, {"file_name": file_name})
        
        print(f"🔍 与文件'{file_name}'相关的文件:")
        print("-" * 60)
        for result in results:
            if result.get('related_file'):
                print(f"  相关文件: {result['related_file']}")
                print(f"  路径: {result['related_path']}")
                print(f"  关系类型: {result['relationship_type']}")
            if result.get('function_related_file'):
                print(f"  通过函数关联: {result['function_related_file']}")
            print("-" * 30)
        
        return results
    
    def search_by_keyword(self, keyword: str) -> List[Dict]:
        """按关键词搜索节点"""
        query = """
        MATCH (n)
        WHERE n.name CONTAINS $keyword 
           OR n.description CONTAINS $keyword
           OR n.docstring CONTAINS $keyword
        RETURN labels(n) as node_type, n.name as name, 
               n.description as description, n.path as path
        LIMIT 50
        """
        results = self.execute_query(query, {"keyword": keyword})
        
        print(f"🔍 包含关键词'{keyword}'的节点:")
        print("-" * 60)
        for result in results:
            print(f"  类型: {', '.join(result['node_type'])}")
            print(f"  名称: {result.get('name', 'N/A')}")
            print(f"  描述: {result.get('description', 'N/A')[:100]}...")
            if result.get('path'):
                print(f"  路径: {result['path']}")
            print("-" * 30)
        
        return results
    
    def get_data_flow_analysis(self) -> List[Dict]:
        """分析数据流向"""
        query = """
        MATCH path = (source:DataSource)-[*1..3]-(target)
        WHERE target:Strategy OR target:Function
        RETURN 
            source.name as data_source,
            target.name as target_name,
            labels(target) as target_type,
            length(path) as path_length
        ORDER BY path_length, source.name
        LIMIT 20
        """
        results = self.execute_query(query)
        
        print("📈 数据流分析 (数据源到策略/函数):")
        print("-" * 60)
        for result in results:
            print(f"  数据源: {result['data_source']}")
            print(f"  目标: {result['target_name']} ({', '.join(result['target_type'])})")
            print(f"  路径长度: {result['path_length']}")
            print("-" * 30)
        
        return results
    
    def generate_graph_report(self) -> str:
        """生成完整的知识图谱报告"""
        report_lines = [
            "# 量化交易知识图谱分析报告",
            f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "## 📊 整体概览"
        ]
        
        # 添加概览统计
        overview = self.show_project_overview()
        for key, value in overview.items():
            report_lines.append(f"- **{key}**: {value}")
        
        report_lines.extend([
            "",
            "## 🎯 策略状态分布",
            ""
        ])
        
        # 策略分析
        strategies = self.find_strategies_by_status()
        status_counts = {}
        for strategy in strategies:
            status = strategy.get('s.status', 'unknown')
            status_counts[status] = status_counts.get(status, 0) + 1
        
        for status, count in status_counts.items():
            report_lines.append(f"- **{status}**: {count}个策略")
        
        report_lines.extend([
            "",
            "## 🏗️ 五层架构分析",
            ""
        ])
        
        # 五层架构文件统计
        layers = ["L_UI", "L_GATEWAY", "L_SERVICE", "L_ADAPTER", "L_STORAGE"]
        for layer in layers:
            files = self.find_files_by_layer(layer)
            report_lines.append(f"- **{layer}层**: {len(files)}个文件")
        
        report_lines.extend([
            "",
            "---",
            "*由Neo4j知识图谱分析系统生成*"
        ])
        
        return "\n".join(report_lines)

def interactive_menu():
    """交互式查询菜单"""
    query_engine = Neo4jQueryExamples()
    
    try:
        while True:
            print("\n" + "=" * 60)
            print("🧠 Neo4j知识图谱查询工具")
            print("=" * 60)
            print("1. 项目概览统计")
            print("2. 查看所有策略")
            print("3. 按状态查找策略")
            print("4. 查看特定层级文件")
            print("5. 分析函数依赖")
            print("6. 查找文件关联")
            print("7. 关键词搜索")
            print("8. 数据流分析")
            print("9. 生成完整报告")
            print("0. 退出")
            print("-" * 60)
            
            choice = input("请选择操作 (0-9): ").strip()
            
            if choice == "0":
                print("👋 再见！")
                break
            elif choice == "1":
                query_engine.show_project_overview()
            elif choice == "2":
                query_engine.find_strategies_by_status()
            elif choice == "3":
                status = input("请输入策略状态 (如: development, testing, completed): ").strip()
                query_engine.find_strategies_by_status(status)
            elif choice == "4":
                layer = input("请输入层级名称 (如: L_SERVICE, L_STORAGE): ").strip()
                query_engine.find_files_by_layer(layer)
            elif choice == "5":
                func_name = input("请输入函数名称 (留空查看热门函数): ").strip()
                query_engine.analyze_function_dependencies(func_name or None)
            elif choice == "6":
                file_name = input("请输入文件名: ").strip()
                query_engine.find_related_files(file_name)
            elif choice == "7":
                keyword = input("请输入搜索关键词: ").strip()
                query_engine.search_by_keyword(keyword)
            elif choice == "8":
                query_engine.get_data_flow_analysis()
            elif choice == "9":
                report = query_engine.generate_graph_report()
                print(report)
                
                # 保存报告
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                report_path = f"E:/AI/知识库/量化交易/reports/graph_analysis_report_{timestamp}.md"
                Path(report_path).parent.mkdir(exist_ok=True)
                
                with open(report_path, 'w', encoding='utf-8') as f:
                    f.write(report)
                print(f"\n📋 报告已保存至: {report_path}")
            else:
                print("❌ 无效选择，请重试")
            
            input("\n按回车键继续...")
    
    finally:
        query_engine.close()

def main():
    """主函数"""
    print("🚀 启动Neo4j知识图谱查询工具...")
    
    try:
        interactive_menu()
    except KeyboardInterrupt:
        print("\n\n👋 用户取消操作")
    except Exception as e:
        print(f"\n❌ 程序异常: {e}")

if __name__ == "__main__":
    main()