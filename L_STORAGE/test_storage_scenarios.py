#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
L_STORAGE模块功能场景验证脚本

验证五大核心使用场景：
1. 数据存储场景 - 量化数据的分层存储和管理
2. 数据查询场景 - 多维度的数据检索和分析查询
3. 存储路由场景 - 智能存储路由和负载均衡
4. 管理和监控场景 - 存储系统的运维管理和监控
5. 配置和治理场景 - 系统配置管理和架构治理
"""

import asyncio
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

# 添加项目路径
sys.path.append(".")


class StorageScenarioValidator:
    """存储场景验证器"""

    def __init__(self):
        self.results = {
            "test_time": datetime.now(timezone.utc).isoformat(),
            "environment_status": {},
            "scenario_results": {},
            "problems": [],
            "recommendations": [],
        }

    def log_problem(
        self,
        level: str,
        category: str,
        description: str,
        details: Dict[str, Any] = None,
    ):
        """记录问题"""
        problem = {
            "level": level,  # A级(阻断性), B级(重要性), C级(改进性)
            "category": category,
            "description": description,
            "details": details or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self.results["problems"].append(problem)
        print(f"[{level}级问题] {category}: {description}")

    def log_recommendation(self, priority: str, description: str, solution: str):
        """记录改进建议"""
        recommendation = {
            "priority": priority,  # P0, P1, P2
            "description": description,
            "solution": solution,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self.results["recommendations"].append(recommendation)

    def check_environment(self):
        """检查环境状态"""
        print("=" * 60)
        print("🔧 环境状态检查")
        print("=" * 60)

        # 检查Redis (HOT层)
        try:
            import redis

            r = redis.Redis(host="localhost", port=6379, decode_responses=True)
            r.ping()
            self.results["environment_status"]["redis"] = {
                "status": "ok",
                "response_time": None,
            }
            print("✅ Redis (HOT层): 连接正常")
        except Exception as e:
            self.results["environment_status"]["redis"] = {
                "status": "error",
                "error": str(e),
            }
            self.log_problem("A级", "环境依赖", f"Redis连接失败: {e}")

        # 检查ClickHouse (WARM层)
        try:
            from clickhouse_driver import Client

            start_time = time.time()
            client = Client(
                host="localhost", port=9000, user="default", password="860721"
            )
            client.execute("SELECT 1")
            response_time = time.time() - start_time
            self.results["environment_status"]["clickhouse"] = {
                "status": "ok",
                "response_time": response_time,
            }
            print(f"✅ ClickHouse (WARM层): 连接正常 ({response_time*1000:.1f}ms)")
        except Exception as e:
            self.results["environment_status"]["clickhouse"] = {
                "status": "error",
                "error": str(e),
            }
            self.log_problem("B级", "环境依赖", f"ClickHouse连接失败: {e}")

        # 检查MySQL (COOL层)
        try:
            import pymysql

            start_time = time.time()
            conn = pymysql.connect(
                host="localhost",
                user="root",
                password="860721",
                database="lianghua_mysql",
                charset="utf8mb4",
            )
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.close()
            conn.close()
            response_time = time.time() - start_time
            self.results["environment_status"]["mysql"] = {
                "status": "ok",
                "response_time": response_time,
            }
            print(f"✅ MySQL (COOL层): 连接正常 ({response_time*1000:.1f}ms)")
        except Exception as e:
            self.results["environment_status"]["mysql"] = {
                "status": "error",
                "error": str(e),
            }
            self.log_problem("A级", "环境依赖", f"MySQL连接失败: {e}")

        # 检查MinIO (COLD层)
        try:
            from minio import Minio

            start_time = time.time()
            client = Minio(
                "localhost:9000",
                access_key="lianghua_minio",
                secret_key="liuyan860721",
                secure=False,
            )
            list(client.list_buckets())
            response_time = time.time() - start_time
            self.results["environment_status"]["minio"] = {
                "status": "ok",
                "response_time": response_time,
            }
            print(f"✅ MinIO (COLD层): 连接正常 ({response_time*1000:.1f}ms)")
        except Exception as e:
            self.results["environment_status"]["minio"] = {
                "status": "error",
                "error": str(e),
            }
            self.log_problem("B级", "环境依赖", f"MinIO连接失败: {e}")

    def test_data_storage_scenario(self):
        """场景1: 数据存储场景验证"""
        print("\n" + "=" * 60)
        print("🎯 场景1: 数据存储场景验证")
        print("=" * 60)

        scenario_result = {
            "scenario_name": "数据存储场景",
            "tests": [],
            "summary": {"passed": 0, "failed": 0, "skipped": 0},
        }

        # 测试1.1: UnifiedStorageManager基础功能
        print("\n📋 测试1.1: UnifiedStorageManager基础功能")
        try:
            from L_STORAGE.interfaces.storage_types import StorageLayer
            from L_STORAGE.managers.unified_storage_manager import UnifiedStorageManager

            manager = UnifiedStorageManager()

            # 测试存储层识别
            test_data = {
                "test_key": "test_value",
                "timestamp": datetime.now().isoformat(),
            }

            # 测试不同存储层的写入
            available_layers = []

            # HOT层测试 (Redis)
            if (
                self.results["environment_status"].get("redis", {}).get("status")
                == "ok"
            ):
                try:
                    result = manager.store_data(
                        "test_hot_data", test_data, StorageLayer.HOT
                    )
                    if result:
                        available_layers.append("HOT")
                        print("  ✅ HOT层存储: 成功")
                    else:
                        print("  ❌ HOT层存储: 失败")
                        self.log_problem("B级", "存储功能", "HOT层数据存储失败")
                except Exception as e:
                    print(f"  ❌ HOT层存储: 异常 - {e}")
                    self.log_problem("B级", "存储功能", f"HOT层存储异常: {e}")
            else:
                print("  ⏭️ HOT层存储: 跳过 (Redis不可用)")

            # COOL层测试 (MySQL)
            if (
                self.results["environment_status"].get("mysql", {}).get("status")
                == "ok"
            ):
                try:
                    result = manager.store_data(
                        "test_cool_data", test_data, StorageLayer.COOL
                    )
                    if result:
                        available_layers.append("COOL")
                        print("  ✅ COOL层存储: 成功")
                    else:
                        print("  ❌ COOL层存储: 失败")
                        self.log_problem("B级", "存储功能", "COOL层数据存储失败")
                except Exception as e:
                    print(f"  ❌ COOL层存储: 异常 - {e}")
                    self.log_problem("B级", "存储功能", f"COOL层存储异常: {e}")
            else:
                print("  ⏭️ COOL层存储: 跳过 (MySQL不可用)")

            test_result = {
                "test_name": "UnifiedStorageManager基础功能",
                "status": "passed" if available_layers else "failed",
                "available_layers": available_layers,
                "details": f"可用存储层: {available_layers}",
            }
            scenario_result["tests"].append(test_result)

            if available_layers:
                scenario_result["summary"]["passed"] += 1
            else:
                scenario_result["summary"]["failed"] += 1

        except ImportError as e:
            print(f"  ❌ 模块导入失败: {e}")
            self.log_problem("A级", "模块问题", f"UnifiedStorageManager导入失败: {e}")
            scenario_result["tests"].append(
                {
                    "test_name": "UnifiedStorageManager基础功能",
                    "status": "failed",
                    "error": f"导入失败: {e}",
                }
            )
            scenario_result["summary"]["failed"] += 1

        # 测试1.2: QMTKlineStorageManager专用管理
        print("\n📋 测试1.2: QMTKlineStorageManager专用管理")
        try:
            from L_STORAGE.managers.qmt_kline_storage import QMTKlineStorageManager

            kline_manager = QMTKlineStorageManager()

            # 测试K线数据存储
            sample_kline = {
                "symbol": "000001.SZ",
                "timestamp": datetime.now().isoformat(),
                "open": 10.5,
                "high": 10.8,
                "low": 10.3,
                "close": 10.7,
                "volume": 1000000,
            }

            try:
                # 测试数据格式验证
                is_valid = hasattr(kline_manager, "validate_kline_data")
                if is_valid:
                    print("  ✅ K线数据验证接口: 存在")

                # 测试存储接口
                has_store_method = hasattr(kline_manager, "store_kline_data")
                if has_store_method:
                    print("  ✅ K线数据存储接口: 存在")
                else:
                    print("  ❌ K线数据存储接口: 不存在")

                test_result = {
                    "test_name": "QMTKlineStorageManager专用管理",
                    "status": "passed" if has_store_method else "partial",
                    "details": f"接口检查完成，存储方法{'存在' if has_store_method else '缺失'}",
                }
                scenario_result["tests"].append(test_result)

                if has_store_method:
                    scenario_result["summary"]["passed"] += 1
                else:
                    scenario_result["summary"]["failed"] += 1

            except Exception as e:
                print(f"  ❌ K线管理器测试异常: {e}")
                self.log_problem(
                    "B级", "功能问题", f"QMTKlineStorageManager测试异常: {e}"
                )
                scenario_result["tests"].append(
                    {
                        "test_name": "QMTKlineStorageManager专用管理",
                        "status": "failed",
                        "error": str(e),
                    }
                )
                scenario_result["summary"]["failed"] += 1

        except ImportError as e:
            print(f"  ❌ QMT K线管理器导入失败: {e}")
            self.log_problem("B级", "模块问题", f"QMTKlineStorageManager导入失败: {e}")
            scenario_result["tests"].append(
                {
                    "test_name": "QMTKlineStorageManager专用管理",
                    "status": "failed",
                    "error": f"导入失败: {e}",
                }
            )
            scenario_result["summary"]["failed"] += 1

        self.results["scenario_results"]["data_storage"] = scenario_result
        print(
            f"\n📊 场景1总结: 通过{scenario_result['summary']['passed']}, 失败{scenario_result['summary']['failed']}"
        )

    def test_data_query_scenario(self):
        """场景2: 数据查询场景验证"""
        print("\n" + "=" * 60)
        print("🎯 场景2: 数据查询场景验证")
        print("=" * 60)

        scenario_result = {
            "scenario_name": "数据查询场景",
            "tests": [],
            "summary": {"passed": 0, "failed": 0, "skipped": 0},
        }

        # 测试2.1: IStorageService统一查询接口
        print("\n📋 测试2.1: IStorageService统一查询接口")
        try:
            from L_STORAGE.interfaces.storage_interface import IStorageService

            # 检查接口定义
            expected_methods = ["get_data", "store_data", "delete_data", "list_keys"]
            interface_methods = [
                method for method in dir(IStorageService) if not method.startswith("_")
            ]

            missing_methods = [
                method for method in expected_methods if method not in interface_methods
            ]

            if not missing_methods:
                print(f"  ✅ 统一查询接口: 完整 ({len(interface_methods)} 方法)")
                test_result = {
                    "test_name": "IStorageService统一查询接口",
                    "status": "passed",
                    "details": f"接口方法完整，共{len(interface_methods)}个方法",
                }
                scenario_result["summary"]["passed"] += 1
            else:
                print(f"  ⚠️ 统一查询接口: 部分缺失 - {missing_methods}")
                test_result = {
                    "test_name": "IStorageService统一查询接口",
                    "status": "partial",
                    "missing_methods": missing_methods,
                    "details": f"缺失方法: {missing_methods}",
                }
                scenario_result["summary"]["failed"] += 1
                self.log_problem(
                    "B级", "接口设计", f"IStorageService缺失方法: {missing_methods}"
                )

            scenario_result["tests"].append(test_result)

        except ImportError as e:
            print(f"  ❌ IStorageService导入失败: {e}")
            self.log_problem("A级", "模块问题", f"IStorageService导入失败: {e}")
            scenario_result["tests"].append(
                {
                    "test_name": "IStorageService统一查询接口",
                    "status": "failed",
                    "error": f"导入失败: {e}",
                }
            )
            scenario_result["summary"]["failed"] += 1

        # 测试2.2: 实际查询性能测试
        print("\n📋 测试2.2: 实际查询性能测试")

        query_tests = []

        # Redis查询性能测试
        if self.results["environment_status"].get("redis", {}).get("status") == "ok":
            try:
                import redis

                r = redis.Redis(host="localhost", port=6379, decode_responses=True)

                # 写入测试数据
                test_key = "performance_test_key"
                test_data = json.dumps({"value": "test_data", "timestamp": time.time()})
                r.set(test_key, test_data)

                # 性能测试
                start_time = time.time()
                retrieved_data = r.get(test_key)
                query_time = (time.time() - start_time) * 1000  # 毫秒

                # 清理测试数据
                r.delete(test_key)

                performance_ok = query_time < 10  # 目标 < 10ms
                print(
                    f"  {'✅' if performance_ok else '⚠️'} Redis查询性能: {query_time:.2f}ms {'(优秀)' if performance_ok else '(需优化)'}"
                )

                query_tests.append(
                    {
                        "storage_layer": "Redis",
                        "query_time_ms": query_time,
                        "performance_target": "< 10ms",
                        "status": "passed" if performance_ok else "warning",
                    }
                )

            except Exception as e:
                print(f"  ❌ Redis查询测试异常: {e}")
                query_tests.append(
                    {"storage_layer": "Redis", "status": "failed", "error": str(e)}
                )

        # MySQL查询性能测试
        if self.results["environment_status"].get("mysql", {}).get("status") == "ok":
            try:
                import pymysql

                conn = pymysql.connect(
                    host="localhost",
                    user="root",
                    password="860721",
                    database="lianghua_mysql",
                    charset="utf8mb4",
                )
                cursor = conn.cursor()

                # 性能测试查询
                start_time = time.time()
                cursor.execute("SELECT NOW()")
                cursor.fetchone()
                query_time = (time.time() - start_time) * 1000  # 毫秒

                cursor.close()
                conn.close()

                performance_ok = query_time < 500  # 目标 < 500ms
                print(
                    f"  {'✅' if performance_ok else '⚠️'} MySQL查询性能: {query_time:.2f}ms {'(优秀)' if performance_ok else '(需优化)'}"
                )

                query_tests.append(
                    {
                        "storage_layer": "MySQL",
                        "query_time_ms": query_time,
                        "performance_target": "< 500ms",
                        "status": "passed" if performance_ok else "warning",
                    }
                )

            except Exception as e:
                print(f"  ❌ MySQL查询测试异常: {e}")
                query_tests.append(
                    {"storage_layer": "MySQL", "status": "failed", "error": str(e)}
                )

        # 汇总性能测试结果
        if query_tests:
            passed_tests = [t for t in query_tests if t["status"] == "passed"]
            warning_tests = [t for t in query_tests if t["status"] == "warning"]
            failed_tests = [t for t in query_tests if t["status"] == "failed"]

            scenario_result["tests"].append(
                {
                    "test_name": "实际查询性能测试",
                    "status": (
                        "passed" if passed_tests and not failed_tests else "partial"
                    ),
                    "performance_results": query_tests,
                    "details": f"测试{len(query_tests)}层存储，通过{len(passed_tests)}，警告{len(warning_tests)}，失败{len(failed_tests)}",
                }
            )

            if passed_tests and not failed_tests:
                scenario_result["summary"]["passed"] += 1
            else:
                scenario_result["summary"]["failed"] += 1
        else:
            scenario_result["tests"].append(
                {
                    "test_name": "实际查询性能测试",
                    "status": "skipped",
                    "details": "无可用存储层进行性能测试",
                }
            )
            scenario_result["summary"]["skipped"] += 1

        self.results["scenario_results"]["data_query"] = scenario_result
        print(
            f"\n📊 场景2总结: 通过{scenario_result['summary']['passed']}, 失败{scenario_result['summary']['failed']}, 跳过{scenario_result['summary']['skipped']}"
        )

    def test_storage_routing_scenario(self):
        """场景3: 存储路由场景验证"""
        print("\n" + "=" * 60)
        print("🎯 场景3: 存储路由场景验证")
        print("=" * 60)

        scenario_result = {
            "scenario_name": "存储路由场景",
            "tests": [],
            "summary": {"passed": 0, "failed": 0, "skipped": 0},
        }

        # 测试3.1: StorageRouter路由决策引擎
        print("\n📋 测试3.1: StorageRouter路由决策引擎")
        try:
            from L_STORAGE.storage_router.storage_router import StorageRouter

            router = StorageRouter()

            # 测试路由决策接口
            has_route_method = hasattr(router, "route_storage_request")
            has_strategy_method = hasattr(router, "get_routing_strategy")

            print(
                f"  {'✅' if has_route_method else '❌'} 路由决策接口: {'存在' if has_route_method else '缺失'}"
            )
            print(
                f"  {'✅' if has_strategy_method else '❌'} 策略获取接口: {'存在' if has_strategy_method else '缺失'}"
            )

            # 测试路由策略
            if has_route_method:
                try:
                    # 模拟路由请求
                    test_request = {
                        "data_type": "kline_data",
                        "size": 1024,
                        "frequency": "high",
                    }

                    routing_result = router.route_storage_request(test_request)

                    print(f"  ✅ 路由决策测试: 成功 - 选择存储层: {routing_result}")

                    test_result = {
                        "test_name": "StorageRouter路由决策引擎",
                        "status": "passed",
                        "routing_result": str(routing_result),
                        "details": "路由决策功能正常",
                    }
                    scenario_result["summary"]["passed"] += 1

                except Exception as e:
                    print(f"  ❌ 路由决策测试异常: {e}")
                    test_result = {
                        "test_name": "StorageRouter路由决策引擎",
                        "status": "failed",
                        "error": str(e),
                    }
                    scenario_result["summary"]["failed"] += 1
                    self.log_problem("B级", "路由功能", f"StorageRouter决策异常: {e}")
            else:
                test_result = {
                    "test_name": "StorageRouter路由决策引擎",
                    "status": "failed",
                    "details": "缺失核心路由方法",
                }
                scenario_result["summary"]["failed"] += 1
                self.log_problem(
                    "A级", "接口设计", "StorageRouter缺失route_storage_request方法"
                )

            scenario_result["tests"].append(test_result)

        except ImportError as e:
            print(f"  ❌ StorageRouter导入失败: {e}")
            self.log_problem("A级", "模块问题", f"StorageRouter导入失败: {e}")
            scenario_result["tests"].append(
                {
                    "test_name": "StorageRouter路由决策引擎",
                    "status": "failed",
                    "error": f"导入失败: {e}",
                }
            )
            scenario_result["summary"]["failed"] += 1

        # 测试3.2: 健康监控和故障转移
        print("\n📋 测试3.2: 健康监控和故障转移")
        try:
            from L_STORAGE.monitoring.health_checker import HealthChecker

            health_checker = HealthChecker()

            # 测试健康检查接口
            has_check_method = hasattr(health_checker, "check_storage_health")
            has_monitor_method = hasattr(health_checker, "start_monitoring")

            print(
                f"  {'✅' if has_check_method else '❌'} 健康检查接口: {'存在' if has_check_method else '缺失'}"
            )
            print(
                f"  {'✅' if has_monitor_method else '❌'} 监控启动接口: {'存在' if has_monitor_method else '缺失'}"
            )

            if has_check_method:
                try:
                    # 执行健康检查
                    health_status = health_checker.check_storage_health()
                    print(f"  ✅ 健康检查测试: 成功 - 状态: {health_status}")

                    test_result = {
                        "test_name": "健康监控和故障转移",
                        "status": "passed",
                        "health_status": (
                            str(health_status) if health_status else "unknown"
                        ),
                        "details": "健康检查功能正常",
                    }
                    scenario_result["summary"]["passed"] += 1

                except Exception as e:
                    print(f"  ❌ 健康检查测试异常: {e}")
                    test_result = {
                        "test_name": "健康监控和故障转移",
                        "status": "failed",
                        "error": str(e),
                    }
                    scenario_result["summary"]["failed"] += 1
                    self.log_problem("B级", "监控功能", f"HealthChecker异常: {e}")
            else:
                test_result = {
                    "test_name": "健康监控和故障转移",
                    "status": "failed",
                    "details": "缺失核心健康检查方法",
                }
                scenario_result["summary"]["failed"] += 1
                self.log_problem(
                    "A级", "接口设计", "HealthChecker缺失check_storage_health方法"
                )

            scenario_result["tests"].append(test_result)

        except ImportError as e:
            print(f"  ❌ HealthChecker导入失败: {e}")
            self.log_problem("B级", "模块问题", f"HealthChecker导入失败: {e}")
            scenario_result["tests"].append(
                {
                    "test_name": "健康监控和故障转移",
                    "status": "failed",
                    "error": f"导入失败: {e}",
                }
            )
            scenario_result["summary"]["failed"] += 1

        self.results["scenario_results"]["storage_routing"] = scenario_result
        print(
            f"\n📊 场景3总结: 通过{scenario_result['summary']['passed']}, 失败{scenario_result['summary']['failed']}"
        )

    def test_management_monitoring_scenario(self):
        """场景4: 管理和监控场景验证"""
        print("\n" + "=" * 60)
        print("🎯 场景4: 管理和监控场景验证")
        print("=" * 60)

        scenario_result = {
            "scenario_name": "管理和监控场景",
            "tests": [],
            "summary": {"passed": 0, "failed": 0, "skipped": 0},
        }

        # 测试4.1: MetricsCollector性能指标收集器
        print("\n📋 测试4.1: MetricsCollector性能指标收集器")
        try:
            from L_STORAGE.monitoring.metrics_collector import MetricsCollector

            metrics_collector = MetricsCollector()

            # 测试指标收集接口
            has_collect_method = hasattr(metrics_collector, "collect_metrics")
            has_report_method = hasattr(metrics_collector, "get_metrics_report")

            print(
                f"  {'✅' if has_collect_method else '❌'} 指标收集接口: {'存在' if has_collect_method else '缺失'}"
            )
            print(
                f"  {'✅' if has_report_method else '❌'} 报告生成接口: {'存在' if has_report_method else '缺失'}"
            )

            if has_collect_method:
                try:
                    # 执行指标收集
                    metrics = metrics_collector.collect_metrics()
                    print(f"  ✅ 指标收集测试: 成功")

                    test_result = {
                        "test_name": "MetricsCollector性能指标收集器",
                        "status": "passed",
                        "details": "指标收集功能正常",
                    }
                    scenario_result["summary"]["passed"] += 1

                except Exception as e:
                    print(f"  ❌ 指标收集测试异常: {e}")
                    test_result = {
                        "test_name": "MetricsCollector性能指标收集器",
                        "status": "failed",
                        "error": str(e),
                    }
                    scenario_result["summary"]["failed"] += 1
                    self.log_problem("B级", "监控功能", f"MetricsCollector异常: {e}")
            else:
                test_result = {
                    "test_name": "MetricsCollector性能指标收集器",
                    "status": "failed",
                    "details": "缺失核心指标收集方法",
                }
                scenario_result["summary"]["failed"] += 1
                self.log_problem(
                    "A级", "接口设计", "MetricsCollector缺失collect_metrics方法"
                )

            scenario_result["tests"].append(test_result)

        except ImportError as e:
            print(f"  ❌ MetricsCollector导入失败: {e}")
            self.log_problem("B级", "模块问题", f"MetricsCollector导入失败: {e}")
            scenario_result["tests"].append(
                {
                    "test_name": "MetricsCollector性能指标收集器",
                    "status": "failed",
                    "error": f"导入失败: {e}",
                }
            )
            scenario_result["summary"]["failed"] += 1

        self.results["scenario_results"]["management_monitoring"] = scenario_result
        print(
            f"\n📊 场景4总结: 通过{scenario_result['summary']['passed']}, 失败{scenario_result['summary']['failed']}"
        )

    def test_configuration_governance_scenario(self):
        """场景5: 配置和治理场景验证"""
        print("\n" + "=" * 60)
        print("🎯 场景5: 配置和治理场景验证")
        print("=" * 60)

        scenario_result = {
            "scenario_name": "配置和治理场景",
            "tests": [],
            "summary": {"passed": 0, "failed": 0, "skipped": 0},
        }

        # 测试5.1: StorageLayerConverter类型转换工具
        print("\n📋 测试5.1: StorageLayerConverter类型转换工具")
        try:
            from L_STORAGE.storage_layer_converter import StorageLayerConverter

            converter = StorageLayerConverter()

            # 测试转换工具接口
            has_convert_method = hasattr(converter, "convert")
            has_validate_method = hasattr(converter, "validate_consistency")

            print(
                f"  {'✅' if has_convert_method else '❌'} 类型转换接口: {'存在' if has_convert_method else '缺失'}"
            )
            print(
                f"  {'✅' if has_validate_method else '❌'} 一致性验证接口: {'存在' if has_validate_method else '缺失'}"
            )

            if has_convert_method:
                try:
                    # 测试转换功能
                    from L_STORAGE.interfaces.storage_types import (
                        StorageLayer as StorageLayer1,
                    )

                    # 转换测试
                    test_layer = StorageLayer1.HOT
                    converted = converter.convert(test_layer, "storage_router_models")

                    print(f"  ✅ 类型转换测试: 成功 - {test_layer} -> {converted}")

                    test_result = {
                        "test_name": "StorageLayerConverter类型转换工具",
                        "status": "passed",
                        "details": "类型转换功能正常",
                    }
                    scenario_result["summary"]["passed"] += 1

                except Exception as e:
                    print(f"  ❌ 类型转换测试异常: {e}")
                    test_result = {
                        "test_name": "StorageLayerConverter类型转换工具",
                        "status": "failed",
                        "error": str(e),
                    }
                    scenario_result["summary"]["failed"] += 1
                    self.log_problem(
                        "B级", "治理工具", f"StorageLayerConverter异常: {e}"
                    )
            else:
                test_result = {
                    "test_name": "StorageLayerConverter类型转换工具",
                    "status": "failed",
                    "details": "缺失核心转换方法",
                }
                scenario_result["summary"]["failed"] += 1
                self.log_problem(
                    "A级", "接口设计", "StorageLayerConverter缺失convert方法"
                )

            scenario_result["tests"].append(test_result)

        except ImportError as e:
            print(f"  ❌ StorageLayerConverter导入失败: {e}")
            self.log_problem("B级", "模块问题", f"StorageLayerConverter导入失败: {e}")
            scenario_result["tests"].append(
                {
                    "test_name": "StorageLayerConverter类型转换工具",
                    "status": "failed",
                    "error": f"导入失败: {e}",
                }
            )
            scenario_result["summary"]["failed"] += 1

        self.results["scenario_results"]["configuration_governance"] = scenario_result
        print(
            f"\n📊 场景5总结: 通过{scenario_result['summary']['passed']}, 失败{scenario_result['summary']['failed']}"
        )

    def generate_recommendations(self):
        """生成改进建议"""
        print("\n" + "=" * 60)
        print("💡 改进建议生成")
        print("=" * 60)

        # 基于问题生成建议
        a_level_problems = [p for p in self.results["problems"] if p["level"] == "A级"]
        b_level_problems = [p for p in self.results["problems"] if p["level"] == "B级"]

        if a_level_problems:
            for problem in a_level_problems:
                if "导入失败" in problem["description"]:
                    self.log_recommendation(
                        "P0",
                        f'修复模块导入问题: {problem["category"]}',
                        "检查模块路径和依赖关系，确保所有import语句正确",
                    )
                elif "连接失败" in problem["description"]:
                    self.log_recommendation(
                        "P0",
                        f'修复数据库连接问题: {problem["category"]}',
                        "启动相关数据库服务，检查连接配置和权限设置",
                    )

        if b_level_problems:
            for problem in b_level_problems:
                if "环境依赖" in problem["category"]:
                    self.log_recommendation(
                        "P1",
                        f'完善环境配置: {problem["description"]}',
                        "配置完整的四层存储环境，确保所有服务正常运行",
                    )

        # 通用性能改进建议
        redis_status = self.results["environment_status"].get("redis", {}).get("status")
        mysql_status = self.results["environment_status"].get("mysql", {}).get("status")

        if redis_status == "ok" and mysql_status == "ok":
            self.log_recommendation(
                "P1",
                "优化已可用存储层性能",
                "在Redis和MySQL基础上，继续配置ClickHouse和MinIO完善四层架构",
            )

        # 监控和治理改进建议
        self.log_recommendation(
            "P2", "完善监控体系", "建立完整的性能监控、健康检查和告警机制"
        )

        self.log_recommendation(
            "P2", "强化治理工具", "完善StorageLayer转换工具和一致性检查机制"
        )

    def save_results(self, filename: str = None):
        """保存验证结果"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"L_STORAGE/storage_scenario_validation_results_{timestamp}.json"

        with open(filename, "w", encoding="utf-8") as f:
            json.dump(self.results, f, ensure_ascii=False, indent=2)

        print(f"\n💾 验证结果已保存到: {filename}")
        return filename

    def print_summary(self):
        """打印验证总结"""
        print("\n" + "=" * 80)
        print("📊 L_STORAGE模块功能验证总结报告")
        print("=" * 80)

        # 环境状态总结
        print("\n🔧 环境状态:")
        for service, status in self.results["environment_status"].items():
            status_icon = "✅" if status.get("status") == "ok" else "❌"
            response_time = status.get("response_time")
            time_info = f" ({response_time*1000:.1f}ms)" if response_time else ""
            print(
                f"  {status_icon} {service.upper()}: {status.get('status', 'unknown')}{time_info}"
            )

        # 场景测试总结
        print("\n🎯 场景验证结果:")
        total_passed = 0
        total_failed = 0
        total_skipped = 0

        for scenario_name, scenario_result in self.results["scenario_results"].items():
            summary = scenario_result["summary"]
            passed = summary["passed"]
            failed = summary["failed"]
            skipped = summary["skipped"]

            total_passed += passed
            total_failed += failed
            total_skipped += skipped

            print(
                f"  📋 {scenario_result['scenario_name']}: "
                f"通过{passed}, 失败{failed}, 跳过{skipped}"
            )

        # 问题统计
        print(f"\n⚠️ 问题统计:")
        a_problems = len([p for p in self.results["problems"] if p["level"] == "A级"])
        b_problems = len([p for p in self.results["problems"] if p["level"] == "B级"])
        c_problems = len([p for p in self.results["problems"] if p["level"] == "C级"])

        print(f"  🚨 A级问题(阻断性): {a_problems}")
        print(f"  ⚠️ B级问题(重要性): {b_problems}")
        print(f"  💡 C级问题(改进性): {c_problems}")

        # 改进建议统计
        print(f"\n💡 改进建议:")
        p0_recs = len(
            [r for r in self.results["recommendations"] if r["priority"] == "P0"]
        )
        p1_recs = len(
            [r for r in self.results["recommendations"] if r["priority"] == "P1"]
        )
        p2_recs = len(
            [r for r in self.results["recommendations"] if r["priority"] == "P2"]
        )

        print(f"  🔥 P0级建议(紧急): {p0_recs}")
        print(f"  📋 P1级建议(重要): {p1_recs}")
        print(f"  🔧 P2级建议(优化): {p2_recs}")

        # 总体评估
        print(f"\n🎯 总体验证结果:")
        print(f"  测试总数: {total_passed + total_failed + total_skipped}")
        print(
            f"  通过率: {total_passed}/{total_passed + total_failed + total_skipped} "
            f"({100 * total_passed / (total_passed + total_failed + total_skipped):.1f}%)"
        )

        if a_problems == 0 and total_passed > total_failed:
            print("  📈 评级: 功能基本可用，建议完善环境配置")
        elif a_problems > 0:
            print("  🚨 评级: 存在阻断性问题，需要优先修复")
        else:
            print("  ⚠️ 评级: 功能部分可用，需要系统性改进")

    def run_all_tests(self):
        """运行所有测试场景"""
        print("🚀 开始L_STORAGE模块功能场景验证")
        print(f"验证时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        try:
            # 1. 环境检查
            self.check_environment()

            # 2. 场景验证
            self.test_data_storage_scenario()
            self.test_data_query_scenario()
            self.test_storage_routing_scenario()
            self.test_management_monitoring_scenario()
            self.test_configuration_governance_scenario()

            # 3. 生成建议
            self.generate_recommendations()

            # 4. 保存结果
            results_file = self.save_results()

            # 5. 打印总结
            self.print_summary()

            return results_file

        except Exception as e:
            print(f"\n❌ 验证过程发生异常: {e}")
            print("异常详情:")
            traceback.print_exc()

            self.log_problem(
                "A级",
                "验证异常",
                f"验证过程异常: {e}",
                {"traceback": traceback.format_exc()},
            )
            return None


if __name__ == "__main__":
    validator = StorageScenarioValidator()
    results_file = validator.run_all_tests()

    if results_file:
        print(f"\n✅ 验证完成! 详细结果请查看: {results_file}")
    else:
        print(f"\n❌ 验证异常! 请检查上述错误信息")
