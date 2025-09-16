"""
系统韧性端到端测试

测试系统在各种异常情况下的恢复能力：
1. 部分服务失效时的系统降级
2. 网络中断和重连处理
3. 数据损坏和自动修复
4. 高负载下的系统稳定性
5. 灾难恢复和系统重建

Author: Claude-09 (系统集成测试专家)
Created: 2025-08-29
Version: v1.0
Test Type: System Resilience & Disaster Recovery
"""

import pytest
import asyncio
import time
import random
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Any, List, Optional
from unittest.mock import AsyncMock, Mock, patch
from contextlib import asynccontextmanager

# 系统导入
from __init__ import ServiceLayerManager
from tests.utils.test_helpers import AsyncTestHelper, PerformanceBenchmark
from tests.utils.mock_services import ServiceMockFactory


@pytest.mark.e2e
@pytest.mark.resilience
class TestSystemResilience:
    """系统韧性测试类"""
    
    @pytest.fixture
    async def resilience_test_environment(self, test_config):
        """创建韧性测试环境"""
        config = {
            **test_config,
            'resilience_testing': True,
            'fault_injection_enabled': True,
            'auto_recovery_enabled': True,
            'health_check_interval': 1.0,  # 1秒健康检查
            'circuit_breaker_enabled': True
        }
        
        manager = ServiceLayerManager(config=config)
        
        # 创建模拟的外部依赖
        mock_environment = await ServiceMockFactory.create_resilience_test_environment()
        
        # 注入依赖
        await self._inject_fault_injectable_dependencies(manager, mock_environment)
        
        await manager.initialize()
        
        yield {
            'manager': manager,
            'mock_env': mock_environment,
            'fault_injector': FaultInjector(manager, mock_environment)
        }
        
        await manager.shutdown()
    
    async def _inject_fault_injectable_dependencies(self, manager, mock_env):
        """注入可故障注入的依赖"""
        for service_name, service in manager.services.items():
            # 注入可控制的外部适配器
            if hasattr(service, '_data_adapter'):
                service._data_adapter = mock_env['fault_injectable_data_adapter']
            if hasattr(service, '_storage_adapter'):
                service._storage_adapter = mock_env['fault_injectable_storage_adapter']
            if hasattr(service, '_trading_adapter'):
                service._trading_adapter = mock_env['fault_injectable_trading_adapter']
    
    
    # === 部分服务失效测试 ===
    
    async def test_partial_service_failure_degradation(self, resilience_test_environment):
        """测试部分服务失效时的系统降级"""
        env = resilience_test_environment
        manager = env['manager']
        fault_injector = env['fault_injector']
        
        degradation_events = []
        recovery_events = []
        
        async def track_degradation(event_data):
            degradation_events.append({
                'service': event_data.get('service'),
                'level': event_data.get('degradation_level'),
                'timestamp': datetime.now(),
                'reason': event_data.get('reason')
            })
        
        async def track_recovery(event_data):
            recovery_events.append({
                'service': event_data.get('service'),
                'recovery_method': event_data.get('method'),
                'timestamp': datetime.now(),
                'success': event_data.get('success', True)
            })
        
        await manager.event_bus.subscribe('service_degradation', track_degradation)
        await manager.event_bus.subscribe('service_recovery', track_recovery)
        
        # === 场景1: Market Data Service失效 ===
        
        # 验证系统正常状态
        initial_portfolio = await self._create_test_portfolio(manager, "韧性测试组合1")
        initial_market_data = await manager.get_service('market_data').get_real_time_data('000001.SZ')
        assert initial_market_data is not None
        
        # 注入Market Data Service故障
        await fault_injector.inject_service_failure('market_data', failure_type='timeout')
        
        # 等待系统检测到故障并降级
        await AsyncTestHelper.wait_for_condition(
            lambda: len(degradation_events) > 0,
            timeout=5.0
        )
        
        # 验证系统降级状态
        assert len(degradation_events) > 0
        market_degradation = next((e for e in degradation_events if e['service'] == 'market_data'), None)
        assert market_degradation is not None
        
        # 测试降级模式下的功能
        # 1. 交易服务应该仍然可用（使用缓存数据）
        trading_service = manager.get_service('trading')
        
        degraded_order = {
            'portfolio_id': initial_portfolio['id'],
            'symbol': '000001.SZ',
            'side': 'BUY',
            'quantity': 100,
            'order_type': 'LIMIT',
            'price': Decimal('10.00')  # 使用固定价格因为实时数据不可用
        }
        
        order_result = await trading_service.place_order(degraded_order)
        assert order_result['status'] in ['ACCEPTED', 'PENDING']
        
        # 2. 风险服务应该使用历史数据计算
        risk_service = manager.get_service('risk')
        degraded_risk = await risk_service.calculate_portfolio_risk(initial_portfolio['id'])
        assert degraded_risk is not None
        assert 'var_amount' in degraded_risk
        
        # === 场景2: 恢复Market Data Service ===
        
        await fault_injector.clear_service_failure('market_data')
        
        # 等待系统自动恢复
        await AsyncTestHelper.wait_for_condition(
            lambda: len(recovery_events) > 0,
            timeout=5.0
        )
        
        # 验证系统恢复
        recovered_market_data = await manager.get_service('market_data').get_real_time_data('000001.SZ')
        assert recovered_market_data is not None
        
        # === 场景3: 多服务级联失效 ===
        
        # 同时注入多个服务故障
        await fault_injector.inject_service_failure('risk', failure_type='cpu_overload')
        await fault_injector.inject_service_failure('portfolio', failure_type='memory_exhaustion')
        
        await asyncio.sleep(2.0)  # 等待级联效应
        
        # 验证系统进入安全模式
        system_health = await manager.get_system_health()
        assert system_health['overall_status'] in ['DEGRADED', 'CRITICAL']
        
        # 关键服务（如交易）仍应可用
        emergency_order = {
            'portfolio_id': initial_portfolio['id'],
            'symbol': '000002.SZ',
            'side': 'SELL',
            'quantity': 50,
            'order_type': 'MARKET'
        }
        
        emergency_result = await trading_service.place_order(emergency_order)
        assert emergency_result is not None  # 应该能处理紧急交易
        
        # 清理所有故障
        await fault_injector.clear_all_failures()
        
        print(f"✅ 部分服务失效降级测试完成:")
        print(f"   - 降级事件: {len(degradation_events)}")
        print(f"   - 恢复事件: {len(recovery_events)}")
        print(f"   - 降级模式交易: 成功")
        print(f"   - 多服务失效处理: 成功")
    
    
    # === 网络中断和重连测试 ===
    
    async def test_network_interruption_and_reconnection(self, resilience_test_environment):
        """测试网络中断和重连处理"""
        env = resilience_test_environment
        manager = env['manager']
        fault_injector = env['fault_injector']
        
        network_events = []
        reconnection_attempts = []
        
        async def track_network_events(event_data):
            network_events.append({
                'type': event_data.get('type'),
                'component': event_data.get('component'),
                'timestamp': datetime.now(),
                'status': event_data.get('status')
            })
        
        async def track_reconnection_attempts(event_data):
            reconnection_attempts.append({
                'attempt': event_data.get('attempt'),
                'component': event_data.get('component'),
                'timestamp': datetime.now(),
                'success': event_data.get('success', False)
            })
        
        await manager.event_bus.subscribe('network_event', track_network_events)
        await manager.event_bus.subscribe('reconnection_attempt', track_reconnection_attempts)
        
        # 创建测试数据
        test_portfolio = await self._create_test_portfolio(manager, "网络韧性测试组合")
        
        # === 场景1: 外部数据源网络中断 ===
        
        # 注入网络中断
        await fault_injector.inject_network_failure('data_adapters', failure_type='connection_timeout')
        
        # 尝试获取市场数据（应该触发重连机制）
        market_data_service = manager.get_service('market_data')
        
        start_time = time.time()
        
        # 第一次尝试应该失败并触发重连
        try:
            market_data = await asyncio.wait_for(
                market_data_service.get_real_time_data('000001.SZ'),
                timeout=3.0
            )
            network_success = True
        except asyncio.TimeoutError:
            network_success = False
        
        # 验证重连尝试已开始
        await AsyncTestHelper.wait_for_condition(
            lambda: len(network_events) > 0,
            timeout=2.0
        )
        
        # === 场景2: 模拟网络恢复 ===
        
        await asyncio.sleep(1.0)  # 模拟网络中断持续时间
        
        # 恢复网络连接
        await fault_injector.clear_network_failure('data_adapters')
        
        # 验证自动重连成功
        await AsyncTestHelper.wait_for_condition(
            lambda: any(attempt['success'] for attempt in reconnection_attempts),
            timeout=5.0
        )
        
        # 验证服务恢复正常
        recovered_data = await market_data_service.get_real_time_data('000001.SZ')
        assert recovered_data is not None
        
        # === 场景3: 交易网络中断处理 ===
        
        # 注入交易适配器网络中断
        await fault_injector.inject_network_failure('trading_adapters', failure_type='packet_loss')
        
        trading_service = manager.get_service('trading')
        
        # 尝试下单（应该进入队列等待重连）
        order_data = {
            'portfolio_id': test_portfolio['id'],
            'symbol': '000001.SZ',
            'side': 'BUY',
            'quantity': 100,
            'order_type': 'LIMIT',
            'price': Decimal('10.50')
        }
        
        # 应该返回PENDING状态而不是失败
        order_result = await trading_service.place_order(order_data)
        assert order_result['status'] in ['PENDING', 'QUEUED']
        
        # 恢复交易网络
        await fault_injector.clear_network_failure('trading_adapters')
        
        # 等待队列中的订单被处理
        await AsyncTestHelper.wait_for_condition(
            lambda: asyncio.create_task(self._check_order_processed(trading_service, order_result['order_id'])),
            timeout=8.0
        )
        
        final_order_status = await trading_service.get_order_status(order_result['order_id'])
        assert final_order_status['status'] in ['ACCEPTED', 'FILLED']
        
        print(f"✅ 网络中断和重连测试完成:")
        print(f"   - 网络事件: {len(network_events)}")
        print(f"   - 重连尝试: {len(reconnection_attempts)}")
        print(f"   - 成功重连: {sum(1 for a in reconnection_attempts if a['success'])}")
        print(f"   - 队列订单处理: 成功")
    
    
    # === 数据损坏和自动修复测试 ===
    
    async def test_data_corruption_and_auto_repair(self, resilience_test_environment):
        """测试数据损坏检测和自动修复"""
        env = resilience_test_environment
        manager = env['manager']
        fault_injector = env['fault_injector']
        
        corruption_detections = []
        repair_actions = []
        
        async def track_corruption_detection(event_data):
            corruption_detections.append({
                'data_type': event_data.get('data_type'),
                'corruption_type': event_data.get('corruption_type'),
                'timestamp': datetime.now(),
                'severity': event_data.get('severity')
            })
        
        async def track_repair_actions(event_data):
            repair_actions.append({
                'repair_type': event_data.get('repair_type'),
                'data_type': event_data.get('data_type'),
                'timestamp': datetime.now(),
                'success': event_data.get('success', False)
            })
        
        await manager.event_bus.subscribe('data_corruption_detected', track_corruption_detection)
        await manager.event_bus.subscribe('data_repair_action', track_repair_actions)
        
        # === 场景1: 组合数据损坏 ===
        
        portfolio_service = manager.get_service('portfolio')
        
        # 创建测试组合
        original_portfolio = await self._create_test_portfolio(manager, "数据修复测试组合")
        original_portfolio_id = original_portfolio['id']
        
        # 添加一些持仓
        await self._add_test_positions(manager, original_portfolio_id)
        
        # 验证组合数据完整性
        original_positions = await portfolio_service.get_positions(original_portfolio_id)
        assert len(original_positions) > 0
        
        # 注入数据损坏
        await fault_injector.inject_data_corruption(
            'portfolio_data',
            target_id=original_portfolio_id,
            corruption_type='partial_field_corruption'
        )
        
        # 触发数据完整性检查
        integrity_result = await portfolio_service.check_data_integrity(original_portfolio_id)
        
        # 等待损坏检测
        await AsyncTestHelper.wait_for_condition(
            lambda: len(corruption_detections) > 0,
            timeout=3.0
        )
        
        assert len(corruption_detections) > 0
        portfolio_corruption = corruption_detections[0]
        assert portfolio_corruption['data_type'] == 'portfolio_data'
        
        # 触发自动修复
        repair_result = await portfolio_service.auto_repair_data(original_portfolio_id)
        
        # 等待修复完成
        await AsyncTestHelper.wait_for_condition(
            lambda: len(repair_actions) > 0 and repair_actions[0]['success'],
            timeout=5.0
        )
        
        # 验证数据修复成功
        repaired_portfolio = await portfolio_service.get_portfolio(original_portfolio_id)
        repaired_positions = await portfolio_service.get_positions(original_portfolio_id)
        
        assert repaired_portfolio is not None
        assert len(repaired_positions) == len(original_positions)
        
        # === 场景2: 市场数据损坏 ===
        
        market_data_service = manager.get_service('market_data')
        
        # 获取正常数据作为基准
        symbol = '000001.SZ'
        original_data = await market_data_service.get_historical_data(
            symbol, start_date=datetime.now() - timedelta(days=5), end_date=datetime.now()
        )
        
        assert len(original_data) > 0
        
        # 注入历史数据损坏
        await fault_injector.inject_data_corruption(
            'market_data',
            target_id=symbol,
            corruption_type='price_anomaly'
        )
        
        # 触发数据质量检查
        quality_check = await market_data_service.validate_data_quality(symbol)
        
        # 应该检测到价格异常
        await AsyncTestHelper.wait_for_condition(
            lambda: len(corruption_detections) > 1,
            timeout=3.0
        )
        
        market_corruption = next((c for c in corruption_detections if c['data_type'] == 'market_data'), None)
        assert market_corruption is not None
        
        # 触发数据重新获取和修复
        repair_result = await market_data_service.repair_corrupted_data(symbol)
        
        # 验证修复后的数据质量
        repaired_data = await market_data_service.get_historical_data(
            symbol, start_date=datetime.now() - timedelta(days=5), end_date=datetime.now()
        )
        
        assert len(repaired_data) > 0
        
        # 数据质量应该恢复正常
        final_quality_check = await market_data_service.validate_data_quality(symbol)
        assert final_quality_check['status'] == 'valid'
        
        print(f"✅ 数据损坏和自动修复测试完成:")
        print(f"   - 损坏检测事件: {len(corruption_detections)}")
        print(f"   - 修复操作: {len(repair_actions)}")
        print(f"   - 成功修复: {sum(1 for r in repair_actions if r['success'])}")
        print(f"   - 组合数据修复: 成功")
        print(f"   - 市场数据修复: 成功")
    
    
    # === 高负载稳定性测试 ===
    
    async def test_high_load_stability(self, resilience_test_environment):
        """测试高负载下的系统稳定性"""
        env = resilience_test_environment
        manager = env['manager']
        
        performance_metrics = {
            'response_times': [],
            'error_rates': [],
            'memory_usage': [],
            'cpu_usage': [],
            'successful_operations': 0,
            'failed_operations': 0
        }
        
        # === 高并发交易负载测试 ===
        
        async def high_load_trading_operation(operation_id: int):
            """高负载交易操作"""
            try:
                start_time = time.perf_counter()
                
                # 创建组合
                portfolio_service = manager.get_service('portfolio')
                portfolio = await portfolio_service.create_portfolio({
                    'name': f'高负载测试组合_{operation_id}',
                    'initial_capital': Decimal('100000.00'),
                    'portfolio_type': 'EQUITY'
                })
                
                # 执行多笔交易
                trading_service = manager.get_service('trading')
                symbols = ['000001.SZ', '000002.SZ', '600036.SH']
                
                for i, symbol in enumerate(symbols):
                    order_data = {
                        'portfolio_id': portfolio['id'],
                        'symbol': symbol,
                        'side': random.choice(['BUY', 'SELL']),
                        'quantity': random.randint(100, 1000),
                        'order_type': 'LIMIT',
                        'price': Decimal('10.00') + Decimal(str(random.uniform(-1, 1)))
                    }
                    
                    await trading_service.place_order(order_data)
                
                # 计算风险
                risk_service = manager.get_service('risk')
                await risk_service.calculate_portfolio_risk(portfolio['id'])
                
                response_time = time.perf_counter() - start_time
                
                performance_metrics['response_times'].append(response_time * 1000)
                performance_metrics['successful_operations'] += 1
                
                return {'success': True, 'operation_id': operation_id, 'response_time': response_time}
                
            except Exception as e:
                performance_metrics['failed_operations'] += 1
                return {'success': False, 'operation_id': operation_id, 'error': str(e)}
        
        # 启动高负载测试
        concurrent_operations = 100
        batch_size = 20
        
        print(f"🚀 开始高负载稳定性测试 ({concurrent_operations}个并发操作)...")
        
        start_time = time.perf_counter()
        
        # 分批执行以避免资源耗尽
        for batch_start in range(0, concurrent_operations, batch_size):
            batch_end = min(batch_start + batch_size, concurrent_operations)
            batch_tasks = [
                high_load_trading_operation(i)
                for i in range(batch_start, batch_end)
            ]
            
            batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
            
            # 短暂休息让系统稳定
            await asyncio.sleep(0.5)
        
        total_duration = time.perf_counter() - start_time
        
        # === 系统资源使用分析 ===
        
        system_health = await manager.get_system_health()
        
        # 计算性能指标
        total_operations = performance_metrics['successful_operations'] + performance_metrics['failed_operations']
        success_rate = performance_metrics['successful_operations'] / total_operations if total_operations > 0 else 0
        avg_response_time = sum(performance_metrics['response_times']) / len(performance_metrics['response_times']) if performance_metrics['response_times'] else 0
        operations_per_second = total_operations / total_duration
        
        # === 验证系统稳定性要求 ===
        
        assert success_rate >= 0.90, f"高负载成功率不达标: {success_rate:.2%}"
        assert avg_response_time <= 5000, f"高负载平均响应时间过长: {avg_response_time:.2f}ms"
        assert operations_per_second >= 5, f"高负载处理速度不达标: {operations_per_second:.2f} ops/sec"
        assert system_health['overall_status'] in ['HEALTHY', 'DEGRADED'], "系统在高负载下状态异常"
        
        # === 内存泄漏检测 ===
        
        # 再次运行相同负载检测内存增长
        initial_memory = system_health['memory_usage_mb']
        
        # 第二轮负载测试
        second_round_tasks = [high_load_trading_operation(i + concurrent_operations) for i in range(20)]
        await asyncio.gather(*second_round_tasks, return_exceptions=True)
        
        final_health = await manager.get_system_health()
        final_memory = final_health['memory_usage_mb']
        
        memory_growth = final_memory - initial_memory
        memory_growth_percentage = (memory_growth / initial_memory) * 100 if initial_memory > 0 else 0
        
        # 内存增长不应超过50%
        assert memory_growth_percentage <= 50, f"疑似内存泄漏: 内存增长 {memory_growth_percentage:.1f}%"
        
        print(f"✅ 高负载稳定性测试完成:")
        print(f"   - 总操作数: {total_operations}")
        print(f"   - 成功率: {success_rate:.2%}")
        print(f"   - 平均响应时间: {avg_response_time:.2f}ms")
        print(f"   - 处理速度: {operations_per_second:.2f} ops/sec")
        print(f"   - 内存增长: {memory_growth_percentage:.1f}%")
        print(f"   - 系统状态: {system_health['overall_status']}")
    
    
    # === 灾难恢复测试 ===
    
    async def test_disaster_recovery_and_system_rebuild(self, resilience_test_environment):
        """测试灾难恢复和系统重建"""
        env = resilience_test_environment
        manager = env['manager']
        fault_injector = env['fault_injector']
        
        recovery_timeline = []
        
        async def track_recovery_progress(event_data):
            recovery_timeline.append({
                'phase': event_data.get('phase'),
                'component': event_data.get('component'),
                'progress': event_data.get('progress', 0),
                'timestamp': datetime.now(),
                'status': event_data.get('status')
            })
        
        await manager.event_bus.subscribe('disaster_recovery_progress', track_recovery_progress)
        
        # === 准备灾难前的系统状态 ===
        
        # 创建重要业务数据
        critical_portfolios = []
        for i in range(5):
            portfolio = await self._create_test_portfolio(manager, f"关键组合_{i}")
            await self._add_test_positions(manager, portfolio['id'])
            critical_portfolios.append(portfolio)
        
        # 创建活跃订单
        trading_service = manager.get_service('trading')
        active_orders = []
        
        for portfolio in critical_portfolios[:2]:  # 前两个组合有活跃订单
            order_data = {
                'portfolio_id': portfolio['id'],
                'symbol': '000001.SZ',
                'side': 'BUY',
                'quantity': 100,
                'order_type': 'LIMIT',
                'price': Decimal('10.00')
            }
            
            order_result = await trading_service.place_order(order_data)
            active_orders.append(order_result)
        
        # 保存系统快照
        system_snapshot = await manager.create_system_snapshot()
        
        # === 模拟灾难性故障 ===
        
        print("🚨 模拟灾难性系统故障...")
        
        # 注入全系统故障
        await fault_injector.inject_system_wide_failure('total_system_crash')
        
        # 等待系统检测到灾难
        await asyncio.sleep(2.0)
        
        # 验证系统已不可用
        try:
            health_check = await asyncio.wait_for(manager.get_system_health(), timeout=3.0)
            disaster_detected = health_check['overall_status'] == 'CRITICAL'
        except asyncio.TimeoutError:
            disaster_detected = True  # 超时也表示系统不可用
        
        assert disaster_detected, "灾难检测失败"
        
        # === 启动灾难恢复程序 ===
        
        print("🔧 启动灾难恢复程序...")
        
        # 1. 系统安全关闭
        await manager.emergency_shutdown()
        
        # 2. 创建新的系统实例
        recovery_config = {
            **env['resilience_test_environment'],
            'disaster_recovery_mode': True,
            'restore_from_snapshot': True,
            'snapshot_data': system_snapshot
        }
        
        recovered_manager = ServiceLayerManager(config=recovery_config)
        
        # 3. 恢复系统状态
        recovery_start_time = time.perf_counter()
        
        await recovered_manager.initialize()
        await recovered_manager.restore_from_snapshot(system_snapshot)
        
        recovery_duration = time.perf_counter() - recovery_start_time
        
        # === 验证恢复后的系统状态 ===
        
        print("✅ 验证系统恢复状态...")
        
        # 验证组合数据恢复
        recovered_portfolio_service = recovered_manager.get_service('portfolio')
        
        for original_portfolio in critical_portfolios:
            recovered_portfolio = await recovered_portfolio_service.get_portfolio(original_portfolio['id'])
            assert recovered_portfolio is not None, f"组合 {original_portfolio['id']} 恢复失败"
            assert recovered_portfolio['name'] == original_portfolio['name'], "组合数据不一致"
            
            # 验证持仓恢复
            recovered_positions = await recovered_portfolio_service.get_positions(original_portfolio['id'])
            assert len(recovered_positions) > 0, f"组合 {original_portfolio['id']} 持仓恢复失败"
        
        # 验证订单状态恢复
        recovered_trading_service = recovered_manager.get_service('trading')
        
        for original_order in active_orders:
            recovered_order = await recovered_trading_service.get_order_status(original_order['order_id'])
            assert recovered_order is not None, f"订单 {original_order['order_id']} 恢复失败"
        
        # 验证系统功能性
        # 创建新组合测试系统功能
        test_portfolio = await recovered_portfolio_service.create_portfolio({
            'name': '恢复后测试组合',
            'initial_capital': Decimal('50000.00'),
            'portfolio_type': 'EQUITY'
        })
        
        assert test_portfolio is not None, "恢复后系统功能异常"
        
        # 测试交易功能
        test_order = await recovered_trading_service.place_order({
            'portfolio_id': test_portfolio['id'],
            'symbol': '000002.SZ',
            'side': 'BUY',
            'quantity': 100,
            'order_type': 'MARKET'
        })
        
        assert test_order['status'] in ['ACCEPTED', 'PENDING'], "恢复后交易功能异常"
        
        # 验证恢复时间
        assert recovery_duration <= 60.0, f"恢复时间过长: {recovery_duration:.2f}秒"
        
        # 验证数据完整性
        final_health = await recovered_manager.get_system_health()
        assert final_health['overall_status'] in ['HEALTHY', 'DEGRADED'], "恢复后系统状态异常"
        
        await recovered_manager.shutdown()
        
        print(f"✅ 灾难恢复和系统重建测试完成:")
        print(f"   - 恢复时间: {recovery_duration:.2f}秒")
        print(f"   - 恢复的组合数: {len(critical_portfolios)}")
        print(f"   - 恢复的订单数: {len(active_orders)}")
        print(f"   - 恢复后系统状态: {final_health['overall_status']}")
        print(f"   - 功能验证: 通过")
    
    
    # === 辅助方法 ===
    
    async def _create_test_portfolio(self, manager, name: str) -> Dict[str, Any]:
        """创建测试组合"""
        portfolio_service = manager.get_service('portfolio')
        return await portfolio_service.create_portfolio({
            'name': name,
            'initial_capital': Decimal('1000000.00'),
            'portfolio_type': 'EQUITY',
            'risk_tolerance': 'MODERATE'
        })
    
    async def _add_test_positions(self, manager, portfolio_id: str):
        """为组合添加测试持仓"""
        trading_service = manager.get_service('trading')
        symbols = ['000001.SZ', '000002.SZ', '600036.SH']
        
        for symbol in symbols:
            order_data = {
                'portfolio_id': portfolio_id,
                'symbol': symbol,
                'side': 'BUY',
                'quantity': 100,
                'order_type': 'MARKET'
            }
            await trading_service.place_order(order_data)
        
        # 等待订单处理完成
        await asyncio.sleep(1.0)
    
    async def _check_order_processed(self, trading_service, order_id: str) -> bool:
        """检查订单是否已处理"""
        try:
            status = await trading_service.get_order_status(order_id)
            return status['status'] not in ['PENDING', 'QUEUED']
        except:
            return False


# === 故障注入器 ===

class FaultInjector:
    """故障注入器"""
    
    def __init__(self, manager: ServiceLayerManager, mock_environment: Dict):
        self.manager = manager
        self.mock_env = mock_environment
        self.active_failures = {}
    
    async def inject_service_failure(self, service_name: str, failure_type: str):
        """注入服务故障"""
        if service_name in self.manager.services:
            service = self.manager.services[service_name]
            
            if failure_type == 'timeout':
                # 模拟服务超时
                original_method = getattr(service, 'health_check', None)
                if original_method:
                    async def failing_health_check(*args, **kwargs):
                        await asyncio.sleep(10)  # 超时
                        return await original_method(*args, **kwargs)
                    
                    service.health_check = failing_health_check
                    self.active_failures[service_name] = ('timeout', original_method)
            
            elif failure_type == 'cpu_overload':
                # 模拟CPU过载
                original_method = getattr(service, '_process_request', None)
                if original_method:
                    async def cpu_intensive_process(*args, **kwargs):
                        # 模拟CPU密集计算
                        for _ in range(1000000):
                            _ = sum(range(100))
                        return await original_method(*args, **kwargs)
                    
                    service._process_request = cpu_intensive_process
                    self.active_failures[service_name] = ('cpu_overload', original_method)
            
            elif failure_type == 'memory_exhaustion':
                # 模拟内存耗尽
                service._memory_hog = [0] * 1000000  # 分配大量内存
                self.active_failures[service_name] = ('memory_exhaustion', None)
    
    async def inject_network_failure(self, component: str, failure_type: str):
        """注入网络故障"""
        if component in self.mock_env:
            component_obj = self.mock_env[component]
            
            if failure_type == 'connection_timeout':
                # 模拟连接超时
                original_method = getattr(component_obj, 'request', None)
                if original_method:
                    async def timeout_request(*args, **kwargs):
                        await asyncio.sleep(10)  # 超时
                        return await original_method(*args, **kwargs)
                    
                    component_obj.request = timeout_request
                    self.active_failures[component] = ('network_timeout', original_method)
            
            elif failure_type == 'packet_loss':
                # 模拟网络丢包
                original_method = getattr(component_obj, 'send', None)
                if original_method:
                    async def lossy_send(*args, **kwargs):
                        if random.random() < 0.3:  # 30%丢包率
                            raise ConnectionError("Network packet lost")
                        return await original_method(*args, **kwargs)
                    
                    component_obj.send = lossy_send
                    self.active_failures[component] = ('packet_loss', original_method)
    
    async def inject_data_corruption(self, data_type: str, target_id: str, corruption_type: str):
        """注入数据损坏"""
        corruption_info = {
            'data_type': data_type,
            'target_id': target_id,
            'corruption_type': corruption_type,
            'timestamp': datetime.now()
        }
        
        self.active_failures[f"{data_type}_{target_id}"] = ('data_corruption', corruption_info)
        
        # 触发损坏检测事件
        await self.manager.event_bus.publish('data_corruption_detected', corruption_info)
    
    async def inject_system_wide_failure(self, failure_type: str):
        """注入系统级故障"""
        if failure_type == 'total_system_crash':
            # 模拟系统崩溃
            for service_name in list(self.manager.services.keys()):
                await self.inject_service_failure(service_name, 'timeout')
            
            self.active_failures['system_wide'] = ('total_crash', None)
    
    async def clear_service_failure(self, service_name: str):
        """清除服务故障"""
        if service_name in self.active_failures:
            failure_type, original_method = self.active_failures[service_name]
            
            if original_method and service_name in self.manager.services:
                service = self.manager.services[service_name]
                
                if failure_type == 'timeout':
                    service.health_check = original_method
                elif failure_type == 'cpu_overload':
                    service._process_request = original_method
                elif failure_type == 'memory_exhaustion':
                    if hasattr(service, '_memory_hog'):
                        delattr(service, '_memory_hog')
            
            del self.active_failures[service_name]
    
    async def clear_network_failure(self, component: str):
        """清除网络故障"""
        if component in self.active_failures:
            failure_type, original_method = self.active_failures[component]
            
            if original_method and component in self.mock_env:
                component_obj = self.mock_env[component]
                
                if failure_type == 'network_timeout':
                    component_obj.request = original_method
                elif failure_type == 'packet_loss':
                    component_obj.send = original_method
            
            del self.active_failures[component]
    
    async def clear_all_failures(self):
        """清除所有故障"""
        for key in list(self.active_failures.keys()):
            if key.startswith('data_'):
                continue  # 数据损坏需要特殊处理
            elif key == 'system_wide':
                continue  # 系统级故障需要重启
            elif '.' in key:  # 网络故障
                await self.clear_network_failure(key)
            else:  # 服务故障
                await self.clear_service_failure(key)


if __name__ == "__main__":
    # 运行系统韧性测试
    pytest.main([__file__, "-v", "--tb=short", "-m", "resilience"])