#!/usr/bin/env python3
"""
Claude项目状态API
为Claude AI模型提供统一的项目状态查询和控制接口

功能:
- 项目状态实时查询API
- 开发任务状态管理
- 系统健康度监控API
- Claude工作会话管理API
- 智能建议和自动化触发API
"""

import os
import json
import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum

from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from fastapi.responses import JSONResponse, HTMLResponse
from pydantic import BaseModel, Field
import uvicorn

# 导入Claude专用组件
from .claude_workspace_manager import ClaudeWorkspaceManager, ProjectStatus
from .intelligent_config_detector import IntelligentConfigDetector
from .ai_friendly_error_handler import AIFriendlyErrorHandler, get_ai_error_handler

class APIResponse(BaseModel):
    """API响应基础模型"""
    success: bool
    message: str
    data: Optional[Any] = None
    timestamp: datetime = Field(default_factory=datetime.now)

class ProjectStatusResponse(BaseModel):
    """项目状态响应模型"""
    status: str
    health_score: float
    focus_layer: str
    recent_changes: List[str]
    active_issues: int
    recommendations: List[Dict[str, Any]]

class TaskRequest(BaseModel):
    """任务请求模型"""
    task_name: str
    priority: str = "medium"
    description: Optional[str] = None
    estimated_effort: Optional[str] = None

class SessionRequest(BaseModel):
    """会话请求模型"""
    session_type: str = "development"
    context: Optional[Dict[str, Any]] = None

class ClaudeProjectStatusAPI:
    """Claude项目状态API服务"""
    
    def __init__(self):
        # 初始化FastAPI应用
        self.app = FastAPI(
            title="Claude Project Status API",
            description="为Claude AI模型提供项目状态管理的统一API接口",
            version="1.0.0",
            docs_url="/docs",
            redoc_url="/redoc"
        )
        
        # 项目路径
        self.project_root = Path(__file__).parent.parent.parent
        
        # 初始化Claude专用组件
        self.workspace_manager = ClaudeWorkspaceManager()
        self.config_detector = IntelligentConfigDetector()
        self.error_handler = get_ai_error_handler()
        
        # 注册路由
        self.register_routes()
        
        # 启动后台任务
        self.background_tasks = []
    
    def register_routes(self):
        """注册API路由"""
        
        @self.app.get("/", response_class=HTMLResponse)
        async def dashboard():
            """Claude项目仪表板首页"""
            dashboard_path = self.workspace_manager.generate_claude_dashboard()
            with open(dashboard_path, 'r', encoding='utf-8') as f:
                return f.read()
        
        @self.app.get("/api/status", response_model=APIResponse)
        async def get_project_status():
            """获取项目整体状态"""
            try:
                status = self.workspace_manager.analyze_project_status()
                health_score = self.workspace_manager.get_project_health_score()
                focus_layer = self.workspace_manager.get_current_focus_layer()
                recent_changes = self.workspace_manager.get_recent_file_changes(hours=24)
                recommendations = self.workspace_manager.get_intelligent_recommendations()
                
                # 检测配置问题
                config_issues = self.config_detector.detect_all_issues()
                
                return APIResponse(
                    success=True,
                    message="项目状态获取成功",
                    data=ProjectStatusResponse(
                        status=status.value,
                        health_score=health_score,
                        focus_layer=focus_layer,
                        recent_changes=recent_changes[:10],  # 限制返回数量
                        active_issues=len(config_issues),
                        recommendations=recommendations
                    )
                )
                
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"获取项目状态失败: {str(e)}")
        
        @self.app.get("/api/health", response_model=APIResponse)
        async def get_health_check():
            """健康检查接口"""
            try:
                # 检查各个组件状态
                health_data = {
                    "api_status": "healthy",
                    "workspace_manager": "active",
                    "config_detector": "ready",
                    "error_handler": "installed",
                    "project_health": self.workspace_manager.get_project_health_score(),
                    "timestamp": datetime.now().isoformat()
                }
                
                return APIResponse(
                    success=True,
                    message="系统健康状态良好",
                    data=health_data
                )
                
            except Exception as e:
                return APIResponse(
                    success=False,
                    message=f"健康检查失败: {str(e)}",
                    data={"status": "unhealthy"}
                )
        
        @self.app.get("/api/recommendations", response_model=APIResponse)
        async def get_recommendations():
            """获取智能建议"""
            try:
                recommendations = self.workspace_manager.get_intelligent_recommendations()
                
                return APIResponse(
                    success=True,
                    message=f"获取到 {len(recommendations)} 条智能建议",
                    data={"recommendations": recommendations, "count": len(recommendations)}
                )
                
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"获取建议失败: {str(e)}")
        
        @self.app.post("/api/session/start", response_model=APIResponse)
        async def start_session(request: SessionRequest):
            """启动Claude工作会话"""
            try:
                session_id = self.workspace_manager.start_claude_session(request.session_type)
                
                # 更新上下文
                if request.context:
                    self.workspace_manager.update_context(**request.context)
                
                return APIResponse(
                    success=True,
                    message="工作会话启动成功",
                    data={
                        "session_id": session_id,
                        "session_type": request.session_type,
                        "focus_layer": self.workspace_manager.get_current_focus_layer()
                    }
                )
                
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"启动会话失败: {str(e)}")
        
        @self.app.post("/api/session/end", response_model=APIResponse)
        async def end_session():
            """结束Claude工作会话"""
            try:
                session_summary = self.workspace_manager.end_claude_session()
                
                return APIResponse(
                    success=True,
                    message="工作会话已结束",
                    data=session_summary
                )
                
            except Exception as e:
                # 如果没有活跃会话，返回相应信息
                if "没有活跃的会话" in str(e):
                    return APIResponse(
                        success=False,
                        message="当前没有活跃的工作会话",
                        data={"error": "no_active_session"}
                    )
                else:
                    raise HTTPException(status_code=500, detail=f"结束会话失败: {str(e)}")
        
        @self.app.get("/api/config/issues", response_model=APIResponse)
        async def get_config_issues():
            """获取配置问题列表"""
            try:
                issues = self.config_detector.detect_all_issues()
                
                # 转换为API友好格式
                issues_data = []
                for issue in issues:
                    issues_data.append({
                        "category": issue.category,
                        "issue": issue.issue,
                        "severity": issue.severity.value,
                        "current_value": issue.current_value,
                        "suggested_value": issue.suggested_value,
                        "auto_fixable": issue.auto_fixable,
                        "fix_command": issue.fix_command
                    })
                
                return APIResponse(
                    success=True,
                    message=f"检测到 {len(issues)} 个配置问题",
                    data={
                        "issues": issues_data,
                        "count": len(issues),
                        "auto_fixable_count": sum(1 for issue in issues if issue.auto_fixable)
                    }
                )
                
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"配置检测失败: {str(e)}")
        
        @self.app.post("/api/config/auto-fix", response_model=APIResponse)
        async def auto_fix_config(background_tasks: BackgroundTasks):
            """自动修复配置问题"""
            try:
                # 在后台执行修复
                background_tasks.add_task(self._auto_fix_background)
                
                return APIResponse(
                    success=True,
                    message="自动修复任务已启动，正在后台执行",
                    data={"status": "started", "task_type": "auto_fix"}
                )
                
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"启动自动修复失败: {str(e)}")
        
        @self.app.get("/api/errors/stats", response_model=APIResponse)
        async def get_error_stats():
            """获取错误统计信息"""
            try:
                stats = self.error_handler.get_error_statistics()
                
                return APIResponse(
                    success=True,
                    message="错误统计信息获取成功",
                    data=stats
                )
                
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"获取错误统计失败: {str(e)}")
        
        @self.app.get("/api/layers/{layer_name}/status")
        async def get_layer_status(layer_name: str):
            """获取特定架构层状态"""
            try:
                valid_layers = [
                    "L_UI", "L_GATEWAY", "L_SERVICE",
                    "L_ADAPTER", "L_STORAGE"
                ]
                
                if layer_name not in valid_layers:
                    raise HTTPException(status_code=400, detail="无效的架构层名称")
                
                layer_path = self.project_root / layer_name
                
                layer_info = {
                    "layer_name": layer_name,
                    "exists": layer_path.exists(),
                    "file_count": 0,
                    "recent_changes": 0,
                    "status": "unknown"
                }
                
                if layer_path.exists():
                    # 统计文件数量
                    python_files = list(layer_path.rglob("*.py"))
                    layer_info["file_count"] = len(python_files)
                    
                    # 统计最近变更
                    recent_changes = self.workspace_manager.get_recent_file_changes(hours=24)
                    layer_changes = [f for f in recent_changes if layer_name in f]
                    layer_info["recent_changes"] = len(layer_changes)
                    
                    # 判断状态
                    if layer_info["recent_changes"] > 0:
                        layer_info["status"] = "active"
                    elif layer_info["file_count"] > 0:
                        layer_info["status"] = "stable" 
                    else:
                        layer_info["status"] = "empty"
                else:
                    layer_info["status"] = "missing"
                
                return APIResponse(
                    success=True,
                    message=f"{layer_name} 状态获取成功",
                    data=layer_info
                )
                
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"获取层级状态失败: {str(e)}")
        
        @self.app.get("/api/files/recent")
        async def get_recent_files(
            hours: int = Query(24, description="时间范围(小时)", ge=1, le=168)
        ):
            """获取最近修改的文件列表"""
            try:
                recent_files = self.workspace_manager.get_recent_file_changes(hours=hours)
                
                # 按层级分组
                layer_groups = {
                    "L_UI": [],
                    "L_GATEWAY": [],
                    "L_SERVICE": [],
                    "L_ADAPTER": [],
                    "L_STORAGE": [],
                    "other": []
                }
                
                for file_path in recent_files:
                    grouped = False
                    for layer in layer_groups.keys():
                        if layer in file_path and layer != "other":
                            layer_groups[layer].append(file_path)
                            grouped = True
                            break
                    
                    if not grouped:
                        layer_groups["other"].append(file_path)
                
                return APIResponse(
                    success=True,
                    message=f"获取到最近 {hours} 小时内的 {len(recent_files)} 个文件变更",
                    data={
                        "total_files": len(recent_files),
                        "time_range_hours": hours,
                        "by_layer": layer_groups,
                        "all_files": recent_files
                    }
                )
                
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"获取文件列表失败: {str(e)}")
        
        @self.app.post("/api/context/update")
        async def update_context(context_data: Dict[str, Any]):
            """更新工作空间上下文"""
            try:
                self.workspace_manager.update_context(**context_data)
                
                return APIResponse(
                    success=True,
                    message="工作空间上下文更新成功",
                    data={"updated_fields": list(context_data.keys())}
                )
                
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"更新上下文失败: {str(e)}")
        
        @self.app.get("/api/commands/claude")
        async def get_claude_commands():
            """获取Claude专用命令列表"""
            try:
                commands = {
                    "development": {
                        "start_dev": "python scripts/claude_commands.py dev",
                        "run_checks": "python scripts/claude_commands.py check", 
                        "run_tests": "python scripts/claude_commands.py test",
                        "build_project": "python scripts/claude_commands.py build",
                        "auto_fix": "python scripts/claude_commands.py fix",
                        "project_status": "python scripts/claude_commands.py status"
                    },
                    "configuration": {
                        "detect_issues": "python config/claude/intelligent_config_detector.py",
                        "auto_fix_config": "python config/claude/intelligent_config_detector.py --auto-fix-all",
                        "interactive_fix": "python config/claude/intelligent_config_detector.py --interactive-fix"
                    },
                    "workspace": {
                        "start_session": "python config/claude/claude_workspace_manager.py --start-session",
                        "end_session": "python config/claude/claude_workspace_manager.py --end-session",
                        "view_dashboard": "python config/claude/claude_workspace_manager.py --dashboard",
                        "get_recommendations": "python config/claude/claude_workspace_manager.py --recommendations"
                    },
                    "error_handling": {
                        "view_error_stats": "python config/claude/ai_friendly_error_handler.py --stats",
                        "test_error_handler": "python config/claude/ai_friendly_error_handler.py --test"
                    }
                }
                
                return APIResponse(
                    success=True,
                    message="Claude专用命令列表获取成功",
                    data=commands
                )
                
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"获取命令列表失败: {str(e)}")
    
    async def _auto_fix_background(self):
        """后台自动修复任务"""
        try:
            issues = self.config_detector.detect_all_issues()
            fix_results = self.config_detector.auto_fix_issues(auto_fix_all=True)
            
            # 记录修复结果
            success_count = sum(1 for success in fix_results.values() if success)
            print(f"✅ 后台自动修复完成: {success_count}/{len(fix_results)} 个问题已修复")
            
        except Exception as e:
            print(f"❌ 后台自动修复失败: {e}")
    
    def run(self, host: str = "127.0.0.1", port: int = 8080, debug: bool = True):
        """启动API服务"""
        print(f"🚀 启动Claude项目状态API服务")
        print(f"📍 服务地址: http://{host}:{port}")
        print(f"📚 API文档: http://{host}:{port}/docs")
        print(f"📊 项目仪表板: http://{host}:{port}/")
        
        uvicorn.run(
            self.app,
            host=host,
            port=port,
            reload=debug,
            log_level="info" if debug else "warning"
        )

def create_api_server() -> ClaudeProjectStatusAPI:
    """创建API服务实例"""
    return ClaudeProjectStatusAPI()

def main():
    """主函数 - 支持命令行启动"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Claude项目状态API服务')
    parser.add_argument('--host', default='127.0.0.1', help='服务主机地址')
    parser.add_argument('--port', type=int, default=8080, help='服务端口')
    parser.add_argument('--no-debug', action='store_true', help='禁用调试模式')
    parser.add_argument('--test-api', action='store_true', help='测试API接口')
    
    args = parser.parse_args()
    
    if args.test_api:
        # 简单的API测试
        print("🧪 测试Claude项目状态API...")
        api = create_api_server()
        print("✅ API服务创建成功")
        
        # 这里可以添加更多的API测试逻辑
        return
    
    # 启动API服务
    api = create_api_server()
    api.run(
        host=args.host,
        port=args.port,
        debug=not args.no_debug
    )

if __name__ == "__main__":
    main()