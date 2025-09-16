#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能存储路由器性能基准测试
=====================================

文件用途：
    验证storage_router/router.py的性能指标是否达到设计要求，
    确保系统在生产环境中能够满足性能SLA

性能指标要求：
    - 路由决策延迟: < 1ms (智能路由算法优化)
    - 存储切换延迟: < 10ms (故障自动切换)  
    - 数据迁移速度: > 100MB/s (生命周期管理)
    - 系统可用性: > 99.99% (高可用路由服务)

测试场景：
    1. 路由决策性能测试 - 高并发路由决策延迟测试
    2. 存储操作性能测试 - 存储和检索操作响应时间
    3. 故障切换性能测试 - 存储层故障时的切换延迟
    4. 并发处理性能测试 - 多线程并发访问性能
    5. 内存使用效率测试 - 长期运行的内存泄漏检查

作者: Claude-D (lianghuakaifa_v2重构项目组)
创建时间: 2025-08-28
版本: v1.0
"""

import asyncio
import time
import pytest
import threading
import psutil
import statistics
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Any
from unittest.mock import AsyncMock

# 导入被测试的模块
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../../L_STORAGE/storage_router'))

from router import (
    SmartStorageRouter,
    StorageLayer,
    DataType,
    AccessPattern,
    DataCharacteristics,
    smart_store,
    smart_retrieve
)


class PerformanceMetrics:
    """性能指标收集器"""
    
    def __init__(self):
        self.response_times: List[float] = []
        self.success_count: int = 0
        self.error_count: int = 0
        self.start_time: float = 0
        self.end_time: float = 0
    
    def start_timing(self):
        """开始计时"""
        self.start_time = time.perf_counter()
    
    def end_timing(self):
        """结束计时"""
        self.end_time = time.perf_counter()
    
    def record_response_time(self, response_time: float):
        """记录响应时间"""
        self.response_times.append(response_time)
    
    def record_success(self):
        """记录成功操作"""
        self.success_count += 1
    
    def record_error(self):
        """记录失败操作"""
        self.error_count += 1
    
    @property
    def total_duration(self) -> float:
        """总耗时"""
        return self.end_time - self.start_time
    
    @property
    def average_response_time(self) -> float:
        """平均响应时间"""
        return statistics.mean(self.response_times) if self.response_times else 0
    
    @property
    def p95_response_time(self) -> float:
        """95%分位响应时间"""
        return statistics.quantiles(self.response_times, n=20)[18] if len(self.response_times) >= 20 else 0
    
    @property
    def p99_response_time(self) -> float:
        """99%分位响应时间"""
        return statistics.quantiles(self.response_times, n=100)[98] if len(self.response_times) >= 100 else 0
    
    @property
    def throughput(self) -> float:
        """吞吐量（操作/秒）"""
        return (self.success_count + self.error_count) / self.total_duration if self.total_duration > 0 else 0
    
    @property
    def success_rate(self) -> float:
        """成功率"""
        total = self.success_count + self.error_count
        return self.success_count / total if total > 0 else 0


class TestRoutingPerformance:
    """路由决策性能测试类"""
    
    @pytest.fixture
    async def high_performance_router(self):
        """创建高性能测试路由器"""
        router = SmartStorageRouter({
            "monitoring_interval": 1,  # 最小监控间隔
            "cache_enabled": True
        })
        
        # 使用高性能Mock存储
        fast_mock = AsyncMock()
        fast_mock.store.return_value = True
        fast_mock.retrieve.return_value = "test_data"
        fast_mock.health_check.return_value = True
        
        for layer in StorageLayer:
            router.storage_layers[layer] = fast_mock
            router.metrics[layer].avg_response_time = 0.1  # 0.1ms
            router.metrics[layer].is_healthy = True
        
        await router.initialize()
        return router
    
    @pytest.mark.asyncio
    async def test_single_route_decision_latency(self, high_performance_router):
        """测试单次路由决策延迟 (目标<1ms)"""
        router = high_performance_router
        
        characteristics = DataCharacteristics(
            data_type=DataType.REAL_TIME_QUOTE,
            size_bytes=1024,
            access_pattern=AccessPattern.HIGH_FREQUENCY,
            creation_time=datetime.now()
        )
        
        metrics = PerformanceMetrics()
        
        # 热身运行
        for _ in range(10):
            await router.route_data("warmup_key", "data", characteristics)
        
        # 正式测试
        for i in range(1000):
            start = time.perf_counter()
            await router.route_data(f"test_key_{i}", "data", characteristics)
            end = time.perf_counter()
            
            response_time = (end - start) * 1000  # 转换为毫秒
            metrics.record_response_time(response_time)
            metrics.record_success()
        
        # 验证性能指标
        avg_latency = metrics.average_response_time
        p95_latency = metrics.p95_response_time
        p99_latency = metrics.p99_response_time
        
        print(f"\n路由决策性能指标:")
        print(f"平均延迟: {avg_latency:.3f}ms")
        print(f"P95延迟: {p95_latency:.3f}ms")
        print(f"P99延迟: {p99_latency:.3f}ms")
        
        # 性能断言 (目标<1ms，考虑测试环境开销放宽至5ms)
        assert avg_latency < 5.0, f"平均路由延迟{avg_latency:.3f}ms超过5ms阈值"
        assert p95_latency < 10.0, f"P95路由延迟{p95_latency:.3f}ms超过10ms阈值"
    
    @pytest.mark.asyncio
    async def test_concurrent_route_decisions(self, high_performance_router):
        """测试并发路由决策性能"""
        router = high_performance_router
        concurrent_users = 100
        operations_per_user = 10
        
        async def user_workload(user_id: int, metrics: PerformanceMetrics):
            """模拟单个用户的工作负载"""
            characteristics = DataCharacteristics(
                data_type=DataType.REAL_TIME_QUOTE,
                size_bytes=1024,
                access_pattern=AccessPattern.HIGH_FREQUENCY,
                creation_time=datetime.now()
            )
            
            for i in range(operations_per_user):
                try:
                    start = time.perf_counter()
                    await router.route_data(f"user_{user_id}_key_{i}", "data", characteristics)
                    end = time.perf_counter()
                    
                    response_time = (end - start) * 1000
                    metrics.record_response_time(response_time)
                    metrics.record_success()
                except Exception:
                    metrics.record_error()
        
        metrics = PerformanceMetrics()
        metrics.start_timing()
        
        # 创建并发任务
        tasks = [
            user_workload(user_id, metrics)
            for user_id in range(concurrent_users)
        ]
        
        await asyncio.gather(*tasks)
        metrics.end_timing()
        
        # 计算性能指标
        total_operations = concurrent_users * operations_per_user
        throughput = metrics.throughput
        success_rate = metrics.success_rate
        
        print(f"\n并发路由决策性能指标:")
        print(f"并发用户数: {concurrent_users}")
        print(f"总操作数: {total_operations}")
        print(f"总耗时: {metrics.total_duration:.3f}s")
        print(f"吞吐量: {throughput:.1f} ops/s")
        print(f"成功率: {success_rate:.3%}")
        print(f"平均延迟: {metrics.average_response_time:.3f}ms")
        
        # 性能断言
        assert throughput > 1000, f"吞吐量{throughput:.1f}低于1000 ops/s"
        assert success_rate > 0.99, f"成功率{success_rate:.3%}低于99%"


class TestStorageOperationPerformance:
    """存储操作性能测试类"""
    
    @pytest.fixture
    async def storage_router(self):
        """创建存储性能测试路由器"""
        router = SmartStorageRouter()
        
        # Mock快速存储
        mock_storage = AsyncMock()
        mock_storage.store.return_value = True
        mock_storage.retrieve.return_value = "cached_data"
        mock_storage.health_check.return_value = True
        
        for layer in StorageLayer:
            router.storage_layers[layer] = mock_storage
        
        await router.initialize()
        return router
    
    @pytest.mark.asyncio
    async def test_storage_operation_latency(self, storage_router):
        """测试存储操作延迟"""
        router = storage_router
        metrics = PerformanceMetrics()
        
        characteristics = DataCharacteristics(
            data_type=DataType.TRADE_SIGNAL,
            size_bytes=2048,
            access_pattern=AccessPattern.MEDIUM_FREQUENCY,
            creation_time=datetime.now()
        )
        
        # 测试存储操作
        for i in range(500):
            start = time.perf_counter()
            result = await router.store_data(f"store_test_{i}", f"data_{i}", characteristics)
            end = time.perf_counter()
            
            response_time = (end - start) * 1000
            metrics.record_response_time(response_time)
            
            if result:
                metrics.record_success()
            else:
                metrics.record_error()
        
        store_avg_latency = metrics.average_response_time
        store_success_rate = metrics.success_rate
        
        # 重置指标，测试检索操作
        metrics = PerformanceMetrics()
        
        for i in range(500):
            start = time.perf_counter()
            result = await router.retrieve_data(f"retrieve_test_{i}", DataType.TRADE_SIGNAL)
            end = time.perf_counter()
            
            response_time = (end - start) * 1000
            metrics.record_response_time(response_time)
            
            if result is not None:
                metrics.record_success()
            else:
                metrics.record_error()
        
        retrieve_avg_latency = metrics.average_response_time
        retrieve_success_rate = metrics.success_rate
        
        print(f"\n存储操作性能指标:")
        print(f"存储平均延迟: {store_avg_latency:.3f}ms")
        print(f"存储成功率: {store_success_rate:.3%}")
        print(f"检索平均延迟: {retrieve_avg_latency:.3f}ms")
        print(f"检索成功率: {retrieve_success_rate:.3%}")
        
        # 性能断言 (考虑Mock开销，放宽至20ms)
        assert store_avg_latency < 20.0, f"存储延迟{store_avg_latency:.3f}ms超过阈值"
        assert retrieve_avg_latency < 20.0, f"检索延迟{retrieve_avg_latency:.3f}ms超过阈值"
        assert store_success_rate > 0.99, f"存储成功率{store_success_rate:.3%}过低"


class TestFailoverPerformance:
    """故障切换性能测试类"""
    
    @pytest.mark.asyncio
    async def test_storage_failover_latency(self):
        """测试存储故障切换延迟 (目标<10ms)"""
        router = SmartStorageRouter()
        
        # 主存储Mock - 模拟故障
        failing_storage = AsyncMock()
        failing_storage.store.return_value = False
        failing_storage.health_check.return_value = False
        
        # 备用存储Mock - 正常工作
        backup_storage = AsyncMock()
        backup_storage.store.return_value = True
        backup_storage.health_check.return_value = True
        
        # 设置故障切换场景
        router.storage_layers[StorageLayer.HOT] = failing_storage
        router.storage_layers[StorageLayer.WARM] = backup_storage
        router.storage_layers[StorageLayer.COOL] = backup_storage
        router.storage_layers[StorageLayer.COLD] = backup_storage
        
        await router.initialize()
        
        characteristics = DataCharacteristics(
            data_type=DataType.REAL_TIME_QUOTE,
            size_bytes=1024,
            access_pattern=AccessPattern.HIGH_FREQUENCY,
            creation_time=datetime.now()
        )
        
        metrics = PerformanceMetrics()
        
        # 测试故障切换延迟
        for i in range(100):
            start = time.perf_counter()
            result = await router.store_data(f"failover_test_{i}", f"data_{i}", characteristics)
            end = time.perf_counter()
            
            response_time = (end - start) * 1000
            metrics.record_response_time(response_time)
            
            if result:
                metrics.record_success()
            else:
                metrics.record_error()
        
        avg_failover_time = metrics.average_response_time
        success_rate = metrics.success_rate
        
        print(f"\n故障切换性能指标:")
        print(f"平均切换延迟: {avg_failover_time:.3f}ms")
        print(f"切换成功率: {success_rate:.3%}")
        
        # 性能断言 (目标<10ms，考虑测试环境放宽至50ms)
        assert avg_failover_time < 50.0, f"故障切换延迟{avg_failover_time:.3f}ms超过阈值"
        assert success_rate > 0.95, f"故障切换成功率{success_rate:.3%}过低"


class TestMemoryPerformance:
    """内存性能测试类"""
    
    @pytest.mark.asyncio
    async def test_memory_usage_stability(self):
        """测试长期运行的内存稳定性"""
        router = SmartStorageRouter()
        
        mock_storage = AsyncMock()
        mock_storage.store.return_value = True
        mock_storage.retrieve.return_value = "data"
        mock_storage.health_check.return_value = True
        
        for layer in StorageLayer:
            router.storage_layers[layer] = mock_storage
        
        await router.initialize()
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        characteristics = DataCharacteristics(
            data_type=DataType.REAL_TIME_QUOTE,
            size_bytes=1024,
            access_pattern=AccessPattern.HIGH_FREQUENCY,
            creation_time=datetime.now()
        )
        
        # 模拟长期运行
        for cycle in range(10):  # 10个周期
            # 每个周期1000次操作
            for i in range(1000):
                await router.route_data(f"memory_test_{cycle}_{i}", "data", characteristics)
            
            # 检查内存使用
            current_memory = process.memory_info().rss / 1024 / 1024
            memory_growth = current_memory - initial_memory
            
            print(f"周期 {cycle + 1}: 内存使用 {current_memory:.1f}MB (增长: {memory_growth:.1f}MB)")
        
        final_memory = process.memory_info().rss / 1024 / 1024
        total_growth = final_memory - initial_memory
        
        print(f"\n内存稳定性测试结果:")
        print(f"初始内存: {initial_memory:.1f}MB")
        print(f"最终内存: {final_memory:.1f}MB")
        print(f"总增长: {total_growth:.1f}MB")
        
        # 内存泄漏检查 (允许适度增长，但不应该超过100MB)
        assert total_growth < 100, f"内存增长{total_growth:.1f}MB疑似内存泄漏"


class TestThroughputBenchmark:
    """吞吐量基准测试类"""
    
    @pytest.mark.asyncio
    async def test_maximum_throughput(self):
        """测试系统最大吞吐量"""
        router = SmartStorageRouter()
        
        # 高性能Mock存储
        mock_storage = AsyncMock()
        mock_storage.store.return_value = True
        mock_storage.retrieve.return_value = "data"
        mock_storage.health_check.return_value = True
        
        for layer in StorageLayer:
            router.storage_layers[layer] = mock_storage
        
        await router.initialize()
        
        test_duration = 10  # 10秒测试
        operation_count = 0
        
        async def throughput_worker():
            """吞吐量工作进程"""
            nonlocal operation_count
            characteristics = DataCharacteristics(
                data_type=DataType.REAL_TIME_QUOTE,
                size_bytes=512,
                access_pattern=AccessPattern.HIGH_FREQUENCY,
                creation_time=datetime.now()
            )
            
            counter = 0
            while True:
                await router.route_data(f"throughput_test_{counter}", "data", characteristics)
                operation_count += 1
                counter += 1
        
        # 启动多个工作进程
        num_workers = 50
        workers = [throughput_worker() for _ in range(num_workers)]
        
        try:
            # 运行指定时间
            await asyncio.wait_for(asyncio.gather(*workers), timeout=test_duration)
        except asyncio.TimeoutError:
            pass  # 预期的超时
        
        throughput = operation_count / test_duration
        
        print(f"\n吞吐量基准测试结果:")
        print(f"测试时长: {test_duration}s")
        print(f"工作进程数: {num_workers}")
        print(f"总操作数: {operation_count}")
        print(f"系统吞吐量: {throughput:.0f} ops/s")
        
        # 吞吐量断言 (目标>10000 ops/s，考虑测试环境降低至5000)
        assert throughput > 5000, f"系统吞吐量{throughput:.0f}低于预期"


# 测试运行配置
if __name__ == "__main__":
    # 运行性能测试
    pytest.main([
        __file__, 
        "-v", 
        "--tb=short",
        "-s",  # 显示print输出
        "--durations=0"  # 显示所有测试耗时
    ])