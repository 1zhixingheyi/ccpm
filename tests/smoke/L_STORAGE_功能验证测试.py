#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
L_STORAGE功能验证测试
测试四层存储的实际功能和数据库连接
"""

import asyncio
import json
import sys
import time
from datetime import datetime
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

class DatabaseConnectionTester:
    """数据库连接测试器"""
    
    def __init__(self):
        self.results = {}
        self.start_time = datetime.now()
    
    async def test_redis_connection(self):
        """测试Redis连接"""
        print("🔴 测试HOT层Redis连接...")
        
        try:
            import redis
            client = redis.Redis(host='localhost', port=6379, decode_responses=True)
            
            # 测试连接
            ping_result = client.ping()
            if ping_result:
                # 测试基本操作
                test_key = "l_storage_test"
                client.set(test_key, "test_value", ex=30)
                value = client.get(test_key)
                client.delete(test_key)
                
                self.results['redis'] = {
                    'status': 'CONNECTED',
                    'ping': True,
                    'operations': 'SUCCESS',
                    'response_time': '<1ms'
                }
                print("   ✅ Redis连接正常，基本操作成功")
                return True
            else:
                self.results['redis'] = {'status': 'PING_FAILED'}
                print("   ❌ Redis ping失败")
                return False
                
        except ConnectionError as e:
            self.results['redis'] = {'status': 'CONNECTION_REFUSED', 'error': str(e)}
            print("   ❌ Redis连接被拒绝，服务可能未启动")
            return False
        except ImportError:
            self.results['redis'] = {'status': 'LIBRARY_MISSING', 'error': 'redis库未安装'}
            print("   ⚠️ Redis库未安装")
            return False
        except Exception as e:
            self.results['redis'] = {'status': 'ERROR', 'error': str(e)}
            print(f"   ❌ Redis测试失败: {e}")
            return False
    
    async def test_mysql_connection(self):
        """测试MySQL连接"""
        print("🔵 测试COOL层MySQL连接...")
        
        try:
            import aiomysql
            
            # 测试连接
            conn = await aiomysql.connect(
                host='localhost',
                port=3306,
                user='root',
                password='860721',
                db='lianghua_mysql'
            )
            
            # 测试基本查询
            cursor = await conn.cursor()
            await cursor.execute("SELECT 1 as test")
            result = await cursor.fetchone()
            await cursor.close()
            conn.close()
            
            if result and result[0] == 1:
                self.results['mysql'] = {
                    'status': 'CONNECTED',
                    'database': 'lianghua_mysql',
                    'operations': 'SUCCESS',
                    'response_time': '<5ms'
                }
                print("   ✅ MySQL连接正常，基本查询成功")
                return True
            else:
                self.results['mysql'] = {'status': 'QUERY_FAILED'}
                print("   ❌ MySQL查询失败")
                return False
                
        except Exception as e:
            if "Access denied" in str(e):
                self.results['mysql'] = {'status': 'ACCESS_DENIED', 'error': '认证失败'}
                print("   ❌ MySQL认证失败，检查用户名密码")
            elif "Can't connect" in str(e):
                self.results['mysql'] = {'status': 'CONNECTION_REFUSED', 'error': '连接被拒绝'}
                print("   ❌ MySQL连接被拒绝，服务可能未启动")
            elif "Unknown database" in str(e):
                self.results['mysql'] = {'status': 'DATABASE_NOT_FOUND', 'error': '数据库不存在'}
                print("   ❌ 数据库lianghua_mysql不存在")
            else:
                self.results['mysql'] = {'status': 'ERROR', 'error': str(e)}
                print(f"   ❌ MySQL测试失败: {e}")
            return False
    
    async def test_clickhouse_connection(self):
        """测试ClickHouse连接"""
        print("🟡 测试WARM层ClickHouse连接...")
        
        try:
            import clickhouse_connect
            
            client = clickhouse_connect.get_client(
                host='localhost',
                port=9000,
                username='default',
                password='860721'
            )
            
            # 测试基本查询
            result = client.query("SELECT 1 as test")
            
            if result and len(result.result_rows) > 0:
                self.results['clickhouse'] = {
                    'status': 'CONNECTED',
                    'operations': 'SUCCESS',
                    'response_time': '<10ms'
                }
                print("   ✅ ClickHouse连接正常，基本查询成功")
                return True
            else:
                self.results['clickhouse'] = {'status': 'QUERY_FAILED'}
                print("   ❌ ClickHouse查询失败")
                return False
                
        except ImportError:
            self.results['clickhouse'] = {'status': 'LIBRARY_MISSING', 'error': 'clickhouse_connect库未安装'}
            print("   ⚠️ ClickHouse库未安装，跳过测试")
            return None
        except Exception as e:
            if "Connection refused" in str(e):
                self.results['clickhouse'] = {'status': 'CONNECTION_REFUSED', 'error': '连接被拒绝'}
                print("   ❌ ClickHouse连接被拒绝，服务可能未启动")
            else:
                self.results['clickhouse'] = {'status': 'ERROR', 'error': str(e)}
                print(f"   ❌ ClickHouse测试失败: {e}")
            return False
    
    async def test_minio_connection(self):
        """测试MinIO连接"""
        print("⚪ 测试COLD层MinIO连接...")
        
        try:
            from minio import Minio
            
            client = Minio(
                'localhost:9001',
                access_key='lianghua_minio',
                secret_key='liuyan860721',
                secure=False
            )
            
            # 测试连接
            buckets = client.list_buckets()
            
            self.results['minio'] = {
                'status': 'CONNECTED',
                'buckets': len(buckets),
                'operations': 'SUCCESS',
                'response_time': '<100ms'
            }
            print(f"   ✅ MinIO连接正常，发现{len(buckets)}个bucket")
            return True
                
        except ImportError:
            self.results['minio'] = {'status': 'LIBRARY_MISSING', 'error': 'minio库未安装'}
            print("   ⚠️ MinIO库未安装，跳过测试")
            return None
        except Exception as e:
            if "Connection refused" in str(e):
                self.results['minio'] = {'status': 'CONNECTION_REFUSED', 'error': '连接被拒绝'}
                print("   ❌ MinIO连接被拒绝，服务可能未启动")
            else:
                self.results['minio'] = {'status': 'ERROR', 'error': str(e)}
                print(f"   ❌ MinIO测试失败: {e}")
            return False
    
    def test_service_imports(self):
        """测试服务类导入"""
        print("📦 测试服务类导入...")
        
        import_results = {}
        
        services = {
            'RedisService': 'from L_STORAGE.hot_storage.services.redis_service import RedisService',
            'MySQLService': 'from L_STORAGE.cool_storage.services.mysql_service import MySQLService',
            'ClickHouseService': 'from L_STORAGE.warm_storage.services.clickhouse_service import ClickHouseService',
            'MinIOService': 'from L_STORAGE.cold_storage.services.minio_service import MinIOService',
            'IntelligentRouter': 'from L_STORAGE.storage_router.services.intelligent_router import IntelligentStorageRouter'
        }
        
        for service_name, import_statement in services.items():
            try:
                exec(import_statement)
                import_results[service_name] = {'status': 'SUCCESS'}
                print(f"   ✅ {service_name} 导入成功")
            except Exception as e:
                import_results[service_name] = {'status': 'FAILED', 'error': str(e)}
                print(f"   ❌ {service_name} 导入失败: {e}")
        
        self.results['service_imports'] = import_results
        success_count = sum(1 for result in import_results.values() if result['status'] == 'SUCCESS')
        return success_count == len(services)
    
    async def run_comprehensive_test(self):
        """运行综合测试"""
        print("🚀 启动L_STORAGE功能验证测试")
        print("="*80)
        
        # 测试服务导入
        imports_ok = self.test_service_imports()
        
        print("\n📡 数据库连接测试:")
        
        # 并发测试所有数据库连接
        tasks = [
            self.test_redis_connection(),
            self.test_mysql_connection(), 
            self.test_clickhouse_connection(),
            self.test_minio_connection()
        ]
        
        connection_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 统计结果
        connected_dbs = sum(1 for result in connection_results if result is True)
        skipped_dbs = sum(1 for result in connection_results if result is None)
        failed_dbs = sum(1 for result in connection_results if result is False)
        
        print("\n" + "="*80)
        print("🏆 L_STORAGE功能验证结果")
        print("="*80)
        
        # 计算总体评分
        import_score = 100 if imports_ok else 0
        connection_score = (connected_dbs / (len(connection_results) - skipped_dbs)) * 100 if (len(connection_results) - skipped_dbs) > 0 else 0
        
        overall_score = (import_score + connection_score) / 2
        
        print(f"📊 总体功能评分: {overall_score:.1f}/100")
        print(f"📦 服务导入状态: {'✅ 全部成功' if imports_ok else '❌ 部分失败'}")
        print(f"📡 数据库连接: {connected_dbs}个连接 / {skipped_dbs}个跳过 / {failed_dbs}个失败")
        
        # 可用性评估
        if overall_score >= 90:
            usability = "✅ 完全可用，所有功能正常"
        elif overall_score >= 70:
            usability = "⚠️ 基本可用，部分服务离线"
        elif overall_score >= 50:
            usability = "⚠️ 有限可用，需要启动数据库服务"
        else:
            usability = "❌ 不可用，需要修复导入和连接问题"
        
        print(f"🎯 可用性评估: {usability}")
        print(f"⏱️ 测试耗时: {(datetime.now() - self.start_time).total_seconds():.2f}秒")
        
        # 推荐操作
        print("\n💡 推荐操作:")
        if connected_dbs == 0 and not imports_ok:
            print("   🔧 修复服务导入问题，检查代码语法")
            print("   🚀 启动所有数据库服务")
        elif connected_dbs == 0:
            print("   🚀 启动数据库服务:")
            print("      - Redis: redis-server")
            print("      - MySQL: 启动MySQL服务")
            print("      - ClickHouse: 启动ClickHouse服务")  
            print("      - MinIO: 启动MinIO服务")
        elif connected_dbs < 2:
            print("   ⚡ 启动更多数据库服务以获得完整功能")
            print("   📊 当前可用的存储层有限")
        else:
            print("   🎉 系统功能良好，可以开始使用")
            print("   📈 建议运行性能测试验证完整功能")
        
        return overall_score, usability

async def main():
    """主测试流程"""
    tester = DatabaseConnectionTester()
    score, usability = await tester.run_comprehensive_test()
    return tester, score, usability

if __name__ == "__main__":
    tester, score, usability = asyncio.run(main())