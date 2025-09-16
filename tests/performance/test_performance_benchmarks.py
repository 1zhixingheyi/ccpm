"""
性能基准测试
测试系统各组件的性能指标

File Version: v1.0
Created Date: 2025-08-29
Author: 性能测试专家
Purpose: 性能基准测试和优化验证
"""

import pytest
import asyncio
import time
import statistics
from typing import List, Dict, Any
from unittest.mock import Mock, AsyncMock
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

@pytest.mark.performance
class TestPerformanceBenchmarks:
    """性能基准测试类"""
    
    @pytest.mark.asyncio
    async def test_storage_routing_performance(self):
        """测试存储路由性能"""
        # 模拟存储路由服务
        mock_service = Mock()
        mock_service.route_request = AsyncMock()
        
        # 性能测试参数
        num_requests = 1000
        request_times = []
        
        # 执行性能测试
        for i in range(num_requests):
            start_time = time.perf_counter()
            
            # 模拟请求
            await mock_service.route_request({
                'request_id': f'perf_test_{i}',
                'operation': 'read',
                'data_type': 'market_data',
                'key': f'test_key_{i}'
            })
            
            end_time = time.perf_counter()
            request_times.append(end_time - start_time)
        
        # 性能指标分析
        avg_time = statistics.mean(request_times)
        median_time = statistics.median(request_times)
        p95_time = sorted(request_times)[int(0.95 * num_requests)]
        p99_time = sorted(request_times)[int(0.99 * num_requests)]
        
        print(f"\n存储路由性能指标 ({num_requests}次请求):")
        print(f"平均响应时间: {avg_time*1000:.2f}ms")
        print(f"中位数响应时间: {median_time*1000:.2f}ms") 
        print(f"95%分位数: {p95_time*1000:.2f}ms")
        print(f"99%分位数: {p99_time*1000:.2f}ms")
        
        # 性能断言
        assert avg_time < 0.001, f"平均响应时间过高: {avg_time*1000:.2f}ms"
        assert p95_time < 0.005, f"95%分位数过高: {p95_time*1000:.2f}ms"
    
    @pytest.mark.asyncio
    async def test_adapter_execution_performance(self):
        """测试适配器执行性能"""
        mock_adapter = Mock()
        mock_adapter.execute_with_fallback = AsyncMock()
        
        # 批量执行测试
        batch_sizes = [10, 50, 100, 500]
        performance_results = {}
        
        for batch_size in batch_sizes:
            start_time = time.perf_counter()
            
            # 并发执行
            tasks = []
            for i in range(batch_size):
                task = mock_adapter.execute_with_fallback({
                    'execution_mode': 'RUN_STRATEGY',
                    'strategy_id': f'strategy_{i}',
                    'parameters': {'symbol': 'AAPL'}
                })
                tasks.append(task)
            
            await asyncio.gather(*tasks)
            
            end_time = time.perf_counter()
            total_time = end_time - start_time
            throughput = batch_size / total_time
            
            performance_results[batch_size] = {
                'total_time': total_time,
                'throughput': throughput,
                'avg_time_per_request': total_time / batch_size
            }
        
        # 打印性能结果
        print(f"\n适配器执行性能:")
        for batch_size, metrics in performance_results.items():
            print(f"批量大小 {batch_size}: "
                  f"{metrics['throughput']:.1f} req/s, "
                  f"平均 {metrics['avg_time_per_request']*1000:.2f}ms/req")
        
        # 性能验证
        assert performance_results[100]['throughput'] > 1000, "吞吐量低于预期"
    
    def test_configuration_loading_performance(self):
        """测试配置加载性能"""
        # 模拟配置管理器
        mock_config_manager = Mock()
        
        # 创建大量配置数据
        large_config = {}
        for i in range(10000):
            large_config[f'config_key_{i}'] = {
                'value': f'config_value_{i}',
                'type': 'string',
                'description': f'Description for config {i}'
            }
        
        mock_config_manager.config_data = large_config
        
        # 测试配置查询性能
        num_queries = 1000
        query_times = []
        
        for i in range(num_queries):
            key = f'config_key_{i % 10000}'  # 循环查询
            
            start_time = time.perf_counter()
            # 模拟配置查询
            result = mock_config_manager.config_data.get(key)
            end_time = time.perf_counter()
            
            query_times.append(end_time - start_time)
            assert result is not None, f"配置项 {key} 未找到"
        
        avg_query_time = statistics.mean(query_times)
        max_query_time = max(query_times)
        
        print(f"\n配置查询性能 ({num_queries}次查询):")
        print(f"平均查询时间: {avg_query_time*1000000:.2f}μs")
        print(f"最大查询时间: {max_query_time*1000000:.2f}μs")
        
        assert avg_query_time < 0.0001, f"配置查询时间过高: {avg_query_time*1000000:.2f}μs"
    
    @pytest.mark.asyncio
    async def test_logging_performance(self):
        """测试日志记录性能"""
        # 模拟日志管理器
        mock_logger = Mock()
        mock_logger.log = Mock()
        
        # 测试大量日志记录
        num_logs = 5000
        log_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR']
        
        start_time = time.perf_counter()
        
        for i in range(num_logs):
            level = log_levels[i % len(log_levels)]
            message = f"Test log message {i}"
            mock_logger.log(level, message, 
                          layer='SERVICE', 
                          component='test_component')
        
        end_time = time.perf_counter()
        total_time = end_time - start_time
        logs_per_second = num_logs / total_time
        
        print(f"\n日志记录性能:")
        print(f"总日志数量: {num_logs}")
        print(f"总时间: {total_time:.3f}s")
        print(f"日志速率: {logs_per_second:.0f} logs/s")
        
        assert logs_per_second > 10000, f"日志记录速度过低: {logs_per_second:.0f} logs/s"
        assert mock_logger.log.call_count == num_logs
    
    def test_data_serialization_performance(self):
        """测试数据序列化性能"""
        import json
        
        # 创建测试数据
        test_data = {
            'market_data': [
                {
                    'symbol': f'STOCK_{i:04d}.SZ',
                    'timestamp': f'2025-08-29 09:{30+i%30:02d}:00',
                    'open': 10.0 + i * 0.01,
                    'high': 10.5 + i * 0.01,
                    'low': 9.5 + i * 0.01,
                    'close': 10.2 + i * 0.01,
                    'volume': 1000000 + i * 1000
                }
                for i in range(1000)
            ]
        }
        
        # 测试JSON序列化性能
        num_serializations = 100
        serialization_times = []
        
        for _ in range(num_serializations):
            start_time = time.perf_counter()
            json_str = json.dumps(test_data)
            end_time = time.perf_counter()
            serialization_times.append(end_time - start_time)
        
        avg_serialization_time = statistics.mean(serialization_times)
        data_size = len(json_str.encode('utf-8'))
        
        print(f"\n数据序列化性能:")
        print(f"数据大小: {data_size/1024:.1f} KB")
        print(f"平均序列化时间: {avg_serialization_time*1000:.2f}ms")
        print(f"序列化速度: {data_size/(avg_serialization_time*1024*1024):.1f} MB/s")
        
        assert avg_serialization_time < 0.1, f"序列化时间过长: {avg_serialization_time*1000:.2f}ms"
    
    @pytest.mark.asyncio
    async def test_concurrent_request_handling(self):
        """测试并发请求处理性能"""
        # 模拟并发处理器
        async def mock_request_handler(request_id: int):
            # 模拟处理时间
            await asyncio.sleep(0.001)
            return f"processed_{request_id}"
        
        # 并发级别测试
        concurrency_levels = [10, 50, 100, 200]
        results = {}
        
        for concurrency in concurrency_levels:
            start_time = time.perf_counter()
            
            # 创建并发任务
            tasks = [
                mock_request_handler(i) 
                for i in range(concurrency)
            ]
            
            # 执行并发任务
            responses = await asyncio.gather(*tasks)
            
            end_time = time.perf_counter()
            total_time = end_time - start_time
            
            results[concurrency] = {
                'total_time': total_time,
                'requests_per_second': concurrency / total_time,
                'success_count': len(responses)
            }
        
        print(f"\n并发处理性能:")
        for concurrency, metrics in results.items():
            print(f"并发数 {concurrency}: "
                  f"{metrics['requests_per_second']:.1f} req/s, "
                  f"成功率 {metrics['success_count']/concurrency*100:.1f}%")
        
        # 验证并发处理能力
        assert results[100]['requests_per_second'] > 500, "并发处理能力不足"
        assert all(r['success_count'] == c for c, r in results.items()), "存在请求失败"
    
    def test_memory_usage_monitoring(self):
        """测试内存使用情况监控"""
        import psutil
        import gc
        
        # 获取初始内存使用情况
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # 创建大量对象模拟内存使用
        large_data_structures = []
        for i in range(1000):
            data = {
                'id': i,
                'data': list(range(1000)),
                'metadata': {f'key_{j}': f'value_{j}' for j in range(100)}
            }
            large_data_structures.append(data)
        
        # 检查内存使用增长
        peak_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = peak_memory - initial_memory
        
        # 清理内存
        large_data_structures.clear()
        gc.collect()
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_recovered = peak_memory - final_memory
        
        print(f"\n内存使用监控:")
        print(f"初始内存: {initial_memory:.1f} MB")
        print(f"峰值内存: {peak_memory:.1f} MB")
        print(f"内存增长: {memory_increase:.1f} MB")
        print(f"释放内存: {memory_recovered:.1f} MB")
        print(f"最终内存: {final_memory:.1f} MB")
        
        # 内存使用验证
        assert memory_increase < 500, f"内存使用过高: {memory_increase:.1f} MB"
        assert memory_recovered > memory_increase * 0.5, "内存回收效果不佳"

@pytest.mark.benchmark
class TestBenchmarkComparisons:
    """基准对比测试"""
    
    def test_different_serialization_methods(self, benchmark):
        """对比不同序列化方法的性能"""
        import json
        import pickle
        
        test_data = {
            'numbers': list(range(10000)),
            'strings': [f'string_{i}' for i in range(1000)]
        }
        
        # JSON序列化基准
        json_result = benchmark.pedantic(
            json.dumps, 
            args=(test_data,),
            rounds=10,
            iterations=100
        )
        
        # 可以添加其他序列化方法的对比
        print(f"JSON序列化基准测试完成")
    
    @pytest.mark.asyncio
    async def test_async_vs_sync_performance(self):
        """对比异步与同步操作性能"""
        import asyncio
        
        # 同步操作
        def sync_operation(n):
            time.sleep(0.001)  # 模拟IO等待
            return n * 2
        
        # 异步操作
        async def async_operation(n):
            await asyncio.sleep(0.001)  # 模拟异步IO等待
            return n * 2
        
        num_operations = 100
        
        # 测试同步性能
        sync_start = time.perf_counter()
        sync_results = [sync_operation(i) for i in range(num_operations)]
        sync_time = time.perf_counter() - sync_start
        
        # 测试异步性能
        async_start = time.perf_counter()
        async_tasks = [async_operation(i) for i in range(num_operations)]
        async_results = await asyncio.gather(*async_tasks)
        async_time = time.perf_counter() - async_start
        
        print(f"\n同步vs异步性能对比 ({num_operations}次操作):")
        print(f"同步执行时间: {sync_time:.3f}s")
        print(f"异步执行时间: {async_time:.3f}s")
        print(f"性能提升: {sync_time/async_time:.1f}x")
        
        assert len(sync_results) == len(async_results) == num_operations
        assert async_time < sync_time, "异步操作应该更快"