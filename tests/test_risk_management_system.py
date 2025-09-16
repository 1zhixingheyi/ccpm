"""
高级风险管理系统集成测试

Author: lianghuakaifa_v2 开发团队
Created: 2025-08-31
Version: v1.0

测试范围:
- VaR/CVaR风险测量引擎测试
- 风险归因分析引擎测试
- 风险管理服务统一接口测试
- 压力测试功能验证
- 风险监控和预警机制测试
- 性能基准测试

依赖:
- pytest: 测试框架
- pytest-asyncio: 异步测试支持
- numpy, pandas: 测试数据生成
"""

import pytest
import asyncio
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
import json

# 导入被测试的模块
from L_SERVICE.risk_service.var_cvar_risk_engine import (
    VaRCVaRRiskEngine, VaRMethod, DistributionType
)
from L_SERVICE.risk_service.risk_attribution_engine import (
    RiskAttributionEngine, AttributionConfig
)
from L_SERVICE.risk_service.risk_management_service import (
    RiskManagementService, RiskServiceConfig
)
from shared.models.risk_models import (
    VaRRequest, StressTestRequest, RiskLevel
)


class TestVaRCVaRRiskEngine:
    """VaR/CVaR风险测量引擎测试"""
    
    @pytest.fixture
    def var_engine(self):
        """创建VaR引擎测试实例"""
        return VaRCVaRRiskEngine()
    
    @pytest.fixture
    def sample_returns(self):
        """生成样本收益率数据"""
        np.random.seed(42)
        dates = pd.date_range('2023-01-01', periods=252, freq='D')
        returns = pd.DataFrame({
            'asset1': np.random.normal(0.0008, 0.02, 252),
            'asset2': np.random.normal(0.0006, 0.018, 252),
            'asset3': np.random.normal(0.0004, 0.015, 252)
        }, index=dates)
        return returns
    
    @pytest.mark.asyncio
    async def test_historical_var_calculation(self, var_engine, sample_returns):
        """测试历史模拟法VaR计算"""
        result = await var_engine.calculate_historical_var(
            sample_returns, confidence_level=0.95, holding_period=1
        )
        
        assert result.success == True
        assert result.data.method == VaRMethod.HISTORICAL_SIMULATION.value
        assert result.data.confidence_level == 0.95
        assert result.data.holding_period == 1
        assert isinstance(result.data.var_value, float)
        assert isinstance(result.data.cvar_value, float)
        assert result.data.var_value < 0  # VaR应该是负数
        assert result.data.cvar_value <= result.data.var_value  # CVaR应该 <= VaR
        assert "样本数量" in result.data.statistics
        assert result.data.statistics["样本数量"] == 252
    
    @pytest.mark.asyncio
    async def test_monte_carlo_var_calculation(self, var_engine, sample_returns):
        """测试蒙特卡洛VaR计算"""
        result = await var_engine.calculate_monte_carlo_var(
            sample_returns, confidence_level=0.99, holding_period=5, num_simulations=5000
        )
        
        assert result.success == True
        assert result.data.method == VaRMethod.MONTE_CARLO.value
        assert result.data.confidence_level == 0.99
        assert result.data.holding_period == 5
        assert isinstance(result.data.var_value, float)
        assert isinstance(result.data.cvar_value, float)
        assert result.data.statistics["模拟次数"] == 5000
    
    @pytest.mark.asyncio
    async def test_parametric_var_calculation(self, var_engine, sample_returns):
        """测试参数化方法VaR计算"""
        result = await var_engine.calculate_parametric_var(
            sample_returns, 
            confidence_level=0.95, 
            holding_period=1,
            distribution=DistributionType.NORMAL
        )
        
        assert result.success == True
        assert result.data.method == VaRMethod.PARAMETRIC.value
        assert result.data.confidence_level == 0.95
        assert "分布类型" in result.data.statistics
        assert result.data.statistics["分布类型"] == DistributionType.NORMAL.value
    
    @pytest.mark.asyncio
    async def test_stress_test(self, var_engine, sample_returns):
        """测试压力测试功能"""
        result = await var_engine.stress_test(
            sample_returns, "2008金融危机", confidence_levels=[0.95, 0.99]
        )
        
        assert result.success == True
        assert result.data.scenario_name == "2008金融危机"
        assert "normal_var" in result.data.__dict__
        assert "stressed_var" in result.data.__dict__
        assert "stress_impact" in result.data.__dict__
    
    @pytest.mark.asyncio
    async def test_portfolio_var_decomposition(self, var_engine, sample_returns):
        """测试组合VaR分解"""
        weights = np.array([0.4, 0.35, 0.25])
        result = await var_engine.portfolio_var_decomposition(
            sample_returns, weights, confidence_level=0.95
        )
        
        assert result.success == True
        assert "portfolio_var" in result.data
        assert "marginal_vars" in result.data
        assert "component_vars" in result.data
        assert "risk_contributions" in result.data
        assert len(result.data["marginal_vars"]) == len(weights)
        assert len(result.data["component_vars"]) == len(weights)
        
        # 检查风险贡献度总和约等于1
        total_contribution = sum(result.data["risk_contributions"])
        assert abs(total_contribution - 1.0) < 0.01  # 允许小量误差
    
    @pytest.mark.asyncio
    async def test_comprehensive_risk_metrics(self, var_engine, sample_returns):
        """测试综合风险指标计算"""
        result = await var_engine.calculate_comprehensive_risk_metrics(
            sample_returns, confidence_levels=[0.95, 0.99]
        )
        
        assert result.success == True
        assert "confidence_levels" in result.data
        assert "methods" in result.data
        assert "summary" in result.data
        
        # 检查各个方法的结果
        for confidence_level in [0.95, 0.99]:
            conf_key = f"confidence_{confidence_level}"
            assert conf_key in result.data["methods"]
            
            methods = result.data["methods"][conf_key]
            assert VaRMethod.HISTORICAL_SIMULATION.value in methods
            assert VaRMethod.MONTE_CARLO.value in methods
            assert VaRMethod.PARAMETRIC.value in methods
    
    @pytest.mark.asyncio
    async def test_risk_limit_monitoring(self, var_engine):
        """测试风险限额监控"""
        portfolio_data = {
            "portfolio_var": 0.025,  # 超过2%限额
            "asset_vars": {
                "asset1": 0.008,  # 超过0.5%限额
                "asset2": 0.003
            },
            "sector_vars": {
                "金融": 0.012,  # 超过1%限额
                "科技": 0.008
            }
        }
        
        result = await var_engine.risk_limit_monitoring(portfolio_data)
        
        assert result.success == True
        assert result.data["风险状态"] in ["正常", "警告", "超限"]
        assert isinstance(result.data["预警数量"], int)
        assert isinstance(result.data["预警详情"], list)
        
        # 基于输入数据，应该有超限预警
        assert result.data["风险状态"] == "超限"
        assert result.data["预警数量"] > 0
    
    def test_var_engine_initialization(self, var_engine):
        """测试VaR引擎初始化"""
        assert var_engine is not None
        assert hasattr(var_engine, 'config')
        assert hasattr(var_engine, 'stress_scenarios')
        assert len(var_engine.stress_scenarios) > 0
        assert "2008金融危机" in var_engine.stress_scenarios
        assert "2020疫情冲击" in var_engine.stress_scenarios


class TestRiskAttributionEngine:
    """风险归因分析引擎测试"""
    
    @pytest.fixture
    def attribution_engine(self):
        """创建风险归因引擎测试实例"""
        return RiskAttributionEngine()
    
    @pytest.fixture
    def sample_attribution_data(self):
        """生成风险归因样本数据"""
        np.random.seed(42)
        dates = pd.date_range('2023-01-01', periods=252, freq='D')
        
        return {
            "portfolio_returns": pd.Series(np.random.normal(0.0008, 0.018, 252), index=dates),
            "benchmark_returns": pd.Series(np.random.normal(0.0006, 0.015, 252), index=dates),
            "factor_returns": pd.DataFrame({
                'Market': np.random.normal(0.0005, 0.015, 252),
                'SMB': np.random.normal(0.0002, 0.008, 252),
                'HML': np.random.normal(0.0001, 0.006, 252),
                'Momentum': np.random.normal(0, 0.004, 252)
            }, index=dates),
            "returns_matrix": pd.DataFrame({
                'Asset1': np.random.normal(0.0008, 0.02, 252),
                'Asset2': np.random.normal(0.0006, 0.018, 252),
                'Asset3': np.random.normal(0.0004, 0.015, 252),
                'Asset4': np.random.normal(0.0007, 0.022, 252)
            }, index=dates)
        }
    
    @pytest.mark.asyncio
    async def test_factor_risk_attribution(self, attribution_engine, sample_attribution_data):
        """测试因子风险归因"""
        result = await attribution_engine.factor_risk_attribution(
            sample_attribution_data["portfolio_returns"],
            sample_attribution_data["benchmark_returns"],
            sample_attribution_data["factor_returns"]
        )
        
        assert result.success == True
        assert "risk_attribution" in result.data
        assert "factor_exposures" in result.data
        assert "regression_stats" in result.data
        
        ra = result.data["risk_attribution"]
        assert hasattr(ra, 'total_risk')
        assert hasattr(ra, 'systematic_risk')
        assert hasattr(ra, 'idiosyncratic_risk')
        assert isinstance(ra.factor_risks, dict)
        
        # 检查因子暴露
        factor_exposures = result.data["factor_exposures"]
        for factor in ['Market', 'SMB', 'HML', 'Momentum']:
            assert factor in factor_exposures
            assert isinstance(factor_exposures[factor], float)
        
        # 检查回归统计
        regression_stats = result.data["regression_stats"]
        assert "r_squared" in regression_stats
        assert "f_statistic" in regression_stats
        assert 0 <= regression_stats["r_squared"] <= 1
    
    @pytest.mark.asyncio
    async def test_industry_sector_attribution(self, attribution_engine):
        """测试行业风险归因"""
        np.random.seed(42)
        dates = pd.date_range('2023-01-01', periods=252, freq='D')
        
        # 模拟行业收益率
        sector_returns = pd.DataFrame({
            '金融': np.random.normal(0.0006, 0.018, 252),
            '科技': np.random.normal(0.0008, 0.025, 252),
            '消费': np.random.normal(0.0005, 0.015, 252)
        }, index=dates)
        
        # 模拟权重
        portfolio_weights = pd.Series({'金融': 0.4, '科技': 0.35, '消费': 0.25})
        benchmark_weights = pd.Series({'金融': 0.3, '科技': 0.4, '消费': 0.3})
        
        portfolio_returns = (sector_returns * portfolio_weights).sum(axis=1)
        
        result = await attribution_engine.industry_sector_attribution(
            portfolio_returns, sector_returns, portfolio_weights, benchmark_weights
        )
        
        assert result.success == True
        assert "brinson_attribution" in result.data
        assert "sector_risks" in result.data
        assert "risk_concentration" in result.data
        
        # 检查Brinson归因
        brinson = result.data["brinson_attribution"]
        assert "summary" in brinson
        assert "total_allocation_effect" in brinson["summary"]
        assert "total_selection_effect" in brinson["summary"]
        
        # 检查各行业的归因结果
        for sector in ['金融', '科技', '消费']:
            assert sector in brinson
            assert "allocation_effect" in brinson[sector]
            assert "selection_effect" in brinson[sector]
            assert "active_weight" in brinson[sector]
    
    @pytest.mark.asyncio
    async def test_pca_risk_attribution(self, attribution_engine, sample_attribution_data):
        """测试PCA风险归因"""
        result = await attribution_engine.pca_risk_attribution(
            sample_attribution_data["returns_matrix"], n_components=3
        )
        
        assert result.success == True
        assert result.data["n_components"] == 3
        assert "explained_variance_ratio" in result.data
        assert "cumulative_explained_variance" in result.data
        assert "component_loadings" in result.data
        assert "asset_pc_risks" in result.data
        assert "pc_interpretation" in result.data
        
        # 检查解释方差
        explained_variance = result.data["explained_variance_ratio"]
        assert len(explained_variance) == 3
        assert all(0 <= var <= 1 for var in explained_variance)
        
        # 检查载荷矩阵
        loadings = result.data["component_loadings"]
        assert len(loadings) > 0  # 应该有载荷数据
        
        # 检查各资产在主成分上的风险
        asset_pc_risks = result.data["asset_pc_risks"]
        for asset in ['Asset1', 'Asset2', 'Asset3', 'Asset4']:
            assert asset in asset_pc_risks
            assert "total_systematic_risk" in asset_pc_risks[asset]
            assert "idiosyncratic_risk" in asset_pc_risks[asset]
    
    @pytest.mark.asyncio
    async def test_comprehensive_risk_attribution(self, attribution_engine, sample_attribution_data):
        """测试综合风险归因"""
        result = await attribution_engine.comprehensive_risk_attribution(
            sample_attribution_data
        )
        
        assert result.success == True
        assert "factor_attribution" in result.data
        assert "pca_attribution" in result.data
        assert "comprehensive_summary" in result.data
        
        # 检查综合摘要
        summary = result.data["comprehensive_summary"]
        assert "analysis_date" in summary
        assert "key_findings" in summary
        assert "primary_risk_sources" in summary
        assert isinstance(summary["key_findings"], list)
        assert isinstance(summary["primary_risk_sources"], list)
    
    def test_attribution_engine_initialization(self, attribution_engine):
        """测试风险归因引擎初始化"""
        assert attribution_engine is not None
        assert hasattr(attribution_engine, 'config')
        assert hasattr(attribution_engine, 'risk_factors_definition')
        assert isinstance(attribution_engine.config, AttributionConfig)
        
        # 检查预定义风险因子
        factors = attribution_engine.risk_factors_definition
        assert "Market" in factors
        assert "SMB" in factors
        assert "HML" in factors
        assert "Momentum" in factors


class TestRiskManagementService:
    """风险管理服务测试"""
    
    @pytest.fixture
    def risk_service(self):
        """创建风险管理服务测试实例"""
        config = RiskServiceConfig(
            monitoring_frequency=10,  # 快速测试
            alert_cooldown_period=60
        )
        return RiskManagementService(config)
    
    @pytest.mark.asyncio
    async def test_calculate_portfolio_var(self, risk_service):
        """测试组合VaR计算接口"""
        var_request = VaRRequest(
            symbol="test_portfolio",
            confidence_level=0.95,
            holding_period=1
        )
        
        result = await risk_service.calculate_portfolio_var("test_portfolio", var_request)
        
        assert result.success == True
        assert result.data.method == "历史模拟法"
        assert result.data.confidence_level == 0.95
        assert isinstance(result.data.var_value, float)
        assert isinstance(result.data.cvar_value, float)
    
    @pytest.mark.asyncio
    async def test_batch_calculate_var(self, risk_service):
        """测试批量VaR计算"""
        portfolio_ids = ["portfolio_001", "portfolio_002", "portfolio_003"]
        confidence_levels = [0.95, 0.99]
        
        result = await risk_service.batch_calculate_var(portfolio_ids, confidence_levels)
        
        assert result.success == True
        assert result.data["portfolio_count"] == 3
        assert result.data["confidence_levels"] == confidence_levels
        assert "results" in result.data
        assert "success_rate" in result.data
        assert isinstance(result.data["success_rate"], float)
        
        # 检查每个组合的结果
        for portfolio_id in portfolio_ids:
            assert portfolio_id in result.data["results"]
            portfolio_data = result.data["results"][portfolio_id]
            assert "VaR_0.95" in portfolio_data
            assert "VaR_0.99" in portfolio_data
    
    @pytest.mark.asyncio
    async def test_stress_test(self, risk_service):
        """测试压力测试接口"""
        stress_request = StressTestRequest(
            portfolio_symbols=["test_portfolio"],
            scenario_names=["2008金融危机", "2020疫情冲击"],
            confidence_levels=[0.95, 0.99]
        )
        
        result = await risk_service.run_stress_test(stress_request)
        
        assert result.success == True
        assert result.data["portfolios_tested"] == 1
        assert result.data["scenarios_tested"] == 2
        assert "individual_results" in result.data
        assert "aggregate_analysis" in result.data
    
    @pytest.mark.asyncio
    async def test_risk_attribution_analysis(self, risk_service):
        """测试风险归因分析接口"""
        # 测试因子归因
        factor_result = await risk_service.analyze_risk_attribution(
            "test_portfolio", "factor"
        )
        assert factor_result.success == True
        
        # 测试PCA归因
        pca_result = await risk_service.analyze_risk_attribution(
            "test_portfolio", "pca"
        )
        assert pca_result.success == True
        
        # 测试综合归因
        comprehensive_result = await risk_service.analyze_risk_attribution(
            "test_portfolio", "comprehensive"
        )
        assert comprehensive_result.success == True
    
    @pytest.mark.asyncio
    async def test_risk_monitoring_lifecycle(self, risk_service):
        """测试风险监控生命周期"""
        # 启动监控
        start_result = await risk_service.start_risk_monitoring()
        assert start_result.success == True
        assert "start_time" in start_result.data
        
        # 等待一小段时间让监控运行
        await asyncio.sleep(0.1)
        
        # 停止监控
        stop_result = await risk_service.stop_risk_monitoring()
        assert stop_result.success == True
        assert "stop_time" in stop_result.data
        
        # 重复启动应该报错
        start_result2 = await risk_service.start_risk_monitoring()
        assert start_result2.success == True  # 已重置状态，应该能再次启动
    
    @pytest.mark.asyncio
    async def test_risk_report_generation(self, risk_service):
        """测试风险报告生成"""
        result = await risk_service.get_risk_report("test_portfolio")
        
        assert result.success == True
        assert "report_id" in result.data
        assert "report_date" in result.data
        assert "portfolio_name" in result.data
        assert "var_analysis" in result.data
        assert "executive_summary" in result.data
        
        # 检查VaR分析结果
        var_analysis = result.data["var_analysis"]
        assert len(var_analysis) > 0  # 应该有多个置信水平的结果
    
    def test_risk_service_initialization(self, risk_service):
        """测试风险管理服务初始化"""
        assert risk_service is not None
        assert hasattr(risk_service, 'config')
        assert hasattr(risk_service, 'var_engine')
        assert hasattr(risk_service, 'attribution_engine')
        assert isinstance(risk_service.config, RiskServiceConfig)


class TestRiskModelsValidation:
    """风险模型数据验证测试"""
    
    def test_var_request_validation(self):
        """测试VaR请求模型验证"""
        # 正常情况
        valid_request = VaRRequest(
            symbol="test",
            confidence_level=0.95,
            holding_period=1
        )
        assert valid_request.confidence_level == 0.95
        
        # 边界值测试
        with pytest.raises(ValueError):
            VaRRequest(symbol="test", confidence_level=1.5)  # 超出范围
        
        with pytest.raises(ValueError):
            VaRRequest(symbol="test", confidence_level=0.3)  # 低于最小值
    
    def test_stress_test_request_validation(self):
        """测试压力测试请求验证"""
        # 正常情况
        valid_request = StressTestRequest(
            portfolio_symbols=["p1", "p2"],
            scenario_names=["scenario1"],
            confidence_levels=[0.95, 0.99]
        )
        assert len(valid_request.portfolio_symbols) == 2
        
        # 置信水平验证
        with pytest.raises(ValueError):
            StressTestRequest(
                portfolio_symbols=["p1"],
                scenario_names=["scenario1"],
                confidence_levels=[1.5]  # 无效置信水平
            )


class TestPerformanceAndLoad:
    """性能和负载测试"""
    
    @pytest.fixture
    def large_sample_data(self):
        """生成大样本测试数据"""
        np.random.seed(42)
        dates = pd.date_range('2020-01-01', periods=1000, freq='D')  # 更大的数据集
        returns = pd.DataFrame({
            f'asset_{i}': np.random.normal(0.0005, 0.015, 1000)
            for i in range(50)  # 50个资产
        }, index=dates)
        return returns
    
    @pytest.mark.asyncio
    async def test_var_calculation_performance(self, large_sample_data):
        """测试VaR计算性能"""
        var_engine = VaRCVaRRiskEngine()
        
        import time
        start_time = time.time()
        
        result = await var_engine.calculate_historical_var(large_sample_data, 0.95, 1)
        
        execution_time = time.time() - start_time
        
        assert result.success == True
        assert execution_time < 5.0  # 应该在5秒内完成
        print(f"大样本VaR计算耗时: {execution_time:.2f}秒")
    
    @pytest.mark.asyncio
    async def test_concurrent_var_calculations(self):
        """测试并发VaR计算"""
        var_engine = VaRCVaRRiskEngine()
        
        # 创建多个小样本数据集
        datasets = []
        for i in range(10):
            np.random.seed(42 + i)
            dates = pd.date_range('2023-01-01', periods=100, freq='D')
            returns = pd.DataFrame({
                'returns': np.random.normal(0.0005, 0.015, 100)
            }, index=dates)
            datasets.append(returns)
        
        # 并发执行
        import time
        start_time = time.time()
        
        tasks = [
            var_engine.calculate_historical_var(data, 0.95, 1)
            for data in datasets
        ]
        results = await asyncio.gather(*tasks)
        
        execution_time = time.time() - start_time
        
        # 检查所有结果
        assert all(result.success for result in results)
        assert len(results) == 10
        assert execution_time < 10.0  # 并发执行应该更快
        print(f"10个并发VaR计算总耗时: {execution_time:.2f}秒")
    
    @pytest.mark.asyncio
    async def test_memory_efficiency(self, large_sample_data):
        """测试内存效率"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        var_engine = VaRCVaRRiskEngine()
        
        # 执行多次计算
        for _ in range(5):
            result = await var_engine.calculate_monte_carlo_var(
                large_sample_data, 0.95, 1, num_simulations=10000
            )
            assert result.success == True
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # 内存增长不应该太大
        assert memory_increase < 500  # 不应该增长超过500MB
        print(f"内存增长: {memory_increase:.2f}MB")


# 测试运行配置
@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """设置测试环境"""
    # 设置随机种子确保测试结果可重现
    np.random.seed(42)
    
    # 配置日志级别
    import logging
    logging.basicConfig(level=logging.WARNING)
    
    yield
    
    # 清理工作
    print("\n高级风险管理系统测试完成")


# 性能基准测试标记
pytest.mark.benchmark = pytest.mark.skipif(
    not pytest.config.getoption("--benchmark", default=False),
    reason="需要 --benchmark 参数运行性能测试"
)


def pytest_addoption(parser):
    """添加自定义命令行选项"""
    parser.addoption(
        "--benchmark", action="store_true", default=False,
        help="运行性能基准测试"
    )


if __name__ == "__main__":
    # 运行测试的示例代码
    pytest.main([
        __file__,
        "-v",  # 详细输出
        "--tb=short",  # 简短错误回溯
        "--asyncio-mode=auto"  # 自动异步模式
    ])