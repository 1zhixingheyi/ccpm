"""
TradingService 单元测试

测试交易服务的核心功能：
1. 订单生命周期管理
2. 风险控制集成验证
3. 订单执行和状态管理
4. 并发安全和竞争条件
5. 异常处理和恢复机制

Author: Claude-06 (Service Layer Developer)
Created: 2025-08-28
Version: v1.0
Coverage Target: 98% (交易安全关键)
"""

import pytest
import asyncio
import time
from unittest.mock import AsyncMock, patch
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Any, List
import uuid

# 导入被测试的服务
from trading_service.services.trading_service import TradingService
from trading_service.models.trading_models import Order, OrderStatus, OrderType, TradingSide
from base.models.service_models import ServiceRequest, ServiceResponse, ErrorResponse

# 导入测试工具
from tests.utils.test_helpers import (
    AsyncTestHelper,
    PerformanceBenchmark,
    ConcurrencyTester,
    AssertionExtensions
)
from tests.utils.mock_services import MockTradingAdapter


@pytest.mark.unit
class TestTradingService:
    """TradingService核心功能测试"""
    
    @pytest.fixture
    async def trading_service(self, test_config, mock_redis_cache, mock_database):
        """创建TradingService实例"""
        service = TradingService(config=test_config)
        service._cache = mock_redis_cache
        service._database = mock_database
        service._trading_adapter = MockTradingAdapter()
        yield service
        await service.shutdown()
    
    
    # === 订单管理测试 ===
    
    async def test_place_order_success(self, trading_service, sample_order_data):
        """测试成功下单"""
        # 模拟风险检查通过
        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
            mock_risk.return_value = True
            
            result = await trading_service.place_order(sample_order_data)
            
            assert result is not None
            assert 'order_id' in result
            assert result['status'] == 'ACCEPTED'
            
            # 验证风险检查被调用
            mock_risk.assert_called_once()
    
    
    async def test_place_order_risk_rejection(self, trading_service, sample_order_data):
        """测试风险控制拒绝订单"""
        # 模拟风险检查失败
        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
            mock_risk.return_value = False
            
            with pytest.raises(Exception) as exc_info:
                await trading_service.place_order(sample_order_data)
            
            assert "风险" in str(exc_info.value)
    
    
    async def test_place_order_insufficient_funds(self, trading_service):
        """测试资金不足订单"""
        # 大额订单数据
        large_order = {
            'portfolio_id': str(uuid.uuid4()),
            'symbol': '000001.SZ',
            'order_type': 'LIMIT',
            'side': 'BUY',
            'quantity': 1000000,  # 100万股
            'price': Decimal('100.00')  # 1亿资金需求
        }
        
        with patch.object(trading_service, '_check_available_funds') as mock_funds:
            mock_funds.return_value = False
            
            with pytest.raises(Exception) as exc_info:
                await trading_service.place_order(large_order)
            
            assert "资金不足" in str(exc_info.value)
    
    
    async def test_cancel_order_success(self, trading_service, sample_order_data):
        """测试成功撤单"""
        # 先下单
        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
            mock_risk.return_value = True
            
            order_result = await trading_service.place_order(sample_order_data)
            order_id = order_result['order_id']
            
            # 撤单
            cancel_result = await trading_service.cancel_order(order_id)
            
            assert cancel_result == True
            
            # 验证订单状态
            status = await trading_service.get_order_status(order_id)
            assert status['status'] in ['CANCELLED', 'CANCELLING']
    
    
    async def test_cancel_filled_order(self, trading_service, sample_order_data):
        """测试撤销已成交订单"""
        # 先下单并模拟成交
        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
            mock_risk.return_value = True
            
            order_result = await trading_service.place_order(sample_order_data)
            order_id = order_result['order_id']
            
            # 模拟订单已成交
            with patch.object(trading_service._trading_adapter, 'get_order_status') as mock_status:
                mock_status.return_value = {'status': 'FILLED'}
                
                # 尝试撤销已成交订单应该失败
                with pytest.raises(Exception) as exc_info:
                    await trading_service.cancel_order(order_id)
                
                assert "已成交" in str(exc_info.value) or "无法撤销" in str(exc_info.value)
    
    
    # === 订单生命周期测试 ===
    
    async def test_order_lifecycle_monitoring(self, trading_service, sample_order_data):
        """测试订单生命周期监控"""
        order_status_updates = []
        
        # 订阅订单状态更新
        async def status_handler(data):
            order_status_updates.append(data)
        
        await trading_service.subscribe_order_updates(status_handler)
        
        # 下单
        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
            mock_risk.return_value = True
            
            order_result = await trading_service.place_order(sample_order_data)
            order_id = order_result['order_id']
            
            # 等待状态更新
            await AsyncTestHelper.wait_for_condition(
                lambda: len(order_status_updates) > 0,
                timeout=3.0
            )
            
            assert len(order_status_updates) > 0
            assert order_status_updates[0]['order_id'] == order_id
    
    
    async def test_batch_order_processing(self, trading_service):
        """测试批量订单处理"""
        # 创建多个订单
        orders = []
        for i in range(5):
            orders.append({
                'portfolio_id': str(uuid.uuid4()),
                'symbol': f'00000{i+1}.SZ',
                'order_type': 'LIMIT',
                'side': 'BUY',
                'quantity': 1000,
                'price': Decimal('10.20')
            })
        
        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
            mock_risk.return_value = True
            
            results = await trading_service.batch_place_orders(orders)
            
            assert len(results) == 5
            assert all('order_id' in result for result in results)
            assert all(result['status'] == 'ACCEPTED' for result in results)
    
    
    # === 风险控制集成测试 ===
    
    async def test_position_limit_enforcement(self, trading_service):
        """测试持仓限制执行"""
        # 创建接近限制的订单
        large_position_order = {
            'portfolio_id': str(uuid.uuid4()),
            'symbol': '000001.SZ',
            'order_type': 'LIMIT',
            'side': 'BUY',
            'quantity': 100000,  # 大仓位
            'price': Decimal('10.20')
        }
        
        with patch.object(trading_service, '_check_position_limits') as mock_limit:
            mock_limit.return_value = False  # 超出持仓限制
            
            with pytest.raises(Exception) as exc_info:
                await trading_service.place_order(large_position_order)
            
            assert "持仓限制" in str(exc_info.value)
    
    
    async def test_daily_loss_limit_enforcement(self, trading_service, sample_order_data):
        """测试日亏损限制执行"""
        # 模拟当日已有较大亏损
        with patch.object(trading_service, '_get_daily_pnl') as mock_pnl:
            mock_pnl.return_value = Decimal('-50000.00')  # 已亏损5万
            
            with patch.object(trading_service, '_check_daily_loss_limit') as mock_limit:
                mock_limit.return_value = False  # 超出日亏损限制
                
                with pytest.raises(Exception) as exc_info:
                    await trading_service.place_order(sample_order_data)
                
                assert "日亏损限制" in str(exc_info.value)
    
    
    async def test_market_impact_assessment(self, trading_service):
        """测试市场冲击评估"""
        # 大单订单
        large_order = {
            'portfolio_id': str(uuid.uuid4()),
            'symbol': '000001.SZ',
            'order_type': 'MARKET',
            'side': 'BUY',
            'quantity': 50000,  # 大单
            'price': None  # 市价单
        }
        
        with patch.object(trading_service, '_calculate_market_impact') as mock_impact:
            mock_impact.return_value = {
                'estimated_impact': Decimal('0.005'),  # 0.5%冲击
                'execution_strategy': 'TWAP',  # 建议TWAP执行
                'recommended_slices': 10
            }
            
            with patch.object(trading_service, '_check_risk_limits') as mock_risk:
                mock_risk.return_value = True
                
                result = await trading_service.place_order(large_order)
                
                # 大单应该被分解执行
                assert 'execution_strategy' in result
                assert result['execution_strategy'] == 'TWAP'
                mock_impact.assert_called_once()
    
    
    # === 并发安全测试 ===
    
    async def test_concurrent_order_processing(self, trading_service, concurrency_test_helper):
        """测试并发订单处理安全性"""
        # 创建多个订单（相同股票，测试资金锁定）
        symbol = '000001.SZ'
        portfolio_id = str(uuid.uuid4())
        
        async def place_concurrent_order():
            order_data = {
                'portfolio_id': portfolio_id,
                'symbol': symbol,
                'order_type': 'LIMIT',
                'side': 'BUY',
                'quantity': 1000,
                'price': Decimal('10.20')
            }
            
            with patch.object(trading_service, '_check_risk_limits') as mock_risk:
                mock_risk.return_value = True
                return await trading_service.place_order(order_data)
        
        # 50个并发订单
        operations = [place_concurrent_order for _ in range(50)]
        results = await concurrency_test_helper.run_concurrent_operations(operations)
        
        analysis = concurrency_test_helper.analyze_concurrency_results(results)
        
        # 验证并发安全（可能部分订单因为资金不足被拒绝）
        assert analysis['total_operations'] == 50
        assert analysis['success_rate'] >= 0.8, "并发订单处理成功率过低"
    
    
    async def test_fund_locking_race_condition(self, trading_service):
        """测试资金锁定竞争条件"""
        portfolio_id = str(uuid.uuid4())
        available_funds = Decimal('100000.00')  # 10万可用资金
        
        # 两个几乎同时的大额订单
        order1 = {
            'portfolio_id': portfolio_id,
            'symbol': '000001.SZ',
            'order_type': 'LIMIT',
            'side': 'BUY',
            'quantity': 8000,  # 需要8万多资金
            'price': Decimal('10.20')
        }
        
        order2 = {
            'portfolio_id': portfolio_id,
            'symbol': '000002.SZ',
            'order_type': 'LIMIT',
            'side': 'BUY',
            'quantity': 8000,  # 需要8万多资金
            'price': Decimal('10.50')
        }
        
        with patch.object(trading_service, '_get_available_funds') as mock_funds:
            mock_funds.return_value = available_funds
            
            # 并发下单
            task1 = asyncio.create_task(trading_service.place_order(order1))
            task2 = asyncio.create_task(trading_service.place_order(order2))
            
            results = await asyncio.gather(task1, task2, return_exceptions=True)
            
            # 应该只有一个成功（资金不足以支持两个订单）
            successful_orders = sum(1 for r in results if isinstance(r, dict) and 'order_id' in r)
            failed_orders = len(results) - successful_orders
            
            assert successful_orders == 1, "资金锁定机制失效"
            assert failed_orders == 1, "应该有一个订单因资金不足失败"
    
    
    # === 订单状态管理测试 ===
    
    async def test_order_status_tracking(self, trading_service, sample_order_data):
        """测试订单状态跟踪"""
        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
            mock_risk.return_value = True
            
            # 下单
            order_result = await trading_service.place_order(sample_order_data)
            order_id = order_result['order_id']
            
            # 检查初始状态
            status = await trading_service.get_order_status(order_id)
            assert status['status'] == 'ACCEPTED'
            
            # 模拟状态更新
            await trading_service._update_order_status(order_id, 'PARTIAL_FILLED')
            status = await trading_service.get_order_status(order_id)
            assert status['status'] == 'PARTIAL_FILLED'
            
            # 最终成交
            await trading_service._update_order_status(order_id, 'FILLED')
            status = await trading_service.get_order_status(order_id)
            assert status['status'] == 'FILLED'
    
    
    async def test_order_expiration(self, trading_service, sample_order_data):
        """测试订单过期处理"""
        # 设置短期过期时间
        sample_order_data['expiration_time'] = datetime.now() + timedelta(seconds=1)
        
        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
            mock_risk.return_value = True
            
            order_result = await trading_service.place_order(sample_order_data)
            order_id = order_result['order_id']
            
            # 等待过期
            await asyncio.sleep(2)
            
            # 检查订单是否被自动撤销
            status = await trading_service.get_order_status(order_id)
            assert status['status'] == 'EXPIRED'
    
    
    # === 算法交易测试 ===
    
    async def test_twap_algorithm_execution(self, trading_service):
        """测试TWAP算法执行"""
        # 大单分解为TWAP执行
        large_order = {
            'portfolio_id': str(uuid.uuid4()),
            'symbol': '000001.SZ',
            'order_type': 'TWAP',
            'side': 'BUY',
            'quantity': 10000,
            'time_window_minutes': 30,
            'slice_count': 10
        }
        
        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
            mock_risk.return_value = True
            
            result = await trading_service.place_algorithmic_order(large_order)
            
            assert result['algorithm_type'] == 'TWAP'
            assert result['slice_count'] == 10
            assert 'child_orders' in result
            assert len(result['child_orders']) == 10
    
    
    async def test_vwap_algorithm_execution(self, trading_service):
        """测试VWAP算法执行"""
        vwap_order = {
            'portfolio_id': str(uuid.uuid4()),
            'symbol': '600519.SH',
            'order_type': 'VWAP',
            'side': 'SELL',
            'quantity': 5000,
            'participation_rate': 0.2  # 20%参与率
        }
        
        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
            mock_risk.return_value = True
            
            with patch.object(trading_service, '_get_historical_volume_profile') as mock_volume:
                mock_volume.return_value = [100000, 150000, 120000]  # 历史成交量分布
                
                result = await trading_service.place_algorithmic_order(vwap_order)
                
                assert result['algorithm_type'] == 'VWAP'
                assert 'participation_rate' in result
                assert result['participation_rate'] == 0.2
    
    
    # === 异常处理测试 ===
    
    async def test_broker_connection_failure(self, trading_service, sample_order_data):
        """测试券商连接失败处理"""
        with patch.object(trading_service._trading_adapter, 'place_order') as mock_place:
            mock_place.side_effect = Exception("券商连接超时")
            
            with patch.object(trading_service, '_check_risk_limits') as mock_risk:
                mock_risk.return_value = True
                
                with pytest.raises(Exception) as exc_info:
                    await trading_service.place_order(sample_order_data)
                
                assert "连接" in str(exc_info.value)
    
    
    async def test_order_retry_mechanism(self, trading_service, sample_order_data):
        """测试订单重试机制"""
        retry_count = 0
        
        def place_order_with_retry(order_data):
            nonlocal retry_count
            retry_count += 1
            if retry_count <= 2:  # 前两次失败
                raise Exception("临时网络故障")
            return {
                'order_id': str(uuid.uuid4()),
                'status': 'ACCEPTED'
            }
        
        with patch.object(trading_service._trading_adapter, 'place_order') as mock_place:
            mock_place.side_effect = place_order_with_retry
            
            with patch.object(trading_service, '_check_risk_limits') as mock_risk:
                mock_risk.return_value = True
                
                result = await trading_service.place_order(sample_order_data)
                
                assert result is not None
                assert retry_count == 3  # 验证重试了3次
    
    
    # === 持仓管理测试 ===
    
    async def test_position_calculation(self, trading_service):
        """测试持仓计算"""
        portfolio_id = str(uuid.uuid4())
        
        # 模拟一系列交易
        trades = [
            {'symbol': '000001.SZ', 'side': 'BUY', 'quantity': 1000, 'price': Decimal('10.00')},
            {'symbol': '000001.SZ', 'side': 'BUY', 'quantity': 500, 'price': Decimal('10.50')},
            {'symbol': '000001.SZ', 'side': 'SELL', 'quantity': 300, 'price': Decimal('10.80')}
        ]
        
        with patch.object(trading_service, '_get_trade_history') as mock_trades:
            mock_trades.return_value = trades
            
            position = await trading_service.calculate_position(portfolio_id, '000001.SZ')
            
            # 验证持仓计算
            assert position['symbol'] == '000001.SZ'
            assert position['quantity'] == 1200  # 1000 + 500 - 300
            
            # 验证均价计算
            expected_avg_cost = (Decimal('10.00') * 1000 + Decimal('10.50') * 500) / 1500
            AssertionExtensions.assert_decimal_close(
                position['avg_cost'], 
                expected_avg_cost, 
                Decimal('0.01')
            )
    
    
    async def test_portfolio_exposure_calculation(self, trading_service):
        """测试组合风险敞口计算"""
        portfolio_id = str(uuid.uuid4())
        
        # 模拟组合持仓
        positions = [
            {'symbol': '000001.SZ', 'quantity': 1000, 'market_value': Decimal('102000')},
            {'symbol': '600519.SH', 'quantity': 100, 'market_value': Decimal('180000')},
            {'symbol': '000858.SZ', 'quantity': 2000, 'market_value': Decimal('86000')}
        ]
        
        with patch.object(trading_service, '_get_portfolio_positions') as mock_positions:
            mock_positions.return_value = positions
            
            exposure = await trading_service.calculate_portfolio_exposure(portfolio_id)
            
            assert 'total_market_value' in exposure
            assert 'sector_exposure' in exposure
            assert 'single_stock_exposure' in exposure
            
            # 验证总市值
            expected_total = sum(pos['market_value'] for pos in positions)
            AssertionExtensions.assert_decimal_close(
                exposure['total_market_value'],
                expected_total,
                Decimal('1.00')
            )
    
    
    # === 性能测试 ===
    
    @pytest.mark.performance
    async def test_order_processing_performance(self, trading_service, performance_benchmark):
        """测试订单处理性能"""
        order_count = 100
        
        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
            mock_risk.return_value = True
            
            # 创建订单列表
            orders = []
            for i in range(order_count):
                orders.append({
                    'portfolio_id': str(uuid.uuid4()),
                    'symbol': f'00000{(i%10)+1}.SZ',
                    'order_type': 'LIMIT',
                    'side': 'BUY',
                    'quantity': 1000,
                    'price': Decimal('10.20')
                })
            
            start_time = time.perf_counter()
            
            # 批量处理订单
            results = await trading_service.batch_place_orders(orders)
            
            end_time = time.perf_counter()
            total_duration = end_time - start_time
            
            # 记录性能
            performance_benchmark.record_benchmark("batch_order_processing", total_duration, order_count)
            
            # 验证性能（< 5ms per order）
            avg_per_order = (total_duration / order_count) * 1000
            AssertionExtensions.assert_performance_within_bounds(
                avg_per_order, 5.0, "订单处理"
            )
            
            assert len(results) == order_count
    
    
    @pytest.mark.performance 
    async def test_position_calculation_performance(self, trading_service):
        """测试持仓计算性能"""
        portfolio_id = str(uuid.uuid4())
        
        # 模拟大量交易历史
        large_trade_history = []
        for i in range(1000):
            large_trade_history.append({
                'symbol': f'00000{(i%100)+1}.SZ',
                'side': 'BUY' if i % 2 == 0 else 'SELL',
                'quantity': random.randint(100, 2000),
                'price': Decimal(str(10.0 + random.uniform(-1, 1))),
                'timestamp': datetime.now() - timedelta(minutes=i)
            })
        
        with patch.object(trading_service, '_get_trade_history') as mock_trades:
            mock_trades.return_value = large_trade_history
            
            start_time = time.perf_counter()
            
            # 计算所有股票持仓
            symbols = list(set(trade['symbol'] for trade in large_trade_history))
            positions = await trading_service.batch_calculate_positions(portfolio_id, symbols)
            
            end_time = time.perf_counter()
            duration_ms = (end_time - start_time) * 1000
            
            # 性能验证 (< 100ms for 100 symbols)
            AssertionExtensions.assert_performance_within_bounds(
                duration_ms, 100.0, "批量持仓计算"
            )
            
            assert len(positions) == len(symbols)
    
    
    # === 实时监控测试 ===
    
    async def test_real_time_pnl_calculation(self, trading_service):
        """测试实时盈亏计算"""
        portfolio_id = str(uuid.uuid4())
        
        # 模拟持仓和实时价格
        positions = [
            {
                'symbol': '000001.SZ',
                'quantity': 1000,
                'avg_cost': Decimal('10.00')
            }
        ]
        
        real_time_prices = {
            '000001.SZ': Decimal('10.50')  # 上涨5%
        }
        
        with patch.object(trading_service, '_get_portfolio_positions') as mock_positions:
            mock_positions.return_value = positions
            
            with patch.object(trading_service, '_get_real_time_prices') as mock_prices:
                mock_prices.return_value = real_time_prices
                
                pnl = await trading_service.calculate_real_time_pnl(portfolio_id)
                
                # 验证盈亏计算
                expected_unrealized_pnl = (Decimal('10.50') - Decimal('10.00')) * 1000
                AssertionExtensions.assert_decimal_close(
                    pnl['unrealized_pnl'],
                    expected_unrealized_pnl,
                    Decimal('1.00')
                )
                
                assert pnl['total_return_rate'] > 0  # 应该是正收益
    
    
    async def test_risk_alert_integration(self, trading_service):
        """测试风险告警集成"""
        portfolio_id = str(uuid.uuid4())
        alerts_received = []
        
        async def alert_handler(alert_data):
            alerts_received.append(alert_data)
        
        # 订阅风险告警
        await trading_service.subscribe_risk_alerts(alert_handler)
        
        # 模拟触发风险告警的情况
        with patch.object(trading_service, '_check_risk_thresholds') as mock_check:
            mock_check.return_value = {
                'risk_exceeded': True,
                'exceeded_limits': ['daily_loss_limit'],
                'current_loss': Decimal('-60000.00')  # 超过5万日亏损限制
            }
            
            await trading_service._monitor_portfolio_risk(portfolio_id)
            
            # 等待告警
            await AsyncTestHelper.wait_for_condition(
                lambda: len(alerts_received) > 0,
                timeout=2.0
            )
            
            assert len(alerts_received) > 0
            assert alerts_received[0]['alert_type'] == 'RISK_LIMIT_EXCEEDED'


@pytest.mark.integration
class TestTradingServiceIntegration:
    """TradingService集成测试"""
    
    async def test_market_data_integration(self, trading_service, mock_market_data_service):
        """测试市场数据服务集成"""
        # 配置市场数据服务
        trading_service._market_data_service = mock_market_data_service
        
        symbol = '000001.SZ'
        
        # 获取最新价格用于订单处理
        latest_price = await trading_service._get_latest_price(symbol)
        
        assert latest_price is not None
        mock_market_data_service.get_real_time_data.assert_called_with(symbol)
    
    
    async def test_risk_service_integration(self, trading_service, mock_risk_service):
        """测试风险服务集成"""
        trading_service._risk_service = mock_risk_service
        
        order_data = {
            'portfolio_id': str(uuid.uuid4()),
            'symbol': '000001.SZ',
            'side': 'BUY',
            'quantity': 1000,
            'price': Decimal('10.20')
        }
        
        # 风险检查应该调用风险服务
        result = await trading_service._perform_risk_check(order_data)
        
        assert result is not None
        mock_risk_service.check_risk_limits.assert_called_once()
    
    
    async def test_portfolio_service_integration(self, trading_service, mock_portfolio_service):
        """测试组合服务集成"""
        trading_service._portfolio_service = mock_portfolio_service
        
        portfolio_id = str(uuid.uuid4())
        
        # 获取组合信息用于资金检查
        portfolio_info = await trading_service._get_portfolio_info(portfolio_id)
        
        assert portfolio_info is not None
        mock_portfolio_service.get_portfolio.assert_called_with(portfolio_id)


@pytest.mark.performance
class TestTradingServicePerformance:
    """TradingService性能测试"""
    
    async def test_high_frequency_trading_simulation(self, trading_service, performance_benchmark):
        """测试高频交易性能模拟"""
        orders_per_second = 100
        duration_seconds = 10
        total_orders = orders_per_second * duration_seconds
        
        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
            mock_risk.return_value = True
            
            start_time = time.perf_counter()
            
            # 模拟高频交易
            tasks = []
            for i in range(total_orders):
                order_data = {
                    'portfolio_id': str(uuid.uuid4()),
                    'symbol': f'00000{(i%10)+1}.SZ',
                    'order_type': 'LIMIT',
                    'side': 'BUY' if i % 2 == 0 else 'SELL',
                    'quantity': 100,
                    'price': Decimal('10.20')
                }
                tasks.append(trading_service.place_order(order_data))
                
                # 控制发送频率
                if (i + 1) % orders_per_second == 0:
                    await asyncio.gather(*tasks)
                    tasks = []
                    await asyncio.sleep(1)  # 等待1秒
            
            # 处理剩余订单
            if tasks:
                await asyncio.gather(*tasks)
            
            end_time = time.perf_counter()
            actual_duration = end_time - start_time
            
            # 记录性能
            performance_benchmark.record_benchmark("high_frequency_trading", actual_duration, total_orders)
            
            # 验证性能目标
            achieved_ops = total_orders / actual_duration
            assert achieved_ops >= 80, f"高频交易性能不达标: {achieved_ops:.0f} OPS < 80 OPS"
    
    
    async def test_order_book_update_performance(self, trading_service):
        """测试订单簿更新性能"""
        # 模拟频繁的订单簿更新
        order_book_updates = []
        for i in range(1000):
            order_book_updates.append({
                'symbol': '000001.SZ',
                'bid_price': Decimal('10.19'),
                'ask_price': Decimal('10.21'),
                'bid_volume': random.randint(1000, 5000),
                'ask_volume': random.randint(1000, 5000),
                'timestamp': datetime.now()
            })
        
        start_time = time.perf_counter()
        
        # 批量处理订单簿更新
        await trading_service.batch_process_order_book_updates(order_book_updates)
        
        end_time = time.perf_counter()
        duration_ms = (end_time - start_time) * 1000
        
        # 验证处理性能 (< 50ms for 1000 updates)
        AssertionExtensions.assert_performance_within_bounds(
            duration_ms, 50.0, "订单簿更新处理"
        )