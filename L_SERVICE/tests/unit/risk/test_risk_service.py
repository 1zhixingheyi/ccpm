"""
RiskService 单元测试

测试风险管理服务的核心功能：
1. VaR计算准确性和多种方法
2. 实时风险监控和告警
3. 风险限制检查和执行
4. 压力测试和情景分析
5. 风险报告生成

Author: Claude-06 (Service Layer Developer)
Created: 2025-08-28
Version: v1.0
Coverage Target: 95% (风险控制关键)
"""

import pytest
import asyncio
import time
import numpy as np
from unittest.mock import AsyncMock, patch
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Any, List
import uuid

# 导入被测试的服务
from risk_service.services.risk_service import RiskService
from risk_service.models.risk_models import RiskMetrics, VaRResult, StressTestResult
from risk_service.calculators.var_calculator import VaRCalculator

# 导入测试工具
from tests.utils.test_helpers import (
    AsyncTestHelper,
    PerformanceBenchmark,
    AssertionExtensions
)


@pytest.mark.unit
class TestRiskService:
    """RiskService核心功能测试"""
    
    @pytest.fixture
    async def risk_service(self, test_config, mock_redis_cache, mock_database):
        """创建RiskService实例"""
        service = RiskService(config=test_config)
        service._cache = mock_redis_cache
        service._database = mock_database
        yield service
        await service.shutdown()
    
    
    # === VaR计算测试 ===
    
    async def test_calculate_var_historical_method(self, risk_service, sample_portfolio_data):
        """测试历史模拟法VaR计算"""
        portfolio_id = sample_portfolio_data['id']
        
        # 模拟历史收益率数据
        historical_returns = [
            Decimal(str(np.random.normal(0, 0.02))) for _ in range(252)  # 一年数据
        ]
        
        with patch.object(risk_service, '_get_historical_returns') as mock_returns:
            mock_returns.return_value = historical_returns
            
            result = await risk_service.calculate_var(
                portfolio_id=portfolio_id,
                method='historical',
                confidence=0.95,
                horizon=1
            )
            
            assert isinstance(result, VaRResult)
            assert result.var_amount > 0
            assert result.method == 'historical'
            assert result.confidence == 0.95
            assert result.horizon_days == 1
            
            # VaR应该是负值（损失）
            assert result.var_amount > 0  # 以正值表示潜在损失
    
    
    async def test_calculate_var_parametric_method(self, risk_service, sample_portfolio_data):
        """测试参数法VaR计算"""
        portfolio_id = sample_portfolio_data['id']
        
        # 模拟统计参数
        portfolio_stats = {
            'daily_volatility': Decimal('0.02'),  # 2%日波动率
            'expected_return': Decimal('0.0005'), # 0.05%日预期收益
            'portfolio_value': sample_portfolio_data['current_value']
        }
        
        with patch.object(risk_service, '_calculate_portfolio_stats') as mock_stats:
            mock_stats.return_value = portfolio_stats
            
            result = await risk_service.calculate_var(
                portfolio_id=portfolio_id,
                method='parametric',
                confidence=0.99
            )
            
            assert isinstance(result, VaRResult)
            assert result.method == 'parametric'
            assert result.confidence == 0.99
            
            # 参数法计算的VaR应该基于正态分布
            # 99%置信度对应2.33个标准差
            expected_var = portfolio_stats['portfolio_value'] * portfolio_stats['daily_volatility'] * Decimal('2.33')
            
            AssertionExtensions.assert_decimal_close(
                result.var_amount,
                expected_var,
                expected_var * Decimal('0.1')  # 10%容差
            )
    
    
    async def test_calculate_var_monte_carlo_method(self, risk_service, sample_portfolio_data):
        """测试蒙特卡罗法VaR计算"""
        portfolio_id = sample_portfolio_data['id']
        
        # 模拟蒙特卡罗模拟参数
        simulation_params = {
            'num_simulations': 10000,
            'time_steps': 1,
            'correlation_matrix': np.eye(3),  # 3资产组合
            'volatilities': [0.02, 0.025, 0.018],
            'expected_returns': [0.0005, 0.0008, 0.0003]
        }
        
        with patch.object(risk_service, '_get_simulation_params') as mock_params:
            mock_params.return_value = simulation_params
            
            with patch.object(risk_service, '_run_monte_carlo_simulation') as mock_simulation:
                # 模拟1万次模拟结果
                simulated_returns = np.random.normal(-0.001, 0.02, 10000)
                mock_simulation.return_value = simulated_returns
                
                result = await risk_service.calculate_var(
                    portfolio_id=portfolio_id,
                    method='monte_carlo',
                    confidence=0.95
                )
                
                assert isinstance(result, VaRResult)
                assert result.method == 'monte_carlo'
                assert result.simulation_count == 10000
                
                # 蒙特卡罗VaR应该在合理范围内
                portfolio_value = sample_portfolio_data['current_value']
                max_reasonable_var = portfolio_value * Decimal('0.1')  # 10%
                assert result.var_amount <= max_reasonable_var
    
    
    # === 成分VaR测试 ===
    
    async def test_calculate_component_var(self, risk_service, test_data_generator):
        """测试成分VaR计算"""
        portfolio_positions = test_data_generator.generate_portfolio_positions(count=5)
        
        with patch.object(risk_service, '_get_portfolio_positions') as mock_positions:
            mock_positions.return_value = portfolio_positions
            
            result = await risk_service.calculate_component_var('test_portfolio')
            
            assert 'total_var' in result
            assert 'components' in result
            assert len(result['components']) == 5
            
            # 验证成分VaR加总等于组合VaR（近似）
            component_sum = sum(
                Decimal(str(comp['marginal_var'])) 
                for comp in result['components'].values()
            )
            
            AssertionExtensions.assert_decimal_close(
                component_sum,
                result['total_var'],
                result['total_var'] * Decimal('0.05')  # 5%容差
            )
    
    
    # === 实时风险监控测试 ===
    
    async def test_real_time_risk_monitoring(self, risk_service):
        """测试实时风险监控"""
        portfolio_id = str(uuid.uuid4())
        risk_alerts = []
        
        async def risk_alert_handler(alert_data):
            risk_alerts.append(alert_data)
        
        # 订阅风险告警
        await risk_service.subscribe_risk_alerts(risk_alert_handler)
        
        # 模拟风险阈值超限
        risk_metrics = {
            'current_var': Decimal('80000.00'),  # 8万VaR
            'var_limit': Decimal('50000.00'),    # 5万限制
            'portfolio_value': Decimal('1000000.00'),
            'risk_utilization': 1.6  # 160%风险利用率
        }
        
        with patch.object(risk_service, '_get_current_risk_metrics') as mock_metrics:
            mock_metrics.return_value = risk_metrics
            
            # 触发风险监控
            await risk_service._monitor_portfolio_risk(portfolio_id)
            
            # 等待风险告警
            await AsyncTestHelper.wait_for_condition(
                lambda: len(risk_alerts) > 0,
                timeout=3.0
            )
            
            assert len(risk_alerts) > 0
            alert = risk_alerts[0]
            assert alert['alert_type'] == 'VAR_LIMIT_EXCEEDED'
            assert alert['portfolio_id'] == portfolio_id
            assert 'current_var' in alert['details']
    
    
    async def test_position_concentration_monitoring(self, risk_service):
        """测试持仓集中度监控"""
        portfolio_id = str(uuid.uuid4())
        
        # 模拟高集中度持仓
        concentrated_positions = [
            {'symbol': '000001.SZ', 'weight': Decimal('0.45')},  # 45%集中度
            {'symbol': '600519.SH', 'weight': Decimal('0.25')},  # 25%集中度
            {'symbol': '000858.SZ', 'weight': Decimal('0.30')}   # 30%集中度
        ]
        
        with patch.object(risk_service, '_get_position_weights') as mock_weights:
            mock_weights.return_value = concentrated_positions
            
            result = await risk_service.check_concentration_risk(portfolio_id)
            
            assert result['has_concentration_risk'] == True
            assert len(result['concentrated_positions']) > 0
            
            # 最大持仓权重应该被识别
            max_weight_position = max(result['concentrated_positions'], key=lambda x: x['weight'])
            assert max_weight_position['symbol'] == '000001.SZ'
            assert max_weight_position['weight'] == Decimal('0.45')
    
    
    # === 风险限制检查测试 ===
    
    async def test_check_var_limits(self, risk_service):
        """测试VaR限制检查"""
        portfolio_id = str(uuid.uuid4())
        
        # 模拟当前风险状况
        current_var = Decimal('60000.00')
        var_limit = Decimal('50000.00')
        
        with patch.object(risk_service, '_get_current_var') as mock_var:
            mock_var.return_value = current_var
            
            with patch.object(risk_service, '_get_var_limit') as mock_limit:
                mock_limit.return_value = var_limit
                
                result = await risk_service.check_var_limits(portfolio_id)
                
                assert result['limit_exceeded'] == True
                assert result['current_var'] == current_var
                assert result['var_limit'] == var_limit
                assert result['excess_amount'] == current_var - var_limit
    
    
    async def test_check_sector_concentration_limits(self, risk_service):
        """测试行业集中度限制检查"""
        portfolio_id = str(uuid.uuid4())
        
        # 模拟行业分布
        sector_exposure = {
            'technology': Decimal('0.35'),    # 35%科技股
            'finance': Decimal('0.25'),       # 25%金融股
            'healthcare': Decimal('0.20'),    # 20%医药股
            'consumer': Decimal('0.20')       # 20%消费股
        }
        
        with patch.object(risk_service, '_get_sector_exposure') as mock_exposure:
            mock_exposure.return_value = sector_exposure
            
            result = await risk_service.check_sector_concentration_limits(portfolio_id)
            
            # 科技股超过30%限制
            assert result['has_violation'] == True
            assert len(result['violations']) > 0
            
            violation = result['violations'][0]
            assert violation['sector'] == 'technology'
            assert violation['current_weight'] == Decimal('0.35')
    
    
    # === 压力测试功能 ===
    
    async def test_stress_test_market_crash(self, risk_service, sample_portfolio_data):
        """测试市场崩盘情景压力测试"""
        portfolio_id = sample_portfolio_data['id']
        
        # 定义市场崩盘情景
        stress_scenario = {
            'name': '市场崩盘',
            'description': '股市下跌30%情景',
            'market_shock': -0.30,  # -30%
            'correlation_increase': 0.8,  # 相关性增加到0.8
            'volatility_multiplier': 2.0   # 波动率翻倍
        }
        
        with patch.object(risk_service, '_apply_stress_scenario') as mock_stress:
            mock_stress.return_value = {
                'potential_loss': Decimal('300000.00'),  # 30万损失
                'survival_probability': 0.92,
                'recovery_time_days': 180
            }
            
            result = await risk_service.run_stress_test(portfolio_id, [stress_scenario])
            
            assert isinstance(result, StressTestResult)
            assert len(result.scenario_results) == 1
            
            scenario_result = result.scenario_results[0]
            assert scenario_result.scenario_name == '市场崩盘'
            assert scenario_result.potential_loss == Decimal('300000.00')
            assert scenario_result.survival_probability == 0.92
    
    
    async def test_stress_test_sector_rotation(self, risk_service, sample_portfolio_data):
        """测试行业轮动情景压力测试"""
        portfolio_id = sample_portfolio_data['id']
        
        sector_rotation_scenario = {
            'name': '行业轮动',
            'description': '科技股下跌20%，金融股上涨10%',
            'sector_shocks': {
                'technology': -0.20,
                'finance': 0.10,
                'healthcare': 0.05,
                'consumer': -0.05
            }
        }
        
        with patch.object(risk_service, '_apply_sector_shock') as mock_shock:
            mock_shock.return_value = {
                'net_impact': Decimal('-50000.00'),  # 净损失5万
                'sector_impacts': {
                    'technology': Decimal('-120000.00'),
                    'finance': Decimal('30000.00'),
                    'healthcare': Decimal('20000.00'),
                    'consumer': Decimal('-10000.00')
                }
            }
            
            result = await risk_service.run_stress_test(portfolio_id, [sector_rotation_scenario])
            
            assert result.scenario_results[0].net_impact == Decimal('-50000.00')
            assert 'sector_impacts' in result.scenario_results[0].details
    
    
    # === CVaR计算测试 ===
    
    async def test_calculate_cvar(self, risk_service, sample_portfolio_data):
        """测试CVaR（条件VaR）计算"""
        portfolio_id = sample_portfolio_data['id']
        
        # 模拟收益率分布（包含极端损失）
        returns_distribution = []
        for _ in range(10000):
            if random.random() < 0.05:  # 5%概率极端损失
                returns_distribution.append(Decimal(str(np.random.normal(-0.08, 0.02))))
            else:
                returns_distribution.append(Decimal(str(np.random.normal(0.001, 0.02))))
        
        with patch.object(risk_service, '_get_returns_distribution') as mock_returns:
            mock_returns.return_value = returns_distribution
            
            var_result = await risk_service.calculate_var(
                portfolio_id=portfolio_id,
                method='historical',
                confidence=0.95
            )
            
            cvar_result = await risk_service.calculate_cvar(
                portfolio_id=portfolio_id,
                confidence=0.95
            )
            
            # CVaR应该大于VaR
            assert cvar_result.cvar_amount >= var_result.var_amount
            
            # CVaR代表尾部风险的期望损失
            assert cvar_result.tail_expectation > var_result.var_amount
    
    
    # === 实时风险指标测试 ===
    
    async def test_real_time_risk_metrics(self, risk_service, test_data_generator):
        """测试实时风险指标计算"""
        portfolio_id = str(uuid.uuid4())
        
        # 模拟实时持仓和价格
        positions = test_data_generator.generate_portfolio_positions(count=5)
        real_time_prices = {
            pos['symbol']: pos['current_price'] * Decimal('1.02')  # 2%涨幅
            for pos in positions
        }
        
        with patch.object(risk_service, '_get_portfolio_positions') as mock_positions:
            mock_positions.return_value = positions
            
            with patch.object(risk_service, '_get_real_time_prices') as mock_prices:
                mock_prices.return_value = real_time_prices
                
                metrics = await risk_service.get_real_time_risk_metrics(portfolio_id)
                
                assert isinstance(metrics, RiskMetrics)
                assert metrics.portfolio_id == portfolio_id
                assert metrics.total_exposure > 0
                assert metrics.beta is not None
                assert metrics.volatility > 0
                assert len(metrics.position_risks) == 5
    
    
    async def test_beta_calculation(self, risk_service):
        """测试组合Beta计算"""
        portfolio_id = str(uuid.uuid4())
        
        # 模拟个股Beta值
        stock_betas = {
            '000001.SZ': 1.2,
            '600519.SH': 0.8,
            '000858.SZ': 1.5,
            '002415.SZ': 1.1,
            '000002.SZ': 0.9
        }
        
        # 模拟持仓权重
        position_weights = {
            '000001.SZ': Decimal('0.25'),
            '600519.SH': Decimal('0.30'),
            '000858.SZ': Decimal('0.15'),
            '002415.SZ': Decimal('0.20'),
            '000002.SZ': Decimal('0.10')
        }
        
        with patch.object(risk_service, '_get_stock_betas') as mock_betas:
            mock_betas.return_value = stock_betas
            
            with patch.object(risk_service, '_get_position_weights') as mock_weights:
                mock_weights.return_value = position_weights
                
                beta = await risk_service.calculate_portfolio_beta(portfolio_id)
                
                # 计算加权平均Beta
                expected_beta = sum(
                    stock_betas[symbol] * float(weight)
                    for symbol, weight in position_weights.items()
                )
                
                AssertionExtensions.assert_decimal_close(
                    beta, Decimal(str(expected_beta)), Decimal('0.01')
                )
    
    
    # === 风险报告生成测试 ===
    
    async def test_generate_risk_report(self, risk_service, sample_portfolio_data):
        """测试风险报告生成"""
        portfolio_id = sample_portfolio_data['id']
        
        # 模拟各种风险指标
        with patch.object(risk_service, 'calculate_var') as mock_var:
            mock_var.return_value = VaRResult(
                var_amount=Decimal('45000.00'),
                confidence=0.95,
                method='historical',
                horizon_days=1
            )
            
            with patch.object(risk_service, 'get_real_time_risk_metrics') as mock_metrics:
                mock_metrics.return_value = RiskMetrics(
                    portfolio_id=portfolio_id,
                    total_exposure=Decimal('1000000.00'),
                    beta=Decimal('1.15'),
                    volatility=Decimal('0.022')
                )
                
                report = await risk_service.generate_risk_report(portfolio_id)
                
                assert report['portfolio_id'] == portfolio_id
                assert 'var_analysis' in report
                assert 'real_time_metrics' in report
                assert 'risk_limits_status' in report
                assert 'recommendations' in report
                
                # 验证报告包含关键指标
                assert report['var_analysis']['var_amount'] == Decimal('45000.00')
                assert report['real_time_metrics']['beta'] == Decimal('1.15')
    
    
    # === 告警管理测试 ===
    
    async def test_risk_alert_prioritization(self, risk_service):
        """测试风险告警优先级处理"""
        alerts_sent = []
        
        async def alert_processor(alert):
            alerts_sent.append(alert)
        
        await risk_service.subscribe_risk_alerts(alert_processor)
        
        # 创建不同优先级的风险告警
        high_priority_alert = {
            'alert_type': 'CRITICAL_VAR_BREACH',
            'priority': 'HIGH',
            'portfolio_id': str(uuid.uuid4()),
            'severity': 'CRITICAL'
        }
        
        medium_priority_alert = {
            'alert_type': 'CONCENTRATION_WARNING',
            'priority': 'MEDIUM', 
            'portfolio_id': str(uuid.uuid4()),
            'severity': 'WARNING'
        }
        
        # 发送告警
        await risk_service._send_risk_alert(high_priority_alert)
        await risk_service._send_risk_alert(medium_priority_alert)
        
        await AsyncTestHelper.wait_for_condition(
            lambda: len(alerts_sent) >= 2,
            timeout=2.0
        )
        
        # 验证高优先级告警先处理
        assert len(alerts_sent) >= 2
        assert alerts_sent[0]['priority'] == 'HIGH'
    
    
    # === 历史风险分析测试 ===
    
    async def test_historical_var_accuracy(self, risk_service):
        """测试历史VaR准确性验证"""
        portfolio_id = str(uuid.uuid4())
        
        # 模拟历史数据和实际损失
        historical_returns = [Decimal(str(np.random.normal(0, 0.02))) for _ in range(252)]
        actual_losses = [abs(r) for r in historical_returns if r < 0]
        
        with patch.object(risk_service, '_get_historical_returns') as mock_returns:
            mock_returns.return_value = historical_returns
            
            # 计算VaR
            var_result = await risk_service.calculate_var(portfolio_id, confidence=0.95)
            
            # 验证VaR准确性：实际损失超过VaR的频率应该接近5%
            violations = len([loss for loss in actual_losses if loss > var_result.var_amount])
            violation_rate = violations / len(actual_losses) if actual_losses else 0
            
            # VaR应该是一个合理的风险度量（违约率在3-7%之间）
            assert 0.03 <= violation_rate <= 0.07, f"VaR准确性测试失败，违约率: {violation_rate:.1%}"
    
    
    # === 风险归因分析测试 ===
    
    async def test_risk_attribution_analysis(self, risk_service, test_data_generator):
        """测试风险归因分析"""
        portfolio_id = str(uuid.uuid4())
        positions = test_data_generator.generate_portfolio_positions(count=5)
        
        with patch.object(risk_service, '_get_portfolio_positions') as mock_positions:
            mock_positions.return_value = positions
            
            attribution = await risk_service.analyze_risk_attribution(portfolio_id)
            
            assert 'total_risk' in attribution
            assert 'systematic_risk' in attribution
            assert 'idiosyncratic_risk' in attribution
            assert 'factor_contributions' in attribution
            
            # 系统性风险 + 特质风险 ≈ 总风险
            systematic = attribution['systematic_risk']
            idiosyncratic = attribution['idiosyncratic_risk']
            total = attribution['total_risk']
            
            AssertionExtensions.assert_decimal_close(
                systematic + idiosyncratic,
                total,
                total * Decimal('0.05')  # 5%容差
            )
    
    
    # === 性能测试 ===
    
    @pytest.mark.performance
    async def test_var_calculation_performance(self, risk_service, performance_benchmark):
        """测试VaR计算性能"""
        portfolio_id = str(uuid.uuid4())
        
        # 模拟大型组合（100只股票）
        large_portfolio_returns = np.random.multivariate_normal(
            mean=np.zeros(100),
            cov=np.eye(100) * 0.02,  # 2%波动率
            size=1000  # 1000天历史数据
        )
        
        with patch.object(risk_service, '_get_portfolio_returns_matrix') as mock_returns:
            mock_returns.return_value = large_portfolio_returns
            
            start_time = time.perf_counter()
            
            result = await risk_service.calculate_var(
                portfolio_id=portfolio_id,
                method='historical',
                confidence=0.95
            )
            
            end_time = time.perf_counter()
            duration = end_time - start_time
            
            # 记录性能基准
            performance_benchmark.record_benchmark("large_portfolio_var", duration, 1)
            
            # VaR计算应该在2秒内完成
            AssertionExtensions.assert_performance_within_bounds(
                duration * 1000, 2000.0, "大型组合VaR计算"
            )
            
            assert result.var_amount > 0
    
    
    @pytest.mark.performance
    async def test_real_time_monitoring_performance(self, risk_service):
        """测试实时监控性能"""
        # 模拟监控100个组合
        portfolio_count = 100
        portfolio_ids = [str(uuid.uuid4()) for _ in range(portfolio_count)]
        
        async def monitor_single_portfolio(portfolio_id):
            return await risk_service._monitor_portfolio_risk(portfolio_id)
        
        start_time = time.perf_counter()
        
        # 并行监控所有组合
        tasks = [monitor_single_portfolio(pid) for pid in portfolio_ids]
        await asyncio.gather(*tasks)
        
        end_time = time.perf_counter()
        total_duration = end_time - start_time
        
        # 性能验证：100个组合监控应该在5秒内完成
        AssertionExtensions.assert_performance_within_bounds(
            total_duration * 1000, 5000.0, "100组合实时监控"
        )
    
    
    # === 风险模型验证测试 ===
    
    async def test_var_model_backtesting(self, risk_service):
        """测试VaR模型回测验证"""
        portfolio_id = str(uuid.uuid4())
        
        # 模拟历史VaR预测和实际收益
        var_predictions = [Decimal('10000.00')] * 100  # 100天VaR预测
        actual_returns = [
            Decimal(str(np.random.normal(0, 0.02))) * Decimal('1000000')  # 实际收益
            for _ in range(100)
        ]
        
        with patch.object(risk_service, '_get_historical_var_predictions') as mock_var:
            mock_var.return_value = var_predictions
            
            with patch.object(risk_service, '_get_actual_portfolio_returns') as mock_returns:
                mock_returns.return_value = actual_returns
                
                backtest_result = await risk_service.backtest_var_model(
                    portfolio_id=portfolio_id,
                    start_date=datetime.now() - timedelta(days=100),
                    end_date=datetime.now()
                )
                
                assert 'violation_rate' in backtest_result
                assert 'kupiec_test_result' in backtest_result
                assert 'christoffersen_test_result' in backtest_result
                
                # 违约率应该接近理论值（5% for 95% confidence）
                violation_rate = backtest_result['violation_rate']
                assert 0.02 <= violation_rate <= 0.08, f"VaR模型违约率异常: {violation_rate:.1%}"


@pytest.mark.integration
class TestRiskServiceIntegration:
    """RiskService集成测试"""
    
    async def test_trading_service_integration(self, risk_service, mock_trading_service):
        """测试与交易服务的集成"""
        risk_service._trading_service = mock_trading_service
        
        portfolio_id = str(uuid.uuid4())
        
        # 风险检查应该获取当前持仓
        await risk_service._update_position_risks(portfolio_id)
        
        mock_trading_service.get_positions.assert_called_once()
    
    
    async def test_portfolio_service_integration(self, risk_service, mock_portfolio_service):
        """测试与组合服务的集成"""
        risk_service._portfolio_service = mock_portfolio_service
        
        portfolio_id = str(uuid.uuid4())
        
        # 风险计算需要组合信息
        await risk_service._get_portfolio_context(portfolio_id)
        
        mock_portfolio_service.get_portfolio.assert_called_with(portfolio_id)
    
    
    async def test_notification_service_integration(self, risk_service, mock_notification_service):
        """测试与通知服务的集成"""
        risk_service._notification_service = mock_notification_service
        
        # 触发高风险告警
        alert_data = {
            'alert_type': 'VAR_LIMIT_EXCEEDED',
            'portfolio_id': str(uuid.uuid4()),
            'severity': 'HIGH',
            'message': '组合VaR超出限制50%'
        }
        
        await risk_service._send_risk_alert(alert_data)
        
        mock_notification_service.send_alert.assert_called_once()
        
        # 验证告警内容
        call_args = mock_notification_service.send_alert.call_args[0][0]
        assert call_args['alert_type'] == 'VAR_LIMIT_EXCEEDED'
        assert call_args['severity'] == 'HIGH'


@pytest.mark.slow
class TestRiskServiceAdvanced:
    """RiskService高级功能测试"""
    
    async def test_monte_carlo_convergence(self, risk_service):
        """测试蒙特卡罗收敛性"""
        portfolio_id = str(uuid.uuid4())
        
        # 测试不同模拟次数的VaR收敛性
        simulation_counts = [1000, 5000, 10000, 50000]
        var_results = []
        
        for sim_count in simulation_counts:
            with patch.object(risk_service, '_get_simulation_count') as mock_count:
                mock_count.return_value = sim_count
                
                result = await risk_service.calculate_var(
                    portfolio_id=portfolio_id,
                    method='monte_carlo',
                    confidence=0.95
                )
                
                var_results.append(result.var_amount)
        
        # 验证收敛性：更多模拟次数应该产生更稳定的结果
        # 最后两个结果的差异应该小于5%
        diff_pct = abs(var_results[-1] - var_results[-2]) / var_results[-1]
        assert diff_pct < 0.05, f"蒙特卡罗VaR收敛性不足: {diff_pct:.1%}"
    
    
    async def test_extreme_value_theory_integration(self, risk_service):
        """测试极值理论集成"""
        portfolio_id = str(uuid.uuid4())
        
        # 模拟包含极端事件的收益分布
        returns = []
        for _ in range(1000):
            if random.random() < 0.01:  # 1%概率极端事件
                returns.append(Decimal(str(np.random.normal(-0.15, 0.05))))  # 极端损失
            else:
                returns.append(Decimal(str(np.random.normal(0.001, 0.02))))  # 正常收益
        
        with patch.object(risk_service, '_get_historical_returns') as mock_returns:
            mock_returns.return_value = returns
            
            # 使用极值理论计算尾部风险
            tail_risk = await risk_service.calculate_tail_risk(
                portfolio_id=portfolio_id,
                method='evt',  # Extreme Value Theory
                threshold_percentile=0.95
            )
            
            assert 'tail_var' in tail_risk
            assert 'tail_expected_shortfall' in tail_risk
            assert 'extreme_event_probability' in tail_risk
            
            # 尾部VaR应该显著大于常规VaR
            assert tail_risk['tail_var'] > Decimal('50000.00')  # 应该捕捉极端风险
    
    
    async def test_correlation_risk_analysis(self, risk_service):
        """测试相关性风险分析"""
        portfolio_id = str(uuid.uuid4())
        
        # 模拟股票间相关性矩阵
        correlation_matrix = np.array([
            [1.00, 0.75, 0.60, 0.45],  # 高相关性组合
            [0.75, 1.00, 0.80, 0.55],
            [0.60, 0.80, 1.00, 0.40],
            [0.45, 0.55, 0.40, 1.00]
        ])
        
        symbols = ['000001.SZ', '000002.SZ', '600036.SH', '600519.SH']
        
        with patch.object(risk_service, '_get_correlation_matrix') as mock_corr:
            mock_corr.return_value = correlation_matrix
            
            with patch.object(risk_service, '_get_portfolio_symbols') as mock_symbols:
                mock_symbols.return_value = symbols
                
                correlation_risk = await risk_service.analyze_correlation_risk(portfolio_id)
                
                assert 'average_correlation' in correlation_risk
                assert 'max_correlation' in correlation_risk
                assert 'correlation_clusters' in correlation_risk
                
                # 高相关性应该被识别
                assert correlation_risk['max_correlation'] >= 0.75
                assert len(correlation_risk['correlation_clusters']) > 0