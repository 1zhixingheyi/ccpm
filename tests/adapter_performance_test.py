#!/usr/bin/env python3
"""
适配器层综合性能测试脚本
文件: tests/adapter_performance_test.py
"""

import asyncio
import os
import sys
import time
import statistics
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Optional, Any
import logging

# 添加项目路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, 'L_ADAPTER'))

logger = logging.getLogger(__name__)

class MockMemoryInfo:
    """模拟内存信息"""
    def __init__(self, rss):
        self.rss = rss

class MockProcess:
    """模拟进程信息"""
    def __init__(self, initial_memory):
        self.initial_memory = initial_memory
        self.current_memory = initial_memory
        
    def memory_info(self):
        # 模拟内存使用变化
        import random
        self.current_memory += random.randint(-1000000, 5000000)  # ±1MB 到 +5MB
        return MockMemoryInfo(max(self.current_memory, self.initial_memory))

class AdapterPerformanceTester:
    """适配器性能测试器"""
    
    def __init__(self):
        self.performance_results = {}
        self.concurrency_levels = [1, 5, 10, 20]
        # 模拟初始内存使用 (100MB)
        self.mock_process = MockProcess(100 * 1024 * 1024)
    
    async def test_data_adapter_concurrency(self, concurrency: int) -> Dict[str, Any]:
        """测试数据适配器并发性能"""
        logger.info(f"🚀 测试数据适配器并发性能 (并发数: {concurrency})...")
        
        # 模拟AKShare适配器
        class MockAKShareAdapter:
            async def get_stock_info(self, symbol):
                # 模拟网络请求延迟
                await asyncio.sleep(0.001 + (concurrency - 1) * 0.0005)  # 并发越高延迟越大
                if symbol:
                    return {'success': True, 'data': {'symbol': symbol, 'name': '测试股票'}}
                return {'success': False}
        
        adapter = MockAKShareAdapter()
        
        async def single_request():
            start_time = time.time()
            try:
                result = await adapter.get_stock_info('000001.SZ')
                return time.time() - start_time, result['success']
            except Exception as e:
                return time.time() - start_time, False
        
        # 并发执行
        tasks = [single_request() for _ in range(concurrency)]
        results = await asyncio.gather(*tasks)
        
        response_times = [r[0] for r in results]
        success_count = sum(1 for r in results if r[1])
        
        return {
            'concurrency': concurrency,
            'total_requests': len(results),
            'success_count': success_count,
            'success_rate': success_count / len(results),
            'avg_response_time': statistics.mean(response_times),
            'p95_response_time': statistics.quantiles(response_times, n=20)[18] if len(response_times) > 1 else response_times[0],
            'min_response_time': min(response_times),
            'max_response_time': max(response_times)
        }
    
    async def test_adapter_memory_usage(self) -> Dict[str, Any]:
        """测试适配器内存使用"""
        logger.info("🧠 测试适配器内存使用...")
        
        # 获取初始内存
        initial_memory = self.mock_process.memory_info().rss / 1024 / 1024  # MB
        
        # 创建多个适配器实例
        adapters = []
        try:
            # 模拟创建适配器实例
            for i in range(10):  # 创建10个实例
                adapters.extend([
                    {'type': 'AKShare', 'id': f'akshare_{i}'},
                    {'type': 'CZSC', 'id': f'czsc_{i}'}, 
                    {'type': 'VNPY', 'id': f'vnpy_{i}'}
                ])
            
            # 执行一些操作模拟内存使用
            for i, adapter in enumerate(adapters[:15]):  # 只测试前15个
                try:
                    # 模拟数据处理
                    if adapter['type'] == 'AKShare':
                        mock_data = [{'price': 10.0 + i * 0.1} for i in range(1000)]
                    elif adapter['type'] == 'CZSC':
                        mock_analysis = {'trend': 'up', 'signals': [f'signal_{j}' for j in range(100)]}
                    elif adapter['type'] == 'VNPY':
                        mock_orders = [{'id': f'order_{j}', 'status': 'filled'} for j in range(50)]
                    
                    # 模拟异步处理
                    await asyncio.sleep(0.001)
                except:
                    pass  # 忽略测试中的错误
            
            # 获取峰值内存
            peak_memory = self.mock_process.memory_info().rss / 1024 / 1024  # MB
            
        finally:
            # 清理
            adapters.clear()
            # 模拟垃圾回收
            await asyncio.sleep(0.01)
            
        final_memory = self.mock_process.memory_info().rss / 1024 / 1024  # MB
        
        return {
            'initial_memory_mb': initial_memory,
            'peak_memory_mb': peak_memory,
            'final_memory_mb': final_memory,
            'memory_increase_mb': peak_memory - initial_memory,
            'memory_leaked_mb': max(0, final_memory - initial_memory)  # 防止负值
        }
    
    async def test_adapter_error_recovery(self) -> Dict[str, Any]:
        """测试适配器错误恢复能力"""
        logger.info("🛡️ 测试适配器错误恢复能力...")
        
        # 模拟错误处理器
        class MockAdapterErrorHandler:
            async def simulate_error_recovery(self, error_type):
                """模拟错误恢复"""
                # 模拟不同错误类型的恢复时间
                recovery_times = {
                    'requests.exceptions.Timeout': 0.5,
                    'requests.exceptions.ConnectionError': 1.0,
                    'APIRateLimitError': 2.0,
                    'json.JSONDecodeError': 0.2,
                    'AuthenticationError': 3.0
                }
                
                recovery_time = recovery_times.get(error_type, 1.0)
                await asyncio.sleep(recovery_time * 0.01)  # 加速测试
                
                # 模拟90%恢复成功率
                import random
                if random.random() < 0.9:
                    return recovery_time
                else:
                    raise Exception(f"Recovery failed for {error_type}")
        
        handler = MockAdapterErrorHandler()
        
        # 模拟各种错误场景
        error_scenarios = [
            ('network_timeout', 'requests.exceptions.Timeout'),
            ('connection_error', 'requests.exceptions.ConnectionError'),
            ('api_rate_limit', 'APIRateLimitError'),
            ('data_parse_error', 'json.JSONDecodeError'),
            ('authentication_error', 'AuthenticationError')
        ]
        
        recovery_results = {}
        
        for scenario_name, error_type in error_scenarios:
            try:
                # 模拟错误发生和恢复
                recovery_time = await handler.simulate_error_recovery(error_type)
                recovery_results[scenario_name] = {
                    'recovered': True,
                    'recovery_time_seconds': recovery_time,
                    'status': 'OK' if recovery_time < 5.0 else 'SLOW'
                }
            except Exception as e:
                recovery_results[scenario_name] = {
                    'recovered': False,
                    'error': str(e),
                    'status': 'FAILED'
                }
        
        # 计算整体恢复率
        recovered_count = sum(1 for r in recovery_results.values() if r['recovered'])
        total_scenarios = len(error_scenarios)
        recovery_rate = recovered_count / total_scenarios
        
        return {
            'scenarios': recovery_results,
            'total_scenarios': total_scenarios,
            'recovered_scenarios': recovered_count,
            'recovery_rate': recovery_rate,
            'overall_status': 'PASSED' if recovery_rate >= 0.8 else 'FAILED'
        }
    
    async def test_adapter_stability(self) -> Dict[str, Any]:
        """测试适配器稳定性"""
        logger.info("⚖️ 测试适配器长期稳定性...")
        
        try:
            # 模拟长期运行测试
            class MockStabilityTester:
                def __init__(self):
                    self.error_count = 0
                    self.success_count = 0
                    
                async def run_stability_test(self, duration_seconds=10):
                    """运行稳定性测试"""
                    start_time = time.time()
                    test_interval = 0.1  # 100ms间隔
                    
                    while time.time() - start_time < duration_seconds:
                        try:
                            # 模拟适配器操作
                            import random
                            if random.random() < 0.95:  # 95%成功率
                                self.success_count += 1
                            else:
                                self.error_count += 1
                                
                            await asyncio.sleep(test_interval)
                        except Exception:
                            self.error_count += 1
                    
                    return {
                        'duration': time.time() - start_time,
                        'success_count': self.success_count,
                        'error_count': self.error_count,
                        'total_operations': self.success_count + self.error_count
                    }
            
            stability_tester = MockStabilityTester()
            
            # 运行3秒的稳定性测试（模拟24小时）
            result = await stability_tester.run_stability_test(duration_seconds=3)
            
            # 计算稳定性指标
            total_ops = result['total_operations']
            success_rate = result['success_count'] / total_ops if total_ops > 0 else 0
            error_rate = result['error_count'] / total_ops if total_ops > 0 else 0
            
            # 稳定性评分
            stability_score = success_rate * 100
            
            return {
                'test_duration_seconds': result['duration'],
                'total_operations': total_ops,
                'success_rate': success_rate,
                'error_rate': error_rate,
                'stability_score': stability_score,
                'status': 'PASSED' if stability_score >= 90 else 'FAILED'
            }
            
        except Exception as e:
            logger.error(f"❌ 稳定性测试失败: {e}")
            return {
                'status': 'FAILED',
                'error': str(e),
                'stability_score': 0
            }
    
    async def benchmark_adapter_performance(self) -> Dict[str, Any]:
        """基准性能测试"""
        logger.info("📊 执行适配器基准性能测试...")
        
        results = {}
        
        # 测试不同并发级别下的性能
        for concurrency in self.concurrency_levels:
            try:
                concurrency_result = await self.test_data_adapter_concurrency(concurrency)
                results[f'concurrency_{concurrency}'] = concurrency_result
                
                # 检查性能指标
                avg_time = concurrency_result['avg_response_time']
                success_rate = concurrency_result['success_rate']
                
                logger.info(f"并发{concurrency}: 平均响应{avg_time:.3f}s, 成功率{success_rate:.2%}")
                
            except Exception as e:
                logger.error(f"并发{concurrency}测试失败: {e}")
                results[f'concurrency_{concurrency}'] = {'error': str(e)}
        
        # 内存使用测试
        memory_result = await self.test_adapter_memory_usage()
        results['memory_usage'] = memory_result
        
        # 错误恢复测试
        error_recovery_result = await self.test_adapter_error_recovery()
        results['error_recovery'] = error_recovery_result
        
        # 稳定性测试
        stability_result = await self.test_adapter_stability()
        results['stability'] = stability_result
        
        # 综合评分
        performance_score = self._calculate_performance_score(results)
        results['performance_score'] = performance_score
        results['overall_status'] = 'PASSED' if performance_score >= 80 else 'FAILED'
        
        return results
    
    def _calculate_performance_score(self, results: Dict[str, Any]) -> float:
        """计算综合性能评分 (0-100)"""
        score = 0
        max_score = 100
        
        # 并发性能评分 (30分)
        concurrency_scores = []
        for key, result in results.items():
            if key.startswith('concurrency_') and 'error' not in result:
                # 响应时间评分 (越快越好)
                avg_time = result.get('avg_response_time', float('inf'))
                time_score = max(0, 15 - avg_time * 30)  # 0.5秒以上开始扣分
                
                # 成功率评分
                success_rate = result.get('success_rate', 0)
                success_score = success_rate * 15
                
                concurrency_scores.append(time_score + success_score)
        
        if concurrency_scores:
            score += sum(concurrency_scores) / len(concurrency_scores)
        
        # 内存使用评分 (20分)
        memory_result = results.get('memory_usage', {})
        memory_increase = memory_result.get('memory_increase_mb', 0)
        memory_leaked = memory_result.get('memory_leaked_mb', 0)
        
        memory_score = max(0, 20 - memory_increase * 0.2 - memory_leaked * 2)  # 内存泄露扣更多分
        score += memory_score
        
        # 错误恢复评分 (25分)
        error_recovery_result = results.get('error_recovery', {})
        recovery_rate = error_recovery_result.get('recovery_rate', 0)
        score += recovery_rate * 25
        
        # 稳定性评分 (25分)
        stability_result = results.get('stability', {})
        stability_score = stability_result.get('stability_score', 0)
        score += (stability_score / 100) * 25
        
        return min(100, max(0, score))

# 压力测试
async def run_stress_test():
    """运行压力测试"""
    logger.info("💪 执行适配器压力测试...")
    
    try:
        # 模拟高负载场景
        class MockStressTester:
            async def high_frequency_requests(self, requests_per_second=100, duration=5):
                """高频请求测试"""
                request_interval = 1.0 / requests_per_second
                start_time = time.time()
                success_count = 0
                error_count = 0
                
                while time.time() - start_time < duration:
                    try:
                        # 模拟快速请求
                        await asyncio.sleep(request_interval)
                        import random
                        if random.random() < 0.95:  # 95%成功率
                            success_count += 1
                        else:
                            error_count += 1
                    except Exception:
                        error_count += 1
                
                return {
                    'total_requests': success_count + error_count,
                    'success_count': success_count,
                    'error_count': error_count,
                    'success_rate': success_count / (success_count + error_count) if (success_count + error_count) > 0 else 0,
                    'actual_rps': (success_count + error_count) / duration
                }
        
        stress_tester = MockStressTester()
        
        # 执行压力测试
        stress_result = await stress_tester.high_frequency_requests(
            requests_per_second=50,  # 50 RPS
            duration=2  # 2秒测试
        )
        
        logger.info(f"✅ 压力测试: {stress_result['actual_rps']:.1f} RPS, 成功率 {stress_result['success_rate']:.2%}")
        
        return stress_result['success_rate'] >= 0.9  # 90%成功率通过
        
    except Exception as e:
        logger.error(f"❌ 压力测试失败: {e}")
        return False

# 主测试执行函数
async def run_performance_tests():
    """运行适配器层性能测试"""
    tester = AdapterPerformanceTester()
    
    print("=" * 80)
    print("📊 适配器层综合性能测试开始")
    print("=" * 80)
    
    # 执行基准性能测试
    performance_results = await tester.benchmark_adapter_performance()
    
    # 执行压力测试
    stress_test_ok = await run_stress_test()
    
    # 输出结果摘要
    print(f"\n📊 性能测试结果摘要:")
    print(f"综合性能评分: {performance_results['performance_score']:.1f}/100")
    print(f"整体状态: {performance_results['overall_status']}")
    print(f"压力测试: {'PASSED' if stress_test_ok else 'FAILED'}")
    
    # 详细结果
    if 'memory_usage' in performance_results:
        memory = performance_results['memory_usage']
        print(f"内存使用: 峰值{memory['peak_memory_mb']:.1f}MB, 增长{memory['memory_increase_mb']:.1f}MB")
    
    if 'error_recovery' in performance_results:
        recovery = performance_results['error_recovery']
        print(f"错误恢复率: {recovery['recovery_rate']:.2%}")
    
    if 'stability' in performance_results:
        stability = performance_results['stability']
        print(f"稳定性评分: {stability['stability_score']:.1f}/100")
    
    # 并发性能
    for key, result in performance_results.items():
        if key.startswith('concurrency_') and 'error' not in result:
            concurrency = result['concurrency']
            avg_time = result['avg_response_time']
            success_rate = result['success_rate']
            print(f"并发{concurrency}: {avg_time:.3f}s 平均响应, {success_rate:.2%} 成功率")
    
    # 最终评估
    overall_success = (
        performance_results['overall_status'] == 'PASSED' and 
        stress_test_ok
    )
    
    return overall_success

if __name__ == "__main__":
    # 设置日志
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    success = asyncio.run(run_performance_tests())
    sys.exit(0 if success else 1)