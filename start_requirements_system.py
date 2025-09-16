#!/usr/bin/env python3
"""
需求发现和管理系统启动脚本

提供便捷的系统启动和管理功能：
- 一键启动系统
- 自动运行需求发现
- 显示访问信息
- 系统状态监控
"""

import asyncio
import logging
import webbrowser
from pathlib import Path

from requirements_discovery_system import RequirementDiscoverySystem


def setup_logging():
    """设置日志"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('requirements_system.log', encoding='utf-8')
        ]
    )


async def main():
    """主启动函数"""
    setup_logging()
    logger = logging.getLogger(__name__)

    print("🚀 需求发现和管理增强系统")
    print("=" * 60)
    print("智能化的数据下载需求发现、分类、优先级管理和执行系统")
    print()

    # 创建系统实例
    system = RequirementDiscoverySystem()

    try:
        # 1. 显示系统信息
        print("📋 系统组件:")
        print("   ✅ 多源信息提取引擎 - 自动扫描代码、日志、配置")
        print("   ✅ 智能分类和评分系统 - 自动分析和优先级排序")
        print("   ✅ 数据存储和版本管理 - SQLite数据库持久化")
        print("   ✅ Web审批界面 - RESTful API + 审批工作流")
        print("   ✅ 实时统计仪表板 - 需求状态和进度监控")
        print()

        # 2. 运行初始需求发现
        print("🔍 启动需求发现扫描...")
        results = await system.run_full_discovery()

        print("📊 发现结果:")
        print(f"   - 代码库需求: {results['codebase_requirements']}")
        print(f"   - 日志需求: {results['log_requirements']}")
        print(f"   - 配置需求: {results['config_requirements']}")
        print(f"   - 总计发现: {results['total_discovered']}")
        print(f"   - 成功分析: {results['total_analyzed']}")

        if results['errors']:
            print(f"   ⚠️ 警告: {len(results['errors'])} 个扫描错误（已记录到日志）")

        print()

        # 3. 显示系统统计
        dashboard = system.get_dashboard_data()
        if 'error' not in dashboard:
            overview = dashboard['overview']
            print("📈 当前系统状态:")
            print(f"   - 总需求数: {overview['total_count']}")
            print(f"   - 待审批: {overview['pending_approval']}")
            print(f"   - 进行中: {overview['in_progress']}")
            print(f"   - 已完成: {overview['completed']}")
            print(f"   - 完成率: {overview['completion_rate']:.1f}%")

            # 显示优先级分布
            priority_dist = dashboard['priority_distribution']
            print()
            print("🔥 优先级分布:")
            for priority, count in priority_dist.items():
                if count > 0:
                    emoji = {"critical": "🚨", "high": "⚡", "medium": "📋", "low": "📝", "backlog": "💤"}
                    print(f"   {emoji.get(priority, '📋')} {priority.upper()}: {count}")

        # 4. 显示高优先级需求
        critical_reqs = system.storage.list_requirements(priority="critical", limit=3)
        high_reqs = system.storage.list_requirements(priority="high", limit=3)

        important_reqs = critical_reqs + high_reqs
        if important_reqs:
            print()
            print("🎯 重要需求 (前5个):")
            for i, req in enumerate(important_reqs[:5], 1):
                priority_emoji = {"critical": "🚨", "high": "⚡"}.get(req.priority.value, "📋")
                print(f"   {i}. {priority_emoji} [{req.priority.value.upper()}] {req.title}")
                print(f"      状态: {req.status.value} | 工作量: {req.estimated_effort_hours}h")

        print()
        print("=" * 60)
        print("🌐 Web服务器启动信息:")
        print("   🔗 主页:     http://localhost:8000")
        print("   📚 API文档:  http://localhost:8000/docs")
        print("   📊 统计信息: http://localhost:8000/statistics")
        print("   ❤️ 健康检查: http://localhost:8000/health")
        print()
        print("🛠️ 主要API端点:")
        print("   GET  /requirements          - 列出所有需求")
        print("   POST /requirements          - 创建新需求")
        print("   GET  /requirements/{id}     - 获取特定需求")
        print("   PUT  /requirements/{id}     - 更新需求")
        print("   POST /requirements/{id}/approve - 批准需求")
        print("   POST /discovery/scan        - 运行需求发现扫描")
        print()
        print("💡 使用提示:")
        print("   - 系统已自动运行需求发现，发现的需求可通过API查看")
        print("   - 访问 /docs 查看完整的API文档和测试界面")
        print("   - 使用 POST /discovery/scan 可重新运行需求发现")
        print("   - 系统日志保存在 requirements_system.log 文件中")
        print()

        # 5. 询问是否自动打开浏览器
        try:
            user_input = input("🌐 是否自动打开浏览器访问API文档? (y/N): ").strip().lower()
            if user_input in ['y', 'yes', '是']:
                print("🔗 正在打开浏览器...")
                webbrowser.open('http://localhost:8000/docs')
        except KeyboardInterrupt:
            pass

        print()
        print("🚀 启动Web服务器...")
        print("   按 Ctrl+C 停止服务器")
        print("=" * 60)

        # 6. 启动Web服务器
        import uvicorn
        from requirements_discovery_system import app

        # 配置日志级别
        log_config = uvicorn.config.LOGGING_CONFIG
        log_config["loggers"]["uvicorn"]["level"] = "INFO"
        log_config["loggers"]["uvicorn.access"]["level"] = "INFO"

        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            log_level="info",
            access_log=True
        )

    except KeyboardInterrupt:
        print("\n\n👋 系统已停止")
    except Exception as e:
        logger.error(f"系统启动失败: {e}")
        print(f"\n❌ 系统启动失败: {e}")
        print("💡 请检查系统日志 requirements_system.log 获取详细错误信息")


if __name__ == "__main__":
    asyncio.run(main())