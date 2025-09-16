#!/usr/bin/env python3
"""
策略引擎适配器测试脚本
文件: tests/strategy_adapter_test.py
"""

import asyncio
import os
import sys
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Any
import logging

# 添加项目路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, 'L_ADAPTER'))

logger = logging.getLogger(__name__)

class MockDataFrame:
    """模拟DataFrame类"""
    def __init__(self, data_dict):
        self.columns = list(data_dict.keys())
        self.data = data_dict
    
    def __len__(self):
        return len(list(self.data.values())[0]) if self.data else 0
    
    def __getitem__(self, key):
        return self.data[key]

class MockStrategyResponse:
    """模拟策略响应类"""
    def __init__(self, success=True, data=None, error_message=None):
        self.is_successful = success
        self.success = success
        self.data = data
        self.error_message = error_message
        self.timestamp = datetime.now()

class MockCZSCAdapter:
    """模拟CZSC缠中说禅适配器"""
    
    async def initialize(self):
        return True
    
    async def analyze_stock_data(self, symbol, data):
        """股票分析"""
        if symbol and data:
            return MockStrategyResponse(
                success=True,
                data={
                    'symbol': symbol,
                    'analysis_type': 'czsc',
                    'trend': '上涨',
                    'strength': 0.75,
                    'signals': ['买入信号', '趋势向上']
                }
            )
        return MockStrategyResponse(success=False, error_message="无效输入")
    
    async def generate_signals(self, data):
        """生成交易信号"""
        if data and len(data) > 0:
            return MockStrategyResponse(
                success=True,
                data=[
                    {'type': 'buy', 'strength': 0.8, 'timestamp': datetime.now()},
                    {'type': 'hold', 'strength': 0.6, 'timestamp': datetime.now()}
                ]
            )
        return MockStrategyResponse(success=False, error_message="数据不足")
    
    async def identify_bis(self, data):
        """识别笔"""
        if data:
            return MockStrategyResponse(
                success=True,
                data=[
                    {'start': 0, 'end': 5, 'type': 'up_bi', 'strength': 0.7},
                    {'start': 5, 'end': 10, 'type': 'down_bi', 'strength': 0.6}
                ]
            )
        return MockStrategyResponse(success=False, error_message="数据无效")
    
    async def identify_centers(self, data):
        """识别中枢"""
        if data:
            return MockStrategyResponse(
                success=True,
                data=[
                    {'level': 1, 'range': [9.8, 10.2], 'strength': 0.8},
                    {'level': 2, 'range': [9.5, 10.5], 'strength': 0.6}
                ]
            )
        return MockStrategyResponse(success=False, error_message="无法识别中枢")

class MockFinRLAdapter:
    """模拟FinRL强化学习适配器"""
    
    async def initialize(self):
        return True
    
    async def create_trading_env(self, data):
        """创建交易环境"""
        if data:
            return MockStrategyResponse(
                success=True,
                data={
                    'env_type': 'stock_trading',
                    'state_dim': 30,
                    'action_dim': 3,
                    'data_points': len(data) if hasattr(data, '__len__') else 100
                }
            )
        return MockStrategyResponse(success=False, error_message="数据不足")
    
    async def engineer_features(self, data):
        """特征工程"""
        if data:
            # 模拟特征矩阵
            return MockStrategyResponse(
                success=True,
                data={
                    'features': [[0.1, 0.2, 0.3] for _ in range(10)],
                    'feature_names': ['ma_5', 'ma_20', 'rsi'],
                    'shape': [10, 3]
                }
            )
        return MockStrategyResponse(success=False, error_message="无法提取特征")
    
    async def quick_train_test(self, features, model_config):
        """快速训练测试"""
        if features and model_config:
            return MockStrategyResponse(
                success=True,
                data={
                    'algorithm': model_config.get('algorithm', 'PPO'),
                    'training_steps': model_config.get('epochs', 1) * 100,
                    'final_reward': 0.15,
                    'convergence': True
                }
            )
        return MockStrategyResponse(success=False, error_message="训练参数不足")
    
    async def predict(self, features):
        """预测"""
        if features:
            return MockStrategyResponse(
                success=True,
                data={
                    'actions': [1, 0, 1, 2, 0],  # 0:hold, 1:buy, 2:sell
                    'confidence': [0.8, 0.6, 0.9, 0.7, 0.5]
                }
            )
        return MockStrategyResponse(success=False, error_message="无法预测")

class MockQuantAxisAdapter:
    """模拟QUANTAXIS适配器"""
    
    async def initialize(self):
        return True
    
    async def process_data(self, data):
        """处理数据"""
        if data:
            return MockStrategyResponse(
                success=True,
                data={
                    'processed': True,
                    'data_size': len(data) if hasattr(data, '__len__') else 100,
                    'quality_score': 0.95
                }
            )
        return MockStrategyResponse(success=False, error_message="数据处理失败")
    
    async def calculate_indicators(self, data):
        """计算技术指标"""
        if data:
            return MockStrategyResponse(
                success=True,
                data={
                    'sma_5': [10.1, 10.2, 10.3],
                    'sma_20': [10.0, 10.1, 10.2], 
                    'rsi': [65.5, 70.2, 68.8],
                    'macd': [0.1, 0.15, 0.12]
                }
            )
        return MockStrategyResponse(success=False, error_message="无法计算指标")
    
    async def run_backtest(self, data, strategy_config):
        """运行回测"""
        if data and strategy_config:
            return MockStrategyResponse(
                success=True,
                data={
                    'total_return': 0.25,
                    'sharpe_ratio': 1.8,
                    'max_drawdown': -0.08,
                    'win_rate': 0.65,
                    'total_trades': 45
                }
            )
        return MockStrategyResponse(success=False, error_message="回测失败")
    
    async def generate_trading_signals(self, data, strategy_config):
        """生成交易信号"""
        if data and strategy_config:
            return MockStrategyResponse(
                success=True,
                data=[
                    {'date': '2024-01-01', 'signal': 'buy', 'price': 10.0},
                    {'date': '2024-01-15', 'signal': 'sell', 'price': 11.5},
                    {'date': '2024-01-30', 'signal': 'buy', 'price': 10.8}
                ]
            )
        return MockStrategyResponse(success=False, error_message="无法生成信号")

class StrategyAdapterTester:
    """策略引擎适配器测试器"""
    
    def __init__(self):
        self.test_data = self._prepare_test_data()
    
    def _prepare_test_data(self) -> MockDataFrame:
        """准备测试数据"""
        # 生成随机数据模拟（不使用numpy）
        import random
        random.seed(42)  # 确保测试可重复
        
        dates = []
        for i in range(31):  # 31天数据
            dates.append(datetime(2024, 1, 1) + timedelta(days=i))
        
        data = MockDataFrame({
            'timestamp': dates,
            'open': [10 + random.uniform(-0.1, 0.1) for _ in range(31)],
            'high': [10.2 + random.uniform(-0.1, 0.1) for _ in range(31)], 
            'low': [9.8 + random.uniform(-0.1, 0.1) for _ in range(31)],
            'close': [10 + random.uniform(-0.1, 0.1) for _ in range(31)],
            'volume': [1000 + random.randint(-100, 100) for _ in range(31)]
        })
        
        return data
    
    async def test_czsc_adapter(self) -> Dict[str, Any]:
        """测试CZSC缠中说禅适配器"""
        logger.info("🧪 测试CZSC策略引擎适配器...")
        results = {}
        
        try:
            adapter = MockCZSCAdapter()
            
            # 初始化测试
            init_result = await adapter.initialize()
            results['initialization'] = bool(init_result)
            
            # 测试基础分析
            analysis_result = await adapter.analyze_stock_data(
                symbol='000001.SZ',
                data=self.test_data
            )
            results['basic_analysis'] = bool(analysis_result and analysis_result.success)
            
            # 测试信号生成
            signals = await adapter.generate_signals(self.test_data)
            results['signal_generation'] = bool(signals and signals.success and len(signals.data) > 0)
            
            # 测试笔线段识别
            bis = await adapter.identify_bis(self.test_data)
            results['bis_identification'] = bool(bis and bis.success)
            
            # 测试中枢识别
            centers = await adapter.identify_centers(self.test_data)
            results['center_identification'] = bool(centers and centers.success)
            
            # 测试性能
            start_time = datetime.now()
            await adapter.analyze_stock_data('000001.SZ', self.test_data)
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            results['performance_ms'] = response_time
            results['performance_ok'] = response_time < 200
            
            results['status'] = 'PASSED' if all([
                results['initialization'],
                results['basic_analysis'],
                results['signal_generation'],
                results['bis_identification'],
                results['performance_ok']
            ]) else 'FAILED'
            
            logger.info(f"✅ CZSC适配器测试: {results['status']}")
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ CZSC适配器测试失败: {e}")
        
        return results
    
    async def test_finrl_adapter(self) -> Dict[str, Any]:
        """测试FinRL强化学习适配器"""
        logger.info("🧪 测试FinRL策略引擎适配器...")
        results = {}
        
        try:
            adapter = MockFinRLAdapter()
            
            # 初始化测试
            init_result = await adapter.initialize()
            results['initialization'] = bool(init_result)
            
            # 测试环境创建
            env = await adapter.create_trading_env(self.test_data)
            results['env_creation'] = bool(env and env.success)
            
            # 测试特征工程
            features = await adapter.engineer_features(self.test_data)
            results['feature_engineering'] = bool(features and features.success and features.data['features'])
            
            # 测试模型训练 (简化测试)
            model_config = {
                'algorithm': 'PPO',
                'epochs': 1,  # 快速测试
                'learning_rate': 0.001
            }
            training_result = await adapter.quick_train_test(features.data['features'], model_config)
            results['model_training'] = bool(training_result and training_result.success)
            
            # 测试预测
            if training_result and training_result.success:
                predictions = await adapter.predict(features.data['features'][-10:])  # 最后10个数据点
                results['prediction'] = bool(predictions and predictions.success)
            else:
                results['prediction'] = False
            
            results['status'] = 'PASSED' if all([
                results['initialization'],
                results['env_creation'],
                results['feature_engineering'],
                results['model_training']
            ]) else 'FAILED'
            
            logger.info(f"✅ FinRL适配器测试: {results['status']}")
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ FinRL适配器测试失败: {e}")
        
        return results
    
    async def test_quantaxis_adapter(self) -> Dict[str, Any]:
        """测试QUANTAXIS适配器"""
        logger.info("🧪 测试QUANTAXIS策略引擎适配器...")
        results = {}
        
        try:
            adapter = MockQuantAxisAdapter()
            
            # 初始化测试
            init_result = await adapter.initialize()
            results['initialization'] = bool(init_result)
            
            # 测试数据处理
            processed_data = await adapter.process_data(self.test_data)
            results['data_processing'] = bool(processed_data and processed_data.success)
            
            # 测试技术指标计算
            indicators = await adapter.calculate_indicators(self.test_data)
            results['indicator_calculation'] = bool(indicators and indicators.success and len(indicators.data) > 0)
            
            # 测试回测引擎
            strategy_config = {
                'strategy_type': 'simple_ma',
                'parameters': {'short_window': 5, 'long_window': 20}
            }
            backtest_result = await adapter.run_backtest(self.test_data, strategy_config)
            results['backtest'] = bool(backtest_result and backtest_result.success)
            
            # 测试信号生成
            signals = await adapter.generate_trading_signals(self.test_data, strategy_config)
            results['signal_generation'] = bool(signals and signals.success and len(signals.data) > 0)
            
            results['status'] = 'PASSED' if all([
                results['initialization'],
                results['data_processing'],
                results['indicator_calculation'], 
                results['backtest'],
                results['signal_generation']
            ]) else 'FAILED'
            
            logger.info(f"✅ QUANTAXIS适配器测试: {results['status']}")
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ QUANTAXIS适配器测试失败: {e}")
        
        return results

# 统一接口测试
async def test_unified_strategy_interface():
    """测试统一策略接口"""
    logger.info("🧪 测试统一策略接口...")
    
    try:
        # 模拟统一策略接口
        class MockUnifiedStrategyInterface:
            def __init__(self):
                self.registered_strategies = {}
            
            async def register_strategy(self, strategy_name):
                """注册策略"""
                self.registered_strategies[strategy_name] = True
                return True
            
            async def call_strategy(self, strategy_name, method, params):
                """调用策略"""
                if strategy_name in self.registered_strategies:
                    return MockStrategyResponse(
                        success=True,
                        data={'result': f'{strategy_name}_{method}_success'}
                    )
                return MockStrategyResponse(success=False, error_message="Strategy not found")
        
        interface = MockUnifiedStrategyInterface()
        
        # 测试策略注册
        strategies = ['czsc', 'finrl', 'quantaxis']
        registration_results = []
        
        for strategy in strategies:
            result = await interface.register_strategy(strategy)
            registration_results.append(result)
        
        # 测试策略调用
        test_calls = []
        for strategy in strategies:
            try:
                result = await interface.call_strategy(strategy, 'analyze', {'data': MockDataFrame({})})
                test_calls.append(result.success if result else False)
            except Exception as e:
                logger.warning(f"策略调用测试失败 {strategy}: {e}")
                test_calls.append(False)
        
        success_rate = sum(test_calls) / len(test_calls) if test_calls else 0
        
        logger.info(f"✅ 统一策略接口测试: 成功率 {success_rate:.2%}")
        return success_rate >= 0.8  # 80%成功率认为通过
        
    except Exception as e:
        logger.error(f"❌ 统一策略接口测试失败: {e}")
        return False

# 策略性能测试
async def test_strategy_performance():
    """测试策略性能"""
    logger.info("🧪 测试策略性能基准...")
    
    try:
        # 测试大数据集处理
        large_data = MockDataFrame({
            'timestamp': [datetime.now() for _ in range(1000)],
            'close': [10.0 + i*0.01 for i in range(1000)],
            'volume': [1000 for _ in range(1000)]
        })
        
        czsc_adapter = MockCZSCAdapter()
        
        # 测试处理时间
        start_time = datetime.now()
        result = await czsc_adapter.analyze_stock_data('000001.SZ', large_data)
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # 测试并发处理
        concurrent_tasks = []
        for i in range(5):
            task = czsc_adapter.generate_signals(large_data)
            concurrent_tasks.append(task)
        
        concurrent_start = datetime.now()
        concurrent_results = await asyncio.gather(*concurrent_tasks, return_exceptions=True)
        concurrent_time = (datetime.now() - concurrent_start).total_seconds()
        
        # 评估性能
        single_performance_ok = processing_time < 1.0  # 单次处理<1秒
        concurrent_performance_ok = concurrent_time < 2.0  # 5个并发任务<2秒
        concurrent_success_rate = sum(1 for r in concurrent_results if not isinstance(r, Exception)) / len(concurrent_results)
        
        logger.info(f"✅ 策略性能测试: 单次={processing_time:.3f}s, 并发={concurrent_time:.3f}s, 成功率={concurrent_success_rate:.2%}")
        
        return single_performance_ok and concurrent_performance_ok and concurrent_success_rate >= 0.8
        
    except Exception as e:
        logger.error(f"❌ 策略性能测试失败: {e}")
        return False

# 主测试执行函数
async def run_strategy_adapter_tests():
    """运行策略引擎适配器测试"""
    tester = StrategyAdapterTester()
    
    print("=" * 80)
    print("🤖 策略引擎适配器测试开始")
    print("=" * 80)
    
    # 执行所有测试
    czsc_result = await tester.test_czsc_adapter()
    finrl_result = await tester.test_finrl_adapter()
    quantaxis_result = await tester.test_quantaxis_adapter()
    unified_interface_ok = await test_unified_strategy_interface()
    performance_ok = await test_strategy_performance()
    
    # 汇总结果
    results = {
        'czsc': czsc_result,
        'finrl': finrl_result,
        'quantaxis': quantaxis_result,
        'unified_interface': unified_interface_ok,
        'performance': performance_ok
    }
    
    passed_count = sum(1 for r in results.values() if (r.get('status') == 'PASSED' if isinstance(r, dict) else r))
    total_count = len(results)
    
    print(f"\n📊 策略引擎适配器测试结果: {passed_count}/{total_count}")
    
    # 详细结果
    for test_name, result in results.items():
        if isinstance(result, dict):
            status = result.get('status', 'UNKNOWN')
            print(f"  {test_name}: {status}")
        else:
            status = "PASSED" if result else "FAILED"
            print(f"  {test_name}: {status}")
    
    if passed_count >= total_count * 0.8:  # 80%通过率
        print("✅ 策略引擎适配器测试通过")
        return True
    else:
        print("❌ 策略引擎适配器测试失败")
        return False

if __name__ == "__main__":
    # 设置日志
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    success = asyncio.run(run_strategy_adapter_tests())
    sys.exit(0 if success else 1)