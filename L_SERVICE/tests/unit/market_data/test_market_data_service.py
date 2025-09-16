"""
MarketDataService 单元测试

测试市场数据服务的核心功能：
1. 实时数据获取和验证
2. 历史数据查询和缓存
3. 数据质量检查和处理
4. 异常处理和故障恢复
5. 性能和并发安全

Author: Claude-06 (Service Layer Developer)
Created: 2025-08-28
Version: v1.0
Coverage Target: 95%+
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Any, List
import uuid

# 导入被测试的服务
from market_data_service.services.market_data_service import MarketDataService
from market_data_service.models.market_data_models import MarketData, DataQualityResult
from base.models.service_models import ServiceRequest, ServiceResponse, ErrorResponse

# 导入测试工具
from tests.utils.test_helpers import (
    AsyncTestHelper, 
    DataValidator, 
    PerformanceBenchmark,
    AssertionExtensions
)


@pytest.mark.unit
class TestMarketDataService:
    """MarketDataService核心功能测试"""
    
    @pytest.fixture
    async def market_data_service(self, test_config, mock_redis_cache, mock_database):
        """创建MarketDataService实例"""
        service = MarketDataService(config=test_config)
        service._cache = mock_redis_cache
        service._database = mock_database
        yield service
        await service.shutdown()
    
    
    # === 实时数据获取测试 ===
    
    async def test_get_real_time_data_success(self, market_data_service, sample_market_data):
        """测试成功获取实时数据"""
        # 模拟数据源返回
        with patch.object(market_data_service, '_fetch_from_source') as mock_fetch:
            mock_fetch.return_value = sample_market_data
            
            result = await market_data_service.get_real_time_data('000001.SZ')
            
            assert result is not None
            assert result['symbol'] == '000001.SZ'
            assert 'timestamp' in result
            assert 'close' in result
            
            # 验证数据质量
            assert DataValidator.validate_market_data(result)
    
    
    async def test_get_real_time_data_with_cache(self, market_data_service, mock_redis_cache):
        """测试缓存机制"""
        symbol = '000001.SZ'
        cached_data = {
            'symbol': symbol,
            'price': '10.20',
            'timestamp': datetime.now().isoformat()
        }
        
        # 设置缓存数据
        await mock_redis_cache.set(f"realtime:{symbol}", str(cached_data))
        
        result = await market_data_service.get_real_time_data(symbol)
        
        # 验证使用了缓存
        assert result is not None
        assert result['symbol'] == symbol
    
    
    async def test_get_real_time_data_cache_miss(self, market_data_service, sample_market_data):
        """测试缓存失效时的数据获取"""
        with patch.object(market_data_service, '_fetch_from_source') as mock_fetch:
            mock_fetch.return_value = sample_market_data
            
            # 缓存为空时
            result = await market_data_service.get_real_time_data('000001.SZ')
            
            assert result is not None
            mock_fetch.assert_called_once()
    
    
    async def test_get_real_time_data_timeout(self, market_data_service):
        """测试数据获取超时"""
        with patch.object(market_data_service, '_fetch_from_source') as mock_fetch:
            # 模拟超时
            mock_fetch.side_effect = asyncio.TimeoutError("数据获取超时")
            
            with pytest.raises(Exception) as exc_info:
                await market_data_service.get_real_time_data('000001.SZ')
            
            assert "超时" in str(exc_info.value)
    
    
    # === 历史数据查询测试 ===
    
    async def test_get_historical_data_success(self, market_data_service, test_data_generator):
        """测试成功获取历史数据"""
        symbol = '000001.SZ'
        start_date = datetime.now() - timedelta(days=30)
        end_date = datetime.now()
        
        # 生成测试数据
        mock_data = test_data_generator.generate_time_series_data(symbol, start_date, end_date)
        
        with patch.object(market_data_service, '_query_historical_data') as mock_query:
            mock_query.return_value = mock_data
            
            result = await market_data_service.get_historical_data(
                symbol=symbol,
                start_date=start_date,
                end_date=end_date
            )
            
            assert len(result) > 0
            assert all(item['symbol'] == symbol for item in result)
            assert all(DataValidator.validate_market_data(item) for item in result)
    
    
    async def test_get_historical_data_empty_result(self, market_data_service):
        """测试历史数据查询无结果"""
        with patch.object(market_data_service, '_query_historical_data') as mock_query:
            mock_query.return_value = []
            
            result = await market_data_service.get_historical_data(
                symbol='999999.SZ',  # 不存在的股票
                start_date=datetime.now() - timedelta(days=30),
                end_date=datetime.now()
            )
            
            assert result == []
    
    
    async def test_get_historical_data_invalid_date_range(self, market_data_service):
        """测试无效日期范围"""
        start_date = datetime.now()
        end_date = datetime.now() - timedelta(days=30)  # 结束日期早于开始日期
        
        with pytest.raises(ValueError) as exc_info:
            await market_data_service.get_historical_data(
                symbol='000001.SZ',
                start_date=start_date,
                end_date=end_date
            )
        
        assert "日期范围" in str(exc_info.value)
    
    
    # === 数据质量检查测试 ===
    
    async def test_validate_data_quality_success(self, market_data_service, sample_market_data):
        """测试数据质量验证成功"""
        result = await market_data_service.validate_data_quality(sample_market_data)
        
        assert isinstance(result, DataQualityResult)
        assert result.is_valid == True
        assert result.confidence_score >= Decimal('0.8')
        assert len(result.issues) == 0
    
    
    async def test_validate_data_quality_price_anomaly(self, market_data_service):
        """测试价格异常检测"""
        # 异常数据：低价 > 高价
        invalid_data = {
            'symbol': '000001.SZ',
            'timestamp': datetime.now(),
            'open': Decimal('10.00'),
            'high': Decimal('9.50'),  # 高价低于开盘价
            'low': Decimal('10.50'),  # 低价高于开盘价
            'close': Decimal('10.00'),
            'volume': 1000000
        }
        
        result = await market_data_service.validate_data_quality(invalid_data)
        
        assert isinstance(result, DataQualityResult)
        assert result.is_valid == False
        assert len(result.issues) > 0
        assert any('价格逻辑' in issue.description for issue in result.issues)
    
    
    async def test_validate_data_quality_volume_anomaly(self, market_data_service):
        """测试成交量异常检测"""
        invalid_data = {
            'symbol': '000001.SZ',
            'timestamp': datetime.now(),
            'open': Decimal('10.00'),
            'high': Decimal('10.50'),
            'low': Decimal('9.50'),
            'close': Decimal('10.00'),
            'volume': -1000  # 负成交量
        }
        
        result = await market_data_service.validate_data_quality(invalid_data)
        
        assert result.is_valid == False
        assert any('成交量' in issue.description for issue in result.issues)
    
    
    # === 缓存管理测试 ===
    
    async def test_cache_hit_performance(self, market_data_service, mock_redis_cache, performance_monitor):
        """测试缓存命中性能"""
        symbol = '000001.SZ'
        
        # 预设缓存数据
        cached_data = {'symbol': symbol, 'price': '10.20'}
        await mock_redis_cache.set(f"realtime:{symbol}", str(cached_data))
        
        # 性能测试
        performance_monitor.start_timer("cache_hit")
        result = await market_data_service.get_real_time_data(symbol)
        performance_monitor.end_timer("cache_hit")
        
        # 验证性能 (缓存命中应该 < 10ms)
        duration = performance_monitor.get_duration("cache_hit")
        AssertionExtensions.assert_performance_within_bounds(
            duration * 1000, 10.0, "缓存命中"
        )
    
    
    async def test_cache_invalidation(self, market_data_service, mock_redis_cache):
        """测试缓存失效机制"""
        symbol = '000001.SZ'
        
        # 设置过期缓存
        old_data = {'symbol': symbol, 'price': '10.00', 'timestamp': '2025-01-01'}
        await mock_redis_cache.set(f"realtime:{symbol}", str(old_data))
        
        # 获取数据应该触发缓存更新
        with patch.object(market_data_service, '_fetch_from_source') as mock_fetch:
            new_data = {'symbol': symbol, 'price': '10.20', 'timestamp': datetime.now().isoformat()}
            mock_fetch.return_value = new_data
            
            result = await market_data_service.get_real_time_data(symbol)
            
            assert result['price'] == '10.20'  # 应该是新数据
            mock_fetch.assert_called_once()
    
    
    # === 并发安全测试 ===
    
    async def test_concurrent_data_requests(self, market_data_service, concurrency_test_helper):
        """测试并发数据请求安全性"""
        symbol = '000001.SZ'
        
        # 创建多个并发请求
        async def get_data():
            return await market_data_service.get_real_time_data(symbol)
        
        # 运行并发测试
        operations = [get_data for _ in range(50)]  # 50个并发请求
        results = await concurrency_test_helper.run_concurrent_operations(operations)
        
        # 分析结果
        analysis = concurrency_test_helper.analyze_concurrency_results(results)
        
        # 验证并发安全
        assert analysis['success_rate'] >= 0.95, f"并发成功率过低: {analysis['success_rate']}"
        assert analysis['failed_operations'] == 0, "并发请求出现失败"
    
    
    # === 故障切换测试 ===
    
    async def test_data_source_failover(self, market_data_service, sample_market_data):
        """测试数据源故障切换"""
        symbol = '000001.SZ'
        
        # 模拟主数据源失败，备用数据源成功
        with patch.object(market_data_service, '_fetch_from_primary_source') as mock_primary:
            with patch.object(market_data_service, '_fetch_from_backup_source') as mock_backup:
                mock_primary.side_effect = Exception("主数据源故障")
                mock_backup.return_value = sample_market_data
                
                result = await market_data_service.get_real_time_data(symbol)
                
                assert result is not None
                assert result['symbol'] == symbol
                
                # 验证故障切换逻辑
                mock_primary.assert_called_once()
                mock_backup.assert_called_once()
    
    
    async def test_all_data_sources_fail(self, market_data_service):
        """测试所有数据源都失败的情况"""
        symbol = '000001.SZ'
        
        with patch.object(market_data_service, '_fetch_from_primary_source') as mock_primary:
            with patch.object(market_data_service, '_fetch_from_backup_source') as mock_backup:
                mock_primary.side_effect = Exception("主数据源故障")
                mock_backup.side_effect = Exception("备用数据源故障")
                
                with pytest.raises(Exception) as exc_info:
                    await market_data_service.get_real_time_data(symbol)
                
                assert "数据源" in str(exc_info.value)
    
    
    # === 健康检查测试 ===
    
    async def test_health_check_healthy(self, market_data_service):
        """测试健康检查 - 正常状态"""
        with patch.object(market_data_service, '_check_data_sources') as mock_check:
            mock_check.return_value = True
            
            result = await market_data_service.health_check()
            
            assert result.status == 'healthy'
            assert result.service_name == 'MarketDataService'
            assert 'data_sources' in result.details
    
    
    async def test_health_check_degraded(self, market_data_service):
        """测试健康检查 - 降级状态"""
        with patch.object(market_data_service, '_check_data_sources') as mock_check:
            # 模拟部分数据源不可用
            mock_check.return_value = False
            
            result = await market_data_service.health_check()
            
            assert result.status == 'degraded'
            assert 'data_sources' in result.details
    
    
    # === 数据订阅测试 ===
    
    async def test_subscribe_real_time_data(self, market_data_service, mock_event_bus):
        """测试实时数据订阅"""
        symbol = '000001.SZ'
        received_data = []
        
        async def data_handler(data):
            received_data.append(data)
        
        # 订阅数据
        await market_data_service.subscribe_real_time_data(symbol, data_handler)
        
        # 模拟数据推送
        test_data = {
            'symbol': symbol,
            'price': Decimal('10.25'),
            'timestamp': datetime.now()
        }
        
        await market_data_service._publish_real_time_data(test_data)
        
        # 验证订阅生效
        await AsyncTestHelper.wait_for_condition(
            lambda: len(received_data) > 0,
            timeout=2.0
        )
        
        assert len(received_data) == 1
        assert received_data[0]['symbol'] == symbol
    
    
    async def test_unsubscribe_real_time_data(self, market_data_service):
        """测试取消数据订阅"""
        symbol = '000001.SZ'
        received_data = []
        
        async def data_handler(data):
            received_data.append(data)
        
        # 订阅后取消
        subscription_id = await market_data_service.subscribe_real_time_data(symbol, data_handler)
        await market_data_service.unsubscribe_real_time_data(subscription_id)
        
        # 推送数据不应该被接收
        test_data = {'symbol': symbol, 'price': Decimal('10.25')}
        await market_data_service._publish_real_time_data(test_data)
        
        # 等待确认没有接收到数据
        await asyncio.sleep(0.5)
        assert len(received_data) == 0
    
    
    # === 批量数据处理测试 ===
    
    async def test_batch_get_real_time_data(self, market_data_service, test_data_generator):
        """测试批量获取实时数据"""
        symbols = ['000001.SZ', '000002.SZ', '600036.SH', '600519.SH']
        
        with patch.object(market_data_service, '_fetch_from_source') as mock_fetch:
            # 为每个股票返回不同数据
            def side_effect(symbol):
                return {
                    'symbol': symbol,
                    'price': Decimal('10.20'),
                    'timestamp': datetime.now()
                }
            
            mock_fetch.side_effect = side_effect
            
            result = await market_data_service.batch_get_real_time_data(symbols)
            
            assert len(result) == len(symbols)
            assert all(item['symbol'] in symbols for item in result)
            assert mock_fetch.call_count == len(symbols)
    
    
    async def test_batch_get_partial_failure(self, market_data_service):
        """测试批量获取部分失败"""
        symbols = ['000001.SZ', 'INVALID.SZ', '600036.SH']
        
        with patch.object(market_data_service, '_fetch_from_source') as mock_fetch:
            def side_effect(symbol):
                if symbol == 'INVALID.SZ':
                    raise ValueError("无效股票代码")
                return {
                    'symbol': symbol,
                    'price': Decimal('10.20'),
                    'timestamp': datetime.now()
                }
            
            mock_fetch.side_effect = side_effect
            
            result = await market_data_service.batch_get_real_time_data(symbols, fail_fast=False)
            
            # 应该返回成功的数据和错误信息
            assert len(result['successful']) == 2  # 2个成功
            assert len(result['failed']) == 1     # 1个失败
            assert 'INVALID.SZ' in result['failed']
    
    
    # === 数据质量处理器测试 ===
    
    async def test_data_quality_processor_integration(self, market_data_service):
        """测试数据质量处理器集成"""
        # 提供包含异常的数据
        problematic_data = {
            'symbol': '000001.SZ',
            'timestamp': datetime.now(),
            'open': Decimal('10.00'),
            'high': Decimal('8.00'),  # 异常：高价低于开盘价
            'low': Decimal('12.00'),  # 异常：低价高于开盘价
            'close': Decimal('10.20'),
            'volume': 1000000
        }
        
        # 数据质量处理应该修复或标记异常
        result = await market_data_service.process_with_quality_check(problematic_data)
        
        if result['quality_result']['is_valid']:
            # 如果数据被修复，验证修复后的逻辑
            assert result['data']['low'] <= result['data']['open']
            assert result['data']['open'] <= result['data']['high']
        else:
            # 如果数据无法修复，应该有明确的问题标识
            assert len(result['quality_result']['issues']) > 0
    
    
    # === 性能测试 ===
    
    @pytest.mark.performance  
    async def test_real_time_data_performance(self, market_data_service, performance_benchmark):
        """测试实时数据获取性能"""
        symbol = '000001.SZ'
        
        with patch.object(market_data_service, '_fetch_from_source') as mock_fetch:
            mock_fetch.return_value = {
                'symbol': symbol,
                'price': Decimal('10.20'),
                'timestamp': datetime.now()
            }
            
            # 执行性能测试
            start_time = time.perf_counter()
            
            # 连续100次请求
            tasks = []
            for _ in range(100):
                tasks.append(market_data_service.get_real_time_data(symbol))
            
            await asyncio.gather(*tasks)
            
            end_time = time.perf_counter()
            total_duration = end_time - start_time
            
            # 记录性能基准
            performance_benchmark.record_benchmark("real_time_data_batch_100", total_duration, 100)
            
            # 验证性能要求：平均 < 10ms per request
            avg_per_request = (total_duration / 100) * 1000
            AssertionExtensions.assert_performance_within_bounds(
                avg_per_request, 10.0, "实时数据获取"
            )
    
    
    @pytest.mark.performance
    async def test_historical_data_query_performance(self, market_data_service, test_data_generator):
        """测试历史数据查询性能"""
        symbol = '000001.SZ'
        
        # 生成大量历史数据
        large_dataset = test_data_generator.generate_time_series_data(
            symbol, 
            datetime.now() - timedelta(days=365),  # 1年数据
            datetime.now()
        )
        
        with patch.object(market_data_service, '_query_historical_data') as mock_query:
            mock_query.return_value = large_dataset
            
            start_time = time.perf_counter()
            
            result = await market_data_service.get_historical_data(
                symbol=symbol,
                start_date=datetime.now() - timedelta(days=365),
                end_date=datetime.now()
            )
            
            end_time = time.perf_counter()
            duration_ms = (end_time - start_time) * 1000
            
            # 验证大数据集查询性能 < 500ms
            AssertionExtensions.assert_performance_within_bounds(
                duration_ms, 500.0, "历史数据查询"
            )
            
            assert len(result) > 300  # 至少300天数据
    
    
    # === 错误处理测试 ===
    
    async def test_error_recovery_mechanism(self, market_data_service):
        """测试错误恢复机制"""
        symbol = '000001.SZ'
        call_count = 0
        
        def failing_fetch(sym):
            nonlocal call_count
            call_count += 1
            if call_count <= 2:  # 前两次失败
                raise Exception("临时网络故障")
            return {
                'symbol': sym,
                'price': Decimal('10.20'),
                'timestamp': datetime.now()
            }
        
        with patch.object(market_data_service, '_fetch_from_source') as mock_fetch:
            mock_fetch.side_effect = failing_fetch
            
            # 应该在重试后成功
            result = await market_data_service.get_real_time_data(symbol)
            
            assert result is not None
            assert result['symbol'] == symbol
            assert call_count == 3  # 验证重试了3次
    
    
    async def test_circuit_breaker_mechanism(self, market_data_service):
        """测试熔断器机制"""
        symbol = '000001.SZ'
        
        with patch.object(market_data_service, '_fetch_from_source') as mock_fetch:
            # 连续失败触发熔断
            mock_fetch.side_effect = Exception("持续服务故障")
            
            # 多次失败后应该触发熔断
            for _ in range(5):
                with pytest.raises(Exception):
                    await market_data_service.get_real_time_data(symbol)
            
            # 熔断状态下应该快速失败
            start_time = time.perf_counter()
            with pytest.raises(Exception):
                await market_data_service.get_real_time_data(symbol)
            duration = time.perf_counter() - start_time
            
            # 熔断状态下应该快速失败 < 50ms
            assert duration < 0.05, "熔断器未快速失败"
    
    
    # === 服务生命周期测试 ===
    
    async def test_service_startup_and_shutdown(self, test_config):
        """测试服务启动和关闭"""
        service = MarketDataService(config=test_config)
        
        # 测试启动
        await service.startup()
        assert service.is_running
        
        # 测试健康状态
        health = await service.health_check()
        assert health.status in ['healthy', 'degraded']
        
        # 测试关闭
        await service.shutdown()
        assert not service.is_running
    
    
    # === 配置管理测试 ===
    
    async def test_config_validation(self, test_config):
        """测试配置验证"""
        # 有效配置
        service = MarketDataService(config=test_config)
        assert service._config is not None
        
        # 无效配置
        invalid_config = {}
        with pytest.raises(ValueError):
            MarketDataService(config=invalid_config)
    
    
    async def test_config_hot_reload(self, market_data_service):
        """测试配置热重载"""
        # 新配置
        new_config = {
            'cache_ttl': 300,  # 5分钟
            'retry_attempts': 5,
            'timeout_seconds': 15
        }
        
        # 热重载配置
        await market_data_service.reload_config(new_config)
        
        # 验证配置生效
        assert market_data_service._config['cache_ttl'] == 300
        assert market_data_service._config['retry_attempts'] == 5
    
    
    # === 数据完整性测试 ===
    
    async def test_data_completeness_check(self, market_data_service, test_data_generator):
        """测试数据完整性检查"""
        symbol = '000001.SZ'
        start_date = datetime.now() - timedelta(days=7)
        end_date = datetime.now()
        
        # 生成部分缺失的数据
        complete_data = test_data_generator.generate_time_series_data(symbol, start_date, end_date)
        incomplete_data = complete_data[::2]  # 移除一半数据
        
        with patch.object(market_data_service, '_query_historical_data') as mock_query:
            mock_query.return_value = incomplete_data
            
            result = await market_data_service.check_data_completeness(symbol, start_date, end_date)
            
            assert result['is_complete'] == False
            assert len(result['missing_periods']) > 0
            assert result['completeness_rate'] < 1.0
    
    
    async def test_data_consistency_validation(self, market_data_service):
        """测试数据一致性验证"""
        symbol = '000001.SZ'
        
        # 创建不一致的数据
        inconsistent_data = [
            {
                'symbol': symbol,
                'timestamp': datetime.now() - timedelta(days=1),
                'close': Decimal('10.00')
            },
            {
                'symbol': symbol,
                'timestamp': datetime.now(),
                'open': Decimal('12.00'),  # 不一致：开盘价与前一日收盘价差异过大
                'close': Decimal('12.20')
            }
        ]
        
        result = await market_data_service.validate_data_consistency(inconsistent_data)
        
        assert result['is_consistent'] == False
        assert len(result['inconsistency_issues']) > 0


@pytest.mark.integration  
class TestMarketDataServiceIntegration:
    """MarketDataService集成测试"""
    
    async def test_event_bus_integration(self, market_data_service, mock_event_bus):
        """测试事件总线集成"""
        # 配置事件总线
        market_data_service._event_bus = mock_event_bus
        
        symbol = '000001.SZ'
        test_data = {
            'symbol': symbol,
            'price': Decimal('10.25'),
            'change': Decimal('0.05'),
            'timestamp': datetime.now()
        }
        
        # 发布数据更新事件
        await market_data_service._publish_data_update(test_data)
        
        # 验证事件发布
        events = mock_event_bus.get_published_events()
        assert len(events) > 0
        assert events[0]['event_type'] == 'market_data_update'
        assert events[0]['data']['symbol'] == symbol
    
    
    async def test_service_registry_integration(self, market_data_service):
        """测试服务注册集成"""
        # 服务应该能够注册到服务注册中心
        with patch.object(market_data_service, '_register_service') as mock_register:
            await market_data_service.register()
            
            mock_register.assert_called_once()
            call_args = mock_register.call_args[0][0]
            assert call_args['service_name'] == 'MarketDataService'
            assert call_args['service_type'] == 'MARKET_DATA'
    
    
    async def test_cache_service_integration(self, market_data_service, mock_redis_cache):
        """测试缓存服务集成"""
        symbol = '000001.SZ'
        test_data = {
            'symbol': symbol,
            'price': Decimal('10.20'),
            'timestamp': datetime.now()
        }
        
        # 测试缓存写入
        await market_data_service._cache_market_data(symbol, test_data)
        
        # 验证缓存生效
        cached_result = await mock_redis_cache.get(f"realtime:{symbol}")
        assert cached_result is not None
        
        # 测试缓存读取
        retrieved_data = await market_data_service._get_cached_data(symbol)
        assert retrieved_data is not None


@pytest.mark.performance
class TestMarketDataServicePerformance:
    """MarketDataService性能测试"""
    
    async def test_high_frequency_requests(self, market_data_service, performance_benchmark):
        """测试高频请求处理能力"""
        symbol = '000001.SZ'
        request_count = 1000
        
        with patch.object(market_data_service, '_fetch_from_source') as mock_fetch:
            mock_fetch.return_value = {
                'symbol': symbol,
                'price': Decimal('10.20'),
                'timestamp': datetime.now()
            }
            
            start_time = time.perf_counter()
            
            # 高频请求
            tasks = [
                market_data_service.get_real_time_data(symbol) 
                for _ in range(request_count)
            ]
            
            results = await asyncio.gather(*tasks)
            
            end_time = time.perf_counter()
            total_duration = end_time - start_time
            
            # 记录性能基准
            performance_benchmark.record_benchmark("high_frequency_requests", total_duration, request_count)
            
            # 验证性能目标
            qps = request_count / total_duration
            assert qps >= 1000, f"QPS性能不达标: {qps:.0f} < 1000"
            
            # 验证所有请求成功
            assert len(results) == request_count
            assert all(result is not None for result in results)
    
    
    async def test_memory_usage_under_load(self, market_data_service):
        """测试负载下内存使用"""
        import tracemalloc
        
        # 开始内存跟踪
        tracemalloc.start()
        
        symbols = [f'{str(i).zfill(6)}.SZ' for i in range(1, 501)]  # 500个股票
        
        with patch.object(market_data_service, '_fetch_from_source') as mock_fetch:
            mock_fetch.return_value = {
                'price': Decimal('10.20'),
                'timestamp': datetime.now()
            }
            
            # 批量处理
            results = await market_data_service.batch_get_real_time_data(symbols)
            
            # 检查内存使用
            current, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            
            # 内存使用应该合理 (< 100MB for 500 symbols)
            memory_mb = peak / 1024 / 1024
            assert memory_mb < 100, f"内存使用过高: {memory_mb:.2f}MB"
            
            assert len(results) == len(symbols)