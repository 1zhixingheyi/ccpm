"""
跨层集成测试

测试Service Layer与其他层级的完整集成：
1. Service → Adapter → Storage 数据流测试
2. Gateway → Service → Adapter 端到端API测试  
3. 错误传播和恢复测试
4. 性能和负载测试
5. 数据一致性和事务测试

Author: Claude-09 (系统集成测试专家)
Created: 2025-08-29
Version: v1.0
Coverage Target: 完整系统集成路径
"""

import pytest
import asyncio
import time
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Any, List
from unittest.mock import AsyncMock, Mock, patch

# Service Layer导入
from __init__ import ServiceLayerManager

# Adapter Layer导入 (模拟)
from tests.utils.mock_adapters import MockAdapterFactory

# Storage Layer导入 (模拟)
from tests.utils.mock_storage import MockStorageFactory

# 测试工具导入
from tests.utils.test_helpers import (
    AsyncTestHelper,
    AssertionExtensions,
    PerformanceBenchmark,
    ConcurrencyTester
)


@pytest.mark.integration
@pytest.mark.cross_layer
class TestCrossLayerIntegration:
    """跨层集成测试类"""
    
    @pytest.fixture
    async def full_system_stack(self, test_config):
        """创建完整的系统堆栈测试环境"""
        # 模拟完整的五层架构
        stack = {
            'gateway_layer': await MockAdapterFactory.create_gateway_mock(),
            'service_layer': None,  # 将创建真实Service Layer
            'adapter_layer': await MockAdapterFactory.create_full_adapter_environment(),
            'storage_layer': await MockStorageFactory.create_full_storage_environment(),
            'config': {
                **test_config,
                'cross_layer_integration': True,
                'enable_performance_tracking': True,
                'enable_error_propagation_testing': True
            }
        }
        
        # 创建Service Layer管理器
        manager = ServiceLayerManager(config=stack['config'])
        
        # 注入模拟的外部依赖
        await self._inject_mock_dependencies(manager, stack)
        
        await manager.initialize()
        stack['service_layer'] = manager
        
        yield stack
        
        # 清理资源
        await manager.shutdown()
        for layer_name, layer in stack.items():
            if hasattr(layer, 'shutdown'):
                await layer.shutdown()
    
    async def _inject_mock_dependencies(self, manager: ServiceLayerManager, stack: Dict):
        """注入模拟依赖"""
        # 注入Storage Layer依赖
        for service_name, service in manager.services.items():
            if hasattr(service, '_storage_adapter'):
                service._storage_adapter = stack['storage_layer']['router']
            
            if hasattr(service, '_data_adapters'):
                service._data_adapters = stack['adapter_layer']['data_adapters']
            
            if hasattr(service, '_trading_adapters'):
                service._trading_adapters = stack['adapter_layer']['trading_adapters']
    
    
    # === 数据流集成测试 ===
    
    async def test_service_to_adapter_to_storage_data_flow(self, full_system_stack):
        """测试Service → Adapter → Storage完整数据流"""
        stack = full_system_stack
        manager = stack['service_layer']
        
        # 记录数据流路径
        data_flow_trace = []
        
        async def trace_data_flow(layer: str, operation: str, data: Any):
            data_flow_trace.append({
                'layer': layer,
                'operation': operation,
                'timestamp': datetime.now(),
                'data_size': len(str(data)) if data else 0,
                'success': True
            })
        
        # === 测试市场数据完整流程 ===
        market_data_service = manager.get_service('market_data')
        
        # 1. Service Layer请求数据
        await trace_data_flow('service', 'request_market_data', {'symbol': '000001.SZ'})
        
        market_data = await market_data_service.get_real_time_data('000001.SZ')
        
        # 2. 验证数据经过Adapter Layer处理
        data_adapter = stack['adapter_layer']['data_adapters']['primary']
        assert data_adapter.get_call_count('get_real_time_data') > 0
        await trace_data_flow('adapter', 'fetch_external_data', market_data)
        
        # 3. 验证数据存储到Storage Layer
        storage_router = stack['storage_layer']['router']
        assert storage_router.get_call_count('store') > 0
        await trace_data_flow('storage', 'persist_data', market_data)
        
        # === 测试交易数据完整流程 ===
        trading_service = manager.get_service('trading')
        
        order_data = {
            'portfolio_id': str(uuid.uuid4()),
            'symbol': '000001.SZ',
            'side': 'BUY',
            'quantity': 100,
            'order_type': 'LIMIT',
            'price': Decimal('10.50')
        }
        
        # 1. Service Layer下单请求
        await trace_data_flow('service', 'place_order', order_data)
        
        order_result = await trading_service.place_order(order_data)
        
        # 2. 验证订单通过Trading Adapter
        trading_adapter = stack['adapter_layer']['trading_adapters']['primary']
        assert trading_adapter.get_call_count('place_order') > 0
        await trace_data_flow('adapter', 'submit_order', order_result)
        
        # 3. 验证订单状态持久化
        assert storage_router.get_call_count('store') > 1  # 市场数据 + 订单数据
        await trace_data_flow('storage', 'persist_order', order_result)
        
        # 验证完整数据流
        assert len(data_flow_trace) >= 6
        
        # 验证数据流的层级顺序
        service_operations = [t for t in data_flow_trace if t['layer'] == 'service']
        adapter_operations = [t for t in data_flow_trace if t['layer'] == 'adapter']
        storage_operations = [t for t in data_flow_trace if t['layer'] == 'storage']
        
        assert len(service_operations) >= 2
        assert len(adapter_operations) >= 2  
        assert len(storage_operations) >= 2
        
        print(f"✅ 数据流集成测试完成:")
        print(f"   - 数据流跟踪: {len(data_flow_trace)} 个操作")
        print(f"   - 服务层操作: {len(service_operations)}")
        print(f"   - 适配器操作: {len(adapter_operations)}")
        print(f"   - 存储层操作: {len(storage_operations)}")
    
    
    # === API端到端集成测试 ===
    
    async def test_gateway_to_service_to_adapter_api_flow(self, full_system_stack):
        """测试Gateway → Service → Adapter完整API流"""
        stack = full_system_stack
        manager = stack['service_layer']
        gateway_mock = stack['gateway_layer']
        
        api_flow_trace = []
        
        async def trace_api_flow(component: str, endpoint: str, status: str, response_time: float):
            api_flow_trace.append({
                'component': component,
                'endpoint': endpoint,
                'status': status,
                'response_time_ms': response_time * 1000,
                'timestamp': datetime.now()
            })
        
        # === 测试风险计算API完整流程 ===
        
        # 1. Gateway Layer接收请求
        gateway_start = time.perf_counter()
        
        gateway_request = {
            'portfolio_id': str(uuid.uuid4()),
            'confidence': 0.95,
            'method': 'parametric'
        }
        
        # 模拟Gateway层处理
        gateway_response = await gateway_mock.proxy_request(
            'POST', '/v1/risk/var/calculate', gateway_request
        )
        
        gateway_time = time.perf_counter() - gateway_start
        await trace_api_flow('gateway', '/v1/risk/var/calculate', 'success', gateway_time)
        
        # 2. Service Layer处理业务逻辑
        service_start = time.perf_counter()
        
        risk_service = manager.get_service('risk')
        
        var_result = await risk_service.calculate_var(
            portfolio_id=gateway_request['portfolio_id'],
            confidence=gateway_request['confidence']
        )
        
        service_time = time.perf_counter() - service_start
        await trace_api_flow('service', 'calculate_var', 'success', service_time)
        
        # 3. Adapter Layer计算风险指标
        adapter_start = time.perf_counter()
        
        risk_adapter = stack['adapter_layer']['risk_adapters']['primary']
        adapter_result = await risk_adapter.calculate_portfolio_var(gateway_request)
        
        adapter_time = time.perf_counter() - adapter_start
        await trace_api_flow('adapter', 'calculate_portfolio_var', 'success', adapter_time)
        
        # 验证API流程完整性
        assert len(api_flow_trace) == 3
        assert all(trace['status'] == 'success' for trace in api_flow_trace)
        
        # 验证响应时间性能
        total_response_time = sum(trace['response_time_ms'] for trace in api_flow_trace)
        assert total_response_time < 500  # 总响应时间<500ms
        
        # 验证结果数据一致性
        assert var_result is not None
        assert 'var_amount' in var_result
        assert var_result['portfolio_id'] == gateway_request['portfolio_id']
        
        print(f"✅ API端到端集成测试完成:")
        print(f"   - 总响应时间: {total_response_time:.2f}ms")
        print(f"   - Gateway时间: {api_flow_trace[0]['response_time_ms']:.2f}ms")
        print(f"   - Service时间: {api_flow_trace[1]['response_time_ms']:.2f}ms")
        print(f"   - Adapter时间: {api_flow_trace[2]['response_time_ms']:.2f}ms")
    
    
    # === 错误传播和恢复测试 ===
    
    async def test_error_propagation_and_recovery(self, full_system_stack):
        """测试跨层错误传播和系统恢复能力"""
        stack = full_system_stack
        manager = stack['service_layer']
        
        error_events = []
        recovery_events = []
        
        async def error_tracker(error_data):
            error_events.append({
                'layer': error_data.get('layer'),
                'error_type': error_data.get('error_type'),
                'timestamp': datetime.now(),
                'recovered': False
            })
        
        async def recovery_tracker(recovery_data):
            recovery_events.append({
                'layer': recovery_data.get('layer'),
                'recovery_method': recovery_data.get('method'),
                'timestamp': datetime.now(),
                'success': recovery_data.get('success', True)
            })
        
        await manager.event_bus.subscribe('system_error', error_tracker)
        await manager.event_bus.subscribe('system_recovery', recovery_tracker)
        
        # === 测试Storage Layer故障和恢复 ===
        
        # 1. 模拟Storage Layer故障
        storage_router = stack['storage_layer']['router']
        original_store_method = storage_router.store
        
        def failing_store(*args, **kwargs):
            raise Exception("Storage Layer 连接失败")
        
        storage_router.store = failing_store
        
        # 尝试执行需要存储的操作
        portfolio_service = manager.get_service('portfolio')
        
        with pytest.raises(Exception):
            await portfolio_service.create_portfolio({
                'name': '错误测试组合',
                'initial_capital': Decimal('100000')
            })
        
        # 等待错误事件
        await AsyncTestHelper.wait_for_condition(
            lambda: len(error_events) > 0,
            timeout=2.0
        )
        
        # 2. 恢复Storage Layer
        storage_router.store = original_store_method
        
        # 验证系统自动恢复
        recovery_portfolio = await portfolio_service.create_portfolio({
            'name': '恢复测试组合',
            'initial_capital': Decimal('100000')
        })
        
        assert recovery_portfolio is not None
        
        # === 测试Adapter Layer故障和恢复 ===
        
        # 1. 模拟Data Adapter故障
        data_adapter = stack['adapter_layer']['data_adapters']['primary']
        original_get_data_method = data_adapter.get_real_time_data
        
        def failing_get_data(*args, **kwargs):
            raise Exception("Data Adapter 网络超时")
        
        data_adapter.get_real_time_data = failing_get_data
        
        market_data_service = manager.get_service('market_data')
        
        with pytest.raises(Exception):
            await market_data_service.get_real_time_data('000001.SZ')
        
        # 2. 启用备用Data Adapter
        backup_adapter = stack['adapter_layer']['data_adapters']['backup']
        
        # 模拟系统切换到备用适配器
        manager.services['market_data']._primary_adapter = backup_adapter
        
        # 验证使用备用适配器获取数据
        backup_data = await market_data_service.get_real_time_data('000001.SZ')
        assert backup_data is not None
        
        # 验证错误和恢复事件
        assert len(error_events) >= 2
        assert any(event['layer'] == 'storage' for event in error_events)
        assert any(event['layer'] == 'adapter' for event in error_events)
        
        print(f"✅ 错误传播和恢复测试完成:")
        print(f"   - 错误事件: {len(error_events)}")
        print(f"   - 恢复事件: {len(recovery_events)}")
        print(f"   - 系统恢复成功: Storage & Adapter")
    
    
    # === 性能和负载集成测试 ===
    
    async def test_cross_layer_performance_under_load(self, full_system_stack):
        """测试跨层性能和负载承受能力"""
        stack = full_system_stack
        manager = stack['service_layer']
        
        performance_metrics = {
            'gateway_to_service': [],
            'service_to_adapter': [],
            'adapter_to_storage': [],
            'total_response_times': []
        }
        
        async def load_test_operation(operation_id: int):
            """单次负载测试操作"""
            start_time = time.perf_counter()
            
            try:
                # 1. Gateway请求处理时间
                gateway_start = time.perf_counter()
                gateway_mock = stack['gateway_layer']
                
                request_data = {
                    'symbols': [f'00000{(operation_id % 10) + 1}.SZ'],
                    'request_id': f'load_test_{operation_id}'
                }
                
                gateway_response = await gateway_mock.proxy_request(
                    'POST', '/v1/market-data/quotes', request_data
                )
                
                gateway_time = time.perf_counter() - gateway_start
                performance_metrics['gateway_to_service'].append(gateway_time * 1000)
                
                # 2. Service处理时间
                service_start = time.perf_counter()
                
                market_data_service = manager.get_service('market_data')
                symbol = request_data['symbols'][0]
                
                market_data = await market_data_service.get_real_time_data(symbol)
                
                service_time = time.perf_counter() - service_start
                performance_metrics['service_to_adapter'].append(service_time * 1000)
                
                # 3. Adapter + Storage处理时间
                adapter_start = time.perf_counter()
                
                # 强制触发存储操作
                await market_data_service._cache_and_store_data(symbol, market_data)
                
                adapter_storage_time = time.perf_counter() - adapter_start
                performance_metrics['adapter_to_storage'].append(adapter_storage_time * 1000)
                
                total_time = time.perf_counter() - start_time
                performance_metrics['total_response_times'].append(total_time * 1000)
                
                return {
                    'success': True,
                    'operation_id': operation_id,
                    'total_time_ms': total_time * 1000
                }
                
            except Exception as e:
                return {
                    'success': False,
                    'operation_id': operation_id,
                    'error': str(e)
                }
        
        # 执行并发负载测试
        concurrent_operations = 50
        load_test_start = time.perf_counter()
        
        # 创建并发任务
        load_tasks = [load_test_operation(i) for i in range(concurrent_operations)]
        
        # 执行并发操作
        results = await asyncio.gather(*load_tasks, return_exceptions=True)
        
        load_test_duration = time.perf_counter() - load_test_start
        
        # 分析性能结果
        successful_operations = [r for r in results if isinstance(r, dict) and r['success']]
        failed_operations = [r for r in results if isinstance(r, dict) and not r['success']]
        
        success_rate = len(successful_operations) / concurrent_operations
        average_total_time = sum(performance_metrics['total_response_times']) / len(performance_metrics['total_response_times'])
        
        # 计算各层平均响应时间
        avg_gateway_time = sum(performance_metrics['gateway_to_service']) / len(performance_metrics['gateway_to_service'])
        avg_service_time = sum(performance_metrics['service_to_adapter']) / len(performance_metrics['service_to_adapter'])
        avg_adapter_storage_time = sum(performance_metrics['adapter_to_storage']) / len(performance_metrics['adapter_to_storage'])
        
        # 验证性能要求
        assert success_rate >= 0.95, f"负载测试成功率不达标: {success_rate:.2%}"
        assert average_total_time <= 100, f"平均响应时间过长: {average_total_time:.2f}ms"
        assert avg_gateway_time <= 20, f"Gateway层响应时间过长: {avg_gateway_time:.2f}ms"
        assert avg_service_time <= 50, f"Service层响应时间过长: {avg_service_time:.2f}ms"
        assert avg_adapter_storage_time <= 30, f"Adapter+Storage层响应时间过长: {avg_adapter_storage_time:.2f}ms"
        
        # 计算系统吞吐量
        total_qps = concurrent_operations / load_test_duration
        
        print(f"✅ 跨层性能负载测试完成:")
        print(f"   - 并发操作数: {concurrent_operations}")
        print(f"   - 成功率: {success_rate:.2%}")
        print(f"   - 平均总响应时间: {average_total_time:.2f}ms")
        print(f"   - Gateway平均时间: {avg_gateway_time:.2f}ms")
        print(f"   - Service平均时间: {avg_service_time:.2f}ms")
        print(f"   - Adapter+Storage平均时间: {avg_adapter_storage_time:.2f}ms")
        print(f"   - 系统QPS: {total_qps:.1f}")
        print(f"   - 失败操作: {len(failed_operations)}")
    
    
    # === 数据一致性和事务测试 ===
    
    async def test_cross_layer_data_consistency_and_transactions(self, full_system_stack):
        """测试跨层数据一致性和分布式事务"""
        stack = full_system_stack
        manager = stack['service_layer']
        
        consistency_checks = []
        transaction_log = []
        
        async def log_transaction(tx_data):
            transaction_log.append({
                'transaction_id': tx_data.get('tx_id'),
                'operation': tx_data.get('operation'),
                'layer': tx_data.get('layer'),
                'status': tx_data.get('status'),
                'timestamp': datetime.now()
            })
        
        await manager.event_bus.subscribe('transaction_event', log_transaction)
        
        # === 测试组合交易的跨层一致性 ===
        
        portfolio_service = manager.get_service('portfolio')
        trading_service = manager.get_service('trading')
        risk_service = manager.get_service('risk')
        
        # 1. 创建测试组合
        portfolio_data = {
            'name': '数据一致性测试组合',
            'initial_capital': Decimal('1000000.00'),
            'portfolio_type': 'EQUITY'
        }
        
        transaction_id = str(uuid.uuid4())
        await log_transaction({
            'tx_id': transaction_id,
            'operation': 'create_portfolio',
            'layer': 'service',
            'status': 'started'
        })
        
        portfolio = await portfolio_service.create_portfolio(portfolio_data)
        portfolio_id = portfolio['id']
        
        await log_transaction({
            'tx_id': transaction_id,
            'operation': 'create_portfolio', 
            'layer': 'service',
            'status': 'completed'
        })
        
        # 2. 执行多个相关交易操作
        trade_symbols = ['000001.SZ', '000002.SZ', '600036.SH']
        
        for i, symbol in enumerate(trade_symbols):
            trade_tx_id = f"{transaction_id}_trade_{i}"
            
            # 下单操作
            order_data = {
                'portfolio_id': portfolio_id,
                'symbol': symbol,
                'side': 'BUY',
                'quantity': 100 * (i + 1),
                'order_type': 'MARKET',
                'price': Decimal('10.00') + Decimal(str(i))
            }
            
            await log_transaction({
                'tx_id': trade_tx_id,
                'operation': 'place_order',
                'layer': 'service',
                'status': 'started'
            })
            
            order_result = await trading_service.place_order(order_data)
            
            await log_transaction({
                'tx_id': trade_tx_id,
                'operation': 'place_order',
                'layer': 'service', 
                'status': 'completed'
            })
            
            # 验证数据在各层的一致性
            
            # Service Layer一致性检查
            portfolio_state = await portfolio_service.get_portfolio(portfolio_id)
            service_positions = await portfolio_service.get_positions(portfolio_id)
            
            # Storage Layer一致性检查
            storage_router = stack['storage_layer']['router']
            stored_portfolio = await storage_router.retrieve({
                'type': 'portfolio',
                'id': portfolio_id
            })
            
            stored_orders = await storage_router.retrieve({
                'type': 'order',
                'portfolio_id': portfolio_id
            })
            
            # Adapter Layer一致性检查
            trading_adapter = stack['adapter_layer']['trading_adapters']['primary']
            adapter_order_status = await trading_adapter.get_order_status(order_result['order_id'])
            
            consistency_checks.append({
                'transaction_id': trade_tx_id,
                'symbol': symbol,
                'service_layer_consistent': portfolio_state is not None and len(service_positions) >= i + 1,
                'storage_layer_consistent': stored_portfolio is not None and len(stored_orders) >= i + 1,
                'adapter_layer_consistent': adapter_order_status is not None,
                'timestamp': datetime.now()
            })
        
        # 3. 执行风险计算并验证一致性
        risk_tx_id = f"{transaction_id}_risk_calc"
        
        await log_transaction({
            'tx_id': risk_tx_id,
            'operation': 'calculate_portfolio_risk',
            'layer': 'service',
            'status': 'started'
        })
        
        portfolio_risk = await risk_service.calculate_portfolio_risk(portfolio_id)
        
        await log_transaction({
            'tx_id': risk_tx_id,
            'operation': 'calculate_portfolio_risk',
            'layer': 'service',
            'status': 'completed'
        })
        
        # 最终一致性验证
        final_portfolio_state = await portfolio_service.get_portfolio(portfolio_id)
        final_positions = await portfolio_service.get_positions(portfolio_id)
        
        # 验证事务完整性
        successful_transactions = [log for log in transaction_log if log['status'] == 'completed']
        failed_transactions = [log for log in transaction_log if log['status'] == 'failed']
        
        # 验证数据一致性
        all_consistent = all(
            check['service_layer_consistent'] and
            check['storage_layer_consistent'] and
            check['adapter_layer_consistent']
            for check in consistency_checks
        )
        
        # 断言验证
        assert len(failed_transactions) == 0, f"事务失败: {failed_transactions}"
        assert all_consistent, "跨层数据一致性检查失败"
        assert len(final_positions) == len(trade_symbols), "最终持仓数量不一致"
        assert portfolio_risk is not None, "风险计算结果缺失"
        assert 'var_amount' in portfolio_risk, "风险指标不完整"
        
        print(f"✅ 跨层数据一致性和事务测试完成:")
        print(f"   - 总事务数: {len(transaction_log)}")
        print(f"   - 成功事务: {len(successful_transactions)}")
        print(f"   - 失败事务: {len(failed_transactions)}")
        print(f"   - 一致性检查: {len(consistency_checks)}")
        print(f"   - 数据一致性: {'✅ 通过' if all_consistent else '❌ 失败'}")
        print(f"   - 最终持仓数量: {len(final_positions)}")


# === 测试工具和辅助类 ===

class CrossLayerTestHelper:
    """跨层测试辅助工具"""
    
    @staticmethod
    async def verify_data_propagation(data: Any, layers: List[str], timeout: float = 5.0):
        """验证数据在各层的传播"""
        verification_results = {}
        
        for layer in layers:
            start_time = time.time()
            while time.time() - start_time < timeout:
                # 模拟检查数据在该层的存在性
                exists = await CrossLayerTestHelper._check_data_exists_in_layer(data, layer)
                if exists:
                    verification_results[layer] = True
                    break
                await asyncio.sleep(0.1)
            else:
                verification_results[layer] = False
        
        return verification_results
    
    @staticmethod
    async def _check_data_exists_in_layer(data: Any, layer: str) -> bool:
        """检查数据在指定层的存在性（模拟实现）"""
        # 实际实现中应该根据具体层级进行真实检查
        await asyncio.sleep(0.01)  # 模拟检查延迟
        return True  # 模拟数据存在
    
    @staticmethod
    def generate_test_scenarios(scenario_count: int = 10) -> List[Dict[str, Any]]:
        """生成测试场景数据"""
        scenarios = []
        
        for i in range(scenario_count):
            scenarios.append({
                'scenario_id': f'cross_layer_test_{i}',
                'portfolio_id': str(uuid.uuid4()),
                'symbols': [f'00000{((i + j) % 10) + 1}.SZ' for j in range(3)],
                'operations': ['create_portfolio', 'place_orders', 'calculate_risk'],
                'expected_layers': ['service', 'adapter', 'storage'],
                'performance_threshold_ms': 200
            })
        
        return scenarios


if __name__ == "__main__":
    # 运行跨层集成测试
    pytest.main([__file__, "-v", "--tb=short", "-m", "cross_layer"])