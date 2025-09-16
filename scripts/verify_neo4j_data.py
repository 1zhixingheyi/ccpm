#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: verify_neo4j_data.py
Author: 量化交易系统 - Neo4j数据验证专家
Created: 2025-09-02
Version: 1.0.0

Description:
    Neo4j API数据验证脚本
    验证数据完整性、一致性和质量
    提供详细的数据健康报告
"""

import json
import logging
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import asyncio

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

try:
    from neo4j import GraphDatabase
    from neo4j.exceptions import ServiceUnavailable
except ImportError:
    print("请安装neo4j依赖: pip install neo4j")
    sys.exit(1)

# 导入配置
from config.neo4j_config import get_neo4j_config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class Neo4jDataVerifier:
    """Neo4j数据验证器"""
    
    def __init__(self):
        """初始化验证器"""
        self.config = get_neo4j_config()
        self.driver = None
        self.verification_results = {
            'timestamp': datetime.now().isoformat(),
            'tests_passed': 0,
            'tests_failed': 0,
            'warnings': 0,
            'details': []
        }
    
    def connect(self) -> bool:
        """连接到Neo4j数据库"""
        try:
            self.driver = GraphDatabase.driver(
                self.config.uri, 
                auth=(self.config.user, self.config.password),
                **self.config.get_driver_config()
            )
            # 测试连接
            with self.driver.session() as session:
                session.run("RETURN 1")
            logger.info(f"成功连接到Neo4j数据库: {self.config.uri}")
            return True
        except ServiceUnavailable as e:
            logger.error(f"Neo4j服务不可用: {e}")
            return False
        except Exception as e:
            logger.error(f"Neo4j连接失败: {e}")
            return False
    
    def close(self):
        """关闭连接"""
        if self.driver:
            self.driver.close()
            logger.info("Neo4j连接已关闭")
    
    def add_test_result(self, test_name: str, passed: bool, 
                       message: str, details: Optional[Dict] = None):
        """添加测试结果"""
        if passed:
            self.verification_results['tests_passed'] += 1
            status = "✅ PASS"
        else:
            self.verification_results['tests_failed'] += 1
            status = "❌ FAIL"
        
        result = {
            'test_name': test_name,
            'status': status,
            'message': message,
            'details': details or {}
        }
        self.verification_results['details'].append(result)
        
        logger.info(f"{status}: {test_name} - {message}")
    
    def add_warning(self, test_name: str, message: str, details: Optional[Dict] = None):
        """添加警告"""
        self.verification_results['warnings'] += 1
        result = {
            'test_name': test_name,
            'status': "⚠️ WARNING",
            'message': message,
            'details': details or {}
        }
        self.verification_results['details'].append(result)
        logger.warning(f"⚠️ WARNING: {test_name} - {message}")
    
    def verify_basic_connectivity(self) -> bool:
        """验证基本连接性"""
        test_name = "基本连接性测试"
        try:
            with self.driver.session() as session:
                result = session.run("RETURN 'Neo4j连接正常' as message")
                message = result.single()['message']
                self.add_test_result(test_name, True, message)
                return True
        except Exception as e:
            self.add_test_result(test_name, False, f"连接失败: {str(e)}")
            return False
    
    def verify_node_counts(self) -> bool:
        """验证节点数量"""
        test_name = "节点数量验证"
        try:
            with self.driver.session() as session:
                # 统计各类节点数量
                node_queries = {
                    'DataSource': "MATCH (d:DataSource) RETURN count(d) as count",
                    'DataCategory': "MATCH (c:DataCategory) RETURN count(c) as count",
                    'ApiInterface': "MATCH (a:ApiInterface) RETURN count(a) as count",
                    'Parameter': "MATCH (p:Parameter) RETURN count(p) as count",
                    'ReturnField': "MATCH (f:ReturnField) RETURN count(f) as count"
                }
                
                counts = {}
                for node_type, query in node_queries.items():
                    result = session.run(query)
                    counts[node_type] = result.single()['count']
                
                # 验证期望的最小数量
                expected_minimums = {
                    'DataSource': 2,  # 至少tushare和akshare
                    'DataCategory': 5, # 至少5个数据类别
                    'ApiInterface': 50 # 至少50个API接口
                }
                
                all_passed = True
                for node_type, expected_min in expected_minimums.items():
                    actual_count = counts.get(node_type, 0)
                    if actual_count < expected_min:
                        self.add_test_result(
                            f"{node_type}数量检查", 
                            False, 
                            f"期望至少{expected_min}个，实际{actual_count}个"
                        )
                        all_passed = False
                    else:
                        self.add_test_result(
                            f"{node_type}数量检查", 
                            True, 
                            f"数量正常: {actual_count}个"
                        )
                
                self.add_test_result(test_name, all_passed, f"节点统计: {counts}", counts)
                return all_passed
                
        except Exception as e:
            self.add_test_result(test_name, False, f"节点数量验证失败: {str(e)}")
            return False
    
    def verify_relationships(self) -> bool:
        """验证关系完整性"""
        test_name = "关系完整性验证"
        try:
            with self.driver.session() as session:
                # 统计关系数量
                relationship_queries = {
                    'PROVIDES': "MATCH ()-[r:PROVIDES]->() RETURN count(r) as count",
                    'BELONGS_TO': "MATCH ()-[r:BELONGS_TO]->() RETURN count(r) as count",
                    'HAS_PARAMETER': "MATCH ()-[r:HAS_PARAMETER]->() RETURN count(r) as count",
                    'RETURNS': "MATCH ()-[r:RETURNS]->() RETURN count(r) as count",
                    'SIMILAR_TO': "MATCH ()-[r:SIMILAR_TO]->() RETURN count(r) as count",
                    'COMPETES_WITH': "MATCH ()-[r:COMPETES_WITH]->() RETURN count(r) as count"
                }
                
                rel_counts = {}
                for rel_type, query in relationship_queries.items():
                    result = session.run(query)
                    rel_counts[rel_type] = result.single()['count']
                
                # 验证关键关系存在
                critical_relationships = ['PROVIDES', 'BELONGS_TO']
                all_passed = True
                
                for rel_type in critical_relationships:
                    count = rel_counts.get(rel_type, 0)
                    if count == 0:
                        self.add_test_result(
                            f"{rel_type}关系检查",
                            False,
                            f"关键关系{rel_type}不存在"
                        )
                        all_passed = False
                    else:
                        self.add_test_result(
                            f"{rel_type}关系检查",
                            True,
                            f"关系正常: {count}条"
                        )
                
                self.add_test_result(test_name, all_passed, f"关系统计: {rel_counts}", rel_counts)
                return all_passed
                
        except Exception as e:
            self.add_test_result(test_name, False, f"关系验证失败: {str(e)}")
            return False
    
    def verify_data_source_integrity(self) -> bool:
        """验证数据源完整性"""
        test_name = "数据源完整性验证"
        try:
            with self.driver.session() as session:
                # 检查数据源基本信息
                sources_query = """
                MATCH (d:DataSource)
                RETURN d.name as name, d.total_apis as total_apis, 
                       d.active_status as active_status
                """
                results = session.run(sources_query)
                sources = [dict(record) for record in results]
                
                expected_sources = {'tushare', 'akshare', 'qmt'}
                found_sources = {s['name'] for s in sources}
                
                missing_sources = expected_sources - found_sources
                if missing_sources:
                    self.add_test_result(
                        test_name,
                        False,
                        f"缺少数据源: {missing_sources}",
                        {'found_sources': list(found_sources), 'missing_sources': list(missing_sources)}
                    )
                    return False
                
                # 检查每个数据源的API数量
                for source in sources:
                    source_name = source['name']
                    
                    # 统计实际API数量
                    api_count_query = """
                    MATCH (d:DataSource {name: $name})-[:PROVIDES]->(a:ApiInterface)
                    RETURN count(a) as actual_count
                    """
                    result = session.run(api_count_query, name=source_name)
                    actual_count = result.single()['actual_count']
                    
                    if actual_count == 0:
                        self.add_warning(
                            f"{source_name}数据源API数量",
                            f"{source_name}没有关联的API接口"
                        )
                    else:
                        self.add_test_result(
                            f"{source_name}数据源API数量",
                            True,
                            f"关联{actual_count}个API接口"
                        )
                
                self.add_test_result(test_name, True, f"数据源完整性检查通过", {'sources': sources})
                return True
                
        except Exception as e:
            self.add_test_result(test_name, False, f"数据源验证失败: {str(e)}")
            return False
    
    def verify_api_interface_quality(self) -> bool:
        """验证API接口数据质量"""
        test_name = "API接口数据质量验证"
        try:
            with self.driver.session() as session:
                # 检查缺失必要属性的API
                quality_checks = [
                    {
                        'name': 'function_name为空',
                        'query': "MATCH (a:ApiInterface) WHERE a.function_name IS NULL OR a.function_name = '' RETURN count(a) as count"
                    },
                    {
                        'name': 'description为空',
                        'query': "MATCH (a:ApiInterface) WHERE a.description IS NULL OR a.description = '' RETURN count(a) as count"
                    },
                    {
                        'name': '缺少数据源标识',
                        'query': "MATCH (a:ApiInterface) WHERE a.data_source IS NULL OR a.data_source = '' RETURN count(a) as count"
                    },
                    {
                        'name': '未分类API',
                        'query': "MATCH (a:ApiInterface) WHERE NOT (a)-[:BELONGS_TO]->() RETURN count(a) as count"
                    },
                    {
                        'name': '未关联数据源API',
                        'query': "MATCH (a:ApiInterface) WHERE NOT ()-[:PROVIDES]->(a) RETURN count(a) as count"
                    }
                ]
                
                quality_results = {}
                all_passed = True
                
                for check in quality_checks:
                    result = session.run(check['query'])
                    count = result.single()['count']
                    quality_results[check['name']] = count
                    
                    if count > 0:
                        self.add_warning(
                            f"数据质量-{check['name']}",
                            f"发现{count}个有问题的API接口"
                        )
                        if count > 10:  # 如果问题API超过10个认为是严重问题
                            all_passed = False
                    else:
                        self.add_test_result(
                            f"数据质量-{check['name']}",
                            True,
                            "未发现问题"
                        )
                
                # 检查实现状态分布
                status_query = """
                MATCH (a:ApiInterface)
                RETURN a.implementation_status as status, count(a) as count
                ORDER BY count DESC
                """
                results = session.run(status_query)
                status_distribution = {record['status']: record['count'] for record in results}
                
                self.add_test_result(
                    test_name, 
                    all_passed, 
                    f"API接口质量检查{'通过' if all_passed else '发现问题'}",
                    {
                        'quality_issues': quality_results,
                        'status_distribution': status_distribution
                    }
                )
                return all_passed
                
        except Exception as e:
            self.add_test_result(test_name, False, f"API接口质量验证失败: {str(e)}")
            return False
    
    def verify_category_hierarchy(self) -> bool:
        """验证类别层次结构"""
        test_name = "类别层次结构验证"
        try:
            with self.driver.session() as session:
                # 检查类别层次结构
                hierarchy_query = """
                MATCH (c:DataCategory)
                OPTIONAL MATCH (c)-[:SUBCATEGORY_OF]->(parent:DataCategory)
                RETURN c.name as category, parent.name as parent_category,
                       c.api_count as api_count
                ORDER BY c.name
                """
                results = session.run(hierarchy_query)
                categories = [dict(record) for record in results]
                
                # 验证根类别存在
                root_categories = [cat for cat in categories if cat['parent_category'] is None]
                if not root_categories:
                    self.add_warning(
                        "根类别检查",
                        "未发现根级别数据类别"
                    )
                
                # 检查API数量统计
                zero_api_categories = [cat for cat in categories if cat['api_count'] == 0]
                if zero_api_categories:
                    self.add_warning(
                        "空类别检查",
                        f"发现{len(zero_api_categories)}个空类别",
                        {'empty_categories': [cat['category'] for cat in zero_api_categories]}
                    )
                
                self.add_test_result(
                    test_name,
                    True,
                    f"类别层次结构检查完成",
                    {
                        'total_categories': len(categories),
                        'root_categories': len(root_categories),
                        'empty_categories': len(zero_api_categories)
                    }
                )
                return True
                
        except Exception as e:
            self.add_test_result(test_name, False, f"类别层次结构验证失败: {str(e)}")
            return False
    
    def verify_tushare_user_access(self) -> bool:
        """验证Tushare用户权限配置"""
        test_name = "Tushare用户权限验证"
        try:
            with self.driver.session() as session:
                # 检查Tushare配置
                tushare_query = """
                MATCH (d:DataSource {name: 'tushare'})
                RETURN d.user_points as user_points, d.total_apis as total_apis
                """
                result = session.run(tushare_query)
                record = result.single()
                
                if not record:
                    self.add_test_result(test_name, False, "未找到Tushare数据源配置")
                    return False
                
                user_points = record['user_points']
                total_apis = record['total_apis']
                
                # 检查用户积分是否足够访问高级API
                high_points_api_query = """
                MATCH (a:ApiInterface {data_source: 'tushare'})
                WHERE a.points_required > 1500
                RETURN count(a) as high_points_apis
                """
                result = session.run(high_points_api_query)
                high_points_apis = result.single()['high_points_apis']
                
                can_access_premium = user_points >= 2000
                
                self.add_test_result(
                    test_name,
                    can_access_premium,
                    f"用户积分{user_points}，{'可以' if can_access_premium else '无法'}访问{high_points_apis}个高级API",
                    {
                        'user_points': user_points,
                        'total_apis': total_apis,
                        'high_points_apis': high_points_apis,
                        'can_access_premium': can_access_premium
                    }
                )
                return can_access_premium
                
        except Exception as e:
            self.add_test_result(test_name, False, f"Tushare用户权限验证失败: {str(e)}")
            return False
    
    def generate_usage_recommendations(self) -> List[str]:
        """生成使用建议"""
        recommendations = []
        
        try:
            with self.driver.session() as session:
                # 推荐高优先级未实现API
                priority_api_query = """
                MATCH (a:ApiInterface {implementation_status: 'required'})
                RETURN a.function_name as api_name, a.data_source as source,
                       a.points_required as points, a.description as description
                ORDER BY a.priority_level DESC, a.points_required ASC
                LIMIT 5
                """
                results = session.run(priority_api_query)
                priority_apis = [dict(record) for record in results]
                
                if priority_apis:
                    recommendations.append("🎯 推荐优先实现的API接口:")
                    for api in priority_apis:
                        recommendations.append(
                            f"  - {api['api_name']} ({api['source']}) - {api['description'][:50]}..."
                        )
                
                # 推荐数据源使用策略
                source_stats_query = """
                MATCH (d:DataSource)-[:PROVIDES]->(a:ApiInterface)
                RETURN d.name as source, d.user_points as points,
                       count(a) as total_apis,
                       count(CASE WHEN a.implementation_status = 'implemented' THEN 1 END) as implemented_apis
                ORDER BY total_apis DESC
                """
                results = session.run(source_stats_query)
                source_stats = [dict(record) for record in results]
                
                if source_stats:
                    recommendations.append("\n📊 数据源使用建议:")
                    for stat in source_stats:
                        impl_rate = (stat['implemented_apis'] / stat['total_apis'] * 100) if stat['total_apis'] > 0 else 0
                        recommendations.append(
                            f"  - {stat['source']}: {stat['implemented_apis']}/{stat['total_apis']} APIs已实现 ({impl_rate:.1f}%)"
                        )
                
        except Exception as e:
            recommendations.append(f"❌ 生成使用建议失败: {str(e)}")
        
        return recommendations
    
    def run_full_verification(self) -> Dict[str, Any]:
        """运行完整验证流程"""
        logger.info("开始Neo4j数据验证...")
        
        if not self.connect():
            return {
                'success': False,
                'error': 'Neo4j连接失败',
                'results': self.verification_results
            }
        
        try:
            # 执行各项验证测试
            verification_tests = [
                self.verify_basic_connectivity,
                self.verify_node_counts,
                self.verify_relationships,
                self.verify_data_source_integrity,
                self.verify_api_interface_quality,
                self.verify_category_hierarchy,
                self.verify_tushare_user_access
            ]
            
            for test in verification_tests:
                try:
                    test()
                except Exception as e:
                    logger.error(f"验证测试失败: {test.__name__} - {str(e)}")
                    self.add_test_result(test.__name__, False, f"测试异常: {str(e)}")
            
            # 生成使用建议
            recommendations = self.generate_usage_recommendations()
            self.verification_results['recommendations'] = recommendations
            
            # 计算总体成功率
            total_tests = self.verification_results['tests_passed'] + self.verification_results['tests_failed']
            success_rate = (self.verification_results['tests_passed'] / total_tests * 100) if total_tests > 0 else 0
            self.verification_results['success_rate'] = round(success_rate, 2)
            
            overall_success = self.verification_results['tests_failed'] == 0
            
            logger.info(f"数据验证完成: {self.verification_results['tests_passed']}通过, {self.verification_results['tests_failed']}失败, {self.verification_results['warnings']}警告")
            
            return {
                'success': overall_success,
                'results': self.verification_results
            }
            
        except Exception as e:
            logger.error(f"验证过程发生异常: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'results': self.verification_results
            }
        finally:
            self.close()

def main():
    """主函数"""
    logger.info("启动Neo4j数据验证...")
    
    verifier = Neo4jDataVerifier()
    result = verifier.run_full_verification()
    
    # 输出结果
    if result['success']:
        print("\n🎉 Neo4j数据验证成功!")
        print(f"✅ 通过测试: {result['results']['tests_passed']}")
        print(f"⚠️ 警告数量: {result['results']['warnings']}")
    else:
        print("\n💥 Neo4j数据验证发现问题!")
        print(f"✅ 通过测试: {result['results']['tests_passed']}")
        print(f"❌ 失败测试: {result['results']['tests_failed']}")
        print(f"⚠️ 警告数量: {result['results']['warnings']}")
        
        if 'error' in result:
            print(f"🔴 系统错误: {result['error']}")
    
    # 显示成功率
    if 'success_rate' in result['results']:
        print(f"📊 总体成功率: {result['results']['success_rate']}%")
    
    # 显示使用建议
    if 'recommendations' in result['results'] and result['results']['recommendations']:
        print("\n💡 使用建议:")
        for rec in result['results']['recommendations']:
            print(rec)
    
    # 保存详细报告
    report_file = project_root / "neo4j_verification_report.json"
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(result['results'], f, ensure_ascii=False, indent=2)
    print(f"\n📋 详细报告已保存到: {report_file}")
    
    return 0 if result['success'] else 1

if __name__ == "__main__":
    exit(main())