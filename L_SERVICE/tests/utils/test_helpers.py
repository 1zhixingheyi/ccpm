"""
测试辅助工具

提供Service Layer测试所需的通用辅助函数和工具类：
1. 测试数据生成和验证
2. 异步测试辅助函数
3. 性能测试工具
4. Mock对象管理
5. 测试断言扩展

Author: Claude-06 (Service Layer Developer)  
Created: 2025-08-28
Version: v1.0
"""

import asyncio
import time
import random
from typing import Dict, Any, List, Optional, Callable, Union
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock
from contextlib import asynccontextmanager
import uuid
import json


class AsyncTestHelper:
    """异步测试辅助类"""
    
    @staticmethod
    async def run_with_timeout(coro, timeout: float = 5.0):
        """运行协程并设置超时"""
        try:
            return await asyncio.wait_for(coro, timeout=timeout)
        except asyncio.TimeoutError:
            raise AssertionError(f"操作超时 (>{timeout}s)")
    
    @staticmethod
    async def wait_for_condition(condition: Callable, timeout: float = 5.0, interval: float = 0.1):
        """等待条件满足"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            if await condition() if asyncio.iscoroutinefunction(condition) else condition():
                return True
            await asyncio.sleep(interval)
        raise AssertionError(f"条件在{timeout}s内未满足")
    
    @staticmethod
    @asynccontextmanager
    async def measure_execution_time():
        """测量执行时间上下文管理器"""
        start_time = time.perf_counter()
        yield lambda: time.perf_counter() - start_time
        # 返回获取执行时间的函数


class DataValidator:
    """数据验证工具"""
    
    @staticmethod
    def validate_market_data(data: Dict[str, Any]) -> bool:
        """验证市场数据格式"""
        required_fields = ['symbol', 'timestamp', 'open', 'high', 'low', 'close', 'volume']
        
        # 检查必需字段
        for field in required_fields:
            if field not in data:
                return False
        
        # 检查价格逻辑
        try:
            open_price = Decimal(str(data['open']))
            high_price = Decimal(str(data['high']))
            low_price = Decimal(str(data['low']))
            close_price = Decimal(str(data['close']))
            
            # 价格逻辑验证
            if not (low_price <= open_price <= high_price):
                return False
            if not (low_price <= close_price <= high_price):
                return False
            
            # 成交量验证
            volume = int(data['volume'])
            if volume < 0:
                return False
                
        except (ValueError, TypeError):
            return False
        
        return True
    
    @staticmethod
    def validate_trading_signal(signal: Dict[str, Any]) -> bool:
        """验证交易信号格式"""
        required_fields = ['signal_id', 'symbol', 'signal_type', 'strength', 'confidence']
        
        for field in required_fields:
            if field not in signal:
                return False
        
        # 验证信号强度和置信度
        try:
            strength = float(signal['strength'])
            confidence = float(signal['confidence'])
            
            if not (0 <= strength <= 1):
                return False
            if not (0 <= confidence <= 1):
                return False
                
        except (ValueError, TypeError):
            return False
        
        # 验证信号类型
        valid_types = ['buy', 'sell', 'hold']
        if signal['signal_type'] not in valid_types:
            return False
        
        return True
    
    @staticmethod
    def validate_portfolio_data(portfolio: Dict[str, Any]) -> bool:
        """验证组合数据格式"""
        required_fields = ['id', 'name', 'portfolio_type', 'initial_capital', 'current_value']
        
        for field in required_fields:
            if field not in portfolio:
                return False
        
        # 验证金额数据
        try:
            initial_capital = Decimal(str(portfolio['initial_capital']))
            current_value = Decimal(str(portfolio['current_value']))
            
            if initial_capital <= 0:
                return False
            if current_value < 0:
                return False
                
        except (ValueError, TypeError):
            return False
        
        return True


class MockServiceBuilder:
    """Mock服务构建器"""
    
    @staticmethod
    def build_market_data_service(**kwargs) -> AsyncMock:
        """构建Mock市场数据服务"""
        service = AsyncMock()
        
        # 默认行为配置
        service.get_real_time_data.return_value = kwargs.get('real_time_data', {
            'symbol': '000001.SZ',
            'price': Decimal('10.20'),
            'timestamp': datetime.now()
        })
        
        service.get_historical_data.return_value = kwargs.get('historical_data', [])
        service.validate_data_quality.return_value = kwargs.get('data_quality', True)
        service.health_check.return_value = kwargs.get('health_status', {'status': 'healthy'})
        
        # 配置异常情况
        if kwargs.get('simulate_error'):
            service.get_real_time_data.side_effect = Exception("模拟数据服务错误")
        
        return service
    
    @staticmethod
    def build_trading_service(**kwargs) -> AsyncMock:
        """构建Mock交易服务"""
        service = AsyncMock()
        
        # 默认订单处理
        service.place_order.return_value = kwargs.get('order_result', {
            'order_id': str(uuid.uuid4()),
            'status': 'ACCEPTED',
            'timestamp': datetime.now()
        })
        
        service.cancel_order.return_value = kwargs.get('cancel_result', True)
        service.get_order_status.return_value = kwargs.get('order_status', 'FILLED')
        service.get_positions.return_value = kwargs.get('positions', [])
        
        # 配置风险检查
        service.check_risk_limits.return_value = kwargs.get('risk_check', True)
        
        return service
    
    @staticmethod
    def build_risk_service(**kwargs) -> AsyncMock:
        """构建Mock风险服务"""
        service = AsyncMock()
        
        # VaR计算结果
        service.calculate_var.return_value = kwargs.get('var_result', {
            'var_1d': Decimal('10000.00'),
            'var_1w': Decimal('30000.00'),
            'cvar': Decimal('15000.00'),
            'confidence': 0.95
        })
        
        service.check_risk_limits.return_value = kwargs.get('risk_check', True)
        service.get_risk_metrics.return_value = kwargs.get('risk_metrics', {
            'total_risk': Decimal('50000.00')
        })
        
        return service


class PerformanceBenchmark:
    """性能基准测试工具"""
    
    def __init__(self):
        self.benchmarks = {}
    
    def record_benchmark(self, name: str, duration: float, operations: int = 1):
        """记录性能基准"""
        if name not in self.benchmarks:
            self.benchmarks[name] = []
        
        self.benchmarks[name].append({
            'duration': duration,
            'operations': operations,
            'ops_per_second': operations / duration if duration > 0 else 0,
            'timestamp': datetime.now()
        })
    
    def get_average_performance(self, name: str) -> Dict[str, float]:
        """获取平均性能指标"""
        if name not in self.benchmarks:
            return {}
        
        records = self.benchmarks[name]
        if not records:
            return {}
        
        avg_duration = sum(r['duration'] for r in records) / len(records)
        avg_ops = sum(r['ops_per_second'] for r in records) / len(records)
        
        return {
            'avg_duration_ms': avg_duration * 1000,
            'avg_ops_per_second': avg_ops,
            'sample_count': len(records)
        }
    
    def assert_performance_target(self, name: str, max_duration_ms: float):
        """断言性能目标"""
        avg_perf = self.get_average_performance(name)
        if not avg_perf:
            raise AssertionError(f"没有找到性能基准: {name}")
        
        actual_duration = avg_perf['avg_duration_ms']
        if actual_duration > max_duration_ms:
            raise AssertionError(
                f"性能测试失败 - {name}: {actual_duration:.2f}ms > {max_duration_ms}ms"
            )


class ConcurrencyTester:
    """并发测试工具"""
    
    @staticmethod
    async def run_concurrent_operations(operations: List[Callable], max_concurrency: int = 10):
        """运行并发操作"""
        semaphore = asyncio.Semaphore(max_concurrency)
        results = []
        
        async def run_operation(op):
            async with semaphore:
                start_time = time.perf_counter()
                try:
                    if asyncio.iscoroutinefunction(op):
                        result = await op()
                    else:
                        result = op()
                    duration = time.perf_counter() - start_time
                    return {
                        'success': True,
                        'result': result,
                        'duration': duration,
                        'error': None
                    }
                except Exception as e:
                    duration = time.perf_counter() - start_time
                    return {
                        'success': False,
                        'result': None,
                        'duration': duration,
                        'error': str(e)
                    }
        
        tasks = [run_operation(op) for op in operations]
        results = await asyncio.gather(*tasks)
        
        return results
    
    @staticmethod
    def analyze_concurrency_results(results: List[Dict]) -> Dict[str, Any]:
        """分析并发测试结果"""
        total_ops = len(results)
        successful_ops = len([r for r in results if r['success']])
        failed_ops = total_ops - successful_ops
        
        durations = [r['duration'] for r in results]
        avg_duration = sum(durations) / len(durations) if durations else 0
        max_duration = max(durations) if durations else 0
        min_duration = min(durations) if durations else 0
        
        return {
            'total_operations': total_ops,
            'successful_operations': successful_ops,
            'failed_operations': failed_ops,
            'success_rate': successful_ops / total_ops if total_ops > 0 else 0,
            'avg_duration_ms': avg_duration * 1000,
            'max_duration_ms': max_duration * 1000,
            'min_duration_ms': min_duration * 1000,
            'errors': [r['error'] for r in results if not r['success']]
        }


class TestDataGenerator:
    """测试数据生成器"""
    
    @staticmethod
    def generate_time_series_data(
        symbol: str, 
        start_date: datetime, 
        end_date: datetime,
        frequency: str = 'daily'
    ) -> List[Dict[str, Any]]:
        """生成时间序列数据"""
        data = []
        current_date = start_date
        base_price = Decimal('10.00')
        
        while current_date <= end_date:
            # 简单价格模拟（随机游走）
            change_pct = Decimal(str(random.uniform(-0.05, 0.05)))  # ±5%
            new_price = base_price * (1 + change_pct)
            
            data.append({
                'symbol': symbol,
                'timestamp': current_date,
                'open': base_price,
                'high': max(base_price, new_price) * Decimal('1.02'),
                'low': min(base_price, new_price) * Decimal('0.98'),
                'close': new_price,
                'volume': random.randint(800000, 1200000),
                'amount': new_price * random.randint(800000, 1200000)
            })
            
            base_price = new_price
            
            # 增加时间
            if frequency == 'daily':
                current_date += timedelta(days=1)
            elif frequency == 'hourly':
                current_date += timedelta(hours=1)
            elif frequency == 'minute':
                current_date += timedelta(minutes=1)
        
        return data
    
    @staticmethod
    def generate_portfolio_scenario(
        scenario_type: str = 'normal',
        symbols: Optional[List[str]] = None,
        portfolio_value: Decimal = Decimal('1000000')
    ) -> Dict[str, Any]:
        """生成组合测试场景"""
        if symbols is None:
            symbols = ['000001.SZ', '000002.SZ', '600036.SH', '600519.SH', '000858.SZ']
        
        positions = []
        remaining_value = portfolio_value
        
        for i, symbol in enumerate(symbols):
            if i == len(symbols) - 1:  # 最后一个使用剩余资金
                position_value = remaining_value
            else:
                position_value = remaining_value * Decimal(str(random.uniform(0.15, 0.25)))
            
            quantity = int(position_value / Decimal('10.00'))  # 假设平均价格10元
            
            if scenario_type == 'bull_market':
                unrealized_pnl = position_value * Decimal('0.15')  # 15%收益
            elif scenario_type == 'bear_market':
                unrealized_pnl = position_value * Decimal('-0.20')  # -20%亏损
            elif scenario_type == 'volatile_market':
                unrealized_pnl = position_value * Decimal(str(random.uniform(-0.10, 0.10)))
            else:  # normal
                unrealized_pnl = position_value * Decimal(str(random.uniform(-0.05, 0.08)))
            
            positions.append({
                'symbol': symbol,
                'quantity': quantity,
                'avg_cost': Decimal('10.00'),
                'current_price': Decimal('10.00') + (unrealized_pnl / quantity),
                'market_value': position_value + unrealized_pnl,
                'unrealized_pnl': unrealized_pnl,
                'weight': position_value / portfolio_value
            })
            
            remaining_value -= position_value
        
        total_market_value = sum(pos['market_value'] for pos in positions)
        
        return {
            'portfolio_id': str(uuid.uuid4()),
            'name': f'测试组合_{scenario_type}',
            'initial_capital': portfolio_value,
            'current_value': total_market_value,
            'cash_balance': max(Decimal('0'), portfolio_value * Decimal('0.1')),
            'positions': positions,
            'total_return': (total_market_value - portfolio_value) / portfolio_value,
            'scenario_type': scenario_type
        }


class ErrorSimulator:
    """错误模拟器"""
    
    @staticmethod
    def create_network_error():
        """创建网络错误"""
        return Exception("网络连接错误: 连接超时")
    
    @staticmethod
    def create_data_error():
        """创建数据错误"""
        return ValueError("数据格式错误: 无效的股票代码")
    
    @staticmethod
    def create_business_logic_error():
        """创建业务逻辑错误"""
        return Exception("业务规则违反: 资金不足")
    
    @staticmethod
    def create_concurrent_error():
        """创建并发错误"""
        return Exception("并发冲突: 资源被占用")
    
    @staticmethod
    async def intermittent_failure(success_rate: float = 0.8):
        """间歇性失败模拟"""
        if random.random() > success_rate:
            raise Exception("间歇性服务故障")
        return "操作成功"


class AssertionExtensions:
    """测试断言扩展"""
    
    @staticmethod
    def assert_decimal_close(actual: Decimal, expected: Decimal, tolerance: Decimal = Decimal('0.01')):
        """断言Decimal数值接近"""
        diff = abs(actual - expected)
        assert diff <= tolerance, f"数值差异过大: {actual} vs {expected} (tolerance: {tolerance})"
    
    @staticmethod
    def assert_dict_contains(actual: Dict, expected_subset: Dict):
        """断言字典包含子集"""
        for key, value in expected_subset.items():
            assert key in actual, f"缺少键: {key}"
            assert actual[key] == value, f"值不匹配: {key} = {actual[key]}, 期望 {value}"
    
    @staticmethod
    def assert_response_format(response: Dict, required_fields: List[str]):
        """断言响应格式正确"""
        for field in required_fields:
            assert field in response, f"响应缺少必需字段: {field}"
        
        # 检查时间戳格式
        if 'timestamp' in response:
            assert isinstance(response['timestamp'], datetime), "时间戳格式错误"
    
    @staticmethod
    def assert_performance_within_bounds(duration_ms: float, max_ms: float, operation_name: str = "操作"):
        """断言性能在预期范围内"""
        assert duration_ms <= max_ms, f"{operation_name}性能超标: {duration_ms:.2f}ms > {max_ms}ms"


class TestEnvironmentManager:
    """测试环境管理器"""
    
    def __init__(self):
        self.cleanup_tasks = []
    
    async def setup_isolated_environment(self) -> Dict[str, Any]:
        """设置隔离测试环境"""
        # 创建临时测试环境
        env_config = {
            'temp_db': f"test_db_{uuid.uuid4().hex[:8]}",
            'temp_cache': f"test_cache_{uuid.uuid4().hex[:8]}",
            'temp_files': [],
            'started_services': []
        }
        
        # 注册清理任务
        self.cleanup_tasks.append(lambda: self._cleanup_environment(env_config))
        
        return env_config
    
    async def _cleanup_environment(self, env_config: Dict[str, Any]):
        """清理测试环境"""
        # 清理临时数据库
        # 清理临时缓存
        # 清理临时文件
        # 停止测试服务
        pass
    
    async def cleanup_all(self):
        """清理所有测试环境"""
        for cleanup_task in self.cleanup_tasks:
            try:
                await cleanup_task()
            except Exception as e:
                print(f"清理任务失败: {e}")
        
        self.cleanup_tasks.clear()


class TestMetricsCollector:
    """测试指标收集器"""
    
    def __init__(self):
        self.metrics = {
            'test_execution_times': {},
            'memory_usage': {},
            'api_call_counts': {},
            'error_counts': {},
            'coverage_data': {}
        }
    
    def record_test_execution(self, test_name: str, duration: float):
        """记录测试执行时间"""
        if test_name not in self.metrics['test_execution_times']:
            self.metrics['test_execution_times'][test_name] = []
        self.metrics['test_execution_times'][test_name].append(duration)
    
    def record_api_call(self, service_name: str, method_name: str):
        """记录API调用"""
        key = f"{service_name}.{method_name}"
        if key not in self.metrics['api_call_counts']:
            self.metrics['api_call_counts'][key] = 0
        self.metrics['api_call_counts'][key] += 1
    
    def record_error(self, error_type: str, context: str = ""):
        """记录错误"""
        key = f"{error_type}:{context}" if context else error_type
        if key not in self.metrics['error_counts']:
            self.metrics['error_counts'][key] = 0
        self.metrics['error_counts'][key] += 1
    
    def generate_report(self) -> Dict[str, Any]:
        """生成测试指标报告"""
        return {
            'execution_summary': {
                'total_tests': len(self.metrics['test_execution_times']),
                'avg_execution_time': self._calculate_avg_execution_time(),
                'slowest_tests': self._get_slowest_tests(5)
            },
            'api_usage': dict(self.metrics['api_call_counts']),
            'error_summary': dict(self.metrics['error_counts']),
            'generated_at': datetime.now()
        }
    
    def _calculate_avg_execution_time(self) -> float:
        """计算平均执行时间"""
        all_times = []
        for test_times in self.metrics['test_execution_times'].values():
            all_times.extend(test_times)
        return sum(all_times) / len(all_times) if all_times else 0
    
    def _get_slowest_tests(self, count: int) -> List[Dict[str, Any]]:
        """获取最慢的测试"""
        test_avg_times = []
        for test_name, times in self.metrics['test_execution_times'].items():
            avg_time = sum(times) / len(times)
            test_avg_times.append({
                'test_name': test_name,
                'avg_time': avg_time,
                'execution_count': len(times)
            })
        
        return sorted(test_avg_times, key=lambda x: x['avg_time'], reverse=True)[:count]


# 全局测试工具实例
test_metrics_collector = TestMetricsCollector()
performance_benchmark = PerformanceBenchmark()


def pytest_runtest_setup(item):
    """测试运行前钩子"""
    test_metrics_collector.record_test_execution(item.name, 0)


def pytest_runtest_teardown(item, nextitem):
    """测试运行后钩子"""
    # 记录测试完成
    pass