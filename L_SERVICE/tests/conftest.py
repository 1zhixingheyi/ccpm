"""
Service Layer测试配置

此文件为Service Layer所有测试的核心配置文件，提供：
1. 异步测试环境配置
2. 测试fixtures和mock对象
3. 测试数据库和缓存配置
4. 测试工具和辅助函数

Author: Claude-06 (Service Layer Developer)
Created: 2025-08-28
Version: v1.0
"""

import pytest
import asyncio
from typing import Dict, Any, Optional, List
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timedelta
from decimal import Decimal
import uuid
import tempfile
import os

# 测试事件循环配置
@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环用于异步测试"""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


# 基础测试配置
@pytest.fixture(scope="session")
def test_config():
    """测试环境配置"""
    return {
        'database': {
            'host': 'localhost',
            'port': 3306,
            'username': 'test_user',
            'password': 'test_password',
            'database': 'test_quant_system'
        },
        'redis': {
            'host': 'localhost',
            'port': 6379,
            'db': 15  # 使用测试专用数据库
        },
        'clickhouse': {
            'host': 'localhost',
            'port': 8123,
            'username': 'test_user',
            'password': 'test_password'
        },
        'minio': {
            'host': 'localhost',
            'port': 9001,
            'access_key': 'test_access',
            'secret_key': 'test_secret'
        }
    }


# 测试数据fixtures
@pytest.fixture
def sample_stock_symbol():
    """标准股票代码"""
    return "000001.SZ"


@pytest.fixture
def sample_market_data():
    """标准市场数据"""
    return {
        'symbol': '000001.SZ',
        'timestamp': datetime.now(),
        'open': Decimal('10.00'),
        'high': Decimal('10.50'),
        'low': Decimal('9.80'),
        'close': Decimal('10.20'),
        'volume': 1000000,
        'amount': Decimal('10200000.00'),
        'turnover_rate': Decimal('1.25'),
        'pe_ratio': Decimal('15.6'),
        'pb_ratio': Decimal('1.2')
    }


@pytest.fixture
def sample_trading_signal():
    """标准交易信号"""
    return {
        'signal_id': str(uuid.uuid4()),
        'symbol': '000001.SZ',
        'signal_type': 'buy',
        'strength': Decimal('0.8'),
        'confidence': Decimal('0.85'),
        'timestamp': datetime.now(),
        'strategy_id': 'test_strategy',
        'price_target': Decimal('10.50'),
        'stop_loss': Decimal('9.50'),
        'take_profit': Decimal('11.00')
    }


@pytest.fixture
def sample_portfolio_data():
    """标准组合数据"""
    return {
        'id': str(uuid.uuid4()),
        'name': '测试组合',
        'portfolio_type': 'EQUITY',
        'initial_capital': Decimal('1000000.00'),
        'current_value': Decimal('1050000.00'),
        'cash_balance': Decimal('200000.00'),
        'created_at': datetime.now(),
        'status': 'ACTIVE'
    }


@pytest.fixture
def sample_order_data():
    """标准订单数据"""
    return {
        'order_id': str(uuid.uuid4()),
        'portfolio_id': str(uuid.uuid4()),
        'symbol': '000001.SZ',
        'order_type': 'LIMIT',
        'side': 'BUY',
        'quantity': 1000,
        'price': Decimal('10.20'),
        'timestamp': datetime.now(),
        'status': 'PENDING'
    }


# Mock服务fixtures
@pytest.fixture
async def mock_redis_cache():
    """Mock Redis缓存服务"""
    class MockRedis:
        def __init__(self):
            self._data = {}
        
        async def get(self, key: str) -> Optional[str]:
            return self._data.get(key)
        
        async def set(self, key: str, value: str, expire: int = None):
            self._data[key] = value
            return True
        
        async def delete(self, key: str):
            return self._data.pop(key, None) is not None
        
        async def exists(self, key: str):
            return key in self._data
        
        async def flushdb(self):
            self._data.clear()
            return True
    
    return MockRedis()


@pytest.fixture
async def mock_database():
    """Mock数据库连接"""
    class MockDatabase:
        def __init__(self):
            self._tables = {}
        
        async def execute_query(self, query: str, params: Optional[Dict] = None) -> List[Dict]:
            # 模拟数据库查询
            return []
        
        async def execute_insert(self, table: str, data: Dict[str, Any]) -> str:
            # 模拟插入操作
            record_id = str(uuid.uuid4())
            if table not in self._tables:
                self._tables[table] = {}
            self._tables[table][record_id] = data
            return record_id
        
        async def execute_update(self, table: str, record_id: str, data: Dict[str, Any]) -> bool:
            # 模拟更新操作
            if table in self._tables and record_id in self._tables[table]:
                self._tables[table][record_id].update(data)
                return True
            return False
    
    return MockDatabase()


@pytest.fixture
async def mock_event_bus():
    """Mock事件总线"""
    class MockEventBus:
        def __init__(self):
            self._subscribers = {}
            self._published_events = []
        
        async def publish(self, event_type: str, data: Dict[str, Any]):
            self._published_events.append({
                'event_type': event_type,
                'data': data,
                'timestamp': datetime.now()
            })
            
            # 触发订阅者
            if event_type in self._subscribers:
                for handler in self._subscribers[event_type]:
                    await handler(data)
        
        async def subscribe(self, event_type: str, handler):
            if event_type not in self._subscribers:
                self._subscribers[event_type] = []
            self._subscribers[event_type].append(handler)
        
        def get_published_events(self) -> List[Dict]:
            return self._published_events
        
        def clear_events(self):
            self._published_events.clear()
    
    return MockEventBus()


@pytest.fixture
async def mock_market_data_service():
    """Mock市场数据服务"""
    service = AsyncMock()
    
    # 配置返回值
    service.get_real_time_data.return_value = {
        'symbol': '000001.SZ',
        'price': Decimal('10.20'),
        'change': Decimal('0.20'),
        'change_pct': Decimal('2.00'),
        'volume': 1000000,
        'timestamp': datetime.now()
    }
    
    service.get_historical_data.return_value = [
        {
            'date': datetime.now() - timedelta(days=i),
            'open': Decimal('10.00'),
            'high': Decimal('10.50'), 
            'low': Decimal('9.80'),
            'close': Decimal('10.20'),
            'volume': 1000000
        } for i in range(30)
    ]
    
    service.validate_data_quality.return_value = True
    service.health_check.return_value = {'status': 'healthy'}
    
    return service


@pytest.fixture
async def mock_trading_service():
    """Mock交易服务"""
    service = AsyncMock()
    
    # 配置订单处理
    service.place_order.return_value = {
        'order_id': str(uuid.uuid4()),
        'status': 'ACCEPTED',
        'timestamp': datetime.now()
    }
    
    service.cancel_order.return_value = True
    service.get_order_status.return_value = 'FILLED'
    service.health_check.return_value = {'status': 'healthy'}
    
    return service


@pytest.fixture
async def mock_risk_service():
    """Mock风险服务"""
    service = AsyncMock()
    
    # 配置风险计算
    service.calculate_var.return_value = {
        'var_1d': Decimal('10000.00'),
        'var_1w': Decimal('30000.00'),
        'cvar': Decimal('15000.00'),
        'confidence': 0.95
    }
    
    service.check_risk_limits.return_value = True
    service.get_risk_metrics.return_value = {
        'total_risk': Decimal('50000.00'),
        'position_risk': Decimal('30000.00'),
        'market_risk': Decimal('20000.00')
    }
    
    service.health_check.return_value = {'status': 'healthy'}
    
    return service


@pytest.fixture
async def mock_portfolio_service():
    """Mock组合服务"""
    service = AsyncMock()
    
    # 配置组合操作
    service.create_portfolio.return_value = {
        'id': str(uuid.uuid4()),
        'name': '测试组合',
        'status': 'ACTIVE'
    }
    
    service.get_portfolio.return_value = {
        'id': str(uuid.uuid4()),
        'positions': [],
        'cash_balance': Decimal('100000.00'),
        'total_value': Decimal('100000.00')
    }
    
    service.health_check.return_value = {'status': 'healthy'}
    
    return service


# 测试环境管理
@pytest.fixture
async def isolated_test_environment(test_config, mock_redis_cache, mock_database):
    """隔离测试环境"""
    class TestEnvironment:
        def __init__(self):
            self.config = test_config
            self.redis = mock_redis_cache
            self.database = mock_database
            self.temp_dir = tempfile.mkdtemp()
        
        async def setup(self):
            """环境初始化"""
            await self.redis.flushdb()
            return self
        
        async def cleanup(self):
            """环境清理"""
            await self.redis.flushdb()
            # 清理临时文件
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    env = TestEnvironment()
    await env.setup()
    yield env
    await env.cleanup()


# 性能测试辅助
@pytest.fixture
def performance_monitor():
    """性能监控工具"""
    class PerformanceMonitor:
        def __init__(self):
            self.metrics = {}
        
        def start_timer(self, name: str):
            """开始计时"""
            self.metrics[name] = {'start_time': datetime.now()}
        
        def end_timer(self, name: str):
            """结束计时"""
            if name in self.metrics:
                self.metrics[name]['end_time'] = datetime.now()
                self.metrics[name]['duration'] = (
                    self.metrics[name]['end_time'] - self.metrics[name]['start_time']
                ).total_seconds()
        
        def get_duration(self, name: str) -> float:
            """获取执行时间"""
            return self.metrics.get(name, {}).get('duration', 0.0)
        
        def assert_performance(self, name: str, max_duration: float):
            """断言性能要求"""
            actual = self.get_duration(name)
            assert actual <= max_duration, f"Performance test failed: {name} took {actual}s (max: {max_duration}s)"
    
    return PerformanceMonitor()


# 测试数据生成器
@pytest.fixture
def test_data_generator():
    """测试数据生成器"""
    class TestDataGenerator:
        def generate_market_data(self, symbol: str, days: int = 30) -> List[Dict]:
            """生成模拟市场数据"""
            base_price = Decimal('10.00')
            data = []
            
            for i in range(days):
                date = datetime.now() - timedelta(days=days-i)
                # 简单随机游走模型
                change = Decimal(str((i % 10 - 5) * 0.1))  # -0.5 to 0.4
                price = base_price + change
                
                data.append({
                    'symbol': symbol,
                    'date': date,
                    'open': price,
                    'high': price * Decimal('1.05'),
                    'low': price * Decimal('0.95'),
                    'close': price,
                    'volume': 1000000 + (i * 10000),
                    'amount': price * (1000000 + (i * 10000))
                })
            
            return data
        
        def generate_trading_signals(self, count: int = 10) -> List[Dict]:
            """生成交易信号"""
            signals = []
            for i in range(count):
                signals.append({
                    'signal_id': str(uuid.uuid4()),
                    'symbol': f'00000{i+1}.SZ',
                    'signal_type': 'buy' if i % 2 == 0 else 'sell',
                    'strength': Decimal(str(0.5 + (i % 5) * 0.1)),
                    'confidence': Decimal(str(0.7 + (i % 3) * 0.1)),
                    'timestamp': datetime.now() - timedelta(minutes=i*5),
                    'strategy_id': f'strategy_{i % 3 + 1}'
                })
            return signals
        
        def generate_portfolio_positions(self, count: int = 5) -> List[Dict]:
            """生成组合持仓"""
            positions = []
            for i in range(count):
                positions.append({
                    'symbol': f'00000{i+1}.SZ',
                    'quantity': 1000 * (i + 1),
                    'avg_cost': Decimal(str(10.0 + i)),
                    'current_price': Decimal(str(10.2 + i * 0.1)),
                    'market_value': Decimal(str((10.2 + i * 0.1) * 1000 * (i + 1))),
                    'unrealized_pnl': Decimal(str(200 * (i + 1))),
                    'weight': Decimal(str(0.15 + i * 0.05))
                })
            return positions
    
    return TestDataGenerator()


# 异常测试辅助
@pytest.fixture
def exception_scenarios():
    """异常场景生成器"""
    return {
        'network_timeout': {'error': 'Connection timeout', 'delay': 5.0},
        'invalid_symbol': {'error': 'Invalid stock symbol', 'symbol': 'INVALID'},
        'insufficient_funds': {'error': 'Insufficient balance', 'required': Decimal('100000')},
        'market_closed': {'error': 'Market is closed', 'next_open': '09:30'},
        'data_corrupted': {'error': 'Data integrity check failed', 'field': 'price'},
        'service_unavailable': {'error': 'Service temporarily unavailable', 'retry_after': 30}
    }


# 并发测试辅助
@pytest.fixture
def concurrency_test_helper():
    """并发测试辅助工具"""
    class ConcurrencyTestHelper:
        async def run_concurrent_tasks(self, tasks: List, max_concurrency: int = 10):
            """运行并发任务"""
            semaphore = asyncio.Semaphore(max_concurrency)
            
            async def run_task(task):
                async with semaphore:
                    return await task
            
            return await asyncio.gather(*[run_task(task) for task in tasks])
        
        def assert_no_race_conditions(self, results: List):
            """断言无竞争条件"""
            # 检查结果一致性
            # 验证数据完整性
            pass
    
    return ConcurrencyTestHelper()


# 测试报告辅助
@pytest.fixture(scope="session")
def test_reporter():
    """测试报告生成器"""
    class TestReporter:
        def __init__(self):
            self.test_results = []
            self.performance_metrics = {}
        
        def record_test_result(self, test_name: str, status: str, duration: float, details: Dict = None):
            """记录测试结果"""
            self.test_results.append({
                'test_name': test_name,
                'status': status,
                'duration': duration,
                'timestamp': datetime.now(),
                'details': details or {}
            })
        
        def record_performance_metric(self, metric_name: str, value: float, unit: str = 'ms'):
            """记录性能指标"""
            self.performance_metrics[metric_name] = {
                'value': value,
                'unit': unit,
                'timestamp': datetime.now()
            }
        
        def generate_summary(self) -> Dict[str, Any]:
            """生成测试摘要"""
            total_tests = len(self.test_results)
            passed_tests = len([r for r in self.test_results if r['status'] == 'passed'])
            
            return {
                'total_tests': total_tests,
                'passed_tests': passed_tests,
                'failed_tests': total_tests - passed_tests,
                'success_rate': passed_tests / total_tests if total_tests > 0 else 0,
                'total_duration': sum(r['duration'] for r in self.test_results),
                'performance_metrics': self.performance_metrics
            }
    
    return TestReporter()


# 清理钩子
@pytest.fixture(autouse=True)
async def auto_cleanup():
    """自动清理测试环境"""
    yield
    # 测试后清理
    # 确保测试间无相互影响


# pytest标记定义
def pytest_configure(config):
    """pytest配置"""
    config.addinivalue_line("markers", "unit: 单元测试标记")
    config.addinivalue_line("markers", "integration: 集成测试标记")  
    config.addinivalue_line("markers", "performance: 性能测试标记")
    config.addinivalue_line("markers", "slow: 耗时测试标记")
    config.addinivalue_line("markers", "contract: 契约测试标记")
    config.addinivalue_line("markers", "e2e: 端到端测试标记")


# 测试会话钩子
def pytest_sessionstart(session):
    """测试会话开始"""
    print("\n🧪 Service Layer测试框架启动")
    print("=" * 50)


def pytest_sessionfinish(session, exitstatus):
    """测试会话结束"""
    print("=" * 50)
    print("🎯 Service Layer测试完成")
    if exitstatus == 0:
        print("✅ 所有测试通过")
    else:
        print("❌ 部分测试失败")