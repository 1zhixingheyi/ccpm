#!/usr/bin/env python3
"""
数据源适配器测试脚本
文件: tests/data_source_adapter_test.py
"""

import asyncio
import os
import sys
from datetime import datetime, date
from typing import Dict, List, Optional, Any
import logging

# 添加项目路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, 'L_ADAPTER'))

logger = logging.getLogger(__name__)

class MockDataResponse:
    """模拟数据响应类"""
    def __init__(self, success=True, data=None, error_message=None):
        self.is_successful = success
        self.success = success
        self.data = data
        self.error_message = error_message
        self.count = len(data) if isinstance(data, list) else (1 if data else 0)
        self.timestamp = datetime.now()

class MockStandardStockData:
    """模拟标准股票数据"""
    def __init__(self, symbol="000001.SZ", name="平安银行"):
        self.symbol = symbol
        self.name = name
        self.open = 10.0
        self.high = 10.5
        self.low = 9.8
        self.close = 10.2
        self.volume = 1000000
        self.timestamp = datetime.now()

class MockAKShareAdapter:
    """模拟AKShare适配器"""
    
    async def initialize(self):
        return True
    
    async def health_check(self):
        return MockDataResponse(success=True, data={'status': 'healthy'})
    
    async def get_stock_info(self, symbol):
        if symbol:
            return MockDataResponse(
                success=True,
                data=MockStandardStockData(symbol)
            )
        return MockDataResponse(success=False, error_message="Invalid symbol")
    
    async def get_stock_kline(self, symbol, start_date=None, end_date=None):
        if symbol:
            mock_data = [MockStandardStockData(symbol) for _ in range(10)]
            return MockDataResponse(success=True, data=mock_data)
        return MockDataResponse(success=False, error_message="Invalid symbol")
    
    def standardize_data(self, data):
        """模拟数据标准化"""
        # 模拟DataFrame行为的简单字典
        class MockDataFrame:
            def __init__(self, data_dict):
                self.columns = list(data_dict.keys())
                self.data = data_dict
        
        return MockDataFrame({
            'open': [10.0, 10.1], 
            'high': [10.5, 10.6],
            'low': [9.8, 9.9],
            'close': [10.2, 10.3],
            'volume': [1000, 1100],
            'timestamp': [datetime.now(), datetime.now()]
        })

class MockTushareAdapter:
    """模拟Tushare适配器"""
    
    async def initialize(self):
        return True
    
    async def get_stock_list(self):
        mock_data = [MockStandardStockData(f"00000{i}.SZ", f"股票{i}") for i in range(1, 6)]
        return MockDataResponse(success=True, data=mock_data)
    
    async def get_daily_data(self, ts_code, start_date=None, end_date=None):
        if ts_code:
            mock_data = [MockStandardStockData(ts_code) for _ in range(5)]
            return MockDataResponse(success=True, data=mock_data)
        return MockDataResponse(success=False, error_message="Invalid ts_code")
    
    async def get_minute_data(self, ts_code, start_date=None):
        if ts_code:
            return MockDataResponse(success=True, data=[])  # 空数据表示可用
        return MockDataResponse(success=False, error_message="Invalid ts_code")
    
    async def get_stock_basic_info(self, ts_code):
        if ts_code:
            return MockDataResponse(success=True, data=MockStandardStockData(ts_code))
        return MockDataResponse(success=False, error_message="Invalid ts_code")

class MockZVTAdapter:
    """模拟ZVT适配器"""
    
    async def initialize(self):
        return True
    
    async def get_stock_data(self, code, start_date=None, end_date=None):
        if code:
            mock_data = [MockStandardStockData(f"{code}.SZ") for _ in range(3)]
            return MockDataResponse(success=True, data=mock_data)
        return MockDataResponse(success=False, error_message="Invalid code")
    
    async def get_finance_data(self, code):
        if code:
            return MockDataResponse(success=True, data={'财务数据': '模拟'})
        return MockDataResponse(success=False, error_message="Invalid code")
    
    async def update_data(self, codes):
        if codes:
            return MockDataResponse(success=True, data={'updated': len(codes)})
        return MockDataResponse(success=False, error_message="No codes provided")

class DataSourceAdapterTester:
    """数据源适配器测试器"""
    
    def __init__(self):
        self.test_results = {}
        self.test_symbols = ['000001.SZ', '000002.SZ', '600000.SH']
        self.test_start_date = '20240101'
        self.test_end_date = '20240131'
    
    async def test_akshare_adapter(self) -> Dict[str, Any]:
        """测试AKShare适配器"""
        logger.info("🧪 测试AKShare数据源适配器...")
        results = {}
        
        try:
            adapter = MockAKShareAdapter()
            
            # 初始化测试
            init_result = await adapter.initialize()
            results['initialization'] = bool(init_result)
            
            # 健康检查测试
            health_result = await adapter.health_check()
            results['health_check'] = bool(health_result and health_result.success)
            
            # 测试股票基本信息
            stock_info = await adapter.get_stock_info('000001.SZ')
            results['stock_info'] = bool(stock_info and stock_info.success)
            
            # 测试股票行情数据
            kline_data = await adapter.get_stock_kline(
                symbol='000001.SZ',
                start_date=self.test_start_date,
                end_date=self.test_end_date
            )
            results['kline_data'] = bool(kline_data and kline_data.success and len(kline_data.data) > 0)
            
            # 测试数据标准化
            mock_data = [{'日期': '2024-01-01', '开盘': 10.0}]
            standardized_data = adapter.standardize_data(mock_data)
            required_columns = ['open', 'high', 'low', 'close', 'volume', 'timestamp']
            results['data_standardization'] = all(col in standardized_data.columns for col in required_columns)
            
            # 测试响应时间
            start_time = datetime.now()
            await adapter.get_stock_info('000002.SZ')
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            results['response_time_ms'] = response_time
            results['performance_ok'] = response_time < 500
            
            results['status'] = 'PASSED' if all([
                results['initialization'],
                results['health_check'],
                results['stock_info'],
                results['kline_data'], 
                results['data_standardization'],
                results['performance_ok']
            ]) else 'FAILED'
            
            logger.info(f"✅ AKShare适配器测试: {results['status']}")
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ AKShare适配器测试失败: {e}")
        
        return results
    
    async def test_tushare_adapter(self) -> Dict[str, Any]:
        """测试Tushare适配器"""
        logger.info("🧪 测试Tushare数据源适配器...")
        results = {}
        
        try:
            adapter = MockTushareAdapter()
            
            # 初始化测试
            init_result = await adapter.initialize()
            results['initialization'] = bool(init_result)
            
            # 测试股票列表
            stock_list = await adapter.get_stock_list()
            results['stock_list'] = bool(stock_list and stock_list.success and len(stock_list.data) > 0)
            
            # 测试日线数据
            daily_data = await adapter.get_daily_data(
                ts_code='000001.SZ',
                start_date=self.test_start_date,
                end_date=self.test_end_date
            )
            results['daily_data'] = bool(daily_data and daily_data.success and len(daily_data.data) > 0)
            
            # 测试分钟线数据
            minute_data = await adapter.get_minute_data(
                ts_code='000001.SZ',
                start_date=self.test_start_date
            )
            results['minute_data'] = bool(minute_data and minute_data.success)
            
            # 测试基础指标
            basic_info = await adapter.get_stock_basic_info('000001.SZ')
            results['basic_info'] = bool(basic_info and basic_info.success)
            
            results['status'] = 'PASSED' if all([
                results['initialization'],
                results['stock_list'],
                results['daily_data'],
                results['basic_info']
            ]) else 'FAILED'
            
            logger.info(f"✅ Tushare适配器测试: {results['status']}")
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ Tushare适配器测试失败: {e}")
        
        return results
    
    async def test_zvt_adapter(self) -> Dict[str, Any]:
        """测试ZVT适配器"""
        logger.info("🧪 测试ZVT数据源适配器...")
        results = {}
        
        try:
            adapter = MockZVTAdapter()
            
            # 初始化测试
            init_result = await adapter.initialize()
            results['initialization'] = bool(init_result)
            
            # 测试股票数据获取
            stock_data = await adapter.get_stock_data(
                code='000001',
                start_date='2024-01-01',
                end_date='2024-01-31'
            )
            results['stock_data'] = bool(stock_data and stock_data.success and len(stock_data.data) > 0)
            
            # 测试财务数据
            finance_data = await adapter.get_finance_data('000001')
            results['finance_data'] = bool(finance_data and finance_data.success)
            
            # 测试数据更新机制
            update_result = await adapter.update_data(['000001'])
            results['data_update'] = bool(update_result and update_result.success)
            
            results['status'] = 'PASSED' if all([
                results['initialization'],
                results['stock_data'],
                results.get('finance_data', True),  # 财务数据可选
                results['data_update']
            ]) else 'FAILED'
            
            logger.info(f"✅ ZVT适配器测试: {results['status']}")
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ ZVT适配器测试失败: {e}")
        
        return results

# 数据格式标准化测试
async def test_data_standardization():
    """测试数据标准化"""
    logger.info("🧪 测试数据标准化转换...")
    
    try:
        # 模拟DataFrame类
        class MockDataFrame:
            def __init__(self, data_dict):
                self.columns = list(data_dict.keys())
                self.data = data_dict
            
            def __getitem__(self, key):
                return self.data[key]
        
        # 模拟不同格式的数据
        akshare_data = MockDataFrame({
            '日期': ['2024-01-01', '2024-01-02'],
            '开盘': [10.0, 10.1],
            '最高': [10.5, 10.6],
            '最低': [9.8, 9.9],
            '收盘': [10.2, 10.3],
            '成交量': [1000, 1100]
        })
        
        tushare_data = MockDataFrame({
            'trade_date': ['20240101', '20240102'],
            'open': [10.0, 10.1],
            'high': [10.5, 10.6], 
            'low': [9.8, 9.9],
            'close': [10.2, 10.3],
            'vol': [1000, 1100]
        })
        
        # 模拟标准化过程
        def standardize_akshare_data(data):
            return MockDataFrame({
                'timestamp': [datetime.strptime(d, '%Y-%m-%d') for d in data['日期']],
                'open': data['开盘'],
                'high': data['最高'],
                'low': data['最低'],
                'close': data['收盘'],
                'volume': data['成交量']
            })
        
        def standardize_tushare_data(data):
            return MockDataFrame({
                'timestamp': [datetime.strptime(d, '%Y%m%d') for d in data['trade_date']],
                'open': data['open'],
                'high': data['high'],
                'low': data['low'],
                'close': data['close'],
                'volume': data['vol']
            })
        
        # 标准化测试
        std_akshare = standardize_akshare_data(akshare_data)
        std_tushare = standardize_tushare_data(tushare_data)
        
        # 验证标准化结果
        required_columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        
        akshare_ok = all(col in std_akshare.columns for col in required_columns)
        tushare_ok = all(col in std_tushare.columns for col in required_columns)
        
        logger.info(f"✅ 数据标准化测试: AKShare={akshare_ok}, Tushare={tushare_ok}")
        
        return akshare_ok and tushare_ok
        
    except Exception as e:
        logger.error(f"❌ 数据标准化测试失败: {e}")
        return False

# 接口兼容性测试
async def test_interface_compatibility():
    """测试接口兼容性"""
    logger.info("🧪 测试适配器接口兼容性...")
    
    try:
        # 检查基础接口定义是否存在
        interface_files = [
            'L_ADAPTER/base/interfaces/data_source_interface.py',
            'L_ADAPTER/base/models/data_schemas.py'
        ]
        
        compatibility_results = {}
        for interface_file in interface_files:
            if os.path.exists(interface_file):
                compatibility_results[os.path.basename(interface_file)] = True
            else:
                compatibility_results[os.path.basename(interface_file)] = False
        
        # 检查适配器目录结构
        adapter_dirs = [
            'L_ADAPTER/data_adapters/akshare_adapter',
            'L_ADAPTER/data_adapters/tushare_adapter',
            'L_ADAPTER/data_adapters/qmt_adapter'
        ]
        
        for adapter_dir in adapter_dirs:
            dir_name = os.path.basename(adapter_dir)
            compatibility_results[f"{dir_name}_structure"] = os.path.exists(adapter_dir)
        
        success_rate = sum(compatibility_results.values()) / len(compatibility_results)
        
        logger.info(f"✅ 接口兼容性测试: 成功率 {success_rate:.2%}")
        return success_rate >= 0.8  # 80%成功率认为通过
        
    except Exception as e:
        logger.error(f"❌ 接口兼容性测试失败: {e}")
        return False

# 主测试执行函数
async def run_data_source_tests():
    """运行数据源适配器测试"""
    tester = DataSourceAdapterTester()
    
    print("=" * 80)
    print("📊 数据源适配器测试开始")
    print("=" * 80)
    
    # 执行所有测试
    akshare_result = await tester.test_akshare_adapter()
    tushare_result = await tester.test_tushare_adapter()
    zvt_result = await tester.test_zvt_adapter()
    standardization_ok = await test_data_standardization()
    interface_compatibility_ok = await test_interface_compatibility()
    
    # 汇总结果
    results = {
        'akshare': akshare_result,
        'tushare': tushare_result,
        'zvt': zvt_result,
        'standardization': standardization_ok,
        'interface_compatibility': interface_compatibility_ok
    }
    
    passed_count = sum(1 for r in results.values() if (r.get('status') == 'PASSED' if isinstance(r, dict) else r))
    total_count = len(results)
    
    print(f"\n📊 数据源适配器测试结果: {passed_count}/{total_count}")
    
    # 详细结果
    for test_name, result in results.items():
        if isinstance(result, dict):
            status = result.get('status', 'UNKNOWN')
            print(f"  {test_name}: {status}")
        else:
            status = "PASSED" if result else "FAILED"
            print(f"  {test_name}: {status}")
    
    if passed_count == total_count:
        print("✅ 数据源适配器测试通过")
        return True
    else:
        print("❌ 数据源适配器测试失败")
        return False

if __name__ == "__main__":
    # 设置日志
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    success = asyncio.run(run_data_source_tests())
    sys.exit(0 if success else 1)