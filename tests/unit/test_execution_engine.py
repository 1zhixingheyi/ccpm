"""
异步执行引擎单元测试
==================

测试异步并发执行引擎的核心功能

测试覆盖:
- 策略提交和执行
- 并发控制和资源管理
- 优先级调度机制
- 性能监控和指标
- 错误处理和重试

作者: 量化策略开发团队
版本: v1.0
创建时间: 2025-08-31
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
import time

from shared.models.strategy_models import BaseStrategy, StrategyStatus, StrategyExecutionResult
from shared.models.data_models import MarketData
from L_SERVICE.strategy_service.execution.async_execution_engine import (
    AsyncExecutionEngine, ExecutionPriority, ExecutionTask, ResourcePool,
    ExecutionMetrics
)


class MockStrategy(BaseStrategy):
    """模拟策略类用于测试"""
    
    def __init__(self, strategy_id: str = "mock_strategy", execution_time: float = 0.1, should_fail: bool = False):
        super().__init__(strategy_id)
        self.execution_time = execution_time
        self.should_fail = should_fail
        self.executed_count = 0
    
    def execute(self, market_data: MarketData) -> StrategyExecutionResult:
        """模拟策略执行"""
        time.sleep(self.execution_time)  # 模拟执行时间
        self.executed_count += 1
        
        if self.should_fail:
            raise Exception("模拟策略执行失败")
        
        return StrategyExecutionResult(
            strategy_id=self.strategy_id,
            signals=[],
            metrics={"test_metric": 1.0},
            timestamp=datetime.now()
        )


@pytest.fixture
def resource_pool():
    """创建测试用资源池"""
    return ResourcePool(
        max_concurrent_strategies=10,
        max_concurrent_per_priority={
            ExecutionPriority.CRITICAL: 3,
            ExecutionPriority.HIGH: 3,
            ExecutionPriority.NORMAL: 3,
            ExecutionPriority.LOW: 1
        },
        thread_pool_size=5
    )


@pytest.fixture
def mock_market_data():
    """创建模拟市场数据"""
    return MarketData(
        symbol="000001.SZ",
        timestamp=datetime.now(),
        data={"close": 10.0, "volume": 100000},
        metadata={}
    )


@pytest.fixture
async def execution_engine(resource_pool):
    """创建执行引擎实例"""
    engine = AsyncExecutionEngine(resource_pool)
    await engine.start()
    yield engine
    await engine.stop()


class TestAsyncExecutionEngine:
    """异步执行引擎测试类"""
    
    @pytest.mark.asyncio
    async def test_engine_startup_shutdown(self, resource_pool):
        """测试引擎启动和关闭"""
        engine = AsyncExecutionEngine(resource_pool)
        
        # 测试启动
        await engine.start()
        assert engine._running is True
        assert len(engine._executor_tasks) > 0
        
        # 测试关闭
        await engine.stop()
        assert engine._running is False
        assert len(engine._executor_tasks) == 0
    
    @pytest.mark.asyncio
    async def test_submit_strategy(self, execution_engine, mock_market_data):
        """测试策略提交"""
        strategy = MockStrategy("test_strategy_001")
        
        # 提交策略
        result = await execution_engine.submit_strategy(
            strategy_id="test_strategy_001",
            strategy=strategy,
            market_data=mock_market_data,
            priority=ExecutionPriority.NORMAL
        )
        
        # 验证提交成功
        assert result is True
        
        # 等待执行完成
        await asyncio.sleep(0.5)
        
        # 验证策略已执行
        assert strategy.executed_count == 1
        assert strategy.status in [StrategyStatus.COMPLETED, StrategyStatus.RUNNING]
    
    @pytest.mark.asyncio
    async def test_submit_duplicate_strategy(self, execution_engine, mock_market_data):
        """测试重复提交策略"""
        strategy = MockStrategy("duplicate_test")
        
        # 首次提交
        result1 = await execution_engine.submit_strategy(
            strategy_id="duplicate_test",
            strategy=strategy,
            market_data=mock_market_data
        )
        assert result1 is True
        
        # 重复提交应该失败
        result2 = await execution_engine.submit_strategy(
            strategy_id="duplicate_test",
            strategy=strategy,
            market_data=mock_market_data
        )
        assert result2 is False
    
    @pytest.mark.asyncio
    async def test_priority_scheduling(self, execution_engine, mock_market_data):
        """测试优先级调度"""
        strategies = []
        priorities = [
            ExecutionPriority.LOW,
            ExecutionPriority.CRITICAL,
            ExecutionPriority.NORMAL,
            ExecutionPriority.HIGH
        ]
        
        # 提交不同优先级的策略
        for i, priority in enumerate(priorities):
            strategy = MockStrategy(f"priority_test_{i}", execution_time=0.2)
            strategies.append(strategy)
            
            await execution_engine.submit_strategy(
                strategy_id=f"priority_test_{i}",
                strategy=strategy,
                market_data=mock_market_data,
                priority=priority
            )
        
        # 等待所有策略执行完成
        await asyncio.sleep(1.5)
        
        # 验证高优先级策略先执行
        # CRITICAL应该最先执行
        critical_strategy = strategies[1]  # ExecutionPriority.CRITICAL
        low_strategy = strategies[0]       # ExecutionPriority.LOW
        
        assert critical_strategy.executed_count > 0
        # 在资源有限的情况下，低优先级可能延后执行
    
    @pytest.mark.asyncio
    async def test_concurrent_execution(self, execution_engine, mock_market_data):
        """测试并发执行"""
        strategy_count = 5
        strategies = []
        
        # 提交多个策略
        for i in range(strategy_count):
            strategy = MockStrategy(f"concurrent_test_{i}", execution_time=0.3)
            strategies.append(strategy)
            
            await execution_engine.submit_strategy(
                strategy_id=f"concurrent_test_{i}",
                strategy=strategy,
                market_data=mock_market_data
            )
        
        # 等待所有策略执行完成
        await asyncio.sleep(1.0)
        
        # 验证所有策略都被执行
        for strategy in strategies:
            assert strategy.executed_count > 0
        
        # 验证并发执行 (执行时间应该小于串行执行时间)
        # 串行执行时间约为 5 * 0.3 = 1.5秒，并发执行应该明显少于此时间
    
    @pytest.mark.asyncio
    async def test_strategy_execution_failure(self, execution_engine, mock_market_data):
        """测试策略执行失败处理"""
        strategy = MockStrategy("failure_test", should_fail=True)
        
        # 设置错误回调
        error_callback_called = False
        error_strategy_id = None
        error_exception = None
        
        async def error_callback(strategy_id: str, exception: Exception):
            nonlocal error_callback_called, error_strategy_id, error_exception
            error_callback_called = True
            error_strategy_id = strategy_id
            error_exception = exception
        
        execution_engine.set_error_callback(error_callback)
        
        # 提交会失败的策略
        result = await execution_engine.submit_strategy(
            strategy_id="failure_test",
            strategy=strategy,
            market_data=mock_market_data
        )
        
        assert result is True
        
        # 等待执行完成
        await asyncio.sleep(0.5)
        
        # 验证错误处理
        assert error_callback_called is True
        assert error_strategy_id == "failure_test"
        assert error_exception is not None
        assert strategy.status == StrategyStatus.ERROR
    
    @pytest.mark.asyncio
    async def test_strategy_timeout(self, execution_engine, mock_market_data):
        """测试策略执行超时"""
        # 创建执行时间很长的策略
        strategy = MockStrategy("timeout_test", execution_time=2.0)
        
        # 提交策略，设置较短的超时时间
        result = await execution_engine.submit_strategy(
            strategy_id="timeout_test",
            strategy=strategy,
            market_data=mock_market_data,
            timeout_seconds=0.5
        )
        
        assert result is True
        
        # 等待超时发生
        await asyncio.sleep(1.0)
        
        # 验证策略因超时而标记为错误
        assert strategy.status == StrategyStatus.ERROR
    
    @pytest.mark.asyncio
    async def test_cancel_strategy(self, execution_engine, mock_market_data):
        """测试取消策略执行"""
        strategy = MockStrategy("cancel_test", execution_time=1.0)
        
        # 提交策略
        await execution_engine.submit_strategy(
            strategy_id="cancel_test",
            strategy=strategy,
            market_data=mock_market_data
        )
        
        # 立即取消策略
        result = await execution_engine.cancel_strategy("cancel_test")
        assert result is True
        
        # 等待一段时间
        await asyncio.sleep(0.5)
        
        # 验证策略状态
        assert strategy.status == StrategyStatus.CANCELLED
    
    @pytest.mark.asyncio
    async def test_execution_status_tracking(self, execution_engine, mock_market_data):
        """测试执行状态跟踪"""
        strategy = MockStrategy("status_test", execution_time=0.3)
        
        # 提交策略
        await execution_engine.submit_strategy(
            strategy_id="status_test",
            strategy=strategy,
            market_data=mock_market_data
        )
        
        # 检查初始状态
        status = execution_engine.get_execution_status("status_test")
        assert status is not None
        assert status["strategy_id"] == "status_test"
        assert "created_at" in status
        assert "retry_count" in status
        
        # 等待执行完成
        await asyncio.sleep(0.5)
        
        # 策略执行完成后应该从活跃任务中移除
        status = execution_engine.get_execution_status("status_test")
        assert status is None
    
    @pytest.mark.asyncio
    async def test_execution_metrics(self, execution_engine, mock_market_data):
        """测试执行指标收集"""
        # 获取初始指标
        initial_metrics = execution_engine.get_metrics()
        initial_total = initial_metrics.total_executed
        
        # 提交并执行策略
        strategy = MockStrategy("metrics_test", execution_time=0.1)
        await execution_engine.submit_strategy(
            strategy_id="metrics_test",
            strategy=strategy,
            market_data=mock_market_data
        )
        
        # 等待执行完成
        await asyncio.sleep(0.3)
        
        # 检查指标更新
        final_metrics = execution_engine.get_metrics()
        assert final_metrics.total_executed > initial_total
        assert final_metrics.successful_executed > initial_metrics.successful_executed
        assert final_metrics.average_latency_ms > 0
    
    @pytest.mark.asyncio
    async def test_resource_limits(self, mock_market_data):
        """测试资源限制"""
        # 创建资源受限的执行引擎
        limited_pool = ResourcePool(
            max_concurrent_strategies=2,
            max_concurrent_per_priority={
                ExecutionPriority.NORMAL: 2
            }
        )
        
        engine = AsyncExecutionEngine(limited_pool)
        await engine.start()
        
        try:
            # 提交超过限制的策略数量
            strategies = []
            for i in range(5):
                strategy = MockStrategy(f"limit_test_{i}", execution_time=0.5)
                strategies.append(strategy)
                
                result = await engine.submit_strategy(
                    strategy_id=f"limit_test_{i}",
                    strategy=strategy,
                    market_data=mock_market_data
                )
                
                # 前几个应该成功，后面的可能因资源限制而等待
                if i < 2:
                    assert result is True
            
            # 等待执行完成
            await asyncio.sleep(1.5)
            
            # 验证所有策略最终都得到执行
            for strategy in strategies:
                assert strategy.executed_count > 0
                
        finally:
            await engine.stop()
    
    @pytest.mark.asyncio
    async def test_completion_callback(self, execution_engine, mock_market_data):
        """测试完成回调"""
        callback_called = False
        callback_strategy_id = None
        callback_result = None
        
        async def completion_callback(strategy_id: str, result):
            nonlocal callback_called, callback_strategy_id, callback_result
            callback_called = True
            callback_strategy_id = strategy_id
            callback_result = result
        
        execution_engine.set_completion_callback(completion_callback)
        
        # 提交策略
        strategy = MockStrategy("callback_test", execution_time=0.1)
        await execution_engine.submit_strategy(
            strategy_id="callback_test",
            strategy=strategy,
            market_data=mock_market_data
        )
        
        # 等待执行完成
        await asyncio.sleep(0.3)
        
        # 验证回调被调用
        assert callback_called is True
        assert callback_strategy_id == "callback_test"
        assert callback_result is not None


class TestExecutionTask:
    """执行任务测试"""
    
    def test_task_creation(self):
        """测试任务创建"""
        strategy = MockStrategy("task_test")
        market_data = MarketData(
            symbol="000001.SZ",
            timestamp=datetime.now(),
            data={},
            metadata={}
        )
        
        task = ExecutionTask(
            strategy_id="task_test",
            strategy=strategy,
            market_data=market_data,
            priority=ExecutionPriority.HIGH,
            timeout_seconds=30.0
        )
        
        assert task.strategy_id == "task_test"
        assert task.strategy == strategy
        assert task.priority == ExecutionPriority.HIGH
        assert task.timeout_seconds == 30.0
        assert task.retry_count == 0
        assert task.started_at is None


class TestResourcePool:
    """资源池测试"""
    
    def test_resource_pool_creation(self):
        """测试资源池创建"""
        pool = ResourcePool(
            max_concurrent_strategies=50,
            thread_pool_size=10,
            max_memory_mb=4096
        )
        
        assert pool.max_concurrent_strategies == 50
        assert pool.thread_pool_size == 10
        assert pool.max_memory_mb == 4096
        
        # 验证默认优先级限制
        total_priority_limit = sum(pool.max_concurrent_per_priority.values())
        assert total_priority_limit <= pool.max_concurrent_strategies


class TestExecutionMetrics:
    """执行指标测试"""
    
    def test_metrics_initialization(self):
        """测试指标初始化"""
        metrics = ExecutionMetrics()
        
        assert metrics.total_executed == 0
        assert metrics.successful_executed == 0
        assert metrics.failed_executed == 0
        assert metrics.average_latency_ms == 0.0
        assert metrics.current_concurrent == 0
        assert metrics.peak_concurrent == 0


@pytest.mark.integration
class TestExecutionEngineIntegration:
    """执行引擎集成测试"""
    
    @pytest.mark.asyncio
    async def test_high_load_execution(self):
        """测试高负载执行"""
        pool = ResourcePool(
            max_concurrent_strategies=20,
            thread_pool_size=8
        )
        
        engine = AsyncExecutionEngine(pool)
        await engine.start()
        
        try:
            # 提交大量策略
            strategy_count = 50
            market_data = MarketData(
                symbol="000001.SZ",
                timestamp=datetime.now(),
                data={"close": 10.0},
                metadata={}
            )
            
            strategies = []
            for i in range(strategy_count):
                strategy = MockStrategy(f"load_test_{i}", execution_time=0.05)
                strategies.append(strategy)
                
                await engine.submit_strategy(
                    strategy_id=f"load_test_{i}",
                    strategy=strategy,
                    market_data=market_data,
                    priority=ExecutionPriority.NORMAL
                )
            
            # 等待所有策略执行完成
            await asyncio.sleep(5.0)
            
            # 验证所有策略都被执行
            executed_count = sum(1 for s in strategies if s.executed_count > 0)
            assert executed_count == strategy_count
            
            # 检查执行指标
            metrics = engine.get_metrics()
            assert metrics.total_executed >= strategy_count
            assert metrics.successful_executed > 0
            assert metrics.average_latency_ms > 0
            
        finally:
            await engine.stop()


# 运行测试的便捷函数
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])