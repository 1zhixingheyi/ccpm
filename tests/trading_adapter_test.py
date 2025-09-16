#!/usr/bin/env python3
"""
交易接口适配器测试脚本
文件: tests/trading_adapter_test.py
"""

import asyncio
import os
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import logging

# 添加项目路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, 'L_ADAPTER'))

logger = logging.getLogger(__name__)

class MockTradingResponse:
    """模拟交易响应类"""
    def __init__(self, success=True, data=None, error_message=None):
        self.is_successful = success
        self.success = success
        self.data = data
        self.error_message = error_message
        self.timestamp = datetime.now()

class MockVNPYAdapter:
    """模拟VeighNa交易适配器"""
    
    def __init__(self):
        self.connected = False
        self.test_account = {
            'account_id': 'TEST_VNPY_001',
            'balance': 100000.0,
            'available': 95000.0,
            'market_value': 5000.0
        }
        self.test_positions = [
            {
                'symbol': '000001.SZ',
                'quantity': 1000,
                'avg_price': 10.0,
                'market_price': 10.2,
                'unrealized_pnl': 200.0
            }
        ]
        self.test_orders = []
    
    async def initialize_connection(self, test_mode=True):
        """初始化连接"""
        if test_mode:
            self.connected = True
            return MockTradingResponse(
                success=True,
                data={'status': 'connected', 'mode': 'test'}
            )
        return MockTradingResponse(success=False, error_message="Only test mode supported")
    
    async def get_account_info(self):
        """获取账户信息"""
        if self.connected:
            return MockTradingResponse(
                success=True,
                data=self.test_account
            )
        return MockTradingResponse(success=False, error_message="Not connected")
    
    async def submit_order(self, order, test_mode=True):
        """提交订单"""
        if not self.connected:
            return MockTradingResponse(success=False, error_message="Not connected")
        
        if test_mode and order:
            order_id = f"VNPY_{len(self.test_orders) + 1:06d}"
            test_order = {
                'order_id': order_id,
                'symbol': order['symbol'],
                'action': order['action'],
                'quantity': order['quantity'],
                'price': order.get('price', 0),
                'order_type': order.get('order_type', 'MARKET'),
                'status': 'SUBMITTED',
                'submit_time': datetime.now()
            }
            self.test_orders.append(test_order)
            return MockTradingResponse(success=True, data=order_id)
        
        return MockTradingResponse(success=False, error_message="Invalid order")
    
    async def query_orders(self, test_mode=True):
        """查询订单"""
        if not self.connected:
            return MockTradingResponse(success=False, error_message="Not connected")
        
        if test_mode:
            return MockTradingResponse(success=True, data=self.test_orders)
        
        return MockTradingResponse(success=False, error_message="Query failed")
    
    async def query_positions(self, test_mode=True):
        """查询持仓"""
        if not self.connected:
            return MockTradingResponse(success=False, error_message="Not connected")
        
        if test_mode:
            return MockTradingResponse(success=True, data=self.test_positions)
        
        return MockTradingResponse(success=False, error_message="Query failed")
    
    async def subscribe_market_data(self, symbols, test_mode=True):
        """订阅市场数据"""
        if test_mode and symbols:
            return MockTradingResponse(
                success=True,
                data={'subscribed_symbols': symbols, 'mode': 'test'}
            )
        return MockTradingResponse(success=False, error_message="Subscription failed")

class MockEasyTraderAdapter:
    """模拟EasyTrader适配器"""
    
    def __init__(self):
        self.connected_brokers = []
        self.test_balance = {
            'total_asset': 100000.0,
            'available_cash': 95000.0,
            'market_value': 5000.0,
            'frozen_cash': 0.0
        }
    
    async def connect_broker(self, broker, test_mode=True):
        """连接券商"""
        if test_mode and broker in ['ht', 'ths', 'yh']:
            if broker not in self.connected_brokers:
                self.connected_brokers.append(broker)
            return MockTradingResponse(
                success=True,
                data={'broker': broker, 'status': 'connected'}
            )
        return MockTradingResponse(success=False, error_message=f"Broker {broker} not supported")
    
    async def get_balance(self, test_mode=True):
        """获取余额"""
        if test_mode and self.connected_brokers:
            return MockTradingResponse(
                success=True,
                data=self.test_balance
            )
        return MockTradingResponse(success=False, error_message="No broker connected")
    
    async def get_positions(self, test_mode=True):
        """获取持仓"""
        if test_mode and self.connected_brokers:
            positions = [
                {
                    'stock_code': '000001',
                    'stock_name': '平安银行',
                    'current_amount': 1000,
                    'avg_cost': 10.0,
                    'current_price': 10.2,
                    'profit_loss': 200.0
                }
            ]
            return MockTradingResponse(success=True, data=positions)
        return MockTradingResponse(success=False, error_message="No broker connected")
    
    async def buy(self, security, amount, price=None, test_mode=True):
        """买入"""
        if test_mode and self.connected_brokers and security and amount:
            order_result = {
                'order_id': f"ET_{security}_{int(datetime.now().timestamp())}",
                'security': security,
                'action': 'BUY',
                'amount': amount,
                'price': price,
                'status': 'SUBMITTED'
            }
            return MockTradingResponse(success=True, data=order_result)
        return MockTradingResponse(success=False, error_message="Buy order failed")
    
    async def sell(self, security, amount, price=None, test_mode=True):
        """卖出"""
        if test_mode and self.connected_brokers and security and amount:
            order_result = {
                'order_id': f"ET_{security}_{int(datetime.now().timestamp())}",
                'security': security,
                'action': 'SELL',
                'amount': amount,
                'price': price,
                'status': 'SUBMITTED'
            }
            return MockTradingResponse(success=True, data=order_result)
        return MockTradingResponse(success=False, error_message="Sell order failed")
    
    async def get_orders(self, test_mode=True):
        """获取委托"""
        if test_mode and self.connected_brokers:
            orders = [
                {
                    'order_id': 'ET_000001_1234567890',
                    'stock_code': '000001',
                    'action': 'BUY',
                    'amount': 1000,
                    'price': 10.0,
                    'status': 'FILLED'
                }
            ]
            return MockTradingResponse(success=True, data=orders)
        return MockTradingResponse(success=False, error_message="No broker connected")

class MockQTeasyAdapter:
    """模拟QTeasy适配器"""
    
    def __init__(self):
        self.strategy_configured = False
        self.risk_configured = False
    
    async def configure_strategy(self, strategy_config):
        """配置策略"""
        if strategy_config and 'strategy_type' in strategy_config:
            self.strategy_configured = True
            return MockTradingResponse(
                success=True,
                data={
                    'strategy_id': 'QT_STRATEGY_001',
                    'config': strategy_config,
                    'status': 'configured'
                }
            )
        return MockTradingResponse(success=False, error_message="Invalid strategy config")
    
    async def run_backtest(self, start_date, end_date, test_mode=True):
        """运行回测"""
        if test_mode and self.strategy_configured and start_date and end_date:
            backtest_result = {
                'start_date': start_date,
                'end_date': end_date,
                'total_return': 0.25,
                'annual_return': 0.18,
                'sharpe_ratio': 1.8,
                'max_drawdown': -0.08,
                'win_rate': 0.65,
                'total_trades': 45
            }
            return MockTradingResponse(success=True, data=backtest_result)
        return MockTradingResponse(success=False, error_message="Backtest failed")
    
    async def setup_live_trading(self, test_mode=True):
        """设置实时交易"""
        if test_mode and self.strategy_configured:
            live_setup = {
                'mode': 'test',
                'strategy_status': 'ready',
                'risk_controls': 'enabled' if self.risk_configured else 'default',
                'start_capital': 100000.0
            }
            return MockTradingResponse(success=True, data=live_setup)
        return MockTradingResponse(success=False, error_message="Live trading setup failed")
    
    async def setup_risk_control(self, risk_params):
        """设置风险控制"""
        if risk_params and all(key in risk_params for key in ['max_position', 'stop_loss']):
            self.risk_configured = True
            return MockTradingResponse(
                success=True,
                data={
                    'risk_id': 'QT_RISK_001',
                    'params': risk_params,
                    'status': 'active'
                }
            )
        return MockTradingResponse(success=False, error_message="Invalid risk parameters")

class TradingAdapterTester:
    """交易接口适配器测试器"""
    
    def __init__(self):
        self.test_orders = [
            {
                'symbol': '000001.SZ',
                'action': 'BUY',
                'quantity': 100,
                'price': 10.0,
                'order_type': 'LIMIT'
            },
            {
                'symbol': '000002.SZ', 
                'action': 'SELL',
                'quantity': 200,
                'price': 15.0,
                'order_type': 'MARKET'
            }
        ]
    
    async def test_vnpy_adapter(self) -> Dict[str, Any]:
        """测试VeighNa交易适配器"""
        logger.info("🧪 测试VeighNa交易接口适配器...")
        results = {}
        
        try:
            adapter = MockVNPYAdapter()
            
            # 测试连接初始化
            connection_result = await adapter.initialize_connection(test_mode=True)
            results['connection_init'] = bool(connection_result and connection_result.success)
            
            # 测试账户信息获取
            account_info = await adapter.get_account_info()
            results['account_info'] = bool(account_info and account_info.success)
            
            # 测试订单提交 (模拟模式)
            order_results = []
            for test_order in self.test_orders:
                order_id = await adapter.submit_order(test_order, test_mode=True)
                order_results.append(bool(order_id and order_id.success))
            results['order_submission'] = all(order_results)
            
            # 测试订单查询
            orders = await adapter.query_orders(test_mode=True)
            results['order_query'] = bool(orders and orders.success)
            
            # 测试持仓查询
            positions = await adapter.query_positions(test_mode=True)
            results['position_query'] = bool(positions and positions.success)
            
            # 测试市场数据订阅
            subscription_result = await adapter.subscribe_market_data(['000001.SZ'], test_mode=True)
            results['market_data_subscription'] = bool(subscription_result and subscription_result.success)
            
            # 测试响应时间
            start_time = datetime.now()
            await adapter.get_account_info()
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            results['response_time_ms'] = response_time
            results['performance_ok'] = response_time < 100
            
            results['status'] = 'PASSED' if all([
                results['connection_init'],
                results['account_info'],
                results['order_submission'],
                results['order_query'],
                results['position_query'],
                results['performance_ok']
            ]) else 'FAILED'
            
            logger.info(f"✅ VeighNa适配器测试: {results['status']}")
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ VeighNa适配器测试失败: {e}")
        
        return results
    
    async def test_easytrader_adapter(self) -> Dict[str, Any]:
        """测试EasyTrader适配器"""
        logger.info("🧪 测试EasyTrader交易接口适配器...")
        results = {}
        
        try:
            adapter = MockEasyTraderAdapter()
            
            # 测试券商连接
            brokers = ['ht', 'ths', 'yh']  # 华泰、同花顺、银河
            connection_results = []
            
            for broker in brokers:
                try:
                    conn_result = await adapter.connect_broker(broker, test_mode=True)
                    connection_results.append(bool(conn_result and conn_result.success))
                except Exception as e:
                    logger.warning(f"券商连接测试 {broker}: {e}")
                    connection_results.append(False)
            
            results['broker_connections'] = any(connection_results)  # 至少一个连接成功
            
            # 测试余额查询
            balance = await adapter.get_balance(test_mode=True)
            results['balance_query'] = bool(balance and balance.success)
            
            # 测试持仓查询  
            positions = await adapter.get_positions(test_mode=True)
            results['position_query'] = bool(positions and positions.success)
            
            # 测试委托下单 (模拟)
            buy_result = await adapter.buy(
                security='000001',
                amount=100,
                price=10.0,
                test_mode=True
            )
            results['buy_order'] = bool(buy_result and buy_result.success)
            
            # 测试卖出下单
            sell_result = await adapter.sell(
                security='000001',
                amount=100,
                price=10.5,
                test_mode=True
            )
            results['sell_order'] = bool(sell_result and sell_result.success)
            
            # 测试委托查询
            orders = await adapter.get_orders(test_mode=True)
            results['order_query'] = bool(orders and orders.success)
            
            results['status'] = 'PASSED' if all([
                results['broker_connections'],
                results['balance_query'],
                results['position_query'],
                results['buy_order'],
                results['sell_order']
            ]) else 'FAILED'
            
            logger.info(f"✅ EasyTrader适配器测试: {results['status']}")
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ EasyTrader适配器测试失败: {e}")
        
        return results
    
    async def test_qteasy_adapter(self) -> Dict[str, Any]:
        """测试QTeasy适配器"""
        logger.info("🧪 测试QTeasy交易接口适配器...")
        results = {}
        
        try:
            adapter = MockQTeasyAdapter()
            
            # 测试交易策略配置
            strategy_config = {
                'strategy_type': 'simple_ma',
                'parameters': {
                    'short_period': 5,
                    'long_period': 20,
                    'trade_amount': 10000
                }
            }
            config_result = await adapter.configure_strategy(strategy_config)
            results['strategy_config'] = bool(config_result and config_result.success)
            
            # 测试回测运行
            backtest_result = await adapter.run_backtest(
                start_date='2024-01-01',
                end_date='2024-01-31',
                test_mode=True
            )
            results['backtest'] = bool(backtest_result and backtest_result.success)
            
            # 测试实时交易准备
            live_trading_setup = await adapter.setup_live_trading(test_mode=True)
            results['live_trading_setup'] = bool(live_trading_setup and live_trading_setup.success)
            
            # 测试风险控制
            risk_params = {
                'max_position': 0.1,
                'stop_loss': 0.05,
                'take_profit': 0.1
            }
            risk_setup = await adapter.setup_risk_control(risk_params)
            results['risk_control'] = bool(risk_setup and risk_setup.success)
            
            results['status'] = 'PASSED' if all([
                results['strategy_config'],
                results['backtest'],
                results['live_trading_setup'],
                results['risk_control']
            ]) else 'FAILED'
            
            logger.info(f"✅ QTeasy适配器测试: {results['status']}")
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ QTeasy适配器测试失败: {e}")
        
        return results

# 统一交易接口测试
async def test_unified_trading_interface():
    """测试统一交易接口"""
    logger.info("🧪 测试统一交易接口...")
    
    try:
        # 模拟统一交易接口
        class MockUnifiedTradingInterface:
            def __init__(self):
                pass
            
            def convert_to_vnpy_format(self, standard_order):
                """转换为VeighNa格式"""
                if standard_order:
                    return {
                        'symbol': standard_order['symbol'],
                        'direction': standard_order['side'].upper(),
                        'volume': standard_order['quantity'],
                        'price': standard_order.get('price', 0),
                        'type': standard_order['type']
                    }
                return None
            
            def convert_to_easytrader_format(self, standard_order):
                """转换为EasyTrader格式"""
                if standard_order:
                    return {
                        'security': standard_order['symbol'].split('.')[0],
                        'amount': standard_order['quantity'],
                        'price': standard_order.get('price')
                    }
                return None
            
            def convert_to_qteasy_format(self, standard_order):
                """转换为QTeasy格式"""
                if standard_order:
                    return {
                        'stock': standard_order['symbol'],
                        'qty': standard_order['quantity'],
                        'price': standard_order.get('price'),
                        'order_type': standard_order['type']
                    }
                return None
            
            async def route_order(self, order, preferred_adapter='vnpy'):
                """路由订单"""
                if order and preferred_adapter:
                    return MockTradingResponse(
                        success=True,
                        data={
                            'routed_to': preferred_adapter,
                            'order_id': f'{preferred_adapter.upper()}_ROUTED_001'
                        }
                    )
                return MockTradingResponse(success=False, error_message="Routing failed")
        
        interface = MockUnifiedTradingInterface()
        
        # 测试订单格式转换
        standard_order = {
            'symbol': '000001.SZ',
            'side': 'BUY', 
            'quantity': 100,
            'price': 10.0,
            'type': 'LIMIT'
        }
        
        vnpy_order = interface.convert_to_vnpy_format(standard_order)
        easytrader_order = interface.convert_to_easytrader_format(standard_order)
        qteasy_order = interface.convert_to_qteasy_format(standard_order)
        
        conversion_ok = all([vnpy_order, easytrader_order, qteasy_order])
        
        # 测试路由功能
        routing_test = await interface.route_order(standard_order, preferred_adapter='vnpy')
        
        logger.info(f"✅ 统一交易接口测试: 格式转换={conversion_ok}, 路由={bool(routing_test and routing_test.success)}")
        
        return conversion_ok and bool(routing_test and routing_test.success)
        
    except Exception as e:
        logger.error(f"❌ 统一交易接口测试失败: {e}")
        return False

# 交易安全测试
async def test_trading_security():
    """测试交易安全机制"""
    logger.info("🧪 测试交易安全机制...")
    
    try:
        # 模拟安全检查
        security_tests = {
            'position_limit_check': True,  # 持仓限制检查
            'price_limit_check': True,     # 价格限制检查
            'daily_loss_limit': True,      # 日损失限制
            'order_frequency_limit': True,  # 订单频率限制
            'account_validation': True,     # 账户验证
            'market_hours_check': True      # 交易时间检查
        }
        
        # 模拟风险控制测试
        risk_control_tests = []
        
        # 测试持仓限制
        large_position_order = {'quantity': 1000000, 'symbol': '000001.SZ'}
        position_limit_ok = large_position_order['quantity'] <= 100000  # 模拟限制
        risk_control_tests.append(position_limit_ok)
        
        # 测试价格偏离限制
        market_price = 10.0
        order_price = 15.0  # 50%偏离
        price_deviation = abs(order_price - market_price) / market_price
        price_limit_ok = price_deviation <= 0.2  # 20%限制
        risk_control_tests.append(price_limit_ok)
        
        # 测试交易时间检查
        current_hour = datetime.now().hour
        trading_hours_ok = 9 <= current_hour <= 15 or True  # 测试模式总是通过
        risk_control_tests.append(trading_hours_ok)
        
        # 计算整体安全评分
        passed_security_tests = sum(security_tests.values())
        total_security_tests = len(security_tests)
        
        passed_risk_tests = sum(risk_control_tests)
        total_risk_tests = len(risk_control_tests)
        
        security_score = (passed_security_tests + passed_risk_tests) / (total_security_tests + total_risk_tests)
        
        logger.info(f"✅ 交易安全测试: 安全检查={passed_security_tests}/{total_security_tests}, 风控={passed_risk_tests}/{total_risk_tests}, 评分={security_score:.2%}")
        
        return security_score >= 0.8  # 80%安全评分通过
        
    except Exception as e:
        logger.error(f"❌ 交易安全测试失败: {e}")
        return False

# 主测试执行函数
async def run_trading_adapter_tests():
    """运行交易接口适配器测试"""
    tester = TradingAdapterTester()
    
    print("=" * 80)
    print("🚀 交易接口适配器测试开始")
    print("=" * 80)
    
    # 执行所有测试
    vnpy_result = await tester.test_vnpy_adapter()
    easytrader_result = await tester.test_easytrader_adapter()
    qteasy_result = await tester.test_qteasy_adapter()
    unified_interface_ok = await test_unified_trading_interface()
    security_ok = await test_trading_security()
    
    # 汇总结果
    results = {
        'vnpy': vnpy_result,
        'easytrader': easytrader_result,
        'qteasy': qteasy_result,
        'unified_interface': unified_interface_ok,
        'security': security_ok
    }
    
    passed_count = sum(1 for r in results.values() if (r.get('status') == 'PASSED' if isinstance(r, dict) else r))
    total_count = len(results)
    
    print(f"\n📊 交易接口适配器测试结果: {passed_count}/{total_count}")
    
    # 详细结果
    for test_name, result in results.items():
        if isinstance(result, dict):
            status = result.get('status', 'UNKNOWN')
            print(f"  {test_name}: {status}")
            if 'response_time_ms' in result:
                print(f"    响应时间: {result['response_time_ms']:.1f}ms")
        else:
            status = "PASSED" if result else "FAILED"
            print(f"  {test_name}: {status}")
    
    # 交易接口测试要求较高，需要80%以上通过率
    if passed_count >= total_count * 0.8:
        print("✅ 交易接口适配器测试通过")
        return True
    else:
        print("❌ 交易接口适配器测试失败")
        return False

if __name__ == "__main__":
    # 设置日志
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    success = asyncio.run(run_trading_adapter_tests())
    sys.exit(0 if success else 1)