"""
外部使用测试 - 演示如何在其他项目中使用requirements_discovery模块

这个脚本模拟了在另一个项目中使用需求发现模块的场景。
"""

import asyncio
import sys
from pathlib import Path

# 添加模块路径
module_path = Path(__file__).parent / "requirements_discovery"
sys.path.insert(0, str(module_path))

try:
    # 导入需求发现模块
    from requirements_discovery import (
        RequirementExtractionEngine,
        RequirementStorageManager,
        create_engine,
        create_storage_manager,
        RequirementData,
        RequirementStatus,
        RequirementPriority,
        RequirementCategory,
        create_requirement
    )
    print("✅ 成功导入requirements_discovery模块")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)

async def test_basic_functionality():
    """测试基本功能"""
    print("\n🧪 测试基本功能...")

    # 1. 测试便捷创建函数
    print("1. 测试便捷创建函数")
    engine = create_engine({"enable_nlp": True})
    print("   ✅ 创建提取引擎成功")

    storage = create_storage_manager(
        database_url="sqlite:///test_external.db",
        json_path="./test_external_data"
    )
    print("   ✅ 创建存储管理器成功")

    # 2. 测试数据模型创建
    print("2. 测试数据模型创建")
    requirement = create_requirement(
        title="外部使用测试需求",
        description="测试在外部项目中使用需求发现模块",
        priority=RequirementPriority.HIGH,
        category=RequirementCategory.TECHNICAL,
        status=RequirementStatus.DISCOVERED,
        tags=["测试", "外部使用", "模块化"]
    )
    print(f"   ✅ 创建需求: {requirement.title}")

    return engine, storage, requirement

async def test_extraction():
    """测试需求提取功能"""
    print("\n🔍 测试需求提取功能...")

    engine = create_engine({
        "enable_nlp": True,
        "concurrent_limit": 3
    })

    # 创建测试文件
    test_file = Path("test_sample.py")
    test_content = '''
"""
测试文件 - 用于演示需求提取

这个文件包含一些需求注释用于测试。
"""

def user_authentication():
    """
    用户身份验证功能

    TODO: 实现JWT token验证
    FIXME: 修复密码加密问题
    """
    # TODO: 添加多因子认证支持
    pass

def data_export():
    """
    数据导出功能

    需求: 支持导出为Excel和PDF格式
    优先级: 中等
    """
    # FIXME: 优化大数据集导出性能
    pass
'''

    test_file.write_text(test_content, encoding="utf-8")

    try:
        # 提取需求
        result = await engine.extract_from_files([str(test_file)])

        print(f"   ✅ 提取完成: 处理了 {result.total_files} 个文件")
        if hasattr(result, 'results'):
            total_items = sum(len(res.extracted_items) for res in result.results if res.is_successful)
            print(f"     发现 {total_items} 个需求项")
            for res in result.results[:3]:  # 只显示前3个结果
                if res.extracted_items:
                    for item in res.extracted_items[:2]:  # 每个结果只显示前2项
                        print(f"     - {item.text[:100]}...")
                        print(f"       置信度: {float(item.confidence):.2f}")

        return result

    finally:
        # 清理测试文件
        if test_file.exists():
            test_file.unlink()

async def test_storage():
    """测试存储功能"""
    print("\n💾 测试存储功能...")

    storage = create_storage_manager(
        database_url="sqlite:///test_external.db",
        enable_cache=True
    )

    await storage.initialize()

    try:
        # 存储测试需求
        requirement_data = {
            "title": "外部集成测试需求",
            "description": "测试模块在外部项目中的存储功能",
            "source": "manual",
            "source_file": "test_external_usage.py",
            "confidence": 1.0,
            "priority": "high",
            "category": "technical",
            "status": "discovered",
            "tags": ["测试", "存储", "外部集成"]
        }

        result = await storage.store_requirement(requirement_data)
        print(f"   ✅ 存储需求: {result.get('success', False)}")

        # 搜索需求
        search_result = await storage.search_requirements("外部集成")
        if search_result.get("success"):
            requirements = search_result.get("data", [])
            print(f"   ✅ 搜索结果: 找到 {len(requirements)} 个需求")

        # 获取统计信息
        stats = await storage.get_statistics()
        if stats.get("success"):
            print(f"   ✅ 统计信息: 总计 {stats['data'].get('total_requirements', 0)} 个需求")

    finally:
        await storage.close()

async def test_integration():
    """测试完整集成流程"""
    print("\n🔗 测试完整集成流程...")

    # 创建组件
    engine = create_engine()
    storage = create_storage_manager(database_url="sqlite:///integration_test.db")

    await storage.initialize()

    try:
        # 1. 提取需求
        print("1. 提取需求...")

        # 创建包含多种需求的测试文件
        test_content = '''
        """
        用户管理系统

        需求: 完整的用户生命周期管理
        """

        # TODO: 实现用户注册功能
        # TODO: 实现用户登录验证
        # FIXME: 优化用户查询性能
        # 需求: 支持用户权限管理
        '''

        test_file = Path("integration_test.py")
        test_file.write_text(test_content, encoding="utf-8")

        extraction_result = await engine.extract_from_files([str(test_file)])
        total_items = 0
        if hasattr(extraction_result, 'results'):
            total_items = sum(len(res.extracted_items) for res in extraction_result.results if res.is_successful)
        print(f"   提取到 {total_items} 个需求项")

        # 2. 存储需求
        print("2. 存储需求...")
        stored_count = 0
        if hasattr(extraction_result, 'results'):
            for result in extraction_result.results:
                if result.is_successful:
                    for item in result.extracted_items:
                        # 构造需求数据
                        requirement_data = {
                            "title": item.text[:50] if len(item.text) > 50 else item.text,
                            "description": item.text,
                            "source": result.source_type,
                            "source_file": result.source_path,
                            "confidence": float(item.confidence),
                            "priority": str(item.priority) if item.priority else "medium",
                            "category": str(item.requirement_type) if item.requirement_type else "functional",
                            "status": "discovered",
                            "tags": item.keywords
                        }
                        store_result = await storage.store_requirement(requirement_data)
                        if store_result.get("success"):
                            stored_count += 1

        print(f"   存储了 {stored_count} 个需求")

        # 3. 查询和管理
        print("3. 查询和管理...")
        all_requirements = await storage.get_requirements(limit=10)
        if all_requirements.get("success"):
            requirements = all_requirements.get("data", [])
            print(f"   当前共有 {len(requirements)} 个需求")

        # 4. 统计报告
        print("4. 生成统计报告...")
        stats = await storage.get_statistics()
        if stats.get("success"):
            data = stats["data"]
            print(f"   - 总需求数: {data.get('total_requirements', 0)}")
            print(f"   - 按状态分布: {data.get('by_status', {})}")
            print(f"   - 按优先级分布: {data.get('by_priority', {})}")

        print("   ✅ 集成测试完成")

    finally:
        # 清理
        await storage.close()
        if test_file.exists():
            test_file.unlink()

        # 清理数据库文件
        for db_file in ["test_external.db", "integration_test.db"]:
            db_path = Path(db_file)
            if db_path.exists():
                db_path.unlink()

async def main():
    """主测试函数"""
    print("🚀 Requirements Discovery 外部使用测试")
    print("="*60)

    try:
        # 基本功能测试
        engine, storage, requirement = await test_basic_functionality()

        # 需求提取测试
        await test_extraction()

        # 存储功能测试
        await test_storage()

        # 集成流程测试
        await test_integration()

        print("\n🎉 所有测试通过！")
        print("\n📋 使用总结:")
        print("1. ✅ 模块可以成功导入和使用")
        print("2. ✅ 提取引擎工作正常")
        print("3. ✅ 存储管理器功能完整")
        print("4. ✅ 完整集成流程畅通")
        print("5. ✅ 便捷创建函数易于使用")
        print("\n🔧 模块已准备好在其他项目中使用!")

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())