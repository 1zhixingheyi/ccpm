#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Requirements Discovery 运行脚本

启动完整的需求发现Web服务
"""

import sys
import asyncio
import uvicorn

# 添加模块路径
sys.path.insert(0, 'requirements_discovery')

async def main():
    print("🚀 启动 Requirements Discovery 系统...")

    try:
        # 导入模块
        from requirements_discovery import create_engine, create_storage, create_web_app

        # 创建组件
        print("🔧 创建引擎和存储...")
        engine = create_engine({
            "concurrent_limit": 5,
            "enable_nlp": True,
            "min_confidence": 0.6
        })

        storage = create_storage("sqlite:///requirements_discovery.db")
        await storage.initialize()
        print("✅ 数据库初始化完成")

        # 创建Web应用
        print("🌐 创建Web应用...")
        web_app = create_web_app(engine, storage)

        app = web_app.get_app()
        print("✅ Web应用创建完成")

        # 启动服务器
        print("📍 服务地址: http://127.0.0.1:8002")
        print("📋 管理界面: http://127.0.0.1:8002")
        print("📖 API文档: http://127.0.0.1:8002/docs")
        print("-" * 50)

        # 启动服务
        config = uvicorn.Config(
            app=app,
            host="127.0.0.1",
            port=8002,
            reload=False,
            log_level="info"
        )

        server = uvicorn.Server(config)
        await server.serve()

    except Exception as e:
        print(f"❌ 启动失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())