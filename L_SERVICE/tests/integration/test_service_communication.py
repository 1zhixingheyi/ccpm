"""
Service Layer 服务间通信集成测试

测试Service Layer各服务间的交互和协作：
1. EventBus事件传递和处理
2. 服务发现和注册机制
3. 跨服务工作流程
4. 服务间数据同步
5. 故障隔离和恢复

Author: Claude-06 (Service Layer Developer)
Created: 2025-08-28
Version: v1.0
Coverage Target: 95%+
"""

import pytest
import asyncio
import time
from unittest.mock import AsyncMock, patch
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Any, List
import uuid

# 导入被测试的组件
from base.services.event_bus import EventBus, DataEvent
from base.services.service_registry import ServiceRegistry
from base.services.workflow_engine import WorkflowEngine

# 导入服务
from market_data_service.services.market_data_service import MarketDataService
from trading_service.services.trading_service import TradingService
from risk_service.services.risk_service import RiskService
from portfolio_service.services.portfolio_service import PortfolioService

# 导入测试工具
from tests.utils.test_helpers import AsyncTestHelper, AssertionExtensions
from tests.utils.mock_services import MockServiceRegistry, MockEventBus


@pytest.mark.integration
class TestServiceCommunication:
    """服务间通信集成测试"""
    
    @pytest.fixture
    async def integrated_environment(self, test_config):
        """创建集成测试环境"""
        # 创建真实服务实例
        services = {
            'market_data': MarketDataService(config=test_config),
            'trading': TradingService(config=test_config),
            'risk': RiskService(config=test_config),
            'portfolio': PortfolioService(config=test_config)
        }
        
        # 共享组件
        event_bus = EventBus()
        service_registry = ServiceRegistry()
        
        # 配置服务间连接
        for service_name, service in services.items():
            service._event_bus = event_bus
            service._service_registry = service_registry
            await service.startup()
            await service_registry.register_service({
                'service_name': service_name,
                'service_type': service_name.upper(),
                'endpoint': f'http://localhost:800{len(service_name)}',
                'health_endpoint': '/health'
            })
        
        yield {
            'services': services,
            'event_bus': event_bus,
            'service_registry': service_registry
        }
        
        # 清理
        for service in services.values():
            await service.shutdown()
    
    
    # === EventBus通信测试 ===
    
    async def test_market_data_event_propagation(self, integrated_environment):
        """测试市场数据事件传播"""
        env = integrated_environment
        market_data_service = env['services']['market_data']
        trading_service = env['services']['trading']
        
        # 订阅市场数据更新事件
        received_events = []
        
        async def market_data_handler(event_data):
            received_events.append(event_data)
        
        await env['event_bus'].subscribe('market_data_update', market_data_handler)
        
        # 发布市场数据更新
        market_data = {
            'symbol': '000001.SZ',
            'price': Decimal('10.25'),
            'change': Decimal('0.05'),
            'timestamp': datetime.now()
        }
        
        await market_data_service._publish_data_update(market_data)
        
        # 验证事件传播
        await AsyncTestHelper.wait_for_condition(
            lambda: len(received_events) > 0,
            timeout=2.0
        )
        
        assert len(received_events) > 0
        assert received_events[0]['symbol'] == '000001.SZ'
        assert received_events[0]['price'] == Decimal('10.25')
    
    
    async def test_trading_signal_workflow(self, integrated_environment):
        """测试交易信号完整工作流"""
        env = integrated_environment
        
        # 模拟完整的交易信号处理流程
        signal_processed = []
        
        async def signal_handler(event_data):
            signal_processed.append(event_data)
        
        await env['event_bus'].subscribe('trading_signal_processed', signal_handler)
        
        # 1. 市场数据更新
        market_data = {
            'symbol': '000001.SZ',
            'price': Decimal('10.25'),
            'volume': 1200000,
            'timestamp': datetime.now()
        }
        
        # 2. 触发交易信号
        trading_signal = {
            'signal_id': str(uuid.uuid4()),
            'symbol': '000001.SZ',
            'signal_type': 'buy',
            'strength': Decimal('0.85'),
            'confidence': Decimal('0.9'),
            'strategy_id': 'test_strategy'
        }
        
        # 3. 发布事件并验证处理链
        await env['event_bus'].publish('market_data_update', market_data)
        await env['event_bus'].publish('trading_signal_generated', trading_signal)
        
        # 等待信号处理完成
        await AsyncTestHelper.wait_for_condition(
            lambda: len(signal_processed) > 0,
            timeout=5.0
        )
        
        assert len(signal_processed) > 0
        processed_signal = signal_processed[0]
        assert processed_signal['signal_id'] == trading_signal['signal_id']
    
    
    # === 服务发现测试 ===
    
    async def test_service_discovery_mechanism(self, integrated_environment):
        """测试服务发现机制"""
        env = integrated_environment
        service_registry = env['service_registry']
        
        # 查找已注册的服务
        market_data_service = await service_registry.discover_service('market_data')
        trading_service = await service_registry.discover_service('trading')
        
        assert market_data_service is not None
        assert market_data_service['service_name'] == 'market_data'
        assert 'endpoint' in market_data_service
        
        assert trading_service is not None
        assert trading_service['service_name'] == 'trading'
        
        # 测试服务列表获取
        all_services = await service_registry.get_all_services()
        assert len(all_services) >= 4  # 至少4个服务
        
        service_names = [s['service_name'] for s in all_services]
        assert 'market_data' in service_names
        assert 'trading' in service_names
        assert 'risk' in service_names
        assert 'portfolio' in service_names
    
    
    async def test_service_health_monitoring_cascade(self, integrated_environment):
        """测试服务健康状态级联监控"""
        env = integrated_environment
        
        # 模拟一个服务故障
        risk_service = env['services']['risk']
        
        # 模拟risk_service故障
        with patch.object(risk_service, 'health_check') as mock_health:
            mock_health.return_value = {
                'status': 'unhealthy',
                'error': '数据库连接失败',
                'timestamp': datetime.now()
            }
            
            # 更新服务健康状态
            await env['service_registry'].update_service_health('risk', 'unhealthy')
            
            # 检查依赖服务的响应
            trading_service = env['services']['trading']
            
            # 交易服务应该检测到风险服务不可用
            health_status = await trading_service.check_dependencies()
            
            assert health_status['risk_service'] == 'unhealthy'
            assert health_status['overall_status'] == 'degraded'
    
    
    # === 跨服务数据同步测试 ===
    
    async def test_portfolio_position_synchronization(self, integrated_environment):
        """测试组合持仓数据同步"""
        env = integrated_environment
        portfolio_service = env['services']['portfolio']
        trading_service = env['services']['trading']
        
        portfolio_id = str(uuid.uuid4())
        
        # 1. 创建组合
        portfolio_data = {
            'name': '测试同步组合',
            'initial_capital': Decimal('1000000.00'),
            'portfolio_type': 'EQUITY'
        }
        
        created_portfolio = await portfolio_service.create_portfolio(portfolio_data)
        
        # 2. 执行交易
        order_data = {
            'portfolio_id': created_portfolio['id'],
            'symbol': '000001.SZ',
            'order_type': 'LIMIT',
            'side': 'BUY',
            'quantity': 1000,
            'price': Decimal('10.20')
        }
        
        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
            mock_risk.return_value = True
            
            order_result = await trading_service.place_order(order_data)
            
            # 3. 模拟订单成交
            await trading_service._update_order_status(order_result['order_id'], 'FILLED')
            
            # 4. 验证持仓同步
            portfolio_positions = await portfolio_service.get_positions(created_portfolio['id'])
            trading_positions = await trading_service.get_positions(created_portfolio['id'])
            
            # 两个服务的持仓数据应该一致
            assert len(portfolio_positions) == len(trading_positions)
            
            if portfolio_positions:
                portfolio_pos = portfolio_positions[0]
                trading_pos = trading_positions[0]
                assert portfolio_pos['symbol'] == trading_pos['symbol']
                assert portfolio_pos['quantity'] == trading_pos['quantity']
    
    
    # === 风险控制工作流测试 ===
    
    async def test_risk_limit_breach_workflow(self, integrated_environment):
        """测试风险限制违反处理工作流"""
        env = integrated_environment
        risk_service = env['services']['risk']
        trading_service = env['services']['trading']
        portfolio_service = env['services']['portfolio']
        
        portfolio_id = str(uuid.uuid4())
        
        # 设置风险告警监听
        risk_actions_taken = []
        
        async def risk_action_handler(event_data):
            risk_actions_taken.append(event_data)
        
        await env['event_bus'].subscribe('risk_action_taken', risk_action_handler)
        
        # 模拟风险限制违反
        risk_breach_data = {
            'portfolio_id': portfolio_id,
            'breach_type': 'VAR_LIMIT',
            'current_var': Decimal('80000.00'),
            'var_limit': Decimal('50000.00'),
            'severity': 'HIGH'
        }
        
        await env['event_bus'].publish('risk_limit_breach', risk_breach_data)
        
        # 验证自动风险控制措施
        await AsyncTestHelper.wait_for_condition(
            lambda: len(risk_actions_taken) > 0,
            timeout=5.0
        )
        
        assert len(risk_actions_taken) > 0
        action = risk_actions_taken[0]
        assert action['portfolio_id'] == portfolio_id
        assert 'action_type' in action  # 如: 'REDUCE_POSITIONS', 'HEDGE_PORTFOLIO'
    
    
    # === 订单执行风险检查集成测试 ===
    
    async def test_order_risk_check_integration(self, integrated_environment):
        """测试订单执行中的风险检查集成"""
        env = integrated_environment
        trading_service = env['services']['trading']
        risk_service = env['services']['risk']
        
        portfolio_id = str(uuid.uuid4())
        
        # 创建风险超限的订单
        risky_order = {
            'portfolio_id': portfolio_id,
            'symbol': '000001.SZ',
            'order_type': 'MARKET',
            'side': 'BUY',
            'quantity': 100000,  # 大额订单
            'expected_value': Decimal('1020000.00')  # 102万
        }
        
        # 模拟风险检查结果
        risk_check_calls = []
        
        async def mock_risk_check(order_data):
            risk_check_calls.append(order_data)
            
            # 如果订单金额过大，拒绝
            if order_data.get('expected_value', 0) > Decimal('500000.00'):
                return {
                    'approved': False,
                    'reason': '单笔订单金额超过风险限制',
                    'max_allowed': Decimal('500000.00')
                }
            
            return {'approved': True}
        
        # 注入风险检查
        with patch.object(trading_service, '_perform_risk_check', side_effect=mock_risk_check):
            
            with pytest.raises(Exception) as exc_info:
                await trading_service.place_order(risky_order)
            
            # 验证风险检查被调用
            assert len(risk_check_calls) > 0
            assert "风险限制" in str(exc_info.value)
    
    
    # === 实时风险监控集成测试 ===
    
    async def test_real_time_risk_monitoring_integration(self, integrated_environment):
        """测试实时风险监控集成"""
        env = integrated_environment
        risk_service = env['services']['risk']
        portfolio_service = env['services']['portfolio']
        
        portfolio_id = str(uuid.uuid4())
        risk_updates = []
        
        async def risk_update_handler(event_data):
            risk_updates.append(event_data)
        
        await env['event_bus'].subscribe('portfolio_risk_update', risk_update_handler)
        
        # 模拟组合价值变化
        position_updates = [
            {
                'portfolio_id': portfolio_id,
                'symbol': '000001.SZ',
                'price_change': Decimal('0.05'),  # 5%涨幅
                'new_value': Decimal('525000.00')
            }
        ]
        
        # 发布持仓更新事件
        for update in position_updates:
            await env['event_bus'].publish('position_value_update', update)
        
        # 等待风险重新计算
        await AsyncTestHelper.wait_for_condition(
            lambda: len(risk_updates) > 0,
            timeout=3.0
        )
        
        assert len(risk_updates) > 0
        risk_update = risk_updates[0]
        assert risk_update['portfolio_id'] == portfolio_id
        assert 'updated_var' in risk_update
    
    
    # === 服务依赖健康检查测试 ===
    
    async def test_service_dependency_health_check(self, integrated_environment):
        """测试服务依赖健康检查"""
        env = integrated_environment
        trading_service = env['services']['trading']
        
        # 交易服务依赖于市场数据、风险管理、组合管理服务
        dependencies = await trading_service.check_service_dependencies()
        
        assert 'market_data' in dependencies
        assert 'risk' in dependencies  
        assert 'portfolio' in dependencies
        
        # 所有依赖服务应该是健康状态
        for service_name, status in dependencies.items():
            assert status['status'] in ['healthy', 'degraded']
            assert 'last_check' in status
    
    
    async def test_cascading_failure_isolation(self, integrated_environment):
        """测试级联故障隔离"""
        env = integrated_environment
        
        # 模拟市场数据服务故障
        market_data_service = env['services']['market_data']
        
        with patch.object(market_data_service, 'health_check') as mock_health:
            mock_health.return_value = {
                'status': 'unhealthy',
                'error': '外部数据源连接失败',
                'timestamp': datetime.now()
            }
            
            # 更新服务状态
            await env['service_registry'].update_service_health('market_data', 'unhealthy')
            
            # 检查其他服务的响应
            trading_service = env['services']['trading']
            trading_health = await trading_service.health_check()
            
            # 交易服务应该进入降级模式
            assert trading_health['status'] == 'degraded'
            assert 'market_data服务不可用' in trading_health['message']
            
            # 但交易服务本身应该仍然可用（使用缓存数据）
            assert trading_service.is_running == True
    
    
    # === 数据一致性测试 ===
    
    async def test_cross_service_data_consistency(self, integrated_environment):
        """测试跨服务数据一致性"""
        env = integrated_environment
        portfolio_service = env['services']['portfolio']
        trading_service = env['services']['trading']
        risk_service = env['services']['risk']
        
        portfolio_id = str(uuid.uuid4())
        
        # 1. 创建组合
        portfolio_data = {
            'name': '一致性测试组合',
            'initial_capital': Decimal('1000000.00'),
            'portfolio_type': 'EQUITY'
        }
        
        created_portfolio = await portfolio_service.create_portfolio(portfolio_data)
        created_portfolio_id = created_portfolio['id']
        
        # 2. 执行多笔交易
        trades = [
            {
                'portfolio_id': created_portfolio_id,
                'symbol': '000001.SZ',
                'side': 'BUY',
                'quantity': 1000,
                'price': Decimal('10.00')
            },
            {
                'portfolio_id': created_portfolio_id,
                'symbol': '600519.SH',  
                'side': 'BUY',
                'quantity': 500,
                'price': Decimal('200.00')
            }
        ]
        
        with patch.object(trading_service, '_check_risk_limits') as mock_risk:
            mock_risk.return_value = True
            
            executed_orders = []
            for trade in trades:
                order_result = await trading_service.place_order(trade)
                executed_orders.append(order_result)
                
                # 模拟订单成交
                await trading_service._update_order_status(order_result['order_id'], 'FILLED')
        
        # 等待数据同步
        await asyncio.sleep(1)
        
        # 3. 验证数据一致性
        # 组合服务中的持仓
        portfolio_positions = await portfolio_service.get_positions(created_portfolio_id)
        
        # 交易服务中的持仓  
        trading_positions = await trading_service.get_positions(created_portfolio_id)
        
        # 风险服务中的风险计算基础
        risk_positions = await risk_service._get_portfolio_positions(created_portfolio_id)
        
        # 验证持仓一致性
        assert len(portfolio_positions) == len(trading_positions) == len(risk_positions)
        
        # 验证具体持仓数据一致性
        for symbol in ['000001.SZ', '600519.SH']:
            portfolio_pos = next((p for p in portfolio_positions if p['symbol'] == symbol), None)
            trading_pos = next((p for p in trading_positions if p['symbol'] == symbol), None)
            risk_pos = next((p for p in risk_positions if p['symbol'] == symbol), None)
            
            assert portfolio_pos is not None
            assert trading_pos is not None  
            assert risk_pos is not None
            
            # 数量应该一致
            assert portfolio_pos['quantity'] == trading_pos['quantity'] == risk_pos['quantity']
    
    
    # === 事务一致性测试 ===
    
    async def test_distributed_transaction_consistency(self, integrated_environment):
        """测试分布式事务一致性"""
        env = integrated_environment
        portfolio_service = env['services']['portfolio']
        trading_service = env['services']['trading']
        risk_service = env['services']['risk']
        
        portfolio_id = str(uuid.uuid4())
        
        # 模拟需要跨服务事务的操作：大额订单需要同时更新多个服务
        large_order = {
            'portfolio_id': portfolio_id,
            'symbol': '000001.SZ',
            'side': 'BUY',
            'quantity': 50000,  # 大额订单
            'price': Decimal('10.20'),
            'order_type': 'LIMIT'
        }
        
        transaction_events = []
        
        async def transaction_handler(event_data):
            transaction_events.append(event_data)
        
        await env['event_bus'].subscribe('transaction_status', transaction_handler)
        
        # 开始分布式事务
        with patch.object(trading_service, '_start_distributed_transaction') as mock_tx:
            mock_tx.return_value = str(uuid.uuid4())  # 事务ID
            
            # 模拟风险检查通过
            with patch.object(risk_service, 'check_pre_trade_risk') as mock_risk:
                mock_risk.return_value = {'approved': True}
                
                # 模拟资金检查通过
                with patch.object(portfolio_service, 'check_available_funds') as mock_funds:
                    mock_funds.return_value = {'sufficient': True, 'available': Decimal('600000.00')}
                    
                    # 执行跨服务操作
                    result = await trading_service.place_large_order(large_order)
                    
                    # 等待事务完成事件
                    await AsyncTestHelper.wait_for_condition(
                        lambda: any(e['event_type'] == 'transaction_completed' for e in transaction_events),
                        timeout=5.0
                    )
                    
                    completed_events = [e for e in transaction_events if e['event_type'] == 'transaction_completed']
                    assert len(completed_events) > 0
                    assert completed_events[0]['transaction_status'] == 'SUCCESS'
    
    
    # === 负载均衡测试 ===
    
    async def test_service_load_balancing(self, integrated_environment):
        """测试服务负载均衡"""
        env = integrated_environment
        
        # 模拟多个相同类型服务实例
        additional_market_data_services = []
        for i in range(3):
            service = AsyncMock()
            service.service_name = f'market_data_instance_{i}'
            service.health_check.return_value = {'status': 'healthy'}
            additional_market_data_services.append(service)
            
            await env['service_registry'].register_service({
                'service_name': f'market_data_instance_{i}',
                'service_type': 'MARKET_DATA',
                'endpoint': f'http://localhost:900{i}',
                'load_score': i * 0.2  # 不同负载
            })
        
        # 测试负载均衡选择
        selected_instances = []
        for _ in range(10):
            instance = await env['service_registry'].select_service_instance(
                'MARKET_DATA', 
                load_balancing_strategy='round_robin'
            )
            selected_instances.append(instance['service_name'])
        
        # 验证负载均衡效果
        unique_instances = set(selected_instances)
        assert len(unique_instances) >= 2, "负载均衡未正常工作"
    
    
    # === 服务通信性能测试 ===
    
    @pytest.mark.performance
    async def test_inter_service_communication_latency(self, integrated_environment, performance_benchmark):
        """测试服务间通信延迟"""
        env = integrated_environment
        
        # 测试EventBus消息传递延迟
        message_received = []
        
        async def latency_test_handler(event_data):
            receive_time = time.perf_counter()
            send_time = event_data['send_time']
            latency = receive_time - send_time
            message_received.append({
                'latency': latency,
                'event_data': event_data
            })
        
        await env['event_bus'].subscribe('latency_test', latency_test_handler)
        
        # 发送100个测试消息
        for i in range(100):
            test_data = {
                'message_id': i,
                'send_time': time.perf_counter(),
                'data': f'test_message_{i}'
            }
            
            await env['event_bus'].publish('latency_test', test_data)
        
        # 等待所有消息处理完成
        await AsyncTestHelper.wait_for_condition(
            lambda: len(message_received) >= 100,
            timeout=5.0
        )
        
        # 分析延迟性能
        latencies = [msg['latency'] for msg in message_received]
        avg_latency = sum(latencies) / len(latencies)
        max_latency = max(latencies)
        
        # 记录性能基准
        performance_benchmark.record_benchmark("event_bus_latency", avg_latency, 100)
        
        # 验证延迟要求
        # 平均延迟 < 1ms
        AssertionExtensions.assert_performance_within_bounds(
            avg_latency * 1000, 1.0, "EventBus消息延迟"
        )
        
        # 最大延迟 < 10ms
        AssertionExtensions.assert_performance_within_bounds(
            max_latency * 1000, 10.0, "EventBus最大延迟"
        )
    
    
    # === 服务编排测试 ===
    
    async def test_complete_trading_workflow_orchestration(self, integrated_environment):
        """测试完整交易工作流编排"""
        env = integrated_environment
        
        # 完整工作流：市场数据 → 信号生成 → 风险检查 → 订单执行 → 组合更新
        workflow_steps = []
        
        async def workflow_step_tracker(event_data):
            workflow_steps.append({
                'step': event_data.get('step'),
                'timestamp': datetime.now(),
                'data': event_data
            })
        
        await env['event_bus'].subscribe('workflow_step_completed', workflow_step_tracker)
        
        # 启动完整交易工作流
        workflow_data = {
            'workflow_id': str(uuid.uuid4()),
            'portfolio_id': str(uuid.uuid4()),
            'symbol': '000001.SZ',
            'signal_type': 'buy',
            'signal_strength': Decimal('0.8')
        }
        
        await env['event_bus'].publish('trading_workflow_start', workflow_data)
        
        # 等待工作流完成
        await AsyncTestHelper.wait_for_condition(
            lambda: len(workflow_steps) >= 4,  # 至少4个步骤
            timeout=10.0
        )
        
        # 验证工作流步骤完整性
        step_names = [step['step'] for step in workflow_steps]
        expected_steps = ['market_data_fetch', 'risk_check', 'order_placement', 'portfolio_update']
        
        for expected_step in expected_steps:
            assert expected_step in step_names, f"工作流缺少步骤: {expected_step}"
    
    
    # === 错误传播和恢复测试 ===
    
    async def test_error_propagation_and_recovery(self, integrated_environment):
        """测试错误传播和恢复机制"""
        env = integrated_environment
        
        error_events = []
        recovery_events = []
        
        async def error_handler(event_data):
            error_events.append(event_data)
        
        async def recovery_handler(event_data):
            recovery_events.append(event_data)
        
        await env['event_bus'].subscribe('service_error', error_handler)
        await env['event_bus'].subscribe('service_recovery', recovery_handler)
        
        # 模拟服务错误
        market_data_service = env['services']['market_data']
        
        # 模拟临时故障
        with patch.object(market_data_service, 'get_real_time_data') as mock_data:
            # 先失败几次
            call_count = 0
            def side_effect(symbol):
                nonlocal call_count
                call_count += 1
                if call_count <= 3:
                    raise Exception("临时数据源故障")
                return {
                    'symbol': symbol,
                    'price': Decimal('10.20'),
                    'timestamp': datetime.now()
                }
            
            mock_data.side_effect = side_effect
            
            # 触发多次调用（应该包含失败和恢复）
            try:
                await market_data_service.get_real_time_data('000001.SZ')
            except:
                pass  # 前几次失败是预期的
            
            # 最终应该恢复
            result = await market_data_service.get_real_time_data('000001.SZ')
            assert result is not None
            assert result['symbol'] == '000001.SZ'
    
    
    # === 服务版本兼容性测试 ===
    
    async def test_service_version_compatibility(self, integrated_environment):
        """测试服务版本兼容性"""
        env = integrated_environment
        
        # 模拟不同版本的服务
        service_versions = {
            'market_data': '1.2.0',
            'trading': '1.1.5', 
            'risk': '1.3.1',
            'portfolio': '1.0.8'
        }
        
        # 检查版本兼容性
        compatibility_results = []
        
        for service_name, version in service_versions.items():
            compatibility = await env['service_registry'].check_version_compatibility(
                service_name, version
            )
            compatibility_results.append(compatibility)
        
        # 所有服务版本应该兼容
        assert all(result['compatible'] for result in compatibility_results)
        
        # 验证没有弃用警告的关键不兼容
        critical_warnings = [
            result for result in compatibility_results 
            if result.get('warnings') and any('critical' in w.lower() for w in result['warnings'])
        ]
        assert len(critical_warnings) == 0, f"发现关键版本兼容性警告: {critical_warnings}"


@pytest.mark.integration
class TestWorkflowEngineIntegration:
    """工作流引擎集成测试"""
    
    @pytest.fixture
    async def workflow_environment(self, test_config, integrated_environment):
        """创建工作流测试环境"""
        env = integrated_environment
        
        # 创建工作流引擎
        workflow_engine = WorkflowEngine(config=test_config)
        workflow_engine._event_bus = env['event_bus']
        workflow_engine._service_registry = env['service_registry']
        
        await workflow_engine.startup()
        
        env['workflow_engine'] = workflow_engine
        
        yield env
        
        await workflow_engine.shutdown()
    
    
    async def test_portfolio_rebalancing_workflow(self, workflow_environment):
        """测试组合再平衡工作流"""
        env = workflow_environment
        workflow_engine = env['workflow_engine']
        
        # 定义再平衡工作流
        rebalancing_workflow = {
            'workflow_id': 'portfolio_rebalancing',
            'steps': [
                {
                    'name': 'get_current_positions',
                    'service': 'portfolio',
                    'method': 'get_positions'
                },
                {
                    'name': 'calculate_target_allocation',
                    'service': 'portfolio',
                    'method': 'calculate_optimal_allocation'
                },
                {
                    'name': 'check_rebalancing_risk',
                    'service': 'risk',
                    'method': 'assess_rebalancing_risk'
                },
                {
                    'name': 'execute_rebalancing_trades',
                    'service': 'trading',
                    'method': 'execute_rebalancing'
                }
            ]
        }
        
        await workflow_engine.register_workflow(rebalancing_workflow)
        
        # 启动工作流
        workflow_input = {
            'portfolio_id': str(uuid.uuid4()),
            'rebalancing_strategy': 'mean_reversion',
            'max_turnover': Decimal('0.20')  # 最大20%换手率
        }
        
        instance_id = await workflow_engine.start_workflow(
            'portfolio_rebalancing', 
            workflow_input
        )
        
        # 等待工作流完成
        await AsyncTestHelper.wait_for_condition(
            lambda: workflow_engine.get_workflow_status(instance_id)['status'] == 'completed',
            timeout=10.0
        )
        
        # 验证工作流结果
        final_status = await workflow_engine.get_workflow_status(instance_id)
        assert final_status['status'] == 'completed'
        assert 'result' in final_status
        assert final_status['result']['success'] == True


@pytest.mark.integration  
class TestServiceResilienceIntegration:
    """服务弹性集成测试"""
    
    async def test_circuit_breaker_coordination(self, integrated_environment):
        """测试熔断器协调"""
        env = integrated_environment
        trading_service = env['services']['trading']
        risk_service = env['services']['risk']
        
        # 模拟风险服务熔断
        with patch.object(risk_service, 'check_risk_limits') as mock_risk:
            mock_risk.side_effect = Exception("风险服务过载")
            
            # 多次调用触发熔断
            for _ in range(5):
                try:
                    await trading_service._check_order_risk('000001.SZ')
                except:
                    pass
            
            # 验证熔断状态
            circuit_status = await trading_service._get_circuit_breaker_status('risk_service')
            assert circuit_status['state'] == 'OPEN'
            
            # 熔断期间应该使用降级策略
            degraded_result = await trading_service._check_order_risk_with_fallback('000001.SZ')
            assert degraded_result['risk_check'] == 'degraded'
            assert degraded_result['fallback_used'] == True
    
    
    async def test_graceful_degradation_chain(self, integrated_environment):
        """测试优雅降级链"""
        env = integrated_environment
        
        # 模拟服务链式降级
        # 数据服务故障 → 使用缓存数据 → 策略服务降级 → 交易服务谨慎模式
        
        degradation_events = []
        
        async def degradation_handler(event_data):
            degradation_events.append(event_data)
        
        await env['event_bus'].subscribe('service_degradation', degradation_handler)
        
        # 触发数据服务故障
        market_data_service = env['services']['market_data']
        with patch.object(market_data_service, '_external_data_available') as mock_data:
            mock_data.return_value = False
            
            # 应该触发降级事件链
            await market_data_service._handle_data_source_failure()
            
            # 等待降级事件传播
            await AsyncTestHelper.wait_for_condition(
                lambda: len(degradation_events) > 0,
                timeout=3.0
            )
            
            assert len(degradation_events) > 0
            assert degradation_events[0]['service'] == 'market_data'
            assert degradation_events[0]['degradation_level'] == 'cache_only'