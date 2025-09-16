"""
融合系统集成测试

集成测试原项目数据模块与新项目五层架构的融合效果
验证系统整体功能和性能
"""

import asyncio
import pytest
from datetime import datetime, timedelta
from typing import Dict, List, Any
from unittest.mock import patch, AsyncMock

from L_SERVICE.market_data_service.core.enhanced_intelligent_router import EnhancedIntelligentRouter
from L_SERVICE.market_data_service.core.enhanced_data_manager import EnhancedDataManager
from L_SERVICE.market_data_service.engines.enhanced_engine_factory import EnhancedEngineFactory
from L_SERVICE.market_data_service.quality.enhanced_quality_controller import EnhancedQualityController
from L_SERVICE.market_data_service.monitoring.enhanced_performance_monitor import EnhancedPerformanceMonitor
from L_SERVICE.market_data_service.quality.quality_monitoring_manager import QualityMonitoringManager

from L_SERVICE.backtest_service.models.backtest_models import BacktestRequest, BacktestResult
from L_SERVICE.base.models.service_models import ServiceResponse, ServiceRequest
from L_SERVICE.config.service_config import get_service_config


class TestFusionSystemIntegration:
    """融合系统完整集成测试"""
    
    @pytest.fixture
    async def fusion_system_components(self):
        """初始化融合系统所有组件"""
        config = get_service_config("market_data")
        
        # 初始化核心组件
        intelligent_router = EnhancedIntelligentRouter()
        data_manager = EnhancedDataManager(config)
        engine_factory = EnhancedEngineFactory(config)
        quality_controller = EnhancedQualityController(config)
        performance_monitor = EnhancedPerformanceMonitor(config)
        quality_monitoring_manager = QualityMonitoringManager(config)
        
        await intelligent_router.initialize()
        await data_manager.initialize()
        await engine_factory.initialize()
        await quality_controller.initialize()
        await performance_monitor.initialize()
        await quality_monitoring_manager.initialize()
        
        return {
            "router": intelligent_router,
            "manager": data_manager,
            "factory": engine_factory,
            "quality": quality_controller,
            "monitor": performance_monitor,
            "quality_manager": quality_monitoring_manager
        }
    
    @pytest.mark.asyncio
    async def test_complete_data_flow_integration(self, fusion_system_components):
        """测试完整数据流集成"""
        components = fusion_system_components
        
        # 1. 数据获取流程测试
        symbol = "000001.SZ"
        start_date = datetime.now() - timedelta(days=30)
        end_date = datetime.now()
        
        # 通过数据管理器获取数据
        data_request = ServiceRequest(
            service_name="market_data",
            action="get_stock_data",
            parameters={
                "symbol": symbol,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "data_type": "daily"
            }
        )
        
        result = await components["manager"].process_request(data_request)
        assert result.success, f"数据获取失败: {result.message}"
        
        # 2. 智能路由决策验证
        routing_result = components["router"].route_data_request(
            data_type="daily",
            symbol=symbol,
            time_range=(start_date, end_date)
        )
        
        assert routing_result.storage_layer in ["HOT", "WARM", "COOL", "COLD"]
        assert routing_result.engine_type in ["tushare", "akshare", "qmt"]
        
        # 3. 质量控制验证
        quality_report = await components["quality"].validate_data(
            data=result.data,
            data_type="daily_stock"
        )
        
        assert quality_report.overall_score >= 0.8, f"数据质量不达标: {quality_report.overall_score}"
        
        # 4. 性能监控验证
        performance_metrics = await components["monitor"].get_current_metrics()
        assert performance_metrics.api_response_time < 1000  # 小于1秒
        assert performance_metrics.data_quality_score >= 0.85
        
        return {
            "data_result": result,
            "routing": routing_result,
            "quality": quality_report,
            "performance": performance_metrics
        }
    
    @pytest.mark.asyncio
    async def test_multi_engine_coordination(self, fusion_system_components):
        """测试多引擎协调工作"""
        factory = fusion_system_components["factory"]
        
        # 创建多个引擎实例
        engines = {}
        for engine_type in ["tushare", "akshare", "qmt"]:
            engine = await factory.create_engine(engine_type)
            assert engine is not None, f"{engine_type}引擎创建失败"
            engines[engine_type] = engine
        
        # 并发测试数据获取
        symbols = ["000001.SZ", "000002.SZ", "600000.SH"]
        tasks = []
        
        for i, symbol in enumerate(symbols):
            engine_type = list(engines.keys())[i % len(engines)]
            engine = engines[engine_type]
            
            task = engine.get_stock_daily_data(
                symbol=symbol,
                start_date=datetime.now() - timedelta(days=7),
                end_date=datetime.now()
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 验证结果
        success_count = 0
        for result in results:
            if not isinstance(result, Exception) and result is not None:
                success_count += 1
        
        assert success_count >= len(symbols) * 0.7, "引擎协调成功率过低"
        
        return results
    
    @pytest.mark.asyncio
    async def test_four_layer_storage_integration(self, fusion_system_components):
        """测试四层存储架构集成"""
        router = fusion_system_components["router"]
        manager = fusion_system_components["manager"]
        
        # 测试不同数据类型的存储路由
        test_cases = [
            {
                "data_type": "realtime_quote",
                "expected_layer": "HOT",
                "symbol": "000001.SZ",
                "timestamp": datetime.now()
            },
            {
                "data_type": "minute_data", 
                "expected_layer": "WARM",
                "symbol": "000001.SZ",
                "timestamp": datetime.now() - timedelta(days=1)
            },
            {
                "data_type": "daily_data",
                "expected_layer": "COOL", 
                "symbol": "000001.SZ",
                "timestamp": datetime.now() - timedelta(days=30)
            },
            {
                "data_type": "fundamental_data",
                "expected_layer": "COLD",
                "symbol": "000001.SZ", 
                "timestamp": datetime.now() - timedelta(days=365)
            }
        ]
        
        routing_results = []
        for case in test_cases:
            routing = router.route_data_request(
                data_type=case["data_type"],
                symbol=case["symbol"],
                time_range=(case["timestamp"], case["timestamp"])
            )
            
            # 验证路由决策
            assert routing.storage_layer == case["expected_layer"], \
                f"{case['data_type']}路由到{routing.storage_layer}而非{case['expected_layer']}"
            
            routing_results.append(routing)
        
        # 测试跨层数据查询
        cross_layer_request = ServiceRequest(
            service_name="market_data",
            action="get_historical_data",
            parameters={
                "symbol": "000001.SZ",
                "start_date": (datetime.now() - timedelta(days=90)).isoformat(),
                "end_date": datetime.now().isoformat(),
                "data_type": "daily"
            }
        )
        
        result = await manager.process_request(cross_layer_request)
        assert result.success, f"跨层数据查询失败: {result.message}"
        
        return {
            "routing_results": routing_results,
            "cross_layer_data": result
        }
    
    @pytest.mark.asyncio
    async def test_quality_monitoring_integration(self, fusion_system_components):
        """测试质量监控集成"""
        quality_manager = fusion_system_components["quality_manager"]
        
        # 启动综合监控
        monitoring_report = await quality_manager.generate_comprehensive_report()
        
        # 验证监控报告完整性
        assert "quality_metrics" in monitoring_report
        assert "performance_metrics" in monitoring_report
        assert "health_score" in monitoring_report
        assert "recommendations" in monitoring_report
        
        # 验证健康评分
        assert 0 <= monitoring_report["health_score"] <= 100
        
        # 测试实时告警功能
        alert_status = await quality_manager.check_alert_conditions()
        assert isinstance(alert_status, dict)
        assert "active_alerts" in alert_status
        
        return {
            "report": monitoring_report,
            "alerts": alert_status
        }
    
    @pytest.mark.asyncio
    async def test_error_handling_integration(self, fusion_system_components):
        """测试集成错误处理"""
        manager = fusion_system_components["manager"]
        quality_controller = fusion_system_components["quality"]
        
        # 测试无效数据请求
        invalid_request = ServiceRequest(
            service_name="market_data",
            action="get_stock_data",
            parameters={
                "symbol": "INVALID_SYMBOL",
                "start_date": "invalid_date",
                "end_date": "invalid_date"
            }
        )
        
        result = await manager.process_request(invalid_request)
        assert not result.success, "无效请求应该返回失败"
        assert result.error_code is not None
        
        # 测试数据质量异常处理
        invalid_data = {
            "symbol": "000001.SZ",
            "data": [
                {"date": "2023-01-01", "close": -100},  # 负价格
                {"date": "invalid_date", "close": 10}   # 无效日期
            ]
        }
        
        quality_result = await quality_controller.validate_data(
            data=invalid_data,
            data_type="daily_stock"
        )
        
        assert quality_result.overall_score < 0.5, "无效数据质量评分应该很低"
        assert len(quality_result.errors) > 0, "应该检测到数据错误"
        
        return {
            "invalid_request_result": result,
            "quality_validation": quality_result
        }
    
    @pytest.mark.asyncio  
    async def test_performance_benchmark(self, fusion_system_components):
        """性能基准测试"""
        manager = fusion_system_components["manager"]
        monitor = fusion_system_components["monitor"]
        
        # 记录基准测试开始
        await monitor.start_benchmark_session("fusion_system_test")
        
        # 并发数据请求测试
        concurrent_requests = 10
        request_tasks = []
        
        for i in range(concurrent_requests):
            symbol = f"00000{i%3 + 1}.SZ"  # 轮换使用不同股票
            request = ServiceRequest(
                service_name="market_data", 
                action="get_stock_data",
                parameters={
                    "symbol": symbol,
                    "start_date": (datetime.now() - timedelta(days=7)).isoformat(),
                    "end_date": datetime.now().isoformat(),
                    "data_type": "daily"
                }
            )
            
            task = manager.process_request(request)
            request_tasks.append(task)
        
        # 执行并发请求
        start_time = datetime.now()
        results = await asyncio.gather(*request_tasks, return_exceptions=True)
        end_time = datetime.now()
        
        # 计算性能指标
        total_duration = (end_time - start_time).total_seconds()
        success_count = sum(1 for r in results if isinstance(r, ServiceResponse) and r.success)
        
        # 结束基准测试
        benchmark_result = await monitor.end_benchmark_session("fusion_system_test")
        
        # 性能要求验证
        assert total_duration < 10.0, f"并发请求耗时过长: {total_duration}秒"
        assert success_count >= concurrent_requests * 0.8, f"成功率过低: {success_count}/{concurrent_requests}"
        assert benchmark_result.average_response_time < 1000, "平均响应时间超过1秒"
        
        return {
            "total_duration": total_duration,
            "success_rate": success_count / concurrent_requests,
            "benchmark": benchmark_result
        }


@pytest.mark.integration
class TestOriginalProjectCompatibility:
    """原项目兼容性测试"""
    
    @pytest.mark.asyncio
    async def test_data_interface_compatibility(self):
        """测试数据接口兼容性"""
        # 模拟原项目数据接口调用
        from L_SERVICE.market_data_service.core.enhanced_data_manager import EnhancedDataManager
        
        config = get_service_config("market_data")
        manager = EnhancedDataManager(config)
        await manager.initialize()
        
        # 测试原项目风格的接口调用
        original_style_request = {
            "method": "get_stock_basic",
            "params": {"symbol": "000001.SZ"}
        }
        
        # 通过适配层处理原项目格式请求
        adapted_request = ServiceRequest(
            service_name="market_data",
            action="get_stock_basic_info", 
            parameters=original_style_request["params"]
        )
        
        result = await manager.process_request(adapted_request)
        assert result.success, "原项目接口兼容性测试失败"
        
        return result
    
    @pytest.mark.asyncio
    async def test_database_table_compatibility(self):
        """测试数据库表结构兼容性"""
        # 这里应该测试新旧项目共享数据库表的兼容性
        # 由于实际的数据库操作需要真实连接，这里使用模拟测试
        
        from L_SERVICE.market_data_service.core.enhanced_intelligent_router import EnhancedIntelligentRouter
        
        router = EnhancedIntelligentRouter()
        await router.initialize()
        
        # 测试路由到共享数据库表
        routing = router.route_data_request(
            data_type="stock_basic",
            symbol="000001.SZ",
            time_range=(datetime.now(), datetime.now())
        )
        
        # 验证路由到正确的数据库层
        assert routing.storage_layer in ["COOL", "WARM"]  # MySQL或ClickHouse
        assert routing.table_name is not None
        
        return routing


if __name__ == "__main__":
    """运行集成测试"""
    import sys
    import os
    
    # 添加项目路径
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
    
    # 运行测试
    pytest.main([
        __file__,
        "-v",
        "--tb=short",
        "--asyncio-mode=auto"
    ])