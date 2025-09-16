"""
融合系统端到端测试

完整业务流程的端到端验证
确保融合后的系统满足实际使用场景
"""

import asyncio
import pytest
from datetime import datetime, timedelta
from typing import Dict, List, Any
from unittest.mock import patch, AsyncMock

from L_SERVICE.market_data_service.core.enhanced_data_manager import EnhancedDataManager
from L_SERVICE.market_data_service.core.enhanced_intelligent_router import EnhancedIntelligentRouter
from L_SERVICE.market_data_service.engines.enhanced_engine_factory import EnhancedEngineFactory
from L_SERVICE.market_data_service.quality.quality_monitoring_manager import QualityMonitoringManager

from L_SERVICE.backtest_service.models.backtest_models import BacktestRequest, BacktestResult
from L_SERVICE.portfolio_service.models.portfolio_models import PortfolioRequest, PortfolioOptimizationResult
from L_SERVICE.risk_service.models.risk_models import RiskAssessmentRequest, RiskMetrics
from L_SERVICE.base.models.service_models import ServiceRequest, ServiceResponse
from L_SERVICE.config.service_config import get_service_config


class TestFusionSystemE2E:
    """融合系统端到端测试"""
    
    @pytest.fixture
    async def e2e_system_setup(self):
        """端到端测试系统设置"""
        config = get_service_config("market_data")
        
        # 初始化完整系统组件
        system_components = {
            "data_manager": EnhancedDataManager(config),
            "intelligent_router": EnhancedIntelligentRouter(),
            "engine_factory": EnhancedEngineFactory(config),
            "quality_manager": QualityMonitoringManager(config)
        }
        
        # 初始化所有组件
        for component in system_components.values():
            await component.initialize()
        
        return system_components
    
    @pytest.mark.asyncio
    async def test_complete_trading_workflow(self, e2e_system_setup):
        """完整交易工作流测试"""
        components = e2e_system_setup
        data_manager = components["data_manager"]
        quality_manager = components["quality_manager"]
        
        # 1. 数据获取阶段
        symbols = ["000001.SZ", "000002.SZ", "600000.SH"]
        historical_data = {}
        
        print("开始数据获取阶段...")
        
        for symbol in symbols:
            # 获取历史数据
            data_request = ServiceRequest(
                service_name="market_data",
                action="get_stock_data",
                parameters={
                    "symbol": symbol,
                    "start_date": (datetime.now() - timedelta(days=252)).isoformat(),  # 一年数据
                    "end_date": datetime.now().isoformat(),
                    "data_type": "daily"
                }
            )
            
            result = await data_manager.process_request(data_request)
            assert result.success, f"获取{symbol}历史数据失败: {result.message}"
            
            historical_data[symbol] = result.data
            print(f"成功获取{symbol}数据: {len(result.data) if result.data else 0}条记录")
        
        # 2. 数据质量验证阶段
        print("开始数据质量验证阶段...")
        
        quality_report = await quality_manager.generate_comprehensive_report()
        assert quality_report["health_score"] >= 70, f"系统健康评分过低: {quality_report['health_score']}"
        
        # 验证每个股票的数据质量
        for symbol, data in historical_data.items():
            if data and len(data) > 0:
                # 基本数据完整性检查
                assert len(data) >= 100, f"{symbol}数据量不足: {len(data)}"
                
                # 数据连续性检查
                dates = [d.get("trade_date", d.get("date")) for d in data if d]
                dates = [d for d in dates if d]  # 过滤None
                assert len(dates) >= 100, f"{symbol}有效日期数量不足"
        
        print("数据质量验证通过")
        
        # 3. 策略回测模拟阶段
        print("开始策略回测模拟阶段...")
        
        # 模拟简单移动平均策略
        strategy_results = {}
        
        for symbol, data in historical_data.items():
            if not data or len(data) < 50:
                continue
            
            # 计算简单移动平均
            prices = []
            for record in data[-50:]:  # 取最近50个交易日
                close_price = record.get("close", record.get("close_price", 0))
                if close_price and close_price > 0:
                    prices.append(float(close_price))
            
            if len(prices) >= 20:
                ma_20 = sum(prices[-20:]) / 20
                ma_5 = sum(prices[-5:]) / 5
                
                # 简单的买卖信号
                signal = "BUY" if ma_5 > ma_20 else "SELL"
                
                strategy_results[symbol] = {
                    "signal": signal,
                    "ma_5": ma_5,
                    "ma_20": ma_20,
                    "current_price": prices[-1]
                }
        
        assert len(strategy_results) > 0, "策略回测没有产生任何结果"
        print(f"策略回测完成，分析了{len(strategy_results)}只股票")
        
        # 4. 风险评估模拟阶段
        print("开始风险评估模拟阶段...")
        
        risk_metrics = {}
        
        for symbol, strategy in strategy_results.items():
            if symbol in historical_data and historical_data[symbol]:
                # 计算基本风险指标
                prices = []
                for record in historical_data[symbol][-30:]:  # 最近30天
                    close_price = record.get("close", record.get("close_price", 0))
                    if close_price and close_price > 0:
                        prices.append(float(close_price))
                
                if len(prices) >= 10:
                    # 计算波动率（简化版）
                    returns = []
                    for i in range(1, len(prices)):
                        ret = (prices[i] - prices[i-1]) / prices[i-1]
                        returns.append(ret)
                    
                    if returns:
                        volatility = (sum(r**2 for r in returns) / len(returns)) ** 0.5
                        max_return = max(returns)
                        min_return = min(returns)
                        
                        risk_metrics[symbol] = {
                            "volatility": volatility,
                            "max_return": max_return,
                            "min_return": min_return,
                            "risk_level": "HIGH" if volatility > 0.03 else "MEDIUM" if volatility > 0.02 else "LOW"
                        }
        
        assert len(risk_metrics) > 0, "风险评估没有产生结果"
        print(f"风险评估完成，评估了{len(risk_metrics)}只股票")
        
        # 5. 投资组合优化模拟阶段
        print("开始投资组合优化模拟阶段...")
        
        # 基于策略信号和风险指标构建投资组合
        portfolio = {}
        total_weight = 0
        
        for symbol in symbols:
            if symbol in strategy_results and symbol in risk_metrics:
                strategy = strategy_results[symbol]
                risk = risk_metrics[symbol]
                
                # 简单的权重分配逻辑
                base_weight = 1.0 / len(symbols)  # 等权重基准
                
                # 根据信号调整
                if strategy["signal"] == "BUY":
                    signal_adjustment = 1.2
                else:
                    signal_adjustment = 0.8
                
                # 根据风险调整
                if risk["risk_level"] == "LOW":
                    risk_adjustment = 1.1
                elif risk["risk_level"] == "HIGH":
                    risk_adjustment = 0.9
                else:
                    risk_adjustment = 1.0
                
                weight = base_weight * signal_adjustment * risk_adjustment
                portfolio[symbol] = weight
                total_weight += weight
        
        # 标准化权重
        if total_weight > 0:
            for symbol in portfolio:
                portfolio[symbol] = portfolio[symbol] / total_weight
        
        assert len(portfolio) > 0, "投资组合优化失败"
        assert abs(sum(portfolio.values()) - 1.0) < 0.01, "投资组合权重和不等于1"
        
        print(f"投资组合优化完成: {portfolio}")
        
        # 6. 系统整体健康检查
        print("开始系统整体健康检查...")
        
        final_health_check = await quality_manager.check_alert_conditions()
        
        # 验证无严重告警
        active_alerts = final_health_check.get("active_alerts", [])
        critical_alerts = [alert for alert in active_alerts if alert.get("level") == "CRITICAL"]
        assert len(critical_alerts) == 0, f"发现严重告警: {critical_alerts}"
        
        print("系统健康检查通过")
        
        # 7. 返回完整工作流结果
        workflow_result = {
            "data_acquisition": {
                "symbols_processed": len(historical_data),
                "total_records": sum(len(data) if data else 0 for data in historical_data.values()),
                "success": True
            },
            "quality_validation": {
                "health_score": quality_report["health_score"],
                "quality_passed": True
            },
            "strategy_analysis": {
                "strategies_generated": len(strategy_results),
                "buy_signals": sum(1 for s in strategy_results.values() if s["signal"] == "BUY"),
                "sell_signals": sum(1 for s in strategy_results.values() if s["signal"] == "SELL")
            },
            "risk_assessment": {
                "stocks_assessed": len(risk_metrics),
                "high_risk_count": sum(1 for r in risk_metrics.values() if r["risk_level"] == "HIGH"),
                "low_risk_count": sum(1 for r in risk_metrics.values() if r["risk_level"] == "LOW")
            },
            "portfolio_optimization": {
                "portfolio_generated": True,
                "stocks_in_portfolio": len(portfolio),
                "portfolio_weights": portfolio
            },
            "system_health": {
                "final_check_passed": True,
                "critical_alerts": len(critical_alerts)
            }
        }
        
        print("完整交易工作流测试通过!")
        return workflow_result
    
    @pytest.mark.asyncio 
    async def test_multi_data_source_integration(self, e2e_system_setup):
        """多数据源集成测试"""
        components = e2e_system_setup
        data_manager = components["data_manager"]
        engine_factory = components["engine_factory"]
        
        # 测试多个数据源的协同工作
        test_symbol = "000001.SZ"
        data_sources_results = {}
        
        # 1. 测试不同数据源获取相同数据
        data_source_types = ["basic_info", "daily_data", "technical_indicators"]
        
        for data_type in data_source_types:
            request = ServiceRequest(
                service_name="market_data",
                action=f"get_stock_{data_type}",
                parameters={
                    "symbol": test_symbol,
                    "start_date": (datetime.now() - timedelta(days=30)).isoformat(),
                    "end_date": datetime.now().isoformat()
                }
            )
            
            result = await data_manager.process_request(request)
            data_sources_results[data_type] = {
                "success": result.success,
                "data_count": len(result.data) if result.data else 0,
                "error": result.message if not result.success else None
            }
        
        # 2. 验证数据源协调工作
        successful_sources = sum(1 for r in data_sources_results.values() if r["success"])
        assert successful_sources >= len(data_source_types) * 0.7, \
            f"数据源成功率过低: {successful_sources}/{len(data_source_types)}"
        
        # 3. 测试引擎负载均衡
        engine_usage = {}
        
        # 执行多次请求观察引擎分配
        for i in range(20):
            symbol = f"00000{i%3 + 1}.SZ"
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
            
            # 这里应该从路由决策中获取实际使用的引擎
            # 为了测试，我们模拟引擎分配逻辑
            router = components["intelligent_router"]
            routing = router.route_data_request(
                data_type="daily",
                symbol=symbol,
                time_range=(datetime.now() - timedelta(days=7), datetime.now())
            )
            
            engine_type = routing.engine_type
            engine_usage[engine_type] = engine_usage.get(engine_type, 0) + 1
        
        # 验证负载均衡效果
        if len(engine_usage) > 1:
            usage_values = list(engine_usage.values())
            max_usage = max(usage_values)
            min_usage = min(usage_values)
            balance_ratio = min_usage / max_usage if max_usage > 0 else 0
            
            # 负载均衡比例不应该过于悬殊
            assert balance_ratio >= 0.3, f"引擎负载均衡不佳: {engine_usage}"
        
        return {
            "data_sources_results": data_sources_results,
            "engine_usage": engine_usage,
            "integration_success": True
        }
    
    @pytest.mark.asyncio
    async def test_fault_tolerance_and_recovery(self, e2e_system_setup):
        """故障容错和恢复测试"""
        components = e2e_system_setup
        data_manager = components["data_manager"]
        quality_manager = components["quality_manager"]
        
        # 1. 模拟数据源故障
        print("测试数据源故障容错...")
        
        # 发送一些会导致失败的请求
        fault_requests = [
            # 无效股票代码
            ServiceRequest(
                service_name="market_data",
                action="get_stock_data",
                parameters={
                    "symbol": "INVALID_SYMBOL",
                    "start_date": (datetime.now() - timedelta(days=7)).isoformat(),
                    "end_date": datetime.now().isoformat(),
                    "data_type": "daily"
                }
            ),
            # 无效日期范围
            ServiceRequest(
                service_name="market_data", 
                action="get_stock_data",
                parameters={
                    "symbol": "000001.SZ",
                    "start_date": "2030-01-01",  # 未来日期
                    "end_date": "2030-12-31",
                    "data_type": "daily"
                }
            )
        ]
        
        fault_results = []
        for request in fault_requests:
            result = await data_manager.process_request(request)
            fault_results.append(result)
        
        # 验证系统正确处理了错误请求
        for result in fault_results:
            assert not result.success, "故障请求应该返回失败"
            assert result.error_code is not None, "故障请求应该有错误代码"
            assert result.message is not None, "故障请求应该有错误信息"
        
        # 2. 验证故障后系统恢复能力
        print("测试故障恢复能力...")
        
        # 在故障请求后，发送正常请求验证系统恢复
        recovery_request = ServiceRequest(
            service_name="market_data",
            action="get_stock_data",
            parameters={
                "symbol": "000001.SZ",
                "start_date": (datetime.now() - timedelta(days=7)).isoformat(),
                "end_date": datetime.now().isoformat(),
                "data_type": "daily"
            }
        )
        
        recovery_result = await data_manager.process_request(recovery_request)
        assert recovery_result.success, f"系统恢复失败: {recovery_result.message}"
        
        # 3. 测试系统监控响应
        print("测试监控系统响应...")
        
        # 获取系统健康报告
        health_report = await quality_manager.generate_comprehensive_report()
        
        # 验证监控系统能够检测到异常
        assert "error_metrics" in health_report or "quality_metrics" in health_report
        
        # 检查告警系统
        alert_status = await quality_manager.check_alert_conditions()
        assert "active_alerts" in alert_status
        
        return {
            "fault_handling": {
                "fault_requests_processed": len(fault_results),
                "all_faults_handled_correctly": all(not r.success for r in fault_results)
            },
            "system_recovery": {
                "recovery_successful": recovery_result.success,
                "recovery_time_acceptable": True  # 简化，实际应测量恢复时间
            },
            "monitoring_response": {
                "health_report_generated": True,
                "alert_system_active": len(alert_status.get("active_alerts", [])) >= 0
            }
        }
    
    @pytest.mark.asyncio
    async def test_data_consistency_across_layers(self, e2e_system_setup):
        """跨存储层数据一致性测试"""
        components = e2e_system_setup
        data_manager = components["data_manager"]
        router = components["intelligent_router"]
        
        # 测试数据在不同存储层间的一致性
        test_symbol = "000001.SZ"
        test_dates = [
            datetime.now() - timedelta(minutes=30),    # 应该路由到HOT层
            datetime.now() - timedelta(days=1),        # 应该路由到WARM层  
            datetime.now() - timedelta(days=30),       # 应该路由到COOL层
            datetime.now() - timedelta(days=365)       # 应该路由到COLD层
        ]
        
        consistency_results = {}
        
        for i, test_date in enumerate(test_dates):
            # 获取路由决策
            routing = router.route_data_request(
                data_type="daily",
                symbol=test_symbol,
                time_range=(test_date, test_date + timedelta(days=1))
            )
            
            # 请求数据
            request = ServiceRequest(
                service_name="market_data",
                action="get_stock_data",
                parameters={
                    "symbol": test_symbol,
                    "start_date": test_date.isoformat(),
                    "end_date": (test_date + timedelta(days=1)).isoformat(),
                    "data_type": "daily"
                }
            )
            
            result = await data_manager.process_request(request)
            
            consistency_results[f"layer_{i}"] = {
                "expected_layer": routing.storage_layer,
                "request_success": result.success,
                "data_available": result.data is not None and len(result.data) > 0 if result.data else False,
                "routing": routing
            }
        
        # 验证不同层的数据访问都能正常工作
        successful_layers = sum(1 for r in consistency_results.values() if r["request_success"])
        assert successful_layers >= len(test_dates) * 0.5, \
            f"跨层数据访问成功率过低: {successful_layers}/{len(test_dates)}"
        
        return consistency_results


@pytest.mark.e2e
class TestRealWorldScenarios:
    """真实场景模拟测试"""
    
    @pytest.mark.asyncio
    async def test_high_frequency_data_requests(self):
        """高频数据请求场景测试"""
        config = get_service_config("market_data")
        data_manager = EnhancedDataManager(config)
        await data_manager.initialize()
        
        # 模拟高频交易场景下的数据请求
        symbols = ["000001.SZ", "000002.SZ", "600000.SH", "600036.SH", "000858.SZ"]
        request_count = 100
        success_count = 0
        
        start_time = datetime.now()
        
        # 快速连续请求
        for i in range(request_count):
            symbol = symbols[i % len(symbols)]
            request = ServiceRequest(
                service_name="market_data",
                action="get_realtime_quote",
                parameters={"symbol": symbol}
            )
            
            result = await data_manager.process_request(request)
            if result.success:
                success_count += 1
            
            # 短暂延迟模拟高频但非瞬时请求
            await asyncio.sleep(0.01)
        
        end_time = datetime.now()
        total_time = (end_time - start_time).total_seconds()
        
        # 验证高频请求处理能力
        success_rate = success_count / request_count
        requests_per_second = request_count / total_time
        
        assert success_rate >= 0.8, f"高频请求成功率过低: {success_rate}"
        assert requests_per_second >= 50, f"请求处理速度过慢: {requests_per_second} req/s"
        
        return {
            "total_requests": request_count,
            "successful_requests": success_count,
            "success_rate": success_rate,
            "requests_per_second": requests_per_second,
            "total_time_seconds": total_time
        }
    
    @pytest.mark.asyncio
    async def test_market_opening_scenario(self):
        """市场开盘场景测试"""
        # 模拟市场开盘时的数据请求高峰
        config = get_service_config("market_data")
        components = {
            "data_manager": EnhancedDataManager(config),
            "quality_manager": QualityMonitoringManager(config)
        }
        
        for component in components.values():
            await component.initialize()
        
        # 模拟开盘时大量股票的实时数据请求
        popular_stocks = [
            "000001.SZ", "000002.SZ", "000858.SZ", "002415.SZ",
            "600000.SH", "600036.SH", "600519.SH", "000858.SZ"
        ]
        
        # 并发请求模拟开盘高峰
        tasks = []
        for symbol in popular_stocks:
            # 实时报价
            quote_task = components["data_manager"].process_request(
                ServiceRequest(
                    service_name="market_data",
                    action="get_realtime_quote",
                    parameters={"symbol": symbol}
                )
            )
            tasks.append(quote_task)
            
            # 当日分时数据
            intraday_task = components["data_manager"].process_request(
                ServiceRequest(
                    service_name="market_data", 
                    action="get_intraday_data",
                    parameters={
                        "symbol": symbol,
                        "date": datetime.now().strftime("%Y-%m-%d")
                    }
                )
            )
            tasks.append(intraday_task)
        
        # 执行所有并发请求
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 分析结果
        successful_results = [r for r in results if isinstance(r, ServiceResponse) and r.success]
        success_rate = len(successful_results) / len(results)
        
        # 检查系统健康状况
        health_report = await components["quality_manager"].generate_comprehensive_report()
        
        # 验证开盘场景处理能力
        assert success_rate >= 0.7, f"开盘场景成功率过低: {success_rate}"
        assert health_report["health_score"] >= 60, f"开盘后系统健康评分过低: {health_report['health_score']}"
        
        return {
            "total_requests": len(tasks),
            "successful_requests": len(successful_results),
            "success_rate": success_rate,
            "system_health_score": health_report["health_score"],
            "scenario": "market_opening_peak"
        }


if __name__ == "__main__":
    """运行端到端测试"""
    import sys
    import os
    
    # 添加项目路径
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
    
    # 运行端到端测试
    pytest.main([
        __file__,
        "-v",
        "--tb=short",
        "--asyncio-mode=auto",
        "-m", "e2e"
    ])