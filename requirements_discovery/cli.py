#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Requirements Discovery CLI - 命令行接口

提供简单的命令行启动界面。

使用方法:
    python -m requirements_discovery.cli
    或
    requirements-discovery --host 0.0.0.0 --port 8000
"""

import argparse
import asyncio
import sys
from pathlib import Path

def create_arg_parser():
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        prog='requirements-discovery',
        description='智能需求发现和管理系统',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  %(prog)s                          # 使用默认配置启动
  %(prog)s --port 8080              # 指定端口启动
  %(prog)s --host 0.0.0.0 --port 8000  # 指定主机和端口
        """
    )

    parser.add_argument(
        '--host',
        default='127.0.0.1',
        help='服务器主机地址 (默认: 127.0.0.1)'
    )

    parser.add_argument(
        '--port',
        type=int,
        default=8000,
        help='服务器端口 (默认: 8000)'
    )

    parser.add_argument(
        '--reload',
        action='store_true',
        help='启用热重载 (开发模式)'
    )

    parser.add_argument(
        '--workers',
        type=int,
        default=1,
        help='工作进程数量 (默认: 1)'
    )

    parser.add_argument(
        '--log-level',
        default='info',
        choices=['debug', 'info', 'warning', 'error', 'critical'],
        help='日志级别 (默认: info)'
    )

    parser.add_argument(
        '--db-path',
        default='requirements.db',
        help='数据库文件路径 (默认: requirements.db)'
    )

    return parser

async def create_app():
    """创建应用实例"""
    try:
        # 导入模块
        from . import create_engine, create_storage, create_web_app

        # 创建组件
        engine = create_engine({
            "concurrent_limit": 5,
            "enable_nlp": True,
            "min_confidence": 0.6
        })

        storage = create_storage("sqlite:///requirements.db")
        await storage.initialize()

        # 创建Web应用
        web_app = create_web_app(engine, storage)
        return web_app.get_app()

    except Exception as e:
        print(f"❌ 创建应用失败: {e}")
        sys.exit(1)

def main():
    """主入口函数"""
    parser = create_arg_parser()
    args = parser.parse_args()

    print("🚀 启动 Requirements Discovery 系统...")
    print(f"📍 地址: http://{args.host}:{args.port}")
    print(f"📊 数据库: {args.db_path}")

    try:
        # 使用uvicorn启动
        import uvicorn

        # 创建应用
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        app = loop.run_until_complete(create_app())

        # 启动服务器
        uvicorn.run(
            app,
            host=args.host,
            port=args.port,
            reload=args.reload,
            workers=args.workers,
            log_level=args.log_level.lower()
        )

    except KeyboardInterrupt:
        print("\n👋 系统已停止")
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()