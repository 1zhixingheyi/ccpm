"""
ClickHouse驱动对比测试
对比clickhouse-driver(TCP)与clickhouse-connect(HTTP)的性能和功能

Author: 量化交易系统开发团队
Created: 2025-09-02
"""

import time
import asyncio
import logging
from typing import Dict, Any
import pandas as pd

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_clickhouse_driver():
    """测试clickhouse-driver (原生TCP)"""
    try:
        from clickhouse_driver import Client
        import os
        
        logger.info("🔧 测试clickhouse-driver (原生TCP端口)")
        
        # 从环境变量获取配置
        host = os.getenv('CLICKHOUSE_HOST', '127.0.0.1')
        port = int(os.getenv('CLICKHOUSE_TCP_PORT', '9000'))  # TCP端口
        user = os.getenv('CLICKHOUSE_USER', 'default')
        password = os.getenv('CLICKHOUSE_PASSWORD', '860721')
        database = os.getenv('CLICKHOUSE_DATABASE', 'lianghua_clickhouse')
        
        logger.info(f"🔧 测试clickhouse-driver (原生TCP {host}:{port})")
        
        # 连接测试
        start_time = time.time()
        client = Client(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
            settings={'use_numpy': True}  # 启用numpy优化
        )
        
        # 基础查询测试
        result = client.execute('SELECT 1')
        connection_time = time.time() - start_time
        
        # 性能测试 - 插入数据
        test_data = [(i, f'test_{i}', time.time()) for i in range(1000)]
        
        # 创建测试表
        client.execute('DROP TABLE IF EXISTS test_performance')
        client.execute('''
            CREATE TABLE test_performance (
                id Int32,
                name String,
                timestamp Float64
            ) ENGINE = Memory
        ''')
        
        # 插入测试
        insert_start = time.time()
        client.execute('INSERT INTO test_performance VALUES', test_data)
        insert_time = time.time() - insert_start
        
        # 查询测试
        query_start = time.time()
        result = client.execute('SELECT COUNT(*) FROM test_performance')
        query_time = time.time() - query_start
        
        # 清理
        client.execute('DROP TABLE test_performance')
        client.disconnect()
        
        return {
            'driver': 'clickhouse-driver',
            'protocol': 'TCP',
            'port': 9000,
            'connection_time_ms': round(connection_time * 1000, 2),
            'insert_time_ms': round(insert_time * 1000, 2),
            'query_time_ms': round(query_time * 1000, 2),
            'rows_inserted': 1000,
            'success': True,
            'features': ['原生TCP', '高性能', '压缩支持', 'INSERT优化']
        }
        
    except Exception as e:
        logger.error(f"clickhouse-driver测试失败: {e}")
        return {
            'driver': 'clickhouse-driver',
            'success': False,
            'error': str(e)
        }

def test_clickhouse_connect():
    """测试clickhouse-connect (HTTP)"""
    try:
        import clickhouse_connect
        import os
        
        # 从环境变量获取配置
        host = os.getenv('CLICKHOUSE_HOST', '127.0.0.1')
        port = int(os.getenv('CLICKHOUSE_PORT', '8123'))  # HTTP端口
        username = os.getenv('CLICKHOUSE_USER', 'default')
        password = os.getenv('CLICKHOUSE_PASSWORD', '860721')
        database = os.getenv('CLICKHOUSE_DATABASE', 'lianghua_clickhouse')
        
        logger.info(f"🔧 测试clickhouse-connect (HTTP {host}:{port})")
        
        # 连接测试
        start_time = time.time()
        client = clickhouse_connect.get_client(
            host=host,
            port=port,
            username=username,
            password=password,
            database=database
        )
        
        # 基础查询测试
        result = client.command('SELECT 1')
        connection_time = time.time() - start_time
        
        # 性能测试 - 插入数据
        test_df = pd.DataFrame({
            'id': range(1000),
            'name': [f'test_{i}' for i in range(1000)],
            'timestamp': [time.time() for _ in range(1000)]
        })
        
        # 创建测试表
        client.command('DROP TABLE IF EXISTS test_performance_http')
        client.command('''
            CREATE TABLE test_performance_http (
                id Int32,
                name String,
                timestamp Float64
            ) ENGINE = Memory
        ''')
        
        # 插入测试
        insert_start = time.time()
        client.insert('test_performance_http', test_df.to_dict('records'))
        insert_time = time.time() - insert_start
        
        # 查询测试
        query_start = time.time()
        result = client.query('SELECT COUNT(*) FROM test_performance_http')
        query_time = time.time() - query_start
        
        # 清理
        client.command('DROP TABLE test_performance_http')
        client.close()
        
        return {
            'driver': 'clickhouse-connect',
            'protocol': 'HTTP',
            'port': 8123,
            'connection_time_ms': round(connection_time * 1000, 2),
            'insert_time_ms': round(insert_time * 1000, 2),
            'query_time_ms': round(query_time * 1000, 2),
            'rows_inserted': 1000,
            'success': True,
            'features': ['HTTP协议', 'REST API', 'DataFrame支持', 'Web兼容']
        }
        
    except Exception as e:
        logger.error(f"clickhouse-connect测试失败: {e}")
        return {
            'driver': 'clickhouse-connect',
            'success': False,
            'error': str(e)
        }

def compare_drivers():
    """对比两种驱动"""
    logger.info("开始ClickHouse驱动对比测试...")
    logger.info("="*60)
    
    # 测试两种驱动
    driver_result = test_clickhouse_driver()
    connect_result = test_clickhouse_connect()
    
    results = [driver_result, connect_result]
    
    # 输出对比结果
    logger.info("\n📊 ClickHouse驱动对比结果")
    logger.info("="*60)
    
    for result in results:
        if result['success']:
            logger.info(f"\n✅ {result['driver']}")
            logger.info(f"   协议: {result['protocol']}")
            logger.info(f"   端口: {result['port']}")
            logger.info(f"   连接时间: {result['connection_time_ms']}ms")
            logger.info(f"   插入时间: {result['insert_time_ms']}ms")
            logger.info(f"   查询时间: {result['query_time_ms']}ms")
            logger.info(f"   特性: {', '.join(result['features'])}")
        else:
            logger.error(f"\n❌ {result['driver']}")
            logger.error(f"   错误: {result['error']}")
    
    # 生成建议
    logger.info("\n🎯 使用建议")
    logger.info("="*60)
    
    successful_results = [r for r in results if r['success']]
    
    if len(successful_results) == 2:
        driver_perf = driver_result['insert_time_ms'] + driver_result['query_time_ms']
        connect_perf = connect_result['insert_time_ms'] + connect_result['query_time_ms']
        
        if driver_perf < connect_perf:
            logger.info("🚀 性能推荐: clickhouse-driver (原生TCP)")
            logger.info(f"   性能优势: 比HTTP快 {((connect_perf/driver_perf - 1) * 100):.1f}%")
        else:
            logger.info("🚀 性能推荐: clickhouse-connect (HTTP)")
            logger.info(f"   性能优势: 比TCP快 {((driver_perf/connect_perf - 1) * 100):.1f}%")
        
        logger.info("\n📋 场景建议:")
        logger.info("   • 高性能批量操作 → clickhouse-driver")
        logger.info("   • Web应用集成 → clickhouse-connect")
        logger.info("   • DataGrip连接 → HTTP (更兼容)")
        logger.info("   • Python性能优先 → TCP原生")
        
    elif len(successful_results) == 1:
        working_driver = successful_results[0]
        logger.info(f"✅ 可用驱动: {working_driver['driver']}")
        logger.info(f"   建议使用端口: {working_driver['port']}")
        
    else:
        logger.error("❌ 两种驱动都无法连接，请检查ClickHouse服务状态")
    
    logger.info("="*60)
    
    return results

if __name__ == "__main__":
    compare_drivers()
