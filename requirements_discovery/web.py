#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Requirements Discovery Web App - 简化独立版本

提供Web界面的核心功能，基于FastAPI构建。
"""

from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from typing import Optional
import json


class RequirementWebApp:
    """简化的需求发现Web应用"""

    def __init__(self, engine=None, storage=None, **kwargs):
        """
        初始化Web应用

        Args:
            engine: 需求提取引擎
            storage: 存储管理器
            **kwargs: 其他配置参数
        """
        self.engine = engine
        self.storage = storage
        self.config = kwargs

        # 创建FastAPI应用
        self.app = FastAPI(
            title="Requirements Discovery",
            description="智能需求发现和管理系统",
            version="1.0.0"
        )

        # 设置模板目录（如果存在）
        template_dir = Path(__file__).parent / "templates"
        if template_dir.exists():
            self.templates = Jinja2Templates(directory=str(template_dir))
        else:
            self.templates = None

        # 设置静态文件目录（如果存在）
        static_dir = Path(__file__).parent / "static"
        if static_dir.exists():
            self.app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

        # 注册路由
        self._setup_routes()

    def _setup_routes(self):
        """设置路由"""

        @self.app.get("/", response_class=HTMLResponse)
        async def home(request: Request):
            """首页"""
            if self.templates:
                return self.templates.TemplateResponse("index.html", {"request": request})
            else:
                # 简单HTML响应
                html = """
                <!DOCTYPE html>
                <html>
                <head>
                    <title>Requirements Discovery</title>
                    <style>
                        body { font-family: Arial, sans-serif; margin: 40px; }
                        .container { max-width: 800px; margin: 0 auto; }
                        .btn { padding: 10px 20px; background: #007bff; color: white; text-decoration: none; border-radius: 5px; }
                        .form-group { margin: 20px 0; }
                        input, textarea { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 4px; }
                        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; }
                        .stat-card { padding: 20px; border: 1px solid #ddd; border-radius: 5px; text-align: center; }
                    </style>
                </head>
                <body>
                    <div class="container">
                        <h1>🚀 Requirements Discovery</h1>
                        <p>智能化需求发现和管理系统</p>

                        <div class="form-group">
                            <h3>✨ 功能导航</h3>
                            <a href="/extract" class="btn">📝 需求提取</a>
                            <a href="/requirements" class="btn">📋 需求列表</a>
                            <a href="/search" class="btn">🔍 搜索需求</a>
                            <a href="/stats" class="btn">📊 统计信息</a>
                        </div>

                        <div class="form-group">
                            <h3>🔧 API 接口</h3>
                            <p>本系统提供完整的REST API接口：</p>
                            <ul>
                                <li>POST /api/extract - 提取需求</li>
                                <li>GET /api/requirements - 获取需求列表</li>
                                <li>POST /api/requirements - 创建需求</li>
                                <li>GET /api/search - 搜索需求</li>
                                <li>GET /api/stats - 获取统计信息</li>
                            </ul>
                        </div>

                        <div class="form-group">
                            <p>访问 <a href="/docs">/docs</a> 查看详细API文档</p>
                        </div>
                    </div>
                </body>
                </html>
                """
                return HTMLResponse(html)

        @self.app.get("/extract", response_class=HTMLResponse)
        async def extract_page(request: Request):
            """需求提取页面"""
            html = """
            <!DOCTYPE html>
            <html>
            <head>
                <title>需求提取 - Requirements Discovery</title>
                <style>
                    body { font-family: Arial, sans-serif; margin: 40px; }
                    .container { max-width: 800px; margin: 0 auto; }
                    .form-group { margin: 20px 0; }
                    input, textarea { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 4px; }
                    .btn { padding: 10px 20px; background: #007bff; color: white; border: none; border-radius: 5px; cursor: pointer; }
                    .result { margin-top: 20px; padding: 15px; background: #f8f9fa; border-radius: 5px; }
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>📝 需求提取</h1>
                    <p><a href="/">← 返回首页</a></p>

                    <form action="/api/extract" method="post" enctype="multipart/form-data">
                        <div class="form-group">
                            <label>目录路径:</label>
                            <input type="text" name="directory" placeholder="输入要扫描的目录路径" required>
                        </div>
                        <div class="form-group">
                            <label>文件模式 (可选):</label>
                            <input type="text" name="patterns" placeholder="例如: *.py,*.md,*.js" value="*.py,*.md,*.txt">
                        </div>
                        <button type="submit" class="btn">开始提取</button>
                    </form>
                </div>
            </body>
            </html>
            """
            return HTMLResponse(html)

        @self.app.post("/api/extract")
        async def extract_requirements(directory: str = Form(...), patterns: str = Form("*.py,*.md,*.txt")):
            """API: 提取需求"""
            if not self.engine:
                return JSONResponse({"error": "提取引擎未配置"}, status_code=500)

            try:
                file_patterns = [p.strip() for p in patterns.split(",") if p.strip()]
                result = await self.engine.extract_from_directory(directory, file_patterns)

                return JSONResponse({
                    "success": True,
                    "total_files": result.total_files,
                    "successful": result.successful,
                    "failed": result.failed,
                    "requirements_count": len(result.requirements),
                    "processing_time": result.processing_time
                })

            except Exception as e:
                return JSONResponse({"error": str(e)}, status_code=500)

        @self.app.get("/api/requirements")
        async def get_requirements(limit: int = 20, offset: int = 0):
            """API: 获取需求列表"""
            if not self.storage:
                return JSONResponse({"error": "存储管理器未配置"}, status_code=500)

            result = await self.storage.get_requirements(limit=limit, offset=offset)
            return JSONResponse(result)

        @self.app.post("/api/requirements")
        async def create_requirement(
            title: str = Form(...),
            description: str = Form(...),
            priority: str = Form("medium"),
            category: str = Form("functional")
        ):
            """API: 创建需求"""
            if not self.storage:
                return JSONResponse({"error": "存储管理器未配置"}, status_code=500)

            requirement_data = {
                "title": title,
                "description": description,
                "priority": priority,
                "category": category,
                "source": "manual",
                "status": "discovered"
            }

            result = await self.storage.store_requirement(requirement_data)
            return JSONResponse(result)

        @self.app.get("/api/search")
        async def search_requirements(q: str):
            """API: 搜索需求"""
            if not self.storage:
                return JSONResponse({"error": "存储管理器未配置"}, status_code=500)

            result = await self.storage.search_requirements(q)
            return JSONResponse(result)

        @self.app.get("/api/stats")
        async def get_statistics():
            """API: 获取统计信息"""
            if not self.storage:
                return JSONResponse({"error": "存储管理器未配置"}, status_code=500)

            result = await self.storage.get_statistics()
            return JSONResponse(result)

        @self.app.get("/health")
        async def health_check():
            """健康检查"""
            return JSONResponse({
                "status": "healthy",
                "engine_available": self.engine is not None,
                "storage_available": self.storage is not None,
                "version": "1.0.0"
            })

    def get_app(self) -> FastAPI:
        """获取FastAPI应用实例"""
        return self.app

# 便捷函数
def create_app(engine=None, storage=None, **kwargs) -> FastAPI:
    """创建Web应用"""
    webapp = RequirementWebApp(engine, storage, **kwargs)
    return webapp.get_app()