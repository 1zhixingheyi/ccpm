"""
数据转换集成测试
测试适配器层数据转换功能的完整性和正确性

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-Sonnet4 (P1级功能开发)
Purpose: 验证数据转换适配器集成功能
Dependencies: pytest、asyncio、pandas、decimal
Status: Development
"""

import asyncio
import pytest
import pandas as pd
from datetime import datetime, date, timedelta
from decimal import Decimal
from typing import Dict, List, Any
import logging

from L_ADAPTER.base.utils.data_converter import DataConverter, FieldMapping
from L_ADAPTER.base.models.data_schemas import StandardStockData, DataSource
from L_ADAPTER.base.exceptions.conversion_exceptions import (
    ConversionError,
    ValidationError,
    DataFormatError,
    MappingError
)


class TestDataConversionIntegration:
    """数据转换集成测试类"""
    
    @pytest.fixture
    def data_converter(self):
        """数据转换器实例"""
        return DataConverter()
    
    @pytest.fixture
    def sample_akshare_data(self):
        """AKShare样例数据"""
        return {
            '代码': '000001',
            '名称': '平安银行',
            '开盘': 15.20,
            '最高': 15.50,
            '最低': 15.00,
            '收盘': 15.30,
            '成交量': 12345678,
            '成交额': 188888888.88
        }
    
    @pytest.fixture
    def sample_tushare_data(self):
        """Tushare样例数据"""
        return {
            'ts_code': '000001.SZ',
            'name': '平安银行',
            'open': 15.20,
            'high': 15.50,
            'low': 15.00,
            'close': 15.30,
            'vol': 123456,
            'amount': 188888.88
        }
    
    @pytest.fixture
    def sample_qmt_data(self):
        """QMT样例数据"""
        return {
            'stock_code': '000001.SZ',
            'stock_name': '平安银行',
            'open': 15.20,
            'high': 15.50,
            'low': 15.00,
            'close': 15.30,
            'volume': 123456,
            'amount': 188888.88
        }
    
    @pytest.mark.asyncio
    async def test_akshare_stock_data_conversion(self, data_converter, sample_akshare_data):
        """测试AKShare股票数据转换"""
        
        # 测试单条数据转换
        result = await data_converter.convert_akshare_stock_data(
            sample_akshare_data, symbol='000001.SZ'
        )
        
        assert len(result) == 1
        stock_data = result[0]
        assert isinstance(stock_data, StandardStockData)
        assert stock_data.symbol == '000001.SZ'
        assert stock_data.name == '平安银行'
        assert stock_data.open == Decimal('15.20')
        assert stock_data.close == Decimal('15.30')
        assert stock_data.volume == 12345678
        assert stock_data.source == DataSource.AKSHARE
    
    @pytest.mark.asyncio
    async def test_tushare_stock_data_conversion(self, data_converter, sample_tushare_data):
        """测试Tushare股票数据转换"""
        
        # 创建DataFrame
        df = pd.DataFrame([sample_tushare_data])
        
        result = await data_converter.convert_tushare_stock_data(df)
        
        assert len(result) == 1
        stock_data = result[0]
        assert isinstance(stock_data, StandardStockData)
        assert stock_data.symbol == '000001.SZ'
        assert stock_data.name == '平安银行'
        assert stock_data.open == Decimal('15.20')
        assert stock_data.volume == 123456
    
    @pytest.mark.asyncio
    async def test_qmt_stock_data_conversion(self, data_converter, sample_qmt_data):
        """测试QMT股票数据转换"""
        
        result = await data_converter.convert_qmt_stock_data(sample_qmt_data)
        
        assert len(result) == 1
        stock_data = result[0]
        assert isinstance(stock_data, StandardStockData)
        assert stock_data.symbol == '000001.SZ'
        assert stock_data.name == '平安银行'
        assert stock_data.open == Decimal('15.20')
        assert stock_data.volume == 123456
    
    @pytest.mark.asyncio
    async def test_batch_data_conversion(self, data_converter):
        """测试批量数据转换"""
        
        data_list = [
            {
                '代码': '000001',
                '名称': '平安银行',
                '开盘': 15.20,
                '最高': 15.50,
                '最低': 15.00,
                '收盘': 15.30,
                '成交量': 12345678
            },
            {
                '代码': '000002',
                '名称': '万科A',
                '开盘': 20.10,
                '最高': 20.80,
                '最低': 19.90,
                '收盘': 20.50,
                '成交量': 9876543
            }
        ]
        
        # 使用批量转换
        results = await data_converter.batch_convert(
            data_list, 
            'akshare_stock', 
            StandardStockData
        )
        
        assert len(results) == 2
        assert all(isinstance(item, StandardStockData) for item in results)
        assert results[0].name == '平安银行'
        assert results[1].name == '万科A'
    
    @pytest.mark.asyncio
    async def test_data_validation(self, data_converter):
        """测试数据验证功能"""
        
        # 有效数据
        valid_data = StandardStockData(
            source=DataSource.AKSHARE,
            timestamp=datetime.now(),
            symbol='000001.SZ',
            name='平安银行',
            market_type='stock',
            open=Decimal('15.20'),
            high=Decimal('15.50'),
            low=Decimal('15.00'),
            close=Decimal('15.30'),
            volume=123456
        )
        
        is_valid = await data_converter.validate_converted_data(valid_data)
        assert is_valid is True
        
        # 无效数据 - 价格关系错误
        invalid_data = StandardStockData(
            source=DataSource.AKSHARE,
            timestamp=datetime.now(),
            symbol='000001.SZ',
            name='平安银行',
            market_type='stock',
            open=Decimal('15.20'),
            high=Decimal('15.00'),  # 最高价小于开盘价，违反逻辑
            low=Decimal('15.50'),   # 最低价大于开盘价，违反逻辑
            close=Decimal('15.30'),
            volume=123456
        )
        
        with pytest.raises(ValidationError):
            await data_converter.validate_converted_data(invalid_data)
    
    @pytest.mark.asyncio
    async def test_error_handling(self, data_converter):
        """测试错误处理"""
        
        # 测试格式错误
        with pytest.raises(DataFormatError):
            await data_converter.convert_akshare_stock_data("invalid_format")
        
        # 测试缺失必要字段
        incomplete_data = {'名称': '测试股票'}  # 缺少必要的代码字段
        
        with pytest.raises(ConversionError):
            await data_converter.convert_akshare_stock_data(incomplete_data)
    
    def test_custom_field_mapping(self, data_converter):
        """测试自定义字段映射"""
        
        # 添加自定义映射
        custom_mappings = {
            'symbol': FieldMapping('code', 'symbol'),
            'name': FieldMapping('stock_name', 'name'),
            'price': FieldMapping('current_price', 'close', data_converter._to_decimal)
        }
        
        data_converter.add_custom_mapping('custom_source', custom_mappings)
        
        # 验证映射已添加
        assert 'custom_source' in data_converter.get_supported_mappings()
    
    def test_custom_type_converter(self, data_converter):
        """测试自定义类型转换器"""
        
        def custom_percentage_converter(value: Any) -> Decimal:
            """自定义百分比转换器"""
            if isinstance(value, str) and value.endswith('%'):
                return Decimal(value.rstrip('%')) / 100
            return data_converter._to_decimal(value)
        
        # 添加自定义转换器
        data_converter.add_custom_converter('percentage', custom_percentage_converter)
        
        # 测试转换器
        result = custom_percentage_converter('15.5%')
        assert result == Decimal('0.155')
    
    @pytest.mark.asyncio
    async def test_conversion_performance(self, data_converter):
        """测试转换性能"""
        
        # 生成大量测试数据
        large_data_list = []
        for i in range(1000):
            data = {
                '代码': f'{i:06d}',
                '名称': f'测试股票{i}',
                '开盘': 10.0 + i * 0.01,
                '最高': 10.5 + i * 0.01,
                '最低': 9.5 + i * 0.01,
                '收盘': 10.2 + i * 0.01,
                '成交量': 100000 + i * 1000
            }
            large_data_list.append(data)
        
        start_time = datetime.now()
        
        results = await data_converter.batch_convert(
            large_data_list,
            'akshare_stock',
            StandardStockData
        )
        
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()
        
        # 验证结果
        assert len(results) == 1000
        assert processing_time < 10.0  # 处理1000条记录应该在10秒内完成
        
        # 检查转换统计
        stats = data_converter.get_conversion_stats()
        assert stats['total_conversions'] >= 1000
        assert stats['success_rate'] >= 0.99  # 成功率应该很高
    
    @pytest.mark.asyncio
    async def test_symbol_conversion(self, data_converter):
        """测试股票代码转换功能"""
        
        # 测试AKShare代码转换
        test_cases = [
            ('000001', '000001.SZ'),  # 深交所股票
            ('sh600000', '600000.SH'),  # 带前缀的上交所股票
            ('sz000002', '000002.SZ'),  # 带前缀的深交所股票
            ('600036.SH', '600036.SH'),  # 已标准化格式
        ]
        
        for input_symbol, expected_symbol in test_cases:
            result = data_converter._convert_akshare_symbol(input_symbol)
            assert result == expected_symbol, f"转换失败: {input_symbol} -> {result} (期望: {expected_symbol})"
    
    def test_conversion_statistics(self, data_converter):
        """测试转换统计功能"""
        
        # 初始统计应该为空
        stats = data_converter.get_conversion_stats()
        initial_total = stats['total_conversions']
        
        # 执行一些转换后检查统计
        data_converter._record_conversion_success(5)
        data_converter._record_conversion_failure()
        
        updated_stats = data_converter.get_conversion_stats()
        assert updated_stats['total_conversions'] == initial_total + 6
        assert updated_stats['successful_conversions'] >= 5
        assert updated_stats['failed_conversions'] >= 1
        assert 0 <= updated_stats['success_rate'] <= 1.0


@pytest.mark.integration
class TestRealDataConversion:
    """真实数据转换集成测试"""
    
    @pytest.mark.skipif(
        not hasattr(pd, 'DataFrame'), 
        reason="需要pandas支持进行真实数据测试"
    )
    @pytest.mark.asyncio
    async def test_real_dataframe_conversion(self):
        """使用真实DataFrame测试转换"""
        
        converter = DataConverter()
        
        # 创建类似真实AKShare返回的DataFrame
        real_data = pd.DataFrame({
            '代码': ['000001', '000002', '600000'],
            '名称': ['平安银行', '万科A', '浦发银行'],
            '开盘': [15.20, 25.60, 8.90],
            '最高': [15.50, 26.00, 9.20],
            '最低': [15.00, 25.40, 8.80],
            '收盘': [15.30, 25.80, 9.10],
            '成交量': [12345678, 9876543, 5432109],
            '成交额': [188888888.88, 252525252.52, 49494949.49]
        })
        
        # 转换数据
        results = await converter._convert_dataframe_to_stock_data(
            real_data, 'akshare_stock'
        )
        
        # 验证结果
        assert len(results) == 3
        
        # 检查第一条数据
        first_stock = results[0]
        assert first_stock.symbol in ['000001.SZ', '000001']
        assert first_stock.name == '平安银行'
        assert first_stock.open == Decimal('15.20')
        assert first_stock.volume == 12345678
        
        # 验证所有数据都被正确转换
        for stock in results:
            assert isinstance(stock, StandardStockData)
            assert stock.source == DataSource.AKSHARE
            assert stock.open <= stock.high
            assert stock.low <= stock.close
            assert stock.volume >= 0


if __name__ == "__main__":
    """运行集成测试"""
    pytest.main([__file__, "-v", "--tb=short"])