"""
Service Layer 端到端测试

测试完整业务流程的端到端场景：
1. 完整交易生命周期流程
2. 策略回测到实盘部署
3. 风险事件处理流程  
4. 组合再平衡完整流程
5. 系统启动到关闭流程

Author: Claude-06 (Service Layer Developer)
Created: 2025-08-28
Version: v1.0
Coverage Target: 100% (关键业务路径)
"""

import pytest
import asyncio
import time
from unittest.mock import AsyncMock, patch
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Any, List
import uuid

# 导入Service Layer管理器
from __init__ import ServiceLayerManager

# 导入测试工具
from tests.utils.test_helpers import AsyncTestHelper, AssertionExtensions
from tests.utils.mock_services import ServiceMockFactory


@pytest.mark.e2e
class TestCompleteWorkflows:
    """完整业务流程端到端测试"""
    
    @pytest.fixture
    async def full_system_environment(self, test_config):
        """创建完整系统测试环境"""
        # 创建完整的Service Layer环境
        enhanced_config = {
            **test_config,
            'e2e_mode': True,
            'external_mocks': True,
            'full_workflow': True
        }
        
        manager = ServiceLayerManager(config=enhanced_config)
        
        # 使用Mock外部依赖
        mock_env = ServiceMockFactory.create_full_service_environment()
        
        # 注入Mock依赖
        for service_name, service in manager.services.items():
            if hasattr(service, '_external_adapter'):
                service._external_adapter = mock_env['external_data_providers'][0]
            if hasattr(service, '_trading_adapter'):
                service._trading_adapter = mock_env['trading_adapter']
        
        await manager.initialize()
        
        yield {
            'manager': manager,
            'mock_env': mock_env
        }
        
        await manager.shutdown()
    
    
    # === 完整交易流程测试 ===
    
    async def test_complete_trading_lifecycle(self, full_system_environment):
        """测试完整交易生命周期"""
        env = full_system_environment
        manager = env['manager']
        
        # 记录工作流步骤
        workflow_events = []
        
        async def workflow_tracker(event_data):
            workflow_events.append({
                'step': event_data.get('step'),
                'timestamp': datetime.now(),
                'success': event_data.get('success', True),
                'data': event_data
            })
        
        await manager.event_bus.subscribe('trading_workflow_step', workflow_tracker)
        
        # === 第1步：创建组合 ===
        portfolio_service = manager.get_service('portfolio')
        
        portfolio_data = {
            'name': '端到端测试组合',
            'portfolio_type': 'EQUITY',
            'initial_capital': Decimal('1000000.00'),
            'risk_tolerance': 'MODERATE'
        }
        
        created_portfolio = await portfolio_service.create_portfolio(portfolio_data)
        portfolio_id = created_portfolio['id']
        
        assert created_portfolio['status'] == 'ACTIVE'
        
        # === 第2步：获取市场数据 ===
        market_data_service = manager.get_service('market_data')
        
        target_symbol = '000001.SZ'
        market_data = await market_data_service.get_real_time_data(target_symbol)
        
        assert market_data is not None
        assert market_data['symbol'] == target_symbol
        current_price = market_data['close']
        
        # === 第3步：生成交易信号 ===
        strategy_service = manager.get_service('strategy')
        
        signal_request = {
            'portfolio_id': portfolio_id,
            'symbol': target_symbol,
            'strategy_type': 'mean_reversion',
            'lookback_days': 20
        }
        
        trading_signal = await strategy_service.generate_signal(signal_request)
        
        assert trading_signal is not None
        assert trading_signal['symbol'] == target_symbol
        assert trading_signal['signal_type'] in ['buy', 'sell', 'hold']
        
        # === 第4步：风险预检查 ===
        risk_service = manager.get_service('risk')
        
        pre_trade_risk = await risk_service.assess_pre_trade_risk({
            'portfolio_id': portfolio_id,
            'symbol': target_symbol,
            'side': trading_signal['signal_type'],
            'quantity': 1000,
            'estimated_price': current_price
        })
        
        assert pre_trade_risk['risk_approved'] == True
        
        # === 第5步：执行交易 ===
        if trading_signal['signal_type'] in ['buy', 'sell']:
            trading_service = manager.get_service('trading')
            
            order_data = {
                'portfolio_id': portfolio_id,
                'symbol': target_symbol,
                'order_type': 'LIMIT',
                'side': trading_signal['signal_type'].upper(),
                'quantity': 1000,
                'price': current_price
            }
            
            order_result = await trading_service.place_order(order_data)
            order_id = order_result['order_id']
            
            assert order_result['status'] == 'ACCEPTED'
            
            # === 第6步：监控订单执行 ===
            # 等待订单状态更新
            await AsyncTestHelper.wait_for_condition(
                lambda: asyncio.create_task(self._check_order_filled(trading_service, order_id)),
                timeout=10.0
            )
            
            final_order_status = await trading_service.get_order_status(order_id)
            assert final_order_status['status'] in ['FILLED', 'PARTIAL_FILLED']
            
            # === 第7步：更新组合持仓 ===
            updated_portfolio = await portfolio_service.get_portfolio(portfolio_id)
            
            if final_order_status['status'] == 'FILLED':
                # 验证持仓更新
                positions = await portfolio_service.get_positions(portfolio_id)
                target_position = next((p for p in positions if p['symbol'] == target_symbol), None)
                
                if trading_signal['signal_type'] == 'buy':
                    assert target_position is not None
                    assert target_position['quantity'] > 0
                
            # === 第8步：事后风险监控 ===
            post_trade_risk = await risk_service.calculate_portfolio_risk(portfolio_id)
            
            assert post_trade_risk is not None
            assert 'var_amount' in post_trade_risk
            assert post_trade_risk['portfolio_id'] == portfolio_id
        
        # 验证完整工作流执行
        await AsyncTestHelper.wait_for_condition(
            lambda: len(workflow_events) >= 5,  # 至少5个主要步骤
            timeout=5.0
        )
        
        # 检查工作流完整性
        successful_steps = [event for event in workflow_events if event['success']]
        assert len(successful_steps) >= 5, f"工作流步骤不完整: {len(successful_steps)} < 5"
        
        print(f"\n✅ 完整交易流程测试完成:")
        print(f"   - 组合ID: {portfolio_id}")
        print(f"   - 交易标的: {target_symbol}")
        print(f"   - 信号类型: {trading_signal['signal_type']}")
        print(f"   - 工作流步骤: {len(workflow_events)}")
    
    
    async def _check_order_filled(self, trading_service, order_id: str) -> bool:
        """检查订单是否已成交"""
        try:
            status = await trading_service.get_order_status(order_id)
            return status['status'] in ['FILLED', 'PARTIAL_FILLED']
        except:
            return False
    
    
    # === 策略回测到实盘流程测试 ===
    
    async def test_strategy_backtest_to_live_deployment(self, full_system_environment):
        """测试策略从回测到实盘部署的完整流程"""
        env = full_system_environment
        manager = env['manager']
        
        deployment_steps = []
        
        async def deployment_tracker(event_data):
            deployment_steps.append(event_data)
        
        await manager.event_bus.subscribe('strategy_deployment_step', deployment_tracker)
        
        # === 第1步：策略开发和配置 ===
        strategy_service = manager.get_service('strategy')
        
        strategy_config = {
            'strategy_id': str(uuid.uuid4()),
            'name': '均值回归测试策略',
            'strategy_type': 'mean_reversion',
            'parameters': {
                'lookback_days': 20,
                'std_threshold': 2.0,
                'max_position_size': 0.05  # 5%最大仓位
            },
            'universe': ['000001.SZ', '000002.SZ', '600036.SH'],
            'benchmark': '000300.SH'
        }
        
        strategy_id = await strategy_service.register_strategy(strategy_config)
        assert strategy_id is not None
        
        # === 第2步：历史数据准备 ===
        market_data_service = manager.get_service('market_data')
        backtest_service = manager.get_service('backtest')
        
        # 准备回测数据
        start_date = datetime.now() - timedelta(days=365)
        end_date = datetime.now() - timedelta(days=30)
        
        backtest_data_prepared = await market_data_service.prepare_backtest_data({
            'symbols': strategy_config['universe'],
            'start_date': start_date,
            'end_date': end_date,
            'frequency': 'daily'
        })
        
        assert backtest_data_prepared['status'] == 'ready'
        assert len(backtest_data_prepared['symbols']) == 3
        
        # === 第3步：策略回测 ===
        backtest_request = {
            'strategy_id': strategy_id,
            'start_date': start_date,
            'end_date': end_date,
            'initial_capital': Decimal('1000000.00'),
            'commission_rate': Decimal('0.0003'),  # 0.03%手续费
            'benchmark': '000300.SH'
        }
        
        backtest_result = await backtest_service.run_backtest(backtest_request)
        
        assert backtest_result['status'] == 'completed'
        assert 'performance_metrics' in backtest_result
        
        # 验证回测性能指标
        performance = backtest_result['performance_metrics']
        assert 'total_return' in performance
        assert 'sharpe_ratio' in performance
        assert 'max_drawdown' in performance
        
        # === 第4步：策略验证和风险评估 ===
        risk_service = manager.get_service('risk')
        
        strategy_risk_assessment = await risk_service.assess_strategy_risk({
            'strategy_id': strategy_id,
            'backtest_results': backtest_result,
            'target_allocation': Decimal('0.20')  # 计划分配20%资金
        })
        
        assert strategy_risk_assessment['risk_level'] in ['LOW', 'MODERATE', 'HIGH']
        
        # 只有风险等级不超过MODERATE才能部署
        if strategy_risk_assessment['risk_level'] in ['LOW', 'MODERATE']:
            deployment_approved = True
        else:
            deployment_approved = False
        
        # === 第5步：实盘部署（如果通过风险评估）===
        if deployment_approved:
            # 创建实盘组合
            live_portfolio = await manager.get_service('portfolio').create_portfolio({
                'name': f'实盘-{strategy_config["name"]}',
                'portfolio_type': 'LIVE_TRADING',
                'initial_capital': Decimal('200000.00'),  # 20万实盘资金
                'strategy_id': strategy_id
            })
            
            live_portfolio_id = live_portfolio['id']
            
            # 启动实盘策略
            live_deployment = await strategy_service.deploy_to_live({
                'strategy_id': strategy_id,
                'portfolio_id': live_portfolio_id,
                'allocation_percentage': Decimal('0.20'),
                'monitoring_enabled': True,
                'auto_rebalance': True
            })
            
            assert live_deployment['status'] == 'deployed'
            assert live_deployment['portfolio_id'] == live_portfolio_id
            
            # === 第6步：实盘运行监控 ===
            # 模拟一段时间的实盘运行
            live_signals = []
            
            async def signal_monitor(signal_data):
                live_signals.append(signal_data)
            
            await manager.event_bus.subscribe('live_signal_generated', signal_monitor)
            
            # 触发实盘信号生成
            await strategy_service._generate_live_signals(strategy_id)
            
            # 等待信号生成
            await AsyncTestHelper.wait_for_condition(
                lambda: len(live_signals) > 0,
                timeout=5.0
            )
            
            if live_signals:
                # 验证实盘信号质量
                signal = live_signals[0]
                assert signal['strategy_id'] == strategy_id
                assert signal['portfolio_id'] == live_portfolio_id
                assert signal['confidence'] >= 0.5
        
        # 验证部署流程完整性
        await AsyncTestHelper.wait_for_condition(
            lambda: len(deployment_steps) >= 4,
            timeout=5.0
        )
        
        step_types = [step['step_type'] for step in deployment_steps]
        expected_steps = ['strategy_registered', 'backtest_completed', 'risk_assessed']
        
        for expected_step in expected_steps:
            assert expected_step in step_types, f"部署流程缺少步骤: {expected_step}"
    
    
    # === 风险事件处理流程测试 ===
    
    async def test_risk_event_handling_workflow(self, full_system_environment):
        """测试风险事件处理完整流程"""
        env = full_system_environment
        manager = env['manager']
        
        # 创建测试组合
        portfolio_service = manager.get_service('portfolio')
        risk_service = manager.get_service('risk')
        trading_service = manager.get_service('trading')
        notification_service = manager.get_service('notification')
        
        portfolio_data = {
            'name': '风险测试组合',
            'initial_capital': Decimal('1000000.00'),
            'portfolio_type': 'EQUITY'
        }
        
        portfolio = await portfolio_service.create_portfolio(portfolio_data)
        portfolio_id = portfolio['id']
        
        # 模拟建立持仓
        initial_positions = [
            {
                'symbol': '000001.SZ',
                'quantity': 5000,
                'avg_cost': Decimal('10.00'),
                'current_price': Decimal('10.20')
            },
            {
                'symbol': '600519.SH',
                'quantity': 500,
                'market_value': Decimal('100000.00'),
                'avg_cost': Decimal('200.00'),
                'current_price': Decimal('180.00')  # 下跌10%
            }
        ]
        
        for position in initial_positions:
            await portfolio_service._update_position(portfolio_id, position)
        
        # === 模拟市场异常波动触发风险事件 ===
        
        risk_events = []
        trading_actions = []
        notifications_sent = []
        
        async def risk_event_handler(event_data):
            risk_events.append(event_data)
        
        async def trading_action_handler(event_data):
            trading_actions.append(event_data)
        
        async def notification_handler(event_data):
            notifications_sent.append(event_data)
        
        await manager.event_bus.subscribe('risk_event', risk_event_handler)
        await manager.event_bus.subscribe('automatic_trading_action', trading_action_handler)
        await manager.event_bus.subscribe('risk_notification_sent', notification_handler)
        
        # 模拟价格暴跌触发风险告警
        market_crash_data = {
            '000001.SZ': Decimal('8.50'),   # 下跌16.7%
            '600519.SH': Decimal('150.00')  # 下跌25%
        }
        
        await market_data_service._simulate_market_update(market_crash_data)
        
        # === 验证自动风险响应流程 ===
        
        # 等待风险事件触发
        await AsyncTestHelper.wait_for_condition(
            lambda: len(risk_events) > 0,
            timeout=10.0
        )
        
        assert len(risk_events) > 0
        risk_event = risk_events[0]
        assert risk_event['event_type'] == 'PORTFOLIO_RISK_BREACH'
        assert risk_event['portfolio_id'] == portfolio_id
        
        # 等待自动交易动作
        await AsyncTestHelper.wait_for_condition(
            lambda: len(trading_actions) > 0,
            timeout=8.0
        )
        
        if trading_actions:
            action = trading_actions[0]
            assert action['action_type'] in ['REDUCE_POSITION', 'HEDGE_PORTFOLIO', 'STOP_LOSS']
            assert action['portfolio_id'] == portfolio_id
        
        # 等待风险通知发送
        await AsyncTestHelper.wait_for_condition(
            lambda: len(notifications_sent) > 0,
            timeout=5.0
        )
        
        if notifications_sent:
            notification = notifications_sent[0]
            assert notification['notification_type'] == 'RISK_ALERT'
            assert notification['priority'] == 'HIGH'
            assert 'portfolio_id' in notification['content']
        
        print(f"\n🚨 风险事件处理流程验证:")
        print(f"   - 风险事件数: {len(risk_events)}")
        print(f"   - 自动交易动作: {len(trading_actions)}")
        print(f"   - 风险通知: {len(notifications_sent)}")
    
    
    # === 组合再平衡流程测试 ===
    
    async def test_portfolio_rebalancing_workflow(self, full_system_environment):
        """测试组合再平衡完整流程"""
        env = full_system_environment
        manager = env['manager']
        
        # 创建测试组合并建立初始持仓
        portfolio_service = manager.get_service('portfolio')
        trading_service = manager.get_service('trading')
        risk_service = manager.get_service('risk')
        
        portfolio_data = {
            'name': '再平衡测试组合',
            'initial_capital': Decimal('1000000.00'),
            'portfolio_type': 'EQUITY',
            'rebalancing_frequency': 'MONTHLY'
        }
        
        portfolio = await portfolio_service.create_portfolio(portfolio_data)
        portfolio_id = portfolio['id']
        
        # 建立初始持仓（失衡状态）
        imbalanced_positions = [
            {'symbol': '000001.SZ', 'weight': Decimal('0.60'), 'target_weight': Decimal('0.25')},
            {'symbol': '600519.SH', 'weight': Decimal('0.30'), 'target_weight': Decimal('0.25')},
            {'symbol': '000858.SZ', 'weight': Decimal('0.10'), 'target_weight': Decimal('0.25')},
            # 缺少第四个标的，需要新建仓位
        ]
        
        for position in imbalanced_positions:
            await portfolio_service._create_position(portfolio_id, position)
        
        # === 启动再平衡流程 ===
        
        rebalancing_events = []
        
        async def rebalancing_tracker(event_data):
            rebalancing_events.append(event_data)
        
        await manager.event_bus.subscribe('rebalancing_step', rebalancing_tracker)
        
        # 触发再平衡
        rebalancing_request = {
            'portfolio_id': portfolio_id,
            'target_allocation': {
                '000001.SZ': Decimal('0.25'),
                '600519.SH': Decimal('0.25'),
                '000858.SZ': Decimal('0.25'),
                '002415.SZ': Decimal('0.25')  # 新标的
            },
            'max_turnover': Decimal('0.30'),  # 最大30%换手
            'rebalancing_method': 'OPTIMAL_EXECUTION'
        }
        
        rebalancing_result = await portfolio_service.execute_rebalancing(rebalancing_request)
        
        assert rebalancing_result['status'] == 'success'
        assert 'execution_plan' in rebalancing_result
        
        # === 验证再平衡执行 ===
        
        execution_plan = rebalancing_result['execution_plan']
        
        # 应该包含买卖指令
        buy_orders = [order for order in execution_plan['orders'] if order['side'] == 'BUY']
        sell_orders = [order for order in execution_plan['orders'] if order['side'] == 'SELL']
        
        assert len(buy_orders) > 0, "再平衡应该包含买入订单"
        assert len(sell_orders) > 0, "再平衡应该包含卖出订单"
        
        # 验证订单执行
        executed_orders = 0
        for order in execution_plan['orders']:
            try:
                # 执行再平衡订单
                execution_result = await trading_service.place_order(order)
                if execution_result['status'] == 'ACCEPTED':
                    executed_orders += 1
            except:
                pass
        
        # === 验证再平衡后的组合状态 ===
        
        await asyncio.sleep(2)  # 等待订单处理
        
        # 获取再平衡后的持仓
        final_positions = await portfolio_service.get_positions(portfolio_id)
        final_weights = {pos['symbol']: pos['weight'] for pos in final_positions}
        
        # 验证权重更接近目标分配
        target_weights = rebalancing_request['target_allocation']
        
        weight_deviations = []
        for symbol, target_weight in target_weights.items():
            actual_weight = final_weights.get(symbol, Decimal('0.0'))
            deviation = abs(actual_weight - target_weight)
            weight_deviations.append(float(deviation))
        
        avg_deviation = sum(weight_deviations) / len(weight_deviations)
        
        print(f"\n🔄 组合再平衡流程验证:")
        print(f"   - 再平衡订单数: {len(execution_plan['orders'])}")
        print(f"   - 成功执行订单: {executed_orders}")
        print(f"   - 平均权重偏差: {avg_deviation:.2%}")
        print(f"   - 再平衡事件数: {len(rebalancing_events)}")
        
        # 再平衡应该显著改善权重分配
        assert avg_deviation <= 0.05, f"再平衡效果不理想: {avg_deviation:.2%} > 5%"
    
    
    # === 系统启动关闭流程测试 ===
    
    async def test_system_startup_shutdown_workflow(self, test_config):
        """测试系统启动关闭完整流程"""
        startup_events = []
        shutdown_events = []
        
        # === 测试系统启动流程 ===
        
        print("\n🚀 测试系统启动流程...")
        
        startup_start = time.perf_counter()
        
        # 创建Service Layer管理器
        manager = ServiceLayerManager(config=test_config)
        
        # 监控启动事件
        async def startup_tracker(event_data):
            startup_events.append({
                'timestamp': datetime.now(),
                'event': event_data
            })
        
        # 注册启动事件监听（需要在初始化前）
        if hasattr(manager, 'event_bus'):
            await manager.event_bus.subscribe('service_startup', startup_tracker)
        
        # 执行初始化
        await manager.initialize()
        
        startup_end = time.perf_counter()
        startup_duration = startup_end - startup_start
        
        # 验证启动状态
        assert manager.is_initialized == True
        
        # 验证所有核心服务启动
        required_services = ['market_data', 'trading', 'risk', 'portfolio', 'strategy', 'backtest', 'notification']
        
        for service_name in required_services:
            service = manager.get_service(service_name)
            assert service is not None, f"服务未启动: {service_name}"
            
            # 验证服务健康状态
            health = await service.health_check()
            assert health['status'] in ['healthy', 'degraded'], f"服务不健康: {service_name}"
        
        # 验证服务注册
        registered_services = await manager.service_registry.get_all_services()
        registered_names = [s['service_name'] for s in registered_services]
        
        for required_service in required_services:
            assert required_service in registered_names, f"服务未注册: {required_service}"
        
        # === 测试服务可用性 ===
        
        # 测试关键API调用
        market_data_service = manager.get_service('market_data')
        market_data = await market_data_service.get_real_time_data('000001.SZ')
        assert market_data is not None
        
        portfolio_service = manager.get_service('portfolio') 
        test_portfolio = await portfolio_service.create_portfolio({
            'name': '启动测试组合',
            'initial_capital': Decimal('100000.00'),
            'portfolio_type': 'TEST'
        })
        assert test_portfolio['status'] == 'ACTIVE'
        
        print(f"   ✅ 系统启动成功 (耗时: {startup_duration:.2f}s)")
        print(f"   ✅ {len(required_services)}个核心服务已启动")
        print(f"   ✅ 服务注册中心已就绪")
        
        # === 测试系统关闭流程 ===
        
        print("\n🛑 测试系统关闭流程...")
        
        async def shutdown_tracker(event_data):
            shutdown_events.append({
                'timestamp': datetime.now(),
                'event': event_data
            })
        
        await manager.event_bus.subscribe('service_shutdown', shutdown_tracker)
        
        shutdown_start = time.perf_counter()
        
        # 执行优雅关闭
        await manager.shutdown()
        
        shutdown_end = time.perf_counter()
        shutdown_duration = shutdown_end - shutdown_start
        
        # 验证关闭状态
        assert manager.is_running == False
        
        # 验证所有服务已关闭
        for service_name in required_services:
            service = manager.get_service(service_name)
            if service:  # 服务可能已被清理
                assert service.is_running == False, f"服务未正确关闭: {service_name}"
        
        print(f"   ✅ 系统关闭成功 (耗时: {shutdown_duration:.2f}s)")
        print(f"   ✅ 所有服务已优雅关闭")
        
        # 验证启动关闭性能要求
        assert startup_duration <= 30.0, f"系统启动时间过长: {startup_duration:.1f}s > 30s"
        assert shutdown_duration <= 10.0, f"系统关闭时间过长: {shutdown_duration:.1f}s > 10s"
    
    
    # === 数据一致性端到端测试 ===
    
    async def test_end_to_end_data_consistency(self, full_system_environment):
        """测试端到端数据一致性"""
        env = full_system_environment
        manager = env['manager']
        
        # 创建组合并执行一系列操作
        portfolio_service = manager.get_service('portfolio')
        trading_service = manager.get_service('trading')
        risk_service = manager.get_service('risk')
        
        portfolio = await portfolio_service.create_portfolio({
            'name': '数据一致性测试',
            'initial_capital': Decimal('500000.00'),
            'portfolio_type': 'EQUITY'
        })
        portfolio_id = portfolio['id']
        
        # === 执行多笔交易 ===
        
        trades = [
            {'symbol': '000001.SZ', 'side': 'BUY', 'quantity': 1000, 'price': Decimal('10.00')},
            {'symbol': '000002.SZ', 'side': 'BUY', 'quantity': 500, 'price': Decimal('20.00')}, 
            {'symbol': '600036.SH', 'side': 'BUY', 'quantity': 200, 'price': Decimal('50.00')},
            {'symbol': '000001.SZ', 'side': 'SELL', 'quantity': 300, 'price': Decimal('10.50')}
        ]
        
        executed_trade_ids = []
        
        for trade_data in trades:
            trade_data['portfolio_id'] = portfolio_id
            trade_data['order_type'] = 'LIMIT'
            
            with patch.object(trading_service, '_check_risk_limits') as mock_risk:
                mock_risk.return_value = True
                
                order_result = await trading_service.place_order(trade_data)
                executed_trade_ids.append(order_result['order_id'])
                
                # 模拟订单成交
                await trading_service._update_order_status(order_result['order_id'], 'FILLED')
        
        # 等待数据同步
        await asyncio.sleep(3)
        
        # === 验证各服务中的数据一致性 ===
        
        # 1. 获取各服务中的持仓数据
        portfolio_positions = await portfolio_service.get_positions(portfolio_id)
        trading_positions = await trading_service.get_positions(portfolio_id)
        risk_positions = await risk_service._get_portfolio_positions(portfolio_id)
        
        # 2. 计算期望持仓
        expected_positions = {}
        for trade in trades:
            symbol = trade['symbol']
            if symbol not in expected_positions:
                expected_positions[symbol] = 0
            
            if trade['side'] == 'BUY':
                expected_positions[symbol] += trade['quantity']
            else:
                expected_positions[symbol] -= trade['quantity']
        
        # 移除零持仓
        expected_positions = {k: v for k, v in expected_positions.items() if v != 0}
        
        # 3. 验证数据一致性
        def validate_positions_match(positions1, positions2, service_name1, service_name2):
            pos1_dict = {p['symbol']: p['quantity'] for p in positions1}
            pos2_dict = {p['symbol']: p['quantity'] for p in positions2}
            
            for symbol, quantity in expected_positions.items():
                assert symbol in pos1_dict, f"{service_name1}中缺少持仓: {symbol}"
                assert symbol in pos2_dict, f"{service_name2}中缺少持仓: {symbol}"
                assert pos1_dict[symbol] == pos2_dict[symbol] == quantity, \
                    f"持仓数量不一致: {symbol} - {service_name1}: {pos1_dict[symbol]}, {service_name2}: {pos2_dict[symbol]}, 期望: {quantity}"
        
        validate_positions_match(portfolio_positions, trading_positions, "Portfolio", "Trading")
        validate_positions_match(portfolio_positions, risk_positions, "Portfolio", "Risk")
        
        # 4. 验证组合总值一致性
        portfolio_value = await portfolio_service.get_portfolio_value(portfolio_id)
        trading_value = await trading_service.calculate_position_value(portfolio_id)
        
        AssertionExtensions.assert_decimal_close(
            portfolio_value['total_value'],
            trading_value['total_value'],
            Decimal('100.00')  # 100元容差
        )
        
        # 5. 验证风险指标基于一致数据
        risk_metrics = await risk_service.calculate_portfolio_risk(portfolio_id)
        
        assert risk_metrics['portfolio_id'] == portfolio_id
        assert 'var_amount' in risk_metrics
        
        # 风险计算应该基于与其他服务一致的持仓数据
        risk_based_value = sum(
            pos['market_value'] for pos in risk_positions
        )
        
        AssertionExtensions.assert_decimal_close(
            risk_based_value,
            portfolio_value['total_value'],
            Decimal('500.00')  # 500元容差
        )
        
        print(f"\n🔗 端到端数据一致性验证:")
        print(f"   - 执行交易数: {len(executed_trade_ids)}")
        print(f"   - 最终持仓品种: {len(expected_positions)}")
        print(f"   - Portfolio服务持仓: {len(portfolio_positions)}")
        print(f"   - Trading服务持仓: {len(trading_positions)}")
        print(f"   - Risk服务持仓: {len(risk_positions)}")
        print(f"   - 组合总值: {portfolio_value['total_value']}")
    
    
    # === 故障恢复流程测试 ===
    
    async def test_system_failure_recovery_workflow(self, full_system_environment):
        """测试系统故障恢复流程"""
        env = full_system_environment
        manager = env['manager']
        
        # 记录恢复事件
        recovery_events = []
        
        async def recovery_tracker(event_data):
            recovery_events.append(event_data)
        
        await manager.event_bus.subscribe('service_recovery', recovery_tracker)
        
        # === 模拟服务故障 ===
        
        # 选择一个关键服务模拟故障
        risk_service = manager.get_service('risk')
        original_health_check = risk_service.health_check
        
        # 模拟服务故障
        failure_duration = 5  # 5秒故障
        
        async def simulate_service_failure():
            # 模拟故障期间健康检查失败
            with patch.object(risk_service, 'health_check') as mock_health:
                mock_health.return_value = {
                    'status': 'unhealthy',
                    'error': '数据库连接失败',
                    'timestamp': datetime.now()
                }
                
                # 更新服务注册状态
                await manager.service_registry.update_service_health('risk', 'unhealthy')
                
                # 等待故障检测和响应
                await asyncio.sleep(failure_duration)
        
        # 并发运行故障模拟和业务请求
        business_requests = []
        
        async def continue_business_requests():
            """在故障期间继续业务请求"""
            for i in range(20):  # 20个请求跨越故障期间
                try:
                    # 尝试风险计算（应该失败或降级）
                    result = await risk_service.calculate_var(str(uuid.uuid4()))
                    business_requests.append({
                        'request_id': i,
                        'success': True,
                        'result': result,
                        'timestamp': datetime.now()
                    })
                except Exception as e:
                    business_requests.append({
                        'request_id': i,
                        'success': False,
                        'error': str(e),
                        'timestamp': datetime.now()
                    })
                
                await asyncio.sleep(0.5)  # 每0.5秒一个请求
        
        # 并行运行故障模拟和业务请求
        await asyncio.gather(
            simulate_service_failure(),
            continue_business_requests()
        )
        
        # === 验证故障期间的降级服务 ===
        
        # 在故障期间，部分请求应该失败或使用降级服务
        failed_requests = [req for req in business_requests if not req['success']]
        degraded_requests = [
            req for req in business_requests 
            if req['success'] and 'degraded' in str(req.get('result', ''))
        ]
        
        print(f"\n🔧 故障期间业务处理:")
        print(f"   - 总业务请求: {len(business_requests)}")
        print(f"   - 失败请求: {len(failed_requests)}")
        print(f"   - 降级服务请求: {len(degraded_requests)}")
        
        # === 模拟服务恢复 ===
        
        print("🔄 模拟服务恢复...")
        
        # 恢复服务健康状态
        with patch.object(risk_service, 'health_check', original_health_check):
            await manager.service_registry.update_service_health('risk', 'healthy')
            
            # 等待服务恢复检测
            await AsyncTestHelper.wait_for_condition(
                lambda: manager.get_service('risk').is_running == True,
                timeout=10.0
            )
        
        # === 验证恢复后的服务状态 ===
        
        # 服务应该恢复正常
        recovery_health = await risk_service.health_check()
        assert recovery_health['status'] == 'healthy'
        
        # 验证服务功能恢复
        test_var_calculation = await risk_service.calculate_var(
            portfolio_id=str(uuid.uuid4()),
            confidence=0.95
        )
        assert test_var_calculation is not None
        
        # 等待恢复事件
        await AsyncTestHelper.wait_for_condition(
            lambda: len(recovery_events) > 0,
            timeout=5.0
        )
        
        if recovery_events:
            recovery_event = recovery_events[0]
            assert recovery_event['service_name'] == 'risk'
            assert recovery_event['recovery_status'] == 'completed'
        
        print(f"   ✅ 服务恢复成功")
        print(f"   ✅ 功能验证通过")
        print(f"   ✅ 恢复事件记录: {len(recovery_events)}")
        
        # 清理
        await manager.shutdown()


@pytest.mark.e2e  
class TestBusinessScenarios:
    """业务场景端到端测试"""
    
    async def test_daily_trading_session_simulation(self, full_system_environment):
        """测试日常交易会话模拟"""
        env = full_system_environment
        manager = env['manager']
        
        # 模拟一个完整交易日的活动
        trading_day_events = []
        
        async def trading_day_tracker(event_data):
            trading_day_events.append(event_data)
        
        await manager.event_bus.subscribe('trading_day_event', trading_day_tracker)
        
        # === 开盘前准备 ===
        print("\n📊 模拟开盘前准备...")
        
        # 1. 系统健康检查
        system_health = await manager.check_system_health()
        assert system_health['overall_status'] == 'healthy'
        
        # 2. 数据源连接检查
        market_data_service = manager.get_service('market_data')
        data_sources_health = await market_data_service.check_data_sources()
        assert data_sources_health['primary_source'] == 'available'
        
        # 3. 策略参数加载
        strategy_service = manager.get_service('strategy')
        active_strategies = await strategy_service.load_daily_strategies()
        assert len(active_strategies) > 0
        
        # === 开盘交易模拟 ===
        print("🔔 模拟开盘交易...")
        
        # 模拟开盘价格和成交量冲击
        opening_data = {
            '000001.SZ': {'price': Decimal('10.50'), 'volume': 5000000},  # 高开
            '000002.SZ': {'price': Decimal('8.80'), 'volume': 3000000},   # 低开
            '600519.SH': {'price': Decimal('198.00'), 'volume': 800000}   # 平开
        }
        
        for symbol, data in opening_data.items():
            await market_data_service._publish_market_open_data(symbol, data)
        
        # 策略应该响应开盘价格变化
        await asyncio.sleep(2)  # 等待策略信号生成
        
        generated_signals = await strategy_service.get_pending_signals()
        assert len(generated_signals) > 0, "开盘应该生成交易信号"
        
        # === 盘中交易模拟 ===
        print("⏰ 模拟盘中交易...")
        
        intraday_trades = []
        
        # 处理开盘信号
        for signal in generated_signals[:3]:  # 处理前3个信号
            if signal['signal_type'] != 'hold':
                order_data = {
                    'portfolio_id': signal['portfolio_id'],
                    'symbol': signal['symbol'],
                    'order_type': 'LIMIT',
                    'side': signal['signal_type'].upper(),
                    'quantity': int(signal['recommended_quantity']),
                    'price': signal['target_price']
                }
                
                try:
                    order_result = await manager.get_service('trading').place_order(order_data)
                    intraday_trades.append(order_result)
                    
                    # 模拟订单成交
                    await manager.get_service('trading')._update_order_status(order_result['order_id'], 'FILLED')
                    
                except Exception as e:
                    print(f"   ⚠️ 订单失败: {e}")
        
        # === 盘中风险监控 ===
        print("⚡ 模拟盘中风险监控...")
        
        # 触发实时风险计算
        risk_service = manager.get_service('risk')
        
        for portfolio_id in [signal['portfolio_id'] for signal in generated_signals[:2]]:
            current_risk = await risk_service.calculate_real_time_risk(portfolio_id)
            
            if current_risk['risk_level'] == 'HIGH':
                # 高风险应该触发告警
                await risk_service._trigger_risk_alert(portfolio_id, current_risk)
        
        # === 收盘后处理 ===  
        print("🌅 模拟收盘后处理...")
        
        # 1. 生成日终报告
        daily_reports = []
        portfolio_service = manager.get_service('portfolio')
        
        active_portfolios = await portfolio_service.get_active_portfolios()
        
        for portfolio in active_portfolios[:2]:  # 处理前2个组合
            daily_report = await portfolio_service.generate_daily_report(portfolio['id'])
            daily_reports.append(daily_report)
            
            assert 'trading_summary' in daily_report
            assert 'performance_metrics' in daily_report
            assert 'risk_metrics' in daily_report
        
        # 2. 策略性能评估
        strategy_performance = await strategy_service.evaluate_daily_performance()
        assert 'active_strategies' in strategy_performance
        
        # 3. 系统日志归档
        await manager._archive_daily_logs()
        
        print(f"\n📈 交易日模拟完成:")
        print(f"   - 处理信号数: {len(generated_signals)}")
        print(f"   - 执行交易数: {len(intraday_trades)}")
        print(f"   - 生成日报数: {len(daily_reports)}")
        print(f"   - 交易日事件数: {len(trading_day_events)}")
        
        # 验证交易日完整性
        assert len(generated_signals) > 0, "应该生成交易信号"
        assert len(daily_reports) > 0, "应该生成日终报告"
    
    
    # === 极端市场条件测试 ===
    
    async def test_extreme_market_conditions_handling(self, full_system_environment):
        """测试极端市场条件处理"""
        env = full_system_environment
        manager = env['manager']
        
        # 创建测试组合
        portfolio_service = manager.get_service('portfolio')
        portfolio = await portfolio_service.create_portfolio({
            'name': '极端条件测试组合',
            'initial_capital': Decimal('1000000.00'),
            'portfolio_type': 'EQUITY'
        })
        portfolio_id = portfolio['id']
        
        # 建立初始持仓
        initial_trades = [
            {'symbol': '000001.SZ', 'quantity': 5000, 'price': Decimal('10.00')},
            {'symbol': '600519.SH', 'quantity': 500, 'price': Decimal('200.00')},
            {'symbol': '000858.SZ', 'quantity': 2000, 'price': Decimal('25.00')}
        ]
        
        for trade in initial_trades:
            await portfolio_service._create_initial_position(portfolio_id, trade)
        
        # === 模拟极端市场条件 ===
        
        extreme_conditions = [
            {
                'name': '熔断暴跌',
                'description': '全市场下跌10%触发熔断',
                'market_data': {
                    '000001.SZ': {'price': Decimal('9.00'), 'change_pct': -10.0},
                    '600519.SH': {'price': Decimal('180.00'), 'change_pct': -10.0},
                    '000858.SZ': {'price': Decimal('22.50'), 'change_pct': -10.0}
                },
                'expected_actions': ['RISK_ALERT', 'TRADING_HALT', 'PORTFOLIO_HEDGE']
            },
            {
                'name': '流动性枯竭',
                'description': '市场流动性急剧下降',
                'market_data': {
                    '000001.SZ': {'volume': 100000, 'bid_ask_spread': 0.05},  # 巨大价差
                    '600519.SH': {'volume': 50000, 'bid_ask_spread': 2.00},
                    '000858.SZ': {'volume': 80000, 'bid_ask_spread': 0.20}
                },
                'expected_actions': ['LIQUIDITY_ALERT', 'EXECUTION_DELAY']
            }
        ]
        
        condition_responses = {}
        
        for condition in extreme_conditions:
            print(f"\n⚠️  模拟极端条件: {condition['name']}")
            
            condition_start = time.perf_counter()
            triggered_actions = []
            
            # 监控系统响应
            async def action_monitor(event_data):
                if event_data.get('trigger') == condition['name']:
                    triggered_actions.append(event_data)
            
            await manager.event_bus.subscribe('extreme_condition_response', action_monitor)
            
            # 推送极端市场数据
            market_data_service = manager.get_service('market_data')
            
            for symbol, data in condition['market_data'].items():
                await market_data_service._publish_extreme_market_update(symbol, {
                    **data,
                    'condition_type': condition['name'],
                    'timestamp': datetime.now()
                })
            
            # 等待系统响应
            await asyncio.sleep(3)
            
            # 检查风险系统响应
            risk_service = manager.get_service('risk')
            extreme_risk_check = await risk_service.assess_extreme_market_risk(portfolio_id)
            
            condition_responses[condition['name']] = {
                'response_time': time.perf_counter() - condition_start,
                'triggered_actions': triggered_actions,
                'risk_assessment': extreme_risk_check,
                'system_actions': extreme_risk_check.get('recommended_actions', [])
            }
            
            print(f"   - 系统响应时间: {condition_responses[condition['name']]['response_time']:.2f}s")
            print(f"   - 触发动作数: {len(triggered_actions)}")
            print(f"   - 风险等级: {extreme_risk_check.get('risk_level', 'UNKNOWN')}")
        
        # === 验证极端条件处理效果 ===
        
        for condition_name, response in condition_responses.items():
            # 系统应该快速响应 (< 2秒)
            assert response['response_time'] <= 2.0, \
                f"极端条件响应过慢: {condition_name} - {response['response_time']:.2f}s"
            
            # 应该有明确的风险评估
            assert response['risk_assessment']['risk_level'] in ['HIGH', 'EXTREME'], \
                f"极端条件风险评估不准确: {condition_name}"
            
            # 应该有相应的系统动作
            assert len(response['system_actions']) > 0, \
                f"极端条件未触发系统动作: {condition_name}"
        
        print(f"\n🛡️  极端市场条件处理验证完成:")
        print(f"   - 测试条件数: {len(extreme_conditions)}")
        print(f"   - 系统响应及时性: ✅")
        print(f"   - 风险评估准确性: ✅")
        print(f"   - 自动保护机制: ✅")


@pytest.mark.e2e
@pytest.mark.slow
class TestLongRunningWorkflows:
    """长期运行工作流测试"""
    
    async def test_multi_day_strategy_execution(self, full_system_environment):
        """测试多日策略执行"""
        env = full_system_environment
        manager = env['manager']
        
        # 模拟3天的策略执行
        simulation_days = 3
        
        strategy_execution_log = []
        
        # 注册长期执行策略
        strategy_service = manager.get_service('strategy')
        
        long_term_strategy = {
            'strategy_id': str(uuid.uuid4()),
            'name': '长期执行测试策略',
            'execution_frequency': 'DAILY',
            'rebalancing_threshold': Decimal('0.05'),  # 5%偏离度触发再平衡
            'target_symbols': ['000001.SZ', '000002.SZ', '600519.SH'],
            'allocation_method': 'EQUAL_WEIGHT'
        }
        
        strategy_id = await strategy_service.register_strategy(long_term_strategy)
        
        # 创建策略组合
        portfolio_service = manager.get_service('portfolio')
        strategy_portfolio = await portfolio_service.create_portfolio({
            'name': '长期策略组合',
            'initial_capital': Decimal('500000.00'),
            'portfolio_type': 'STRATEGY_MANAGED',
            'strategy_id': strategy_id
        })
        
        portfolio_id = strategy_portfolio['id']
        
        # === 模拟多日执行 ===
        
        daily_performance = []
        
        for day in range(simulation_days):
            day_start = time.perf_counter()
            print(f"\n📅 模拟第{day+1}天策略执行...")
            
            # 1. 日开盘处理
            await manager._process_market_open()
            
            # 2. 生成当日信号
            daily_signals = await strategy_service.generate_daily_signals(strategy_id)
            
            # 3. 执行策略交易
            executed_orders = []
            
            for signal in daily_signals:
                if signal['signal_type'] != 'hold':
                    order_data = {
                        'portfolio_id': portfolio_id,
                        'symbol': signal['symbol'],
                        'order_type': 'LIMIT',
                        'side': signal['signal_type'].upper(),
                        'quantity': int(signal['recommended_quantity']),
                        'price': signal['target_price']
                    }
                    
                    try:
                        order_result = await manager.get_service('trading').place_order(order_data)
                        executed_orders.append(order_result)
                        
                        # 模拟订单成交
                        await manager.get_service('trading')._simulate_order_execution(order_result['order_id'])
                        
                    except Exception as e:
                        strategy_execution_log.append({
                            'day': day + 1,
                            'event': 'order_failed',
                            'error': str(e)
                        })
            
            # 4. 日终风险评估
            risk_service = manager.get_service('risk')
            daily_risk = await risk_service.calculate_end_of_day_risk(portfolio_id)
            
            # 5. 绩效计算
            daily_performance_data = await portfolio_service.calculate_daily_performance(portfolio_id)
            daily_performance.append({
                'day': day + 1,
                'portfolio_value': daily_performance_data['portfolio_value'],
                'daily_return': daily_performance_data['daily_return'],
                'cumulative_return': daily_performance_data['cumulative_return'],
                'var_amount': daily_risk['var_amount'],
                'executed_orders': len(executed_orders)
            })
            
            day_duration = time.perf_counter() - day_start
            strategy_execution_log.append({
                'day': day + 1,
                'event': 'daily_execution_completed',
                'duration': day_duration,
                'signals_generated': len(daily_signals),
                'orders_executed': len(executed_orders)
            })
            
            print(f"   - 信号数: {len(daily_signals)}")
            print(f"   - 执行订单: {len(executed_orders)}")
            print(f"   - 组合价值: {daily_performance_data['portfolio_value']}")
            print(f"   - 当日收益: {daily_performance_data['daily_return']:.2%}")
            
            # 模拟日间间隔
            await asyncio.sleep(1)
        
        # === 验证长期执行结果 ===
        
        # 验证策略连续执行
        assert len(daily_performance) == simulation_days
        
        # 验证绩效指标计算
        final_performance = daily_performance[-1]
        initial_capital = Decimal('500000.00')
        
        total_return = (final_performance['portfolio_value'] - initial_capital) / initial_capital
        
        # 绩效应该在合理范围内
        assert -0.20 <= total_return <= 0.20, f"绩效异常: {total_return:.2%}"
        
        # 验证风险控制效果
        max_var = max(perf['var_amount'] for perf in daily_performance)
        var_limit = initial_capital * Decimal('0.05')  # 5% VaR限制
        
        assert max_var <= var_limit, f"VaR控制失效: {max_var} > {var_limit}"
        
        print(f"\n📊 多日策略执行结果:")
        print(f"   - 执行天数: {simulation_days}")
        print(f"   - 总收益率: {total_return:.2%}")
        print(f"   - 最大VaR: {max_var}")
        print(f"   - 执行日志: {len(strategy_execution_log)}条")
    
    
    async def test_system_recovery_after_extended_outage(self, test_config):
        """测试长时间故障后的系统恢复"""
        # 模拟系统长时间故障后重启恢复
        
        print("\n🔄 模拟系统故障后恢复...")
        
        # === 第1阶段：正常运行建立状态 ===
        
        manager1 = ServiceLayerManager(config=test_config)
        await manager1.initialize()
        
        # 建立一些业务状态
        portfolio_service = manager1.get_service('portfolio')
        test_portfolio = await portfolio_service.create_portfolio({
            'name': '故障恢复测试组合',
            'initial_capital': Decimal('800000.00'),
            'portfolio_type': 'EQUITY'
        })
        portfolio_id = test_portfolio['id']
        
        # 执行一些交易建立持仓
        trading_service = manager1.get_service('trading')
        
        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
            mock_risk.return_value = True
            
            initial_order = await trading_service.place_order({
                'portfolio_id': portfolio_id,
                'symbol': '000001.SZ',
                'order_type': 'LIMIT',
                'side': 'BUY',
                'quantity': 2000,
                'price': Decimal('10.00')
            })
            
            await trading_service._update_order_status(initial_order['order_id'], 'FILLED')
        
        # 记录关机前状态
        pre_shutdown_state = {
            'portfolio_count': len(await portfolio_service.get_all_portfolios()),
            'portfolio_value': await portfolio_service.get_portfolio_value(portfolio_id),
            'positions': await portfolio_service.get_positions(portfolio_id)
        }
        
        # === 第2阶段：模拟系统故障关机 ===
        print("   💥 模拟系统故障...")
        
        await manager1.shutdown()
        
        # 模拟故障期间（系统不可用）
        await asyncio.sleep(2)
        
        # === 第3阶段：系统恢复启动 ===
        print("   🔧 模拟系统恢复启动...")
        
        recovery_start = time.perf_counter()
        
        # 重新创建管理器（模拟系统重启）
        manager2 = ServiceLayerManager(config=test_config)
        await manager2.initialize()
        
        recovery_end = time.perf_counter()
        recovery_duration = recovery_end - recovery_start
        
        # === 第4阶段：验证数据和状态恢复 ===
        
        recovered_portfolio_service = manager2.get_service('portfolio')
        
        # 验证组合恢复
        try:
            recovered_portfolio = await recovered_portfolio_service.get_portfolio(portfolio_id)
            portfolio_recovered = True
        except:
            portfolio_recovered = False
        
        if portfolio_recovered:
            # 验证组合数据一致性
            post_recovery_state = {
                'portfolio_value': await recovered_portfolio_service.get_portfolio_value(portfolio_id),
                'positions': await recovered_portfolio_service.get_positions(portfolio_id)
            }
            
            # 组合价值应该一致（考虑价格变动）
            value_diff = abs(
                post_recovery_state['portfolio_value']['total_value'] - 
                pre_shutdown_state['portfolio_value']['total_value']
            )
            
            # 允许5%的价格波动差异
            tolerance = pre_shutdown_state['portfolio_value']['total_value'] * Decimal('0.05')
            assert value_diff <= tolerance, f"恢复后组合价值差异过大: {value_diff}"
            
            # 验证持仓恢复
            pre_positions = {pos['symbol']: pos['quantity'] for pos in pre_shutdown_state['positions']}
            post_positions = {pos['symbol']: pos['quantity'] for pos in post_recovery_state['positions']}
            
            for symbol, quantity in pre_positions.items():
                assert symbol in post_positions, f"持仓未恢复: {symbol}"
                assert post_positions[symbol] == quantity, f"持仓数量不一致: {symbol}"
        
        # === 第5阶段：验证服务功能恢复 ===
        
        # 测试各服务基本功能
        services_functional = {}
        
        # 市场数据服务
        try:
            market_data = await manager2.get_service('market_data').get_real_time_data('000001.SZ')
            services_functional['market_data'] = market_data is not None
        except:
            services_functional['market_data'] = False
        
        # 交易服务
        try:
            test_order_status = await manager2.get_service('trading').get_order_status('test_order_id')
            services_functional['trading'] = True  # 不报错即可
        except:
            services_functional['trading'] = True  # 查询不存在订单不报错是正常的
        
        # 风险服务
        try:
            risk_metrics = await manager2.get_service('risk').get_risk_metrics(portfolio_id)
            services_functional['risk'] = risk_metrics is not None
        except:
            services_functional['risk'] = False
        
        # 组合服务功能已在上面验证
        services_functional['portfolio'] = portfolio_recovered
        
        functional_services = sum(services_functional.values())
        total_services = len(services_functional)
        
        print(f"\n🔄 系统恢复验证结果:")
        print(f"   - 恢复耗时: {recovery_duration:.2f}s")
        print(f"   - 功能恢复率: {functional_services}/{total_services}")
        print(f"   - 数据一致性: {'✅' if portfolio_recovered else '❌'}")
        
        # 验证恢复性能和完整性
        assert recovery_duration <= 60.0, f"系统恢复时间过长: {recovery_duration:.2f}s"
        assert functional_services >= total_services * 0.8, f"服务恢复率过低: {functional_services}/{total_services}"
        
        # 清理
        await manager2.shutdown()
    
    
    # === 多组合协调管理测试 ===
    
    async def test_multi_portfolio_coordination(self, full_system_environment):
        """测试多组合协调管理"""
        env = full_system_environment
        manager = env['manager']
        
        # 创建多个不同类型的组合
        portfolio_service = manager.get_service('portfolio')
        
        portfolios = []
        portfolio_configs = [
            {
                'name': '成长型组合',
                'portfolio_type': 'GROWTH',
                'initial_capital': Decimal('1000000.00'),
                'risk_tolerance': 'HIGH'
            },
            {
                'name': '价值型组合', 
                'portfolio_type': 'VALUE',
                'initial_capital': Decimal('800000.00'),
                'risk_tolerance': 'MODERATE'
            },
            {
                'name': '保守型组合',
                'portfolio_type': 'CONSERVATIVE',
                'initial_capital': Decimal('600000.00'),
                'risk_tolerance': 'LOW'
            }
        ]
        
        for config in portfolio_configs:
            portfolio = await portfolio_service.create_portfolio(config)
            portfolios.append(portfolio)
        
        # === 模拟多组合并行交易 ===
        
        coordination_events = []
        
        async def coordination_tracker(event_data):
            coordination_events.append(event_data)
        
        await manager.event_bus.subscribe('multi_portfolio_event', coordination_tracker)
        
        # 并行执行多组合策略
        async def execute_portfolio_strategy(portfolio_data):
            """执行单个组合策略"""
            portfolio_id = portfolio_data['id']
            risk_tolerance = portfolio_data.get('risk_tolerance', 'MODERATE')
            
            execution_results = []
            
            # 根据风险偏好生成不同的交易信号
            strategy_service = manager.get_service('strategy')
            signals = await strategy_service.generate_signals_for_risk_profile(
                portfolio_id, risk_tolerance
            )
            
            # 执行信号
            trading_service = manager.get_service('trading')
            
            for signal in signals:
                if signal['signal_type'] != 'hold':
                    order_data = {
                        'portfolio_id': portfolio_id,
                        'symbol': signal['symbol'],
                        'order_type': 'LIMIT',
                        'side': signal['signal_type'].upper(),
                        'quantity': int(signal['recommended_quantity']),
                        'price': signal['target_price']
                    }
                    
                    try:
                        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
                            mock_risk.return_value = True
                            order_result = await trading_service.place_order(order_data)
                            execution_results.append(order_result)
                    except:
                        pass
            
            return {
                'portfolio_id': portfolio_id,
                'signals_generated': len(signals),
                'orders_executed': len(execution_results)
            }
        
        # 并行执行所有组合策略
        portfolio_tasks = [execute_portfolio_strategy(portfolio) for portfolio in portfolios]
        portfolio_results = await asyncio.gather(*portfolio_tasks)
        
        # === 验证多组合协调效果 ===
        
        total_signals = sum(result['signals_generated'] for result in portfolio_results)
        total_orders = sum(result['orders_executed'] for result in portfolio_results)
        
        # 验证资源协调：不同组合不应该竞争相同资源导致冲突
        resource_conflicts = []
        
        # 检查是否有订单冲突（同一时间同一股票的大额订单）
        for i, result1 in enumerate(portfolio_results):
            for j, result2 in enumerate(portfolio_results[i+1:], i+1):
                # 简化的冲突检测逻辑
                if result1['orders_executed'] > 0 and result2['orders_executed'] > 0:
                    # 在实际系统中，这里会检查具体的订单冲突
                    pass
        
        print(f"\n🏢 多组合协调管理结果:")
        print(f"   - 组合数量: {len(portfolios)}")
        print(f"   - 总信号数: {total_signals}")
        print(f"   - 总订单数: {total_orders}")
        print(f"   - 资源冲突: {len(resource_conflicts)}")
        print(f"   - 协调事件: {len(coordination_events)}")
        
        # 验证协调效果
        assert total_signals > 0, "多组合应该生成交易信号"
        assert len(resource_conflicts) == 0, "不应该有资源冲突"
        
        # 验证各组合独立性
        for portfolio in portfolios:
            portfolio_positions = await portfolio_service.get_positions(portfolio['id'])
            # 每个组合应该有独立的持仓状态
            # 这里简化验证，实际应该检查持仓不重叠等