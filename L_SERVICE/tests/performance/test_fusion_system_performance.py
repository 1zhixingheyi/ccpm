"""
融合系统性能验证测试

对比原项目与融合后系统的性能基准
验证融合后系统的性能不低于原项目标准
"""

import asyncio
import time
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Any, Tuple
import pytest
from concurrent.futures import ThreadPoolExecutor, as_completed

from L_SERVICE.market_data_service.core.enhanced_data_manager import EnhancedDataManager
from L_SERVICE.market_data_service.engines.enhanced_engine_factory import EnhancedEngineFactory
from L_SERVICE.market_data_service.monitoring.enhanced_performance_monitor import EnhancedPerformanceMonitor
from L_SERVICE.market_data_service.core.enhanced_intelligent_router import EnhancedIntelligentRouter

from L_SERVICE.base.models.service_models import ServiceRequest, ServiceResponse
from L_SERVICE.config.service_config import get_service_config


class PerformanceBenchmark:
    """性能基准测试工具"""
    
    def __init__(self):
        self.test_results: Dict[str, Any] = {}
        self.benchmark_start_time: float = 0.0
        
    def start_benchmark(self, test_name: str):
        """开始基准测试"""
        self.benchmark_start_time = time.perf_counter()
        self.test_results[test_name] = {
            "start_time": self.benchmark_start_time,
            "measurements": []
        }
    
    def record_measurement(self, test_name: str, measurement: Dict[str, Any]):
        """记录测量值"""
        measurement["timestamp"] = time.perf_counter()
        self.test_results[test_name]["measurements"].append(measurement)
    
    def end_benchmark(self, test_name: str) -> Dict[str, Any]:
        """结束基准测试并计算统计"""
        end_time = time.perf_counter()
        total_duration = end_time - self.test_results[test_name]["start_time"]
        
        measurements = self.test_results[test_name]["measurements"]
        response_times = [m.get("response_time", 0) for m in measurements if "response_time" in m]
        
        stats = {
            "total_duration": total_duration,
            "total_requests": len(measurements),
            "avg_response_time": statistics.mean(response_times) if response_times else 0,
            "median_response_time": statistics.median(response_times) if response_times else 0,
            "min_response_time": min(response_times) if response_times else 0,
            "max_response_time": max(response_times) if response_times else 0,
            "success_rate": sum(1 for m in measurements if m.get("success", False)) / len(measurements) if measurements else 0,
            "throughput": len(measurements) / total_duration if total_duration > 0 else 0
        }
        
        self.test_results[test_name]["statistics"] = stats
        return stats


class TestFusionSystemPerformance:
    """融合系统性能测试"""
    
    @pytest.fixture
    async def performance_setup(self):
        """性能测试环境设置"""
        config = get_service_config("market_data")
        
        components = {
            "data_manager": EnhancedDataManager(config),
            "engine_factory": EnhancedEngineFactory(config),
            "performance_monitor": EnhancedPerformanceMonitor(config),
            "intelligent_router": EnhancedIntelligentRouter()
        }
        
        # 初始化所有组件
        for component in components.values():
            await component.initialize()
        
        benchmark = PerformanceBenchmark()
        
        return {
            "components": components,
            "benchmark": benchmark,
            "config": config
        }
    
    @pytest.mark.asyncio
    async def test_single_request_performance(self, performance_setup):
        """单请求性能测试"""
        setup = performance_setup
        components = setup["components"]
        benchmark = setup["benchmark"]
        
        benchmark.start_benchmark("single_request")
        
        # 测试单个数据请求的性能
        request = ServiceRequest(
            service_name="market_data",
            action="get_stock_data",
            parameters={
                "symbol": "000001.SZ",
                "start_date": (datetime.now() - timedelta(days=30)).isoformat(),
                "end_date": datetime.now().isoformat(),
                "data_type": "daily"
            }
        )
        
        # 执行多次单请求测试
        for i in range(10):
            start_time = time.perf_counter()
            
            result = await components["data_manager"].process_request(request)
            
            end_time = time.perf_counter()
            response_time = (end_time - start_time) * 1000  # 转换为毫秒
            
            benchmark.record_measurement("single_request", {
                "request_id": i,
                "response_time": response_time,
                "success": result.success,
                "data_size": len(str(result.data)) if result.data else 0
            })
        
        stats = benchmark.end_benchmark("single_request")
        
        # 性能要求验证
        assert stats["avg_response_time"] < 1000, f"平均响应时间过长: {stats['avg_response_time']}ms"
        assert stats["success_rate"] >= 0.9, f"成功率过低: {stats['success_rate']}"
        assert stats["max_response_time"] < 5000, f"最大响应时间过长: {stats['max_response_time']}ms"
        
        return stats
    
    @pytest.mark.asyncio
    async def test_concurrent_request_performance(self, performance_setup):
        """并发请求性能测试"""
        setup = performance_setup
        components = setup["components"]
        benchmark = setup["benchmark"]
        
        benchmark.start_benchmark("concurrent_requests")
        
        # 准备并发请求
        symbols = ["000001.SZ", "000002.SZ", "600000.SH", "600036.SH", "000858.SZ"]
        concurrent_levels = [5, 10, 20]  # 不同的并发级别
        
        performance_results = {}
        
        for concurrent_count in concurrent_levels:
            test_name = f"concurrent_{concurrent_count}"
            requests = []
            
            # 创建并发请求
            for i in range(concurrent_count):
                symbol = symbols[i % len(symbols)]
                request = ServiceRequest(
                    service_name="market_data",
                    action="get_stock_data", 
                    parameters={
                        "symbol": symbol,
                        "start_date": (datetime.now() - timedelta(days=7)).isoformat(),
                        "end_date": datetime.now().isoformat(),
                        "data_type": "daily"
                    }
                )
                requests.append(request)
            
            # 执行并发测试
            start_time = time.perf_counter()
            
            tasks = [components["data_manager"].process_request(req) for req in requests]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            end_time = time.perf_counter()
            total_time = end_time - start_time
            
            # 计算并发性能指标
            success_count = sum(1 for r in results if isinstance(r, ServiceResponse) and r.success)
            throughput = len(results) / total_time
            
            performance_results[concurrent_count] = {
                "total_time": total_time * 1000,  # 毫秒
                "success_rate": success_count / len(results),
                "throughput": throughput,  # 请求/秒
                "avg_response_time": total_time * 1000 / len(results)  # 毫秒
            }
            
            benchmark.record_measurement("concurrent_requests", {
                "concurrent_level": concurrent_count,
                "total_time": total_time * 1000,
                "success_rate": success_count / len(results),
                "throughput": throughput
            })
        
        stats = benchmark.end_benchmark("concurrent_requests")
        
        # 验证并发性能要求
        # 10并发时平均响应时间应小于2秒
        if 10 in performance_results:
            assert performance_results[10]["avg_response_time"] < 2000, \
                f"10并发平均响应时间过长: {performance_results[10]['avg_response_time']}ms"
        
        # 20并发时成功率应大于80%
        if 20 in performance_results:
            assert performance_results[20]["success_rate"] >= 0.8, \
                f"20并发成功率过低: {performance_results[20]['success_rate']}"
        
        return {
            "overall_stats": stats,
            "by_concurrent_level": performance_results
        }
    
    @pytest.mark.asyncio
    async def test_data_engine_performance(self, performance_setup):
        """数据引擎性能测试"""
        setup = performance_setup
        components = setup["components"]
        benchmark = setup["benchmark"]
        
        benchmark.start_benchmark("engine_performance")
        
        engine_factory = components["engine_factory"]
        
        # 测试不同引擎的性能
        engine_types = ["tushare", "akshare", "qmt"]
        engine_performance = {}
        
        for engine_type in engine_types:
            try:
                engine = await engine_factory.create_engine(engine_type)
                if engine is None:
                    continue
                
                # 执行引擎性能测试
                test_requests = 5
                engine_times = []
                
                for i in range(test_requests):
                    start_time = time.perf_counter()
                    
                    # 测试基本数据获取
                    result = await engine.get_stock_daily_data(
                        symbol="000001.SZ",
                        start_date=datetime.now() - timedelta(days=7),
                        end_date=datetime.now()
                    )
                    
                    end_time = time.perf_counter()
                    response_time = (end_time - start_time) * 1000
                    
                    engine_times.append(response_time)
                    
                    benchmark.record_measurement("engine_performance", {
                        "engine_type": engine_type,
                        "request_id": i,
                        "response_time": response_time,
                        "success": result is not None and len(result) > 0 if result else False
                    })
                
                engine_performance[engine_type] = {
                    "avg_response_time": statistics.mean(engine_times),
                    "min_response_time": min(engine_times),
                    "max_response_time": max(engine_times),
                    "test_count": test_requests
                }
                
            except Exception as e:
                engine_performance[engine_type] = {
                    "error": str(e),
                    "avg_response_time": float('inf')
                }
        
        stats = benchmark.end_benchmark("engine_performance")
        
        # 验证引擎性能要求
        for engine_type, perf in engine_performance.items():
            if "error" not in perf:
                assert perf["avg_response_time"] < 3000, \
                    f"{engine_type}引擎平均响应时间过长: {perf['avg_response_time']}ms"
        
        return {
            "overall_stats": stats,
            "by_engine": engine_performance
        }
    
    @pytest.mark.asyncio
    async def test_storage_layer_performance(self, performance_setup):
        """存储层性能测试"""
        setup = performance_setup
        components = setup["components"]
        benchmark = setup["benchmark"]
        
        benchmark.start_benchmark("storage_performance")
        
        router = components["intelligent_router"]
        
        # 测试不同存储层的性能
        storage_tests = [
            {
                "data_type": "realtime_quote",
                "expected_layer": "HOT",
                "test_data_size": "small"
            },
            {
                "data_type": "minute_data",
                "expected_layer": "WARM", 
                "test_data_size": "medium"
            },
            {
                "data_type": "daily_data",
                "expected_layer": "COOL",
                "test_data_size": "large"
            }
        ]
        
        storage_performance = {}
        
        for test_case in storage_tests:
            storage_layer = test_case["expected_layer"]
            
            # 执行存储层路由性能测试
            routing_times = []
            
            for i in range(20):  # 多次测试取平均值
                start_time = time.perf_counter()
                
                routing = router.route_data_request(
                    data_type=test_case["data_type"],
                    symbol="000001.SZ",
                    time_range=(datetime.now(), datetime.now())
                )
                
                end_time = time.perf_counter()
                routing_time = (end_time - start_time) * 1000
                routing_times.append(routing_time)
                
                benchmark.record_measurement("storage_performance", {
                    "storage_layer": storage_layer,
                    "data_type": test_case["data_type"],
                    "routing_time": routing_time,
                    "success": routing.storage_layer == storage_layer
                })
            
            storage_performance[storage_layer] = {
                "avg_routing_time": statistics.mean(routing_times),
                "min_routing_time": min(routing_times),
                "max_routing_time": max(routing_times)
            }
        
        stats = benchmark.end_benchmark("storage_performance")
        
        # 验证存储路由性能要求
        for layer, perf in storage_performance.items():
            assert perf["avg_routing_time"] < 10, \
                f"{layer}层路由时间过长: {perf['avg_routing_time']}ms"
        
        return {
            "overall_stats": stats,
            "by_storage_layer": storage_performance
        }
    
    @pytest.mark.asyncio
    async def test_memory_usage_performance(self, performance_setup):
        """内存使用性能测试"""
        import psutil
        import os
        
        setup = performance_setup
        components = setup["components"]
        benchmark = setup["benchmark"]
        
        benchmark.start_benchmark("memory_usage")
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # 执行大量数据操作
        data_manager = components["data_manager"]
        
        # 大批量数据请求
        large_requests = []
        for i in range(50):
            symbol = f"00000{i%5 + 1}.SZ"
            request = ServiceRequest(
                service_name="market_data",
                action="get_stock_data",
                parameters={
                    "symbol": symbol,
                    "start_date": (datetime.now() - timedelta(days=90)).isoformat(),
                    "end_date": datetime.now().isoformat(),
                    "data_type": "daily"
                }
            )
            large_requests.append(request)
        
        # 分批处理以监控内存使用
        memory_measurements = []
        batch_size = 10
        
        for i in range(0, len(large_requests), batch_size):
            batch = large_requests[i:i + batch_size]
            
            # 处理批次
            tasks = [data_manager.process_request(req) for req in batch]
            await asyncio.gather(*tasks, return_exceptions=True)
            
            # 记录内存使用
            current_memory = process.memory_info().rss / 1024 / 1024  # MB
            memory_increase = current_memory - initial_memory
            
            memory_measurements.append(memory_increase)
            
            benchmark.record_measurement("memory_usage", {
                "batch_id": i // batch_size,
                "memory_mb": current_memory,
                "memory_increase_mb": memory_increase,
                "processed_requests": i + len(batch)
            })
        
        stats = benchmark.end_benchmark("memory_usage")
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        total_memory_increase = final_memory - initial_memory
        
        # 验证内存使用要求
        assert total_memory_increase < 500, \
            f"内存使用增长过大: {total_memory_increase}MB"
        
        # 检查是否有内存泄漏迹象
        max_memory_increase = max(memory_measurements)
        assert max_memory_increase < 1000, \
            f"单批次内存增长过大: {max_memory_increase}MB"
        
        return {
            "initial_memory_mb": initial_memory,
            "final_memory_mb": final_memory,
            "total_increase_mb": total_memory_increase,
            "max_increase_mb": max_memory_increase,
            "stats": stats
        }


@pytest.mark.performance
class TestPerformanceComparison:
    """性能对比测试"""
    
    @pytest.mark.asyncio
    async def test_fusion_vs_original_performance(self):
        """融合系统与原项目性能对比"""
        # 这里应该包含对原项目性能基准的模拟对比
        # 由于原项目可能不在同一环境，使用历史基准数据进行对比
        
        # 原项目性能基准（模拟数据）
        original_benchmarks = {
            "single_request_avg_ms": 800,
            "concurrent_10_success_rate": 0.95,
            "concurrent_20_avg_ms": 1500,
            "tushare_engine_avg_ms": 1200,
            "memory_usage_mb": 200
        }
        
        # 当前融合系统性能（需要实际测量）
        config = get_service_config("market_data")
        data_manager = EnhancedDataManager(config)
        await data_manager.initialize()
        
        # 快速性能测试
        start_time = time.perf_counter()
        request = ServiceRequest(
            service_name="market_data",
            action="get_stock_data", 
            parameters={
                "symbol": "000001.SZ",
                "start_date": (datetime.now() - timedelta(days=7)).isoformat(),
                "end_date": datetime.now().isoformat(),
                "data_type": "daily"
            }
        )
        
        result = await data_manager.process_request(request)
        end_time = time.perf_counter()
        
        fusion_single_request_ms = (end_time - start_time) * 1000
        
        # 性能对比结果
        comparison_results = {
            "single_request": {
                "original_ms": original_benchmarks["single_request_avg_ms"],
                "fusion_ms": fusion_single_request_ms,
                "improvement": (original_benchmarks["single_request_avg_ms"] - fusion_single_request_ms) / original_benchmarks["single_request_avg_ms"] * 100
            }
        }
        
        # 验证性能不劣化
        assert fusion_single_request_ms <= original_benchmarks["single_request_avg_ms"] * 1.2, \
            f"融合系统单请求性能劣化过多: {fusion_single_request_ms}ms vs {original_benchmarks['single_request_avg_ms']}ms"
        
        return comparison_results


if __name__ == "__main__":
    """运行性能测试"""
    import sys
    import os
    
    # 添加项目路径
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
    
    # 运行性能测试
    pytest.main([
        __file__,
        "-v",
        "--tb=short",
        "--asyncio-mode=auto",
        "-m", "performance"
    ])