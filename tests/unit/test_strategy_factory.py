"""
策略工厂单元测试
===============

测试策略工厂模式的核心功能和边界条件

测试覆盖:
- 策略注册和创建
- 配置验证机制
- 性能基准管理
- 错误处理机制

作者: 量化策略开发团队
版本: v1.0
创建时间: 2025-08-31
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from typing import Dict, Any

from shared.models.strategy_models import StrategyType, BaseStrategy, StrategyExecutionResult
from shared.models.data_models import MarketData, DataResponse
from L_SERVICE.strategy_service.factories.strategy_factory import (
    ProductionStrategyFactory, StrategyTemplate, ConfigValidator,
    PerformanceBenchmark, FactoryError
)


class MockStrategy(BaseStrategy):
    """模拟策略类用于测试"""
    
    def __init__(self, test_param: int = 10, **kwargs):
        super().__init__("mock_strategy", **kwargs)
        self.test_param = test_param
        self.executed = False
    
    def execute(self, market_data: MarketData) -> StrategyExecutionResult:
        """模拟策略执行"""
        self.executed = True
        return StrategyExecutionResult(
            strategy_id=self.strategy_id,
            signals=[],
            metrics={},
            timestamp=datetime.now()
        )


@pytest.fixture
def strategy_factory():
    """创建策略工厂实例"""
    return ProductionStrategyFactory()


@pytest.fixture
def mock_market_data():
    """创建模拟市场数据"""
    return MarketData(
        symbol="000001.SZ",
        timestamp=datetime.now(),
        data={"close": 10.0, "volume": 100000},
        metadata={}
    )


class TestProductionStrategyFactory:
    """策略工厂测试类"""
    
    @pytest.mark.asyncio
    async def test_register_strategy_template(self, strategy_factory):
        """测试策略模板注册"""
        # 创建策略模板
        template = StrategyTemplate(
            strategy_type=StrategyType.TECHNICAL_ANALYSIS,
            strategy_class=MockStrategy,
            config_schema={
                "test_param": {"type": "integer", "minimum": 1, "maximum": 100}
            },
            performance_benchmark={
                "min_sharpe_ratio": 1.0,
                "max_drawdown": 0.1
            }
        )
        
        # 注册策略
        result = await strategy_factory.register_strategy_template(template)
        
        # 验证注册成功
        assert result.success is True
        assert StrategyType.TECHNICAL_ANALYSIS in strategy_factory._strategy_registry
        
        registered_template = strategy_factory._strategy_registry[StrategyType.TECHNICAL_ANALYSIS]
        assert registered_template.strategy_class == MockStrategy
    
    @pytest.mark.asyncio
    async def test_register_duplicate_strategy(self, strategy_factory):
        """测试重复注册策略"""
        # 创建策略模板
        template = StrategyTemplate(
            strategy_type=StrategyType.TECHNICAL_ANALYSIS,
            strategy_class=MockStrategy
        )
        
        # 首次注册
        result1 = await strategy_factory.register_strategy_template(template)
        assert result1.success is True
        
        # 重复注册应该失败
        result2 = await strategy_factory.register_strategy_template(template)
        assert result2.success is False
        assert "已注册" in result2.message
    
    @pytest.mark.asyncio
    async def test_create_strategy_success(self, strategy_factory):
        """测试成功创建策略"""
        # 注册策略模板
        template = StrategyTemplate(
            strategy_type=StrategyType.TECHNICAL_ANALYSIS,
            strategy_class=MockStrategy,
            config_schema={
                "test_param": {"type": "integer", "minimum": 1, "maximum": 100}
            }
        )
        await strategy_factory.register_strategy_template(template)
        
        # 创建策略
        config = {"test_param": 20}
        result = await strategy_factory.create_strategy(
            StrategyType.TECHNICAL_ANALYSIS, 
            config, 
            "test_strategy_001"
        )
        
        # 验证创建成功
        assert result.success is True
        assert isinstance(result.data, MockStrategy)
        assert result.data.test_param == 20
        assert result.data.strategy_id == "test_strategy_001"
    
    @pytest.mark.asyncio
    async def test_create_strategy_unregistered_type(self, strategy_factory):
        """测试创建未注册的策略类型"""
        config = {"test_param": 20}
        result = await strategy_factory.create_strategy(
            StrategyType.MACHINE_LEARNING,  # 未注册的类型
            config
        )
        
        # 验证创建失败
        assert result.success is False
        assert "未注册" in result.message
    
    @pytest.mark.asyncio
    async def test_create_strategy_invalid_config(self, strategy_factory):
        """测试配置验证失败"""
        # 注册策略模板
        template = StrategyTemplate(
            strategy_type=StrategyType.TECHNICAL_ANALYSIS,
            strategy_class=MockStrategy,
            config_schema={
                "test_param": {"type": "integer", "minimum": 1, "maximum": 100}
            }
        )
        await strategy_factory.register_strategy_template(template)
        
        # 使用无效配置创建策略
        config = {"test_param": 200}  # 超出最大值
        result = await strategy_factory.create_strategy(
            StrategyType.TECHNICAL_ANALYSIS, 
            config
        )
        
        # 验证创建失败
        assert result.success is False
        assert "配置验证失败" in result.message
    
    @pytest.mark.asyncio
    async def test_validate_strategy_performance(self, strategy_factory, mock_market_data):
        """测试策略性能验证"""
        # 注册策略模板
        template = StrategyTemplate(
            strategy_type=StrategyType.TECHNICAL_ANALYSIS,
            strategy_class=MockStrategy,
            performance_benchmark={
                "min_sharpe_ratio": 1.0,
                "max_drawdown": 0.1
            }
        )
        await strategy_factory.register_strategy_template(template)
        
        # 创建策略
        config = {"test_param": 20}
        result = await strategy_factory.create_strategy(
            StrategyType.TECHNICAL_ANALYSIS, 
            config
        )
        
        strategy = result.data
        
        # 验证策略性能 (模拟高夏普比率)
        performance_metrics = {
            "sharpe_ratio": 1.5,
            "max_drawdown": 0.05
        }
        
        validation_result = await strategy_factory.validate_strategy_performance(
            strategy, performance_metrics
        )
        
        # 验证通过
        assert validation_result.success is True
    
    @pytest.mark.asyncio
    async def test_validate_strategy_performance_failure(self, strategy_factory):
        """测试策略性能验证失败"""
        # 注册策略模板
        template = StrategyTemplate(
            strategy_type=StrategyType.TECHNICAL_ANALYSIS,
            strategy_class=MockStrategy,
            performance_benchmark={
                "min_sharpe_ratio": 1.0,
                "max_drawdown": 0.1
            }
        )
        await strategy_factory.register_strategy_template(template)
        
        # 创建策略
        config = {"test_param": 20}
        result = await strategy_factory.create_strategy(
            StrategyType.TECHNICAL_ANALYSIS, 
            config
        )
        
        strategy = result.data
        
        # 验证策略性能 (模拟低夏普比率)
        performance_metrics = {
            "sharpe_ratio": 0.5,  # 低于基准
            "max_drawdown": 0.15  # 超过基准
        }
        
        validation_result = await strategy_factory.validate_strategy_performance(
            strategy, performance_metrics
        )
        
        # 验证失败
        assert validation_result.success is False
        assert "性能不达标" in validation_result.message
    
    @pytest.mark.asyncio
    async def test_get_strategy_info(self, strategy_factory):
        """测试获取策略信息"""
        # 注册多个策略模板
        templates = [
            StrategyTemplate(
                strategy_type=StrategyType.TECHNICAL_ANALYSIS,
                strategy_class=MockStrategy
            ),
            StrategyTemplate(
                strategy_type=StrategyType.MULTI_FACTOR,
                strategy_class=MockStrategy
            )
        ]
        
        for template in templates:
            await strategy_factory.register_strategy_template(template)
        
        # 获取策略信息
        info = await strategy_factory.get_strategy_info()
        
        # 验证信息完整性
        assert info.success is True
        strategy_data = info.data
        
        assert "registered_strategies" in strategy_data
        assert "factory_stats" in strategy_data
        assert len(strategy_data["registered_strategies"]) == 2
        
        # 验证统计信息
        stats = strategy_data["factory_stats"]
        assert "total_registered" in stats
        assert "total_created" in stats
        assert stats["total_registered"] == 2
    
    @pytest.mark.asyncio
    async def test_factory_monitoring(self, strategy_factory):
        """测试工厂监控功能"""
        # 注册策略模板
        template = StrategyTemplate(
            strategy_type=StrategyType.TECHNICAL_ANALYSIS,
            strategy_class=MockStrategy
        )
        await strategy_factory.register_strategy_template(template)
        
        # 创建多个策略实例
        for i in range(5):
            config = {"test_param": 10 + i}
            await strategy_factory.create_strategy(
                StrategyType.TECHNICAL_ANALYSIS, 
                config,
                f"test_strategy_{i}"
            )
        
        # 获取监控统计
        stats = strategy_factory.get_factory_stats()
        
        # 验证统计数据
        assert stats["total_registered"] == 1
        assert stats["total_created"] == 5
        assert stats["success_rate"] == 1.0
        assert StrategyType.TECHNICAL_ANALYSIS.value in stats["strategy_type_distribution"]
    
    @pytest.mark.asyncio
    async def test_strategy_lifecycle_management(self, strategy_factory):
        """测试策略生命周期管理"""
        # 注册策略模板
        template = StrategyTemplate(
            strategy_type=StrategyType.TECHNICAL_ANALYSIS,
            strategy_class=MockStrategy
        )
        await strategy_factory.register_strategy_template(template)
        
        # 创建策略
        config = {"test_param": 20}
        result = await strategy_factory.create_strategy(
            StrategyType.TECHNICAL_ANALYSIS, 
            config,
            "lifecycle_test"
        )
        
        strategy = result.data
        
        # 验证初始状态
        assert strategy.strategy_id == "lifecycle_test"
        assert strategy.executed is False
        
        # 模拟策略执行
        mock_data = MarketData(
            symbol="000001.SZ",
            timestamp=datetime.now(),
            data={},
            metadata={}
        )
        
        execution_result = strategy.execute(mock_data)
        
        # 验证执行结果
        assert strategy.executed is True
        assert execution_result.strategy_id == "lifecycle_test"


class TestConfigValidator:
    """配置验证器测试"""
    
    def test_validate_valid_config(self):
        """测试有效配置验证"""
        validator = ConfigValidator()
        
        schema = {
            "period": {"type": "integer", "minimum": 1, "maximum": 100},
            "threshold": {"type": "number", "minimum": 0.0, "maximum": 1.0}
        }
        
        config = {"period": 20, "threshold": 0.5}
        
        result = validator.validate(config, schema)
        assert result.success is True
    
    def test_validate_invalid_config(self):
        """测试无效配置验证"""
        validator = ConfigValidator()
        
        schema = {
            "period": {"type": "integer", "minimum": 1, "maximum": 100},
            "threshold": {"type": "number", "minimum": 0.0, "maximum": 1.0}
        }
        
        # 测试超出范围的值
        config = {"period": 200, "threshold": 1.5}
        
        result = validator.validate(config, schema)
        assert result.success is False
        assert "验证失败" in result.message
    
    def test_validate_missing_required_field(self):
        """测试缺少必需字段"""
        validator = ConfigValidator()
        
        schema = {
            "period": {"type": "integer", "minimum": 1, "maximum": 100},
            "required": ["period"]
        }
        
        config = {"threshold": 0.5}  # 缺少period字段
        
        result = validator.validate(config, schema)
        assert result.success is False


class TestPerformanceBenchmark:
    """性能基准测试"""
    
    def test_benchmark_validation_success(self):
        """测试基准验证成功"""
        benchmark = PerformanceBenchmark()
        
        benchmark_config = {
            "min_sharpe_ratio": 1.0,
            "max_drawdown": 0.1,
            "min_win_rate": 0.5
        }
        
        metrics = {
            "sharpe_ratio": 1.5,
            "max_drawdown": 0.05,
            "win_rate": 0.6
        }
        
        result = benchmark.validate(metrics, benchmark_config)
        assert result.success is True
    
    def test_benchmark_validation_failure(self):
        """测试基准验证失败"""
        benchmark = PerformanceBenchmark()
        
        benchmark_config = {
            "min_sharpe_ratio": 1.0,
            "max_drawdown": 0.1,
            "min_win_rate": 0.5
        }
        
        metrics = {
            "sharpe_ratio": 0.5,   # 低于基准
            "max_drawdown": 0.15,  # 超过基准
            "win_rate": 0.4        # 低于基准
        }
        
        result = benchmark.validate(metrics, benchmark_config)
        assert result.success is False
        assert "基准验证失败" in result.message
    
    def test_get_default_benchmarks(self):
        """测试获取默认基准"""
        benchmark = PerformanceBenchmark()
        
        # 测试各种策略类型的默认基准
        ta_benchmark = benchmark.get_default_benchmark(StrategyType.TECHNICAL_ANALYSIS)
        assert "min_sharpe_ratio" in ta_benchmark
        assert ta_benchmark["min_sharpe_ratio"] > 0
        
        ml_benchmark = benchmark.get_default_benchmark(StrategyType.MACHINE_LEARNING)
        assert "min_sharpe_ratio" in ml_benchmark
        assert ml_benchmark["min_sharpe_ratio"] > ta_benchmark["min_sharpe_ratio"]  # ML策略要求更高


@pytest.mark.integration
class TestStrategyFactoryIntegration:
    """策略工厂集成测试"""
    
    @pytest.mark.asyncio
    async def test_full_strategy_lifecycle(self):
        """测试完整策略生命周期"""
        factory = ProductionStrategyFactory()
        
        # 1. 注册策略模板
        template = StrategyTemplate(
            strategy_type=StrategyType.TECHNICAL_ANALYSIS,
            strategy_class=MockStrategy,
            config_schema={
                "test_param": {"type": "integer", "minimum": 1, "maximum": 100}
            },
            performance_benchmark={
                "min_sharpe_ratio": 1.0,
                "max_drawdown": 0.1
            }
        )
        
        register_result = await factory.register_strategy_template(template)
        assert register_result.success is True
        
        # 2. 创建策略实例
        config = {"test_param": 25}
        create_result = await factory.create_strategy(
            StrategyType.TECHNICAL_ANALYSIS,
            config,
            "integration_test"
        )
        
        assert create_result.success is True
        strategy = create_result.data
        
        # 3. 执行策略
        market_data = MarketData(
            symbol="000001.SZ",
            timestamp=datetime.now(),
            data={"close": 10.0, "volume": 100000},
            metadata={}
        )
        
        execution_result = strategy.execute(market_data)
        assert execution_result.strategy_id == "integration_test"
        
        # 4. 验证性能 (模拟良好性能)
        performance_metrics = {
            "sharpe_ratio": 1.5,
            "max_drawdown": 0.05,
            "win_rate": 0.6
        }
        
        validation_result = await factory.validate_strategy_performance(
            strategy, performance_metrics
        )
        assert validation_result.success is True
        
        # 5. 获取工厂统计
        stats = factory.get_factory_stats()
        assert stats["total_created"] >= 1
        assert stats["success_rate"] > 0


# 运行测试的便捷函数
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])