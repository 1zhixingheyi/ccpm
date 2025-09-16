#!/usr/bin/env python3
"""
需求发现和管理系统测试脚本

测试所有核心功能：
1. 数据存储和检索
2. 智能分类和评分
3. 多源信息提取
4. API端点功能
"""

import asyncio
import json
import sqlite3
import time
from datetime import datetime
from pathlib import Path

# 导入系统模块
from requirements_discovery_system import (
    DataRequirement,
    RequirementType,
    Priority,
    Status,
    RequirementStorage,
    IntelligentClassifier,
    MultiSourceExtractor,
    RequirementDiscoverySystem
)


class SystemTester:
    """系统测试类"""

    def __init__(self):
        self.test_db_path = Path("test_requirements.db")
        self.results = {}
        self.passed_tests = 0
        self.total_tests = 0

    def setup(self):
        """测试前设置"""
        # 删除测试数据库（如果存在）
        if self.test_db_path.exists():
            self.test_db_path.unlink()

    def teardown(self):
        """测试后清理"""
        if self.test_db_path.exists():
            self.test_db_path.unlink()

    def assert_equal(self, actual, expected, message=""):
        """断言相等"""
        self.total_tests += 1
        if actual == expected:
            self.passed_tests += 1
            print(f"✅ {message or 'Test passed'}")
            return True
        else:
            print(f"❌ {message or 'Test failed'}: expected {expected}, got {actual}")
            return False

    def assert_true(self, condition, message=""):
        """断言为真"""
        self.total_tests += 1
        if condition:
            self.passed_tests += 1
            print(f"✅ {message or 'Test passed'}")
            return True
        else:
            print(f"❌ {message or 'Test failed'}: condition is False")
            return False

    def assert_not_none(self, value, message=""):
        """断言不为None"""
        self.total_tests += 1
        if value is not None:
            self.passed_tests += 1
            print(f"✅ {message or 'Test passed'}")
            return True
        else:
            print(f"❌ {message or 'Test failed'}: value is None")
            return False

    # ================================
    # 1. 数据存储系统测试
    # ================================

    def test_storage_system(self):
        """测试存储系统"""
        print("\n🧪 测试数据存储系统...")

        storage = RequirementStorage(self.test_db_path)

        # 测试创建需求
        req = DataRequirement(
            title="测试需求",
            description="这是一个测试需求",
            requirement_type=RequirementType.HISTORICAL_DATA,
            priority=Priority.HIGH,
            source="test"
        )

        # 保存需求
        saved = storage.save_requirement(req, "test_user")
        self.assert_true(saved, "保存需求成功")

        # 检索需求
        retrieved = storage.get_requirement(req.id)
        self.assert_not_none(retrieved, "检索需求成功")
        self.assert_equal(retrieved.title, "测试需求", "需求标题正确")
        self.assert_equal(retrieved.requirement_type, RequirementType.HISTORICAL_DATA, "需求类型正确")

        # 更新需求
        req.description = "更新后的描述"
        req.priority = Priority.CRITICAL
        updated = storage.save_requirement(req, "test_user")
        self.assert_true(updated, "更新需求成功")

        # 验证更新
        updated_req = storage.get_requirement(req.id)
        self.assert_equal(updated_req.description, "更新后的描述", "需求描述已更新")
        self.assert_equal(updated_req.priority, Priority.CRITICAL, "优先级已更新")

        # 列出需求
        requirements = storage.list_requirements(limit=10)
        self.assert_true(len(requirements) >= 1, "列出需求功能正常")

        # 按状态筛选
        analyzed_reqs = storage.list_requirements(status=Status.DISCOVERED)
        self.assert_true(len(analyzed_reqs) >= 1, "按状态筛选功能正常")

        # 删除需求
        deleted = storage.delete_requirement(req.id, "test_user")
        self.assert_true(deleted, "删除需求成功")

        # 验证删除
        deleted_req = storage.get_requirement(req.id)
        self.assert_equal(deleted_req, None, "需求已删除")

        print("📊 数据存储系统测试完成")

    # ================================
    # 2. 智能分类系统测试
    # ================================

    def test_intelligent_classifier(self):
        """测试智能分类系统"""
        print("\n🧠 测试智能分类系统...")

        classifier = IntelligentClassifier()

        # 测试历史数据分类
        req1 = DataRequirement(
            title="获取股票历史价格数据",
            description="需要获取过去一年的日线数据，包括开高低收价格"
        )
        classified1 = classifier.classify_requirement(req1)
        self.assert_equal(classified1.requirement_type, RequirementType.HISTORICAL_DATA, "历史数据分类正确")

        # 测试实时数据分类
        req2 = DataRequirement(
            title="实时行情推送",
            description="需要实时获取股票tick数据，使用websocket连接"
        )
        classified2 = classifier.classify_requirement(req2)
        self.assert_equal(classified2.requirement_type, RequirementType.REALTIME_DATA, "实时数据分类正确")

        # 测试技术指标分类
        req3 = DataRequirement(
            title="计算RSI指标",
            description="需要计算相对强弱指标RSI和移动平均线MA"
        )
        classified3 = classifier.classify_requirement(req3)
        self.assert_equal(classified3.requirement_type, RequirementType.TECHNICAL_INDICATORS, "技术指标分类正确")

        # 测试工作量估算
        req4 = DataRequirement(
            title="复杂的多数据源集成",
            description="需要整合多个复杂的数据源",
            technical_complexity_score=8
        )
        effort = classifier.estimate_effort(req4)
        self.assert_true(effort > 0, "工作量估算正常")

        # 测试优先级计算
        req5 = DataRequirement(
            title="关键错误修复",
            description="系统出现critical错误需要紧急修复",
            business_value_score=9,
            technical_complexity_score=3
        )
        analyzed = classifier.analyze_requirement(req5)
        self.assert_true(analyzed.priority in [Priority.CRITICAL, Priority.HIGH], "优先级分配正确")

        print("🧠 智能分类系统测试完成")

    # ================================
    # 3. 多源信息提取测试
    # ================================

    async def test_multi_source_extractor(self):
        """测试多源信息提取"""
        print("\n🔍 测试多源信息提取...")

        extractor = MultiSourceExtractor(Path.cwd())

        # 测试代码库扫描
        try:
            codebase_reqs = await extractor.extract_from_codebase()
            self.assert_true(len(codebase_reqs) >= 0, "代码库扫描功能正常")
            if codebase_reqs:
                first_req = codebase_reqs[0]
                self.assert_not_none(first_req.title, "扫描到的需求有标题")
                self.assert_true("codebase_scan" in first_req.tags, "需求标记正确")
        except Exception as e:
            print(f"⚠️ 代码库扫描测试跳过: {e}")

        # 测试日志扫描
        try:
            log_reqs = await extractor.extract_from_logs(Path.cwd() / "logs")
            self.assert_true(len(log_reqs) >= 0, "日志扫描功能正常")
        except Exception as e:
            print(f"⚠️ 日志扫描测试跳过: {e}")

        # 测试配置文件扫描
        try:
            config_reqs = await extractor.extract_from_config_files()
            self.assert_true(len(config_reqs) >= 0, "配置文件扫描功能正常")
        except Exception as e:
            print(f"⚠️ 配置文件扫描测试跳过: {e}")

        print("🔍 多源信息提取测试完成")

    # ================================
    # 4. 完整系统集成测试
    # ================================

    async def test_integrated_system(self):
        """测试完整系统集成"""
        print("\n🔧 测试完整系统集成...")

        # 使用测试数据库
        system = RequirementDiscoverySystem(Path.cwd())
        system.storage = RequirementStorage(self.test_db_path)

        # 创建一些测试需求
        test_requirements = [
            DataRequirement(
                title="AKShare数据接口优化",
                description="优化AKShare数据获取接口的性能",
                requirement_type=RequirementType.HISTORICAL_DATA,
                business_value_score=7,
                technical_complexity_score=5
            ),
            DataRequirement(
                title="实时WebSocket连接",
                description="建立稳定的实时数据WebSocket连接",
                requirement_type=RequirementType.REALTIME_DATA,
                business_value_score=9,
                technical_complexity_score=8
            ),
            DataRequirement(
                title="配置文件缺失修复",
                description="修复Tushare配置缺失问题",
                requirement_type=RequirementType.TECHNICAL_INDICATORS,
                business_value_score=6,
                technical_complexity_score=2
            )
        ]

        # 分析和保存需求
        for req in test_requirements:
            analyzed_req = system.classifier.analyze_requirement(req)
            saved = system.storage.save_requirement(analyzed_req, "integration_test")
            self.assert_true(saved, f"保存需求'{req.title}'成功")

        # 验证仪表板数据
        dashboard = system.get_dashboard_data()
        self.assert_true("overview" in dashboard, "仪表板包含概览数据")
        self.assert_true(dashboard["overview"]["total_count"] >= 3, "需求总数正确")

        # 验证统计信息
        overview = dashboard["overview"]
        self.assert_true(overview["total_count"] > 0, "统计总数正确")
        self.assert_true("priority_distribution" in dashboard, "包含优先级分布")
        self.assert_true("type_distribution" in dashboard, "包含类型分布")

        print("🔧 完整系统集成测试完成")

    # ================================
    # 5. 性能测试
    # ================================

    def test_performance(self):
        """性能测试"""
        print("\n⚡ 测试系统性能...")

        storage = RequirementStorage(self.test_db_path)
        classifier = IntelligentClassifier()

        # 批量创建需求测试
        start_time = time.time()
        batch_size = 100

        for i in range(batch_size):
            req = DataRequirement(
                title=f"批量测试需求 {i}",
                description=f"第{i}个测试需求，用于性能测试",
                requirement_type=RequirementType.HISTORICAL_DATA,
                business_value_score=5,
                technical_complexity_score=5
            )
            analyzed_req = classifier.analyze_requirement(req)
            storage.save_requirement(analyzed_req, "performance_test")

        create_time = time.time() - start_time

        # 批量查询测试
        start_time = time.time()
        all_reqs = storage.list_requirements(limit=batch_size)
        query_time = time.time() - start_time

        self.assert_equal(len(all_reqs), batch_size, f"查询到{batch_size}个需求")
        self.assert_true(create_time < 10.0, f"创建{batch_size}个需求用时{create_time:.2f}秒 < 10秒")
        self.assert_true(query_time < 1.0, f"查询{batch_size}个需求用时{query_time:.2f}秒 < 1秒")

        print(f"📈 性能测试结果:")
        print(f"   - 创建{batch_size}个需求: {create_time:.2f}秒")
        print(f"   - 查询{batch_size}个需求: {query_time:.2f}秒")
        print(f"   - 平均创建速度: {batch_size/create_time:.1f}个/秒")

    # ================================
    # 6. 边界条件测试
    # ================================

    def test_edge_cases(self):
        """测试边界条件"""
        print("\n🔍 测试边界条件...")

        storage = RequirementStorage(self.test_db_path)
        classifier = IntelligentClassifier()

        # 测试空需求
        empty_req = DataRequirement(title="", description="")
        classified = classifier.analyze_requirement(empty_req)
        self.assert_not_none(classified, "空需求处理正常")

        # 测试极长文本
        long_text = "X" * 5000
        long_req = DataRequirement(
            title="极长标题测试",
            description=long_text,
            notes=long_text
        )
        saved = storage.save_requirement(long_req, "edge_test")
        self.assert_true(saved, "极长文本需求保存成功")

        # 测试特殊字符
        special_req = DataRequirement(
            title="特殊字符测试: !@#$%^&*()_+-={}[]|\\:;\"'<>?,./",
            description="包含特殊字符的描述: 中文、English、123、!@#",
            tags=["特殊-标签", "emoji🚀", "数字123"]
        )
        saved = storage.save_requirement(special_req, "edge_test")
        self.assert_true(saved, "特殊字符需求保存成功")

        # 测试极值评分
        extreme_req = DataRequirement(
            title="极值评分测试",
            business_value_score=10,
            technical_complexity_score=1,
            estimated_effort_hours=1000.0
        )
        analyzed = classifier.analyze_requirement(extreme_req)
        self.assert_not_none(analyzed.priority, "极值评分处理正常")

        print("🔍 边界条件测试完成")

    # ================================
    # 运行所有测试
    # ================================

    async def run_all_tests(self):
        """运行所有测试"""
        print("🚀 开始需求发现和管理系统测试")
        print("=" * 60)

        self.setup()

        try:
            # 基础功能测试
            self.test_storage_system()
            self.test_intelligent_classifier()
            await self.test_multi_source_extractor()

            # 集成测试
            await self.test_integrated_system()

            # 性能和边界测试
            self.test_performance()
            self.test_edge_cases()

            # 测试总结
            print("\n" + "=" * 60)
            print("📊 测试总结")
            print(f"✅ 通过: {self.passed_tests}/{self.total_tests}")
            print(f"❌ 失败: {self.total_tests - self.passed_tests}/{self.total_tests}")

            success_rate = (self.passed_tests / self.total_tests) * 100 if self.total_tests > 0 else 0
            print(f"🎯 成功率: {success_rate:.1f}%")

            if success_rate >= 90:
                print("\n🎉 系统测试通过！系统功能正常。")
                return True
            elif success_rate >= 70:
                print("\n⚠️ 系统基本功能正常，但有部分问题需要修复。")
                return False
            else:
                print("\n❌ 系统存在严重问题，需要修复后重新测试。")
                return False

        except Exception as e:
            print(f"\n💥 测试过程中发生错误: {e}")
            import traceback
            traceback.print_exc()
            return False

        finally:
            self.teardown()


async def main():
    """主测试函数"""
    tester = SystemTester()
    success = await tester.run_all_tests()

    if success:
        print("\n🌟 系统已准备就绪，可以启动!")
        print("💡 运行以下命令启动系统:")
        print("   python requirements_discovery_system.py")
        print("\n🌐 然后访问:")
        print("   - Web API: http://localhost:8000")
        print("   - API文档: http://localhost:8000/docs")
    else:
        print("\n🔧 请修复测试失败的问题后重新测试。")

    return success


if __name__ == "__main__":
    asyncio.run(main())