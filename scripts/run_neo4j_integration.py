#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: run_neo4j_integration.py
Author: 量化交易系统 - Neo4j集成管理专家
Created: 2025-09-02
Version: 1.0.0

Description:
    Neo4j数据接口集成一键运行脚本
    提供完整的数据导入、验证、查询示例流程
    支持开发和生产环境的不同配置
"""

import asyncio
import json
import logging
import sys
import time
from pathlib import Path
from typing import Dict, Any, Optional
import argparse

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

try:
    from neo4j import GraphDatabase
    from neo4j.exceptions import ServiceUnavailable
except ImportError:
    print("❌ 请安装neo4j依赖: pip install neo4j pydantic pyyaml")
    sys.exit(1)

# 导入项目模块
from scripts.neo4j_api_data_updater import Neo4jApiDataUpdater
from scripts.verify_neo4j_data import Neo4jDataVerifier
from config.neo4j_config import get_neo4j_config, DEVELOPMENT_CONFIG, PRODUCTION_CONFIG

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class Neo4jIntegrationRunner:
    """Neo4j集成运行器"""
    
    def __init__(self, environment: str = "development"):
        """初始化运行器"""
        self.environment = environment
        
        # 根据环境选择配置
        if environment == "production":
            self.config = PRODUCTION_CONFIG
        elif environment == "testing":
            # 测试环境配置
            self.config = get_neo4j_config()
            self.config.database = "test"
        else:
            self.config = DEVELOPMENT_CONFIG
        
        logger.info(f"初始化Neo4j集成运行器 - 环境: {environment}")
    
    def check_neo4j_service(self) -> bool:
        """检查Neo4j服务可用性"""
        logger.info("检查Neo4j服务状态...")
        
        try:
            driver = GraphDatabase.driver(
                self.config.uri,
                auth=(self.config.user, self.config.password),
                **self.config.get_driver_config()
            )
            
            with driver.session() as session:
                result = session.run("CALL dbms.components() YIELD name, versions RETURN name, versions[0] as version")
                components = [dict(record) for record in result]
                
            driver.close()
            
            logger.info("✅ Neo4j服务运行正常")
            for component in components:
                logger.info(f"  - {component['name']}: {component['version']}")
            
            return True
            
        except ServiceUnavailable:
            logger.error("❌ Neo4j服务不可用，请检查服务是否启动")
            logger.info("💡 启动建议:")
            logger.info("  - Docker: docker run -d --name neo4j -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/password neo4j:5.12")
            logger.info("  - 本地安装: neo4j start")
            return False
        except Exception as e:
            logger.error(f"❌ Neo4j连接失败: {str(e)}")
            return False
    
    def show_sample_queries(self):
        """显示示例查询"""
        logger.info("提供Neo4j示例查询...")
        
        sample_queries = [
            {
                "name": "统计各数据源API数量",
                "query": """
                MATCH (d:DataSource)-[:PROVIDES]->(a:ApiInterface)
                RETURN d.name as data_source, 
                       count(a) as total_apis,
                       d.user_points as user_points,
                       d.rate_limit as rate_limit
                ORDER BY total_apis DESC
                """
            },
            {
                "name": "查找高积分要求的API",
                "query": """
                MATCH (a:ApiInterface {data_source: 'tushare'})
                WHERE a.points_required > 1000
                RETURN a.function_name, a.description, a.points_required
                ORDER BY a.points_required DESC
                LIMIT 10
                """
            },
            {
                "name": "分析API实现状态",
                "query": """
                MATCH (a:ApiInterface)
                RETURN a.implementation_status as status, 
                       count(a) as count,
                       round(100.0 * count(a) / count(*), 2) as percentage
                ORDER BY count DESC
                """
            },
            {
                "name": "寻找相似的API接口",
                "query": """
                MATCH (a1:ApiInterface)-[:SIMILAR_TO]-(a2:ApiInterface)
                WHERE a1.data_source <> a2.data_source
                RETURN a1.function_name as api1, a1.data_source as source1,
                       a2.function_name as api2, a2.data_source as source2,
                       a1.description as desc1
                LIMIT 10
                """
            },
            {
                "name": "按类别统计API分布",
                "query": """
                MATCH (c:DataCategory)<-[:BELONGS_TO]-(a:ApiInterface)
                RETURN c.name as category, 
                       count(a) as api_count,
                       c.market_relevance as relevance
                ORDER BY api_count DESC
                """
            }
        ]
        
        print("\n🔍 Neo4j示例查询:")
        print("=" * 50)
        for i, query_info in enumerate(sample_queries, 1):
            print(f"\n{i}. {query_info['name']}")
            print("-" * 30)
            print(query_info['query'].strip())
        
        print(f"\n💡 访问Neo4j Browser: http://localhost:7474")
        print(f"   用户名: {self.config.user}")
        print(f"   密码: {self.config.password}")
    
    def run_performance_test(self) -> Dict[str, Any]:
        """运行性能测试"""
        logger.info("开始Neo4j性能测试...")
        
        try:
            driver = GraphDatabase.driver(
                self.config.uri,
                auth=(self.config.user, self.config.password),
                **self.config.get_driver_config()
            )
            
            performance_results = {}
            
            with driver.session() as session:
                # 测试1: 简单查询性能
                start_time = time.time()
                result = session.run("MATCH (n) RETURN count(n) as total_nodes")
                total_nodes = result.single()['total_nodes']
                simple_query_time = time.time() - start_time
                
                performance_results['simple_query'] = {
                    'total_nodes': total_nodes,
                    'execution_time': round(simple_query_time, 3)
                }
                
                # 测试2: 复杂关系查询性能
                start_time = time.time()
                result = session.run("""
                    MATCH (d:DataSource)-[:PROVIDES]->(a:ApiInterface)-[:BELONGS_TO]->(c:DataCategory)
                    RETURN count(*) as complex_relationships
                """)
                complex_relationships = result.single()['complex_relationships']
                complex_query_time = time.time() - start_time
                
                performance_results['complex_query'] = {
                    'complex_relationships': complex_relationships,
                    'execution_time': round(complex_query_time, 3)
                }
                
                # 测试3: 聚合查询性能
                start_time = time.time()
                result = session.run("""
                    MATCH (d:DataSource)-[:PROVIDES]->(a:ApiInterface)
                    RETURN d.name, count(a) as api_count
                    ORDER BY api_count DESC
                """)
                aggregation_results = [dict(record) for record in result]
                aggregation_time = time.time() - start_time
                
                performance_results['aggregation_query'] = {
                    'results_count': len(aggregation_results),
                    'execution_time': round(aggregation_time, 3)
                }
            
            driver.close()
            
            logger.info("✅ 性能测试完成")
            return performance_results
            
        except Exception as e:
            logger.error(f"❌ 性能测试失败: {str(e)}")
            return {}
    
    async def run_full_integration(self, skip_update: bool = False, 
                                 skip_verification: bool = False) -> bool:
        """运行完整集成流程"""
        logger.info(f"开始Neo4j完整集成流程 - 环境: {self.environment}")
        
        try:
            # 1. 检查Neo4j服务
            if not self.check_neo4j_service():
                return False
            
            # 2. 数据更新 (除非跳过)
            if not skip_update:
                logger.info("步骤1/3: 执行数据更新...")
                updater = Neo4jApiDataUpdater(
                    uri=self.config.uri,
                    user=self.config.user,
                    password=self.config.password
                )
                
                update_success = await updater.run_full_update()
                if not update_success:
                    logger.error("❌ 数据更新失败")
                    return False
                
                logger.info("✅ 数据更新完成")
            else:
                logger.info("⏭️ 跳过数据更新步骤")
            
            # 3. 数据验证 (除非跳过)
            if not skip_verification:
                logger.info("步骤2/3: 执行数据验证...")
                verifier = Neo4jDataVerifier()
                verification_result = verifier.run_full_verification()
                
                if not verification_result['success']:
                    logger.warning("⚠️ 数据验证发现问题，但继续执行")
                else:
                    logger.info("✅ 数据验证通过")
            else:
                logger.info("⏭️ 跳过数据验证步骤")
            
            # 4. 性能测试
            logger.info("步骤3/3: 执行性能测试...")
            performance_results = self.run_performance_test()
            
            if performance_results:
                logger.info("✅ 性能测试完成")
                logger.info(f"  - 节点总数: {performance_results.get('simple_query', {}).get('total_nodes', 'N/A')}")
                logger.info(f"  - 简单查询时间: {performance_results.get('simple_query', {}).get('execution_time', 'N/A')}秒")
                logger.info(f"  - 复杂查询时间: {performance_results.get('complex_query', {}).get('execution_time', 'N/A')}秒")
            
            # 5. 显示使用指南
            self.show_sample_queries()
            
            logger.info("🎉 Neo4j集成流程完成!")
            return True
            
        except Exception as e:
            logger.error(f"❌ 集成流程失败: {str(e)}")
            return False
    
    def generate_status_report(self) -> Dict[str, Any]:
        """生成状态报告"""
        logger.info("生成Neo4j系统状态报告...")
        
        report = {
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'environment': self.environment,
            'config': {
                'uri': self.config.uri,
                'database': self.config.database,
                'max_pool_size': self.config.max_connection_pool_size,
                'query_timeout': self.config.query_timeout
            }
        }
        
        try:
            # 检查服务状态
            service_available = self.check_neo4j_service()
            report['service_status'] = 'available' if service_available else 'unavailable'
            
            if service_available:
                # 运行快速验证
                verifier = Neo4jDataVerifier()
                verification_result = verifier.run_full_verification()
                
                report['data_health'] = {
                    'tests_passed': verification_result['results'].get('tests_passed', 0),
                    'tests_failed': verification_result['results'].get('tests_failed', 0),
                    'warnings': verification_result['results'].get('warnings', 0),
                    'success_rate': verification_result['results'].get('success_rate', 0)
                }
                
                # 运行性能测试
                performance_results = self.run_performance_test()
                report['performance'] = performance_results
            
        except Exception as e:
            report['error'] = str(e)
        
        return report

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Neo4j数据接口集成运行器")
    parser.add_argument(
        "--environment", 
        choices=['development', 'production', 'testing'],
        default='development',
        help="运行环境"
    )
    parser.add_argument(
        "--skip-update",
        action='store_true',
        help="跳过数据更新步骤"
    )
    parser.add_argument(
        "--skip-verification",
        action='store_true', 
        help="跳过数据验证步骤"
    )
    parser.add_argument(
        "--status-only",
        action='store_true',
        help="仅生成状态报告"
    )
    parser.add_argument(
        "--queries-only",
        action='store_true',
        help="仅显示示例查询"
    )
    
    args = parser.parse_args()
    
    # 创建运行器
    runner = Neo4jIntegrationRunner(args.environment)
    
    # 根据参数执行不同操作
    if args.status_only:
        logger.info("生成状态报告...")
        report = runner.generate_status_report()
        
        # 保存报告
        report_file = project_root / f"neo4j_status_report_{args.environment}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        print(f"\n📋 状态报告已保存到: {report_file}")
        
        # 显示关键信息
        print(f"\n📊 系统状态摘要:")
        print(f"  - 环境: {report['environment']}")
        print(f"  - 服务状态: {report.get('service_status', '未知')}")
        if 'data_health' in report:
            health = report['data_health']
            print(f"  - 数据健康度: {health.get('success_rate', 0)}%")
            print(f"  - 通过测试: {health.get('tests_passed', 0)}")
            print(f"  - 失败测试: {health.get('tests_failed', 0)}")
        
        return 0 if report.get('service_status') == 'available' else 1
    
    elif args.queries_only:
        logger.info("显示示例查询...")
        runner.show_sample_queries()
        return 0
    
    else:
        # 运行完整集成流程
        logger.info("启动Neo4j数据接口集成...")
        
        try:
            result = asyncio.run(runner.run_full_integration(
                skip_update=args.skip_update,
                skip_verification=args.skip_verification
            ))
            
            if result:
                print("\n🎉 Neo4j数据接口集成成功!")
                print("🔗 可通过以下方式访问:")
                print(f"   - Neo4j Browser: http://localhost:7474")
                print(f"   - 用户名: {runner.config.user}")
                print("   - 查询示例请运行: python scripts/run_neo4j_integration.py --queries-only")
                return 0
            else:
                print("\n💥 Neo4j数据接口集成失败!")
                print("📋 请检查日志输出和系统配置")
                return 1
                
        except KeyboardInterrupt:
            logger.info("用户中断操作")
            return 1
        except Exception as e:
            logger.error(f"集成过程发生异常: {str(e)}")
            return 1

if __name__ == "__main__":
    exit(main())