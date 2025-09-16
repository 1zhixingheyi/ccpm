"""
Service Layer 性能测试

测试Service Layer整体性能和各服务的性能基准：
1. 高并发请求处理能力
2. 内存使用和资源管理
3. 响应时间和吞吐量
4. 负载下的系统稳定性
5. 性能瓶颈识别

Author: Claude-06 (Service Layer Developer)
Created: 2025-08-28
Version: v1.0
Performance Targets: QPS>1000, 响应时间P95<100ms
"""

import pytest
import asyncio
import time
import psutil
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import AsyncMock, patch
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Any, List
import uuid
import statistics

# 导入被测试的服务
from __init__ import ServiceLayerManager

# 导入测试工具
from tests.utils.test_helpers import (
    PerformanceBenchmark,
    ConcurrencyTester,
    AssertionExtensions
)


@pytest.mark.performance
class TestServiceLayerPerformance:
    """Service Layer整体性能测试"""
    
    @pytest.fixture
    async def service_layer_manager(self, test_config):
        """创建Service Layer管理器"""
        config = {
            **test_config,
            'performance_mode': True,
            'cache_enabled': True,
            'monitoring_enabled': True
        }
        
        manager = ServiceLayerManager(config=config)
        await manager.initialize()
        yield manager
        await manager.shutdown()
    
    
    # === 高并发性能测试 ===
    
    async def test_concurrent_market_data_requests(self, service_layer_manager, performance_benchmark):
        """测试并发市场数据请求性能"""
        manager = service_layer_manager
        market_data_service = manager.get_service('market_data')
        
        # 性能测试参数
        concurrent_users = 100
        requests_per_user = 10
        total_requests = concurrent_users * requests_per_user
        
        symbols = ['000001.SZ', '000002.SZ', '600036.SH', '600519.SH', '000858.SZ']
        
        async def user_session():
            """模拟用户会话"""
            session_start = time.perf_counter()
            session_results = []
            
            for _ in range(requests_per_user):
                symbol = symbols[_ % len(symbols)]
                
                request_start = time.perf_counter()
                try:
                    result = await market_data_service.get_real_time_data(symbol)
                    request_duration = time.perf_counter() - request_start
                    
                    session_results.append({
                        'success': True,
                        'duration': request_duration,
                        'symbol': symbol
                    })
                except Exception as e:
                    request_duration = time.perf_counter() - request_start
                    session_results.append({
                        'success': False,
                        'duration': request_duration,
                        'error': str(e)
                    })
            
            session_duration = time.perf_counter() - session_start
            return {
                'session_duration': session_duration,
                'requests': session_results
            }
        
        # 启动并发用户会话
        start_time = time.perf_counter()
        
        tasks = [user_session() for _ in range(concurrent_users)]
        session_results = await asyncio.gather(*tasks)
        
        end_time = time.perf_counter()
        total_duration = end_time - start_time
        
        # 分析性能结果
        all_requests = []
        for session in session_results:
            all_requests.extend(session['requests'])
        
        successful_requests = [r for r in all_requests if r['success']]
        failed_requests = [r for r in all_requests if not r['success']]
        
        success_rate = len(successful_requests) / len(all_requests)
        avg_response_time = statistics.mean([r['duration'] for r in successful_requests]) * 1000  # ms
        p95_response_time = statistics.quantiles([r['duration'] for r in successful_requests], n=20)[18] * 1000  # 95th percentile
        qps = len(successful_requests) / total_duration
        
        # 记录性能基准
        performance_benchmark.record_benchmark("concurrent_market_data", total_duration, total_requests)
        
        # 验证性能目标
        assert success_rate >= 0.99, f"成功率过低: {success_rate:.2%}"
        assert qps >= 1000, f"QPS不达标: {qps:.0f} < 1000"
        assert avg_response_time <= 50, f"平均响应时间过长: {avg_response_time:.1f}ms"
        assert p95_response_time <= 100, f"P95响应时间过长: {p95_response_time:.1f}ms"
        
        print(f"\n📊 并发性能测试结果:")
        print(f"   - 并发用户: {concurrent_users}")
        print(f"   - 总请求数: {total_requests}")
        print(f"   - 成功率: {success_rate:.2%}")
        print(f"   - QPS: {qps:.0f}")
        print(f"   - 平均响应时间: {avg_response_time:.1f}ms")
        print(f"   - P95响应时间: {p95_response_time:.1f}ms")
    
    
    async def test_mixed_workload_performance(self, service_layer_manager, performance_benchmark):
        """测试混合工作负载性能"""
        manager = service_layer_manager
        
        # 模拟真实交易环境的混合负载
        workload_results = {}
        
        async def market_data_workload():
            """市场数据工作负载 (40% of total load)"""
            service = manager.get_service('market_data')
            results = []
            
            for _ in range(400):  # 40%负载
                start = time.perf_counter()
                try:
                    await service.get_real_time_data('000001.SZ')
                    results.append(time.perf_counter() - start)
                except:
                    pass
            
            return results
        
        async def trading_workload():
            """交易工作负载 (30% of total load)"""
            service = manager.get_service('trading')
            results = []
            
            for i in range(300):  # 30%负载
                start = time.perf_counter()
                try:
                    order_data = {
                        'portfolio_id': str(uuid.uuid4()),
                        'symbol': f'00000{(i%10)+1}.SZ',
                        'side': 'BUY',
                        'quantity': 100,
                        'price': Decimal('10.20'),
                        'order_type': 'LIMIT'
                    }
                    
                    with patch.object(service, '_check_risk_limits') as mock_risk:
                        mock_risk.return_value = True
                        await service.place_order(order_data)
                    
                    results.append(time.perf_counter() - start)
                except:
                    pass
                
                # 模拟交易间隔
                await asyncio.sleep(0.001)
            
            return results
        
        async def risk_workload():
            """风险计算工作负载 (20% of total load)"""
            service = manager.get_service('risk')
            results = []
            
            for _ in range(200):  # 20%负载
                start = time.perf_counter()
                try:
                    await service.calculate_var(str(uuid.uuid4()), confidence=0.95)
                    results.append(time.perf_counter() - start)
                except:
                    pass
                
                await asyncio.sleep(0.002)  # 风险计算相对较少
            
            return results
        
        async def portfolio_workload():
            """组合管理工作负载 (10% of total load)"""
            service = manager.get_service('portfolio')
            results = []
            
            for _ in range(100):  # 10%负载
                start = time.perf_counter()
                try:
                    await service.get_portfolio_summary(str(uuid.uuid4()))
                    results.append(time.perf_counter() - start)
                except:
                    pass
                
                await asyncio.sleep(0.005)  # 组合查询频率较低
            
            return results
        
        # 并行执行混合工作负载
        total_start_time = time.perf_counter()
        
        workload_tasks = [
            market_data_workload(),
            trading_workload(),
            risk_workload(),
            portfolio_workload()
        ]
        
        results = await asyncio.gather(*workload_tasks)
        
        total_end_time = time.perf_counter()
        total_test_duration = total_end_time - total_start_time
        
        # 分析各工作负载性能
        workload_names = ['market_data', 'trading', 'risk', 'portfolio']
        
        for i, workload_name in enumerate(workload_names):
            durations = results[i]
            if durations:
                avg_duration = statistics.mean(durations) * 1000  # ms
                p95_duration = statistics.quantiles(durations, n=20)[18] * 1000 if len(durations) > 20 else max(durations) * 1000
                
                workload_results[workload_name] = {
                    'avg_response_time_ms': avg_duration,
                    'p95_response_time_ms': p95_duration,
                    'request_count': len(durations),
                    'qps': len(durations) / total_test_duration
                }
        
        # 记录整体性能
        total_requests = sum(len(result) for result in results)
        overall_qps = total_requests / total_test_duration
        
        performance_benchmark.record_benchmark("mixed_workload", total_test_duration, total_requests)
        
        # 验证混合负载性能目标
        assert overall_qps >= 800, f"混合负载QPS不达标: {overall_qps:.0f} < 800"
        
        # 验证各工作负载响应时间
        for workload_name, metrics in workload_results.items():
            if workload_name == 'market_data':
                assert metrics['p95_response_time_ms'] <= 50, f"市场数据P95响应时间过长: {metrics['p95_response_time_ms']:.1f}ms"
            elif workload_name == 'trading':
                assert metrics['p95_response_time_ms'] <= 100, f"交易P95响应时间过长: {metrics['p95_response_time_ms']:.1f}ms"
            elif workload_name == 'risk':
                assert metrics['p95_response_time_ms'] <= 200, f"风险计算P95响应时间过长: {metrics['p95_response_time_ms']:.1f}ms"
        
        print(f"\n📊 混合工作负载性能测试结果:")
        print(f"   - 总体QPS: {overall_qps:.0f}")
        print(f"   - 总请求数: {total_requests}")
        print(f"   - 测试时长: {total_test_duration:.1f}s")
        for name, metrics in workload_results.items():
            print(f"   - {name}: QPS={metrics['qps']:.0f}, P95={metrics['p95_response_time_ms']:.1f}ms")
    
    
    # === 内存使用性能测试 ===
    
    @pytest.mark.slow
    async def test_memory_usage_under_sustained_load(self, service_layer_manager):
        """测试持续负载下的内存使用"""
        manager = service_layer_manager
        
        # 监控内存使用
        memory_snapshots = []
        
        def monitor_memory():
            """内存监控函数"""
            process = psutil.Process()
            while True:
                try:
                    memory_info = process.memory_info()
                    memory_snapshots.append({
                        'timestamp': datetime.now(),
                        'rss_mb': memory_info.rss / 1024 / 1024,
                        'vms_mb': memory_info.vms / 1024 / 1024,
                        'percent': process.memory_percent()
                    })
                    time.sleep(1)  # 每秒记录一次
                except:
                    break
        
        # 启动内存监控线程
        monitoring_thread = threading.Thread(target=monitor_memory)
        monitoring_thread.daemon = True
        monitoring_thread.start()
        
        # 持续负载测试 (5分钟)
        test_duration_seconds = 300
        start_time = time.perf_counter()
        
        async def sustained_load():
            services = ['market_data', 'trading', 'risk', 'portfolio']
            
            while time.perf_counter() - start_time < test_duration_seconds:
                # 随机调用各种服务
                service_name = services[int(time.perf_counter()) % len(services)]
                service = manager.get_service(service_name)
                
                try:
                    if service_name == 'market_data':
                        await service.get_real_time_data('000001.SZ')
                    elif service_name == 'trading':
                        await service.get_order_status(str(uuid.uuid4()))
                    elif service_name == 'risk':
                        await service.get_risk_metrics(str(uuid.uuid4()))
                    elif service_name == 'portfolio':
                        await service.get_portfolio_summary(str(uuid.uuid4()))
                except:
                    pass  # 忽略错误，专注于内存测试
                
                await asyncio.sleep(0.01)  # 100 QPS per task
        
        # 启动多个并发负载任务
        load_tasks = [sustained_load() for _ in range(10)]  # 10个并发任务
        await asyncio.gather(*load_tasks)
        
        # 停止内存监控
        monitoring_thread.join(timeout=1)
        
        # 分析内存使用
        if memory_snapshots:
            initial_memory = memory_snapshots[0]['rss_mb']
            final_memory = memory_snapshots[-1]['rss_mb']
            peak_memory = max(snapshot['rss_mb'] for snapshot in memory_snapshots)
            
            memory_growth = final_memory - initial_memory
            memory_growth_rate = memory_growth / (test_duration_seconds / 60)  # MB per minute
            
            print(f"\n📊 内存使用分析:")
            print(f"   - 初始内存: {initial_memory:.1f}MB")
            print(f"   - 最终内存: {final_memory:.1f}MB") 
            print(f"   - 峰值内存: {peak_memory:.1f}MB")
            print(f"   - 内存增长: {memory_growth:.1f}MB")
            print(f"   - 增长率: {memory_growth_rate:.1f}MB/min")
            
            # 验证内存性能目标
            assert peak_memory <= 2048, f"峰值内存使用过高: {peak_memory:.1f}MB > 2GB"
            assert memory_growth_rate <= 10, f"内存增长率过高: {memory_growth_rate:.1f}MB/min"
    
    
    # === API响应时间基准测试 ===
    
    async def test_api_response_time_benchmarks(self, service_layer_manager, performance_benchmark):
        """测试API响应时间基准"""
        manager = service_layer_manager
        
        # 定义API测试场景
        api_scenarios = [
            {
                'name': 'get_real_time_data',
                'service': 'market_data',
                'method': 'get_real_time_data',
                'args': ['000001.SZ'],
                'target_p95_ms': 50
            },
            {
                'name': 'place_order',
                'service': 'trading', 
                'method': 'place_order',
                'args': [{
                    'portfolio_id': str(uuid.uuid4()),
                    'symbol': '000001.SZ',
                    'side': 'BUY',
                    'quantity': 100,
                    'price': Decimal('10.20'),
                    'order_type': 'LIMIT'
                }],
                'target_p95_ms': 100
            },
            {
                'name': 'calculate_var',
                'service': 'risk',
                'method': 'calculate_var', 
                'args': [str(uuid.uuid4())],
                'kwargs': {'confidence': 0.95},
                'target_p95_ms': 200
            },
            {
                'name': 'get_portfolio_summary',
                'service': 'portfolio',
                'method': 'get_portfolio_summary',
                'args': [str(uuid.uuid4())],
                'target_p95_ms': 150
            }
        ]
        
        benchmark_results = {}
        
        for scenario in api_scenarios:
            service = manager.get_service(scenario['service'])
            method = getattr(service, scenario['method'])
            
            # 执行多次测试获得统计数据
            durations = []
            successful_calls = 0
            
            for _ in range(100):  # 100次调用
                start_time = time.perf_counter()
                
                try:
                    # 准备参数
                    args = scenario.get('args', [])
                    kwargs = scenario.get('kwargs', {})
                    
                    # Mock风险检查（交易服务需要）
                    if scenario['service'] == 'trading':
                        with patch.object(service, '_check_risk_limits') as mock_risk:
                            mock_risk.return_value = True
                            await method(*args, **kwargs)
                    else:
                        await method(*args, **kwargs)
                    
                    duration = time.perf_counter() - start_time
                    durations.append(duration)
                    successful_calls += 1
                    
                except Exception as e:
                    # 记录失败但继续测试
                    pass
            
            if durations:
                avg_duration = statistics.mean(durations) * 1000
                p95_duration = statistics.quantiles(durations, n=20)[18] * 1000 if len(durations) > 20 else max(durations) * 1000
                
                benchmark_results[scenario['name']] = {
                    'avg_response_time_ms': avg_duration,
                    'p95_response_time_ms': p95_duration,
                    'success_rate': successful_calls / 100,
                    'target_p95_ms': scenario['target_p95_ms']
                }
                
                # 记录性能基准
                performance_benchmark.record_benchmark(scenario['name'], avg_duration / 1000, successful_calls)
                
                # 验证性能目标
                assert p95_duration <= scenario['target_p95_ms'], \
                    f"{scenario['name']} P95响应时间超标: {p95_duration:.1f}ms > {scenario['target_p95_ms']}ms"
        
        print(f"\n📊 API响应时间基准测试:")
        for api_name, metrics in benchmark_results.items():
            print(f"   - {api_name}:")
            print(f"     平均: {metrics['avg_response_time_ms']:.1f}ms")
            print(f"     P95: {metrics['p95_response_time_ms']:.1f}ms") 
            print(f"     目标: {metrics['target_p95_ms']}ms")
            print(f"     成功率: {metrics['success_rate']:.1%}")
    
    
    # === 吞吐量压力测试 ===
    
    async def test_system_throughput_limits(self, service_layer_manager, performance_benchmark):
        """测试系统吞吐量极限"""
        manager = service_layer_manager
        
        # 逐步增加负载直到找到系统极限
        load_levels = [100, 300, 500, 800, 1000, 1500, 2000]
        throughput_results = []
        
        for target_qps in load_levels:
            print(f"\n🔧 测试负载级别: {target_qps} QPS")
            
            # 运行60秒压力测试
            test_duration = 60
            interval = 1.0 / target_qps  # 请求间隔
            
            successful_requests = 0
            failed_requests = 0
            response_times = []
            
            async def load_generator():
                nonlocal successful_requests, failed_requests
                
                start_time = time.perf_counter()
                
                while time.perf_counter() - start_time < test_duration:
                    request_start = time.perf_counter()
                    
                    try:
                        # 随机选择API调用
                        service_type = ['market_data', 'trading', 'portfolio'][int(time.perf_counter()) % 3]
                        service = manager.get_service(service_type)
                        
                        if service_type == 'market_data':
                            await service.get_real_time_data('000001.SZ')
                        elif service_type == 'trading':
                            await service.get_order_status(str(uuid.uuid4()))
                        else:  # portfolio
                            await service.get_portfolio_summary(str(uuid.uuid4()))
                        
                        successful_requests += 1
                        response_time = time.perf_counter() - request_start
                        response_times.append(response_time)
                        
                    except Exception as e:
                        failed_requests += 1
                    
                    # 控制请求频率
                    elapsed = time.perf_counter() - request_start
                    sleep_time = max(0, interval - elapsed)
                    if sleep_time > 0:
                        await asyncio.sleep(sleep_time)
            
            # 启动负载生成器
            load_start = time.perf_counter()
            await load_generator()
            load_end = time.perf_counter()
            
            actual_duration = load_end - load_start
            actual_qps = (successful_requests + failed_requests) / actual_duration
            successful_qps = successful_requests / actual_duration
            error_rate = failed_requests / (successful_requests + failed_requests) if (successful_requests + failed_requests) > 0 else 0
            
            # 计算响应时间统计
            if response_times:
                avg_response_time = statistics.mean(response_times) * 1000
                p95_response_time = statistics.quantiles(response_times, n=20)[18] * 1000 if len(response_times) > 20 else max(response_times) * 1000
            else:
                avg_response_time = p95_response_time = 0
            
            throughput_results.append({
                'target_qps': target_qps,
                'actual_qps': actual_qps,
                'successful_qps': successful_qps,
                'error_rate': error_rate,
                'avg_response_time_ms': avg_response_time,
                'p95_response_time_ms': p95_response_time,
                'successful_requests': successful_requests,
                'failed_requests': failed_requests
            })
            
            print(f"   实际QPS: {actual_qps:.0f}")
            print(f"   成功QPS: {successful_qps:.0f}")  
            print(f"   错误率: {error_rate:.1%}")
            print(f"   P95响应时间: {p95_response_time:.1f}ms")
            
            # 如果错误率超过5%，停止增加负载
            if error_rate > 0.05:
                print(f"   ⚠️  错误率过高，停止负载测试")
                break
            
            # 如果P95响应时间超过500ms，系统接近极限
            if p95_response_time > 500:
                print(f"   ⚠️  响应时间过长，接近系统极限")
                break
        
        # 分析吞吐量极限
        max_sustainable_qps = 0
        for result in throughput_results:
            if result['error_rate'] <= 0.01 and result['p95_response_time_ms'] <= 200:
                max_sustainable_qps = max(max_sustainable_qps, result['successful_qps'])
        
        # 记录系统吞吐量极限
        performance_benchmark.record_benchmark("max_sustainable_throughput", 1.0, max_sustainable_qps)
        
        print(f"\n📈 系统吞吐量分析:")
        print(f"   - 最大可持续QPS: {max_sustainable_qps:.0f}")
        print(f"   - 测试负载级别: {len(throughput_results)}")
        
        # 验证系统能够处理基础负载要求
        assert max_sustainable_qps >= 800, f"系统吞吐量不达标: {max_sustainable_qps:.0f} < 800 QPS"
    
    
    # === 资源利用率测试 ===
    
    async def test_cpu_utilization_under_load(self, service_layer_manager):
        """测试负载下CPU利用率"""
        manager = service_layer_manager
        
        # CPU监控
        cpu_snapshots = []
        
        def monitor_cpu():
            while True:
                try:
                    cpu_percent = psutil.cpu_percent(interval=1)
                    cpu_snapshots.append({
                        'timestamp': datetime.now(),
                        'cpu_percent': cpu_percent
                    })
                except:
                    break
        
        # 启动CPU监控
        cpu_thread = threading.Thread(target=monitor_cpu)
        cpu_thread.daemon = True
        cpu_thread.start()
        
        # 高CPU负载测试
        async def cpu_intensive_workload():
            """CPU密集型工作负载"""
            for _ in range(1000):
                try:
                    # VaR计算（CPU密集型）
                    risk_service = manager.get_service('risk')
                    await risk_service.calculate_var(
                        portfolio_id=str(uuid.uuid4()),
                        method='monte_carlo',  # 最CPU密集的方法
                        confidence=0.99
                    )
                except:
                    pass
        
        # 运行CPU密集型负载
        start_time = time.perf_counter()
        
        load_tasks = [cpu_intensive_workload() for _ in range(4)]  # 4个并发任务
        await asyncio.gather(*load_tasks)
        
        end_time = time.perf_counter()
        test_duration = end_time - start_time
        
        # 等待CPU监控数据
        await asyncio.sleep(2)
        
        # 分析CPU使用
        if cpu_snapshots:
            avg_cpu = statistics.mean([s['cpu_percent'] for s in cpu_snapshots])
            max_cpu = max([s['cpu_percent'] for s in cpu_snapshots])
            
            print(f"\n📊 CPU利用率分析:")
            print(f"   - 平均CPU使用率: {avg_cpu:.1f}%")
            print(f"   - 峰值CPU使用率: {max_cpu:.1f}%")
            print(f"   - 测试时长: {test_duration:.1f}s")
            
            # CPU使用率应该合理（不超过80%）
            assert avg_cpu <= 80, f"平均CPU使用率过高: {avg_cpu:.1f}%"
            assert max_cpu <= 95, f"峰值CPU使用率过高: {max_cpu:.1f}%"
    
    
    # === 缓存性能测试 ===
    
    async def test_cache_performance_impact(self, service_layer_manager, performance_benchmark):
        """测试缓存对性能的影响"""
        manager = service_layer_manager
        market_data_service = manager.get_service('market_data')
        
        symbol = '000001.SZ'
        
        # 测试无缓存性能
        cache_disabled_durations = []
        
        # 禁用缓存
        with patch.object(market_data_service, '_cache_enabled', False):
            for _ in range(50):
                start = time.perf_counter()
                try:
                    await market_data_service.get_real_time_data(symbol)
                    cache_disabled_durations.append(time.perf_counter() - start)
                except:
                    pass
        
        # 测试有缓存性能
        cache_enabled_durations = []
        
        # 启用缓存并预热
        await market_data_service.get_real_time_data(symbol)  # 预热缓存
        
        for _ in range(50):
            start = time.perf_counter()
            try:
                await market_data_service.get_real_time_data(symbol)
                cache_enabled_durations.append(time.perf_counter() - start)
            except:
                pass
        
        # 性能对比分析
        if cache_disabled_durations and cache_enabled_durations:
            avg_no_cache = statistics.mean(cache_disabled_durations) * 1000
            avg_with_cache = statistics.mean(cache_enabled_durations) * 1000
            
            performance_improvement = (avg_no_cache - avg_with_cache) / avg_no_cache
            
            print(f"\n📊 缓存性能影响分析:")
            print(f"   - 无缓存平均响应: {avg_no_cache:.2f}ms")
            print(f"   - 有缓存平均响应: {avg_with_cache:.2f}ms")
            print(f"   - 性能提升: {performance_improvement:.1%}")
            
            # 缓存应该带来显著性能提升
            assert performance_improvement >= 0.5, f"缓存性能提升不明显: {performance_improvement:.1%}"
            assert avg_with_cache <= 5, f"缓存命中响应时间仍然过长: {avg_with_cache:.2f}ms"
    
    
    # === 数据库连接池性能测试 ===
    
    async def test_database_connection_pool_performance(self, service_layer_manager):
        """测试数据库连接池性能"""
        manager = service_layer_manager
        
        # 模拟高并发数据库访问
        async def db_access_task(task_id: int):
            """数据库访问任务"""
            results = []
            
            for i in range(20):  # 每个任务20次数据库操作
                start_time = time.perf_counter()
                
                try:
                    # 通过不同服务访问数据库
                    if i % 4 == 0:
                        service = manager.get_service('market_data')
                        await service._save_market_data({'symbol': '000001.SZ'})
                    elif i % 4 == 1:
                        service = manager.get_service('trading')
                        await service._save_order({'order_id': str(uuid.uuid4())})
                    elif i % 4 == 2:
                        service = manager.get_service('risk')
                        await service._save_risk_metrics({'portfolio_id': str(uuid.uuid4())})
                    else:
                        service = manager.get_service('portfolio')
                        await service._save_portfolio({'portfolio_id': str(uuid.uuid4())})
                    
                    duration = time.perf_counter() - start_time
                    results.append({
                        'task_id': task_id,
                        'operation_id': i,
                        'duration': duration,
                        'success': True
                    })
                    
                except Exception as e:
                    duration = time.perf_counter() - start_time
                    results.append({
                        'task_id': task_id,
                        'operation_id': i,
                        'duration': duration,
                        'success': False,
                        'error': str(e)
                    })
            
            return results
        
        # 启动50个并发任务（总共1000次数据库操作）
        concurrent_tasks = 50
        
        start_time = time.perf_counter()
        task_results = await asyncio.gather(*[
            db_access_task(i) for i in range(concurrent_tasks)
        ])
        end_time = time.perf_counter()
        
        # 汇总结果
        all_operations = []
        for task_result in task_results:
            all_operations.extend(task_result)
        
        successful_operations = [op for op in all_operations if op['success']]
        failed_operations = [op for op in all_operations if not op['success']]
        
        total_duration = end_time - start_time
        success_rate = len(successful_operations) / len(all_operations)
        avg_db_response = statistics.mean([op['duration'] for op in successful_operations]) * 1000
        db_ops_per_second = len(successful_operations) / total_duration
        
        print(f"\n📊 数据库连接池性能:")
        print(f"   - 并发任务数: {concurrent_tasks}")
        print(f"   - 总数据库操作: {len(all_operations)}")
        print(f"   - 成功率: {success_rate:.2%}")
        print(f"   - 数据库OPS: {db_ops_per_second:.0f}")
        print(f"   - 平均DB响应: {avg_db_response:.1f}ms")
        
        # 验证数据库性能目标
        assert success_rate >= 0.98, f"数据库操作成功率过低: {success_rate:.2%}"
        assert db_ops_per_second >= 100, f"数据库OPS不达标: {db_ops_per_second:.0f} < 100"
        assert avg_db_response <= 50, f"数据库平均响应时间过长: {avg_db_response:.1f}ms"
    
    
    # === 长期稳定性测试 ===
    
    @pytest.mark.slow
    async def test_long_term_stability(self, service_layer_manager):
        """测试长期运行稳定性"""
        manager = service_layer_manager
        
        # 长期运行测试 (30分钟)
        test_duration_minutes = 30
        test_duration_seconds = test_duration_minutes * 60
        
        # 监控指标
        stability_metrics = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'memory_samples': [],
            'response_time_samples': [],
            'error_events': []
        }
        
        async def stability_load():
            """稳定性负载生成器"""
            start_time = time.perf_counter()
            
            while time.perf_counter() - start_time < test_duration_seconds:
                request_start = time.perf_counter()
                
                try:
                    # 轮流调用各种服务
                    service_types = ['market_data', 'trading', 'risk', 'portfolio']
                    service_type = service_types[stability_metrics['total_requests'] % len(service_types)]
                    service = manager.get_service(service_type)
                    
                    if service_type == 'market_data':
                        await service.get_real_time_data('000001.SZ')
                    elif service_type == 'trading':
                        await service.get_positions(str(uuid.uuid4()))
                    elif service_type == 'risk':
                        await service.get_risk_metrics(str(uuid.uuid4()))
                    else:  # portfolio
                        await service.get_portfolio_summary(str(uuid.uuid4()))
                    
                    stability_metrics['successful_requests'] += 1
                    response_time = time.perf_counter() - request_start
                    stability_metrics['response_time_samples'].append(response_time * 1000)
                    
                except Exception as e:
                    stability_metrics['failed_requests'] += 1
                    stability_metrics['error_events'].append({
                        'timestamp': datetime.now(),
                        'error': str(e),
                        'service_type': service_type
                    })
                
                stability_metrics['total_requests'] += 1
                
                # 每分钟记录一次内存使用
                if stability_metrics['total_requests'] % 600 == 0:  # 10 QPS * 60s
                    try:
                        process = psutil.Process()
                        memory_mb = process.memory_info().rss / 1024 / 1024
                        stability_metrics['memory_samples'].append({
                            'timestamp': datetime.now(),
                            'memory_mb': memory_mb,
                            'minutes_elapsed': (time.perf_counter() - start_time) / 60
                        })
                    except:
                        pass
                
                # 稳定的10 QPS
                await asyncio.sleep(0.1)
        
        print(f"\n🕐 开始长期稳定性测试 ({test_duration_minutes}分钟)...")
        
        # 运行稳定性测试
        await stability_load()
        
        # 分析稳定性结果
        total_requests = stability_metrics['total_requests']
        success_rate = stability_metrics['successful_requests'] / total_requests if total_requests > 0 else 0
        
        if stability_metrics['response_time_samples']:
            avg_response = statistics.mean(stability_metrics['response_time_samples'])
            response_time_trend = self._analyze_response_time_trend(stability_metrics['response_time_samples'])
        else:
            avg_response = response_time_trend = 0
        
        memory_growth = 0
        if len(stability_metrics['memory_samples']) >= 2:
            initial_memory = stability_metrics['memory_samples'][0]['memory_mb']
            final_memory = stability_metrics['memory_samples'][-1]['memory_mb']
            memory_growth = final_memory - initial_memory
        
        print(f"\n📊 长期稳定性测试结果:")
        print(f"   - 总请求数: {total_requests}")
        print(f"   - 成功率: {success_rate:.3%}")
        print(f"   - 平均响应时间: {avg_response:.1f}ms")
        print(f"   - 响应时间趋势: {response_time_trend:.2f}ms/hour")
        print(f"   - 内存增长: {memory_growth:.1f}MB")
        print(f"   - 错误事件: {len(stability_metrics['error_events'])}")
        
        # 验证长期稳定性目标
        assert success_rate >= 0.995, f"长期成功率不达标: {success_rate:.3%}"
        assert avg_response <= 100, f"长期平均响应时间过长: {avg_response:.1f}ms"
        assert memory_growth <= 500, f"内存泄漏风险: {memory_growth:.1f}MB增长"
        assert abs(response_time_trend) <= 10, f"响应时间退化: {response_time_trend:.2f}ms/hour"
    
    
    def _analyze_response_time_trend(self, response_times: List[float]) -> float:
        """分析响应时间趋势"""
        if len(response_times) < 100:
            return 0.0
        
        # 计算每10%数据段的平均响应时间
        segment_size = len(response_times) // 10
        segment_averages = []
        
        for i in range(10):
            start_idx = i * segment_size
            end_idx = start_idx + segment_size
            segment_data = response_times[start_idx:end_idx]
            if segment_data:
                segment_averages.append(statistics.mean(segment_data))
        
        # 计算趋势（最后段 - 第一段）/ 时间
        if len(segment_averages) >= 2:
            trend = segment_averages[-1] - segment_averages[0]  # ms difference
            return trend * 6  # 转换为每小时趋势 (10个段 = 1小时，所以 * 6)
        
        return 0.0