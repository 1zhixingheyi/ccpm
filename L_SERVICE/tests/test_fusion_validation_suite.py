"""
融合系统验证测试套件

统一的测试套件，用于验证原项目与新项目融合后的完整功能
包含数据接口完整性、性能基准、系统集成等全面验证
"""

import asyncio
import unittest
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Tuple
from dataclasses import dataclass

from L_SERVICE.tests.market_data_service.core.enhanced_data_manager import EnhancedDataManager
from L_SERVICE.tests.market_data_service.core.enhanced_intelligent_router import EnhancedIntelligentRouter
from L_SERVICE.tests.market_data_service.engines.enhanced_engine_factory import EnhancedEngineFactory
from L_SERVICE.tests.market_data_service.quality.quality_monitoring_manager import QualityMonitoringManager

from L_SERVICE.base.models.service_models import ServiceRequest, ServiceResponse
from L_SERVICE.config.service_config import get_service_config


@dataclass
class ValidationResult:
    """验证结果数据类"""
    test_name: str
    success: bool
    score: float  # 0-100评分
    details: Dict[str, Any]
    error_message: str = ""
    execution_time: float = 0.0


class FusionValidationSuite:
    """融合系统验证套件"""
    
    def __init__(self):
        self.config = get_service_config("market_data")
        self.components: Dict[str, Any] = {}
        self.validation_results: List[ValidationResult] = []
        
    async def initialize(self):
        """初始化验证环境"""
        print("🚀 初始化融合系统验证环境...")
        
        # 初始化核心组件
        self.components = {
            "data_manager": EnhancedDataManager(self.config),
            "intelligent_router": EnhancedIntelligentRouter(),
            "engine_factory": EnhancedEngineFactory(self.config),
            "quality_manager": QualityMonitoringManager(self.config)
        }
        
        # 异步初始化所有组件
        init_tasks = []
        for name, component in self.components.items():
            print(f"  初始化 {name}...")
            init_tasks.append(component.initialize())
        
        await asyncio.gather(*init_tasks)
        print("✅ 所有组件初始化完成")
        
    async def run_complete_validation(self) -> Dict[str, Any]:
        """运行完整验证套件"""
        print("\n" + "="*60)
        print("🔍 开始融合系统完整验证")
        print("="*60)
        
        validation_start_time = time.time()
        
        # 1. 数据接口完整性验证
        await self._validate_data_interfaces()
        
        # 2. 存储架构验证
        await self._validate_storage_architecture()
        
        # 3. 引擎集成验证
        await self._validate_engine_integration()
        
        # 4. 质量控制验证
        await self._validate_quality_control()
        
        # 5. 性能基准验证
        await self._validate_performance_benchmarks()
        
        # 6. 业务流程验证
        await self._validate_business_workflows()
        
        # 7. 错误处理验证
        await self._validate_error_handling()
        
        # 8. 系统稳定性验证
        await self._validate_system_stability()
        
        validation_end_time = time.time()
        total_validation_time = validation_end_time - validation_start_time
        
        # 生成综合报告
        report = self._generate_validation_report(total_validation_time)
        
        print("\n" + "="*60)
        print("📊 融合系统验证完成")
        print("="*60)
        
        return report
    
    async def _validate_data_interfaces(self):
        """验证数据接口完整性"""
        print("\n📋 1. 数据接口完整性验证")
        
        start_time = time.time()
        data_manager = self.components["data_manager"]
        
        # 测试核心数据接口
        interface_tests = [
            {
                "name": "股票基础信息",
                "action": "get_stock_basic_info",
                "params": {"symbol": "000001.SZ"}
            },
            {
                "name": "股票日线数据", 
                "action": "get_stock_data",
                "params": {
                    "symbol": "000001.SZ",
                    "start_date": (datetime.now() - timedelta(days=30)).isoformat(),
                    "end_date": datetime.now().isoformat(),
                    "data_type": "daily"
                }
            },
            {
                "name": "股票实时行情",
                "action": "get_realtime_quote", 
                "params": {"symbol": "000001.SZ"}
            },
            {
                "name": "技术指标数据",
                "action": "get_technical_indicators",
                "params": {
                    "symbol": "000001.SZ",
                    "indicators": ["MA", "MACD", "RSI"]
                }
            }
        ]
        
        interface_results = {}
        successful_interfaces = 0
        
        for test in interface_tests:
            try:
                request = ServiceRequest(
                    service_name="market_data",
                    action=test["action"], 
                    parameters=test["params"]
                )
                
                result = await data_manager.process_request(request)
                
                interface_results[test["name"]] = {
                    "success": result.success,
                    "has_data": result.data is not None and len(str(result.data)) > 0,
                    "error": result.message if not result.success else None
                }
                
                if result.success:
                    successful_interfaces += 1
                    print(f"  ✅ {test['name']}: 通过")
                else:
                    print(f"  ❌ {test['name']}: 失败 - {result.message}")
                    
            except Exception as e:
                interface_results[test["name"]] = {
                    "success": False,
                    "has_data": False,
                    "error": str(e)
                }
                print(f"  ❌ {test['name']}: 异常 - {str(e)}")
        
        # 计算接口完整性得分
        interface_score = (successful_interfaces / len(interface_tests)) * 100
        
        execution_time = time.time() - start_time
        
        self.validation_results.append(ValidationResult(
            test_name="data_interfaces",
            success=interface_score >= 80,
            score=interface_score,
            details=interface_results,
            execution_time=execution_time
        ))
        
        print(f"  📊 接口完整性得分: {interface_score:.1f}/100")
    
    async def _validate_storage_architecture(self):
        """验证四层存储架构"""
        print("\n🗄️ 2. 存储架构验证")
        
        start_time = time.time()
        router = self.components["intelligent_router"]
        
        # 测试不同数据类型的存储路由
        routing_tests = [
            {
                "data_type": "realtime_quote",
                "expected_layer": "HOT",
                "description": "实时行情 → 热存储(Redis)"
            },
            {
                "data_type": "minute_data",
                "expected_layer": "WARM", 
                "description": "分钟数据 → 温存储(ClickHouse)"
            },
            {
                "data_type": "daily_data",
                "expected_layer": "COOL",
                "description": "日线数据 → 冷存储(MySQL)"
            },
            {
                "data_type": "fundamental_data",
                "expected_layer": "COLD",
                "description": "基本面数据 → 冰存储(MinIO)"
            }
        ]
        
        routing_results = {}
        correct_routings = 0
        
        for test in routing_tests:
            try:
                routing = router.route_data_request(
                    data_type=test["data_type"],
                    symbol="000001.SZ",
                    time_range=(datetime.now(), datetime.now())
                )
                
                is_correct = routing.storage_layer == test["expected_layer"]
                routing_results[test["data_type"]] = {
                    "expected": test["expected_layer"],
                    "actual": routing.storage_layer,
                    "correct": is_correct,
                    "engine": routing.engine_type
                }
                
                if is_correct:
                    correct_routings += 1
                    print(f"  ✅ {test['description']}: 正确")
                else:
                    print(f"  ❌ {test['description']}: 路由到{routing.storage_layer}")
                    
            except Exception as e:
                routing_results[test["data_type"]] = {
                    "expected": test["expected_layer"],
                    "actual": "ERROR",
                    "correct": False,
                    "error": str(e)
                }
                print(f"  ❌ {test['description']}: 异常 - {str(e)}")
        
        # 计算存储架构得分
        storage_score = (correct_routings / len(routing_tests)) * 100
        
        execution_time = time.time() - start_time
        
        self.validation_results.append(ValidationResult(
            test_name="storage_architecture",
            success=storage_score >= 90,
            score=storage_score,
            details=routing_results,
            execution_time=execution_time
        ))
        
        print(f"  📊 存储架构得分: {storage_score:.1f}/100")
    
    async def _validate_engine_integration(self):
        """验证引擎集成"""
        print("\n⚙️ 3. 引擎集成验证")
        
        start_time = time.time()
        engine_factory = self.components["engine_factory"]
        
        # 测试不同引擎的创建和基本功能
        engine_types = ["tushare", "akshare", "qmt"]
        engine_results = {}
        working_engines = 0
        
        for engine_type in engine_types:
            try:
                # 创建引擎
                engine = await engine_factory.create_engine(engine_type)
                
                if engine is not None:
                    # 测试引擎基本功能
                    test_result = await engine.get_stock_daily_data(
                        symbol="000001.SZ",
                        start_date=datetime.now() - timedelta(days=7),
                        end_date=datetime.now()
                    )
                    
                    has_data = test_result is not None and len(test_result) > 0 if test_result else False
                    
                    engine_results[engine_type] = {
                        "created": True,
                        "functional": has_data,
                        "data_count": len(test_result) if test_result else 0
                    }
                    
                    if has_data:
                        working_engines += 1
                        print(f"  ✅ {engine_type}引擎: 正常工作")
                    else:
                        print(f"  ⚠️ {engine_type}引擎: 创建成功但无数据")
                else:
                    engine_results[engine_type] = {
                        "created": False,
                        "functional": False,
                        "error": "引擎创建失败"
                    }
                    print(f"  ❌ {engine_type}引擎: 创建失败")
                    
            except Exception as e:
                engine_results[engine_type] = {
                    "created": False,
                    "functional": False,
                    "error": str(e)
                }
                print(f"  ❌ {engine_type}引擎: 异常 - {str(e)}")
        
        # 计算引擎集成得分
        engine_score = (working_engines / len(engine_types)) * 100
        
        execution_time = time.time() - start_time
        
        self.validation_results.append(ValidationResult(
            test_name="engine_integration",
            success=working_engines >= 1,  # 至少一个引擎工作即可
            score=engine_score,
            details=engine_results,
            execution_time=execution_time
        ))
        
        print(f"  📊 引擎集成得分: {engine_score:.1f}/100")
    
    async def _validate_quality_control(self):
        """验证质量控制系统"""
        print("\n🔍 4. 质量控制验证")
        
        start_time = time.time()
        quality_manager = self.components["quality_manager"]
        
        try:
            # 生成质量报告
            quality_report = await quality_manager.generate_comprehensive_report()
            
            # 检查报告完整性
            required_sections = ["quality_metrics", "performance_metrics", "health_score", "recommendations"]
            report_completeness = sum(1 for section in required_sections if section in quality_report)
            
            # 获取健康评分
            health_score = quality_report.get("health_score", 0)
            
            # 检查告警系统
            alert_status = await quality_manager.check_alert_conditions()
            alerts_working = "active_alerts" in alert_status
            
            quality_details = {
                "report_generated": True,
                "report_completeness": report_completeness / len(required_sections),
                "health_score": health_score,
                "alerts_system_working": alerts_working,
                "quality_report": quality_report
            }
            
            # 计算质量控制得分
            quality_score = (
                (report_completeness / len(required_sections)) * 40 +  # 报告完整性40%
                min(health_score, 100) * 0.4 +                        # 健康评分40%
                (20 if alerts_working else 0)                         # 告警系统20%
            )
            
            print(f"  ✅ 质量报告生成: 成功")
            print(f"  ✅ 报告完整性: {report_completeness}/{len(required_sections)}")
            print(f"  ✅ 系统健康评分: {health_score:.1f}")
            print(f"  ✅ 告警系统: {'正常' if alerts_working else '异常'}")
            
        except Exception as e:
            quality_details = {
                "report_generated": False,
                "error": str(e)
            }
            quality_score = 0
            print(f"  ❌ 质量控制验证失败: {str(e)}")
        
        execution_time = time.time() - start_time
        
        self.validation_results.append(ValidationResult(
            test_name="quality_control",
            success=quality_score >= 70,
            score=quality_score,
            details=quality_details,
            execution_time=execution_time
        ))
        
        print(f"  📊 质量控制得分: {quality_score:.1f}/100")
    
    async def _validate_performance_benchmarks(self):
        """验证性能基准"""
        print("\n⚡ 5. 性能基准验证")
        
        start_time = time.time()
        data_manager = self.components["data_manager"]
        
        # 性能测试用例
        performance_tests = []
        
        # 1. 单请求延迟测试
        single_request_times = []
        for i in range(5):
            request_start = time.perf_counter()
            
            request = ServiceRequest(
                service_name="market_data",
                action="get_stock_data",
                parameters={
                    "symbol": "000001.SZ",
                    "start_date": (datetime.now() - timedelta(days=7)).isoformat(),
                    "end_date": datetime.now().isoformat(),
                    "data_type": "daily"
                }
            )
            
            result = await data_manager.process_request(request)
            
            request_end = time.perf_counter()
            response_time = (request_end - request_start) * 1000  # 毫秒
            single_request_times.append(response_time)
        
        avg_response_time = sum(single_request_times) / len(single_request_times)
        
        # 2. 并发请求测试
        concurrent_start = time.perf_counter()
        
        concurrent_requests = []
        for i in range(10):
            request = ServiceRequest(
                service_name="market_data",
                action="get_stock_data",
                parameters={
                    "symbol": f"00000{i%3 + 1}.SZ",
                    "start_date": (datetime.now() - timedelta(days=7)).isoformat(),
                    "end_date": datetime.now().isoformat(),
                    "data_type": "daily"
                }
            )
            concurrent_requests.append(data_manager.process_request(request))
        
        concurrent_results = await asyncio.gather(*concurrent_requests, return_exceptions=True)
        
        concurrent_end = time.perf_counter()
        concurrent_time = (concurrent_end - concurrent_start) * 1000  # 毫秒
        
        concurrent_success = sum(1 for r in concurrent_results if isinstance(r, ServiceResponse) and r.success)
        concurrent_success_rate = concurrent_success / len(concurrent_requests)
        
        # 计算性能得分
        response_time_score = max(0, 100 - (avg_response_time - 500) / 10) if avg_response_time > 500 else 100
        concurrent_time_score = max(0, 100 - (concurrent_time - 2000) / 50) if concurrent_time > 2000 else 100
        concurrent_success_score = concurrent_success_rate * 100
        
        performance_score = (
            response_time_score * 0.4 +
            concurrent_time_score * 0.3 +
            concurrent_success_score * 0.3
        )
        
        performance_details = {
            "avg_response_time_ms": avg_response_time,
            "concurrent_time_ms": concurrent_time,
            "concurrent_success_rate": concurrent_success_rate,
            "performance_breakdown": {
                "response_time_score": response_time_score,
                "concurrent_time_score": concurrent_time_score,
                "concurrent_success_score": concurrent_success_score
            }
        }
        
        print(f"  📈 平均响应时间: {avg_response_time:.1f}ms")
        print(f"  📈 10并发处理时间: {concurrent_time:.1f}ms")
        print(f"  📈 并发成功率: {concurrent_success_rate:.1%}")
        
        execution_time = time.time() - start_time
        
        self.validation_results.append(ValidationResult(
            test_name="performance_benchmarks",
            success=performance_score >= 75,
            score=performance_score,
            details=performance_details,
            execution_time=execution_time
        ))
        
        print(f"  📊 性能基准得分: {performance_score:.1f}/100")
    
    async def _validate_business_workflows(self):
        """验证业务流程"""
        print("\n💼 6. 业务流程验证")
        
        start_time = time.time()
        
        # 模拟完整的业务流程
        workflow_success = True
        workflow_details = {}
        
        try:
            data_manager = self.components["data_manager"]
            quality_manager = self.components["quality_manager"]
            
            # 1. 数据获取流程
            symbols = ["000001.SZ", "000002.SZ"]
            data_acquisition_success = 0
            
            for symbol in symbols:
                request = ServiceRequest(
                    service_name="market_data",
                    action="get_stock_data",
                    parameters={
                        "symbol": symbol,
                        "start_date": (datetime.now() - timedelta(days=30)).isoformat(),
                        "end_date": datetime.now().isoformat(),
                        "data_type": "daily"
                    }
                )
                
                result = await data_manager.process_request(request)
                if result.success:
                    data_acquisition_success += 1
            
            workflow_details["data_acquisition"] = {
                "success_rate": data_acquisition_success / len(symbols),
                "processed_symbols": len(symbols)
            }
            
            # 2. 质量检查流程
            quality_report = await quality_manager.generate_comprehensive_report()
            quality_check_success = "health_score" in quality_report
            
            workflow_details["quality_check"] = {
                "success": quality_check_success,
                "health_score": quality_report.get("health_score", 0)
            }
            
            # 3. 告警监控流程
            alert_status = await quality_manager.check_alert_conditions()
            monitoring_success = "active_alerts" in alert_status
            
            workflow_details["monitoring"] = {
                "success": monitoring_success,
                "active_alerts_count": len(alert_status.get("active_alerts", []))
            }
            
            # 计算业务流程得分
            workflow_score = (
                (data_acquisition_success / len(symbols)) * 50 +  # 数据获取50%
                (50 if quality_check_success else 0) * 0.3 +      # 质量检查30%
                (20 if monitoring_success else 0)                 # 监控20%
            )
            
            print(f"  ✅ 数据获取: {data_acquisition_success}/{len(symbols)} 成功")
            print(f"  ✅ 质量检查: {'通过' if quality_check_success else '失败'}")
            print(f"  ✅ 告警监控: {'正常' if monitoring_success else '异常'}")
            
        except Exception as e:
            workflow_success = False
            workflow_score = 0
            workflow_details["error"] = str(e)
            print(f"  ❌ 业务流程验证异常: {str(e)}")
        
        execution_time = time.time() - start_time
        
        self.validation_results.append(ValidationResult(
            test_name="business_workflows",
            success=workflow_success and workflow_score >= 70,
            score=workflow_score,
            details=workflow_details,
            execution_time=execution_time
        ))
        
        print(f"  📊 业务流程得分: {workflow_score:.1f}/100")
    
    async def _validate_error_handling(self):
        """验证错误处理"""
        print("\n🛠️ 7. 错误处理验证")
        
        start_time = time.time()
        data_manager = self.components["data_manager"]
        
        # 错误处理测试用例
        error_tests = [
            {
                "name": "无效股票代码",
                "request": ServiceRequest(
                    service_name="market_data",
                    action="get_stock_data",
                    parameters={
                        "symbol": "INVALID_SYMBOL",
                        "start_date": (datetime.now() - timedelta(days=7)).isoformat(),
                        "end_date": datetime.now().isoformat(),
                        "data_type": "daily"
                    }
                )
            },
            {
                "name": "无效日期范围",
                "request": ServiceRequest(
                    service_name="market_data",
                    action="get_stock_data", 
                    parameters={
                        "symbol": "000001.SZ",
                        "start_date": "2030-01-01",
                        "end_date": "2030-12-31",
                        "data_type": "daily"
                    }
                )
            },
            {
                "name": "无效操作类型",
                "request": ServiceRequest(
                    service_name="market_data",
                    action="invalid_action",
                    parameters={"symbol": "000001.SZ"}
                )
            }
        ]
        
        error_handling_results = {}
        correct_error_handling = 0
        
        for test in error_tests:
            try:
                result = await data_manager.process_request(test["request"])
                
                # 正确的错误处理应该返回失败结果且有错误信息
                correct_handling = (
                    not result.success and 
                    result.error_code is not None and 
                    result.message is not None
                )
                
                error_handling_results[test["name"]] = {
                    "handled_correctly": correct_handling,
                    "returned_success": result.success,
                    "has_error_code": result.error_code is not None,
                    "has_error_message": result.message is not None,
                    "error_message": result.message
                }
                
                if correct_handling:
                    correct_error_handling += 1
                    print(f"  ✅ {test['name']}: 正确处理")
                else:
                    print(f"  ❌ {test['name']}: 处理不当")
                    
            except Exception as e:
                error_handling_results[test["name"]] = {
                    "handled_correctly": False,
                    "exception": str(e)
                }
                print(f"  ❌ {test['name']}: 异常 - {str(e)}")
        
        # 计算错误处理得分
        error_handling_score = (correct_error_handling / len(error_tests)) * 100
        
        execution_time = time.time() - start_time
        
        self.validation_results.append(ValidationResult(
            test_name="error_handling",
            success=error_handling_score >= 80,
            score=error_handling_score,
            details=error_handling_results,
            execution_time=execution_time
        ))
        
        print(f"  📊 错误处理得分: {error_handling_score:.1f}/100")
    
    async def _validate_system_stability(self):
        """验证系统稳定性"""
        print("\n🔒 8. 系统稳定性验证")
        
        start_time = time.time()
        data_manager = self.components["data_manager"]
        quality_manager = self.components["quality_manager"]
        
        # 稳定性测试
        stability_results = {}
        
        try:
            # 1. 连续请求测试
            continuous_success = 0
            continuous_tests = 20
            
            for i in range(continuous_tests):
                request = ServiceRequest(
                    service_name="market_data",
                    action="get_stock_data",
                    parameters={
                        "symbol": f"00000{i%3 + 1}.SZ",
                        "start_date": (datetime.now() - timedelta(days=7)).isoformat(),
                        "end_date": datetime.now().isoformat(),
                        "data_type": "daily"
                    }
                )
                
                result = await data_manager.process_request(request)
                if result.success:
                    continuous_success += 1
                
                # 短暂延迟避免过度压力
                await asyncio.sleep(0.1)
            
            continuous_success_rate = continuous_success / continuous_tests
            
            # 2. 系统健康状态监测
            health_reports = []
            for i in range(3):
                health_report = await quality_manager.generate_comprehensive_report()
                health_reports.append(health_report.get("health_score", 0))
                await asyncio.sleep(1)  # 间隔1秒
            
            avg_health_score = sum(health_reports) / len(health_reports)
            health_stability = max(health_reports) - min(health_reports) < 20  # 健康评分波动小于20
            
            stability_results = {
                "continuous_success_rate": continuous_success_rate,
                "average_health_score": avg_health_score,
                "health_stability": health_stability,
                "health_reports": health_reports
            }
            
            # 计算稳定性得分
            stability_score = (
                continuous_success_rate * 60 +           # 连续成功率60%
                min(avg_health_score, 100) * 0.3 +      # 平均健康评分30%
                (10 if health_stability else 0)          # 健康稳定性10%
            )
            
            print(f"  📈 连续请求成功率: {continuous_success_rate:.1%}")
            print(f"  📈 平均健康评分: {avg_health_score:.1f}")
            print(f"  📈 健康评分稳定性: {'稳定' if health_stability else '不稳定'}")
            
        except Exception as e:
            stability_results = {"error": str(e)}
            stability_score = 0
            print(f"  ❌ 稳定性验证异常: {str(e)}")
        
        execution_time = time.time() - start_time
        
        self.validation_results.append(ValidationResult(
            test_name="system_stability",
            success=stability_score >= 80,
            score=stability_score,
            details=stability_results,
            execution_time=execution_time
        ))
        
        print(f"  📊 系统稳定性得分: {stability_score:.1f}/100")
    
    def _generate_validation_report(self, total_time: float) -> Dict[str, Any]:
        """生成验证报告"""
        # 计算总体得分
        total_score = sum(result.score for result in self.validation_results) / len(self.validation_results)
        
        # 统计成功率
        success_count = sum(1 for result in self.validation_results if result.success)
        success_rate = success_count / len(self.validation_results)
        
        # 分类结果
        excellent_tests = [r for r in self.validation_results if r.score >= 90]
        good_tests = [r for r in self.validation_results if 80 <= r.score < 90]
        acceptable_tests = [r for r in self.validation_results if 70 <= r.score < 80]
        poor_tests = [r for r in self.validation_results if r.score < 70]
        
        # 生成建议
        recommendations = []
        
        if len(poor_tests) > 0:
            recommendations.append("需要优先改进得分低于70的测试项")
        
        if len(acceptable_tests) > len(self.validation_results) * 0.3:
            recommendations.append("建议提升更多测试项到良好水平")
        
        if total_score >= 85:
            recommendations.append("系统整体质量优秀，可考虑生产部署")
        elif total_score >= 75:
            recommendations.append("系统质量良好，建议进行更多测试")
        else:
            recommendations.append("系统需要进一步优化后再考虑部署")
        
        report = {
            "validation_summary": {
                "total_score": round(total_score, 1),
                "success_rate": round(success_rate, 2),
                "total_tests": len(self.validation_results),
                "successful_tests": success_count,
                "total_time_seconds": round(total_time, 2)
            },
            "score_distribution": {
                "excellent (>=90)": len(excellent_tests),
                "good (80-89)": len(good_tests),
                "acceptable (70-79)": len(acceptable_tests),
                "poor (<70)": len(poor_tests)
            },
            "detailed_results": {
                result.test_name: {
                    "score": result.score,
                    "success": result.success,
                    "execution_time": result.execution_time,
                    "details": result.details
                }
                for result in self.validation_results
            },
            "recommendations": recommendations,
            "fusion_validation_conclusion": self._get_fusion_conclusion(total_score, success_rate)
        }
        
        # 打印报告摘要
        print(f"\n📊 验证报告摘要:")
        print(f"  总体得分: {total_score:.1f}/100")
        print(f"  成功率: {success_rate:.1%}")
        print(f"  验证时间: {total_time:.1f}秒")
        print(f"\n🎯 评分分布:")
        print(f"  优秀(>=90分): {len(excellent_tests)}项")
        print(f"  良好(80-89分): {len(good_tests)}项") 
        print(f"  合格(70-79分): {len(acceptable_tests)}项")
        print(f"  待改进(<70分): {len(poor_tests)}项")
        
        return report
    
    def _get_fusion_conclusion(self, total_score: float, success_rate: float) -> str:
        """获取融合结论"""
        if total_score >= 85 and success_rate >= 0.9:
            return "🎉 融合系统验证优秀！原项目与新项目成功融合，系统质量达到生产就绪标准。"
        elif total_score >= 75 and success_rate >= 0.8:
            return "✅ 融合系统验证良好！基本功能完整，建议进行更多测试后部署。"
        elif total_score >= 65 and success_rate >= 0.7:
            return "⚠️ 融合系统验证合格，但仍有改进空间，建议优化后再次验证。"
        else:
            return "❌ 融合系统验证未达标，需要重点改进低分项目后重新验证。"


async def run_fusion_validation():
    """运行融合系统验证"""
    validation_suite = FusionValidationSuite()
    
    try:
        await validation_suite.initialize()
        report = await validation_suite.run_complete_validation()
        
        print("\n" + "="*60)
        print("📋 融合系统验证完成！")
        print("="*60)
        print(f"融合结论: {report['fusion_validation_conclusion']}")
        
        return report
        
    except Exception as e:
        print(f"❌ 验证过程发生异常: {str(e)}")
        return {"error": str(e)}


if __name__ == "__main__":
    """直接运行验证套件"""
    import sys
    import os
    
    # 添加项目路径
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))
    
    # 运行验证
    result = asyncio.run(run_fusion_validation())
    
    # 将结果输出到文件
    import json
    with open("fusion_validation_report.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)